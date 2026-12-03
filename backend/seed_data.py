import os
import sys
import random
from decimal import Decimal
from datetime import date, timedelta, datetime, time

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core_backend.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.db import connection
from django.contrib.gis.geos import Point
import zoneinfo

VN_TZ = zoneinfo.ZoneInfo("Asia/Ho_Chi_Minh")

from api_service.models import (
    NguoiDung, Xe, TaiXe, KhachHang, KhoHang, DonHang, LoTrinh, DiemDungLoTrinh
)

CLUSTERS = [
    {
        "id": 1,
        "ten": "Ninh Kieu - Trung Tam Buu Cuc",
        "lat": 10.0330, "lng": 105.7750,
        "so_don": 100,
        "spread_lat": 0.012, "spread_lng": 0.012,
        "quan": "Ninh Kieu",
        "phuong_list": ["Tan An", "An Hoi", "An Nghiep", "Xuan Khanh", "Cai Khe"],
        "duong_list": [
            "Duong 30/4", "Hoa Binh", "Dai lo Hoa Binh", "Nguyen Trai",
            "Phan Dinh Phung", "Chau Van Liem", "Tran Van Hoai",
            "De Tham", "Dinh Tien Hoang", "Le Loi", "Ngo Quyen",
        ],
    },
    {
        "id": 2,
        "ten": "Ninh Kieu - Tay (An Khanh / An Binh)",
        "lat": 10.0250, "lng": 105.7580,
        "so_don": 100,
        "spread_lat": 0.015, "spread_lng": 0.015,
        "quan": "Ninh Kieu",
        "phuong_list": ["An Khanh", "An Binh", "An Phu", "Hung Loi"],
        "duong_list": [
            "Mau Than", "Ly Tu Trong", "Nguyen Van Cu", "Tran Hung Dao",
            "Pham Ngu Lao", "Huynh Thuc Khang", "Nguyen Khuyen",
            "Tran Binh Trong", "Le Quy Don", "Dinh Bo Linh",
        ],
    },
    {
        "id": 3,
        "ten": "Cai Rang - Bac (Hung Phu / Nam Long)",
        "lat": 10.0120, "lng": 105.7900,
        "so_don": 80,
        "spread_lat": 0.018, "spread_lng": 0.018,
        "quan": "Cai Rang",
        "phuong_list": ["Hung Phu", "Hung Thanh", "Ba Lang", "Thuong Thanh"],
        "duong_list": [
            "Vo Nguyen Giap", "Ly Thai To", "Nguyen Van Linh",
            "Nguyen Thi Minh Khai", "Luong Dinh Cua", "Ngo Si Lien",
            "Tan Long", "Quoc lo 91B", "Duong so 3", "Duong so 5",
        ],
    },
    {
        "id": 4,
        "ten": "Binh Thuy - Nam (Gan San Bay)",
        "lat": 10.0550, "lng": 105.7500,
        "so_don": 80,
        "spread_lat": 0.020, "spread_lng": 0.020,
        "quan": "Binh Thuy",
        "phuong_list": ["Binh Thuy", "Long Hoa", "Long Tuyen", "Thoi An Dong"],
        "duong_list": [
            "Cach Mang Thang 8", "Le Hong Phong", "Bui Huu Nghia",
            "Ly Thuong Kiet", "Tran Quang Khai", "Nguyen Chi Thanh",
            "Calmette", "Dong Khoi", "Duong CMT8 Noi Dai",
        ],
    },
    {
        "id": 5,
        "ten": "Ninh Kieu - Nam (Cai Rang TT)",
        "lat": 9.9950, "lng": 105.7450,
        "so_don": 70,
        "spread_lat": 0.020, "spread_lng": 0.020,
        "quan": "Cai Rang",
        "phuong_list": ["Phu Thu", "Le Binh", "Chau Van Liem"],
        "duong_list": [
            "Nguyen Van Cu Noi Dai", "Truong Vinh Ky", "Pham Hung",
            "Tran Bach Dang", "Vu Dinh Lieu", "Nguyen Viet Hong",
        ],
    },
    {
        "id": 6,
        "ten": "Phong Dien / Ngoai vi Tay Nam",
        "lat": 10.0050, "lng": 105.7150,
        "so_don": 70,
        "spread_lat": 0.025, "spread_lng": 0.025,
        "quan": "Phong Dien",
        "phuong_list": ["My Khanh", "Giai Xuan", "Nhon Ai", "Truong Long"],
        "duong_list": [
            "Nguyen Van Cu Noi Dai", "Tinh lo 923", "Tinh lo 922",
            "Quoc lo 61", "Lo Vong Cung", "Duong Nhon Ai", "Duong Giai Xuan",
        ],
    },
]

