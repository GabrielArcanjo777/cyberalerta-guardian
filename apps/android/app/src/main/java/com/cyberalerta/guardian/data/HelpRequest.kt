package com.cyberalerta.guardian.data

import android.content.Intent
import android.net.Uri
import com.cyberalerta.guardian.rules.Analysis

private const val MAX_QUOTE = 500

/** Texto que a pessoa manda para o contato. Ela lê e aperta enviar: o app não envia nada sozinho. */
fun helpText(analysis: Analysis): String {
    val signals = analysis.rules.joinToString(", ") { it.name }
    val quote = analysis.message.trim().let { if (it.length > MAX_QUOTE) it.take(MAX_QUOTE) + "…" else it }
    return "Recebi uma mensagem com sinais de golpe ($signals). Pode me ligar?\n\nA mensagem: “$quote”"
}

fun whatsAppIntent(contact: Contact, analysis: Analysis): Intent =
    Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/${contact.phone}?text=${Uri.encode(helpText(analysis))}"))
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

fun callIntent(contact: Contact): Intent =
    Intent(Intent.ACTION_DIAL, Uri.parse("tel:+${contact.phone}")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
