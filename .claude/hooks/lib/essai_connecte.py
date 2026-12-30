"""Un essai CONNECTÉ de la fonction a-t-il suivi la dernière mise en ligne ? (Jay 2026-12-29 : des mini-jeux annoncés en
ligne n'y étaient pas.) Un site qui répond (web_check, curl nu, capture seule) n'en est pas un ; un geste dans un navigateur,
un appel authentifié ou un essai de bout en bout, oui."""

from __future__ import annotations

import re

from deploy_reader import is_gated
from refus import appels
from transcript_reader import errored_tool_ids, iter_entries

_GESTES = frozenset({"left_click", "double_click", "type", "key"})
_AUTHENTIFIE = re.compile(r"\bcurl\b[^\n]*(?:Authorization|--cookie\b|\s-b\s)", re.IGNORECASE)
_BOUT_EN_BOUT = re.compile(r"\bplaywright\s+test\b")


def est_un_essai(outil: str, entree: dict) -> bool:
    if outil.endswith(("__browser_act", "__form_input")):
        return True
    if outil.endswith("__computer"):
        return str(entree.get("action") or "") in _GESTES
    commande = str(entree.get("command") or "")
    return outil == "Bash" and bool(_AUTHENTIFIE.search(commande) or _BOUT_EN_BOUT.search(commande))


def essai_apres_mise_en_ligne(journal: str) -> bool:
    echoues: set = set()
    for entry in iter_entries(journal, reverse=False):
        echoues |= errored_tool_ids(entry)
    essaye = False
    for entry in iter_entries(journal, reverse=False):
        for identifiant, outil, entree in appels(entry):
            if outil == "Bash" and is_gated(str(entree.get("command") or ""), publishes=False):
                essaye = False
            elif identifiant not in echoues and est_un_essai(outil, entree):
                essaye = True
    return essaye
