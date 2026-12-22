package com.cyberalerta.guardian.ui

import android.text.format.DateUtils
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsBottomHeight
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.cyberalerta.guardian.data.Contact
import com.cyberalerta.guardian.data.Warning
import com.cyberalerta.guardian.rules.Level

@Composable
fun HomeScreen(
    draft: String,
    onDraft: (String) -> Unit,
    onPaste: () -> Unit,
    onAnalyze: () -> Unit,
    watching: Boolean,
    showBlockedHelp: Boolean,
    onWatch: () -> Unit,
    contact: Contact?,
    onEditContact: () -> Unit,
    warnings: List<Warning>,
    onOpenWarning: (Warning) -> Unit,
    onClearWarnings: () -> Unit,
) = Page {
    Column(Modifier.background(Ground).statusBarsPadding().padding(20.dp, 28.dp, 20.dp, 24.dp)) {
        Text(
            "Recebeu uma mensagem estranha?",
            Modifier.semantics { heading() },
            color = Color.White,
            style = MaterialTheme.typography.headlineLarge,
        )
        OutlinedTextField(
            value = draft,
            onValueChange = onDraft,
            modifier = Modifier.fillMaxWidth().padding(top = 20.dp).testTag("mensagem"),
            label = { Text("Cole a mensagem aqui") },
            minLines = 4,
            maxLines = 10,
            textStyle = MaterialTheme.typography.bodyLarge,
            shape = RoundedCornerShape(12.dp),
            colors = OutlinedTextFieldDefaults.colors(
                focusedContainerColor = Color.White,
                unfocusedContainerColor = Color.White,
                focusedTextColor = Ink,
                unfocusedTextColor = Ink,
                cursorColor = Ground,
                focusedBorderColor = Electric,
                unfocusedBorderColor = Color.White,
                focusedLabelColor = Ground,
                unfocusedLabelColor = Color(0xFF3F5550),
            ),
        )
        Row(Modifier.padding(top = 12.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            HeaderButton("Colar", onPaste, Modifier.weight(1f), filled = false)
            HeaderButton("Analisar", onAnalyze, Modifier.weight(1.6f), filled = true, enabled = draft.isNotBlank())
        }
    }

    Section("Vigiar o WhatsApp") {
        Text(
            if (watching) {
                "Ligado. O Guardian lê as mensagens que chegam no WhatsApp e avisa quando vê sinais de golpe."
            } else {
                "O Guardian pode ler as notificações do WhatsApp e avisar você na hora. Nada sai do celular: " +
                    "o app não tem acesso à internet."
            },
            style = MaterialTheme.typography.bodyMedium,
        )
        if (!watching) {
            SecondaryButton("Ligar", onWatch, Modifier.padding(top = 12.dp))
        }
        if (showBlockedHelp) {
            Text(
                "Ficou bloqueado? Nas configurações do celular, abra Aplicativos, Guardian, toque nos três pontos " +
                    "e em Permitir configurações restritas. Depois tente de novo.",
                Modifier.padding(top = 12.dp),
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodyMedium,
            )
        }
    }
    HorizontalDivider(Modifier.padding(horizontal = 20.dp), color = MaterialTheme.colorScheme.outlineVariant)

    Section("Contato de confiança") {
        if (contact == null) {
            Text("Quem você chama quando desconfia de uma mensagem.", style = MaterialTheme.typography.bodyMedium)
            SecondaryButton("Cadastrar", onEditContact, Modifier.padding(top = 12.dp))
        } else {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(contact.name, style = MaterialTheme.typography.bodyLarge)
                    Text(
                        "+${contact.phone}",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
                TextButton(onEditContact) { Text("Trocar") }
            }
        }
    }

    if (warnings.isNotEmpty()) {
        HorizontalDivider(Modifier.padding(horizontal = 20.dp), color = MaterialTheme.colorScheme.outlineVariant)
        Section("Mensagens suspeitas") {
            warnings.forEach { WarningRow(it) { onOpenWarning(it) } }
            TextButton(onClearWarnings, Modifier.padding(top = 4.dp)) { Text("Apagar todas") }
        }
    }
    Spacer(Modifier.windowInsetsBottomHeight(WindowInsets.navigationBars))
}

@Composable
private fun HeaderButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier,
    filled: Boolean,
    enabled: Boolean = true,
) {
    val background = when {
        !filled -> Color.White.copy(alpha = 0.12f)
        enabled -> Electric
        else -> Electric.copy(alpha = 0.35f)
    }
    Button(
        onClick = onClick,
        modifier = modifier.height(56.dp),
        enabled = enabled,
        shape = RoundedCornerShape(8.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = background,
            contentColor = if (filled) Ink else Color.White,
            disabledContainerColor = background,
            disabledContentColor = Ink.copy(alpha = 0.7f),
        ),
    ) { Text(text) }
}

@Composable
private fun Section(title: String, content: @Composable () -> Unit) {
    Column(Modifier.fillMaxWidth().padding(20.dp, 24.dp)) {
        Text(title, Modifier.padding(bottom = 6.dp).semantics { heading() }, style = MaterialTheme.typography.titleMedium)
        content()
    }
}

@Composable
private fun WarningRow(warning: Warning, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(vertical = 12.dp).height(IntrinsicSize.Min)) {
        Box(
            Modifier
                .fillMaxHeight()
                .width(6.dp)
                .background(if (warning.level == Level.HIGH) MaterialTheme.colorScheme.error else Marker),
        )
        Column(Modifier.padding(start = 14.dp)) {
            Text(
                warning.message,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
                style = MaterialTheme.typography.bodyMedium,
            )
            Text(
                "${warning.sender}, ${DateUtils.getRelativeTimeSpanString(warning.at)}",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodyMedium,
            )
        }
    }
}
