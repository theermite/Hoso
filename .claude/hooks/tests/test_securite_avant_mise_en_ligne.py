"""guards/pre-deploy-security-check.py — les failles se contrôlent AVANT la mise en ligne, bloquant (Jay 2026-12-29)."""

from __future__ import annotations

from defauts_helpers import appel, commit, depot, dit, journal, lancer, refuse

G = "guards/pre-deploy-security-check.py"
DEPLOI = {"command": "docker compose up -d --build"}
CONTROLE = {"subagent_type": "Security Master", "prompt": "cherche les failles avant la mise en ligne"}


def test_a_deploy_without_security_control_is_refused(tmp_path):
    repo = depot(tmp_path)
    commit(repo, "a.py", "feat: x")
    assert refuse(lancer(G, "Bash", DEPLOI, journal(tmp_path), cwd=repo), "faille")


def test_a_control_run_after_the_last_code_commit_opens_the_deploy(tmp_path):
    repo = depot(tmp_path)
    commit(repo, "a.py", "feat: x")
    j = journal(tmp_path, appel("Agent", CONTROLE, ts="2099-01-01T10:00:00.000Z"))
    assert lancer(G, "Bash", DEPLOI, j, cwd=repo).returncode == 0


def test_a_control_older_than_the_code_does_not(tmp_path):
    repo = depot(tmp_path)
    commit(repo, "a.py", "feat: x")
    j = journal(tmp_path, appel("Agent", CONTROLE, ts="2000-01-01T10:00:00.000Z"))
    assert refuse(lancer(G, "Bash", DEPLOI, j, cwd=repo), "faille")


def test_the_security_review_skill_and_a_named_dispense_pass(tmp_path):
    repo = depot(tmp_path)
    commit(repo, "a.py", "feat: x")
    j = journal(tmp_path, appel("Skill", {"skill": "security-review"}))
    assert lancer(G, "Bash", DEPLOI, j, cwd=repo).returncode == 0
    j = journal(tmp_path, dit("[SECURITE-SKIP] motif: rollback"))
    assert lancer(G, "Bash", DEPLOI, j, cwd=repo).returncode == 0


def test_a_command_that_ships_nothing_passes(tmp_path):
    repo = depot(tmp_path)
    assert lancer(G, "Bash", {"command": "git log --grep 'docker compose up'"}, journal(tmp_path), cwd=repo).returncode == 0
