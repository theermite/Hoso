"""guards/file-commune-guard.py — aucun travail lourd hors de la file commune, serveur et tour (Jay 2026-12-29)."""

from __future__ import annotations

import os
import subprocess
import sys

from defauts_helpers import HOOKS, lancer, refuse

G = "guards/file-commune-guard.py"


def test_heavy_work_outside_the_queue_is_refused():
    for cmd in ("pytest", "python -m pytest .claude/hooks/tests -q", "mix test", "pnpm test", "pnpm run build",
                "npm run test", "npx vitest run", "npx playwright test", "docker compose build", "docker build .",
                "docker compose up -d --build", "cargo build --release", "uv run pytest", "cd x && next build",
                "ssh vps 'cd /srv/a && docker compose build'", "ssh vps \"mix test\""):
        assert refuse(lancer(G, "Bash", {"command": cmd}), "file commune"), cmd


def test_light_work_passes():
    for cmd in ("pytest tests/test_a.py", "mix test test/a_test.exs:12", "pnpm test src/a.test.ts", "docker compose up -d",
                "docker compose logs", "git commit -m 'test: mix test'", "grep -rn 'pnpm test' .", "ssh vps 'docker ps'",
                "pytest tests/test_a.py::test_x -q", "pnpm install", "cargo build"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 0, cmd


def test_heavy_work_through_the_queue_passes():
    for cmd in ("/mnt/data/un-seul.sh mix test",
                "ssh vps '/mnt/data/un-seul.sh --prioritaire docker compose up -d --build'",
                "python .claude/hooks/lib/un_seul.py pytest .claude/hooks/tests"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 0, cmd


def test_the_tower_queue_runs_the_command_and_keeps_its_exit_code(tmp_path):
    r = subprocess.run([sys.executable, str(HOOKS / "lib" / "un_seul.py"), sys.executable, "-c", "raise SystemExit(7)"],
                       capture_output=True, timeout=60, env={**os.environ, "UN_SEUL_DIR": str(tmp_path)})
    assert r.returncode == 7


def test_reading_commands_that_only_name_build_or_test_pass():
    """Relecture 2026-12-29 : le mot suffisait, où qu'il soit."""
    for cmd in ("docker compose logs -f build", "docker logs build", "docker image inspect build", "npm view test",
                "pnpm why test", "pnpm add build", "pytest --version", "pytest --collect-only -q"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 0, cmd


def test_heavy_work_behind_a_wrapper_or_an_alias_is_still_refused():
    for cmd in ("npx --yes vitest run", "env CI=1 pytest", "uv run --with httpx pytest", "npm t", "npm run build",
                "pnpm -C sous-dossier build", "docker compose -f a.yml build", "docker buildx build ."):
        assert refuse(lancer(G, "Bash", {"command": cmd}), "file commune"), cmd


def test_a_whole_suite_under_an_everyday_form_is_refused():
    """Seconde relecture 2026-12-29 : un fichier de réglage passait pour un fichier d'essai visé."""
    for cmd in ("pnpm vitest run", "npx vitest run --config vitest.config.ts", "npx playwright test --config=playwright.config.ts",
                "pytest --ignore=tests/test_x.py", "pytest --deselect tests/test_x.py::a", "bash -lc 'mix test'",
                "vite build", "docker compose exec -T api mix test", "for d in a b; do pytest; done"):
        assert refuse(lancer(G, "Bash", {"command": cmd}), "file commune"), cmd


def test_a_targeted_trial_under_those_forms_still_passes():
    for cmd in ("pnpm vitest run src/a.test.ts", "npx vitest run --config vitest.config.ts src/a.test.ts",
                "docker compose exec -T api mix test test/a_test.exs", "docker compose exec db psql -c 'select 1'"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 0, cmd
