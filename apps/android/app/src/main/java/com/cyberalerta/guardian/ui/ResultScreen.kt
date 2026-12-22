package com.cyberalerta.guardian.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsBottomHeight
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.unit.dp
import com.cyberalerta.guardian.data.Contact
import com.cyberalerta.guardian.rules.Analysis
import com.cyberalerta.guardian.rules.Level

@Composable
fun ResultScreen(
    analysis: Analysis,
    contact: Contact?,
    ifAlreadyHappened: List<String>,
    onAsk: () -> Unit,
    onCall: () -> Unit,
    onAddContact: () -> Unit,
    onBack: () -> Unit,
) = Page {
    val (title, background, foreground) = when (analysis.level) {
        Level.HIGH -> Triple("Tem cara de golpe", Danger, Color.White)
        Level.MEDIUM -> Triple("Desconfie desta mensagem", Marker, Ink)
        Level.LOW -> Triple("Nenhum sinal forte", Ground, Color.White)
    }
    Column(Modifier.fillMaxWidth().background(background).statusBarsPadding().padding(20.dp, 28.dp, 20.dp, 20.dp)) {
        Text(
            title,
            Modifier.semantics { heading() },
            color = foreground,
            style = MaterialTheme.typography.headlineLarge,
        )
        Text(
            "${analysis.score} de 100 pontos",
            Modifier.padding(top = 6.dp),
            color = foreground,
            style = MaterialTheme.typography.bodyLarge,
        )
    }

    Column(Modifier.padding(20.dp), Arrangement.spacedBy(24.dp)) {
        Column(
            Modifier
                .fillMaxWidth()
                .background(MaterialTheme.colorScheme.surface, RoundedCornerShape(2.dp, 16.dp, 16.dp, 16.dp))
                .padding(16.dp),
        ) {
            Text(highlighted(analysis), style = MaterialTheme.typography.bodyLarge)
        }

        if (analysis.rules.isNotEmpty()) {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Heading("Por que")
                analysis.rules.forEach { rule ->
                    Row {
                        Text("+${rule.weight}", Modifier.width(48.dp), style = MaterialTheme.typography.titleMedium)
                        Text(rule.name, style = MaterialTheme.typography.bodyLarge)
                    }
                }
            }
        }

        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Heading("O que fazer")
            analysis.steps.forEach { Text(it, style = MaterialTheme.typography.bodyLarge) }
        }

        if (analysis.level != Level.LOW) {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                if (contact == null) {
                    PrimaryButton("Cadastrar contato de confiança", onAddContact)
                } else {
                    PrimaryButton("Avisar ${contact.name} no WhatsApp", onAsk)
                    SecondaryButton("Ligar para ${contact.name}", onCall)
                }
            }
            AlreadyHappened(ifAlreadyHappened)
        }
        TextButton(onBack) { Text("Analisar outra mensagem") }
    }
    Spacer(Modifier.windowInsetsBottomHeight(WindowInsets.navigationBars))
}

@Composable
private fun Heading(text: String) {
    Text(text, Modifier.semantics { heading() }, style = MaterialTheme.typography.headlineSmall)
}

@Composable
private fun AlreadyHappened(steps: List<String>) {
    var open by rememberSaveable { mutableStateOf(false) }
    if (!open) {
        SecondaryButton("Já paguei ou passei o código", { open = true })
        return
    }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Heading("Faça isto agora")
        steps.forEach { Text(it, style = MaterialTheme.typography.bodyLarge) }
    }
}

private fun highlighted(analysis: Analysis): AnnotatedString = buildAnnotatedString {
    append(analysis.message)
    analysis.marks.forEach { addStyle(SpanStyle(background = Marker, color = Ink), it.first, it.last + 1) }
}
