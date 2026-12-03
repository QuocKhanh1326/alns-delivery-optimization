from django.contrib.gis import admin
from .models import (
    NguoiDung, Xe, TaiXe, KhachHang, 
    KhoHang, DonHang, LoTrinh, 
    DiemDungLoTrinh, NhatKyDonHang, NhatKyGps
)

@admin.register(NguoiDung)
class NguoiDungAdmin(admin.ModelAdmin):
    list_display = ('username', 'ho_ten', 'email', 'vai_tro', 'ngay_tao', 'is_staff', 'is_superuser')
    list_filter = ('vai_tro', 'is_staff', 'is_active')
    search_fields = ('username', 'ho_ten', 'email')
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Thông tin cá nhân', {'fields': ('ho_ten', 'email')}),
        ('Phân quyền & Vai trò', {'fields': ('vai_tro', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )

@admin.register(Xe)
class XeAdmin(admin.ModelAdmin):
    list_display = ('bien_so_xe', 'loai_xe', 'tai_trong_toi_da', 'trang_thai')
    list_filter = ('loai_xe', 'trang_thai')
    search_fields = ('bien_so_xe',)

@admin.register(TaiXe)
class TaiXeAdmin(admin.GISModelAdmin):
    list_display = ('ho_ten', 'so_dien_thoai', 'trang_thai', 'xe')
    list_filter = ('trang_thai',)
    search_fields = ('ho_ten', 'so_dien_thoai')
    gis_widget_kwargs = {
        'attrs': {
            'default_zoom': 12,
            'default_lon': 105.78825,
            'default_lat': 10.03711,
        }
    }

@admin.register(KhachHang)
class KhachHangAdmin(admin.ModelAdmin):
    list_display = ('ho_ten', 'so_dien_thoai', 'dia_chi')
    search_fields = ('ho_ten', 'so_dien_thoai')

@admin.register(KhoHang)
class KhoHangAdmin(admin.GISModelAdmin):
    list_display = ('ten_kho', 'dia_chi')
    search_fields = ('ten_kho', 'dia_chi')
    gis_widget_kwargs = {
        'attrs': {
            'default_zoom': 12,
            'default_lon': 105.78825,
            'default_lat': 10.03711,
        }
    }

@admin.register(DonHang)
class DonHangAdmin(admin.GISModelAdmin):
    list_display = ('id', 'khach_hang', 'dia_chi_giao', 'khoi_luong', 'trang_thai', 'hinh_thuc_thanh_toan', 'tien_cod', 'ngay_tao')
    list_filter = ('trang_thai', 'hinh_thuc_thanh_toan', 'ngay_tao')
    search_fields = ('id', 'khach_hang__ho_ten', 'dia_chi_giao')
    gis_widget_kwargs = {
        'attrs': {
            'default_zoom': 12,
            'default_lon': 105.78825,
            'default_lat': 10.03711,
        }
    }

@admin.register(LoTrinh)
class LoTrinhAdmin(admin.ModelAdmin):
    list_display = ('id', 'tai_xe', 'xe', 'kho_hang', 'trang_thai', 'tong_quang_duong', 'tong_thoi_gian', 'ngay_giao', 'so_don_hang')
    list_filter = ('trang_thai', 'ngay_giao')
    search_fields = ('id', 'tai_xe__ho_ten', 'xe__bien_so_xe')

@admin.register(DiemDungLoTrinh)
class DiemDungLoTrinhAdmin(admin.ModelAdmin):
    list_display = ('id', 'lo_trinh', 'don_hang', 'thu_tu_giao', 'thoi_gian_du_kien_den', 'trang_thai')
    list_filter = ('trang_thai',)
    search_fields = ('lo_trinh__id', 'don_hang__id')

@admin.register(NhatKyDonHang)
class NhatKyDonHangAdmin(admin.ModelAdmin):
    list_display = ('id', 'don_hang', 'trang_thai', 'nguoi_dung', 'thoi_gian_cap_nhat')
    list_filter = ('trang_thai', 'thoi_gian_cap_nhat')
    search_fields = ('don_hang__id', 'nguoi_dung__username')

@admin.register(NhatKyGps)
class NhatKyGpsAdmin(admin.GISModelAdmin):
    list_display = ('id', 'tai_xe', 'thoi_gian_ghi')
    list_filter = ('thoi_gian_ghi',)
    search_fields = ('tai_xe__ho_ten',)
    gis_widget_kwargs = {
        'attrs': {
            'default_zoom': 12,
            'default_lon': 105.78825,
            'default_lat': 10.03711,
        }
    }
