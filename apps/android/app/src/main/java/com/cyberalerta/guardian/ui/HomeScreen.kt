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
import androidx.compose.foundation.layout.heightIn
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
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.cyberalerta.guardian.data.Contact
import com.cyberalerta.guardian.data.Warning
import com.cyberalerta.guardian.rules.Level

private val OnGround = Color(0xFFC3DDD7)

@Composable
fun HomeScreen(
    watching: Boolean,
    canNotify: Boolean,
    read: Int,
    showBlockedHelp: Boolean,
    onWatch: () -> Unit,
    onTest: () -> Unit,
    onOpenAppSettings: () -> Unit,
    onOpenNotificationSettings: () -> Unit,
    onWrite: () -> Unit,
    contact: Contact?,
    onEditContact: () -> Unit,
    warnings: List<Warning>,
    onOpenWarning: (Warning) -> Unit,
    onClearWarnings: () -> Unit,
) = Page {
    Column(
        Modifier.fillMaxWidth().background(Ground).statusBarsPadding().padding(20.dp, 32.dp, 20.dp, 28.dp),
        Arrangement.spacedBy(16.dp),
    ) {
        when {
            !watching -> {
                Headline("Ligue a proteção do WhatsApp.")
                Paragraph(
                    "Depois disso é automático: o Guardian lê cada mensagem que chega e avisa na hora se parecer golpe.",
                )
                Paragraph("Nada sai do celular. O app não tem acesso à internet.")
                HeaderButton("Ativar", onWatch)
                Paragraph("Na tela que abrir, ligue a chave do Guardian e volte para cá.")
            }
            !canNotify -> {
                Headline("Falta deixar o Guardian avisar.")
                Paragraph("Ele já lê as mensagens, mas as notificações dele estão desligadas neste celular.")
                HeaderButton("Ligar notificações", onOpenNotificationSettings)
            }
            else -> {
                Headline("Vigiando o seu WhatsApp.")
                Paragraph(readText(read))
                HeaderButton("Testar agora", onTest)
                Paragraph("O teste cria uma mensagem falsa de golpe. O aviso tem que aparecer sozinho.")
            }
        }
    }

    if (showBlockedHelp) {
        Section("O Android bloqueou?") {
            Text(
                "Isso acontece com app instalado fora da loja. Abra as informações do Guardian, toque nos três " +
                    "pontos e em Permitir configurações restritas. Depois toque em Ativar de novo.",
                style = MaterialTheme.typography.bodyMedium,
            )
            SecondaryButton("Abrir informações do app", onOpenAppSettings, Modifier.padding(top = 12.dp))
        }
        Divider()
    }

    if (warnings.isNotEmpty()) {
        Section("Mensagens suspeitas") {
            warnings.forEach { WarningRow(it) { onOpenWarning(it) } }
            LinkButton("Apagar todas", onClearWarnings)
        }
        Divider()
    }

    Section("Contato de confiança") {
        if (contact == null) {
            Text(
                "Quando aparecer um golpe, um toque no aviso chama essa pessoa no WhatsApp.",
                style = MaterialTheme.typography.bodyMedium,
            )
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
                LinkButton("Trocar", onEditContact)
            }
        }
    }
    Divider()

    Section("Chegou por SMS ou e-mail?") {
        LinkButton("Analisar uma mensagem à mão", onWrite)
    }
    Spacer(Modifier.windowInsetsBottomHeight(WindowInsets.navigationBars))
}

private fun whenText(at: Long): String {
    val now = System.currentTimeMillis()
    if (now - at < DateUtils.MINUTE_IN_MILLIS) return "agora"
    return DateUtils.getRelativeTimeSpanString(at, now, DateUtils.MINUTE_IN_MILLIS).toString()
}

private fun readText(read: Int) = when (read) {
    0 -> "Esperando a primeira mensagem chegar."
    1 -> "1 mensagem lida até agora."
    else -> "$read mensagens lidas até agora."
}

@Composable
private fun Headline(text: String) =
    Text(text, Modifier.semantics { heading() }, color = Color.White, style = MaterialTheme.typography.headlineLarge)

@Composable
private fun Paragraph(text: String) = Text(text, color = OnGround, style = MaterialTheme.typography.bodyLarge)

@Composable
private fun HeaderButton(text: String, onClick: () -> Unit) = Button(
    onClick = onClick,
    modifier = Modifier.fillMaxWidth().heightIn(min = 60.dp),
    shape = RoundedCornerShape(8.dp),
    colors = ButtonDefaults.buttonColors(containerColor = Electric, contentColor = Ink),
) { Text(text) }

@Composable
private fun Divider() =
    HorizontalDivider(Modifier.padding(horizontal = 20.dp), color = MaterialTheme.colorScheme.outlineVariant)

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
                "${warning.sender}, ${whenText(warning.at)}",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodyMedium,
            )
        }
    }
}
