#!/usr/bin/env python3
"""PreToolUse Agent|Task|SendMessage|Bash — au 2e refus une recherche à jour, au 3e l'arrêt (Jay 2026-12-29).

Ce qui est refusé (commit, ou nouvelle relecture) :
  - 2 refus de la même famille sans recherche web lancée depuis le dernier ;
  - 3 refus d'affilée sans aucun oui, quelle que soit la famille ou la pièce, sans `[RECUL]` écrit et pilote prévenu ;
  - un 3e commit `fix(portée):` en 4 jours sur le même fichier (hors documents et traductions) sans recherche depuis la réparation précédente (119 réparations en
    4 jours sur la même pièce, sans qu'aucune relecture ne soit passée).
LIMITES : une réparation commitée sans le préfixe `fix:` n'est pas comptée ; une recherche quelconque compte, sa pertinence
n'est pas jugée. Un journal absent ne refuse rien. Les chemins sont résolus par git depuis le `cd` de tête ; un `cd` en
milieu de ligne, `git -C` ou un chemin écrit `/d/…` ne sont pas suivis.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, command_repo_root, find_repo_root, get_command, leading_cd_folder, pass_through, read_hook_input  # noqa: E402
from lancements_shell import lancements, texte_du_commit  # noqa: E402
from refus import appels, bilan, cause, est_recherche, est_relecteur  # noqa: E402
from transcript_reader import iter_entries  # noqa: E402

_FIX = re.compile(r"(?m)(?:^|[\"'])\s*(?:fix|hotfix)(?:\([^)\n]*\))?!?:")
_PORTEE = re.compile(r"(?:fix|hotfix)(?:\(([^)\n]*)\))?!?:")
# Fichiers que toutes les réparations touchent : ils ne désignent aucune pièce.
_PARTAGES = re.compile(r"(?:^|/)(?:docs|locales|i18n)/|\.md$|(?:^|/)[^/]*(?:-lock\.|\.lock)[^/]*$")
_BANAL = re.compile(r"\[ROBUSTNESS-SKIP\]\s*motif\s*:\s*(?:typo|revert|test-fix|lint-fix|formatting|comment-only)")

RECHERCHE = ("lance une vraie recherche à jour (web_search puis web_read, ou l'agent Veille Master) sur la cause, AVANT de "
             "corriger encore. Pourquoi : corriger avec des connaissances périmées, c'est corriger de travers (Jay).")


def _git(racine: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(racine), "-c", "core.quotepath=false", *args], capture_output=True, text=True, check=False, encoding="utf-8",
                       errors="replace")
    return r.stdout if r.returncode == 0 else ""


_REDIRECTION = re.compile(r"^\d*[<>&]*[<>][<>&]*")


def _sans_redirections(mots: list[str]) -> list[str]:
    """`2>/dev/null` n'est pas un chemin : ni l'opérateur, ni son chiffre, ni sa cible."""
    gardes, saute = [], False
    for i, mot in enumerate(mots):
        operateur = _REDIRECTION.match(mot)
        chiffre = mot.isdigit() and i + 1 < len(mots) and _REDIRECTION.match(mots[i + 1])
        if not (saute or operateur or chiffre):
            gardes.append(mot)
        saute = bool(operateur) and operateur.end() == len(mot)
    return gardes


def _nommes(commande: str, verbe: str) -> list[str]:
    """Les chemins que la ligne nomme : ceux de `git add`, ou ceux qui suivent `--` dans `git commit`."""
    chemins = []
    for mots in lancements(commande):
        if mots[0] != "git" or verbe not in mots:
            continue
        suite = _sans_redirections(mots[mots.index(verbe) + 1:])
        if verbe == "commit":
            suite = suite[suite.index("--") + 1:] if "--" in suite else []
        chemins += [m for m in suite if not m.startswith("-")]
    return chemins


def _touches(dossier: Path, chemins: list[str]) -> list[str]:
    """Les fichiers changés que désignent ces chemins, lus par git depuis le dossier de la commande (sous-dossier,
    motif et dossier compris). Un chemin qui ne désigne rien ne fait juger personne."""
    etats = [_git(dossier, "status", "--porcelain", "-uall", "--", c) for c in chemins]  # un à un : un mot illisible n'efface rien
    return list(dict.fromkeys(ligne[3:].strip('"') for etat in etats for ligne in etat.split("\n") if ligne))


def _en_cours(racine: Path, dossier: Path, commande: str) -> list[str]:
    indexes = [f for f in _git(racine, "diff", "--cached", "--name-only").split("\n") if f]
    partiels, ajoutes = _nommes(commande, "commit"), _nommes(commande, "add")
    if partiels:
        fichiers = _touches(dossier, partiels)
    elif ajoutes:
        fichiers = indexes + _touches(dossier, ajoutes)
    else:
        fichiers = indexes or [f for f in _git(racine, "diff", "--name-only", "HEAD").split("\n") if f]
    return [f for f in fichiers if not _PARTAGES.search(f)]


def derniere_reparation(racine: Path, commande: str, message: str, depuis: Path | None = None) -> tuple[str, int] | None:
    """Le fichier en cours de commit déjà réparé 2 fois en 4 jours sous la même portée, et l'heure de la dernière."""
    portee = _PORTEE.search(message).group(1)
    for fichier in _en_cours(racine, leading_cd_folder(commande) or depuis or racine, commande):
        lignes = _git(racine, "log", "--since=4.days.ago", "--format=%ct %s", "--", fichier).split("\n")
        reparations = []
        for ligne in lignes:
            instant, _, sujet = ligne.partition(" ")
            avant = _PORTEE.match(sujet)
            if avant and avant.group(1) == portee:
                reparations.append(int(instant))
        if len(reparations) >= 2:
            return fichier, max(reparations)
    return None


