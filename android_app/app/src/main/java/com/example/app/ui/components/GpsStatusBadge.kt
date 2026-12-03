package com.example.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.app.ui.theme.Emerald500
import com.example.app.ui.theme.GpsBannerBg
import com.example.app.ui.theme.GpsBannerBorder

@Composable
fun GpsStatusBadge(
    modifier: Modifier = Modifier,
    statusText: String = "🟢 GPS Tracking đang theo dõi vị trí xe thời gian thực"
) {
    Box(
        modifier = modifier
            .fillMaxWidth()
            .background(GpsBannerBg, RoundedCornerShape(8.dp))
            .border(1.dp, GpsBannerBorder, RoundedCornerShape(8.dp))
            .padding(8.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = statusText,
            color = Emerald500,
            fontSize = 11.sp,
            fontWeight = FontWeight.Bold
        )
    }
}
