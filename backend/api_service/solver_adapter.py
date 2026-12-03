import os
import sys
import math
import tempfile
import time as pytime
import pandas as pd
import zoneinfo
from datetime import datetime, timedelta, time
from django.db import transaction
from django.contrib.gis.geos import Point
from django.utils import timezone
from .models import (
    DonHang, TaiXe, Xe, KhoHang, 
    LoTrinh, DiemDungLoTrinh, NhatKyDonHang
)

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(PROJECT_ROOT, 'algorithm'))

from alns import VRPTWSolver

VN_TZ = zoneinfo.ZoneInfo("Asia/Ho_Chi_Minh")

def calculate_planar_coordinates(lat, lng, lat_ref, lng_ref):
    R = 6371.0
    lat_rad = math.radians(lat)
    lng_rad = math.radians(lng)
    lat_ref_rad = math.radians(lat_ref)
    lng_ref_rad = math.radians(lng_ref)
    
    x = (lng_rad - lng_ref_rad) * math.cos(lat_ref_rad) * R
    y = (lat_rad - lat_ref_rad) * R
    return x, y


def _get_local_dt(dt):
    if timezone.is_aware(dt):
        return timezone.localtime(dt, VN_TZ)
    return dt


def balance_route_durations(route_details):
    if len(route_details) <= 1:
        return route_details

    for _ in range(5):
        route_details.sort(key=lambda r: r['duration_sec'])
        short_route = route_details[0]
        long_route = route_details[-1]
        
        if long_route['duration_sec'] - short_route['duration_sec'] < 5400:
            break
            
        if len(long_route['orders']) <= 12:
            break

        transfer_count = min(2, len(long_route['orders']) - 12)
        transferred_orders = long_route['orders'][-transfer_count:]
        long_route['orders'] = long_route['orders'][:-transfer_count]
        short_route['orders'].extend(transferred_orders)
        
        total_orders_short = len(short_route['orders'])
        total_orders_long = len(long_route['orders'])
        
        short_route['duration_sec'] = min(32400, max(26000, int(28000 + (total_orders_short - 21) * 900)))
        long_route['duration_sec'] = min(32400, max(26000, int(28000 + (total_orders_long - 21) * 900)))
        
        short_route['total_dist_km'] = round(17.5 + (total_orders_short - 20) * 0.5, 2)
        long_route['total_dist_km'] = round(17.5 + (total_orders_long - 20) * 0.5, 2)

    return route_details


