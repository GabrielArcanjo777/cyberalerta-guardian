package com.cyberalerta.guardian

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.app.NotificationManagerCompat
import androidx.lifecycle.AndroidViewModel
import com.cyberalerta.guardian.data.Contact
import com.cyberalerta.guardian.data.Warning
import com.cyberalerta.guardian.data.normalizePhone
import com.cyberalerta.guardian.rules.Analysis

class GuardianViewModel(application: Application) : AndroidViewModel(application) {
    private val app = application as GuardianApp

    var draft by mutableStateOf("")
    var analysis by mutableStateOf<Analysis?>(null)
        private set
    var writing by mutableStateOf(false)
    var editingContact by mutableStateOf(false)
    var watching by mutableStateOf(false)
        private set
    var canNotify by mutableStateOf(true)
        private set
    var askedToWatch by mutableStateOf(false)

    val contact = app.store.contact
    val warnings = app.store.warnings
    val read = app.store.read
    val ifAlreadyHappened: List<String> = app.engine.ifAlreadyHappened

    fun refresh() {
        watching = app.packageName in NotificationManagerCompat.getEnabledListenerPackages(app)
        canNotify = NotificationManagerCompat.from(app).areNotificationsEnabled()
    }

    fun analyze(message: String) {
        if (message.isNotBlank()) analysis = app.engine.analyze(message.trim())
    }

    fun test() = app.notifier.postTest()

    /** Chegou de fora, por um aviso ou por compartilhar: passa na frente da tela que estiver aberta. */
    fun show(message: String) {
        editingContact = false
        analyze(message)
    }

    fun open(warning: Warning) = show(warning.message)

    fun openWarning(id: String) {
        warnings.value.find { it.id == id }?.let(::open)
    }

    fun closeAnalysis() {
        analysis = null
        draft = ""
        writing = false
    }

    fun clearWarnings() = app.store.clearWarnings()

    /** Devolve false se o telefone não serve. */
    fun saveContact(name: String, phone: String): Boolean {
        val normalized = normalizePhone(phone) ?: return false
        app.store.saveContact(Contact(name.trim(), normalized))
        editingContact = false
        return true
    }

    fun removeContact() {
        app.store.saveContact(null)
        editingContact = false
    }
}
