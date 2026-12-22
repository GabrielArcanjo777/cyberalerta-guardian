package com.cyberalerta.guardian

import com.cyberalerta.guardian.rules.Level
import com.cyberalerta.guardian.rules.RuleEngine
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class RuleEngineTest {
    private val folder = File(System.getProperty("regras")!!)
    private val engine = RuleEngine(folder.resolve("regras/regras.json").readText())

    /** A mesma tabela que o pytest confere: servidor e celular dão os mesmos pontos. */
    @Test
    fun mesmosPontosDoBackend() {
        val lines = folder.resolve("conferencia/conferencia.jsonl").readLines()
        val different = lines.map(::JSONObject).filter { item ->
            val result = engine.analyze(item.getString("texto"))
            val signals = item.getJSONArray("sinais").let { array -> (0 until array.length()).map(array::getString) }
            result.score != item.getInt("pontos") || result.rules.map { it.id } != signals
        }
        assertTrue(lines.size >= 311)
        assertEquals(emptyList<String>(), different.map { it.getString("id") })
    }

    @Test
    fun marcaOsTrechosNoTextoOriginalComAcento() {
        val message = "Mãe, troquei de número. Preciso fazer um Pix urgente."
        val result = engine.analyze(message)
        assertEquals(Level.HIGH, result.level)
        assertEquals(65, result.score)
        assertEquals(listOf("troquei de número", "Pix", "urgente"), result.marks.map { message.substring(it) })
    }

    @Test
    fun marcasFuncionamComEmojiNaFrente() {
        val message = "🚨🚨 URGENTE: faça o PIX já"
        assertEquals(listOf("URGENTE", "PIX"), engine.analyze(message).marks.map { message.substring(it) })
    }

    @Test
    fun conversaComumNaoTemSinal() {
        val result = engine.analyze("Oi, chego em casa umas 19h. Beijo!")
        assertEquals(Level.LOW, result.level)
        assertTrue(result.marks.isEmpty())
        assertEquals(1, result.steps.size)
    }
}
