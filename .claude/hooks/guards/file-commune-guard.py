#!/usr/bin/env python3
"""PreToolUse Bash — aucun travail lourd hors de la file commune, sur le serveur comme sur la tour (Jay 2026-12-29).

Des essais lancés hors file ont saturé le serveur (charge 73, sites en panne). Lourd = suite de tests entière ou
construction : pytest, mix test, vitest, playwright sans fichier visé ; test/build d'un gestionnaire de paquets ; image
Docker ; `cargo test`, `cargo build --release` ; next build. Un essai qui vise un fichier reste libre.
Voie : serveur `/mnt/data/un-seul.sh <commande>` (`--prioritaire` pour une mise en ligne) ; tour
`python <dépôt>/.claude/hooks/lib/un_seul.py <commande>`.
LIMITES : ce qu'un script lance de lui-même (`deploy.sh`, Makefile) n'est pas vu ; un travail lourd d'un autre nom non plus. Ne sont pas vus non plus : `docker run` et
`compose run`, `if pytest`, `$(…)`, `python -u -m`, et tout ce qui passe par PowerShell.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, get_command, pass_through, read_hook_input  # noqa: E402
from lancements_shell import lancements, nom  # noqa: E402

_FICHIER = re.compile(r"\.(?:py|exs?|[cm]?[tj]sx?|rs)(?:$|:)")
_SANS_ESSAI = frozenset({"--version", "--help", "--collect-only", "--co", "--list"})
_A_VALEUR = frozenset({"-C", "--dir", "--prefix", "--filter", "-F", "-f", "--file", "-p", "--project-name",
                       "--project-directory", "--env-file", "--profile", "-H", "--host", "--context"})
_PAQUETS = frozenset({"npm", "pnpm", "yarn", "bun"})
_TESTEURS = (["pytest"], ["vitest"], ["mix", "test"], ["playwright", "test"], ["jest"])


def _vise_un_fichier(args: list[str]) -> bool:
    """Un fichier d'essai nommé. La valeur d'une option (`--config x.ts`, `--ignore=y.py`) n'en est pas un."""
    vises, saute = [], False
    for a in args:
        if not saute and not a.startswith("-"):
            vises.append(a)
        saute = not saute and a in ("--config", "-c", "--ignore", "--deselect", "--setup", "-r")
    return any(_FICHIER.search(a) for a in vises)


def _verbes(args: list[str]) -> list[str]:
    """Les mots qui commandent : sans les options ni la valeur de celles qui en prennent une."""
    mots, saute = [], False
    for a in args:
        if not saute and not a.startswith("-"):
            mots.append(a)
        saute = not saute and a in _A_VALEUR
    return mots


def _paquet_lourd(args: list[str]) -> bool:
    verbes = _verbes(args)
    if verbes[:1] in (["run"], ["run-script"]):
        verbes = verbes[1:]
    script = verbes[0] if verbes else ""
    lourd = script in ("test", "build", "t") or script.startswith(("test:", "build:"))
    return lourd and not _vise_un_fichier(args)


def _docker_lourd(mots: list[str]) -> bool:
    verbes = _verbes(mots[1:])
    compose = mots[0] == "docker-compose"
    if verbes[:1] in (["compose"], ["buildx"]):
        compose, verbes = verbes[0] == "compose", verbes[1:]
    return verbes[:1] == ["build"] or (compose and verbes[:1] == ["up"] and "--build" in mots)


def est_lourd(mots: list[str]) -> bool:
    programme, args = mots[0], mots[1:]
    if any(mots[:len(t)] == t for t in _TESTEURS):
        return not _vise_un_fichier(args) and not _SANS_ESSAI.intersection(args)
    if programme in _PAQUETS:
        testeur = next((i for i, a in enumerate(args) if a in ("vitest", "playwright", "jest")), None)
        if testeur is not None and _verbes(args)[:1] == [args[testeur]]:
            return est_lourd(args[testeur:])
        return _paquet_lourd(args)
    if programme in ("docker", "docker-compose"):
        return _docker_lourd(mots)
    if programme == "cargo":
        return args[:1] == ["test"] or (args[:1] == ["build"] and "--release" in args)
    return mots[:2] in (["next", "build"], ["vite", "build"])


def _dans_la_file(mots: list[str]) -> bool:
    return any(nom(m) in ("un-seul.sh", "un_seul.py") for m in mots)


def main() -> None:
    _, data = read_hook_input()
    for mots in lancements(get_command(data)):
        if not _dans_la_file(mots) and est_lourd(mots):
            block(f"BLOCKED: travail lourd hors de la file commune ({' '.join(mots[:4])}). RECOVERY: serveur : "
                  "`/mnt/data/un-seul.sh <commande>` (`--prioritaire` pour une mise en ligne) ; tour : `python "
                  "<dépôt>/.claude/hooks/lib/un_seul.py <commande>` ; ou vise un seul fichier d'essai. L'attente peut être longue : lance en arrière-plan. Pourquoi : des essais "
                  "hors file ont saturé le serveur, sites en panne (Jay 2026-12-29).")
    pass_through()


if __name__ == "__main__":
    main()
