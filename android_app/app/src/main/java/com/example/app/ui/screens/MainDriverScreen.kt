package com.example.app.ui.screens

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.example.app.data.model.StopItem
import com.example.app.data.repository.DriverRepository
import com.example.app.ui.theme.*
import com.example.app.ui.viewmodel.LoginViewModel
import com.example.app.ui.viewmodel.MapNavigationViewModel
import com.example.app.ui.viewmodel.StopsListViewModel
import com.example.app.utils.LocationHelper

@Composable
fun MainDriverScreen() {
    val context = LocalContext.current
    val locationHelper = remember(context.applicationContext) { LocationHelper(context.applicationContext) }
    val repository = remember { DriverRepository() }
    val loginViewModel = remember { LoginViewModel() }
    val mapViewModel = remember { MapNavigationViewModel(repository) }
    val stopsViewModel = remember { StopsListViewModel(repository) }

    val authState by loginViewModel.authState.collectAsState()
    val isGpsTracking by mapViewModel.isGpsTracking.collectAsState()
    var selectedTab by remember { mutableIntStateOf(0) }
    var stopToConfirm by remember { mutableStateOf<StopItem?>(null) }
    var showLogoutDialog by remember { mutableStateOf(false) }
    val hasLocationPermission = remember { mutableStateOf(context.hasFineLocationPermission()) }
    val permissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission()
    ) { granted ->
        hasLocationPermission.value = granted
    }

    LaunchedEffect(isGpsTracking) {
        if (isGpsTracking && !hasLocationPermission.value) {
            permissionLauncher.launch(Manifest.permission.ACCESS_FINE_LOCATION)
        }
    }

    LaunchedEffect(isGpsTracking, hasLocationPermission.value) {
        if (!isGpsTracking || !hasLocationPermission.value) return@LaunchedEffect
        locationHelper.locationUpdates(intervalMs = 2000L).collect { location ->
            mapViewModel.onDeviceLocation(location)
        }
    }

    AppTheme {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(Slate900)
        ) {
            if (authState == null) {
                LoginScreen(
                    viewModel = loginViewModel,
                    onLoginSuccess = { loginResp ->
                        selectedTab = 0
                        loginResp.tai_xe_id?.let { mapViewModel.fetchRoute(it) }
                    }
                )
            } else {
                Scaffold(
                    bottomBar = {
                        if (stopToConfirm == null) {
                            NavigationBar(
                                containerColor = Slate800,
                                contentColor = Sky400,
                                tonalElevation = 8.dp
                            ) {
                                NavigationBarItem(
                                    selected = selectedTab == 0,
                                    onClick = { selectedTab = 0 },
                                    icon = { Icon(Icons.Default.LocationOn, contentDescription = "Lộ trình & Bản đồ") },
                                    label = { Text("Lộ trình & Bản đồ", fontWeight = FontWeight.Bold) },
                                    colors = NavigationBarItemDefaults.colors(
                                        selectedIconColor = Color.White,
                                        selectedTextColor = Sky400,
                                        indicatorColor = Blue600,
                                        unselectedIconColor = Slate400,
                                        unselectedTextColor = Slate400
                                    )
                                )
                                NavigationBarItem(
                                    selected = selectedTab == 1,
                                    onClick = { selectedTab = 1 },
                                    icon = { Icon(Icons.Default.List, contentDescription = "Danh sách đơn hàng") },
                                    label = { Text("Danh sách đơn hàng", fontWeight = FontWeight.Bold) },
                                    colors = NavigationBarItemDefaults.colors(
                                        selectedIconColor = Color.White,
                                        selectedTextColor = Sky400,
                                        indicatorColor = Blue600,
                                        unselectedIconColor = Slate400,
                                        unselectedTextColor = Slate400
                                    )
                                )
                            }
                        }
                    },
                    containerColor = Slate900
                ) { innerPadding ->
                    Box(modifier = Modifier.padding(innerPadding)) {
                        if (stopToConfirm != null) {
                            DeliveryConfirmationScreen(
                                stop = stopToConfirm!!,
                                onComplete = { image ->
                                    mapViewModel.completeDelivery(stopToConfirm!!.id, image)
                                    stopToConfirm = null
                                    selectedTab = 0
                                },
                                onFailure = { image, reason ->
                                    mapViewModel.failDelivery(stopToConfirm!!.id, reason, image)
                                    stopToConfirm = null
                                    selectedTab = 0
                                },
                                onCancel = {
                                    stopToConfirm = null
                                }
                            )
                        } else if (selectedTab == 0) {
                            MapNavigationScreen(
                                viewModel = mapViewModel,
                                driverName = authState?.ho_ten ?: "Tài xế",
                                driverVehiclePlate = authState?.xe_bien_so,
                                onLogout = { showLogoutDialog = true },
                                onNavigateToConfirmation = {
                                    stopToConfirm = mapViewModel.getNextUpcomingStop()
                                }
                            )
                        } else {
                            StopsListScreen(
                                viewModel = stopsViewModel,
                                driverName = authState?.ho_ten ?: "Tài xế",
                                driverVehiclePlate = authState?.xe_bien_so,
                                isGpsTracking = isGpsTracking,
                                onLogout = { showLogoutDialog = true },
                                onNavigateToConfirmation = { stop ->
                                    stopToConfirm = stop
                                }
                            )
                        }
                    }
                }
            }

            if (showLogoutDialog) {
                AlertDialog(
                    onDismissRequest = { showLogoutDialog = false },
                    containerColor = Slate800,
                    titleContentColor = Color.White,
                    textContentColor = Slate300,
                    shape = RoundedCornerShape(16.dp),
                    title = {
                        Text(text = "Đăng xuất", fontWeight = FontWeight.Bold)
                    },
                    text = {
                        Text(text = "Bạn có chắc chắn muốn đăng xuất khỏi ứng dụng không?")
                    },
                    confirmButton = {
                        Button(
                            onClick = {
                                showLogoutDialog = false
                                mapViewModel.stopGpsTracking()
                                loginViewModel.logout()
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = Red500),
                            shape = RoundedCornerShape(8.dp)
                        ) {
                            Text(text = "Đăng xuất", color = Color.White, fontWeight = FontWeight.Bold)
                        }
                    },
                    dismissButton = {
                        TextButton(onClick = { showLogoutDialog = false }) {
                            Text(text = "Hủy", color = Slate400, fontWeight = FontWeight.Bold)
                        }
                    }
                )
            }
        }
    }
}

private fun Context.hasFineLocationPermission(): Boolean {
    return ContextCompat.checkSelfPermission(
        this,
        Manifest.permission.ACCESS_FINE_LOCATION
    ) == PackageManager.PERMISSION_GRANTED
}
