package com.example.app.data.model

data class AuthResponse(
    val token: String,
    val driverId: String,
    val driverName: String,
    val vehiclePlate: String
)
