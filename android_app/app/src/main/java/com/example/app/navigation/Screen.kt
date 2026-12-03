package com.example.app.navigation

sealed class Screen(val route: String) {
    object Login : Screen("login")
    object MainDriver : Screen("main_driver")
}
