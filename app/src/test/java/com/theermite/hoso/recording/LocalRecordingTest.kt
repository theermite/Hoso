package com.theermite.hoso.recording

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Brique A3 — enregistrement local pendant le direct. Deux règles pures :
 * le nom du fichier (daté, sans caractère interdit) et la garde d'espace disque
 * (refuser de démarrer si le téléphone ne peut pas tenir au moins 10 minutes).
 */
class LocalRecordingTest {

    @Test
    fun `file name carries the date and time and the mp4 extension`() {
        assertEquals(
            "Hoso_2026-12-09_20-23-05.mp4",
            LocalRecording.fileName(year = 2026, month = 12, day = 9, hour = 20, minute = 23, second = 5)
        )
    }

    @Test
    fun `file name pads single digits`() {
        assertEquals(
            "Hoso_2026-01-02_03-04-05.mp4",
            LocalRecording.fileName(2026, 1, 2, 3, 4, 5)
        )
    }

    @Test
    fun `minutes available follow the bitrate`() {
        // 1 Go libre, 4000 + 128 kbit/s = 516 000 octets/s -> ~32 min
        assertEquals(32, LocalRecording.minutesAvailable(1_000_000_000L, videoKbps = 4_000, audioKbps = 128))
    }

    @Test
    fun `zero or negative free space gives zero minutes`() {
        assertEquals(0, LocalRecording.minutesAvailable(0L, 4_000, 128))
        assertEquals(0, LocalRecording.minutesAvailable(-5L, 4_000, 128))
    }

    @Test
    fun `can record only with at least ten minutes of room`() {
        assertTrue(LocalRecording.canRecord(1_000_000_000L, 4_000, 128))
        // 100 Mo = ~3 min a 4 Mbit/s
        assertFalse(LocalRecording.canRecord(100_000_000L, 4_000, 128))
    }

    @Test
    fun `an absurd zero bitrate never divides by zero`() {
        assertEquals(0, LocalRecording.minutesAvailable(1_000_000_000L, 0, 0))
    }
}
