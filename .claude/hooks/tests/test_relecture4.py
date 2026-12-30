"""Les cinq défauts de la 4e relecture du 2026-12-29."""

from __future__ import annotations

import pytest

from defauts_helpers import appel, commit, depot, dit, journal, lancer, refuse

R = "guards/refus-repetes-guard.py"
A = "guards/atelier-propre-guard.py"
S = "guards/son-guard.py"


def bloc(sujet: str) -> str:
    return f"""git commit -m "$(cat <<'EOF'\n{sujet}\n\nl'apostrophe d'un message\nEOF\n)\""""


def trois_refus(tmp_path):
    revue = appel("Agent", {"subagent_type": "Cross Model Reviewer Master", "prompt": "relis"})
    fails = [dit(f"[REVIEW] par x le 2026-12-29 sur abc1234 — verdict: FAIL, famille: {f}, non") for f in ("a-x", "b-y", "c-z")]
    return journal(tmp_path, revue, fails[0], revue, fails[1], revue, fails[2], appel("WebSearch"))


def reparer_deux_fois(repo, fichier):
    for n in (1, 2):
        commit(repo, fichier, f"fix(x): essai {n}")
    (repo / fichier).write_text("x", encoding="utf-8")


def bash(repo, commande, j, cwd=None):
    return lancer(R, "Bash", {"command": commande}, j, cwd=cwd or repo)


def test_a_commit_message_built_by_a_heredoc_is_a_commit(tmp_path):
    repo = depot(tmp_path)
    assert refuse(bash(repo, bloc("feat: l'un"), trois_refus(tmp_path)), "[RECUL]")


def test_a_third_repair_written_as_a_heredoc_block_is_counted(tmp_path):
    repo = depot(tmp_path)
    reparer_deux_fois(repo, "lourd.py")
    assert refuse(bash(repo, "git add lourd.py && " + bloc("fix(x): c"), journal(tmp_path, dit("rien"))), "3e réparation")


def test_a_message_read_from_a_file_is_read(tmp_path):
    repo = depot(tmp_path)
    reparer_deux_fois(repo, "lourd.py")
    (repo / "msg.txt").write_text("fix(x): c\n", encoding="utf-8")
    assert refuse(bash(repo, "git add lourd.py && git commit -F msg.txt", journal(tmp_path, dit("rien"))), "3e réparation")


def test_a_worktree_that_failed_to_be_created_does_not_block_the_report(tmp_path):
    repo = depot(tmp_path)
    (repo / "ailleurs").mkdir()
    (repo / "docs" / "Sessions").mkdir(parents=True)
    demande = appel("Bash", {"command": "git worktree add ailleurs"}, ts="2020-01-01T00:00:00.000Z")
    echec = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t", "is_error": True, "content": "fatal: already exists"}]}}
    rapport = str(repo / "docs" / "Sessions" / "s.md")
    r = lancer(A, "Write", {"file_path": rapport, "content": "x"}, journal(tmp_path, demande, echec), cwd=repo)
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("commande", ["aplay -l", "aplay --version", "paplay --version", "mpv --version",
                                      "paplay --volume=0 a.wav", "aplay -D null a.wav", "aplay -L"])
def test_a_command_that_makes_no_sound_passes(commande, tmp_path):
    assert lancer(S, "Bash", {"command": commande}, cwd=tmp_path).returncode == 0


@pytest.mark.parametrize("commande", ["play a.wav", "pw-play a.wav", "wsl -d Ubuntu aplay a.wav", "aplay a.wav",
                                      "aplay -D default a.wav"])
def test_a_command_that_makes_sound_is_refused(commande, tmp_path):
    assert refuse(lancer(S, "Bash", {"command": commande}, cwd=tmp_path), "son")


@pytest.mark.parametrize("commande", [
    'F=autre.py; git add "$F" && git commit -m "fix(x): c"',
    'cd "$R" && git add autre.py && git commit -m "fix(x): c"',
    'for f in autre.py; do git add "$f"; done; git commit -m "fix(x): c"',
    "bash -c 'cd web && ls' && git add autre.py && git commit -m 'fix(x): c'",
    "ssh vps 'cd web && ls'; git add autre.py && git commit -m 'fix(x): c'",
    "(cd web && ls) && git add autre.py && " + bloc("fix(x): c"),
])
def test_a_file_outside_the_commit_is_never_judged(commande, tmp_path):
    """5e relecture : un chemin non résolu faisait juger tous les fichiers modifiés."""
    repo = depot(tmp_path)
    reparer_deux_fois(repo, "lourd.py")
    (repo / "autre.py").write_text("x", encoding="utf-8")
    (repo / "web").mkdir()
    r = bash(repo, commande, journal(tmp_path, dit("rien")))
    assert r.returncode == 0, r.stderr


def test_a_message_file_rewritten_by_the_same_command_is_not_read_stale(tmp_path):
    repo = depot(tmp_path)
    reparer_deux_fois(repo, "lourd.py")
    (repo / "msg.txt").write_text("fix(x): vieux\n", encoding="utf-8")
    commande = "cat > msg.txt <<'EOF'\nfeat: neuf\nEOF\ngit add lourd.py && git commit -F msg.txt"
    r = bash(repo, commande, journal(tmp_path, dit("rien")))
    assert r.returncode == 0, r.stderr


def test_an_accented_file_name_is_still_counted(tmp_path):
    repo = depot(tmp_path)
    reparer_deux_fois(repo, "é.py")
    assert refuse(bash(repo, "git add é.py && git commit -m 'fix(x): c'", journal(tmp_path, dit("rien"))), "3e réparation")


def test_a_copy_left_behind_is_seen_even_if_the_rest_of_the_line_failed(tmp_path):
    repo = depot(tmp_path)
    (repo / "copie").mkdir()
    (repo / "copie" / ".git").write_text("gitdir: ailleurs", encoding="utf-8")
    (repo / "docs" / "Sessions").mkdir(parents=True)
    demande = appel("Bash", {"command": "git worktree add copie && false"}, ts="2020-01-01T00:00:00.000Z")
    echec = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t", "is_error": True, "content": "1 failed"}]}}
    rapport = str(repo / "docs" / "Sessions" / "s.md")
    r = lancer(A, "Write", {"file_path": rapport, "content": "x"}, journal(tmp_path, demande, echec), cwd=repo)
    assert refuse(r, "copie")


def test_a_folder_named_but_unchanged_is_not_one_piece(tmp_path):
    """6e relecture : `git add autre.py tests` additionnait toutes les réparations du dossier."""
    repo = depot(tmp_path)
    commit(repo, "tests/a.py", "fix(x): a")
    commit(repo, "tests/b.py", "fix(x): b")
    (repo / "autre.py").write_text("x", encoding="utf-8")
    r = bash(repo, "git add autre.py tests && git commit -m 'fix(x): c'", journal(tmp_path, dit("rien")))
    assert r.returncode == 0, r.stderr
