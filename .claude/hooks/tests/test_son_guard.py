"""guards/son-guard.py — aucun essai automatique audible (Jay 2026-12-29 : un essai a joué dans son casque)."""

from __future__ import annotations

from defauts_helpers import lancer, refuse

G = "guards/son-guard.py"


def test_commands_that_play_sound_are_refused(tmp_path):
    for outil, cmd in (("Bash", "ffplay son.mp3"), ("Bash", "start essai.wav"), ("Bash", "mpv clip.mp4"),
                       ("PowerShell", "[console]::beep(440,500)"), ("PowerShell", "Invoke-Item .\\a.mp3"),
                       ("PowerShell", "(New-Object Media.SoundPlayer 'a.wav').PlaySync()"),
                       ("Bash", "python -c \"import winsound; winsound.Beep(440, 500)\"")):
        assert refuse(lancer(G, outil, {"command": cmd}, cwd=tmp_path), "son"), cmd


def test_muted_or_silent_commands_pass(tmp_path):
    for cmd in ("ffplay -nodisp -an son.mp4", "mpv --mute=yes clip.mp4", "ffmpeg -i a.wav b.mp3", "ls a.mp3",
                "ffprobe a.mp3", "git commit -m 'fix: start essai.wav'", "grep -rn winsound ."):
        assert lancer(G, "Bash", {"command": cmd}, cwd=tmp_path).returncode == 0, cmd


def test_browser_trials_need_a_muted_browser(tmp_path):
    config = tmp_path / "playwright.config.ts"
    config.write_text("export default {use: {}}", encoding="utf-8")
    assert refuse(lancer(G, "Bash", {"command": "npx playwright test a.spec.ts"}, cwd=tmp_path), "mute-audio")
    config.write_text("export default {use:{launchOptions:{args:['--mute-audio']}}}", encoding="utf-8")
    assert lancer(G, "Bash", {"command": "npx playwright test a.spec.ts"}, cwd=tmp_path).returncode == 0


def test_a_script_that_launches_a_browser_with_a_window_is_muted_too(tmp_path):
    (tmp_path / "essai.py").write_text("browser = p.chromium.launch(headless=False)\n", encoding="utf-8")
    assert refuse(lancer(G, "Bash", {"command": "python essai.py"}, cwd=tmp_path), "mute-audio")


def test_the_linux_and_mac_players_are_refused_too():
    for cmd in ("aplay a.wav", "afplay a.mp3", "paplay a.ogg"):
        assert lancer(G, "Bash", {"command": cmd}).returncode == 2, cmd
