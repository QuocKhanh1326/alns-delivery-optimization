package com.example.app.data.network

import android.util.Log
import com.example.app.data.model.LocationData
import com.example.app.utils.Constants
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class WebSocketClient private constructor() {

    companion object {
        @Volatile
        private var instance: WebSocketClient? = null

        fun getInstance(): WebSocketClient {
            return instance ?: synchronized(this) {
                instance ?: WebSocketClient().also { instance = it }
            }
        }
    }

    private val okHttpClient = OkHttpClient.Builder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .build()

    private var isConnected = false
    private var webSocket: WebSocket? = null

    fun connectWebSocket(url: String = Constants.WS_URL) {
        if (webSocket != null) return

        val request = Request.Builder().url(url).build()
        webSocket = okHttpClient.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                isConnected = true
                Log.d("GPS_WS", "WebSocket connected")
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                isConnected = false
                Log.e("GPS_WS", "WebSocket failure: ${t.message}")
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                isConnected = false
                this@WebSocketClient.webSocket = null
                Log.d("GPS_WS", "WebSocket closed: $code - $reason")
            }
        })
    }

    fun sendGpsLocation(driverId: Int, location: LocationData) {
        if (isConnected) {
            val payload = JSONObject().apply {
                put("type", "update_location")
                put("tai_xe_id", driverId)
                put("lat", location.latitude)
                put("lng", location.longitude)
                put("time", location.timestamp)
            }
            webSocket?.send(payload.toString())
        }
    }

    fun disconnect() {
        webSocket?.close(1000, "GPS tracking stopped")
        webSocket = null
        isConnected = false
    }
}
