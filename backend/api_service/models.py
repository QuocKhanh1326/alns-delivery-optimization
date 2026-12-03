from django.contrib.gis.db import models
from django.contrib.auth.models import AbstractUser

class NguoiDung(AbstractUser):
    VAI_TRO_CHOICES = (
        ('ADMIN', 'Điều phối viên / Admin'),
        ('TAI_XE', 'Tài xế giao hàng / Shipper'),
        ('KHACH_HANG', 'Khách hàng nhận hàng'),
    )
    
    ho_ten = models.CharField(max_length=100, verbose_name="Họ và tên")
    vai_tro = models.CharField(
        max_length=20, 
        choices=VAI_TRO_CHOICES, 
        default='ADMIN', 
        verbose_name="Vai trò"
    )
    ngay_tao = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo tài khoản")

    class Meta:
        db_table = 'nguoi_dung'
        verbose_name = 'Người dùng'
        verbose_name_plural = 'Danh sách Người dùng'

    def __str__(self):
        return f"{self.username} ({self.get_vai_tro_display()})"


class Xe(models.Model):
    TRANG_THAI_XE = (
        ('HOAT_DONG', 'Hoạt động'),
        ('BAO_TRI', 'Đang bảo trì'),
        ('NGUNG', 'Ngừng hoạt động'),
    )
    LOAI_XE_CHOICES = (
        ('XE_MAY', 'Xe máy'),
        ('XE_TAI_VAN', 'Xe tải Van'),
        ('XE_TAI_1T', 'Xe tải 1 tấn'),
    )
    
    bien_so_xe = models.CharField(max_length=20, unique=True, verbose_name="Biển số xe")
    loai_xe = models.CharField(
        max_length=30, 
        choices=LOAI_XE_CHOICES, 
        default='XE_MAY', 
        verbose_name="Loại xe"
    )
    tai_trong_toi_da = models.IntegerField(verbose_name="Tải trọng tối đa (Solomon Capacity)")
    trang_thai = models.CharField(
        max_length=20, 
        choices=TRANG_THAI_XE, 
        default='HOAT_DONG', 
        verbose_name="Trạng thái xe"
    )

    class Meta:
        db_table = 'xe'
        verbose_name = 'Xe'
        verbose_name_plural = 'Danh sách Xe'

    def __str__(self):
        return f"{self.bien_so_xe} ({self.get_loai_xe_display()})"


class TaiXe(models.Model):
    TRANG_THAI_TAI_XE = (
        ('NGOAI_TUYEN', 'Ngoại tuyến'),
        ('TRUC_TUYEN', 'Trực tuyến'),
        ('DANG_GIAO', 'Đang giao hàng'),
    )
    
    TINH_TRANG_LAM_VIEC_CHOICES = (
        ('DANG_LAM_VIEC', 'Đang đi làm'),
        ('NGHI_PHEP', 'Nghỉ phép'),
        ('NGHI_OM', 'Nghỉ ốm'),
        ('TAM_NGUNG', 'Tạm ngừng'),
    )
    
    nguoi_dung = models.OneToOneField(
        NguoiDung, 
        on_delete=models.CASCADE, 
        related_name='tai_xe_profile', 
        verbose_name="Tài khoản liên kết"
    )
    ho_ten = models.CharField(max_length=100, verbose_name="Họ tên tài xế")
    so_dien_thoai = models.CharField(max_length=15, verbose_name="Số điện thoại")
    trang_thai = models.CharField(
        max_length=30, 
        choices=TRANG_THAI_TAI_XE, 
        default='NGOAI_TUYEN', 
        verbose_name="Trạng thái App di động"
    )
    tinh_trang_lam_viec = models.CharField(
        max_length=30,
        choices=TINH_TRANG_LAM_VIEC_CHOICES,
        default='DANG_LAM_VIEC',
        verbose_name="Tình trạng đi làm"
    )
    gio_bat_dau_ca = models.TimeField(default='07:30:00', verbose_name="Giờ bắt đầu ca làm việc")
    gio_ket_thuc_ca = models.TimeField(default='17:30:00', verbose_name="Giờ kết thúc ca làm việc")

    toa_do_hien_tai = models.PointField(srid=4326, null=True, blank=True, verbose_name="Vị trí GPS hiện tại")
    
    xe = models.ForeignKey(
        Xe, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='tai_xe_lai', 
        verbose_name="Xe đang lái"
    )

    class Meta:
        db_table = 'tai_xe'
        verbose_name = 'Tài xế'
        verbose_name_plural = 'Danh sách Tài xế'

    def __str__(self):
        return self.ho_ten


