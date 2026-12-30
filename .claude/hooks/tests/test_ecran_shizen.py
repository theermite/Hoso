"""guards/ecran-shizen-guard.py — un écran de Shizen ne se construit pas sans son réglage de chat (Jay 2026-12-29)."""

from __future__ import annotations

from defauts_helpers import lancer, refuse

G = "guards/ecran-shizen-guard.py"


def projet(tmp_path, nom="@shinkofa/shizen"):
    (tmp_path / "package.json").write_text('{"name": "%s"}' % nom, encoding="utf-8")
    return tmp_path


def test_a_build_without_the_chat_setting_is_refused(tmp_path):
    repo = projet(tmp_path)
    for cmd in ("pnpm build", "npm run build", "npx vite build", "VITE_CHAT_TRANSPORT= pnpm build",
                "ssh vps 'cd /srv/shinkofa/shizen && npm run build'", "cmd /c 'set VITE_X=1 && npm run build'"):
        assert refuse(lancer(G, "Bash", {"command": cmd}, cwd=repo), "VITE_CHAT_TRANSPORT"), cmd


def test_a_build_with_the_setting_passes(tmp_path):
    repo = projet(tmp_path)
    for cmd in ("VITE_CHAT_TRANSPORT=server pnpm build", "VITE_CHAT_TRANSPORT=server /mnt/data/un-seul.sh npm run build",
                'set "VITE_CHAT_TRANSPORT=server" && npm run build', "pnpm test a.test.ts", "git commit -m 'fix: vite build'"):
        assert lancer(G, "Bash", {"command": cmd}, cwd=repo).returncode == 0, cmd


def test_the_setting_written_in_the_production_env_file_counts(tmp_path):
    repo = projet(tmp_path)
    (repo / ".env.production").write_text("VITE_CHAT_TRANSPORT=server\n", encoding="utf-8")
    assert lancer(G, "Bash", {"command": "pnpm build"}, cwd=repo).returncode == 0


def test_another_project_is_not_concerned(tmp_path):
    assert lancer(G, "Bash", {"command": "pnpm build"}, cwd=projet(tmp_path, "@shinkofa/kobo")).returncode == 0


def test_a_build_aimed_at_shizen_from_elsewhere_is_refused(tmp_path):
    """Relecture 2026-12-29 : -C, --dir, --prefix et --filter visaient Shizen sans être lus."""
    repo = projet(tmp_path, "@shinkofa/kata")
    for cmd in ("pnpm -C D:/30-Dev-Projects/Shizen build", "pnpm --dir D:/30-Dev-Projects/Shizen build",
                "npm --prefix D:/30-Dev-Projects/Shizen run build", "pnpm --filter @shinkofa/shizen build"):
        assert refuse(lancer(G, "Bash", {"command": cmd}, cwd=repo), "VITE_CHAT_TRANSPORT"), cmd
        assert lancer(G, "Bash", {"command": "VITE_CHAT_TRANSPORT=server " + cmd}, cwd=repo).returncode == 0, cmd
