package com.example.app.data.model

data class LoginResponse(
    val id: Int,
    val tai_xe_id: Int?,
    val xe_bien_so: String?,
    val username: String,
    val ho_ten: String,
    val vai_tro: String,
    val email: String,
    val detail: String
)

data class RouteResponse(
    val id: Int,
    val tai_xe: Int,
    val xe: Int?,
    val kho_hang: Int,
    val trang_thai: String,
    val tong_quang_duong: Double,
    val tong_thoi_gian: Int,
    val ngay_giao: String,
    val so_don_hang: Int,
    val tai_xe_name: String,
    val tai_xe_sdt: String,
    val xe_bien_so: String?,
    val kho_name: String
)

data class StopItemResponse(
    val id: Int,
    val lo_trinh: Int,
    val don_hang: Int,
    val thu_tu_giao: Int,
    val thoi_gian_du_kien_den: String,
    var trang_thai: String,
    val thoi_gian_den_thuc_te: String?,
    val anh_bang_chung: String?,
    val don_hang_dia_chi: String,
    val khach_hang_name: String,
    val khach_hang_sdt: String,
    val tien_cod: Double,
    val hinh_thuc_thanh_toan: String,
    val khoi_luong: Int,
    val thoi_gian_tu: String,
    val thoi_gian_den: String,
    val ghi_chu: String?,
    val lat: Double,
    val lng: Double
)
