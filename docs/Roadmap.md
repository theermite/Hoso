# Hoso — Roadmap Features

> Source of truth for the streaming app feature plan. Validated by Jay
> on 2026-05-29 after the StreamPack Twitch audio fix landed.
> Order is dependency-driven, not chronological.

## Status legend

- ⬜ Not started
- 🟡 In progress
- ✅ Done
- ⏸️ Deferred (waiting on something)
- ❌ Dropped

## Groupe 1 — Fondations (faible risque, débloque le reste)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G1.1 | Auto-save preferences étendu | Étend `StreamConfig` (déjà existant) pour stocker tous les nouveaux réglages des features suivantes (présets destination, alpha overlay, comportements mute, etc.). | Petit | ✅ `58dc549` |
| G1.2 | Multi-destination (présets) | Préset par destination : Twitch / YouTube Live / Kick / custom RTMP. Stockage clé / URL / résolution / bitrate par préset. UI : spinner ou liste de profils. Repose sur G1.1. | Moyen | ✅ `951aced` |

## Groupe 2 — UX overlay (polish, faible risque)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G2.1 | Overlay transparence auto | Timer 5-10 s sans touch → anim alpha vers ~30 %. Touch / drag → restore 100 %. Côté `OverlayService` uniquement. | Petit | ✅ `915e94e` (7 s, 30 %) |

## Groupe 3 — Contrôles live (UX streamer immédiat)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G3.1 | Mute mic | `IAudioInput.isMuted` via `IWithAudioSource` (StreamPack SDK natif). Bouton overlay sky blue / danger red. | Petit-Moyen | ✅ a903479 |
| G3.2 | Pause stream | Masque opaque plein écran (TYPE_APPLICATION_OVERLAY MATCH_PARENT) capté par MediaProjection + force-mute. State machine sauvegarde mute pré-masque. Z-order via remove+re-add des contrôles. | Moyen | ✅ 61ad178 |
| G3.3 | Privacy mode | Réutilise la machinerie G3.2 avec `MASK_PRIVACY` + label dédié. 1-tap sur bouton privacy = mute + masque opaque. | Moyen | ✅ 09bbb08 |

