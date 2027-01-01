package com.snapval.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.viewmodel.compose.viewModel
import com.snapval.app.ui.navigation.SnapValNav
import com.snapval.app.ui.theme.SnapValTheme
import com.snapval.app.viewmodel.MainViewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            SnapValTheme {
                val vm: MainViewModel = viewModel()
                SnapValNav(viewModel = vm)
            }
        }
    }
}
