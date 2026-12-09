package com.theermite.hoso.streaming

/**
 * Débit adaptatif (brique A1) : machine à états pure, sans API Android, donc testable sur la JVM.
 *
 * Chaque seconde, l'appelant indique combien d'images le réseau a fait abandonner ([onTick]).
 * Règles :
 * - des pertes : le débit visé baisse d'un quart (arrondi à 100 kbit/s), jamais sous [minKbps] ;
 *   deux baisses successives sont espacées de [CUT_COOLDOWN_TICKS] secondes pour laisser
 *   à l'encodeur le temps de s'ajuster ;
 * - [CALM_TICKS_BEFORE_UP] secondes sans perte : le débit remonte de [UP_STEP_KBPS], jamais
 *   au-delà de [maxKbps] (le débit choisi par la personne) ;
 * - une perte remet à zéro le compte des secondes calmes.
 *
 * Pourquoi descente rapide et remontée lente : une coupure coûte plus cher à l'audience qu'une image
 * un peu moins nette, et remonter trop vite fait osciller le flux.
 */
class BitrateAdaptor(maxKbps: Int, private val minKbps: Int) {

    /** Plafond : le débit choisi par la personne. Le plancher ne peut pas le dépasser. */
    var maxKbps: Int = maxKbps
        private set

    var currentKbps: Int = maxKbps
        private set

    private var calmTicks = 0
    private var ticksSinceCut = CUT_COOLDOWN_TICKS

    private fun floorKbps() = minOf(minKbps, maxKbps)

    /** @return le nouveau débit visé en kbit/s, ou `null` s'il ne change pas. */
    fun onTick(drops: Int): Int? {
        ticksSinceCut++
        if (drops > 0) {
            calmTicks = 0
            if (ticksSinceCut < CUT_COOLDOWN_TICKS) return null
            val target = maxOf(floorKbps(), roundDown(currentKbps * CUT_FACTOR))
            if (target >= currentKbps) return null
            ticksSinceCut = 0
            currentKbps = target
            return target
        }
        calmTicks++
        if (calmTicks >= CALM_TICKS_BEFORE_UP && currentKbps < maxKbps) {
            calmTicks = 0
            currentKbps = minOf(maxKbps, currentKbps + UP_STEP_KBPS)
            return currentKbps
        }
        return null
    }

    /**
     * La personne change son débit maximum. Baisser le plafond applique tout de suite ;
     * le relever ne remonte pas d'un coup, la remontée reste progressive.
     */
    fun setMax(newMaxKbps: Int): Int? {
        maxKbps = newMaxKbps
        if (currentKbps > maxKbps) {
            currentKbps = maxKbps
            return currentKbps
        }
        return null
    }

    /** Nouvelle connexion : on repart du débit choisi. */
    fun reset(): Int? {
        calmTicks = 0
        ticksSinceCut = CUT_COOLDOWN_TICKS
        if (currentKbps == maxKbps) return null
        currentKbps = maxKbps
        return currentKbps
    }

    private fun roundDown(kbps: Double): Int = (kbps / 100).toInt() * 100

    companion object {
        const val CALM_TICKS_BEFORE_UP = 15
        const val CUT_COOLDOWN_TICKS = 2
        const val UP_STEP_KBPS = 250
        private const val CUT_FACTOR = 0.75
    }
}