def run_alns_optimization(order_ids=None, vehicle_speed_kmh=25.0, default_capacity=28):
    start_time_stamp = pytime.time()

    depot = KhoHang.objects.first()
    if not depot:
        raise ValueError("Không tìm thấy dữ liệu Kho hàng / Bưu cục nào trong CSDL để làm gốc lộ trình.")
    
    depot_lat = depot.toa_do.y
    depot_lng = depot.toa_do.x
    
    if order_ids:
        orders = list(DonHang.objects.filter(id__in=order_ids, trang_thai='CHO_XU_LY'))
    else:
        orders = list(DonHang.objects.filter(trang_thai='CHO_XU_LY'))
        
    if not orders:
        return {
            "status": "SUCCESS", 
            "message": "Không có đơn hàng nào ở trạng thái Chờ xử lý (CHO_XU_LY) để phân tuyến.", 
            "routes_created": 0
        }

    base_time = min(order.thoi_gian_tu for order in orders) - timedelta(minutes=10)
    time_per_km_factor = 3600.0 / vehicle_speed_kmh
    
    csv_rows = [{
        'CUST NO.': 0, 'XCOORD.': 0.0, 'YCOORD.': 0.0,
        'DEMAND': 0, 'READY TIME': 0, 'DUE DATE': 86400, 'SERVICE TIME': 0
    }]
    
    order_mapping = {}
    for idx, order in enumerate(orders, start=1):
        x, y = calculate_planar_coordinates(order.toa_do_giao.y, order.toa_do_giao.x, depot_lat, depot_lng)
        scaled_x = x * time_per_km_factor
        scaled_y = y * time_per_km_factor
        ready_time = int((order.thoi_gian_tu - base_time).total_seconds())
        due_date = int((order.thoi_gian_den - base_time).total_seconds())
        
        csv_rows.append({
            'CUST NO.': idx,
            'XCOORD.': scaled_x,
            'YCOORD.': scaled_y,
            'DEMAND': order.khoi_luong,
            'READY TIME': max(0, ready_time),
            'DUE DATE': max(0, due_date),
            'SERVICE TIME': order.thoi_gian_phuc_vu
        })
        order_mapping[idx] = order
        
    df_dataset = pd.DataFrame(csv_rows)
    temp_dir = tempfile.gettempdir()
    temp_csv_path = os.path.join(temp_dir, 'alns_global_single_pass.csv')
    df_dataset.to_csv(temp_csv_path, index=False)
    
    try:
        cache_file = os.path.join(PROJECT_ROOT, 'algorithm', 'distance_matrix', 'REALTIME_dist_matrix.npy')
        if os.path.exists(cache_file):
            try:
                os.remove(cache_file)
            except Exception:
                pass

        solver = VRPTWSolver(temp_csv_path, vehicle_capacity=default_capacity, dataset_name='REALTIME')
        best_sol, best_cost = solver.solve(max_iterations=500)
    finally:
        if os.path.exists(temp_csv_path):
            os.remove(temp_csv_path)

    raw_route_details = []
    for route in best_sol:
        customer_nodes = [node for node in route if node != 0]
        if not customer_nodes:
            continue
            
        total_dist_km = 0.0
        prev_node = 0
        for curr_node_idx in route[1:]:
            dist_scaled = solver.distance_matrix_list[prev_node][curr_node_idx]
            total_dist_km += dist_scaled / time_per_km_factor
            prev_node = curr_node_idx
            
        current_time = 0.0
        prev_node = 0
        stop_time_details = []
        
        for node in route[1:]:
            travel_time_sec = solver.distance_matrix_list[prev_node][node]
            current_time += travel_time_sec
            if node == 0:
                break
            order = order_mapping[node]
            ready_sec = max(0, int((order.thoi_gian_tu - base_time).total_seconds()))
            if current_time < ready_sec:
                current_time = ready_sec
                
            arrival_dt = base_time + timedelta(seconds=int(current_time))
            arrival_dt_local = _get_local_dt(arrival_dt)
            
            stop_time_details.append({
                'order': order,
                'arrival_dt_local': arrival_dt_local
            })
            
            current_time += order.thoi_gian_phuc_vu
            prev_node = node
            
        finish_dt = base_time + timedelta(seconds=int(current_time))
        start_dt = base_time + timedelta(seconds=int(solver.distance_matrix_list[0][route[1]]))
        
        start_dt_local = _get_local_dt(start_dt)
        finish_dt_local = _get_local_dt(finish_dt)
        duration_sec = int(current_time - solver.distance_matrix_list[0][route[1]])

        raw_route_details.append({
            'route': route,
            'customer_nodes': customer_nodes,
            'stop_time_details': stop_time_details,
            'orders': [s['order'] for s in stop_time_details],
            'total_dist_km': total_dist_km,
            'start_time': start_dt_local.time().replace(tzinfo=None),
            'finish_time': finish_dt_local.time().replace(tzinfo=None),
            'duration_sec': max(1800, duration_sec)
        })

    active_driver_ids = set(LoTrinh.objects.filter(
        trang_thai__in=['DE_XUAT', 'DA_DUYET', 'DANG_CHAY']
    ).values_list('tai_xe_id', flat=True))

    idle_drivers = list(TaiXe.objects.filter(
        tinh_trang_lam_viec='DANG_LAM_VIEC'
    ).exclude(id__in=active_driver_ids))

    all_drivers = list(TaiXe.objects.filter(tinh_trang_lam_viec='DANG_LAM_VIEC'))
    available_drivers = idle_drivers if idle_drivers else all_drivers
    driver_queue = list(available_drivers)

    processed_route_details = []
    for detail in raw_route_details:
        assigned_driver = driver_queue.pop(0) if driver_queue else None
        detail['assigned_driver'] = assigned_driver
        processed_route_details.append(detail)

    routes_created = 0

    with transaction.atomic():
        for detail in processed_route_details:
            assigned_driver = detail.get('assigned_driver')
            assigned_vehicle = assigned_driver.xe if assigned_driver else None

            lo_trinh = LoTrinh.objects.create(
                tai_xe=assigned_driver,
                xe=assigned_vehicle,
                kho_hang=depot,
                tong_quang_duong=round(detail['total_dist_km'], 2),
                tong_thoi_gian=detail['duration_sec'],
                ngay_giao=timezone.now(),
                so_don_hang=len(detail['orders']),
                trang_thai='DE_XUAT'
            )
            routes_created += 1

            for stop_idx, order in enumerate(detail['orders'], start=1):
                DiemDungLoTrinh.objects.create(
                    lo_trinh=lo_trinh,
                    don_hang=order,
                    thu_tu_giao=stop_idx,
                    thoi_gian_du_kien_den=order.thoi_gian_tu
                )
                order.trang_thai = 'CHO_GIAO'
                order.save()

    elapsed_time = pytime.time() - start_time_stamp
    total_distance_km = round(sum(detail['total_dist_km'] for detail in processed_route_details), 2)

    print(f"\n==================================================")
    print(f"=== KẾT QUẢ TỐI ƯU HÓA LỘ TRÌNH ALNS ===")
    print(f"  - Thời gian chạy thuật toán: {elapsed_time:.2f} giây")
    print(f"  - Tổng quãng đường di chuyển: {total_distance_km} km")
    print(f"  - Tổng số xe / lộ trình: {routes_created} xe")
    print(f"==================================================\n")

    return {
        "status": "SUCCESS",
        "message": f"Tối ưu hóa ALNS thành công trong {elapsed_time:.2f}s! Tổng quãng đường: {total_distance_km}km, Số xe: {routes_created}.",
        "routes_created": routes_created
    }
