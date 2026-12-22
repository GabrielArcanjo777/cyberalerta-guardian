package com.cyberalerta.guardian

import android.app.Notification
import android.app.NotificationManager
import android.os.Build
import androidx.core.app.NotificationManagerCompat
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.cyberalerta.guardian.data.Contact
import com.cyberalerta.guardian.watch.Notifier
import com.cyberalerta.guardian.watch.WhatsAppListener
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Uma notificação de conversa de verdade passa pelo Android, chega no serviço e vira aviso. */
@RunWith(AndroidJUnit4::class)
class WatchTest {
    private val app: GuardianApp = ApplicationProvider.getApplicationContext()
    private val manager = app.getSystemService(NotificationManager::class.java)
    private val listener = "${app.packageName}/${WhatsAppListener::class.java.name}"

    @Before
    fun setUp() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            shell("pm grant ${app.packageName} android.permission.POST_NOTIFICATIONS")
        }
        WhatsAppListener.watchedPackages.add(SHELL)
        app.store.clearWarnings()
        app.store.saveContact(Contact("Gabriel", "5521999990000"))
        manager.cancelAll()
        shell("cmd notification allow_listener $listener")
        waitUntil("o serviço não foi ligado") {
            app.packageName in NotificationManagerCompat.getEnabledListenerPackages(app)
        }
        Thread.sleep(2_000)
    }

    @After
    fun tearDown() {
        shell("cmd notification disallow_listener $listener")
        WhatsAppListener.watchedPackages.remove(SHELL)
        app.store.clearWarnings()
        app.store.saveContact(null)
        manager.cancelAll()
    }

    @Test
    fun mensagemDeGolpeViraAviso() {
        post("golpe", "Troquei de numero, faz um Pix urgente")
        waitUntil("o aviso não apareceu") { warnings().isNotEmpty() }

        val warning = warnings().single().notification
        assertEquals("Tem cara de golpe", warning.extras.getString(Notification.EXTRA_TITLE))
        assertEquals("Avisar Gabriel", warning.actions.single().title.toString())
        val saved = app.store.warnings.value.single()
        assertEquals(65, saved.score)
        assertEquals("Desconhecido", saved.sender)
    }

    @Test
    fun conversaComumNaoAvisaNemFicaGuardada() {
        post("comum", "Chego em casa umas 19h")
        post("golpe", "Troquei de numero, faz um Pix urgente")
        waitUntil("o aviso não apareceu") { warnings().isNotEmpty() }
        assertEquals(listOf("Troquei de numero, faz um Pix urgente"), app.store.warnings.value.map { it.message })
    }

    private fun post(tag: String, text: String) =
        shell("cmd notification post -S messaging --conversation Desconhecido --message Desconhecido:'$text' $tag x")

    private fun warnings() = manager.activeNotifications.filter { it.notification.channelId == Notifier.CHANNEL }

    private fun waitUntil(failure: String, condition: () -> Boolean) {
        repeat(75) {
            if (condition()) return
            Thread.sleep(200)
        }
        assertTrue("$failure. Avisos: ${app.store.warnings.value}", condition())
    }

    /** executeShellCommand não entende aspas: o comando vai por um sh de verdade. */
    private fun shell(command: String): String {
        val (output, input) = InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommandRw("sh")
        android.os.ParcelFileDescriptor.AutoCloseOutputStream(input).use { it.write("$command\n".toByteArray()) }
        return android.os.ParcelFileDescriptor.AutoCloseInputStream(output).use { it.readBytes().decodeToString() }
    }

    private companion object {
        const val SHELL = "com.android.shell"
    }
}
