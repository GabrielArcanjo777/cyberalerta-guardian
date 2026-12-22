package com.cyberalerta.guardian

import android.app.Notification
import android.app.NotificationManager
import android.content.Intent
import android.os.Build
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.core.app.NotificationManagerCompat
import androidx.test.core.app.ActivityScenario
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
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Uma notificação de conversa de verdade passa pelo Android, chega no serviço e vira aviso. */
@RunWith(AndroidJUnit4::class)
class WatchTest {
    @get:Rule
    val compose = createEmptyComposeRule()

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

    /** O botão que a pessoa usa para conferir se a proteção funciona no celular dela. */
    @Test
    fun botaoTestarFazOAvisoAparecerSozinhoTodaVez() {
        ActivityScenario.launch(MainActivity::class.java).use {
            compose.onNodeWithText("Vigiando o seu WhatsApp.").assertIsDisplayed()
            repeat(2) { round ->
                compose.onNodeWithText("Testar agora").performScrollTo().performClick()
                waitUntil("o aviso do teste não apareceu") { app.store.warnings.value.size == round + 1 }
            }
        }
        waitUntil("a notificação não apareceu") { warnings().size == 2 }
        assertEquals("Tem cara de golpe", warnings().first().notification.extras.getString(Notification.EXTRA_TITLE))
    }

    @Test
    fun tocarNoAvisoMostraOGolpeMesmoComOCadastroAberto() {
        app.store.saveContact(null)
        lateinit var activity: MainActivity
        // Sem use: o cenário perde a tela de vista quando ela recebe outro Intent.
        ActivityScenario.launch(MainActivity::class.java).onActivity { activity = it }
        try {
            compose.onNodeWithText("Cadastrar").performScrollTo().performClick()
            compose.onNodeWithText("Nome").assertIsDisplayed()
            post("golpe", "Troquei de numero, faz um Pix urgente")
            waitUntil("o aviso não apareceu") { app.store.warnings.value.isNotEmpty() }
            val id = app.store.warnings.value.first().id
            activity.startActivity(Intent(activity, MainActivity::class.java).putExtra(MainActivity.EXTRA_WARNING, id))
            compose.waitUntil(5_000) { compose.onAllNodesWithText("Tem cara de golpe").fetchSemanticsNodes().isNotEmpty() }
        } finally {
            activity.finish()
        }
    }

    /** Se o serviço ficar parado, ao voltar ele lê o que chegou nesse meio-tempo. */
    @Test
    fun leOQueChegouEnquantoEstavaDesligado() {
        shell("cmd notification disallow_listener $listener")
        waitUntil("o serviço não desligou") {
            app.packageName !in NotificationManagerCompat.getEnabledListenerPackages(app)
        }
        post("golpe", "Troquei de numero, faz um Pix urgente agora")
        Thread.sleep(1_000)
        assertEquals(emptyList<Any>(), app.store.warnings.value)
        shell("cmd notification allow_listener $listener")
        waitUntil("a mensagem antiga não foi lida") { app.store.warnings.value.isNotEmpty() }
    }

    @Test
    fun conversaComumNaoAvisaNemFicaGuardada() {
        val before = app.store.read.value
        post("comum", "Chego em casa umas 19h")
        waitUntil("a mensagem comum não foi lida") { app.store.read.value == before + 1 }
        post("golpe", "Troquei de numero, faz um Pix urgente")
        waitUntil("o aviso não apareceu") { warnings().isNotEmpty() }
        assertEquals(listOf("Troquei de numero, faz um Pix urgente"), app.store.warnings.value.map { it.message })
    }

    private fun post(tag: String, text: String) =
        shell("cmd notification post -S messaging --conversation Desconhecido --message Desconhecido:'$text' $tag x")

    /** Com vários avisos o Android cria sozinho uma notificação de resumo, que não conta. */
    private fun warnings() = manager.activeNotifications.filter {
        it.notification.channelId == Notifier.CHANNEL && it.notification.flags and Notification.FLAG_GROUP_SUMMARY == 0
    }

    private fun waitUntil(failure: String, condition: () -> Boolean) {
        repeat(75) {
            if (condition()) return
            Thread.sleep(200)
        }
        assertTrue("$failure. Lista: ${app.store.warnings.value}. Na tela: ${warnings()}", condition())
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
