package com.cyberalerta.guardian.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.cyberalerta.guardian.data.Contact

private const val MAX_NAME = 40

@Composable
fun ContactScreen(
    contact: Contact?,
    onSave: (String, String) -> Boolean,
    onRemove: () -> Unit,
    onBack: () -> Unit,
) = Page {
    var name by rememberSaveable { mutableStateOf(contact?.name.orEmpty()) }
    var phone by rememberSaveable { mutableStateOf(contact?.phone?.let { "+$it" }.orEmpty()) }
    var invalid by rememberSaveable { mutableStateOf(false) }

    Column(Modifier.safeDrawingPadding().padding(20.dp, 28.dp), Arrangement.spacedBy(16.dp)) {
        Text(
            "Contato de confiança",
            Modifier.semantics { heading() },
            style = MaterialTheme.typography.headlineLarge,
        )
        Text(
            "Quando uma mensagem parecer golpe, o botão de avisar abre o WhatsApp com o texto pronto. " +
                "Quem aperta enviar é você.",
            style = MaterialTheme.typography.bodyMedium,
        )
        OutlinedTextField(
            value = name,
            onValueChange = { name = it.take(MAX_NAME) },
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Nome") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words),
        )
        OutlinedTextField(
            value = phone,
            onValueChange = {
                phone = it
                invalid = false
            },
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Telefone com DDD") },
            isError = invalid,
            supportingText = if (invalid) {
                { Text("Confira o número. Exemplo: 21 99999 0000") }
            } else {
                null
            },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
        )
        PrimaryButton("Salvar", { invalid = !onSave(name, phone) }, enabled = name.isNotBlank() && phone.isNotBlank())
        if (contact != null) TextButton(onRemove) { Text("Remover contato") }
        TextButton(onBack) { Text("Voltar") }
    }
}
