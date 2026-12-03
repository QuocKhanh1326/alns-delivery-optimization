package com.example.app.ui.screens

import android.content.Intent
import android.net.Uri
import android.webkit.*
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.example.app.data.model.StopItem
import com.example.app.ui.components.RouteSummaryHeader
import com.example.app.ui.theme.*
import com.example.app.ui.viewmodel.MapNavigationViewModel
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MapNavigationScreen(
    viewModel: MapNavigationViewModel,
    driverName: String,
    driverVehiclePlate: String? = null,
    onLogout: () -> Unit,
    onNavigateToConfirmation: () -> Unit
) {
    val context = LocalContext.current
    val route by viewModel.routeState.collectAsState()
    val latestDriverLocation by viewModel.latestDriverLocation.collectAsState()
    val nextStop = viewModel.getNextUpcomingStop()
    val completedStopsCount = route.stops.count { it.trangThai == "DA_GIAO" }
    val isGpsTracking by viewModel.isGpsTracking.collectAsState()
    val mapWebViewRef = remember { mutableStateOf<WebView?>(null) }
    val previousStop = remember(route.stops) {
        route.stops.lastOrNull { it.trangThai == "DA_GIAO" }
    }
    val depotLat = 10.0299
    val depotLng = 105.7684

    val legStartLat = previousStop?.lat ?: depotLat
    val legStartLng = previousStop?.lng ?: depotLng
    val legEndLat = nextStop?.lat ?: depotLat
    val legEndLng = nextStop?.lng ?: depotLng

    val vehicleDisplayPlate = remember(route.xeBienSo, driverVehiclePlate) {
        if (route.xeBienSo.isBlank() || route.xeBienSo == "N/A") driverVehiclePlate ?: "N/A" else route.xeBienSo
    }

    val scaffoldState = rememberBottomSheetScaffoldState()
    val mapHtml = remember(previousStop?.id, nextStop?.id, legStartLat, legStartLng, legEndLat, legEndLng, driverName) {
        getFocusedLeafletMapHtml(
            activeStop = nextStop,
            startLat = legStartLat,
            startLng = legStartLng,
            endLat = legEndLat,
            endLng = legEndLng,
            routeStops = route.stops,
            driverName = driverName
        )
    }

    LaunchedEffect(Unit) {
        viewModel.refreshRoute()
    }

    LaunchedEffect(latestDriverLocation?.latitude, latestDriverLocation?.longitude) {
        val location = latestDriverLocation ?: return@LaunchedEffect
        val lat = String.format(Locale.US, "%.6f", location.latitude)
        val lng = String.format(Locale.US, "%.6f", location.longitude)
        mapWebViewRef.value?.evaluateJavascript("window.updateDriverLocation($lat, $lng);", null)
    }

    Box(modifier = Modifier.fillMaxSize().background(Slate900)) {
        BottomSheetScaffold(
            scaffoldState = scaffoldState,
            sheetPeekHeight = if (nextStop != null) 135.dp else 0.dp,
            sheetContainerColor = Slate800,
            sheetContentColor = Color.White,
            sheetDragHandle = { if (nextStop != null) BottomSheetDefaults.DragHandle(color = Slate400) },
            sheetShape = RoundedCornerShape(topStart = 24.dp, topEnd = 24.dp),
            containerColor = Color.Transparent,
            sheetContent = {
                if (nextStop != null) {
                    Column(
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                Box(modifier = Modifier.background(Blue600, RoundedCornerShape(6.dp)).padding(horizontal = 8.dp, vertical = 3.dp)) {
                                    Text(text = "Điểm giao #${nextStop.thuTu}", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                                }
                                Text(text = "(${completedStopsCount + 1}/${route.stops.size})", color = Slate400, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                            }
                            Text(text = "${nextStop.readyTime} - ${nextStop.dueDate}", color = Amber500, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        }

                        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Text(text = nextStop.khachHang, color = Color.White, fontSize = 16.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                            if (nextStop.cod > 0) {
                                Box(modifier = Modifier.background(CodBoxBg, RoundedCornerShape(6.dp)).border(1.dp, CodBoxBorder, RoundedCornerShape(6.dp)).padding(horizontal = 8.dp, vertical = 3.dp)) {
                                    Text(text = "COD ${String.format(Locale.US, "%,.0f", nextStop.cod)} đ", color = Amber500, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }

                        Text(text = nextStop.diaChi, color = Slate300, fontSize = 14.sp, maxLines = 2)

                        Row(modifier = Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 20.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = { context.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:${nextStop.soDienThoai}"))) }, modifier = Modifier.weight(1f).height(44.dp), shape = RoundedCornerShape(8.dp), colors = ButtonDefaults.buttonColors(containerColor = Slate700)) {
                                Text(text = "GỌI KHÁCH", fontSize = 13.sp, fontWeight = FontWeight.Bold)
                            }
                            Button(onClick = { viewModel.handlePrimaryButtonClick(nextStop, onNavigateToConfirmation) }, modifier = Modifier.weight(1.3f).height(44.dp), shape = RoundedCornerShape(8.dp), colors = ButtonDefaults.buttonColors(containerColor = if (nextStop.trangThai == "CHO_GIAO") Blue600 else Emerald500)) {
                                Text(text = if (nextStop.trangThai == "CHO_GIAO") "BẮT ĐẦU ĐI" else "XÁC NHẬN", fontSize = 13.sp, color = Color.White, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
        ) { _ ->
            Box(modifier = Modifier.fillMaxSize()) {
                AndroidView(
                    factory = { ctx ->
                        WebView(ctx).apply {
                            mapWebViewRef.value = this
                            layoutParams = android.view.ViewGroup.LayoutParams(
                                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                                android.view.ViewGroup.LayoutParams.MATCH_PARENT
                            )
                            settings.apply {
                                javaScriptEnabled = true
                                domStorageEnabled = true
                                databaseEnabled = true
                                mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
                                userAgentString = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
                            }
                            webViewClient = object : WebViewClient() {
                                override fun onPageFinished(view: WebView?, url: String?) {
                                    super.onPageFinished(view, url)
                                    latestDriverLocation?.let { location ->
                                        val lat = String.format(Locale.US, "%.6f", location.latitude)
                                        val lng = String.format(Locale.US, "%.6f", location.longitude)
                                        view?.evaluateJavascript("window.updateDriverLocation($lat, $lng);", null)
                                    }
                                }

                                override fun onReceivedError(
                                    view: WebView?,
                                    errorCode: Int,
                                    description: String?,
                                    failingUrl: String?
                                ) {
                                    android.util.Log.e("WEBVIEW_ERROR", "Lỗi tải trang: $description | URL: $failingUrl")
                                }

                                override fun onReceivedError(
                                    view: WebView?,
                                    request: WebResourceRequest?,
                                    error: WebResourceError?
                                ) {
                                    android.util.Log.e("WEBVIEW_ERROR", "Lỗi tải: ${error?.description} | URL: ${request?.url}")
                                }
                            }

                            webChromeClient = object : WebChromeClient() {
                                override fun onConsoleMessage(consoleMessage: ConsoleMessage): Boolean {
                                    android.util.Log.d(
                                        "WEBVIEW_LOG",
                                        "${consoleMessage.message()} -- Line ${consoleMessage.lineNumber()} of ${consoleMessage.sourceId()}"
                                    )
                                    return true
                                }
                            }

                            loadDataWithBaseURL(null, mapHtml, "text/html", "UTF-8", null)
                        }
                    },
                    update = { webView ->
                        val currentId = nextStop?.id ?: -1
                        val lastId = webView.getTag(-1) as? Int ?: -999
                        if (lastId != currentId) {
                            webView.setTag(-1, currentId)
                            webView.loadDataWithBaseURL(null, mapHtml, "text/html", "UTF-8", null)
                        }

                        latestDriverLocation?.let { location ->
                            val lat = String.format(Locale.US, "%.6f", location.latitude)
                            val lng = String.format(Locale.US, "%.6f", location.longitude)
                            webView.evaluateJavascript("window.updateDriverLocation($lat, $lng);", null)
                        }
                    },
                    modifier = Modifier.fillMaxSize()
                )

                Box(modifier = Modifier.fillMaxWidth().padding(12.dp).align(Alignment.TopCenter)) {
                    RouteSummaryHeader(
                        driverName = driverName,
                        vehiclePlate = vehicleDisplayPlate,
                        totalDistance = route.tongQuangDuong,
                        completedStops = completedStopsCount,
                        totalStops = route.stops.size,
                        isGpsTracking = isGpsTracking,
                        onLogout = onLogout
                    )
                }

                Column(
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(top = 115.dp, end = 14.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    FloatingActionButton(
                        onClick = {
                            mapWebViewRef.value?.evaluateJavascript("window.zoomIn();", null)
                        },
                        modifier = Modifier.size(44.dp),
                        containerColor = Slate800,
                        contentColor = Color.White,
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text(text = "+", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color.White)
                    }

                    FloatingActionButton(
                        onClick = {
                            mapWebViewRef.value?.evaluateJavascript("window.zoomOut();", null)
                        },
                        modifier = Modifier.size(44.dp),
                        containerColor = Slate800,
                        contentColor = Color.White,
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text(text = "−", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color.White)
                    }

                    FloatingActionButton(
                        onClick = {
                            mapWebViewRef.value?.evaluateJavascript("window.centerOnDriver();", null)
                        },
                        modifier = Modifier.size(44.dp),
                        containerColor = Slate800,
                        contentColor = Sky400,
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        androidx.compose.foundation.Canvas(modifier = Modifier.size(20.dp)) {
                            val radius = size.minDimension / 2
                            val cx = size.width / 2
                            val cy = size.height / 2
                            drawCircle(color = Sky400, radius = radius * 0.65f, style = androidx.compose.ui.graphics.drawscope.Stroke(width = 2.dp.toPx()))
                            drawCircle(color = Sky400, radius = radius * 0.25f)
                            drawLine(color = Sky400, start = androidx.compose.ui.geometry.Offset(cx, 0f), end = androidx.compose.ui.geometry.Offset(cx, cy - radius * 0.35f), strokeWidth = 2.dp.toPx())
                            drawLine(color = Sky400, start = androidx.compose.ui.geometry.Offset(cx, cy + radius * 0.35f), end = androidx.compose.ui.geometry.Offset(cx, size.height), strokeWidth = 2.dp.toPx())
                            drawLine(color = Sky400, start = androidx.compose.ui.geometry.Offset(0f, cy), end = androidx.compose.ui.geometry.Offset(cx - radius * 0.35f, cy), strokeWidth = 2.dp.toPx())
                            drawLine(color = Sky400, start = androidx.compose.ui.geometry.Offset(cx + radius * 0.35f, cy), end = androidx.compose.ui.geometry.Offset(size.width, cy), strokeWidth = 2.dp.toPx())
                        }
                    }
                }
            }
        }
    }
}

private fun getFocusedLeafletMapHtml(
    activeStop: StopItem?,
    startLat: Double,
    startLng: Double,
    endLat: Double,
    endLng: Double,
    routeStops: List<StopItem>,
    driverName: String = "Tài xế"
): String {
    val startLatStr = String.format(Locale.US, "%.6f", startLat)
    val startLngStr = String.format(Locale.US, "%.6f", startLng)
    val endLatStr = String.format(Locale.US, "%.6f", endLat)
    val endLngStr = String.format(Locale.US, "%.6f", endLng)
    val depotLatStr = String.format(Locale.US, "%.6f", 10.0299)
    val depotLngStr = String.format(Locale.US, "%.6f", 105.7684)
    val activeStopLabel = activeStop?.let { "#${it.thuTu} ${it.khachHang}" } ?: "Bưu cục"
    val otherStopsJs = routeStops
        .filter { it.id != activeStop?.id }
        .joinToString(separator = "\n") { stop ->
            "L.circleMarker([${String.format(Locale.US, "%.6f", stop.lat)}, ${String.format(Locale.US, "%.6f", stop.lng)}], {radius: 4, color: '#64748b', fillColor: '#94a3b8', fillOpacity: 0.8, weight: 1}).addTo(map);"
        }

    return """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8"/>
            <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <style>
                html,body,#map{ height:100%; margin:0; background: #eee; }
            </style>
        </head>
        <body>
            <div id="map"></div>
            <script>
                console.log("WEBVIEW_LOG: JS START");
                try {
                    var map = L.map("map", { zoomControl: false, attributionControl: false }).setView([$startLatStr, $startLngStr], 13);
                    var driverMarker = null;
                    console.log("WEBVIEW_LOG: MAP CREATED");

                    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
                        maxZoom: 19
                    }).addTo(map);
                    console.log("WEBVIEW_LOG: TILE ADDED");

                    var driverIcon = L.divIcon({
                        html: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 26" width="44" height="32" style="filter: drop-shadow(0 3px 5px rgba(0,0,0,0.5))"><line x1="1" y1="7" x2="6" y2="7" stroke="#ef4444" stroke-width="2" stroke-linecap="round"/><line x1="2.5" y1="11" x2="8" y2="11" stroke="#ef4444" stroke-width="2" stroke-linecap="round"/><rect x="8" y="3" width="10" height="8" rx="1.5" fill="#f59e0b" stroke="#d97706" stroke-width="0.8"/><path d="M8 3h10v2.5H8z" fill="#fbbf24"/><path d="M8 11h12c1 0 1.5.8 1.5 1.5H8V11z" fill="#1e293b"/><path d="M10 13.5h7c2 0 3.5 1.5 4 3.5h3.5c1 0 1.5.8 1 2l-1.5 2.5h-4" fill="none" stroke="#dc2626" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 13.5l2 7h9l2.5-4h-5.5" fill="#dc2626"/><path d="M22 8l-2.5 6M20 7h4" fill="none" stroke="#dc2626" stroke-width="2.2" stroke-linecap="round"/><circle cx="11" cy="20" r="3.5" fill="#0f172a" stroke="white" stroke-width="1.2"/><circle cx="11" cy="20" r="1.2" fill="#cbd5e1"/><circle cx="24.5" cy="20" r="3.5" fill="#0f172a" stroke="white" stroke-width="1.2"/><circle cx="24.5" cy="20" r="1.2" fill="#cbd5e1"/></svg>',
                        className: 'custom-leaflet-icon driver-moving-icon', iconSize: [44, 32], iconAnchor: [22, 16]
                    });
                    var driverMarker = L.marker([$startLatStr, $startLngStr], {icon: driverIcon}).addTo(map);
                    driverMarker.bindPopup("<b>Tài xế:</b> ${driverName}");

                    window.updateDriverLocation = function(targetLat, targetLng) {
                        if (!driverMarker) return;
                        var startLatLng = driverMarker.getLatLng();
                        var startLat = startLatLng.lat;
                        var startLng = startLatLng.lng;
                        if (Math.abs(startLat - targetLat) < 0.000001 && Math.abs(startLng - targetLng) < 0.000001) return;

                        var startTime = performance.now();
                        var duration = 260;

                        if (window.driverAnimId) {
                            cancelAnimationFrame(window.driverAnimId);
                        }

                        function animate(currentTime) {
                            var elapsed = currentTime - startTime;
                            var t = Math.min(elapsed / duration, 1);
                            var currentLat = startLat + (targetLat - startLat) * t;
                            var currentLng = startLng + (targetLng - startLng) * t;
                            
                            driverMarker.setLatLng([currentLat, currentLng]);

                            if (t < 1) {
                                window.driverAnimId = requestAnimationFrame(animate);
                            }
                        }
                        window.driverAnimId = requestAnimationFrame(animate);
                    };

                    window.centerOnDriver = function() {
                        if (!driverMarker) return;
                        var latLng = driverMarker.getLatLng();
                        map.setView(latLng, 16, { animate: true });
                    };
                    window.zoomIn = function() {
                        map.zoomIn();
                    };
                    window.zoomOut = function() {
                        map.zoomOut();
                    };

                    var depotIcon = L.divIcon({
                        html: '<svg viewBox="0 0 24 24" fill="#f59e0b" width="36" height="36" style="filter: drop-shadow(0 2px 6px rgba(0,0,0,0.5))"><path d="M12 2L2 12h3v8h14v-8h3L12 2z"/></svg>',
                        className: '', iconSize: [36, 36], iconAnchor: [18, 36]
                    });
                    L.marker([$depotLatStr, $depotLngStr], {icon: depotIcon}).addTo(map).bindPopup("Bưu cục Cần Thơ");

                    var stopIcon = L.divIcon({
                        html: '<svg viewBox="0 0 24 24" fill="#10b981" width="28" height="28" style="filter: drop-shadow(0 2px 6px rgba(0,0,0,0.35))"><circle cx="12" cy="12" r="9" stroke="white" stroke-width="2"/><circle cx="12" cy="12" r="3.5" fill="white"/></svg>',
                        className: '', iconSize: [24, 24], iconAnchor: [12, 12]
                    });
                    var stopMarker = L.marker([$endLatStr, $endLngStr], {icon: stopIcon}).addTo(map);
                    stopMarker.bindPopup("<b>${activeStopLabel}</b>").openPopup();

                    $otherStopsJs

                    var bounds = L.latLngBounds([[$startLatStr, $startLngStr], [$endLatStr, $endLngStr]]);
                    map.fitBounds(bounds, {padding: [70, 70]});

                    var osrmUrl = "https://router.project-osrm.org/route/v1/driving/" + $startLngStr + "," + $startLatStr + ";" + $endLngStr + "," + $endLatStr + "?overview=full&geometries=geojson";
                    fetch(osrmUrl)
                        .then(function(response) { return response.json(); })
                        .then(function(data) {
                            if (data.routes && data.routes[0]) {
                                var coords = data.routes[0].geometry.coordinates.map(function(c) {
                                    return [c[1], c[0]];
                                });
                                var polyline = L.polyline(coords, {
                                    color: '#3b82f6', 
                                    weight: 6, 
                                    opacity: 0.8,
                                    lineJoin: 'round'
                                }).addTo(map);
                                map.fitBounds(polyline.getBounds(), {padding: [70, 70]});
                                console.log("WEBVIEW_LOG: OSRM Path added");
                            }
                        })
                        .catch(function(err) { console.error("WEBVIEW_LOG OSRM ERROR: " + err); });

                    console.log("WEBVIEW_LOG: DONE");
                    
                    setTimeout(function() { map.invalidateSize(); }, 500);
                } catch (e) {
                    console.error("WEBVIEW_LOG ERROR: " + e.message);
                }
            </script>
        </body>
        </html>
    """.trimIndent()
}
