import math
from django.utils import timezone
from django.contrib.auth import authenticate, login
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.response import Response
from .solver_adapter import run_alns_optimization
from .models import (
    NguoiDung, Xe, TaiXe, KhachHang, 
    KhoHang, DonHang, LoTrinh, 
    DiemDungLoTrinh, NhatKyDonHang, NhatKyGps
)
from .serializers import (
    NguoiDungSerializer, XeSerializer, TaiXeSerializer, KhachHangSerializer,
    KhoHangSerializer, DonHangSerializer, LoTrinhSerializer, DiemDungLoTrinhSerializer,
    NhatKyDonHangSerializer, NhatKyGpsSerializer
)

class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response(
                {'detail': 'Vui lòng cung cấp cả tài khoản và mật khẩu.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        user = authenticate(username=username, password=password)
        
        if user is not None:
            if not user.is_active:
                return Response(
                    {'detail': 'Tài khoản này đang bị khóa.'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            login(request, user)

            tai_xe_id = None
            xe_bien_so = None
            if user.vai_tro == 'TAI_XE' and hasattr(user, 'tai_xe_profile'):
                profile = user.tai_xe_profile
                tai_xe_id = profile.id
                if profile.xe:
                    xe_bien_so = profile.xe.bien_so_xe

            return Response({
                'id': user.id,
                'tai_xe_id': tai_xe_id,
                'xe_bien_so': xe_bien_so,
                'username': user.username,
                'ho_ten': user.ho_ten,
                'vai_tro': user.vai_tro,
                'email': user.email,
                'detail': 'Đăng nhập thành công.'
            }, status=status.HTTP_200_OK)
            
        return Response(
            {'detail': 'Tài khoản hoặc mật khẩu không chính xác.'}, 
            status=status.HTTP_401_UNAUTHORIZED
        )


class NguoiDungViewSet(viewsets.ModelViewSet):
    queryset = NguoiDung.objects.all().order_by('-id')
    serializer_class = NguoiDungSerializer


class XeViewSet(viewsets.ModelViewSet):
    queryset = Xe.objects.all().order_by('-id')
    serializer_class = XeSerializer


class TaiXeViewSet(viewsets.ModelViewSet):
    queryset = TaiXe.objects.all().order_by('-id')
    serializer_class = TaiXeSerializer


class KhachHangViewSet(viewsets.ModelViewSet):
    queryset = KhachHang.objects.all().order_by('-id')
    serializer_class = KhachHangSerializer


class KhoHangViewSet(viewsets.ModelViewSet):
    queryset = KhoHang.objects.all().order_by('-id')
    serializer_class = KhoHangSerializer


class DonHangViewSet(viewsets.ModelViewSet):
    serializer_class = DonHangSerializer

    def get_queryset(self):
        queryset = DonHang.objects.all().order_by('-id')
        phone = self.request.query_params.get('so_dien_thoai')
        if phone:
            queryset = queryset.filter(khach_hang__so_dien_thoai=phone)
        return queryset

    def perform_destroy(self, instance):
        deleted_id = instance.id
        instance.delete()
        
        from django.db import connection
        from django.db.models import Max
        max_id = DonHang.objects.aggregate(Max('id'))['id__max'] or 0
        
        if deleted_id > max_id:
            with connection.cursor() as cursor:
                cursor.execute(f"ALTER SEQUENCE don_hang_id_seq RESTART WITH {max_id + 1};")


class LoTrinhViewSet(viewsets.ModelViewSet):
    serializer_class = LoTrinhSerializer

    def get_queryset(self):
        queryset = LoTrinh.objects.all().order_by('-id')
        tai_xe_id = self.request.query_params.get('tai_xe')
        if tai_xe_id:
            queryset = queryset.filter(tai_xe_id=tai_xe_id)
        return queryset

    @action(detail=False, methods=['post'])
    def approve_all(self, request):
        proposed_routes = LoTrinh.objects.filter(trang_thai='DE_XUAT', tai_xe__isnull=False)
        count = proposed_routes.count()
        if count == 0:
            return Response({'message': 'Không có lộ trình đề xuất nào đã gán tài xế để duyệt.'}, status=status.HTTP_200_OK)
        
        route_ids = list(proposed_routes.values_list('id', flat=True))
        proposed_routes.update(trang_thai='DA_DUYET')

        stops = DiemDungLoTrinh.objects.filter(lo_trinh_id__in=route_ids)
        for st in stops:
            order = st.don_hang
            if order.trang_thai not in ['DA_GIAO', 'THAT_BAI']:
                order.trang_thai = 'DANG_GIAO'
                order.save(update_fields=['trang_thai'])

        return Response({'message': f'Đã duyệt hàng loạt thành công {count} lộ trình!', 'approved_count': count}, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        old_status = self.get_object().trang_thai
        instance = serializer.save()
        
        if instance.trang_thai in ['DA_DUYET', 'DANG_CHAY']:
            stops = DiemDungLoTrinh.objects.filter(lo_trinh=instance)
            for st in stops:
                order = st.don_hang
                if order.trang_thai not in ['DA_GIAO', 'THAT_BAI']:
                    order.trang_thai = 'DANG_GIAO'
                    order.save(update_fields=['trang_thai'])
            
        if instance.trang_thai == 'TU_CHOI':
            stops = DiemDungLoTrinh.objects.filter(lo_trinh=instance)
            for st in stops:
                order = st.don_hang
                order.trang_thai = 'CHO_XU_LY'
                order.save(update_fields=['trang_thai'])
                
                NhatKyDonHang.objects.create(
                    don_hang=order,
                    trang_thai='CHO_XU_LY',
                    ghi_chu=f"Lộ trình {instance.id} bị Từ chối / Hủy. Đơn hàng được giải phóng trả về hàng chờ xử lý."
                )
            instance.save()

    def recalculate_route_etas_from_now(self, route):
        pending_stops = DiemDungLoTrinh.objects.filter(
            lo_trinh=route,
            trang_thai='CHO_GIAO'
        ).order_by('thu_tu_giao')
        
        if not pending_stops.exists():
            return
            
        current_time = timezone.now()
        
        completed_stops = DiemDungLoTrinh.objects.filter(
            lo_trinh=route,
            trang_thai__in=['DA_GIAO', 'DA_DEN']
        ).order_by('-thu_tu_giao')
        
        if completed_stops.exists():
            prev_location = completed_stops.first().don_hang
        else:
            prev_location = route.kho_hang
            
        for stop in pending_stops:
            order = stop.don_hang
            if hasattr(prev_location, 'toa_do_giao'):
                lat1, lng1 = prev_location.toa_do_giao.y, prev_location.toa_do_giao.x
            else:
                lat1, lng1 = prev_location.toa_do.y, prev_location.toa_do.x
                
            lat2, lng2 = order.toa_do_giao.y, order.toa_do_giao.x
            
            R = 6371.0
            lat1_rad = math.radians(lat1)
            lat2_rad = math.radians(lat2)
            lng1_rad = math.radians(lng1)
            lng2_rad = math.radians(lng2)
            
            x = (lng2_rad - lng1_rad) * math.cos(lat1_rad) * R
            y = (lat2_rad - lat1_rad) * R
            dist_km = math.sqrt(x*x + y*y)
            
            travel_time_sec = dist_km * 144.0
            
            new_eta = current_time + timezone.timedelta(seconds=int(travel_time_sec))
            
            if new_eta < order.thoi_gian_tu:
                new_eta = order.thoi_gian_tu
                
            stop.thoi_gian_du_kien_den = new_eta
            stop.save(update_fields=['thoi_gian_du_kien_den'])
            
            current_time = new_eta + timezone.timedelta(seconds=order.thoi_gian_phuc_vu)
            prev_location = order


class DiemDungLoTrinhViewSet(viewsets.ModelViewSet):
    serializer_class = DiemDungLoTrinhSerializer

    def get_queryset(self):
        queryset = DiemDungLoTrinh.objects.all().order_by('lo_trinh_id', 'thu_tu_giao')
        route_id = self.request.query_params.get('lo_trinh')
        if route_id:
            queryset = queryset.filter(lo_trinh_id=route_id)
        return queryset

    def perform_update(self, serializer):
        old_status = self.get_object().trang_thai
        instance = serializer.save()
        
        if old_status != 'DA_GIAO' and instance.trang_thai == 'DA_GIAO':
            if not instance.thoi_gian_den_thuc_te:
                instance.thoi_gian_den_thuc_te = timezone.now()
                instance.save(update_fields=['thoi_gian_den_thuc_te'])
                
            order = instance.don_hang
            order.trang_thai = 'DA_GIAO'
            order.save(update_fields=['trang_thai'])
            
            NhatKyDonHang.objects.create(
                don_hang=order,
                trang_thai='DA_GIAO',
                ghi_chu=f"Tài xế báo cáo hoàn thành giao hàng thực tế lúc {instance.thoi_gian_den_thuc_te.strftime('%H:%M:%S')}"
            )

        elif old_status != 'THAT_BAI' and instance.trang_thai == 'THAT_BAI':
            order = instance.don_hang
            order.trang_thai = 'THAT_BAI'
            order.save(update_fields=['trang_thai'])

            NhatKyDonHang.objects.create(
                don_hang=order,
                trang_thai='THAT_BAI',
                ghi_chu=f"Tài xế báo cáo giao hàng thất bại. Lý do: {instance.ghi_chu or 'Không rõ'}"
            )

    def recalculate_remaining_etas(self, current_stop):
        route = current_stop.lo_trinh
        next_stops = DiemDungLoTrinh.objects.filter(
            lo_trinh=route,
            thu_tu_giao__gt=current_stop.thu_tu_giao
        ).order_by('thu_tu_giao')
        
        if not next_stops.exists():
            last_order = current_stop.don_hang
            depot = route.kho_hang
            
            dist_km = self.get_distance_km(
                last_order.toa_do_giao.y, last_order.toa_do_giao.x,
                depot.toa_do.y, depot.toa_do.x
            )
            travel_time_sec = dist_km * 144.0
            
            end_time = current_stop.thoi_gian_den_thuc_te + timezone.timedelta(seconds=int(last_order.thoi_gian_phuc_vu + travel_time_sec))
            route.tong_thoi_gian = int((end_time - route.ngay_giao).total_seconds())
            route.trang_thai = 'HOAN_THANH'
            route.save(update_fields=['tong_thoi_gian', 'trang_thai'])
            return

        current_time = current_stop.thoi_gian_den_thuc_te + timezone.timedelta(seconds=current_stop.don_hang.thoi_gian_phuc_vu)
        prev_stop = current_stop
        
        for stop in next_stops:
            if stop.trang_thai == 'DA_GIAO':
                current_time = stop.thoi_gian_den_thuc_te + timezone.timedelta(seconds=stop.don_hang.thoi_gian_phuc_vu)
                prev_stop = stop
                continue
                
            order1 = prev_stop.don_hang
            order2 = stop.don_hang
            dist_km = self.get_distance_km(
                order1.toa_do_giao.y, order1.toa_do_giao.x,
                order2.toa_do_giao.y, order2.toa_do_giao.x
            )
            travel_time_sec = dist_km * 144.0
            
            new_eta = current_time + timezone.timedelta(seconds=int(travel_time_sec))
            
            ready_time = order2.thoi_gian_tu
            if new_eta < ready_time:
                new_eta = ready_time
                
            stop.thoi_gian_du_kien_den = new_eta
            stop.save(update_fields=['thoi_gian_du_kien_den'])
            
            current_time = new_eta + timezone.timedelta(seconds=order2.thoi_gian_phuc_vu)
            prev_stop = stop
            
    def get_distance_km(self, lat1, lng1, lat2, lng2):
        R = 6371.0
        lat_ref_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        lng_diff_rad = math.radians(lng2 - lng1)
        lat_diff_rad = math.radians(lat2 - lat1)
        
        x = lng_diff_rad * math.cos(lat_ref_rad) * R
        y = lat_diff_rad * R
        return math.sqrt(x*x + y*y)


class NhatKyDonHangViewSet(viewsets.ModelViewSet):
    queryset = NhatKyDonHang.objects.all().order_by('-id')
    serializer_class = NhatKyDonHangSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        don_hang_id = self.request.query_params.get('don_hang', None)
        if don_hang_id:
            qs = qs.filter(don_hang_id=don_hang_id)
        return qs


class NhatKyGpsViewSet(viewsets.ModelViewSet):
    queryset = NhatKyGps.objects.all().order_by('-id')
    serializer_class = NhatKyGpsSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        tai_xe_id = self.request.query_params.get('tai_xe', None)
        ngay = self.request.query_params.get('ngay', None)
        if tai_xe_id:
            qs = qs.filter(tai_xe_id=tai_xe_id)
        if ngay and ngay != 'ALL':
            qs = qs.filter(thoi_gian_ghi__date=ngay)
        return qs


class OptimizeRouteView(APIView):
    def post(self, request):
        order_ids = request.data.get('order_ids', None)
        vehicle_speed = request.data.get('vehicle_speed', 25.0)
        default_capacity = request.data.get('default_capacity', 28)
        
        try:
            result = run_alns_optimization(
                order_ids=order_ids,
                vehicle_speed_kmh=vehicle_speed,
                default_capacity=default_capacity
            )
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
