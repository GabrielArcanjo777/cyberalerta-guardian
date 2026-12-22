package com.cyberalerta.guardian.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

/** Para o que chegou fora do WhatsApp: SMS, e-mail ou uma conversa antiga. */
@Composable
fun WriteScreen(
    draft: String,
    onDraft: (String) -> Unit,
    onPaste: () -> Unit,
    onAnalyze: () -> Unit,
    onBack: () -> Unit,
) = Page {
    Column(Modifier.safeDrawingPadding().padding(20.dp, 28.dp), Arrangement.spacedBy(16.dp)) {
        Text(
            "Analisar uma mensagem",
            Modifier.semantics { heading() },
            style = MaterialTheme.typography.headlineLarge,
        )
        OutlinedTextField(
            value = draft,
            onValueChange = onDraft,
            modifier = Modifier.fillMaxWidth().testTag("mensagem"),
            label = { Text("Mensagem") },
            minLines = 4,
            maxLines = 10,
            textStyle = MaterialTheme.typography.bodyLarge,
        )
        PrimaryButton("Analisar", onAnalyze, enabled = draft.isNotBlank())
        SecondaryButton("Colar", onPaste)
        LinkButton("Voltar", onBack)
    }
}