class KhachHang(models.Model):
    ho_ten = models.CharField(max_length=100, verbose_name="Họ tên khách hàng")
    so_dien_thoai = models.CharField(max_length=15, verbose_name="Số điện thoại")
    dia_chi = models.CharField(max_length=255, verbose_name="Địa chỉ")

    class Meta:
        db_table = 'khach_hang'
        verbose_name = 'Khách hàng'
        verbose_name_plural = 'Danh sách Khách hàng'

    def __str__(self):
        return self.ho_ten


class KhoHang(models.Model):
    ten_kho = models.CharField(max_length=100, verbose_name="Tên kho hàng")
    dia_chi = models.CharField(max_length=255, verbose_name="Địa chỉ kho")
    toa_do = models.PointField(srid=4326, verbose_name="Tọa độ GPS kho")

    class Meta:
        db_table = 'kho_hang'
        verbose_name = 'Kho hàng'
        verbose_name_plural = 'Danh sách Kho hàng'

    def __str__(self):
        return self.ten_kho


class DonHang(models.Model):
    TRANG_THAI_DON_HANG = (
        ('CHO_XU_LY', 'Chờ xử lý'),
        ('DA_PHAN_CONG', 'Đã phân công'),
        ('DANG_GIAO', 'Đang giao'),
        ('DA_GIAO', 'Đã giao thành công'),
        ('THAT_BAI', 'Giao hàng thất bại'),
    )
    
    HINH_THUC_THANH_TOAN = (
        ('COD', 'Thu hộ COD'),
        ('ONLINE', 'Đã thanh toán trước'),
    )

    khach_hang = models.ForeignKey(
        KhachHang, 
        on_delete=models.RESTRICT, 
        related_name='don_hang_mua', 
        verbose_name="Khách hàng nhận"
    )
    dia_chi_giao = models.CharField(max_length=255, verbose_name="Địa chỉ giao hàng cụ thể")
    toa_do_giao = models.PointField(srid=4326, verbose_name="Tọa độ GPS giao")
    
    khoi_luong = models.IntegerField(verbose_name="Khối lượng đơn (Demand)")
    thoi_gian_tu = models.DateTimeField(verbose_name="Thời gian giao từ (Ready Time)")
    thoi_gian_den = models.DateTimeField(verbose_name="Hạn chót giao (Due Date)")
    tien_cod = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name="Tiền thu hộ COD")
    hinh_thuc_thanh_toan = models.CharField(
        max_length=20, 
        choices=HINH_THUC_THANH_TOAN, 
        default='COD', 
        verbose_name="Hình thức thanh toán"
    )
    trang_thai = models.CharField(
        max_length=30, 
        choices=TRANG_THAI_DON_HANG, 
        default='CHO_XU_LY', 
        verbose_name="Trạng thái đơn hàng"
    )
    nhom_cum = models.IntegerField(null=True, blank=True, verbose_name="Nhóm cụm phân chia địa lý")
    thoi_gian_phuc_vu = models.IntegerField(default=600, verbose_name="Thời gian phục vụ tại điểm (giây)")
    ghi_chu = models.TextField(null=True, blank=True, verbose_name="Ghi chú giao hàng")
    ngay_tao = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo đơn")

    class Meta:
        db_table = 'don_hang'
        verbose_name = 'Đơn hàng'
        verbose_name_plural = 'Danh sách Đơn hàng'

    def __str__(self):
        return f"Đơn hàng #{self.id} - {self.khach_hang.ho_ten}"


class LoTrinh(models.Model):
    TRANG_THAI_LO_TRINH = (
        ('DE_XUAT', 'Lộ trình đề xuất (Chưa duyệt)'),
        ('DA_DUYET', 'Đã duyệt / Sẵn sàng chạy'),
        ('DANG_CHAY', 'Đang thực hiện giao nhận'),
        ('TAM_NGHI', 'Tài xế đang tạm nghỉ trưa'),
        ('HOAN_THANH', 'Đã hoàn thành lộ trình'),
        ('TU_CHOI', 'Từ chối lộ trình'),
    )

    tai_xe = models.ForeignKey(
        TaiXe, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='lo_trinh_chay', 
        verbose_name="Tài xế thực hiện"
    )
    xe = models.ForeignKey(
        Xe, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='lo_trinh_xe', 
        verbose_name="Xe chạy tuyến"
    )
    kho_hang = models.ForeignKey(
        KhoHang, 
        on_delete=models.RESTRICT, 
        related_name='lo_trinh_xuat_phat', 
        verbose_name="Bưu cục/Kho xuất phát"
    )
    trang_thai = models.CharField(
        max_length=30, 
        choices=TRANG_THAI_LO_TRINH, 
        default='DE_XUAT', 
        verbose_name="Trạng thái lộ trình"
    )
    tong_quang_duong = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, verbose_name="Tổng quãng đường (km)")
    tong_thoi_gian = models.IntegerField(default=0, verbose_name="Tổng thời gian di chuyển (giây)")
    ngay_giao = models.DateTimeField(verbose_name="Ngày đi giao")
    so_don_hang = models.IntegerField(default=0, verbose_name="Số lượng đơn hàng giao")

    class Meta:
        db_table = 'lo_trinh'
        verbose_name = 'Lộ trình'
        verbose_name_plural = 'Danh sách Lộ trình'

    def __str__(self):
        return f"Lộ trình #{self.id} - Xe {self.xe.bien_so_xe if self.xe else 'Chưa gán'}"


