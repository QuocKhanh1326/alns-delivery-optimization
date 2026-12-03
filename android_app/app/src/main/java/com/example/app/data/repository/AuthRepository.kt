package com.example.app.data.repository

import com.example.app.data.model.LoginResponse
import com.example.app.data.network.RetrofitClient
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

class AuthRepository {
    private val _authState = MutableStateFlow<LoginResponse?>(null)
    val authState: StateFlow<LoginResponse?> = _authState.asStateFlow()

    suspend fun login(username: String, password: String): LoginResponse {
        val credentials = mapOf("username" to username, "password" to password)
        val response = RetrofitClient.apiService.loginDriver(credentials)
        _authState.value = response
        return response
    }

    fun logout() {
        _authState.value = null
    }
}
