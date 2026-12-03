package com.example.app.ui.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.model.LoginResponse
import com.example.app.data.repository.AuthRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class LoginViewModel(private val repository: AuthRepository = AuthRepository()) : ViewModel() {
    val authState: StateFlow<LoginResponse?> = repository.authState

    private val _username = MutableStateFlow("driver_1")
    val username: StateFlow<String> = _username.asStateFlow()

    private val _password = MutableStateFlow("123456")
    val password: StateFlow<String> = _password.asStateFlow()

    private val _isLoggedIn = MutableStateFlow(false)
    val isLoggedIn: StateFlow<Boolean> = _isLoggedIn.asStateFlow()

    private val _isLoading = MutableStateFlow(false)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    private val _error = MutableStateFlow<String?>(null)
    val error: StateFlow<String?> = _error.asStateFlow()

    fun onUsernameChange(newVal: String) {
        _username.value = newVal
        _error.value = null
    }

    fun onPasswordChange(newVal: String) {
        _password.value = newVal
        _error.value = null
    }

    fun login(onSuccess: (LoginResponse) -> Unit) {
        if (_username.value.isBlank() || _password.value.isBlank()) {
            _error.value = "Vui lòng nhập đầy đủ thông tin"
            return
        }

        viewModelScope.launch {
            _isLoading.value = true
            _error.value = null
            try {
                val response = repository.login(_username.value, _password.value)
                _isLoggedIn.value = true
                onSuccess(response)
            } catch (e: Exception) {
                _error.value = "Đăng nhập thất bại: ${e.message}"
            } finally {
                _isLoading.value = false
            }
        }
    }

    fun logout() {
        repository.logout()
        _isLoggedIn.value = false
    }
}
