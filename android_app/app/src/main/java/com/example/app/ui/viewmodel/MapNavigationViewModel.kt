package com.example.app.ui.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.model.LocationData
import com.example.app.data.model.RouteSummary
import com.example.app.data.model.StopItem
import com.example.app.data.network.WebSocketClient
import com.example.app.data.repository.DriverRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class MapNavigationViewModel(
    private val repository: DriverRepository,
    private val webSocketClient: WebSocketClient = WebSocketClient.getInstance()
) : ViewModel() {

    val routeState: StateFlow<RouteSummary> = repository.routeState
    private var currentDriverId: Int? = null

    private val _isLoading = MutableStateFlow(false)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    private val _showWelcomeDialog = MutableStateFlow(true)
    val showWelcomeDialog: StateFlow<Boolean> = _showWelcomeDialog.asStateFlow()

    private val _isGpsTracking = MutableStateFlow(false)
    val isGpsTracking: StateFlow<Boolean> = _isGpsTracking.asStateFlow()

    private val _latestDriverLocation = MutableStateFlow<LocationData?>(null)
    val latestDriverLocation: StateFlow<LocationData?> = _latestDriverLocation.asStateFlow()

    private var simulationJob: kotlinx.coroutines.Job? = null

    init {
        viewModelScope.launch {
            routeState.collect { route ->
                val isTrackingActive = route.stops.any { it.trangThai == "DANG_GIAO" || it.trangThai == "DA_DEN" }
                
                if (isTrackingActive) {
                    if (!_isGpsTracking.value) {
                        android.util.Log.d("GPS_DEBUG", "Bật GPS Tracking...")
                        startGpsTracking()
                    }
                } else {
                    if (_isGpsTracking.value) {
                        android.util.Log.d("GPS_DEBUG", "Dừng GPS Tracking...")
                        stopGpsTracking()
                    }
                }
            }
        }
    }

    fun dismissWelcomeDialog() {
        _showWelcomeDialog.value = false
    }

    fun fetchRoute(driverId: Int) {
        currentDriverId = driverId
        viewModelScope.launch {
            _isLoading.value = true
            try {
                repository.fetchRouteFromPostgres(driverId)
            } catch (e: Exception) {
                e.printStackTrace()
            } finally {
                _isLoading.value = false
            }
        }
    }

    fun refreshRoute() {
        currentDriverId?.let { fetchRoute(it) }
    }

    fun getNextUpcomingStop(): StopItem? {
        val terminalStatuses = listOf("DA_GIAO", "THAT_BAI")
        return routeState.value.stops.firstOrNull { it.trangThai !in terminalStatuses }
    }

    fun handlePrimaryButtonClick(stop: StopItem, onNavigateToConfirmation: () -> Unit) {
        viewModelScope.launch {
            try {
                when (stop.trangThai) {
                    "CHO_GIAO" -> {
                        repository.updateStopStatus(stop.id, "DANG_GIAO")
                        startSimulationForStop(stop)
                    }
                    "DANG_GIAO" -> {
                        stopSimulation()
                        repository.updateStopStatus(stop.id, "DA_DEN")
                        onNavigateToConfirmation()
                    }
                    "DA_DEN" -> {
                        stopSimulation()
                        onNavigateToConfirmation()
                    }
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    private fun haversineMeters(lat1: Double, lng1: Double, lat2: Double, lng2: Double): Double {
        val r = 6371000.0
        val phi1 = Math.toRadians(lat1)
        val phi2 = Math.toRadians(lat2)
        val dPhi = Math.toRadians(lat2 - lat1)
        val dLambda = Math.toRadians(lng2 - lng1)
        val a = Math.sin(dPhi / 2.0) * Math.sin(dPhi / 2.0) +
                Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLambda / 2.0) * Math.sin(dLambda / 2.0)
        return 2.0 * r * Math.atan2(Math.sqrt(a), Math.sqrt(1.0 - a))
    }

    private suspend fun fetchOsrmPoints(
        startLat: Double, 
        startLng: Double, 
        endLat: Double, 
        endLng: Double
    ): List<Pair<Double, Double>> {
        return kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
            val rawPoints = mutableListOf<Pair<Double, Double>>()
            try {
                val urlStr = String.format(
                    java.util.Locale.US,
                    "https://router.project-osrm.org/route/v1/driving/%.6f,%.6f;%.6f,%.6f?overview=full&geometries=geojson",
                    startLng, startLat, endLng, endLat
                )
                val url = java.net.URL(urlStr)
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Android; Mobile)")
                conn.connectTimeout = 8000
                conn.readTimeout = 8000
                
                if (conn.responseCode == 200) {
                    val jsonStr = conn.inputStream.bufferedReader().use { it.readText() }
                    val root = org.json.JSONObject(jsonStr)
                    val routes = root.optJSONArray("routes")
                    if (routes != null && routes.length() > 0) {
                        val geom = routes.getJSONObject(0).optJSONObject("geometry")
                        val coords = geom?.optJSONArray("coordinates")
                        if (coords != null) {
                            for (i in 0 until coords.length()) {
                                val pt = coords.getJSONArray(i)
                                val lng = pt.getDouble(0)
                                val lat = pt.getDouble(1)
                                rawPoints.add(Pair(lat, lng))
                            }
                        }
                    }
                } else {
                    android.util.Log.e("OSRM_ERROR", "OSRM HTTP Status: ${conn.responseCode}")
                }
                conn.disconnect()
            } catch (e: Exception) {
                android.util.Log.e("OSRM_ERROR", "Lỗi tải OSRM: ${e.message}")
                e.printStackTrace()
            }

            android.util.Log.d("OSRM_SUCCESS", "Tải thành công ${rawPoints.size} điểm OSRM bám theo đường giao thông")

            if (rawPoints.isEmpty()) {
                rawPoints.add(Pair(startLat, startLng))
                rawPoints.add(Pair(endLat, endLng))
            }

            val densePoints = mutableListOf<Pair<Double, Double>>()
            val stepMeters = 35.0
            densePoints.add(rawPoints.first())

            for (i in 0 until rawPoints.size - 1) {
                val p1 = rawPoints[i]
                val p2 = rawPoints[i + 1]
                val dist = haversineMeters(p1.first, p1.second, p2.first, p2.second)
                if (dist > stepMeters) {
                    val numSubSteps = (dist / stepMeters).toInt()
                    for (k in 1..numSubSteps) {
                        val fraction = k.toDouble() / (numSubSteps + 1)
                        val subLat = p1.first + (p2.first - p1.first) * fraction
                        val subLng = p1.second + (p2.second - p1.second) * fraction
                        densePoints.add(Pair(subLat, subLng))
                    }
                }
                densePoints.add(p2)
            }
            densePoints
        }
    }

    fun startSimulationForStop(stop: StopItem) {
        stopSimulation()
        val stops = routeState.value.stops
        val previousStop = stops.lastOrNull { it.trangThai == "DA_GIAO" }
        val startLat = previousStop?.lat ?: 10.0299
        val startLng = previousStop?.lng ?: 105.7684
        val endLat = stop.lat
        val endLng = stop.lng

        startGpsTracking()

        simulationJob = viewModelScope.launch {
            android.util.Log.d("SIMULATION", "Bắt đầu chạy mô phỏng OSRM cho đơn #${stop.id} (${stop.khachHang})")
            val pathPoints = fetchOsrmPoints(startLat, startLng, endLat, endLng)
            
            val stepDelayMs = 80L

            for (point in pathPoints) {
                val loc = LocationData(point.first, point.second, System.currentTimeMillis())
                _latestDriverLocation.value = loc
                val driverId = currentDriverId
                if (driverId != null) {
                    webSocketClient.sendGpsLocation(driverId, loc)
                }
                kotlinx.coroutines.delay(stepDelayMs)
            }

            android.util.Log.d("SIMULATION", "Đã di chuyển tới điểm dừng #${stop.id}. Chuyển trạng thái sang ĐÃ ĐẾN (Đang phục vụ)")
            try {
                repository.updateStopStatus(stop.id, "DA_DEN")
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun stopSimulation() {
        simulationJob?.cancel()
        simulationJob = null
    }

    fun completeDelivery(stopId: Int, image: android.graphics.Bitmap? = null) {
        stopSimulation()
        viewModelScope.launch {
            try {
                repository.updateStopStatus(stopId, "DA_GIAO", image)
                currentDriverId?.let { repository.fetchRouteFromPostgres(it) }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun failDelivery(stopId: Int, reason: String, image: android.graphics.Bitmap? = null) {
        stopSimulation()
        viewModelScope.launch {
            try {
                repository.updateStopStatus(stopId, "THAT_BAI", image, reason)
                currentDriverId?.let { repository.fetchRouteFromPostgres(it) }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun startGpsTracking() {
        if (_isGpsTracking.value) return
        android.util.Log.d("GPS_DEBUG", "Connecting WebSocket...")
        webSocketClient.connectWebSocket()
        _isGpsTracking.value = true
    }

    fun onDeviceLocation(locationData: LocationData) {
        if (!_isGpsTracking.value) return
        if (simulationJob?.isActive == true) return

        val driverId = currentDriverId
        if (driverId == null) {
            android.util.Log.e("GPS_DEBUG", "Cannot send GPS: currentDriverId is NULL")
            return
        }
        android.util.Log.d("GPS_DEBUG", "Sending GPS: lat=${locationData.latitude}, lng=${locationData.longitude}")
        _latestDriverLocation.value = locationData
        webSocketClient.sendGpsLocation(driverId, locationData)
    }

    fun stopGpsTracking() {
        stopSimulation()
        if (!_isGpsTracking.value) return
        _isGpsTracking.value = false
        webSocketClient.disconnect()
    }

    override fun onCleared() {
        stopGpsTracking()
        super.onCleared()
    }
}
