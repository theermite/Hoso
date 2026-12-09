package com.theermite.hoso.auth

import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/**
 * Appels réseau de la connexion Twitch. Bloquants : à lancer hors du fil
 * principal. Rien n'est écrit sur le disque ici ; le jeton ne quitte pas la
 * mémoire et n'est jamais journalisé.
 */
object TwitchLoginClient {
    private const val DEVICE_URL = "https://id.twitch.tv/oauth2/device"
    private const val TOKEN_URL = "https://id.twitch.tv/oauth2/token"
    private const val USERS_URL = "https://api.twitch.tv/helix/users"
    private const val KEY_URL = "https://api.twitch.tv/helix/streams/key"
    private const val GRANT = "urn:ietf:params:oauth:grant-type:device_code"
    private const val TIMEOUT_MS = 15_000

    private class Response(val code: Int, val body: String)

    fun startDeviceFlow(): TwitchLogin.DeviceCode? {
        val r = post(DEVICE_URL, mapOf("client_id" to TwitchLogin.CLIENT_ID, "scopes" to TwitchLogin.SCOPE))
        return if (r.code == 200) TwitchLogin.parseDeviceCode(r.body) else null
    }

    fun pollToken(deviceCode: String): TwitchLogin.Poll {
        val r = post(
            TOKEN_URL,
            mapOf(
                "client_id" to TwitchLogin.CLIENT_ID,
                "scopes" to TwitchLogin.SCOPE,
                "device_code" to deviceCode,
                "grant_type" to GRANT,
            ),
        )
        return TwitchLogin.parseTokenResponse(r.code, r.body)
    }

    fun fetchUser(accessToken: String): TwitchLogin.User? {
        val r = get(USERS_URL, accessToken)
        return if (r.code == 200) TwitchLogin.parseUser(r.body) else null
    }

    fun fetchStreamKey(accessToken: String, broadcasterId: String): String? {
        val id = URLEncoder.encode(broadcasterId, "UTF-8")
        val r = get("$KEY_URL?broadcaster_id=$id", accessToken)
        return if (r.code == 200) TwitchLogin.parseStreamKey(r.body) else null
    }

    private fun post(url: String, form: Map<String, String>): Response {
        val payload = form.entries.joinToString("&") { (k, v) ->
            "${URLEncoder.encode(k, "UTF-8")}=${URLEncoder.encode(v, "UTF-8")}"
        }
        return request(url) {
            requestMethod = "POST"
            doOutput = true
            setRequestProperty("Content-Type", "application/x-www-form-urlencoded")
            outputStream.use { it.write(payload.toByteArray()) }
        }
    }

    private fun get(url: String, accessToken: String): Response = request(url) {
        requestMethod = "GET"
        setRequestProperty("Authorization", "Bearer $accessToken")
        setRequestProperty("Client-Id", TwitchLogin.CLIENT_ID)
    }

    private fun request(url: String, setup: HttpURLConnection.() -> Unit): Response {
        val c = URL(url).openConnection() as HttpURLConnection
        return try {
            c.connectTimeout = TIMEOUT_MS
            c.readTimeout = TIMEOUT_MS
            c.setup()
            val code = c.responseCode
            val stream = if (code in 200..299) c.inputStream else c.errorStream
            Response(code, stream?.bufferedReader()?.use { it.readText() }.orEmpty())
        } catch (e: java.io.IOException) {
            Response(-1, "")
        } finally {
            c.disconnect()
        }
    }
}
