package com.snapval.app.ui.navigation

import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.snapval.app.ui.camera.CameraScreen
import com.snapval.app.ui.history.HistoryScreen
import com.snapval.app.ui.result.ValuationScreen
import com.snapval.app.viewmodel.MainViewModel

object Routes {
    const val CAMERA = "camera"
    const val RESULT = "result"
    const val HISTORY = "history"
}

@Composable
fun SnapValNav(viewModel: MainViewModel) {
    val navController = rememberNavController()
    val uiState by viewModel.uiState.collectAsState()
    val history by viewModel.history.collectAsState()

    NavHost(navController = navController, startDestination = Routes.CAMERA) {
        composable(Routes.CAMERA) {
            CameraScreen(
                isLoading = uiState.isLoading,
                errorMessage = uiState.errorMessage,
                onDismissError = viewModel::clearError,
                onPhotoReady = { uri, barcode ->
                    viewModel.analyzePhoto(uri, barcode = barcode) {
                        navController.navigate(Routes.RESULT)
                    }
                },
                onOpenHistory = { navController.navigate(Routes.HISTORY) }
            )
        }
        composable(Routes.RESULT) {
            ValuationScreen(
                uiState = uiState,
                onBack = { navController.popBackStack() },
                onConditionSelected = viewModel::updateCondition,
                onRequery = { query -> viewModel.requery(query) },
                onSave = {
                    viewModel.saveCurrentValuation()
                    navController.navigate(Routes.HISTORY)
                }
            )
        }
        composable(Routes.HISTORY) {
            HistoryScreen(
                items = history,
                onBack = { navController.popBackStack() },
                onDelete = viewModel::deleteHistoryItem
            )
        }
    }
}
