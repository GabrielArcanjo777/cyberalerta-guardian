package com.cyberalerta.guardian

import android.app.Activity
import android.app.Instrumentation
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.performTextReplacement
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.espresso.intent.Intents
import androidx.test.espresso.intent.matcher.IntentMatchers.hasAction
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.cyberalerta.guardian.data.Contact
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PhoneFlowTest {
    @get:Rule
    val compose = createEmptyComposeRule()

    private val app: GuardianApp = ApplicationProvider.getApplicationContext()
    private val scam = "Mãe, troquei de número. Preciso fazer um Pix urgente."

    @Before
    @After
    fun clean() {
        app.store.saveContact(null)
        app.store.clearWarnings()
    }

    private fun open(intent: Intent = Intent(app, MainActivity::class.java)) =
        ActivityScenario.launch<MainActivity>(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))

    /** O motor de regex do Android não é o mesmo do computador: confere tudo de novo no aparelho. */
    @Test
    fun mesmosPontosDoBackendNoAparelho() {
        val lines = InstrumentationRegistry.getInstrumentation().context.assets
            .open("conferencia.jsonl").bufferedReader().readLines()
        val different = lines.map(::JSONObject)
            .filter { app.engine.analyze(it.getString("texto")).score != it.getInt("pontos") }
            .map { it.getString("id") }
        assertTrue(lines.size >= 311)
        assertEquals(emptyList<String>(), different)
    }

    @Test
    fun digitarAnalisarEVerPorQue() {
        open().use {
            compose.onNodeWithText("Ligue a proteção do WhatsApp.").assertIsDisplayed()
            compose.onNodeWithText("Analisar uma mensagem à mão").performScrollTo().performClick()
            compose.onNodeWithText("Analisar").assertIsNotEnabled()
            compose.onNodeWithTag("mensagem").performTextInput(scam)
            compose.onNodeWithText("Analisar").performClick()
            compose.onNodeWithText("Tem cara de golpe").assertIsDisplayed()
            compose.onNodeWithText("65 de 100 pontos").assertIsDisplayed()
            compose.onNodeWithText("número novo").performScrollTo().assertIsDisplayed()
            compose.onNodeWithText("Ligue para a pessoa no número antigo, o que você já tinha salvo.")
                .performScrollTo().assertIsDisplayed()
            compose.onNodeWithText("Já paguei ou passei o código").performScrollTo().performClick()
            compose.onNodeWithText("Faça isto agora").performScrollTo().assertIsDisplayed()
        }
    }

    @Test
    fun cadastrarContatoEAvisarAbreOWhatsAppComOTextoPronto() {
        Intents.init()
        try {
            Intents.intending(hasAction(Intent.ACTION_VIEW))
                .respondWith(Instrumentation.ActivityResult(Activity.RESULT_OK, null))
            open().use {
                compose.onNodeWithText("Cadastrar").performScrollTo().performClick()
                compose.onNodeWithText("Nome").performTextInput("Gabriel")
                compose.onNodeWithText("Telefone com DDD").performTextInput("99999")
                compose.onNodeWithText("Salvar").performClick()
                compose.onNodeWithText("Confira o número. Exemplo: 21 99999 0000").assertIsDisplayed()
                compose.onNodeWithText("Telefone com DDD").performTextReplacement("21 99999-0000")
                compose.onNodeWithText("Salvar").performClick()
                compose.waitForIdle()
            }
            assertEquals(Contact("Gabriel", "5521999990000"), app.store.contact.value)
            open(share(scam)).use {
                compose.onNodeWithText("Avisar Gabriel no WhatsApp").performScrollTo().performClick()
                compose.waitForIdle()
            }
            val uri: Uri = Intents.getIntents().last { it.action == Intent.ACTION_VIEW }.data!!
            assertEquals("wa.me", uri.host)
            assertEquals("/5521999990000", uri.path)
            assertTrue(uri.getQueryParameter("text")!!.contains(scam))
        } finally {
            Intents.release()
        }
    }

    @Test
    fun compartilharDeOutroAppJaMostraOResultado() {
        open(share("Oi, chego em casa umas 19h. Beijo!")).use {
            compose.onNodeWithText("Nenhum sinal forte").assertIsDisplayed()
        }
    }

    @Test
    fun appNaoTemInternet() {
        val permissions = app.packageManager
            .getPackageInfo(app.packageName, PackageManager.GET_PERMISSIONS).requestedPermissions.orEmpty()
        assertFalse(permissions.contains(android.Manifest.permission.INTERNET))
    }

    private fun share(text: String) = Intent(app, MainActivity::class.java)
        .setAction(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
}
