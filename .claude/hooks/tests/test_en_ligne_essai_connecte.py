"""« En ligne » exige un essai connecté de la fonction, pas un site qui répond (Jay 2026-12-29, mini-jeux de Kobo)."""

from __future__ import annotations

import json
import subprocess
import sys

from avertissement_helpers import lu_comme_un_refus
from defauts_helpers import HOOKS, appel, depot, journal

CLAIM = HOOKS / "quality" / "online-claim-check.py"


def stop(repo, chemin, message="Les mini-jeux sont en ligne."):
    charge = {"hook_event_name": "Stop", "session_id": "s", "last_assistant_message": message, "transcript_path": chemin}
    return lu_comme_un_refus(subprocess.run([sys.executable, str(CLAIM)], input=json.dumps(charge).encode(),
                                            capture_output=True, timeout=30, cwd=str(repo)))


DEPLOI = appel("Bash", {"command": "ssh vps 'docker compose up -d'"})


def test_a_site_that_answers_is_not_online(tmp_path):
    repo = depot(tmp_path)
    for controle in (appel("mcp__shinkofa-web__web_check", {"url": "https://a.test"}),
                     appel("Bash", {"command": "curl -fsS https://a.test/health"})):
        r = stop(repo, journal(tmp_path, DEPLOI, controle))
        assert r.returncode == 2 and "essai connecté".encode() in r.stderr


def test_a_claim_without_any_deploy_still_needs_the_trial(tmp_path):
    repo = depot(tmp_path)
    assert stop(repo, journal(tmp_path)).returncode == 2


def test_a_connected_trial_after_the_deploy_clears_it(tmp_path):
    repo = depot(tmp_path)
    for essai in (appel("mcp__shinkofa-web__browser_act", {"action": "click"}),
                  appel("mcp__Claude_Browser__computer", {"action": "left_click"}),
                  appel("Bash", {"command": "curl -fsS -H 'Authorization: Bearer $T' https://a.test/api/jeux"}),
                  appel("Bash", {"command": "npx playwright test jeux.spec.ts"})):
        assert stop(repo, journal(tmp_path, DEPLOI, essai)).returncode == 0, essai


def test_a_trial_before_the_deploy_does_not_count(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, appel("mcp__shinkofa-web__browser_act", {}), DEPLOI)
    assert stop(repo, j).returncode == 2


def test_a_screenshot_alone_is_not_a_trial_and_no_claim_passes(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, DEPLOI, appel("mcp__Claude_Browser__computer", {"action": "screenshot"}))
    assert stop(repo, j).returncode == 2
    assert stop(repo, j, "Ce n'est pas encore en ligne.").returncode == 0
