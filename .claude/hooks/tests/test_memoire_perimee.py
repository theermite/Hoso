"""Un souvenir remplacé ne se cite plus comme règle en vigueur : le plus récent l'emporte (Jay 2026-12-29)."""

from __future__ import annotations

import sys

from defauts_helpers import HOOKS, lancer

sys.path.insert(0, str(HOOKS / "lib"))
import memory_index  # noqa: E402

VIEUX = "---\nname: interdit-x\ndescription: X est interdit\ntype: feedback\n---\nComment l'appliquer : x\n"
NEUF = ("---\nname: x-autorise\ndescription: X est autorisé\ntype: feedback\nremplace: interdit-x\ndate: 2026-12-29\n"
        "---\nComment l'appliquer : y\n")


def dossier(tmp_path):
    (tmp_path / "interdit-x.md").write_text(VIEUX, encoding="utf-8")
    (tmp_path / "x-autorise.md").write_text(NEUF, encoding="utf-8")
    return tmp_path


def test_a_replaced_memory_leaves_the_loaded_index_and_is_marked_in_the_full_one(tmp_path):
    fiches = memory_index.lire_memoires(dossier(tmp_path))
    charge = memory_index.rendre_index_charge(fiches)
    assert "x-autorise" in charge and "interdit-x" not in charge
    complet = memory_index.rendre_index_complet(fiches)
    ligne = next(x for x in complet.splitlines() if "interdit-x.md" in x)
    assert "PÉRIMÉ" in ligne and "x-autorise" in ligne


def test_a_memory_that_lifts_a_rule_without_naming_it_is_warned(tmp_path):
    contenu = NEUF.replace("remplace: interdit-x\n", "") + "L'interdiction ne s'applique plus.\n"
    r = lancer("quality/memory-format-gate.py", "Write",
               {"file_path": "/a/05-Memoire/x-autorise.md", "content": contenu})
    assert b"remplace:" in r.stderr


def test_a_replacement_that_names_nothing_real_is_warned(tmp_path):
    d = tmp_path / "05-Memoire"
    d.mkdir()
    r = lancer("quality/memory-format-gate.py", "Write", {"file_path": str(d / "n.md"), "content": NEUF})
    assert b"interdit-x" in r.stderr


def test_an_empty_field_does_not_swallow_the_next_line(tmp_path):
    import sys
    from defauts_helpers import HOOKS
    sys.path.insert(0, str(HOOKS / "lib"))
    from memory_index import lire_memoires
    (tmp_path / "a.md").write_text("---\nname: a\ndescription: x\n---\nx", encoding="utf-8")
    (tmp_path / "b.md").write_text("---\nname: b\ndescription: y\nremplace:\nwhy: a\n---\ny", encoding="utf-8")
    assert not any(f.get("perime") or "PÉRIMÉ" in str(f) for f in lire_memoires(tmp_path))
