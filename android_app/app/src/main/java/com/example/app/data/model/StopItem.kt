package com.example.app.data.model

data class StopItem(
    val id: Int,
    val thuTu: Int,
    val khachHang: String,
    val soDienThoai: String,
    val diaChi: String,
    val khoiLuong: Int,
    val readyTime: String,
    val dueDate: String,
    val cod: Double,
    val phuongThucThanhToan: String,
    val ghiChu: String? = null,
    val lat: Double,
    val lng: Double,
    var trangThai: String
)

data class RouteSummary(
    val id: Int,
    val xeBienSo: String,
    val tongQuangDuong: Double,
    val tongThoiGian: Int,
    val stops: List<StopItem>
)
