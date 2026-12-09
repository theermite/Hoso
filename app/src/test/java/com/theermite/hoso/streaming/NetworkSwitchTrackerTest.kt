package com.theermite.hoso.streaming

import org.junit.Assert.assertEquals
import org.junit.Test

/**
 * Brique A2 — garde-fous réseau. [NetworkSwitchTracker] décide quoi faire quand Android annonce
 * un réseau disponible : rien, forcer une reconnexion tout de suite (le téléphone est passé du
 * Wi-Fi à la 4G, l'ancienne connexion est morte mais peut mettre longtemps à le dire), ou relancer
 * la boucle de reconnexion (le réseau est revenu pendant qu'on attendait).
 */
class NetworkSwitchTrackerTest {

    @Test
    fun `nothing happens when not streaming`() {
        val t = NetworkSwitchTracker()
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(1, streaming = false, reconnecting = false))
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(2, streaming = false, reconnecting = false))
    }

    @Test
    fun `first network seen while streaming is only recorded`() {
        val t = NetworkSwitchTracker()
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(1, streaming = true, reconnecting = false))
    }

    @Test
    fun `same network announced again does nothing`() {
        val t = NetworkSwitchTracker()
        t.onAvailable(1, streaming = true, reconnecting = false)
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(1, streaming = true, reconnecting = false))
    }

    @Test
    fun `switching network while streaming forces a reconnect`() {
        val t = NetworkSwitchTracker()
        t.onAvailable(1, streaming = true, reconnecting = false) // Wi-Fi
        assertEquals(
            NetworkSwitchTracker.Action.FORCE_RECONNECT,
            t.onAvailable(2, streaming = true, reconnecting = false) // 4G
        )
        // le même réseau annoncé ensuite ne redéclenche rien
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(2, streaming = true, reconnecting = false))
    }

    @Test
    fun `network coming back during a reconnect loop restarts the loop`() {
        val t = NetworkSwitchTracker()
        t.onAvailable(1, streaming = true, reconnecting = false)
        assertEquals(
            NetworkSwitchTracker.Action.RESTART_LOOP,
            t.onAvailable(1, streaming = true, reconnecting = true)
        )
    }

    @Test
    fun `losing the network then getting another one while connected forces a reconnect`() {
        val t = NetworkSwitchTracker()
        t.onAvailable(1, streaming = true, reconnecting = false)
        assertEquals(
            NetworkSwitchTracker.Action.FORCE_RECONNECT,
            t.onAvailable(2, streaming = true, reconnecting = false)
        )
    }

    @Test
    fun `losing the network then getting the same one back does nothing if the stream survived`() {
        val t = NetworkSwitchTracker()
        t.onAvailable(1, streaming = true, reconnecting = false)
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(1, streaming = true, reconnecting = false))
    }

    @Test
    fun `reset forgets the network so a new stream starts clean`() {
        val t = NetworkSwitchTracker()
        t.onAvailable(1, streaming = true, reconnecting = false)
        t.reset()
        assertEquals(NetworkSwitchTracker.Action.NONE, t.onAvailable(2, streaming = true, reconnecting = false))
    }
}
