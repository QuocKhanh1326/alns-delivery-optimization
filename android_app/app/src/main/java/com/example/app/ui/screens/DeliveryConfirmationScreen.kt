package com.example.app.ui.screens

import android.graphics.Bitmap
import android.provider.MediaStore
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.app.data.model.StopItem
import com.example.app.ui.theme.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DeliveryConfirmationScreen(
    stop: StopItem,
    onComplete: (Bitmap?) -> Unit,
    onFailure: (Bitmap?, String) -> Unit,
    onCancel: () -> Unit
) {
    var isCollected by remember { mutableStateOf(false) }
    var note by remember { mutableStateOf("") }
    var capturedImage by remember { mutableStateOf<Bitmap?>(null) }
    
    var showFailureDialog by remember { mutableStateOf(false) }
    val failureReasons = listOf(
        "Khách không nghe máy (gọi 3 lần)",
        "Hẹn giao lại ngày sau",
        "Sai địa chỉ / Không tìm thấy địa chỉ",
        "Khách từ chối nhận hàng (Boom)",
        "Hàng hóa bị hư hỏng"
    )
    
    val isCod = stop.phuongThucThanhToan == "COD"
    val canComplete = capturedImage != null && (if (isCod) isCollected else true)
    val canFail = capturedImage != null

    val cameraLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == android.app.Activity.RESULT_OK) {
            val bitmap = result.data?.extras?.get("data") as? Bitmap
            capturedImage = bitmap
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Slate900)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text(
            text = "XÁC NHẬN GIAO HÀNG",
            color = Color.White,
            fontSize = 20.sp,
            fontWeight = FontWeight.Bold,
            modifier = Modifier.fillMaxWidth(),
            textAlign = TextAlign.Center
        )

        HorizontalDivider(color = Slate800, thickness = 1.dp)

        Text(text = "Ảnh bằng chứng", color = Slate400, fontSize = 14.sp)

        capturedImage?.let { bitmap ->
            Image(
                bitmap = bitmap.asImageBitmap(),
                contentDescription = "Preview",
                modifier = Modifier
                    .fillMaxWidth()
                    .height(180.dp)
                    .clip(RoundedCornerShape(8.dp))
                    .background(Slate800),
                contentScale = ContentScale.Crop
            )
        }

        Button(
            onClick = {
                val intent = android.content.Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                cameraLauncher.launch(intent)
            },
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp),
            shape = RoundedCornerShape(8.dp),
            colors = ButtonDefaults.buttonColors(containerColor = Slate800)
        ) {
            Text(text = "Chụp ảnh", color = Sky400, fontWeight = FontWeight.Bold)
        }

        HorizontalDivider(color = Slate800, thickness = 1.dp)

        Text(text = "Thanh toán", color = Slate400, fontSize = 14.sp)
        
        if (isCod) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Slate800, RoundedCornerShape(8.dp))
                    .padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = Modifier
                            .background(Amber500.copy(alpha = 0.1f), RoundedCornerShape(4.dp))
                            .padding(horizontal = 8.dp, vertical = 4.dp)
                    ) {
                        Text(text = "COD", color = Amber500, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    }
                    Text(
                        text = "${String.format("%,.0f", stop.cod)} đ",
                        color = Amber500,
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
                
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { isCollected = !isCollected }
                ) {
                    Checkbox(
                        checked = isCollected,
                        onCheckedChange = { isCollected = it },
                        modifier = Modifier.offset(x = (-12).dp),
                        colors = CheckboxDefaults.colors(
                            checkedColor = Emerald500,
                            uncheckedColor = Slate400,
                            checkmarkColor = Color.White
                        )
                    )
                    Text(
                        text = "Đã thu đủ tiền",
                        color = if (isCollected) Emerald500 else Slate400,
                        fontSize = 13.sp,
                        modifier = Modifier.offset(x = (-12).dp)
                    )
                }
            }
        } else {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Slate800, RoundedCornerShape(8.dp))
                    .padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Box(
                    modifier = Modifier
                        .background(Emerald500.copy(alpha = 0.1f), RoundedCornerShape(4.dp))
                        .padding(horizontal = 8.dp, vertical = 4.dp)
                ) {
                    Text(text = "ONLINE", color = Emerald500, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                }
                Text(
                    text = "Đã thanh toán Online - Không cần thu tiền",
                    color = Slate300,
                    fontSize = 13.sp
                )
            }
        }

        HorizontalDivider(color = Slate800, thickness = 1.dp)

        Text(text = "Ghi chú", color = Slate400, fontSize = 14.sp)
        OutlinedTextField(
            value = note,
            onValueChange = { note = it },
            modifier = Modifier
                .fillMaxWidth()
                .height(100.dp),
            placeholder = { Text("Nhập ghi chú...", color = Slate700) },
            colors = TextFieldDefaults.colors(
                focusedIndicatorColor = Sky400,
                unfocusedIndicatorColor = Slate800,
                cursorColor = Sky400,
                focusedContainerColor = Slate800,
                unfocusedContainerColor = Slate800,
                focusedTextColor = Color.White,
                unfocusedTextColor = Color.White
            ),
            shape = RoundedCornerShape(8.dp)
        )

        Spacer(modifier = Modifier.weight(1f))

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Button(
                onClick = { showFailureDialog = true },
                enabled = capturedImage != null,
                modifier = Modifier
                    .weight(1f)
                    .height(48.dp),
                shape = RoundedCornerShape(8.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Red500,
                    disabledContainerColor = Slate800
                )
            ) {
                Text(
                    text = "BÁO THẤT BẠI", 
                    color = if (capturedImage != null) Color.White else Slate400, 
                    fontWeight = FontWeight.Bold,
                    fontSize = 13.sp
                )
            }

            Button(
                onClick = { onComplete(capturedImage) },
                enabled = canComplete,
                modifier = Modifier
                    .weight(1f)
                    .height(48.dp),
                shape = RoundedCornerShape(8.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Blue600,
                    disabledContainerColor = Slate800
                )
            ) {
                Text(
                    text = "HOÀN THÀNH", 
                    color = if (canComplete) Color.White else Slate400, 
                    fontWeight = FontWeight.Bold,
                    fontSize = 13.sp
                )
            }
        }
        
        TextButton(
            onClick = onCancel,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(text = "Quay lại bản đồ", color = Slate400, fontSize = 14.sp)
        }
    }

    if (showFailureDialog) {
        AlertDialog(
            onDismissRequest = { showFailureDialog = false },
            containerColor = Slate800,
            titleContentColor = Color.White,
            textContentColor = Slate300,
            title = { Text("Chọn lý do thất bại", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    failureReasons.forEach { reason ->
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable { 
                                    showFailureDialog = false
                                    onFailure(capturedImage, reason + (if(note.isNotBlank()) ": $note" else ""))
                                }
                                .padding(vertical = 12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text(text = reason, fontSize = 15.sp)
                        }
                        HorizontalDivider(color = Slate700, thickness = 0.5.dp)
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { showFailureDialog = false }) {
                    Text("Đóng", color = Sky400)
                }
            }
        )
    }
}
