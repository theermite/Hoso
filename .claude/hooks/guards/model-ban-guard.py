#!/usr/bin/env python3
"""PreToolUse Agent|Task — a reviewer runs only on a model that a measure or Jay has admitted.

Map of the method (2026-12-25): a reviewer agent launched on a model that `rules-ondemand/modeles.json` does not admit
(`relire` empty or model unknown) is refused; a prompt that OPENS with `[BANC-RELECTURE]` is a measure, not a review.
A reviewer launched without its four brief lines is refused at launch, not days later at deploy time (2026-12-30).

History: this guard also refused the Fable model (Jay 2026-10-19, quota). Jay lifted that ban on 2026-12-28 and asked for
the fix on 2026-12-30.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from common import block, pass_through, read_hook_input  # noqa: E402
from review_launch import MESURE, brief_from_prompt  # noqa: E402

MODELES = Path(__file__).resolve().parents[2] / "rules-ondemand" / "modeles.json"


def _relecteur_non_admis(tool_input: dict) -> str | None:
    """Le modèle demandé pour un relecteur, quand aucune mesure ne l'admet. Sans modèle demandé, le profil de l'agent décide."""
    modele = str(tool_input.get("model") or "").lower()
    if not modele or "review" not in str(tool_input.get("subagent_type") or "").lower():
        return None
    if str(tool_input.get("prompt") or "").lstrip().startswith(MESURE):
        return None
    try:
        profils = json.loads(MODELES.read_text(encoding="utf-8"))["modeles"]
        admis = [m["id"] for m in profils if m["relire"]]
    except (OSError, ValueError, KeyError, TypeError):
        admis = ["opus"]      # profil illisible : on garde la décision de Jay, jamais une porte ouverte
    return None if any(nom in modele for nom in admis) else modele


def _relecteur_sans_brief(tool_input: dict) -> bool:
    """Un relecteur lancé sans ses quatre lignes : la mise en ligne le refuserait plus tard, relecture à refaire."""
    prompt = str(tool_input.get("prompt") or "")
    if "review" not in str(tool_input.get("subagent_type") or "").lower() or prompt.lstrip().startswith(MESURE):
        return False
    return not brief_from_prompt(prompt)


def main() -> None:
    _, data = read_hook_input()
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        pass_through()
    if data.get("tool_name") in ("Agent", "Task") and (modele := _relecteur_non_admis(tool_input)):
        block(f"« {modele} » n'est pas admis comme relecteur (rules-ondemand/modeles.json) : relance sans modèle, ou avec opus. "
              "Pour le mesurer, le texte de lancement commence par [BANC-RELECTURE] et demande les remarques seules, sans ligne [REVIEW] (les gardes la liraient comme un vrai verdict).")
    if data.get("tool_name") in ("Agent", "Task") and _relecteur_sans_brief(tool_input):
        block("Relecteur lancé sans son brief. Mets dans le texte de lancement, chacune en début de ligne :\n"
              "objectif: <ce que le projet vise>\nperimetre: <commits ou fichiers>\nzones suspectes: <où chercher>\n"
              "et demande-lui de réfuter.")
    pass_through()


if __name__ == "__main__":
    main()
