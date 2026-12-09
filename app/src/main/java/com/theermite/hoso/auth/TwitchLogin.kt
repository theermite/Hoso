package com.theermite.hoso.auth

import org.json.JSONException
import org.json.JSONObject

/**
 * Connexion Twitch « device code » : l'utilisateur ouvre une adresse, saisit un
 * code, Hoso reçoit un jeton le temps de lire la clé de stream, puis l'oublie.
 * Ce fichier ne contient que la lecture des réponses de Twitch (testée sur la
 * JVM) ; les appels réseau sont dans [TwitchLoginClient].
 */
object TwitchLogin {
    /**
     * Identifiant PUBLIC d'application (pas un secret) : celui déjà enregistré
     * pour Hikari. Il s'affiche sur l'écran d'autorisation de Twitch.
     */
    const val CLIENT_ID = "5ez59v2hqqihv3z13rkyg6m9eoqt41"

    /** Le strict nécessaire : lire la clé de stream de la chaîne connectée. */
    const val SCOPE = "channel:read:stream_key"

    const val DEFAULT_INTERVAL_SEC = 5

    data class DeviceCode(
        val deviceCode: String,
        val userCode: String,
        val verificationUri: String,
        val expiresInSec: Int,
        val intervalSec: Int,
    )

    data class User(val id: String, val login: String)

    sealed class Poll {
        object Pending : Poll()
        object SlowDown : Poll()
        object Denied : Poll()
        object Expired : Poll()
        data class Token(val accessToken: String) : Poll()
        data class Failed(val reason: String) : Poll()
    }

    fun parseDeviceCode(body: String): DeviceCode? = try {
        val o = JSONObject(body)
        val device = o.optString("device_code")
        val user = o.optString("user_code")
        val uri = o.optString("verification_uri")
        if (device.isEmpty() || user.isEmpty() || uri.isEmpty()) {
            null
        } else {
            DeviceCode(
                deviceCode = device,
                userCode = user,
                verificationUri = uri,
                expiresInSec = o.optInt("expires_in", 600),
                intervalSec = o.optInt("interval", DEFAULT_INTERVAL_SEC),
            )
        }
    } catch (_: JSONException) {
        null
    }

    fun parseTokenResponse(httpCode: Int, body: String): Poll {
        val o = try {
            JSONObject(body)
        } catch (_: JSONException) {
            return Poll.Failed("HTTP $httpCode")
        }
        val token = o.optString("access_token")
        if (httpCode == 200 && token.isNotEmpty()) return Poll.Token(token)
        return when (val message = o.optString("message")) {
            "authorization_pending" -> Poll.Pending
            "slow_down" -> Poll.SlowDown
            "access_denied" -> Poll.Denied
            "invalid device code" -> Poll.Expired
            else -> Poll.Failed(message.ifEmpty { "HTTP $httpCode" })
        }
    }

    fun parseUser(body: String): User? = try {
        val first = JSONObject(body).optJSONArray("data")?.optJSONObject(0)
        val id = first?.optString("id").orEmpty()
        val login = first?.optString("login").orEmpty()
        if (id.isEmpty() || login.isEmpty()) null else User(id, login)
    } catch (_: JSONException) {
        null
    }

    fun parseStreamKey(body: String): String? = try {
        JSONObject(body).optJSONArray("data")?.optJSONObject(0)
            ?.optString("stream_key").orEmpty().ifEmpty { null }
    } catch (_: JSONException) {
        null
    }
}
