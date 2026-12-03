from rest_framework import serializers
from django.contrib.gis.geos import Point
from .models import (
    NguoiDung, Xe, TaiXe, KhachHang, 
    KhoHang, DonHang, LoTrinh, 
    DiemDungLoTrinh, NhatKyDonHang, NhatKyGps
)

class NguoiDungSerializer(serializers.ModelSerializer):
    class Meta:
        model = NguoiDung
        fields = ['id', 'username', 'email', 'ho_ten', 'vai_tro', 'ngay_tao']
        read_only_fields = ['id', 'ngay_tao']


class XeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Xe
        fields = '__all__'


class TaiXeSerializer(serializers.ModelSerializer):
    nguoi_dung_name = serializers.ReadOnlyField(source='nguoi_dung.ho_ten')
    xe_bien_so = serializers.ReadOnlyField(source='xe.bien_so_xe')
    lat = serializers.FloatField(write_only=True, required=False)
    lng = serializers.FloatField(write_only=True, required=False)

    class Meta:
        model = TaiXe
        fields = ['id', 'nguoi_dung', 'nguoi_dung_name', 'ho_ten', 'so_dien_thoai', 'trang_thai', 'tinh_trang_lam_viec', 'gio_bat_dau_ca', 'gio_ket_thuc_ca', 'xe', 'xe_bien_so', 'lat', 'lng']

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        if instance.toa_do_hien_tai:
            representation['lat'] = instance.toa_do_hien_tai.y
            representation['lng'] = instance.toa_do_hien_tai.x
        else:
            representation['lat'] = None
            representation['lng'] = None
        return representation

    def create(self, validated_data):
        lat = validated_data.pop('lat', None)
        lng = validated_data.pop('lng', None)
        if lat is not None and lng is not None:
            validated_data['toa_do_hien_tai'] = Point(lng, lat, srid=4326)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        lat = validated_data.pop('lat', None)
        lng = validated_data.pop('lng', None)
        if lat is not None and lng is not None:
            validated_data['toa_do_hien_tai'] = Point(lng, lat, srid=4326)
        return super().update(instance, validated_data)


class KhachHangSerializer(serializers.ModelSerializer):
    class Meta:
        model = KhachHang
        fields = '__all__'


class KhoHangSerializer(serializers.ModelSerializer):
    lat = serializers.FloatField(write_only=True)
    lng = serializers.FloatField(write_only=True)

    class Meta:
        model = KhoHang
        fields = ['id', 'ten_kho', 'dia_chi', 'lat', 'lng']

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        if instance.toa_do:
            representation['lat'] = instance.toa_do.y
            representation['lng'] = instance.toa_do.x
        else:
            representation['lat'] = None
            representation['lng'] = None
        return representation

    def create(self, validated_data):
        lat = validated_data.pop('lat')
        lng = validated_data.pop('lng')
        validated_data['toa_do'] = Point(lng, lat, srid=4326)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        lat = validated_data.pop('lat', None)
        lng = validated_data.pop('lng', None)
        if lat is not None and lng is not None:
            validated_data['toa_do'] = Point(lng, lat, srid=4326)
        return super().update(instance, validated_data)


class DonHangSerializer(serializers.ModelSerializer):
    khach_hang_name = serializers.ReadOnlyField(source='khach_hang.ho_ten')
    khach_hang_sdt = serializers.ReadOnlyField(source='khach_hang.so_dien_thoai')
    lat = serializers.FloatField(write_only=True)
    lng = serializers.FloatField(write_only=True)

    class Meta:
        model = DonHang
        fields = [
            'id', 'khach_hang', 'khach_hang_name', 'khach_hang_sdt',
            'dia_chi_giao', 'khoi_luong', 'thoi_gian_tu', 'thoi_gian_den',
            'tien_cod', 'hinh_thuc_thanh_toan', 'trang_thai', 'nhom_cum',
            'thoi_gian_phuc_vu', 'ngay_tao', 'lat', 'lng'
        ]
        read_only_fields = ['id', 'ngay_tao']

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        if instance.toa_do_giao:
            representation['lat'] = instance.toa_do_giao.y
            representation['lng'] = instance.toa_do_giao.x
        else:
            representation['lat'] = None
            representation['lng'] = None

        stop = instance.diem_giao.first()
        if stop and stop.anh_bang_chung:
            try:
                request = self.context.get('request')
                if request is not None:
                    representation['anh_bang_chung'] = request.build_absolute_uri(stop.anh_bang_chung.url)
                else:
                    representation['anh_bang_chung'] = f"http://localhost:8000{stop.anh_bang_chung.url}"
            except Exception:
                url = str(stop.anh_bang_chung)
                if not url.startswith('http'):
                    url = f"http://localhost:8000/media/{url}" if not url.startswith('/media/') else f"http://localhost:8000{url}"
                representation['anh_bang_chung'] = url
        else:
            representation['anh_bang_chung'] = None
        return representation

    def create(self, validated_data):
        lat = validated_data.pop('lat')
        lng = validated_data.pop('lng')
        validated_data['toa_do_giao'] = Point(lng, lat, srid=4326)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        lat = validated_data.pop('lat', None)
        lng = validated_data.pop('lng', None)
        if lat is not None and lng is not None:
            validated_data['toa_do_giao'] = Point(lng, lat, srid=4326)
        return super().update(instance, validated_data)


