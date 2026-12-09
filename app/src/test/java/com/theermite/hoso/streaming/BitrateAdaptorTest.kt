package com.theermite.hoso.streaming

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/**
 * Brique A1 — débit adaptatif. [BitrateAdaptor] est une petite machine à états pure
 * (aucune API Android) : chaque seconde on lui dit combien d'images ont été
 * abandonnées par le réseau, elle répond le nouveau débit visé (kbit/s) ou `null`
 * si rien ne change. Descente rapide, remontée lente, jamais au-delà du débit
 * choisi par l'utilisateur ni sous le plancher.
 */
class BitrateAdaptorTest {

    private fun adaptor(max: Int = 4_000, min: Int = 1_000) =
        BitrateAdaptor(maxKbps = max, minKbps = min)

    @Test
    fun `starts at the user's chosen bitrate and does nothing when calm`() {
        val a = adaptor()
        assertEquals(4_000, a.currentKbps)
        assertNull(a.onTick(drops = 0))
        assertEquals(4_000, a.currentKbps)
    }

    @Test
    fun `drops cut the bitrate by a quarter, rounded to 100`() {
        val a = adaptor(max = 4_000)
        assertEquals(3_000, a.onTick(drops = 3))
        assertEquals(3_000, a.currentKbps)
    }

    @Test
    fun `never goes below the floor`() {
        val a = adaptor(max = 1_200, min = 1_000)
        assertEquals(1_000, a.onTick(drops = 5))
        // déjà au plancher : plus rien à baisser
        assertNull(a.onTick(drops = 5))
        assertNull(a.onTick(drops = 5))
        assertEquals(1_000, a.currentKbps)
    }

    @Test
    fun `successive cuts are spaced by a cooldown`() {
        val a = adaptor(max = 4_000)
        assertEquals(3_000, a.onTick(drops = 2))
        // le tick suivant est dans le délai de grâce : pas de nouvelle baisse
        assertNull(a.onTick(drops = 2))
        // puis la baisse reprend si les pertes continuent
        assertEquals(2_200, a.onTick(drops = 2))
    }

    @Test
    fun `climbs back slowly after a calm period, never above the user's choice`() {
        val a = adaptor(max = 4_000)
        a.onTick(drops = 4) // 3 000
        var result: Int? = null
        // 14 secondes calmes : pas encore de remontée
        repeat(BitrateAdaptor.CALM_TICKS_BEFORE_UP - 1) { result = a.onTick(drops = 0) }
        assertNull(result)
        // la 15e déclenche +250
        assertEquals(3_250, a.onTick(drops = 0))
        // et on ne dépasse jamais le plafond
        repeat(200) { a.onTick(drops = 0) }
        assertEquals(4_000, a.currentKbps)
    }

    @Test
    fun `a drop resets the calm counter`() {
        val a = adaptor(max = 4_000)
        a.onTick(drops = 4) // 3 000
        // 14 secondes calmes, presque assez pour remonter...
        repeat(BitrateAdaptor.CALM_TICKS_BEFORE_UP - 1) { assertNull(a.onTick(drops = 0)) }
        // ...mais une perte remet le compteur à zéro et baisse encore
        assertEquals(2_200, a.onTick(drops = 1))
        // il faut de nouveau 14 secondes calmes sans remontée
        repeat(BitrateAdaptor.CALM_TICKS_BEFORE_UP - 1) { assertNull(a.onTick(drops = 0)) }
        assertEquals(2_450, a.onTick(drops = 0))
    }

    @Test
    fun `lowering the user's maximum clamps the current bitrate`() {
        val a = adaptor(max = 4_000)
        assertEquals(2_500, a.setMax(2_500))
        assertEquals(2_500, a.currentKbps)
        // relever le plafond ne remonte pas d'un coup : la remontée reste progressive
        assertNull(a.setMax(6_000))
        assertEquals(2_500, a.currentKbps)
    }

    @Test
    fun `reset restores the chosen bitrate for a new connection`() {
        val a = adaptor(max = 4_000)
        a.onTick(drops = 9)
        assertEquals(4_000, a.reset())
        assertEquals(4_000, a.currentKbps)
        assertNull(a.reset())
    }

    @Test
    fun `floor above maximum is tolerated and pinned to the maximum`() {
        val a = adaptor(max = 800, min = 1_000)
        assertEquals(800, a.currentKbps)
        assertNull(a.onTick(drops = 3))
    }
}
