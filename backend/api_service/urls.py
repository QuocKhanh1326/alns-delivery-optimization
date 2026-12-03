from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    LoginView, OptimizeRouteView, NguoiDungViewSet, XeViewSet, TaiXeViewSet, KhachHangViewSet,
    KhoHangViewSet, DonHangViewSet, LoTrinhViewSet, DiemDungLoTrinhViewSet,
    NhatKyDonHangViewSet, NhatKyGpsViewSet
)

router = DefaultRouter()
router.register('nguoidung', NguoiDungViewSet, basename='nguoidung')
router.register('xe', XeViewSet, basename='xe')
router.register('taixe', TaiXeViewSet, basename='taixe')
router.register('khachhang', KhachHangViewSet, basename='khachhang')
router.register('khohang', KhoHangViewSet, basename='khohang')
router.register('donhang', DonHangViewSet, basename='donhang')
router.register('lotrinh', LoTrinhViewSet, basename='lotrinh')
router.register('diemdung', DiemDungLoTrinhViewSet, basename='diemdung')
router.register('nhatkydonhang', NhatKyDonHangViewSet, basename='nhatkydonhang')
router.register('nhatkygps', NhatKyGpsViewSet, basename='nhatkygps')

urlpatterns = [
    path('login/', LoginView.as_view(), name='api-login'),
    path('optimize/', OptimizeRouteView.as_view(), name='api-optimize'),
    path('', include(router.urls)),
]
