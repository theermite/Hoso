"""Lancer un garde comme le harnais, et écrire un journal de séance factice (défauts du 2026-12-29)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1]


def lancer(garde: str, outil: str, entree: dict, journal: str = "", cwd: Path | None = None, **plus):
    charge = {"hook_event_name": "PreToolUse", "tool_name": outil, "tool_input": entree, "transcript_path": journal, **plus}
    return subprocess.run([sys.executable, str(HOOKS / garde)], input=json.dumps(charge).encode(),
                          capture_output=True, timeout=60, cwd=str(cwd) if cwd else None)


def refuse(r, mot: str = "BLOCKED") -> bool:
    return r.returncode == 2 and mot.encode("utf-8") in r.stderr


def dit(texte: str, ts: str = "2099-01-01T10:00:00.000Z") -> dict:
    return {"type": "assistant", "timestamp": ts, "message": {"role": "assistant", "content": [{"type": "text", "text": texte}]}}


def appel(outil: str, entree: dict | None = None, ts: str = "2099-01-01T10:00:00.000Z") -> dict:
    return {"type": "assistant", "timestamp": ts, "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": "t", "name": outil, "input": entree or {}}]}}


def journal(tmp_path: Path, *entrees: dict) -> str:
    p = tmp_path / "j.jsonl"
    p.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entrees), encoding="utf-8")
    return str(p)


def depot(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for cle, valeur in (("user.email", "t@example.test"), ("user.name", "t"), ("commit.gpgsign", "false")):
        subprocess.run(["git", "config", cle, valeur], cwd=tmp_path, check=True)
    return tmp_path


def commit(repo: Path, fichier: str, message: str) -> None:
    (repo / fichier).parent.mkdir(parents=True, exist_ok=True)
    with (repo / fichier).open("a", encoding="utf-8") as f:
        f.write(message + "\n")
    subprocess.run(["git", "add", fichier], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "--no-verify", "-m", message], cwd=repo, check=True)
