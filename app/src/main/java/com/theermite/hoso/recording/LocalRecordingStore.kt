package com.theermite.hoso.recording

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Environment
import android.os.StatFs
import android.provider.MediaStore
import com.theermite.hoso.config.StreamConfig
import java.util.Calendar

/**
 * Partie Android de l'enregistrement local (A3) : où écrire le fichier et combien de place reste.
 * Le fichier va dans Films/Hoso via MediaStore : aucune permission de stockage nécessaire (API 29+),
 * et il apparaît tout de suite dans la galerie.
 */
object LocalRecordingStore {

    fun freeBytes(): Long = try {
        StatFs(Environment.getExternalStorageDirectory().path).availableBytes
    } catch (_: Exception) {
        0L
    }

    /** Vrai si la personne l'a demandé ET que le téléphone peut tenir au moins 10 minutes. */
    fun shouldRecord(config: StreamConfig): Boolean =
        config.recordLocally && LocalRecording.canRecord(
            freeBytes = freeBytes(),
            videoKbps = config.videoBitrate,
            audioKbps = config.audioBitrate / 1000
        )

    /** Crée l'entrée MediaStore du fichier du jour et renvoie son adresse, ou null si refusé. */
    fun createVideoUri(context: Context): Uri? {
        val now = Calendar.getInstance()
        val name = LocalRecording.fileName(
            now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, now.get(Calendar.DAY_OF_MONTH),
            now.get(Calendar.HOUR_OF_DAY), now.get(Calendar.MINUTE), now.get(Calendar.SECOND)
        )
        val values = ContentValues().apply {
            put(MediaStore.Video.Media.DISPLAY_NAME, name)
            put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
            put(MediaStore.Video.Media.RELATIVE_PATH, "${Environment.DIRECTORY_MOVIES}/Hoso")
        }
        return try {
            context.contentResolver.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, values)
        } catch (_: Exception) {
            null
        }
    }
}