class LoTrinhSerializer(serializers.ModelSerializer):
    tai_xe_name = serializers.ReadOnlyField(source='tai_xe.ho_ten')
    tai_xe_sdt = serializers.ReadOnlyField(source='tai_xe.so_dien_thoai')
    xe_bien_so = serializers.SerializerMethodField()
    kho_name = serializers.ReadOnlyField(source='kho_hang.ten_kho')

    class Meta:
        model = LoTrinh
        fields = '__all__'

    def get_xe_bien_so(self, obj):
        if obj.xe:
            return obj.xe.bien_so_xe
        if obj.tai_xe and obj.tai_xe.xe:
            return obj.tai_xe.xe.bien_so_xe
        return "Chưa gán xe"


class DiemDungLoTrinhSerializer(serializers.ModelSerializer):
    don_hang_dia_chi = serializers.ReadOnlyField(source='don_hang.dia_chi_giao')
    khach_hang_name = serializers.ReadOnlyField(source='don_hang.khach_hang.ho_ten')
    khach_hang_sdt = serializers.ReadOnlyField(source='don_hang.khach_hang.so_dien_thoai')
    tien_cod = serializers.ReadOnlyField(source='don_hang.tien_cod')
    hinh_thuc_thanh_toan = serializers.ReadOnlyField(source='don_hang.hinh_thuc_thanh_toan')
    khoi_luong = serializers.ReadOnlyField(source='don_hang.khoi_luong')
    thoi_gian_tu = serializers.ReadOnlyField(source='don_hang.thoi_gian_tu')
    thoi_gian_den = serializers.ReadOnlyField(source='don_hang.thoi_gian_den')
    ghi_chu = serializers.ReadOnlyField(source='don_hang.ghi_chu')

    class Meta:
        model = DiemDungLoTrinh
        fields = [
            'id', 'lo_trinh', 'don_hang', 'thu_tu_giao', 'thoi_gian_du_kien_den',
            'trang_thai', 'thoi_gian_den_thuc_te', 'anh_bang_chung',
            'don_hang_dia_chi', 'khach_hang_name', 'khach_hang_sdt',
            'tien_cod', 'hinh_thuc_thanh_toan', 'khoi_luong', 'thoi_gian_tu', 'thoi_gian_den', 'ghi_chu',
            'lat', 'lng'
        ]

    lat = serializers.ReadOnlyField(source='don_hang.toa_do_giao.y')
    lng = serializers.ReadOnlyField(source='don_hang.toa_do_giao.x')


class NhatKyDonHangSerializer(serializers.ModelSerializer):
    nguoi_dung_name = serializers.ReadOnlyField(source='nguoi_dung.ho_ten')

    class Meta:
        model = NhatKyDonHang
        fields = '__all__'


class NhatKyGpsSerializer(serializers.ModelSerializer):
    tai_xe_name = serializers.ReadOnlyField(source='tai_xe.ho_ten')
    lat = serializers.FloatField(write_only=True)
    lng = serializers.FloatField(write_only=True)

    class Meta:
        model = NhatKyGps
        fields = ['id', 'tai_xe', 'tai_xe_name', 'thoi_gian_ghi', 'lat', 'lng']
        read_only_fields = ['id', 'thoi_gian_ghi']

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        if instance.toa_do:
            representation['lat'] = instance.toa_do.y
            representation['lng'] = instance.toa_do.x
        else:
            representation['lat'] = None
            representation['lng'] = None
        return representation

    def create(self, validated_data):
        lat = validated_data.pop('lat')
        lng = validated_data.pop('lng')
        validated_data['toa_do'] = Point(lng, lat, srid=4326)
        return super().create(validated_data)