class DiemDungLoTrinh(models.Model):
    TRANG_THAI_DIEM_DUNG = (
        ('CHO_GIAO', 'Chờ giao hàng'),
        ('DANG_GIAO', 'Đang trên đường đi'),
        ('DA_DEN', 'Đã đến điểm giao'),
        ('DA_GIAO', 'Giao hàng thành công'),
        ('THAT_BAI', 'Giao hàng thất bại'),
    )

    lo_trinh = models.ForeignKey(
        LoTrinh, 
        on_delete=models.CASCADE, 
        related_name='diem_dung', 
        verbose_name="Thuộc lộ trình"
    )
    don_hang = models.ForeignKey(
        DonHang, 
        on_delete=models.RESTRICT, 
        related_name='diem_giao', 
        verbose_name="Đơn hàng giao tại điểm"
    )
    thu_tu_giao = models.IntegerField(verbose_name="Thứ tự giao (1, 2, 3...)")
    thoi_gian_du_kien_den = models.DateTimeField(verbose_name="Thời gian dự kiến đến (ETA)")
    trang_thai = models.CharField(
        max_length=30, 
        choices=TRANG_THAI_DIEM_DUNG, 
        default='CHO_GIAO', 
        verbose_name="Trạng thái điểm dừng"
    )
    thoi_gian_den_thuc_te = models.DateTimeField(null=True, blank=True, verbose_name="Thời điểm tài xế đến thực tế")
    anh_bang_chung = models.ImageField(upload_to='pod/', null=True, blank=True, verbose_name="Ảnh chứng thực POD")

    class Meta:
        db_table = 'diem_dung_lo_trinh'
        unique_together = ('lo_trinh', 'thu_tu_giao')
        verbose_name = 'Điểm dừng lộ trình'
        verbose_name_plural = 'Danh sách Điểm dừng lộ trình'

    def __str__(self):
        return f"Stop #{self.thu_tu_giao} của Tuyến {self.lo_trinh_id}"


class NhatKyDonHang(models.Model):
    don_hang = models.ForeignKey(
        DonHang, 
        on_delete=models.CASCADE, 
        related_name='nhat_ky', 
        verbose_name="Đơn hàng"
    )
    nguoi_dung = models.ForeignKey(
        NguoiDung, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='don_hang_cap_nhat', 
        verbose_name="Người cập nhật"
    )
    trang_thai = models.CharField(max_length=30, verbose_name="Trạng thái mới")
    ghi_chu = models.TextField(null=True, blank=True, verbose_name="Lý do cập nhật / Ghi chú")
    thoi_gian_cap_nhat = models.DateTimeField(auto_now_add=True, verbose_name="Thời điểm cập nhật")

    class Meta:
        db_table = 'nhat_ky_don_hang'
        verbose_name = 'Nhật ký đơn hàng'
        verbose_name_plural = 'Danh sách Nhật ký đơn hàng'

    def __str__(self):
        return f"Nhật ký đơn #{self.don_hang_id} - Trạng thái: {self.trang_thai}"


class NhatKyGps(models.Model):
    tai_xe = models.ForeignKey(
        TaiXe, 
        on_delete=models.CASCADE, 
        related_name='lich_su_gps', 
        verbose_name="Tài xế"
    )
    toa_do = models.PointField(srid=4326, verbose_name="Tọa độ định vị GPS")
    thoi_gian_ghi = models.DateTimeField(auto_now_add=True, verbose_name="Thời gian ghi nhận")

    class Meta:
        db_table = 'nhat_ky_gps'
        verbose_name = 'Nhật ký GPS'
        verbose_name_plural = 'Danh sách Nhật ký GPS'

    def __str__(self):
        return f"Vết GPS #{self.id} của Tài xế {self.tai_xe.ho_ten}"
