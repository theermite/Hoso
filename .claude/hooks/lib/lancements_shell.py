"""Les programmes réellement lancés par une ligne de commande, enveloppes retirées (ssh, bash -c, uv run, npx…)."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Iterator

from shell_lecteur import lire
from shell_parse import simple_commands

_AFFECTATION = re.compile(r"^[A-Za-z_]\w*=")
_PREFIXES = (("uv", "run"), ("poetry", "run"), ("pnpm", "exec"), ("pnpm", "dlx"), ("python", "-m"), ("python3", "-m"),
             ("py", "-m"), ("npx",), ("env",), ("nohup",), ("setsid",), ("sudo",), ("time",), ("do",), ("then",), ("else",))
_AVEC_VALEUR = frozenset({"-i", "-o", "-p", "-l", "-F", "-J"})   # options de ssh qui prennent un mot


def segments_surs(commande: str) -> list[list[str]]:
    """Les commandes simples d'une ligne. Ce que `shlex` refuse (message en bloc `$(cat <<'EOF' …)`, apostrophe dedans)
    se relit avec le lecteur complet, au lieu de ne rien voir."""
    try:
        return simple_commands(commande)
    except ValueError:
        return [[m.texte for m in s.mots] for s in lire(commande or "") if s.mots]


def chemin_local(brut: str, dossier: Path) -> Path:
    """Un chemin tel que Git Bash l'écrit (`/d/x`), résolu depuis `dossier`."""
    if os.name == "nt" and re.match(r"^/[a-zA-Z](/|$)", brut):
        brut = f"{brut[1].upper()}:{brut[2:] or '/'}"
    cible = Path(brut)
    return cible if cible.is_absolute() else dossier / cible


def gits(commande: str, depuis: Path) -> Iterator[tuple[Path, list[str]]]:
    """(dossier, mots) de chaque `git` de la ligne. Seul un `cd` de la ligne principale déplace : celui d'une parenthèse,
    d'un `ssh` ou d'un `bash -c` reste chez lui."""
    dossier = depuis
    for segment in lire(commande or ""):
        mots = _sans_prefixes([m.texte for m in segment.mots])
        if len(mots) > 1 and mots[0] == "cd" and not segment.sous_shells:
            dossier = chemin_local(mots[1], dossier)
        elif mots and nom(mots[0]) == "git":
            yield dossier, ["git", *mots[1:]]


def _reecrits(commande: str) -> set[str]:
    """Les fichiers que la ligne écrit elle-même : leur contenu d'avant n'est pas celui que git lira."""
    return {cible for s in lire(commande or "") for operateur, cible in s.redirections if ">" in operateur}


def texte_du_commit(commande: str, depuis: Path) -> str:
    """La ligne de commande, plus le message lu dans un fichier (`-F`, `--file`) : ce que git enregistrera.
    LIMITES : un chemin donné par une variable ou par `/tmp` n'est pas suivi."""
    textes, reecrits = [commande], _reecrits(commande)
    for dossier, mots in gits(commande, depuis):
        if "commit" not in mots:
            continue
        for i, mot in enumerate(mots):
            fichier = mots[i + 1] if mot in ("-F", "--file") and i + 1 < len(mots) else mot.partition("--file=")[2]
            if fichier in ("", "-") or fichier in reecrits:
                continue
            cible = chemin_local(fichier, dossier)
            if cible.is_file():
                textes.append(cible.read_text(encoding="utf-8-sig", errors="replace"))
    return "\n".join(textes)


def nom(mot: str) -> str:
    return re.sub(r"\.(exe|cmd|bat)$", "", mot.replace("\\", "/").rsplit("/", 1)[-1].lower())


def _apres_delai(mots: list[str]) -> list[str]:
    """`timeout 600 cmd`, `nice -n 15 cmd` : la commande enveloppée."""
    mots = mots[1:]
    while mots and (mots[0].startswith("-") or re.fullmatch(r"\d+[smhd]?", mots[0])):
        mots = mots[1:]
    return mots


def _sans_options(mots: list[str]) -> list[str]:
    """`npx --yes x`, `uv run --with y x` : les options de l'enveloppe, et leur valeur quand elle en prend une."""
    while mots and mots[0].startswith("-"):
        mots = mots[2 if mots[0] in ("--with", "--python", "-p", "--package", "-u", "--unset") else 1:]
    return mots


def _sans_prefixes(mots: list[str]) -> list[str]:
    while mots:
        tete = next((p for p in _PREFIXES if tuple(nom(m) for m in mots[:len(p)]) == p), None)
        if tete:
            mots = _sans_options(mots[len(tete):])
        elif _AFFECTATION.match(mots[0]):
            mots = mots[1:]
        elif nom(mots[0]) in ("timeout", "nice"):
            mots = _apres_delai(mots)
        else:
            break
    return mots


def _distante(mots: list[str]) -> str:
    """La commande qu'un `ssh <hôte> …` fait exécuter là-bas."""
    reste = mots[1:]
    while reste and reste[0].startswith("-"):
        reste = reste[2 if reste[0] in _AVEC_VALEUR else 1:]
    return " ".join(reste[1:])


def _sous_cmd(mots: list[str]) -> str | None:
    """`cmd /c …` (Git Bash écrit aussi `//c`)."""
    debut = next((i for i, m in enumerate(mots) if m.lower() in ("/c", "//c", "/k")), None)
    return None if debut is None else " ".join(mots[debut + 1:])


def _dans_le_conteneur(mots: list[str]) -> str | None:
    """`docker compose exec -T api mix test` : la commande lancée dans le conteneur."""
    if "exec" not in mots:
        return None
    reste = mots[mots.index("exec") + 1:]
    while reste and reste[0].startswith("-"):
        reste = reste[2 if reste[0] in ("-e", "--env", "-u", "--user", "-w", "--workdir") else 1:]
    suite = reste[1:]
    if not suite:
        return None
    return suite[0] if len(suite) == 1 and " " in suite[0] else " ".join(suite)


def _apres_distribution(args: list[str]) -> list[str]:
    """`wsl -d Ubuntu -u x -- cmd` : la commande, sans le choix de la machine."""
    while args and args[0] in ("-d", "--distribution", "-u", "--user", "--cd", "--", "-e", "--exec"):
        args = args[1 if args[0] in ("--", "-e", "--exec") else 2:]
    return args


def _enveloppee(programme: str, mots: list[str]) -> str | None:
    if programme == "ssh":
        return _distante(mots)
    if programme == "cmd":
        return _sous_cmd(mots)
    if programme in ("docker", "docker-compose"):
        return _dans_le_conteneur(mots)
    if programme == "wsl":
        mots = [mots[0], *_apres_distribution(mots[1:])]
    if programme not in ("bash", "sh", "zsh", "wsl") or len(mots) < 2:
        return None
    option = next((i for i, m in enumerate(mots) if re.fullmatch(r"-[a-z]*c", m)), 0)   # -c, -lc
    suite = mots[option + 1:]
    return suite[0] if suite and " " in suite[0] else " ".join(suite)


def lancements(commande: str, profondeur: int = 0) -> Iterator[list[str]]:
    """[programme, arguments…] de chaque commande simple, y compris celles passées à ssh, bash -c ou wsl."""
    for segment in segments_surs(commande):
        mots = _sans_prefixes(segment)
        if not mots:
            continue
        programme = nom(mots[0])
        interieure = _enveloppee(programme, mots) if profondeur < 3 else None
        if interieure is None:
            yield [programme, *mots[1:]]
        else:
            yield from lancements(interieure, profondeur + 1)
