#!/usr/bin/env python3
"""PreToolUse Write|Edit d'un rapport de séance — la séance supprime ses essais avant de clôturer (Jay 2026-12-28).

Jay : « Un bon artisan fait ce qu'il a à faire et, ensuite, il nettoie son atelier. » Constat : 30 copies d'essai et doublons
à la racine d'un compte, 15 Go. Refusé, à l'écriture du rapport (`docs/Sessions/*.md`) : un fichier non suivi, créé depuis
le début de la séance, au nom d'essai (tmp, temp, essai, brouillon, scratch, -backup, .tmp, .bak, .log), ou une copie de
travail (`git worktree add`) posée par la séance et toujours là. Le garde ne supprime RIEN : il nomme.
LIMITES : un dossier posé hors du dépôt par une autre commande (racine du compte, serveur) n'est pas vu ; un essai au nom
ordinaire non plus ; une copie posée par une variable non plus ; un essai neuf d'une autre séance est désigné aussi ; un fichier ignoré par git (constructions) non plus.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, find_repo_root, get_file_path, pass_through, read_hook_input  # noqa: E402
from lancements_shell import chemin_local, lancements  # noqa: E402
from refus import appels  # noqa: E402
from transcript_reader import iter_entries  # noqa: E402

_RAPPORT = re.compile(r"/docs/Sessions/[^/]+\.md$", re.IGNORECASE)
_ESSAI = re.compile(r"(?i)(?:^|/)(?:tmp|temp)(?:[_\-\d]|/)|-backup(?:$|/)|\.(?:tmp|bak|log)$")
# Ces mots disent aussi des choses vraies (`essai_connecte.py`) : jugés seulement hors des dossiers de code.
_NOM_D_ESSAI = re.compile(r"(?i)(?:^|/)(?:essai|brouillon|scratch)[^/]*(?:$|/)")
_CODE = re.compile(r"(?:^|/)(?:lib|src|app|apps|packages|components|guards|quality)/")
_GARDES = re.compile(r"(?:^|/)(?:tests?|docs)/")


def _debut(journal: str) -> float | None:
    for entry in iter_entries(journal, reverse=False):
        brut = str(entry.get("timestamp") or "") if isinstance(entry, dict) else ""
        try:
            return datetime.fromisoformat(brut.replace("Z", "+00:00")).timestamp()
        except ValueError:
            continue
    return None


def _est_essai(fichier: str) -> bool:
    if _GARDES.search(fichier):
        return False
    return bool(_ESSAI.search(fichier) or (_NOM_D_ESSAI.search(fichier) and not _CODE.search(fichier)))


def fichiers_d_essai(racine: Path, debut: float) -> list[str]:
    r = subprocess.run(["git", "-C", str(racine), "-c", "core.quotepath=false", "status", "--porcelain", "-uall"],
                       capture_output=True, text=True, check=False, encoding="utf-8", errors="replace")
    neufs = [ligne[3:].strip('"') for ligne in r.stdout.splitlines() if ligne.startswith("?? ")]
    return [f for f in neufs if _est_essai(f)
            and (racine / f).exists() and (racine / f).stat().st_mtime >= debut]


def _copie_posee(mots: list[str]) -> str | None:
    """Le dossier d'un `git worktree add` réellement lancé (un texte cité n'en est pas un)."""
    if mots[0] != "git" or "worktree" not in mots or "add" not in mots:
        return None
    reste = mots[mots.index("add") + 1:]
    while reste and reste[0].startswith("-"):
        reste = reste[2 if reste[0] in ("-b", "-B") else 1:]
    return reste[0] if reste else None


def copies_laissees(journal: str, racine: Path, rapport: Path) -> list[str]:
    restantes = []
    for entry in iter_entries(journal, reverse=False):
        for _, outil, entree in appels(entry):
            if outil != "Bash":
                continue
            for brut in filter(None, map(_copie_posee, lancements(str(entree.get("command") or "")))):
                pleine = chemin_local(brut, racine)
                cible = pleine if Path(brut).is_absolute() or brut.startswith("/") else Path(brut)
                # La copie qui contient le rapport sert encore : on ne la retire pas avant de l'écrire.
                # Une vraie copie porte un fichier `.git` : un `add` qui a échoué sur un dossier existant n'en laisse pas.
                if (pleine / ".git").is_file() and not rapport.resolve().is_relative_to(pleine.resolve()):
                    restantes.append(cible.as_posix())
    return restantes


def main() -> None:
    _, data = read_hook_input()
    chemin = get_file_path(data).replace("\\", "/")
    journal = str(data.get("transcript_path") or "")
    if not _RAPPORT.search(chemin) or not Path(journal).is_file():
        pass_through()
    racine = find_repo_root(Path(chemin).parent if Path(chemin).parent.is_dir() else Path.cwd())
    debut = _debut(journal)
    restes = copies_laissees(journal, racine, Path(chemin)) + (fichiers_d_essai(racine, debut) if debut is not None else [])
    if restes:
        block(f"BLOCKED: l'atelier n'est pas nettoyé : {', '.join(restes[:8])}. RECOVERY: si c'est du travail réel, enregistre-le "
              "(commit, envoi) ; si c'est un essai, supprime-le (`git worktree remove` pour une copie) ; puis écris le rapport. Jamais `rm -rf` sur du "
              "travail. Pourquoi : Jay 2026-12-28, 15 Go d'essais oubliés.")
    pass_through()


if __name__ == "__main__":
    main()
