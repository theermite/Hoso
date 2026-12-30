#!/usr/bin/env python3
"""PreToolUse Bash|PowerShell — aucun essai automatique audible (Jay 2026-12-29 : un essai a joué du son dans son casque).

Refusé : lecture d'un son ou d'une vidéo (ffplay, mpv, vlc, ouverture du fichier, SoundPlayer, bip) sans coupure du son ;
essai de navigateur (playwright, script à fenêtre visible) dont la configuration n'a pas `--mute-audio`.
LIMITES : un son produit par le code essayé lui-même hors navigateur n'est pas vu ; le volet navigateur de l'application
n'est pas un essai automatique et n'est pas touché.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, command_repo_root, get_command, pass_through, read_hook_input  # noqa: E402
from lancements_shell import lancements  # noqa: E402

_MEDIA = re.compile(r"(?i)\.(?:mp3|wav|ogg|flac|m4a|aac|opus|mp4|webm|mkv|mov)[\"']?$")
_BRUIT = re.compile(r"(?i)\[console\]::beep|media\.soundplayer|\.playsync\(|winsound\.(?:beep|playsound|messagebeep)")
_OUVRE_PS = re.compile(r"(?im)(?:^|[;|])\s*(?:start|start-process|invoke-item|ii)\b[^;|\n]*\.(?:mp3|wav|ogg|m4a|mp4|webm)")
_OUVRIR = frozenset({"start", "start-process", "invoke-item", "ii", "xdg-open", "open", "explorer"})
_LECTEURS = frozenset({"mpv", "vlc", "mplayer", "cvlc", "aplay", "afplay", "paplay", "pw-play"})
# Ce qui ne fait que répondre : version, aide, liste des sorties.
_RENSEIGNE = frozenset({"--version", "--help", "-h", "--list-devices", "-l", "-L"})
_INTERPRETES = frozenset({"python", "python3", "py", "node", "powershell", "pwsh"})
_MUETS = frozenset({"--mute=yes", "--mute", "--no-audio", "--ao=null", "-nosound"})


def _ffplay_muet(args: list[str]) -> bool:
    return "-an" in args or ("-volume" in args and args[args.index("-volume") + 1:][:1] == ["0"])


def _lecteur_muet(programme: str, args: list[str]) -> bool:
    if _MUETS.intersection(args) or "--volume=0" in args or (args and set(args) <= _RENSEIGNE):
        return True
    return programme == "aplay" and "-D" in args and args[args.index("-D") + 1:][:1] == ["null"]


def _joue(mots: list[str]) -> bool:
    programme, args = mots[0], mots[1:]
    if programme == "ffplay":
        return not _ffplay_muet(args)
    if programme in _LECTEURS:
        return not _lecteur_muet(programme, args)
    if programme == "play" or programme in _OUVRIR:
        return any(_MEDIA.search(a) for a in args)
    return programme in _INTERPRETES and bool(_BRUIT.search(" ".join(args)))


def _sans_mute(fichiers: list[Path]) -> bool:
    return not any("mute-audio" in f.read_text(encoding="utf-8", errors="replace") for f in fichiers)


def _navigateur_sonore(mots: list[str], dossier: Path) -> bool:
    if mots[:2] == ["playwright", "test"]:
        reglages = [f for f in dossier.glob("playwright.config.*") if f.is_file()]
        return bool(reglages) and _sans_mute(reglages)
    if mots[0] not in _INTERPRETES:
        return False
    script = next((dossier / m for m in mots[1:] if m.endswith((".py", ".js", ".mjs", ".ts"))), None)
    if not script or not script.is_file():
        return False
    fenetre = re.search(r"headless\s*[=:]\s*(?:False|false)", script.read_text(encoding="utf-8", errors="replace"))
    return bool(fenetre) and _sans_mute([script])


def _refuser(quoi: str) -> None:
    block(f"BLOCKED: {quoi} — aucun essai automatique n'émet de son. RECOVERY: ffplay `-an`, mpv `--mute=yes`, navigateur "
          "`--mute-audio`, ou mesure le fichier sans le jouer (ffprobe, ffmpeg volumedetect). Pourquoi : un essai a joué dans "
          "le casque de Jay (2026-12-29).")


def main() -> None:
    _, data = read_hook_input()
    commande = get_command(data)
    if not commande:
        pass_through()
    if data.get("tool_name") == "PowerShell" and (_BRUIT.search(commande) or _OUVRE_PS.search(commande)):
        _refuser("son joué par la commande")
    dossier = command_repo_root(commande) or Path.cwd()
    for mots in lancements(commande):
        if _joue(mots):
            _refuser(f"son joué par {mots[0]}")
        if _navigateur_sonore(mots, dossier):
            _refuser("navigateur d'essai non muet : ajoute `--mute-audio` (launchOptions.args)")
    pass_through()


if __name__ == "__main__":
    main()
