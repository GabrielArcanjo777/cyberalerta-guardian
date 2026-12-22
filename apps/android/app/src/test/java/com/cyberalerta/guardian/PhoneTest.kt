package com.cyberalerta.guardian

import com.cyberalerta.guardian.data.normalizePhone
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PhoneTest {
    @Test
    fun aceitaOsJeitosComunsDeDigitar() {
        listOf("21 99999-0000", "(21) 99999-0000", "021 99999 0000", "+55 21 99999-0000", "5521999990000").forEach {
            assertEquals(it, "5521999990000", normalizePhone(it))
        }
        assertEquals("552133330000", normalizePhone("21 3333-0000"))
    }

    @Test
    fun recusaNumeroIncompleto() {
        listOf("", "99999-0000", "abc", "1234567890123456").forEach { assertNull(it, normalizePhone(it)) }
    }
}
