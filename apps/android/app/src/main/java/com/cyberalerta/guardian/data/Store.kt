package com.cyberalerta.guardian.data

import android.content.Context
import com.cyberalerta.guardian.rules.Level
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import org.json.JSONArray
import org.json.JSONObject
import java.util.UUID

data class Contact(val name: String, val phone: String)

data class Warning(
    val id: String = UUID.randomUUID().toString(),
    val sender: String,
    val message: String,
    val score: Int,
    val level: Level,
    val at: Long,
)

/** Contato e avisos, guardados só neste celular. */
class Store(context: Context) {
    private val prefs = context.getSharedPreferences("guardian", Context.MODE_PRIVATE)

    private val _contact = MutableStateFlow(readContact())
    val contact: StateFlow<Contact?> = _contact

    private val _warnings = MutableStateFlow(readWarnings())
    val warnings: StateFlow<List<Warning>> = _warnings

    fun saveContact(contact: Contact?) {
        prefs.edit()
            .putString(NAME, contact?.name)
            .putString(PHONE, contact?.phone)
            .apply()
        _contact.value = contact
    }

    @Synchronized
    fun add(warning: Warning) = saveWarnings((listOf(warning) + _warnings.value).take(MAX_WARNINGS))

    @Synchronized
    fun clearWarnings() = saveWarnings(emptyList())

    fun alreadyWarned(message: String): Boolean = _warnings.value.any { it.message == message }

    private fun saveWarnings(warnings: List<Warning>) {
        val json = JSONArray()
        warnings.forEach {
            json.put(
                JSONObject()
                    .put("id", it.id)
                    .put("sender", it.sender)
                    .put("message", it.message)
                    .put("score", it.score)
                    .put("level", it.level.name)
                    .put("at", it.at),
            )
        }
        prefs.edit().putString(WARNINGS, json.toString()).apply()
        _warnings.value = warnings
    }

    private fun readContact(): Contact? {
        val name = prefs.getString(NAME, null) ?: return null
        val phone = prefs.getString(PHONE, null) ?: return null
        return Contact(name, phone)
    }

    private fun readWarnings(): List<Warning> {
        val json = JSONArray(prefs.getString(WARNINGS, "[]"))
        return (0 until json.length()).map(json::getJSONObject).map {
            Warning(
                id = it.getString("id"),
                sender = it.getString("sender"),
                message = it.getString("message"),
                score = it.getInt("score"),
                level = Level.valueOf(it.getString("level")),
                at = it.getLong("at"),
            )
        }
    }

    private companion object {
        const val NAME = "contact_name"
        const val PHONE = "contact_phone"
        const val WARNINGS = "warnings"
        const val MAX_WARNINGS = 50
    }
}
