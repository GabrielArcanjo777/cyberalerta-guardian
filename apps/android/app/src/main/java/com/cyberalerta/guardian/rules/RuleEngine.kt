package com.cyberalerta.guardian.rules

import org.json.JSONArray
import org.json.JSONObject
import java.text.Normalizer
import java.util.Locale

enum class Level { LOW, MEDIUM, HIGH }

class Rule(
    val id: String,
    val name: String,
    val weight: Int,
    val advice: String?,
    val patterns: List<Regex>,
)

data class Analysis(
    val message: String,
    val score: Int,
    val level: Level,
    val rules: List<Rule>,
    /** Trechos da mensagem original que dispararam alguma regra. */
    val marks: List<IntRange>,
    val steps: List<String>,
)

/** As mesmas contas do backend (backend/app/rules), com o mesmo regras.json. */
class RuleEngine(json: String) {
    private val caseThreshold: Int
    private val alertThreshold: Int
    private val rules: List<Rule>
    private val lowAdvice: List<String>
    private val riskAdvice: List<String>
    val ifAlreadyHappened: List<String>

    init {
        val root = JSONObject(json)
        caseThreshold = root.getInt("casoAPartirDe")
        alertThreshold = root.getInt("alertaAPartirDe")
        rules = root.getJSONArray("regras").objects().map { item ->
            Rule(
                id = item.getString("id"),
                name = item.getString("nome"),
                weight = item.getInt("peso"),
                advice = if (item.has("conselho")) item.getString("conselho") else null,
                patterns = item.getJSONArray("padroes").strings().map(::Regex),
            )
        }
        val advice = root.getJSONObject("conselhos")
        lowAdvice = advice.getJSONArray("baixo").strings()
        riskAdvice = advice.getJSONArray("risco").strings()
        ifAlreadyHappened = advice.getJSONArray("jaAconteceu").strings()
    }

    fun analyze(message: String): Analysis {
        val text = NormalizedText(message)
        val matched = rules.filter { rule -> rule.patterns.any { it.containsMatchIn(text.value) } }
        val score = matched.sumOf { it.weight }.coerceAtMost(100)
        val level = when {
            score >= alertThreshold -> Level.HIGH
            score >= caseThreshold -> Level.MEDIUM
            else -> Level.LOW
        }
        return Analysis(
            message = message,
            score = score,
            level = level,
            rules = matched,
            marks = matched
                .flatMap { it.patterns }
                .flatMap { it.findAll(text.value) }
                .map { text.originalRange(it.range) }
                .merged(),
            steps = if (level == Level.LOW) lowAdvice else riskAdvice + matched.mapNotNull { it.advice },
        )
    }
}

/** Texto em minúsculas, sem acento e só com ASCII, lembrando de onde veio cada letra. */
private class NormalizedText(original: String) {
    val value: String
    private val starts = ArrayList<Int>()
    private val ends = ArrayList<Int>()

    init {
        val out = StringBuilder()
        var index = 0
        while (index < original.length) {
            val size = Character.charCount(original.codePointAt(index))
            Normalizer.normalize(original.substring(index, index + size), Normalizer.Form.NFKD)
                .lowercase(Locale.ROOT)
                .codePoints().toArray()
                .filterNot(::isInvisible)
                .forEach { code ->
                    out.append(if (code in 0x20..0x7E) code.toChar() else ' ')
                    starts.add(index)
                    ends.add(index + size - 1)
                }
            index += size
        }
        value = out.toString()
    }

    fun originalRange(range: IntRange): IntRange = starts[range.first]..ends[range.last]
}

/** Acentos e caracteres de largura zero. */
private fun isInvisible(code: Int): Boolean = when (Character.getType(code).toByte()) {
    Character.NON_SPACING_MARK, Character.COMBINING_SPACING_MARK, Character.ENCLOSING_MARK, Character.FORMAT -> true
    else -> false
}

private fun List<IntRange>.merged(): List<IntRange> {
    val result = ArrayList<IntRange>()
    for (range in sortedBy { it.first }) {
        val last = result.lastOrNull()
        if (last != null && range.first <= last.last + 1) {
            result[result.lastIndex] = last.first..maxOf(last.last, range.last)
        } else {
            result.add(range)
        }
    }
    return result
}

private fun JSONArray.objects(): List<JSONObject> = (0 until length()).map(::getJSONObject)

private fun JSONArray.strings(): List<String> = (0 until length()).map(::getString)
