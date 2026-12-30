#!/usr/bin/env python3
"""PreToolUse Bash — un écran de Shizen ne se construit pas sans son réglage de chat (Jay 2026-12-29).

Sans `VITE_CHAT_TRANSPORT=server`, la construction réussit et tout le chat disparaît, sans erreur : arrivé deux fois.
Refusé : une construction de l'écran (vite build, build de pnpm/npm) visant Shizen sans le réglage dans la commande ni dans
`.env.production`. Les autres réglages : `Shizen/docs/Bascule-Deroule.md`, étape « Construire l'écran de production ».
LIMITES : une construction lancée par un script ou une image (deploy.sh, Dockerfile) n'est pas vue ; la preuve dans le
paquet construit reste à faire (souvenir `cran-shizen-de-production-quatre-variables-de-construction`).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, command_repo_root, find_repo_root, get_command, pass_through, read_hook_input  # noqa: E402
from lancements_shell import lancements, nom  # noqa: E402

_REGLAGE = re.compile(r"VITE_CHAT_TRANSPORT=[\"']?server\b")
_NOM_SHIZEN = re.compile(r"\"name\"\s*:\s*\"@shinkofa/shizen\"")
_CIBLE_DISTANTE = re.compile(r"(?i)\bcd\s+[^\s;&|]*shizen")
_OPTIONS_CIBLE = frozenset({"-C", "--dir", "--prefix", "--filter", "-F"})
_PAQUETS = frozenset({"npm", "pnpm", "yarn", "bun"})


def _sans_dossier(mots: list[str]) -> tuple[list[str], list[str]]:
    """(la commande sans `-C`/`--dir`/`--prefix`/`--filter`, les cibles que ces options désignent)."""
    reste, cibles, attend = [], [], False
    for mot in mots:
        option, egal, valeur = mot.partition("=")
        if attend:
            cibles.append(mot)
            attend = False
        elif option in _OPTIONS_CIBLE:
            cibles += [valeur] if egal else []
            attend = not egal
        else:
            reste.append(mot)
    return reste, cibles


def _construit(mots: list[str]) -> bool:
    mots = _sans_dossier(mots)[0]
    mots = mots[next((i for i, m in enumerate(mots) if nom(m) in _PAQUETS | {"vite"}), 0):]
    if nom(mots[0]) == "vite":
        return mots[1:2] == ["build"]
    return nom(mots[0]) in _PAQUETS and any(m == "build" for m in mots[1:3])


def _est_shizen(dossier: Path) -> bool:
    paquet = dossier / "package.json"
    return paquet.is_file() and bool(_NOM_SHIZEN.search(paquet.read_text(encoding="utf-8", errors="replace")))


def _vise_shizen(commande: str, racine: Path, cibles: list[str]) -> bool:
    designe = any("shizen" in c.lower() for c in cibles)
    return designe or _est_shizen(racine) or bool(_CIBLE_DISTANTE.search(commande))


def _reglage_pose(commande: str, racine: Path) -> bool:
    fichier = racine / ".env.production"
    pose_ici = fichier.is_file() and bool(_REGLAGE.search(fichier.read_text(encoding="utf-8", errors="replace")))
    return pose_ici or bool(_REGLAGE.search(commande))


def main() -> None:
    _, data = read_hook_input()
    commande = get_command(data)
    constructions = [mots for mots in lancements(commande or "") if _construit(mots)]
    if not constructions:
        pass_through()
    cibles = [c for mots in constructions for c in _sans_dossier(mots)[1]]
    racine = command_repo_root(commande) or find_repo_root()
    racine = next((Path(c) for c in cibles if _est_shizen(Path(c))), racine)
    if _vise_shizen(commande, racine, cibles) and not _reglage_pose(commande, racine):
        block("BLOCKED: écran de Shizen construit sans VITE_CHAT_TRANSPORT=server : tout le chat disparaîtrait, sans erreur. "
              "RECOVERY: pose les quatre réglages de `docs/Bascule-Deroule.md` (« Construire l'écran de production ») dans la "
              "commande. Pourquoi : le chat a été effacé deux fois (Jay 2026-12-29).")
    pass_through()


if __name__ == "__main__":
    main()
