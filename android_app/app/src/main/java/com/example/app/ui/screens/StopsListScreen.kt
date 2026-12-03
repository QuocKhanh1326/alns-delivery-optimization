package com.example.app.ui.screens

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.app.data.model.StopItem
import com.example.app.ui.components.StopCardItem
import com.example.app.ui.theme.*
import com.example.app.ui.viewmodel.StopsListViewModel

@Composable
fun StopsListScreen(
    viewModel: StopsListViewModel,
    driverName: String,
    driverVehiclePlate: String? = null,
    isGpsTracking: Boolean = false,
    onLogout: () -> Unit,
    onNavigateToConfirmation: (StopItem) -> Unit
) {
    val context = LocalContext.current
    val route by viewModel.routeState.collectAsState()
    val completedCount = route.stops.count { it.trangThai == "DA_GIAO" }

    val vehicleDisplayPlate = remember(route.xeBienSo, driverVehiclePlate) {
        if (route.xeBienSo.isBlank() || route.xeBienSo == "N/A") {
            driverVehiclePlate ?: "N/A"
        } else {
            route.xeBienSo
        }
    }

    Column(modifier = Modifier.fillMaxSize()) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(Slate800)
                .padding(horizontal = 16.dp, vertical = 14.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(text = driverName, fontSize = 15.sp, fontWeight = FontWeight.Bold, color = Color.White)
                Text(
                    text = "Xe $vehicleDisplayPlate • Đã giao $completedCount/${route.stops.size} điểm",
                    fontSize = 12.sp,
                    color = Sky400
                )
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 4.dp)) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .background(if (isGpsTracking) Emerald500 else Slate400, androidx.compose.foundation.shape.CircleShape)
                    )
                    Spacer(modifier = Modifier.width(4.dp))
                    Text(
                        text = "GPS Tracking",
                        fontSize = 10.sp,
                        color = if (isGpsTracking) Color.White else Slate400,
                        fontWeight = FontWeight.Bold
                    )
                }
            }
            Box(
                modifier = Modifier
                    .background(LogoutBg, RoundedCornerShape(6.dp))
                    .border(1.dp, LogoutBorder, RoundedCornerShape(6.dp))
                    .clickable { onLogout() }
                    .padding(horizontal = 12.dp, vertical = 6.dp)
            ) {
                Text(text = "Thoát", color = Red500, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
            }
        }

        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            item {
                Text(
                    text = "📋 DANH SÁCH ĐƠN HÀNG GIAO TRONG NGÀY",
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Bold,
                    color = Slate300
                )
            }

            items(route.stops) { stop ->
                StopCardItem(
                    stop = stop,
                    onStatusChange = { newStatus ->
                        if (newStatus == "DA_GIAO") {
                            onNavigateToConfirmation(stop)
                        } else {
                            viewModel.updateStatus(stop.id, newStatus)
                        }
                    },
                    onCallCustomer = {}
                )
            }
        }
    }
}
