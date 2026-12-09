package com.theermite.hoso.recording

/**
 * Règles pures de l'enregistrement local (brique A3), testables sur la JVM :
 * le nom du fichier et la garde d'espace disque.
 */
object LocalRecording {

    /** Durée minimale qu'on exige avant de laisser démarrer un enregistrement. */
    const val MIN_MINUTES = 10

    fun fileName(year: Int, month: Int, day: Int, hour: Int, minute: Int, second: Int): String =
        "Hoso_%04d-%02d-%02d_%02d-%02d-%02d.mp4".format(year, month, day, hour, minute, second)

    /** Minutes d'enregistrement que tiendrait [freeBytes] au débit donné (0 si l'espace est nul). */
    fun minutesAvailable(freeBytes: Long, videoKbps: Int, audioKbps: Int): Int {
        val bytesPerSecond = (videoKbps + audioKbps) * 1000L / 8
        if (freeBytes <= 0 || bytesPerSecond <= 0) return 0
        return (freeBytes / bytesPerSecond / 60).toInt()
    }

    fun canRecord(freeBytes: Long, videoKbps: Int, audioKbps: Int): Boolean =
        minutesAvailable(freeBytes, videoKbps, audioKbps) >= MIN_MINUTES
}
