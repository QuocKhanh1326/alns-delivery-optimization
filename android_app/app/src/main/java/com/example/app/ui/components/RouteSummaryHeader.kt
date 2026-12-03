package com.example.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.app.ui.theme.*

@Composable
fun RouteSummaryHeader(
    driverName: String,
    vehiclePlate: String,
    totalDistance: Double,
    completedStops: Int,
    totalStops: Int,
    isGpsTracking: Boolean = false,
    onLogout: () -> Unit
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .background(Slate800, RoundedCornerShape(12.dp))
            .border(1.dp, CardBorderColor, RoundedCornerShape(12.dp))
            .padding(horizontal = 14.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column {
            Text(text = driverName, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text(
                text = "Xe $vehiclePlate • $totalDistance km • Đã giao $completedStops/$totalStops điểm",
                fontSize = 11.sp, color = Sky400, fontWeight = FontWeight.SemiBold
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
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
                .padding(horizontal = 10.dp, vertical = 4.dp)
        ) {
            Text(text = "Thoát", color = Red500, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
        }
    }
}
