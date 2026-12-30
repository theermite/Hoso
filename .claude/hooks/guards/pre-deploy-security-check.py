#!/usr/bin/env python3
"""PreToolUse Bash — les failles se contrôlent AVANT la mise en ligne, et l'absence de contrôle bloque (Jay 2026-12-29).

Deux fois, des failles ont été cherchées après la mise en ligne. Une mise en ligne exige donc un contrôle réellement lancé
depuis le dernier commit de code : agent de sécurité, relecteur à qui on demande les failles, ou compétence
`security-review`. Dispense fermée, seule sur sa ligne : `[SECURITE-SKIP] motif: rollback|hotfix-production-down|
no-code-change|local-dev`.
LIMITES : la preuve est le LANCEMENT du contrôle, pas son verdict (la relecture avant mise en ligne porte le verdict) ;
la compétence `security-review` compte quelle que soit son heure ; une mise en ligne par un script maison non reconnu
n'est pas vue.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, command_repo_root, find_repo_root, get_command, pass_through, read_hook_input  # noqa: E402
from deploy_reader import is_gated  # noqa: E402
from refus import appels  # noqa: E402
from transcript_reader import iter_entries, iter_spoken_text  # noqa: E402

_SKIP = re.compile(r"(?m)^\s*\[SECURITE-SKIP\]\s*motif\s*:\s*(rollback|hotfix-production-down|no-code-change|local-dev)\b")
_FAILLES = re.compile(r"(?i)faille|s[ée]curit|security|vuln")


def _controle(outil: str, entree: dict, a_temps: bool) -> bool:
    if outil == "Skill":
        return "security-review" in str(entree.get("skill") or "")
    if outil not in ("Agent", "Task") or not a_temps:
        return False
    agent = str(entree.get("subagent_type") or "").lower()
    return "security" in agent or ("review" in agent and bool(_FAILLES.search(str(entree.get("prompt") or ""))))


def dernier_code(racine: Path) -> int | None:
    r = subprocess.run(["git", "-C", str(racine), "log", "-1", "--format=%ct", "--", ".", ":(exclude)docs",
                        ":(exclude)*.md"], capture_output=True, text=True, check=False)
    return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None


def _apres(entry, instant: int) -> bool:
    try:
        return datetime.fromisoformat(str(entry.get("timestamp") or "").replace("Z", "+00:00")).timestamp() >= instant
    except ValueError:
        return False


def controle_depuis(journal: str, instant: int) -> bool:
    for entry in iter_entries(journal):
        lancements = appels(entry)
        if lancements and any(_controle(outil, entree, _apres(entry, instant)) for _, outil, entree in lancements):
            return True
    return False


def main() -> None:
    _, data = read_hook_input()
    commande = get_command(data)
    if not commande or not is_gated(commande, publishes=False):
        pass_through()
    journal = str(data.get("transcript_path") or "")
    instant = dernier_code(command_repo_root(commande) or find_repo_root())
    if instant is None or controle_depuis(journal, instant):
        pass_through()
    if any(_SKIP.search(texte) for texte in iter_spoken_text(journal, limit=40)):
        pass_through()
    block("BLOCKED: mise en ligne sans contrôle des failles depuis le dernier commit de code. RECOVERY: lance l'agent "
          "Security Master (ou la compétence security-review) sur ce qui part ; ordre : enregistre (commit) d'abord, contrôle ensuite. Dispense, seule sur sa "
          "ligne : `[SECURITE-SKIP] motif: rollback|hotfix-production-down|no-code-change|local-dev`. Pourquoi : deux fois, "
          "des failles ont été cherchées après la mise en ligne (Jay 2026-12-29).")


if __name__ == "__main__":
    main()
