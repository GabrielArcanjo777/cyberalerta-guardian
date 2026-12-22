package com.cyberalerta.guardian

import android.app.Application
import com.cyberalerta.guardian.data.Store
import com.cyberalerta.guardian.rules.RuleEngine
import com.cyberalerta.guardian.watch.Inbox
import com.cyberalerta.guardian.watch.Notifier

class GuardianApp : Application() {
    val engine by lazy { RuleEngine(assets.open("regras.json").bufferedReader().use { it.readText() }) }
    val store by lazy { Store(this) }
    val notifier by lazy { Notifier(this) }
    val inbox by lazy { Inbox(engine, store, notifier) }
}
