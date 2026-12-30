"""guards/refus-repetes-guard.py — au 2e refus une recherche à jour, au 3e l'arrêt (Jay 2026-12-29)."""

from __future__ import annotations

import subprocess

from defauts_helpers import appel, commit, depot, dit, journal, lancer, refuse

G = "guards/refus-repetes-guard.py"
REVUE = {"subagent_type": "Cross Model Reviewer Master", "prompt": "relis"}
RECUL = "[RECUL]\n- cause racine: la règle n'était pas écrite\n- ce qui change: la règle d'abord\n- signal au pilote: sans pilote"


def fail(famille: str) -> dict:
    return dit(f"[REVIEW] par x le 2026-12-29 sur abc1234 — verdict: FAIL, famille: {famille}, non")


def tour(famille: str = "chemin-non-borne") -> list[dict]:
    return [appel("Agent", REVUE), fail(famille)]


def commettre(repo, chemin, message="feat: x"):
    return lancer(G, "Bash", {"command": f'git commit -m "{message}"'}, chemin, cwd=repo)


def test_one_refusal_asks_nothing(tmp_path):
    repo = depot(tmp_path)
    assert commettre(repo, journal(tmp_path, *tour())).returncode == 0


def test_the_second_refusal_of_a_family_without_search_blocks_commit_and_relaunch(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour(), *tour())
    assert refuse(commettre(repo, j), "recherche")
    assert refuse(lancer(G, "Agent", REVUE, j, cwd=repo), "recherche")


def test_a_real_search_after_the_second_refusal_clears_it(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour(), *tour(), appel("mcp__shinkofa-web__web_search", {"query": "x"}))
    assert commettre(repo, j).returncode == 0


def test_a_search_before_the_second_refusal_does_not_count(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour(), appel("WebSearch", {"query": "x"}), *tour())
    assert refuse(commettre(repo, j), "recherche")


def test_two_different_families_do_not_require_a_search(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour("chemin-non-borne"), *tour("journal-illisible"))
    assert commettre(repo, j).returncode == 0


def test_the_third_refusal_stops_whatever_the_family(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour("a-x"), *tour("b-y"), *tour("c-z"), appel("WebSearch"))
    assert refuse(commettre(repo, j), "[RECUL]")
    assert refuse(lancer(G, "Agent", REVUE, j, cwd=repo), "[RECUL]")


def test_a_written_step_back_reopens(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour("a-x"), *tour("b-y"), *tour("c-z"), dit(RECUL))
    assert commettre(repo, j).returncode == 0


def test_a_step_back_claiming_a_signal_never_sent_is_refused(tmp_path):
    repo = depot(tmp_path)
    envoye = RECUL.replace("sans pilote", "envoyé")
    j = journal(tmp_path, *tour("a-x"), *tour("b-y"), *tour("c-z"), dit(envoye))
    assert refuse(commettre(repo, j), "[RECUL]")
    j = journal(tmp_path, *tour("a-x"), *tour("b-y"), *tour("c-z"),
                appel("SendMessage", {"to": "local_x", "message": "m"}), dit(envoye))
    assert commettre(repo, j).returncode == 0


def test_a_verdict_said_again_is_one_refusal(tmp_path):
    repo = depot(tmp_path)
    j = journal(tmp_path, *tour(), fail("chemin-non-borne"))
    assert commettre(repo, j).returncode == 0


def test_a_pass_resets(tmp_path):
    repo = depot(tmp_path)
    ok = dit("[REVIEW] par x le 2026-12-29 sur abc1234 — verdict: PASS, ok")
    j = journal(tmp_path, *tour(), *tour(), ok, *tour())
    assert commettre(repo, j).returncode == 0


def test_the_third_repair_of_one_file_requires_a_search(tmp_path):
    repo = depot(tmp_path)
    for n in (1, 2):
        commit(repo, "a.py", f"fix: essai {n}")
    (repo / "a.py").write_text("x", encoding="utf-8")
    assert refuse(commettre(repo, journal(tmp_path), "fix: essai 3"), "recherche")
    j = journal(tmp_path, appel("WebSearch", ts="2099-01-01T10:00:00.000Z"))
    assert commettre(repo, j, "fix: essai 3").returncode == 0


def test_a_trivial_repair_or_a_feature_or_another_file_passes(tmp_path):
    repo = depot(tmp_path)
    for n in (1, 2):
        commit(repo, "a.py", f"fix: essai {n}")
    (repo / "a.py").write_text("x", encoding="utf-8")
    assert commettre(repo, journal(tmp_path), "feat: autre").returncode == 0
    assert commettre(repo, journal(tmp_path), "fix: coquille\n[ROBUSTNESS-SKIP] motif: typo").returncode == 0
    (repo / "a.py").write_text("x\n", encoding="utf-8")
    (repo / "b.py").write_text("y", encoding="utf-8")
    import subprocess
    subprocess.run(["git", "add", "b.py"], cwd=repo, check=True)
    assert commettre(repo, journal(tmp_path), "fix: autre fichier").returncode == 0


def test_the_other_message_tool_also_warns_the_pilot(tmp_path):
    """Relecture 2026-12-29 : seul SendMessage comptait ; la séance qui avait prévenu restait bloquée."""
    repo = depot(tmp_path)
    envoye = RECUL.replace("sans pilote", "envoyé")
    j = journal(tmp_path, *tour("a-x"), *tour("b-y"), *tour("c-z"),
                appel("mcp__ccd_session_mgmt__send_message", {"session_id": "local_x", "message": "m"}), dit(envoye))
    assert commettre(repo, j).returncode == 0


