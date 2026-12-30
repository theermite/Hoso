"""guards/atelier-propre-guard.py — une séance supprime ses essais avant son rapport (Jay 2026-12-28)."""

from __future__ import annotations

import os
import subprocess

from defauts_helpers import appel, depot, journal, lancer, refuse

G = "guards/atelier-propre-guard.py"
DEBUT = "2020-01-01T10:00:00.000Z"


def rapport(repo, chemin):
    cible = str(repo / "docs" / "Sessions" / "Session-2026-12-29-001.md")
    return lancer(G, "Write", {"file_path": cible, "content": "x"}, chemin, cwd=repo)


def test_a_clean_workshop_passes(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    assert rapport(repo, journal(tmp_path, appel("Bash", {"command": "ls"}, ts=DEBUT))).returncode == 0


def test_a_leftover_trial_file_of_the_session_is_refused(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    j = journal(tmp_path, appel("Bash", {"command": "ls"}, ts=DEBUT))
    for nom in ("tmp_mesure.json", "essai.py", "copie-backup/a.py", "sortie.log"):
        cible = repo / nom
        cible.parent.mkdir(exist_ok=True)
        cible.write_text("x", encoding="utf-8")
        assert refuse(rapport(repo, j), "atelier"), nom
        cible.unlink()


def test_an_older_file_a_real_file_and_a_test_are_left_alone(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    vieux = repo / "tmp_ancien.json"
    vieux.write_text("x", encoding="utf-8")
    os.utime(vieux, (946684800, 946684800))
    (repo / "module.py").write_text("x", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_essai.py").write_text("x", encoding="utf-8")
    assert rapport(repo, journal(tmp_path, appel("Bash", {"command": "ls"}, ts=DEBUT))).returncode == 0


def test_a_worktree_the_session_added_and_left_is_refused(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    (tmp_path / "copie").mkdir()
    (tmp_path / "copie" / ".git").write_text("gitdir: x", encoding="utf-8")  # ce qui fait une copie
    j = journal(tmp_path, appel("Bash", {"command": f"git worktree add '{(tmp_path / 'copie').as_posix()}' -b x"}, ts=DEBUT))
    assert refuse(rapport(repo, j), "atelier")
    (tmp_path / "copie" / ".git").unlink()
    (tmp_path / "copie").rmdir()
    assert rapport(repo, j).returncode == 0


def test_another_file_than_a_report_is_not_judged(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    (repo / "tmp_x").write_text("x", encoding="utf-8")
    r = lancer(G, "Write", {"file_path": str(repo / "a.md"), "content": "x"},
               journal(tmp_path, appel("Bash", {"command": "ls"}, ts=DEBUT)), cwd=repo)
    assert r.returncode == 0


def test_source_files_named_like_a_trial_are_real_work(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    j = journal(tmp_path, appel("Bash", {"command": "ls"}, ts=DEBUT))
    for nom in ("lib/essai_connecte.py", "src/useEssaiGratuit.ts", "temp.config.ts"):
        cible = repo / nom
        cible.parent.mkdir(exist_ok=True)
        cible.write_text("x", encoding="utf-8")
    assert rapport(repo, j).returncode == 0


def test_a_worktree_written_with_a_git_bash_path_is_seen(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    (tmp_path / "copie").mkdir()
    (tmp_path / "copie" / ".git").write_text("gitdir: x", encoding="utf-8")  # ce qui fait une copie
    brut = (tmp_path / "copie").as_posix()
    bash = "/" + brut[0].lower() + brut[2:] if brut[1:2] == ":" else brut
    j = journal(tmp_path, appel("Bash", {"command": f"git worktree add {bash} -b x"}, ts=DEBUT))
    assert refuse(rapport(repo, j), "atelier")


def test_a_quoted_sentence_naming_the_command_is_not_a_copy(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    j = journal(tmp_path, appel("Bash", {"command": "echo 'git worktree add . sert a isoler'"}, ts=DEBUT))
    assert rapport(repo, j).returncode == 0


def test_a_report_written_inside_its_own_worktree_passes(tmp_path):
    """Troisième relecture 2026-12-29 : la séance ne pouvait pas écrire son rapport dans la copie qu'elle avait créée."""
    repo = tmp_path / "r"
    repo.mkdir()
    depot(repo)
    copie = tmp_path / "copie"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", str(copie), "-b", "chantier"], check=True,
                   capture_output=True)
    j = journal(tmp_path, appel("Bash", {"command": f"git worktree add '{copie.as_posix()}' -b chantier"}, ts=DEBUT))
    assert rapport(copie, j).returncode == 0
    assert refuse(rapport(repo, j), "atelier")
