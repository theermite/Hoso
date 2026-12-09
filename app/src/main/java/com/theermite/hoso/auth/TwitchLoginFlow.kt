package com.theermite.hoso.auth

import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.theermite.hoso.R
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/**
 * Écran de connexion Twitch : affiche le code, ouvre la page d'autorisation,
 * attend l'accord puis rend le nom de la chaîne et la clé de stream.
 * Aucun jeton n'est conservé : il sert une fois, puis disparaît.
 */
class TwitchLoginFlow(
    private val activity: AppCompatActivity,
    private val onConnected: (login: String, streamKey: String) -> Unit,
) {
    private var job: Job? = null
    private var dialog: AlertDialog? = null

    fun start() {
        job?.cancel()
        job = activity.lifecycleScope.launch {
            val code = withContext(Dispatchers.IO) { TwitchLoginClient.startDeviceFlow() }
            if (code == null) {
                toast(R.string.twitch_login_error_network)
                return@launch
            }
            show(code)
            openBrowser(code.verificationUri)
            val token = waitForToken(code) ?: return@launch
            val result = withContext(Dispatchers.IO) { fetchChannel(token) }
            dialog?.dismiss()
            if (result == null) {
                toast(R.string.twitch_login_error_key)
            } else {
                onConnected(result.first, result.second)
                Toast.makeText(
                    activity,
                    activity.getString(R.string.twitch_login_done, result.first),
                    Toast.LENGTH_LONG,
                ).show()
            }
        }
    }

    private fun show(code: TwitchLogin.DeviceCode) {
        dialog = AlertDialog.Builder(activity)
            .setTitle(R.string.twitch_login_title)
            .setMessage(activity.getString(R.string.twitch_login_message, code.userCode))
            .setNeutralButton(R.string.twitch_login_open, null)
            .setNegativeButton(R.string.action_cancel) { _, _ -> job?.cancel() }
            .setOnCancelListener { job?.cancel() }
            .show()
        // Le bouton « Ouvrir Twitch » ne doit pas fermer la fenêtre.
        dialog?.getButton(AlertDialog.BUTTON_NEUTRAL)
            ?.setOnClickListener { openBrowser(code.verificationUri) }
    }

    private suspend fun waitForToken(code: TwitchLogin.DeviceCode): String? {
        var interval = code.intervalSec.coerceAtLeast(1)
        val deadline = System.currentTimeMillis() + code.expiresInSec * 1000L
        while (activity.lifecycleScope.isActive && System.currentTimeMillis() < deadline) {
            delay(interval * 1000L)
            when (val poll = withContext(Dispatchers.IO) { TwitchLoginClient.pollToken(code.deviceCode) }) {
                is TwitchLogin.Poll.Token -> return poll.accessToken
                TwitchLogin.Poll.Pending -> Unit
                TwitchLogin.Poll.SlowDown -> interval += 5
                TwitchLogin.Poll.Denied -> return fail(R.string.twitch_login_denied)
                TwitchLogin.Poll.Expired -> return fail(R.string.twitch_login_expired)
                is TwitchLogin.Poll.Failed -> return fail(R.string.twitch_login_error_network)
            }
        }
        return fail(R.string.twitch_login_expired)
    }

    private fun fetchChannel(token: String): Pair<String, String>? {
        val user = TwitchLoginClient.fetchUser(token) ?: return null
        val key = TwitchLoginClient.fetchStreamKey(token, user.id) ?: return null
        return user.login to key
    }

    private fun fail(message: Int): String? {
        dialog?.dismiss()
        toast(message)
        return null
    }

    private fun toast(message: Int) =
        Toast.makeText(activity, message, Toast.LENGTH_LONG).show()

    private fun openBrowser(url: String) {
        val uri = Uri.parse(url)
        // Le navigateur par défaut, pas l'appli Twitch : elle capte le lien
        // mais n'affiche qu'un écran noir (constaté sur le téléphone de Jay).
        val inBrowser = Intent.makeMainSelectorActivity(
            Intent.ACTION_MAIN, Intent.CATEGORY_APP_BROWSER,
        ).setData(uri)
        try {
            activity.startActivity(inBrowser)
        } catch (_: Exception) {
            try {
                activity.startActivity(Intent(Intent.ACTION_VIEW, uri))
            } catch (_: Exception) {
                // Rien pour ouvrir le lien : le code affiché reste utilisable à la main.
            }
        }
    }
}
