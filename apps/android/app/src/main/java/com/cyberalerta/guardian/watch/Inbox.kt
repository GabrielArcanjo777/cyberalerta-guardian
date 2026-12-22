package com.cyberalerta.guardian.watch

import com.cyberalerta.guardian.data.Store
import com.cyberalerta.guardian.data.Warning
import com.cyberalerta.guardian.rules.Level
import com.cyberalerta.guardian.rules.RuleEngine

/** Analisa cada mensagem uma vez só. Sem sinal de golpe, nada é guardado. */
class Inbox(
    private val engine: RuleEngine,
    private val store: Store,
    private val notifier: Notifier,
) {
    // O WhatsApp repete as mensagens anteriores a cada notificação nova.
    private val seen = object : LinkedHashMap<IncomingMessage, Unit>() {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<IncomingMessage, Unit>?) = size > MAX_SEEN
    }

    @Synchronized
    fun receive(message: IncomingMessage) {
        if (seen.put(message, Unit) != null) return
        val isTest = message.sender == Notifier.TEST_SENDER
        if (!isTest && store.alreadyWarned(message.text, message.at)) return
        if (!isTest) store.countRead()
        val analysis = engine.analyze(message.text)
        if (analysis.level == Level.LOW) return
        val warning = Warning(
            sender = message.sender,
            message = message.text,
            score = analysis.score,
            level = analysis.level,
            at = message.at,
        )
        store.add(warning)
        notifier.show(warning, analysis, store.contact.value)
    }

    private companion object {
        const val MAX_SEEN = 300
    }
}
