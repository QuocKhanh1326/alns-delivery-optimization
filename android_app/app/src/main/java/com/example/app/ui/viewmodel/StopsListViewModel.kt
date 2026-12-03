package com.example.app.ui.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.model.RouteSummary
import com.example.app.data.repository.DriverRepository
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

class StopsListViewModel(
    private val repository: DriverRepository
) : ViewModel() {

    val routeState: StateFlow<RouteSummary> = repository.routeState

    fun updateStatus(stopId: Int, newStatus: String) {
        viewModelScope.launch {
            try {
                repository.updateStopStatus(stopId, newStatus)
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }
}
