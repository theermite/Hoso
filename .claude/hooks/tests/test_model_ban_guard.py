# PAR-DEPOT
"""guards/model-ban-guard.py — PreToolUse: only an admitted model reviews. The Fable ban is lifted (Jay 2026-12-28)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "guards" / "model-ban-guard.py"
BRIEF = "objectif: a\nperimetre: b\nzones suspectes: c\nréfute ce diff"


def _run(tool: str, tool_input: dict) -> subprocess.CompletedProcess:
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input}
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload).encode(),
                          capture_output=True, timeout=60)


def test_the_fable_model_is_no_longer_refused():
    assert _run("Agent", {"subagent_type": "Explore", "prompt": "x", "model": "fable"}).returncode == 0
    assert _run("Bash", {"command": "claude --model claude-fable-5-1 -p x"}).returncode == 0


def test_malformed_input_passes():
    r = subprocess.run([sys.executable, str(HOOK)], input=b"not json", capture_output=True, timeout=60)
    assert r.returncode == 0


# --- Relecteur : seul un modèle admis par la mesure relit (carte de la méthode, 2026-12-25) ---


def _relecture(model: str | None, prompt: str = BRIEF, agent: str = "Cross Model Reviewer Master") -> subprocess.CompletedProcess:
    return _run("Agent", {"subagent_type": agent, "prompt": prompt, **({"model": model} if model else {})})


def test_should_refuse_a_reviewer_run_on_a_model_that_was_never_admitted():
    for model in ("sonnet", "haiku", "fable", "claude-sonnet-5-6", "un-modele-inconnu"):
        r = _relecture(model)
        assert r.returncode == 2 and "relecteur" in r.stderr.decode("utf-8"), model
    # le même mot que `review_launch` : un agent dont le brief compte comme relecture est un relecteur
    assert _relecture("sonnet", agent="Code Review Master").returncode == 2


def test_should_let_an_admitted_reviewer_a_bench_run_and_other_agents_pass():
    assert _relecture("opus").returncode == 0
    assert _relecture("claude-opus-5-6").returncode == 0
    assert _relecture(None).returncode == 0
    assert _relecture("sonnet", "[BANC-RELECTURE]\nréfute").returncode == 0
    assert _relecture("sonnet", agent="Veille Master").returncode == 0
    assert _relecture("sonnet", BRIEF + " le texte cite [BANC-RELECTURE] en passant").returncode == 2


def test_should_describe_every_model_with_known_risk_classes_only():
    racine = HOOK.parents[2] / "rules-ondemand"
    classes = {r["id"] for r in json.loads((racine / "methode.json").read_text(encoding="utf-8"))["risques"]}
    modeles = json.loads((racine / "modeles.json").read_text(encoding="utf-8"))["modeles"]
    assert len({m["id"] for m in modeles}) == len(modeles)
    for m in modeles:
        assert set(m["rediger"]) | set(m["relire"]) <= classes and m["preuve"], m["id"]


def test_should_tell_the_truth_about_a_measured_run():
    """Le garde promettait que ce verdict n'ouvrait rien ; une ligne [REVIEW] rendue par le banc aurait ouvert la porte."""
    r = _relecture("sonnet")
    dit = (r.stderr + r.stdout).decode("utf-8", "replace")
    assert "n'ouvre rien" not in dit and "sans ligne [REVIEW]" in dit


# --- Le brief se vérifie au lancement : manquant, il ne se découvrait qu'à la mise en ligne (256 refus, 2026-12-30) ---


def test_a_reviewer_launched_without_its_four_lines_is_refused_at_once():
    for prompt in ("Relis ce diff et réfute.", "perimetre: b\nzones suspectes: c\nréfute", "objectif: a\nperimetre: b\nzones suspectes: c"):
        r = _relecture(None, prompt)
        assert r.returncode == 2 and "zones suspectes:" in r.stderr.decode("utf-8"), prompt


def test_the_brief_is_not_asked_of_a_bench_run_or_of_another_agent():
    assert _relecture(None, "[BANC-RELECTURE]\nrelis").returncode == 0
    assert _relecture(None, "cherche le fichier", agent="Explore").returncode == 0
