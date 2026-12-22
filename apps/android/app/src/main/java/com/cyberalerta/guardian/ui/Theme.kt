package com.cyberalerta.guardian.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.cyberalerta.guardian.R

val Ground = Color(0xFF0B4A43)
val Electric = Color(0xFF32E6C4)
val Ink = Color(0xFF071411)
val Marker = Color(0xFFFFD04A)
val Danger = Color(0xFFB3261E)
val Paper = Color(0xFFF4FAF8)

/** Pausa, a fonte de títulos do projeto (scripts/fonte/gerar_pausa.py). */
val Pausa = FontFamily(Font(R.font.pausa))

private val Light = lightColorScheme(
    primary = Ground,
    onPrimary = Color.White,
    background = Paper,
    onBackground = Ink,
    surface = Color.White,
    onSurface = Ink,
    onSurfaceVariant = Color(0xFF3F5550),
    outline = Color(0xFF6E8780),
    outlineVariant = Color(0xFFC9DCD6),
    error = Danger,
)

private val Dark = darkColorScheme(
    primary = Electric,
    onPrimary = Ink,
    background = Ink,
    onBackground = Color(0xFFE6F2EE),
    surface = Color(0xFF10231F),
    onSurface = Color(0xFFE6F2EE),
    onSurfaceVariant = Color(0xFFA9C2BB),
    outline = Color(0xFF7D978F),
    outlineVariant = Color(0xFF274039),
    error = Color(0xFFFFB4AB),
)

// Corpo maior que o padrão: o app é para quem lê com dificuldade também.
private val Type = Typography(
    headlineLarge = TextStyle(fontFamily = Pausa, fontSize = 34.sp, lineHeight = 38.sp),
    headlineSmall = TextStyle(fontFamily = Pausa, fontSize = 24.sp, lineHeight = 29.sp),
    titleMedium = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 18.sp, lineHeight = 24.sp),
    bodyLarge = TextStyle(fontSize = 18.sp, lineHeight = 26.sp),
    bodyMedium = TextStyle(fontSize = 16.sp, lineHeight = 23.sp),
    labelLarge = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 17.sp, lineHeight = 22.sp),
)

@Composable
fun GuardianTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) Dark else Light, typography = Type, content = content)
}
