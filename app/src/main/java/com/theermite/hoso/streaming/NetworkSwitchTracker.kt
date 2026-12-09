package com.theermite.hoso.streaming

/**
 * Garde-fou réseau (brique A2) : décide quoi faire quand Android annonce un réseau disponible.
 * Pure (aucune API Android) pour être testée sur la JVM ; le service lui donne l'identifiant du réseau.
 *
 * Pourquoi : quand le téléphone passe du Wi-Fi à la 4G, la connexion RTMP en cours est morte mais
 * peut mettre longtemps à le signaler. On force la reconnexion tout de suite. Et si le réseau
 * revient pendant qu'on attend entre deux essais, on relance la boucle au lieu d'attendre jusqu'à 30 s.
 */
class NetworkSwitchTracker {

    enum class Action { NONE, FORCE_RECONNECT, RESTART_LOOP }

    private var lastNetworkId: Long? = null

    fun onAvailable(networkId: Long, streaming: Boolean, reconnecting: Boolean): Action {
        if (!streaming) return Action.NONE
        val previous = lastNetworkId
        lastNetworkId = networkId
        return when {
            reconnecting -> Action.RESTART_LOOP
            previous != null && previous != networkId -> Action.FORCE_RECONNECT
            else -> Action.NONE
        }
    }

    /** Nouveau direct : on oublie le réseau précédent. */
    fun reset() {
        lastNetworkId = null
    }
}
