package com.cyberalerta.guardian

import android.Manifest
import android.content.ActivityNotFoundException
import android.content.ClipboardManager
import android.content.ComponentName
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.core.view.WindowCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.cyberalerta.guardian.data.callIntent
import com.cyberalerta.guardian.data.whatsAppIntent
import com.cyberalerta.guardian.rules.Level
import com.cyberalerta.guardian.ui.ContactScreen
import com.cyberalerta.guardian.ui.GuardianTheme
import com.cyberalerta.guardian.ui.HomeScreen
import com.cyberalerta.guardian.ui.ResultScreen
import com.cyberalerta.guardian.ui.WriteScreen
import com.cyberalerta.guardian.watch.WhatsAppListener

class MainActivity : ComponentActivity() {
    private val model: GuardianViewModel by viewModels()

    // Com ou sem a permissão, a próxima etapa é a tela de acesso às notificações.
    private val askNotifications =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { openListenerSettings() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        if (savedInstanceState == null) handle(intent)
        setContent {
            GuardianTheme {
                val contact by model.contact.collectAsStateWithLifecycle()
                val warnings by model.warnings.collectAsStateWithLifecycle()
                val read by model.read.collectAsStateWithLifecycle()
                val analysis = model.analysis
                DarkStatusIcons(
                    when {
                        model.editingContact -> !isSystemInDarkTheme()
                        else -> analysis?.level == Level.MEDIUM
                    },
                )
                when {
                    model.editingContact -> {
                        BackHandler { model.editingContact = false }
                        ContactScreen(
                            contact = contact,
                            onSave = model::saveContact,
                            onRemove = model::removeContact,
                            onBack = { model.editingContact = false },
                        )
                    }
                    analysis != null -> {
                        BackHandler { model.closeAnalysis() }
                        ResultScreen(
                            analysis = analysis,
                            contact = contact,
                            ifAlreadyHappened = model.ifAlreadyHappened,
                            onAsk = { contact?.let { start(whatsAppIntent(it, analysis)) } },
                            onCall = { contact?.let { start(callIntent(it)) } },
                            onAddContact = { model.editingContact = true },
                            onBack = model::closeAnalysis,
                        )
                    }
                    model.writing -> {
                        BackHandler { model.writing = false }
                        WriteScreen(
                            draft = model.draft,
                            onDraft = { model.draft = it },
                            onPaste = ::paste,
                            onAnalyze = { model.analyze(model.draft) },
                            onBack = { model.writing = false },
                        )
                    }
                    else -> HomeScreen(
                        watching = model.watching,
                        canNotify = model.canNotify,
                        read = read,
                        showBlockedHelp = model.askedToWatch && !model.watching,
                        onWatch = ::startWatching,
                        onTest = model::test,
                        onOpenAppSettings = ::openAppSettings,
                        onOpenNotificationSettings = ::openNotificationSettings,
                        onWrite = { model.writing = true },
                        contact = contact,
                        onEditContact = { model.editingContact = true },
                        warnings = warnings,
                        onOpenWarning = model::open,
                        onClearWarnings = model::clearWarnings,
                    )
                }
            }
        }
    }

    /** Ícones escuros na barra de status só quando o fundo da tela é claro. */
    @Composable
    private fun DarkStatusIcons(dark: Boolean) = SideEffect {
        WindowCompat.getInsetsController(window, window.decorView).isAppearanceLightStatusBars = dark
    }

    override fun onResume() {
        super.onResume()
        model.refresh()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handle(intent)
    }

    private fun handle(intent: Intent) {
        when (intent.action) {
            Intent.ACTION_SEND -> intent.getCharSequenceExtra(Intent.EXTRA_TEXT)
            Intent.ACTION_PROCESS_TEXT -> intent.getCharSequenceExtra(Intent.EXTRA_PROCESS_TEXT)
            else -> null
        }?.let { model.analyze(it.toString()) }
        intent.getStringExtra(EXTRA_WARNING)?.let(model::openWarning)
    }

    private fun paste() {
        val clip = getSystemService(ClipboardManager::class.java).primaryClip
        val text = clip?.takeIf { it.itemCount > 0 }?.getItemAt(0)?.coerceToText(this)
        if (text.isNullOrBlank()) toast("Copie a mensagem primeiro.") else model.draft = text.toString()
    }

    private fun startWatching() {
        model.askedToWatch = true
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            openListenerSettings()
        }
    }

    private fun openListenerSettings() {
        val list = Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return start(list)
        val detail = Intent(Settings.ACTION_NOTIFICATION_LISTENER_DETAIL_SETTINGS).putExtra(
            Settings.EXTRA_NOTIFICATION_LISTENER_COMPONENT_NAME,
            ComponentName(this, WhatsAppListener::class.java).flattenToString(),
        )
        try {
            startActivity(detail)
        } catch (_: ActivityNotFoundException) {
            start(list)
        }
    }

    private fun openAppSettings() =
        start(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))

    private fun openNotificationSettings() = start(
        Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, packageName),
    )

    private fun start(intent: Intent) {
        try {
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            toast("Não achei um aplicativo para abrir isso.")
        }
    }

    private fun toast(text: String) = Toast.makeText(this, text, Toast.LENGTH_LONG).show()

    companion object {
        const val EXTRA_WARNING = "warning_id"
    }
}