def _cherche(entry) -> bool:
    return any(est_recherche(outil, entree) for _, outil, entree in appels(entry))


def cherche_depuis(journal: str, instant: int) -> bool:
    for entry in iter_entries(journal):
        if not _cherche(entry):
            continue
        try:
            quand = datetime.fromisoformat(str(entry.get("timestamp") or "").replace("Z", "+00:00")).timestamp()
        except ValueError:
            continue
        if quand > instant:
            return True
    return False


def _juger_les_refus(journal: str) -> None:
    b = bilan(journal)
    if b.total >= 3:
        block(f"BLOCKED: {b.total}e refus d'affilée sans un seul oui : arrêt. RECOVERY: écris, dans le dernier message de ton tour (avant, il n'est pas toujours enregistré), `[RECUL]` puis trois lignes — "
              "`- cause racine: …` · `- ce qui change: …` · `- signal au pilote: envoyé` (après un SendMessage au pilote) ou "
              "`sans pilote` (et dis-le à Jay). Pourquoi : une pièce a été relue plus de 34 fois sans arrêt (Jay 2026-12-29).")
    if b.meme_famille >= 2 and not b.cherche:
        block(f"BLOCKED: {b.meme_famille}e refus de la même famille sans recherche à jour. RECOVERY: {RECHERCHE}")


def _juger_la_reparation(commande: str, journal: str, depuis: Path) -> None:
    message = texte_du_commit(commande, depuis)
    if not _FIX.search(message) or _BANAL.search(message):
        return
    trouvee = derniere_reparation(command_repo_root(commande) or find_repo_root(), commande, message, depuis)
    if trouvee and not cherche_depuis(journal, trouvee[1]):
        block(f"BLOCKED: 3e réparation de {trouvee[0]} en 4 jours, aucune recherche depuis la précédente. RECOVERY: {RECHERCHE}")


def main() -> None:
    _, data = read_hook_input()
    entree = data.get("tool_input")
    journal = str(data.get("transcript_path") or "")
    if not isinstance(entree, dict) or not Path(journal).is_file():
        pass_through()
    outil = str(data.get("tool_name") or "")
    commande = get_command(data) if outil == "Bash" else ""
    if outil == "Bash" and not cause.is_commit(commande):
        pass_through()
    if commande or est_relecteur(outil, entree):
        _juger_les_refus(journal)
    if commande:
        _juger_la_reparation(commande, journal, Path(data.get("cwd") or os.getcwd()))
    pass_through()


if __name__ == "__main__":
    main()
