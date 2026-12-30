#!/usr/bin/env python3
"""PreToolUse start_session|Bash — une séance lancée écrit son modèle et le projet qu'elle sert.

Jay 2026-12-29 : une séance a hérité d'un modèle sans choix, et un point de séances citait « Manabi » sans dire que c'est
pour le Dojo. Un lancement porte donc le champ `model` (ou `--model` en terminal) et une ligne « Projet servi : <projet> ».

Ce qui est lu est une STRUCTURE (champ d'appel, commande réellement lancée), jamais un mot. Ce garde ne juge pas QUEL modèle.
LIMITES : `hand_off_to_session` copie la conversation et le modèle, il n'a pas de champ à remplir ; une séance lancée depuis
un script n'est pas vue.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, pass_through, read_hook_input  # noqa: E402
from lancements_shell import lancements  # noqa: E402

OUTIL_START = "mcp__ccd_session__start_session"
_PROJET = re.compile(r"(?i)\bprojet\s+servi\s*[*_]*\s*:\s*\S")
# `claude <sous-commande>` qui n'ouvre aucune séance.
_SANS_SEANCE = frozenset({"--version", "-v", "--help", "-h", "mcp", "config", "update", "upgrade", "auth", "login", "logout",
                          "plugin", "plugins", "doctor", "install", "migrate-installer", "setup-token", "agents"})
# Les verbes de tmux qui lancent ou tapent quelque chose ; `kill-session -t claude` ne lance rien.
_TMUX_LANCE = frozenset({"new", "new-session", "send-keys", "send", "neww", "new-window", "splitw", "split-window"})


def _manque_au_lancement(entree: dict) -> str | None:
    """Ce qu'un lancement de séance n'écrit pas. Une carte « offer » sans brief et un clic sur une carte passent."""
    brief = "\n".join(str(entree.get(c) or "") for c in ("prompt", "background"))
    if not brief.strip():
        return None
    if not str(entree.get("model") or "").strip():
        return "model"
    return None if _PROJET.search(brief) else "Projet servi"


def _claude_sans_modele(reste: list[str]) -> bool:
    if reste and reste[0] in _SANS_SEANCE:
        return False
    return not any(m == "--model" or m.startswith("--model=") for m in reste)


def _tmux_sans_modele(args: list[str], profondeur: int) -> bool:
    """La commande passée en un argument (`tmux new 'claude -p x'`) ou en mots (`send-keys 'claude' Enter`)."""
    if not _TMUX_LANCE.intersection(args):
        return False
    if any(" " in m and _sans_modele(m, profondeur + 1) for m in args):
        return True
    return "claude" in args and _claude_sans_modele(args[args.index("claude") + 1:])


def _sans_modele(commande: str, profondeur: int = 0) -> bool:
    """Une commande lance une séance `claude` sans `--model`."""
    if profondeur > 3 or "claude" not in commande:
        return False
    for mots in lancements(commande):
        if mots[0] == "claude" and _claude_sans_modele(mots[1:]):
            return True
        if mots[0] == "tmux" and _tmux_sans_modele(mots[1:], profondeur):
            return True
    return False


def main() -> None:
    _, data = read_hook_input()
    entree = data.get("tool_input")
    if not isinstance(entree, dict):
        pass_through()
    outil = str(data.get("tool_name") or "")
    if outil == OUTIL_START and (manque := _manque_au_lancement(entree)):
        block(f"BLOCKED: une séance se lance avec son modèle choisi et le projet qu'elle sert (manque : {manque}). "
              "RECOVERY: ajoute le champ `model` (Sonnet 5.6 : exécuter un plan écrit ; Opus : relecture de code) et une "
              "ligne « Projet servi : <projet> » dans le brief. Pourquoi : Jay 2026-12-29.")
    if outil == "Bash" and _sans_modele(str(entree.get("command") or "")):
        block("BLOCKED: séance `claude` lancée sans `--model`. RECOVERY: ajoute `--model <modèle>` choisi selon le travail "
              "(Jay 2026-12-29 : le modèle est toujours écrit au lancement).")
    pass_through()


if __name__ == "__main__":
    main()
