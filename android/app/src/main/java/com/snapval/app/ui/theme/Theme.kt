package com.snapval.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val LightColors = lightColorScheme(
    primary = Color(0xFF0E7A5F),
    onPrimary = Color.White,
    secondary = Color(0xFF2B5B84),
    background = Color(0xFFF5F7F6),
    surface = Color.White,
    surfaceVariant = Color(0xFFEAF0ED),
    onSurface = Color(0xFF161D1A),
    onSurfaceVariant = Color(0xFF5F6D67),
    outline = Color(0xFFDFE5E2)
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFF10A37F),
    onPrimary = Color.White,
    secondary = Color(0xFF8CC0EC),
    background = Color(0xFF0F1412),
    surface = Color(0xFF18201D),
    surfaceVariant = Color(0xFF202B27),
    onSurface = Color(0xFFE8EEEB),
    onSurfaceVariant = Color(0xFF98A8A1),
    outline = Color(0xFF2A3530)
)

@Composable
fun SnapValTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        content = content
    )
}
