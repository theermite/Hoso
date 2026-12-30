#!/usr/bin/env python3
"""File commune de la tour : un travail lourd à la fois, qui que ce soit (pendant de `/mnt/data/un-seul.sh` du serveur).

Usage : python <dépôt>/.claude/hooks/lib/un_seul.py <commande> [arguments…]
Attend son tour (8 h au plus, `UN_SEUL_ATTENTE`), puis rend le code de sortie de la commande et l'écrit en dernière ligne
de la sortie standard (à retirer avant de lire une sortie JSON).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_state import _file_lock  # noqa: E402


BILAN = "[file-commune] fin, code de sortie"


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: un_seul.py <commande> [arguments…]", file=sys.stderr)
        return 2
    dossier = Path(os.environ.get("UN_SEUL_DIR") or Path.home() / ".claude" / "state")
    with _file_lock(dossier / "un-seul.lock", timeout=float(os.environ.get("UN_SEUL_ATTENTE") or 28800)):
        code = subprocess.call([shutil.which(argv[0]) or argv[0], *argv[1:]])
    # Dernière ligne, lue par le garde des essais : le vrai code de sortie, qu'un tube ne change pas.
    try:
        print(f"\n{BILAN} {code}", flush=True)
    except OSError:      # tube déjà fermé (`| head`) : le code de sortie reste le vrai
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
