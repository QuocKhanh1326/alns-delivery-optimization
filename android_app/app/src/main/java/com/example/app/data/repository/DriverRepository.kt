package com.example.app.data.repository

import com.example.app.data.model.RouteSummary
import com.example.app.data.model.StopItem
import com.example.app.data.network.RetrofitClient
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import okhttp3.MediaType
import okhttp3.MultipartBody
import okhttp3.RequestBody
import java.io.ByteArrayOutputStream

class DriverRepository {

    private val _routeState = MutableStateFlow(
        RouteSummary(
            id = 0,
            xeBienSo = "",
            tongQuangDuong = 0.0,
            tongThoiGian = 0,
            stops = emptyList()
        )
    )
    val routeState: StateFlow<RouteSummary> = _routeState.asStateFlow()

    suspend fun fetchRouteFromPostgres(driverId: Int) {
        try {
            val routes = RetrofitClient.apiService.getRoutes(driverId)
            val activeStatuses = listOf("DA_DUYET", "DANG_CHAY", "TAM_NGHI")
            val activeRoute = routes.firstOrNull { it.trang_thai in activeStatuses }
            
            if (activeRoute != null) {
                val stopsResponse = RetrofitClient.apiService.getStops(activeRoute.id)
                
                val stops = stopsResponse.map { resp ->
                    StopItem(
                        id = resp.id,
                        thuTu = resp.thu_tu_giao,
                        khachHang = resp.khach_hang_name,
                        soDienThoai = resp.khach_hang_sdt,
                        diaChi = resp.don_hang_dia_chi,
                        khoiLuong = resp.khoi_luong,
                        readyTime = resp.thoi_gian_tu.substring(11, 16),
                        dueDate = resp.thoi_gian_den.substring(11, 16),
                        cod = resp.tien_cod,
                        phuongThucThanhToan = resp.hinh_thuc_thanh_toan,
                        ghiChu = resp.ghi_chu,
                        lat = resp.lat,
                        lng = resp.lng,
                        trangThai = resp.trang_thai
                    )
                }

                _routeState.value = RouteSummary(
                    id = activeRoute.id,
                    xeBienSo = activeRoute.xe_bien_so ?: "N/A",
                    tongQuangDuong = activeRoute.tong_quang_duong,
                    tongThoiGian = activeRoute.tong_thoi_gian,
                    stops = stops
                )
            } else {
                _routeState.value = RouteSummary(0, "", 0.0, 0, emptyList())
            }
        } catch (e: Exception) {
            e.printStackTrace()
            throw e
        }
    }

    suspend fun updateStopStatus(stopId: Int, newStatus: String, image: android.graphics.Bitmap? = null, note: String? = null) {
        try {
            if (image != null) {
                val stream = ByteArrayOutputStream()
                image.compress(android.graphics.Bitmap.CompressFormat.JPEG, 80, stream)
                val byteArray = stream.toByteArray()
                
                val requestFile = RequestBody.create(MediaType.parse("image/jpeg"), byteArray)
                val imagePart = MultipartBody.Part.createFormData("anh_bang_chung", "pod_${stopId}.jpg", requestFile)
                val statusPart = RequestBody.create(MediaType.parse("text/plain"), newStatus)
                val notePart = note?.let { RequestBody.create(MediaType.parse("text/plain"), it) }
                
                RetrofitClient.apiService.updateStopStatusWithImage(stopId, statusPart, notePart, imagePart)
            } else {
                val statusData = mutableMapOf("trang_thai" to newStatus)
                note?.let { statusData["ghi_chu"] = it }
                RetrofitClient.apiService.updateStopStatus(stopId, statusData)
            }
            
            val currentRoute = _routeState.value
            val updatedStops = currentRoute.stops.map { stop ->
                if (stop.id == stopId) stop.copy(trangThai = newStatus, ghiChu = note ?: stop.ghiChu) else stop
            }
            _routeState.value = currentRoute.copy(stops = updatedStops)
        } catch (e: Exception) {
            e.printStackTrace()
            throw e
        }
    }
}
