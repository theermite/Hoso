"""lib/lecons.py — au démarrage, les familles d'erreur déjà revenues dans ce dépôt sont rappelées."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import lecons  # noqa: E402


def _depot(tmp_path: Path, messages: list[str]) -> Path:
    git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t.test"]
    subprocess.run([*git, "init", "-q"], check=True)
    for m in messages:
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", m], check=True)
    return tmp_path


def _fix(famille: str) -> str:
    return f"fix: x\n\n[CAUSE]\nfamille: {famille}\ncause: la cause de {famille}\n"


def test_a_family_seen_twice_is_recalled_with_its_count_and_latest_cause(tmp_path):
    depot = _depot(tmp_path, [_fix("Inconnu pris pour un oui"), _fix("inconnu-pris pour un OUI"), _fix("vue une fois")])
    texte = lecons.rappel(depot)
    assert "inconnu pris pour un oui" in texte and "2 fois" in texte and "la cause de" in texte
    assert "vue une fois" not in texte


def test_at_most_three_families(tmp_path):
    depot = _depot(tmp_path, [_fix(f"famille {n}") for n in "abcd" for _ in range(2)])
    assert lecons.rappel(depot).count("2 fois") == 3


def test_nothing_to_say_without_a_repeat_or_without_git(tmp_path):
    assert lecons.rappel(tmp_path) == ""
    assert lecons.rappel(_depot(tmp_path, [_fix("seule")])) == ""
