package com.example.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.app.data.model.StopItem
import com.example.app.ui.theme.*

@Composable
fun StopCardItem(
    stop: StopItem,
    onStatusChange: (String) -> Unit,
    onCallCustomer: (String) -> Unit
) {
    val isDone = stop.trangThai == "DA_GIAO"

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .border(
                1.dp,
                if (isDone) Emerald500 else CardBorderColor,
                RoundedCornerShape(12.dp)
            ),
        shape = RoundedCornerShape(12.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (isDone) Slate800.copy(alpha = 0.6f) else Slate800
        )
    ) {
        Column(
            modifier = Modifier.padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .background(if (isDone) Emerald500 else Blue600, RoundedCornerShape(6.dp))
                        .padding(horizontal = 8.dp, vertical = 3.dp)
                ) {
                    Text(
                        text = "Điểm giao #${stop.thuTu}",
                        color = Color.White,
                        fontWeight = FontWeight.Bold,
                        fontSize = 11.sp
                    )
                }

                Text(
                    text = when (stop.trangThai) {
                        "CHO_GIAO" -> "⏳ CHỜ GIAO"
                        "DANG_GIAO" -> "ĐANG GIAO"
                        "DA_DEN" -> "ĐÃ ĐẾN NƠI"
                        "DA_GIAO" -> "ĐÃ GIAO"
                        else -> "KHÔNG THÀNH CÔNG"
                    },
                    color = if (isDone) Emerald500 else Sky400,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold
                )
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = stop.khachHang,
                    color = Color.White,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = "${stop.readyTime} - ${stop.dueDate}",
                    color = Amber500,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Bold
                )
            }

            Text(
                text = stop.diaChi,
                color = Slate300,
                fontSize = 12.sp,
                lineHeight = 16.sp,
                maxLines = 2
            )

            Row(
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "SĐT: ${stop.soDienThoai}",
                    color = Sky400,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold
                )
            }

            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                if (stop.phuongThucThanhToan == "COD") {
                    Box(
                        modifier = Modifier
                            .background(CodBoxBg, RoundedCornerShape(6.dp))
                            .border(1.dp, CodBoxBorder, RoundedCornerShape(6.dp))
                            .padding(horizontal = 8.dp, vertical = 3.dp)
                    ) {
                        Text(
                            text = "COD ${String.format("%,.0f", stop.cod)} đ",
                            color = Amber500,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                } else {
                    Box(
                        modifier = Modifier
                            .background(Emerald500.copy(alpha = 0.1f), RoundedCornerShape(6.dp))
                            .border(1.dp, Emerald500.copy(alpha = 0.3f), RoundedCornerShape(6.dp))
                            .padding(horizontal = 8.dp, vertical = 3.dp)
                    ) {
                        Text(
                            text = "ONLINE",
                            color = Emerald500,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
            }

            if (!isDone) {
                if (stop.trangThai == "DANG_GIAO") {
                    Spacer(modifier = Modifier.height(2.dp))
                    Button(
                        onClick = { onStatusChange("DA_DEN") },
                        modifier = Modifier.fillMaxWidth().height(38.dp),
                        shape = RoundedCornerShape(6.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Emerald500)
                    ) {
                        Text(text = "Đã đến nơi", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    }
                } else if (stop.trangThai == "DA_DEN") {
                    Spacer(modifier = Modifier.height(2.dp))
                    Button(
                        onClick = { onStatusChange("DA_GIAO") },
                        modifier = Modifier.fillMaxWidth().height(38.dp),
                        shape = RoundedCornerShape(6.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Emerald500)
                    ) {
                        Text(text = "Xác nhận giao", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    }
}
