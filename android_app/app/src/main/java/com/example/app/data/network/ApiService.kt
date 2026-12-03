package com.example.app.data.network

import com.example.app.data.model.LoginResponse
import com.example.app.data.model.RouteResponse
import com.example.app.data.model.StopItemResponse
import okhttp3.MultipartBody
import okhttp3.RequestBody
import retrofit2.http.*

interface ApiService {

    @POST("login/")
    suspend fun loginDriver(@Body credentials: Map<String, String>): LoginResponse

    @GET("lotrinh/")
    suspend fun getRoutes(@Query("tai_xe") driverId: Int): List<RouteResponse>

    @GET("diemdung/")
    suspend fun getStops(@Query("lo_trinh") routeId: Int): List<StopItemResponse>

    @PATCH("diemdung/{id}/")
    suspend fun updateStopStatus(
        @Path("id") stopId: Int,
        @Body statusData: Map<String, String>
    ): StopItemResponse

    @Multipart
    @PATCH("diemdung/{id}/")
    suspend fun updateStopStatusWithImage(
        @Path("id") stopId: Int,
        @Part("trang_thai") status: RequestBody,
        @Part("ghi_chu") note: RequestBody?,
        @Part image: MultipartBody.Part
    ): StopItemResponse
}