def _reparer(repo, nom, sujet):
    cible = repo / nom
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.write_text(sujet, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", nom], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t.test", "commit", "-qm", sujet],
                   check=True, capture_output=True)


def test_a_shared_file_repaired_for_other_subjects_is_not_the_same_piece(tmp_path):
    """Seconde relecture 2026-12-29 : un fichier de traductions déclenchait le refus au 3e sujet différent."""
    repo = depot(tmp_path)
    for sujet in ("fix(agenda): a", "fix(chat): b"):
        _reparer(repo, "src/commun.ts", sujet)
        _reparer(repo, "locales/fr.json", sujet + " texte")
    j = journal(tmp_path, dit("rien"))
    (repo / "src/commun.ts").write_text("x", encoding="utf-8")
    assert commettre(repo, j, "fix(voix): c").returncode == 0
    (repo / "locales/fr.json").write_text("x", encoding="utf-8")
    assert commettre(repo, j, "fix(chat): d").returncode == 0


def test_a_chained_add_judges_only_the_files_it_names(tmp_path):
    repo = depot(tmp_path)
    for sujet in ("fix(d): a", "fix(d): b"):
        _reparer(repo, "lourd.py", sujet)
    (repo / "lourd.py").write_text("x", encoding="utf-8")
    (repo / "d.py").write_text("x", encoding="utf-8")
    j = journal(tmp_path, dit("rien"))
    r = lancer(G, "Bash", {"command": "git add d.py && git commit -m 'fix(d): y'"}, j, cwd=repo)
    assert r.returncode == 0
    r = lancer(G, "Bash", {"command": "git add lourd.py && git commit -m 'fix(d): y'"}, j, cwd=repo)
    assert refuse(r, "3e réparation")


def test_an_added_folder_is_judged_file_by_file(tmp_path):
    """Troisième relecture 2026-12-29 : `git add src/` comptait toutes les réparations du dossier comme d'une pièce."""
    repo = depot(tmp_path)
    _reparer(repo, "src/a.py", "fix(x): a")
    _reparer(repo, "src/b.py", "fix(x): b")
    (repo / "src" / "c.py").write_text("x", encoding="utf-8")
    j = journal(tmp_path, dit("rien"))
    r = lancer(G, "Bash", {"command": "git add src/ && git commit -m 'fix(x): c'"}, j, cwd=repo)
    assert r.returncode == 0


def test_the_stop_says_where_the_step_back_is_read(tmp_path):
    """Écrit en cours de tour, il n'est pas toujours gardé par le journal : la sortie dite doit être la sûre."""
    repo = depot(tmp_path)
    r = commettre(repo, journal(tmp_path, *tour("a-x"), *tour("b-y"), *tour("c-z")))
    assert refuse(r, "dernier message")


def _deux_reparations(tmp_path, nom="src/lourd.py"):
    repo = depot(tmp_path)
    for sujet in ("fix(d): a", "fix(d): b"):
        _reparer(repo, nom, sujet)
    (repo / nom).write_text("x", encoding="utf-8")
    (repo / "src" / "d.py").write_text("x", encoding="utf-8")
    return repo, journal(tmp_path, dit("rien"))


def _bash(repo, j, commande):
    return lancer(G, "Bash", {"command": commande}, j, cwd=repo)


def test_a_file_named_from_a_subfolder_is_counted(tmp_path):
    repo, j = _deux_reparations(tmp_path)
    assert refuse(_bash(repo, j, f"cd '{repo / 'src'}' && git add lourd.py && git commit -m 'fix(d): y'"), "3e réparation")
    assert _bash(repo, j, f"cd '{repo / 'src'}' && git add d.py && git commit -m 'fix(d): y'").returncode == 0


def test_a_pattern_is_read_as_git_reads_it(tmp_path):
    repo, j = _deux_reparations(tmp_path)
    assert refuse(_bash(repo, j, "git add 'src/lou*.py' && git commit -m 'fix(d): y'"), "3e réparation")


def test_a_commit_limited_to_named_paths_judges_only_them(tmp_path):
    repo, j = _deux_reparations(tmp_path)
    subprocess.run(["git", "-C", str(repo), "add", "src"], check=True, capture_output=True)
    assert _bash(repo, j, "git commit -m 'fix(d): y' -- src/d.py").returncode == 0
    assert refuse(_bash(repo, j, "git commit -m 'fix(d): y' -- src/lourd.py"), "3e réparation")


def test_a_named_path_that_matches_nothing_judges_nothing(tmp_path):
    repo, j = _deux_reparations(tmp_path)
    assert _bash(repo, j, 'git add "$AUTRE" && git commit -m "fix(d): y"').returncode == 0


def test_a_redirection_never_hides_a_third_repair(tmp_path):
    """Relecture du 2026-12-30 : `2>/dev/null` vidait toute la liste, et la 3e réparation passait."""
    repo, j = _deux_reparations(tmp_path)
    for commande in ("git add src/lourd.py 2>/dev/null && git commit -m 'fix(d): y'",
                     "git add src/lourd.py > /dev/null && git commit -m 'fix(d): y'",
                     "git commit -m 'fix(d): y' -- src/lourd.py > /dev/null 2>&1",
                     "git add src/lourd.py /hors/du/depot && git commit -m 'fix(d): y'"):
        assert refuse(_bash(repo, j, commande), "3e réparation"), commande


def test_a_session_already_in_a_subfolder_is_counted(tmp_path):
    repo, j = _deux_reparations(tmp_path)
    r = lancer(G, "Bash", {"command": "git commit -m 'fix(d): y' -- lourd.py"}, j, cwd=repo / "src")
    assert refuse(r, "3e réparation")
