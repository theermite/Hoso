"""guards/lancement-seance-guard.py — modèle et projet écrits au lancement d'une séance (Jay 2026-12-29)."""

from __future__ import annotations

from defauts_helpers import lancer, refuse

G = "guards/lancement-seance-guard.py"
BRIEF = "Projet servi : Dojo. Étape 0 : chercher dans la Toolbox."
LANCER = "mcp__ccd_session__start_session"


def test_a_session_launched_without_a_model_is_refused():
    r = lancer(G, LANCER, {"initiation": "user_asked", "prompt": BRIEF, "title": "t"})
    assert refuse(r, "model")


def test_a_session_launched_without_the_project_it_serves_is_refused():
    r = lancer(G, LANCER, {"initiation": "user_asked", "prompt": "fais", "model": "claude-sonnet-5-6"})
    assert refuse(r, "Projet servi")


def test_a_complete_launch_a_bare_offer_and_a_card_click_pass():
    for entree in ({"initiation": "user_asked", "prompt": BRIEF, "model": "claude-sonnet-5-6"},
                   {"initiation": "offer", "title": "t"},
                   {"proposal_id": "abc"}):
        assert lancer(G, LANCER, entree).returncode == 0, entree


def test_a_claude_session_started_from_a_terminal_names_its_model():
    for cmd in ("claude -p 'relis'", "ssh vps \"tmux new -d -s x 'claude --remote-control'\"",
                "tmux send-keys -t x 'claude' Enter", "cd /a && claude 'fais le lot'"):
        assert refuse(lancer(G, "Bash", {"command": cmd}), "--model"), cmd


def test_claude_housekeeping_and_mere_mentions_pass():
    for cmd in ("claude --version", "claude mcp list", "claude update", "claude -p --model opus 'x'",
                "grep claude notes.md", "git commit -m 'docs: claude -p'", "ssh vps 'claude --model sonnet -p x'"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 0, cmd


def test_a_command_that_only_names_claude_passes():
    for cmd in ("ssh vps pgrep claude", "ssh vps ls -la claude", "ssh vps tmux kill-session -t claude",
                "ssh vps claude --version", "timeout 5 claude --version"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 0, cmd


def test_a_wrapped_launch_without_model_is_still_refused():
    for cmd in ("npx claude", "ssh vps 'claude -p x'", "tmux new -d claude", "tmux send-keys -t a 'claude' Enter",
                "timeout 60 claude -p x", "bash -c 'claude'"):
        assert refuse(lancer(G, "Bash", {"command": cmd}), "--model"), cmd