## Groupe 4 — Robustesse réseau (stream fiable mobile)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G4.1 | Auto-reconnect RTMP | Watcher sur `streamer.isOpenFlow` (drop(1), distinctUntilChanged) détecte les déco non voulues. Backoff 1 → 2 → 5 → 10 → 15 → 30 s puis cap 30 s, 20 tentatives ≈ 8 min. Service rappelle `startStream(descriptor)` lui-même via URL capturée par `ACTION_REMEMBER_URL`. Notification FGS live ("Reconnexion n/20") + Toast overlay perte/reprise/abandon. | Moyen | ✅ bea7df2 |
| G4.5 | Overlay collapse/expand | Rangée de boutons permanente non-ergonomique en stream. Bascule vers état COLLAPSED (un seul trigger 48dp draggable) ↔ EXPANDED (rangée complète centrée à l'écran). Auto-collapse 5 s d'inactivité, auto-expand forcé sur activation masque (mute/privacy/pause) pour garder Resume à un tap. Zone HUD réservée (`visibility=gone`) pour câblage G5.1. Design icônes/palette différé jusqu'à intégration complète des features. | Moyen | ✅ 9832348 |

## Groupe 5 — Instrumentation (HUD)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G5.1 | HUD overlay live stats | Audit SDK livré : RTMP n'expose pas FPS / RTT / frame-drops (SRT-only). Scope honnête retenu : durée HH:MM:SS depuis premier startStream (survit aux reconnexions), bitrate sortant via `TrafficStats.getUidTxBytes` (delta 1 s — proxy du RTMP qui domine le trafic UID), état connexion (LIVE / RECONNEXION n/20 / PERDU) dérivé du watcher G4.1, état mic. Ticker 1 Hz actif uniquement en EXPANDED (zéro coût en COLLAPSED). | Moyen | ✅ 1e16ad7 |

## Groupe 6 — Intégrations externes (réseau + UI complexes)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G6.1 | Streamer.bot bridge | WebSocket client vers Streamer.bot (port local PC ou exposé). Permet alerts / commandes depuis mobile. Auth + reconnexion. | Moyen | ❌ Retiré 2026-06-14 (`32ae79a`) — pas prioritaire + 2e service `specialUse` (risque Play Store) |
| G6.2 | Chat overlay (Twitch IRC) | TwitchIrcClient maison (SSL justinfan, IRCv3 tags, exp backoff). ChatBubbleService FGS specialUse. Bulle overlay libre (drag sans edge-snap), 3 tailles, cycle opacité, auto-fade, badge unread, PRIVACY/PAUSE hide. Bouton chat dans EXPANDED + pastille COLLAPSED. | Gros | ✅ 5c42bea → a151be7 |

## Groupe 7 — Audio avancé (R&D)

| # | Feature | Notes techniques | Effort | Statut |
|---|---------|------------------|--------|--------|
| G7.1 | Mix audio mic + game audio | Vrai mixeur PCM logiciel : `MixedAudioSource` composite (mic + `AudioPlaybackCapture`), in-place 16-bit signed PCM avec clipping ±32767. Gains permil AtomicInteger lock-free (mic 100% / jeu 60% défaut), persistance globale via prefs (hardware-bound, pas par préset). Sliders live MainActivity (MIX uniquement) + overlay EXPANDED. FGS bitmask `MEDIA_PROJECTION \| MICROPHONE`. Bug racine : `position()` → `capacity()` (AudioRecord.read ne déplace pas position). | Gros | ✅ Phase B.2 (9b15518 + 4fe55a5 + ff30e35 + 6e5392b) |

## Groupe 8 — Chantier A : fiabiliser le direct mobile (décidé par Jay le 2026-12-09)

Objectif : un direct depuis le téléphone, sans ordinateur, stable et efficace. Ordre fixé par Jay.

| # | Brique | Notes | Statut |
|---|--------|-------|--------|
| A1 | Débit adaptatif | Le débit baisse seul si le réseau faiblit, remonte doucement ensuite. Plafond = débit choisi par l'utilisateur. Signal : images abandonnées côté RTMP | 🟡 |
| A2 | Garde-fous réseau et veille | Verrou d'éveil, reprise au changement Wi-Fi/4G | 🟡 code livré, preuve réelle au direct d'essai |
| A3 | Enregistrement local | Pendant le direct (demandé par Jay le 2026-07-02) | 🟢 prouvé sur téléphone le 2026-12-09 (direct + copie MP4 lisible, débit adapté). Reste : reconnexion avec copie. Dossier affiché dans l'appli (Films › Hoso) |
| A4 | Ergonomie | Résumé de config visible dans les cartes repliées, libellé « Twitch (Twitch) », petits textes 11 sp | ⬜ |
| A5 | Connexion Twitch par code | Même principe que Hikari (flux « device code », identifiant public, droit `channel:read:stream_key`). Identifiant de Hikari réutilisé en attendant un identifiant propre à Hoso (Jay) | 🟡 code livré, bouton dans Destination ; autorisation de bout en bout à finir par Jay. Prévoir PRIVACY.md + formulaire Play |
| A6 | Direct d'essai réel | Avec le micro, pour prouver le son | ⬜ |
| A7 | Connexion YouTube | Après vérification de la contrainte Google (vérification du projet, sinon connexion expirant à 7 jours). La clé collée à la main reste possible | ⬜ |
| A8 | Direct simultané | **Facultatif** (réglage à activer). Après A1, A2, A3. Option relais serveur à comparer | ⬜ |
| A9 | Caméra face | En dernier : le stream mobile se fait habituellement sans caméra | ⬜ |

### Maquette d'ergonomie (idée de Jay, 2026-12-09)
Une fois le chantier terminé, selon l'état de l'application, faire une **maquette** pour ajuster
l'ergonomie de l'écran principal **et de l'overlay** (la bulle flottante). Pourquoi : l'application a
été créée il y a plusieurs mois et la façon de concevoir une ergonomie a beaucoup progressé depuis.
Non démarré, à décider quand A1 à A9 sont posés. Passer par la règle `Interface` et la maquette avant tout code d'interface.

### Points relevés à l'état des lieux (2026-12-09)
- Le fork StreamPack porte 2 fichiers modifiés non commités (horodatages audio et vidéo séparés pour le RTMP).
  Ils sont **dans les builds locaux** mais pas dans le dépôt du fork : à valider au direct d'essai (A6) puis committer.
- Le S25 Ultra n'est pas un appareil de Jay : le bug reste un risque pour les testeurs, pas un bloqueur personnel.
- Appareil de référence : Realme CPH2173, Android 14, version 1.1.0 (code 12) installée le 2026-12-09.

## Ordre d'exécution validé (2026-05-29)

1. **G1.1 + G1.2 + G2.1** — fondation + quick win UX (livrable cohérent, zéro risque sur le pipeline streaming) — ✅ livré 2026-05-30
2. **G3.1 + G3.2 + G3.3** — contrôles essentiels live — ✅ livré 2026-05-30 (a903479 + 61ad178 + 09bbb08)
3. **G4.1** — fiabilité mobile — ✅ livré 2026-05-30 (bea7df2)
4. **G4.5** — ergonomie overlay (collapse/expand) — ✅ livré 2026-05-30 (9832348)
5. **G5.1** — instrumentation streamer (HUD honnête) — ✅ livré 2026-05-30 (1e16ad7)
6. **G7.1 Phase B.2** — mix audio mic + jeu — ✅ livré 2026-05-30 (9b15518 + 4fe55a5 + ff30e35 + 6e5392b)
7. **G6.2** — chat overlay Twitch IRC — ✅ livré 2026-05-31 (5c42bea → a151be7)
8. **Design pass** — Material Symbols Rounded, pill containers, state backgrounds — ✅ livré 2026-05-31 (1cfb792)
9. ~~**G6.1** — Streamer.bot bridge~~ — ❌ retiré 2026-06-14 (réduction risque Play Store `specialUse`)

## Méthodologie pour chaque feature

Per `rules/Quality.md` + `rules/Workflows.md` :

- Reformulation avant code (>1 fichier ou comportement visible)
- TDG : tests d'abord (où c'est testable côté JVM — `StreamConfig`, parsers, état overlay)
- Atomic commits — un commit par feature minimum, par sous-étape si feature grosse
- Backup tag tous les 3-4 commits
- Veille proactive si bloqué > 1-2 cycles (memory rule `feedback_proactive_veille.md`)
- Session report par jour de travail dans `docs/Sessions/`
- Mise à jour de ce fichier (statut) à la fin de chaque feature

## Hors-roadmap (déjà fait — 2026-05-29)

- ✅ Fix audio FGS bitmask + MIC source + ILogger verbose (commit `ad8e7a0`)
- ✅ Gradle 8.13 + AGP 8.13.1 (commit `32c15ca`)
- ✅ Fork StreamPack `fix/twitch-audio-race-hoso` + composite build (commit `fe9bb70` + fork `1141dd7`)
- ✅ Fix `unbindService` manquant dans `stoppedReceiver` (commit `09d6367`)
- ✅ Push fork sur `github.com/theermite/StreamPack`
- ✅ PR upstream `ThibaultBee/StreamPack#294`
