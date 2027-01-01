package com.snapval.app.viewmodel

import android.app.Application
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.snapval.app.SnapValApp
import com.snapval.app.data.ApiClient
import com.snapval.app.data.ItemCondition
import com.snapval.app.data.ScannedItemEntity
import com.snapval.app.data.ValuationResponse
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.UUID

data class UiState(
    val isLoading: Boolean = false,
    val errorMessage: String? = null,
    val lastPhotoUri: String? = null,
    val lastBarcode: String? = null,
    val valuation: ValuationResponse? = null
)

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val dao = (application as SnapValApp).database.scannedItemDao()

    private val _uiState = MutableStateFlow(UiState())
    val uiState: StateFlow<UiState> = _uiState.asStateFlow()

    val history: StateFlow<List<ScannedItemEntity>> = dao.observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    fun analyzePhoto(
        photoUri: Uri,
        barcode: String? = null,
        hint: String? = null,
        onComplete: () -> Unit = {}
    ) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(
                isLoading = true,
                errorMessage = null,
                lastPhotoUri = photoUri.toString(),
                lastBarcode = barcode
            )
            try {
                val bytes = withContext(Dispatchers.IO) {
                    getApplication<Application>().contentResolver
                        .openInputStream(photoUri)
                        ?.use { it.readBytes() }
                        ?: error("Could not read captured image")
                }
                val imagePart = MultipartBody.Part.createFormData(
                    name = "image",
                    filename = "scan.jpg",
                    body = bytes.toRequestBody("image/jpeg".toMediaTypeOrNull())
                )
                val response = ApiClient.api.estimateItem(
                    image = imagePart,
                    barcode = barcode?.takeIf { it.isNotBlank() }?.toRequestBody("text/plain".toMediaTypeOrNull()),
                    hint = hint?.takeIf { it.isNotBlank() }?.toRequestBody("text/plain".toMediaTypeOrNull())
                )
                _uiState.value = _uiState.value.copy(
                    isLoading = false,
                    valuation = response,
                    errorMessage = null
                )
                onComplete()
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    isLoading = false,
                    errorMessage = e.message ?: "Failed to estimate item value."
                )
            }
        }
    }

    fun updateCondition(condition: ItemCondition) {
        val current = _uiState.value.valuation ?: return
        requery(query = current.identification.searchQuery, condition = condition)
    }

    fun requery(query: String, condition: ItemCondition? = null) {
        val currentCondition = condition ?: _uiState.value.valuation?.condition ?: ItemCondition.GOOD
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isLoading = true, errorMessage = null)
            try {
                val response = ApiClient.api.requeryComps(
                    query = query,
                    condition = currentCondition.name
                )
                _uiState.value = _uiState.value.copy(
                    isLoading = false,
                    valuation = response
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    isLoading = false,
                    errorMessage = e.message ?: "Failed to refresh comps."
                )
            }
        }
    }

    fun saveCurrentValuation() {
        val valuation = _uiState.value.valuation ?: return
        val entity = ScannedItemEntity(
            id = UUID.randomUUID().toString(),
            localPhotoUri = _uiState.value.lastPhotoUri,
            barcode = _uiState.value.lastBarcode,
            title = valuation.identification.title,
            searchQuery = valuation.identification.searchQuery,
            conditionName = valuation.condition.name,
            priceLowCents = valuation.priceLowCents,
            priceMedianCents = valuation.priceMedianCents,
            priceHighCents = valuation.priceHighCents,
            sourceTypeName = valuation.dataSourceType.name,
            confidenceName = valuation.confidence.name,
            createdAtEpochMs = System.currentTimeMillis()
        )
        viewModelScope.launch(Dispatchers.IO) {
            dao.insert(entity)
        }
    }

    fun deleteHistoryItem(id: String) {
        viewModelScope.launch(Dispatchers.IO) {
            dao.deleteById(id)
        }
    }

    fun clearError() {
        _uiState.value = _uiState.value.copy(errorMessage = null)
    }
}
