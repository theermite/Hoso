"""Les familles d'erreur revenues dans CE dépôt, lues dans les blocs [CAUSE] des 90 derniers jours.

Une leçon écrite dans un message de commit n'est jamais relue : 89 familles revenues en 90 jours (compte du 2026-12-29).
Limite : la famille est écrite en mots libres ; seuls casse, accents et ponctuation sont égalisés.
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from collections import Counter
from pathlib import Path

_FIN = "\x1e"
_FAMILLE = re.compile(r"^\s*-?\s*famille\s*:\s*(.+)$", re.I | re.M)
_CAUSE = re.compile(r"^\s*-?\s*cause\s*:\s*(.+)$", re.I | re.M)


def _egaliser(nom: str) -> str:
    sans_accent = "".join(c for c in unicodedata.normalize("NFKD", nom.lower()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", sans_accent.replace("_", " ")))


def _messages(depot: Path) -> list[str]:
    try:
        r = subprocess.run(["git", "-C", str(depot), "log", "--since=90 days ago", "-i", "--grep=famille", f"--format=%B{_FIN}"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return []
    return r.stdout.split(_FIN) if r.returncode == 0 else []


def rappel(depot: Path, combien: int = 3) -> str:
    """Le texte à dire au démarrage, ou "" si aucune famille n'est revenue."""
    comptes: Counter = Counter()
    causes: dict[str, str] = {}
    for message in _messages(depot):          # du plus récent au plus ancien
        if not (famille := _FAMILLE.search(message)):
            continue
        nom = _egaliser(famille[1])
        comptes[nom] += 1
        if cause := _CAUSE.search(message):
            causes.setdefault(nom, cause[1].strip()[:140])
    revenues = [(nom, n) for nom, n in comptes.most_common() if n >= 2][:combien]
    if not revenues:
        return ""
    lignes = [f"- {nom} ({n} fois) — dernière cause : {causes.get(nom, 'non écrite')}" for nom, n in revenues]
    return "\n".join(["[LEÇONS] Erreurs déjà revenues dans ce dépôt (90 jours). Vérifie que ton travail n'en refait pas une :",
                      *lignes])
