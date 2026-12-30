"""Les refus répétés d'une relecture, lus dans le journal (Jay 2026-12-29).

Une pièce a été relue plus de 34 fois ; une autre réparée 119 fois sans aucune recherche à jour. Ici on compte des FAITS dans
l'ordre du journal : verdicts `[REVIEW]`, lancements de relecteur, recherches web réellement lancées, `[RECUL]` écrit.
La famille d'un verdict se compare avec le code de `quality/post-review-cause-check.py`, jamais réécrit.

Un verdict redit (le relecteur puis Takumi) compte une fois : un nouveau refus exige un nouveau lancement, un commit, ou
une autre famille. LIMITES : un verdict dans un bloc de code n'est pas lu ; un relecteur humain sans lancement ni commit
entre deux refus de la même famille compte une fois.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import NamedTuple

from marker_fields import field_value
from review_launch import brief_from_prompt
from transcript_reader import (entry_message, errored_tool_ids, is_copy_entry, iter_entries, reviewer_handback,
                               spoken_blocks)

_CHEMIN = Path(__file__).resolve().parents[1] / "quality" / "post-review-cause-check.py"
_SPEC = importlib.util.spec_from_file_location("post_review_cause", _CHEMIN)
cause = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(cause)


class Bilan(NamedTuple):
    total: int          # refus depuis le dernier « oui » ou le dernier recul écrit
    meme_famille: int   # refus consécutifs de la même famille
    cherche: bool       # une recherche à jour a suivi le dernier refus


def est_relecteur(outil: str, entree: dict) -> bool:
    if outil in ("Agent", "Task"):
        return "review" in str(entree.get("subagent_type") or "").lower()
    return outil == "SendMessage" and bool(brief_from_prompt(entree.get("message")))


def est_recherche(outil: str, entree: dict) -> bool:
    if outil in ("WebSearch", "WebFetch") or outil.endswith(("__web_search", "__web_read")):
        return True
    agent = str(entree.get("subagent_type") or "").lower()
    return outil in ("Agent", "Task") and ("veille" in agent or "research" in agent)


def appels(entry) -> list[tuple[str, str, dict]]:
    """(identifiant, outil, entrée) des appels d'outil que porte cette entrée du journal."""
    message = entry_message(entry)
    if is_copy_entry(entry) or not message or message.get("role") != "assistant":
        return []
    contenu = message.get("content")
    return [(str(b.get("id")), str(b.get("name") or ""), b["input"]) for b in (contenu if isinstance(contenu, list) else [])
            if isinstance(b, dict) and b.get("type") == "tool_use" and isinstance(b.get("input"), dict)]


class _Compte:
    def __init__(self) -> None:
        self.ouvert = True
        self.remise_a_zero()

    def remise_a_zero(self) -> None:
        self.familles: list[str] = []
        self.cherche = False
        self.signale = False

    def appel(self, outil: str, entree: dict) -> None:
        relecteur = est_relecteur(outil, entree)
        if relecteur or (outil == "Bash" and cause.is_commit(str(entree.get("command") or ""))):
            self.ouvert = True
        if est_recherche(outil, entree):
            self.cherche = True
        if (outil == "SendMessage" or outil.endswith("__send_message")) and len(self.familles) >= 3 and not relecteur:
            self.signale = True

    def texte(self, texte: str) -> None:
        dit = cause._spoken(texte)
        if self._recul_valable(dit):
            self.remise_a_zero()
        verdict = cause._VERDICT.search(dit)
        if not verdict:
            return
        if verdict.group(1).upper() == "PASS":
            self.remise_a_zero()
            return
        famille = cause._family_of(dit, verdict)
        if self.ouvert or not self.familles or not cause._same_family(famille, self.familles[-1]):
            self.familles.append(famille)
            self.ouvert, self.cherche = False, False

    def _recul_valable(self, dit: str) -> bool:
        if not re.search(r"(?m)^\s*\[RECUL\]", dit):
            return False
        racine, change = field_value(dit, "cause racine"), field_value(dit, "ce qui change")
        signal = (field_value(dit, "signal au pilote") or "").lower()
        prevenu = signal.startswith("sans pilote") or (signal.startswith("envoy") and self.signale)
        return bool(racine and change) and prevenu

    def bilan(self) -> Bilan:
        meme = 0
        for i in range(len(self.familles) - 1, -1, -1):
            if meme and not cause._same_family(self.familles[i + 1], self.familles[i]):
                break
            meme += 1
        return Bilan(len(self.familles), meme, self.cherche)


def bilan(transcript_path: str) -> Bilan:
    echoues: set = set()
    for entry in iter_entries(transcript_path, reverse=False):
        echoues |= errored_tool_ids(entry)
    compte = _Compte()
    for entry in iter_entries(transcript_path, reverse=False):
        for identifiant, outil, entree in appels(entry):
            if identifiant not in echoues or outil == "Bash":
                compte.appel(outil, entree)
        for texte in [*spoken_blocks(entry, echoues), reviewer_handback(entry)]:
            if texte:
                compte.texte(texte)
    return compte.bilan()
