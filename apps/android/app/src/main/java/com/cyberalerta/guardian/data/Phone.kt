package com.cyberalerta.guardian.data

/** Deixa o número no formato que o WhatsApp espera (55 + DDD + número), ou null se não dá. */
fun normalizePhone(typed: String): String? {
    val digits = typed.filter(Char::isDigit).trimStart('0')
    val full = if (digits.length in 10..11) "55$digits" else digits
    return full.takeIf { it.length in 12..15 }
}