HO_LIST = ["Nguyen", "Tran", "Le", "Pham", "Huynh", "Hoang", "Phan", "Vu", "Vo", "Dang", "Bui", "Do", "Ho", "Ngo", "Duong", "Ly"]
TEN_LIST = ["Van Nam", "Thi Ha", "Quoc Bao", "Minh Quan", "Thanh Tung", "Huu Thang", "Duc Minh", "Ngoc Anh", "Thuy Linh", "Anh Tuan", "Bao Long", "Gia Huy", "Phuong Thao", "Hoang Long", "Khanh Linh", "Tuan Kiet"]

TEN_TAI_XE_30 = [
    "Nguyen Van Nam", "Tran Quoc Bao",
    "Le Minh Quan", "Pham Thanh Tung",
    "Huynh Huu Thang", "Hoang Duc Minh", "Phan Ngoc Anh", "Vu Thuy Linh",
    "Dang Anh Tuan", "Bui Bao Long", "Do Gia Huy", "Ho Phuong Thao",
    "Ngo Hoang Long", "Duong Khanh Linh", "Ly Tuan Kiet", "Nguyen Van An",
    "Tran Thi Binh", "Le Quoc Cuong", "Pham Minh Duc", "Huynh Van Em",
    "Trinh Van Phuoc", "Cao Tan Dat", "Mai Xuan Loc", "Dinh Van Hoang", "Phung Viet Hung",
    "Lam Van Sang", "Quach Thanh Liem", "Truong Van Hai", "Ngo Thi Kim", "Dang Quoc Viet"
]

def random_vn_name():
    return f"{random.choice(HO_LIST)} {random.choice(TEN_LIST)}"

def random_sdt():
    prefix = random.choice(["090", "091", "093", "094", "096", "097", "098",
                             "070", "079", "077", "076", "078", "032", "033",
                             "034", "035", "036", "039", "086", "089"])
    return prefix + "".join([str(random.randint(0, 9)) for _ in range(7)])

def random_cod():
    return random.randint(5, 30) * 10000

def make_vn_aware(dt):
    return dt.replace(tzinfo=VN_TZ)

def random_time_window(base_date):
    ready_hour = random.randint(7, 15)
    ready_minute = random.choice([0, 15, 30, 45])
    window_minutes = random.randint(90, 180)

    ready_time = make_vn_aware(datetime.combine(base_date, time(ready_hour, ready_minute)))
    due_time = ready_time + timedelta(minutes=window_minutes)

    max_time = make_vn_aware(datetime.combine(base_date, time(19, 0)))
    if due_time > max_time:
        due_time = max_time

    return ready_time, due_time

import urllib.request
import json

def snap_to_road(lat, lng):
    url = f"http://router.project-osrm.org/nearest/v1/driving/{lng},{lat}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Python-Logistics-Seeder/1.0'})
        with urllib.request.urlopen(req, timeout=3) as res:
            data = json.loads(res.read().decode('utf-8'))
            if data.get('code') == 'Ok' and data.get('waypoints'):
                wp = data['waypoints'][0]
                loc = wp['location']
                road_name = wp.get('name', '').strip()
                return round(loc[1], 6), round(loc[0], 6), road_name
    except Exception as e:
        pass
    return round(lat, 6), round(lng, 6), ""

def random_cluster_coord(cluster):
    s_lat = cluster.get("spread_lat", 0.015)
    s_lng = cluster.get("spread_lng", 0.015)
    
    while True:
        lat = cluster["lat"] + random.uniform(-s_lat, s_lat)
        lng = cluster["lng"] + random.uniform(-s_lng, s_lng)
        
        is_near_depot = (10.0270 <= lat <= 10.0330) and (105.7640 <= lng <= 105.7720)
        if not is_near_depot or random.random() < 0.08:
            break
            
    snapped_lat, snapped_lng, road_name = snap_to_road(lat, lng)
    return snapped_lat, snapped_lng, road_name

