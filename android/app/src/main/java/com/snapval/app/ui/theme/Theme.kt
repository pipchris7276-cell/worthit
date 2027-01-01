package com.snapval.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val LightColors = lightColorScheme(
    primary = Color(0xFF0E7A5F),
    onPrimary = Color.White,
    secondary = Color(0xFF2B5B84),
    background = Color(0xFFF7F9F8),
    surface = Color.White,
    onSurface = Color(0xFF161D1A)
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFF4CD1A9),
    onPrimary = Color(0xFF052E22),
    secondary = Color(0xFF8CC0EC),
    background = Color(0xFF101513),
    surface = Color(0xFF18201D),
    onSurface = Color(0xFFE6ECE9)
)

@Composable
fun SnapValTheme(
    darkTheme: Boolean = false,
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        content = content
    )
}
