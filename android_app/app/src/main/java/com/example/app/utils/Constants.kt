package com.example.app.utils

object Constants {
    private const val CURRENT_IP = "10.0.2.2"

    const val BASE_URL = "http://${CURRENT_IP}:8000/api/"
    const val WS_URL = "ws://${CURRENT_IP}:8000/ws/gps/"
}