def build_matching_address(cluster, road_name):
    num = random.randint(1, 450)
    phuong = random.choice(cluster["phuong_list"])
    quan = cluster["quan"]
    if road_name:
        return f"{num} Đường {road_name}, Phường {phuong}, Quận {quan}, TP. Cần Thơ"
    street = random.choice(cluster["duong_list"])
    return f"{num} Đường {street}, Phường {phuong}, Quận {quan}, TP. Cần Thơ"

def reset_database():
    print("\n[0/6] Dang xoa sach du lieu va reset khoa chinh (Primary Key) ve 1...")
    with connection.cursor() as cursor:
        cursor.execute("""
            TRUNCATE TABLE 
                diem_dung_lo_trinh, 
                nhat_ky_don_hang, 
                nhat_ky_gps, 
                lo_trinh, 
                don_hang, 
                khach_hang, 
                tai_xe, 
                xe, 
                kho_hang, 
                nguoi_dung 
            RESTART IDENTITY CASCADE;
        """)
    print("  OK: Da xoa sach toan bo du lieu cu & Reset PK Auto-increment Sequence ve 1.")

def main():
    SEED_DATE = date(2026, 8, 10)
    random.seed(42)

    print("=" * 65)
    print("BAT DAU TAO DU LIEU MAU SEED DATA - CAN THO LOGISTICS (30 TAI XE)")
    print("=" * 65)

    reset_database()

    print("\n[1/6] Tao Kho Hang Trung Tam...")
    kho = KhoHang.objects.create(
        ten_kho="Bưu Cục Trung Tâm Cần Thơ",
        dia_chi="Đường 3/2, Phường Xuân Khánh, Quận Ninh Kiều, TP. Cần Thơ",
        toa_do=Point(105.7684, 10.0299, srid=4326)
    )
    print(f"  OK: ID={kho.id} | {kho.ten_kho} | Toa do: {kho.toa_do.y}, {kho.toa_do.x}")

    print("\n[2/6] Tao Tai Khoan Admin...")
    admin_user = NguoiDung.objects.create_superuser(
        username="admin",
        password="123456",
        email="admin@cantho.logistics.vn",
        ho_ten="Administrator",
        vai_tro="ADMIN"
    )
    print(f"  OK: ID={admin_user.id} | admin / 123456 (Superuser)")

    print("\n[3/6] Tao 30 Xe...")
    xe_list = []
    for i in range(1, 31):
        plate = f"65A-100{i:02d}"
        xe = Xe.objects.create(
            bien_so_xe=plate,
            loai_xe="XE_MAY",
            tai_trong_toi_da=200,
            trang_thai="HOAT_DONG"
        )
        xe_list.append(xe)
        print(f"  -> Xe {i:2d} (ID={xe.id}): {plate}")
    print(f"  OK: {len(xe_list)} xe (65A-10001 -> 65A-10030)")

    print("\n[4/6] Tao 30 Tai Xe (Tất cả Ca cả ngày: 07:30 - 17:30)...")
    tai_xe_list = []
    
    for i in range(1, 31):
        ten = TEN_TAI_XE_30[i - 1]
        username = f"driver_{i}"
        
        nd = NguoiDung.objects.create_user(
            username=username, password="123456",
            ho_ten=ten, vai_tro="TAI_XE",
            email=f"driver{i}@cantho.logistics.vn"
        )
        
        bat_dau = "07:30:00"
        ket_thuc = "17:30:00"
        shift_note = "CA CA NGAY"
            
        tx = TaiXe.objects.create(
            nguoi_dung=nd,
            ho_ten=ten,
            so_dien_thoai=random_sdt(),
            trang_thai="NGOAI_TUYEN",
            tinh_trang_lam_viec="DANG_LAM_VIEC",
            gio_bat_dau_ca=bat_dau,
            gio_ket_thuc_ca=ket_thuc,
            xe=xe_list[i - 1]
        )
        tai_xe_list.append(tx)
        print(f"  -> Driver {i:2d} (ID={tx.id}): {username:<10s} | {ten:<30s} | Ca: {bat_dau} - {ket_thuc} [{shift_note}]")

    print(f"  OK: {len(tai_xe_list)} tai xe da khoi tao (driver_1 -> driver_30 | Pass: 123456)")

    print("\n[5/6] Tao 400 Khach Hang...")
    khach_list = []
    for i in range(400):
        cluster = CLUSTERS[i % 6]
        kh = KhachHang.objects.create(
            ho_ten=random_vn_name(),
            so_dien_thoai=random_sdt(),
            dia_chi=build_matching_address(cluster, "")
        )
        khach_list.append(kh)
    print(f"  OK: {len(khach_list)} khach hang (ID 1->400)")

    print("\n[6/6] Keo 500 Don hang bam mat duong thuc te OSRM (Multi-threaded)...")
    don_objects = []
    don_idx = 0
    online_indices = set(random.sample(range(500), 50))

    raw_orders_info = []
    for cluster in CLUSTERS:
        for _ in range(cluster["so_don"]):
            s_lat = cluster.get("spread_lat", 0.015)
            s_lng = cluster.get("spread_lng", 0.015)
            while True:
                lat = cluster["lat"] + random.uniform(-s_lat, s_lat)
                lng = cluster["lng"] + random.uniform(-s_lng, s_lng)
                
                is_near_quan_khu_9 = (10.0500 <= lat <= 10.0590) and (105.7620 <= lng <= 105.7730)
                if is_near_quan_khu_9:
                    continue
                    
                is_near_depot = (10.0270 <= lat <= 10.0330) and (105.7640 <= lng <= 105.7720)
                if not is_near_depot or random.random() < 0.08:
                    break
            raw_orders_info.append((lat, lng, cluster))

    from concurrent.futures import ThreadPoolExecutor
    def snap_task(info):
        lat, lng, cl = info
        snapped_lat, snapped_lng, rname = snap_to_road(lat, lng)
        return snapped_lat, snapped_lng, rname, cl

    with ThreadPoolExecutor(max_workers=20) as executor:
        snapped_results = list(executor.map(snap_task, raw_orders_info))

    for snapped_lat, snapped_lng, road_name, cluster in snapped_results:
        dia_chi = build_matching_address(cluster, road_name)
        khach = random.choice(khach_list)
        ready_time, due_time = random_time_window(SEED_DATE)
        khoi_luong = random.choice([1, 1, 2])
        is_online = don_idx in online_indices
        hinh_thuc = "ONLINE" if is_online else "COD"
        cod = Decimal(0) if is_online else Decimal(random_cod())
        
        don_objects.append(DonHang(
            khach_hang=khach,
            dia_chi_giao=dia_chi,
            toa_do_giao=Point(snapped_lng, snapped_lat, srid=4326),
            khoi_luong=khoi_luong,
            thoi_gian_tu=ready_time,
            thoi_gian_den=due_time,
            tien_cod=cod,
            hinh_thuc_thanh_toan=hinh_thuc,
            trang_thai="CHO_XU_LY",
            nhom_cum=cluster["id"],
            thoi_gian_phuc_vu=random.choice([300, 420, 600]),
            ghi_chu=None
        ))
        don_idx += 1

    DonHang.objects.bulk_create(don_objects)
    print(f"  OK: {len(don_objects)} don hang da tao (ID 1->500)")

    print("\n" + "=" * 65)
    print("TONG KET DU LIEU SEED DATA:")
    print(f"  KhoHang  : {KhoHang.objects.count()} kho (ID 1)")
    print(f"  Xe       : {len(xe_list)} xe (ID 1->{len(xe_list)})")
    print(f"  TaiXe    : {len(tai_xe_list)} tai xe (ID 1->{len(tai_xe_list)})")
    print("    - Ca ca ngay (07:30-17:30)   : 30 tai xe (driver_1 -> driver_30)")
    print(f"  KhachHang: {KhachHang.objects.count()} khach hang (ID 1->400)")
    print(f"  DonHang  : {DonHang.objects.count()} don hang (ID 1->500)")
    print("=" * 65)
    print("HOAN TAT! Chay 'python seed_data.py' hoac khoi dong Web Dashboard de su dung.")

if __name__ == "__main__":
    main()
