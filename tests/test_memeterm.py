import io
import random
import re
import shutil
import subprocess
from importlib import resources

import pytest
from PIL import Image

from memeterm import cli, image, quips, quotes, sprites

PACK_DIR = resources.files("memeterm") / "packs"
STATUSES = {"verified", "attributed", "apocryphal", "myth"}
CTX = dict(cmd="x", tool="x", user="x", count=1, n=1, time="00:00")


def pack_files():
    return [f for f in PACK_DIR.iterdir() if f.name.endswith(".toml")]


def always(monkeypatch, value):
    """Make random.random() deterministic for branch testing."""
    monkeypatch.setattr(random, "random", lambda: value)


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    """Ignore the developer's real ~/.config and env vars."""
    for mod in (quips, quotes, cli, sprites):
        monkeypatch.setattr(mod, "CONFIG_DIR", tmp_path)
    for var in ("MEMETERM_TOPICS", "MEMETERM_OFF", "MEMETERM_GRAPHICS",
                "MEMETERM_QUOTE_CHANCE", "MEMETERM_MEMES_DIR", "MEMETERM_DEBUG"):
        monkeypatch.delenv(var, raising=False)


# ── Data validity: catches typos in community PRs ──

@pytest.mark.parametrize("f", pack_files(), ids=lambda f: f.name)
def test_pack_is_valid(f):
    data = quips.tomllib.loads(f.read_text(encoding="utf-8"))
    entries = [(k, e) for k in ("quote", "riff", "fact") for e in data.get(k, [])]
    assert entries, f"{f.name} has no entries"
    for kind, e in entries:
        assert e.get("text"), f"missing text: {e}"
        if "match" in e:
            re.compile(e["match"])
        if kind == "quote":
            assert e.get("by"), f"quote without 'by': {e['text']}"
        if "status" in e:
            assert e["status"] in STATUSES, f"bad status: {e['status']}"
        if kind == "riff":
            assert e.get("nod"), f"riff without 'nod': {e['text']}"
        e["text"].format_map(quips._Safe(CTX))


def test_quips_toml_is_valid():
    q = quips.load_quips()
    assert q["generic"] and q["failure"]
    for rule in q["rule"] + q.get("typo", []):
        re.compile(rule["match"])
        assert rule["quips"], f"empty rule: {rule['match']}"


# ── Quip engine ──

def test_milestone_wins():
    assert quips.pick_quip("ls", 0, count=50).startswith("50 commands")


def test_typo_beats_exit_code():
    q = quips.load_quips()
    pool = next(t["quips"] for t in q["typo"] if "gti" in t["match"])
    expected = {s.format_map(quips._Safe(tool="gti", cmd="gti status")) for s in pool}
    assert quips.pick_quip("gti status", 127) in expected


def test_command_not_found():
    q = quips.load_quips()
    expected = {s.format_map(quips._Safe(tool="foobar", cmd="foobar")) for s in q["exit"]["127"]}
    assert quips.pick_quip("foobar", 127) in expected


def test_sudo_is_stripped_for_rules(monkeypatch):
    always(monkeypatch, 0.99)
    q = quips.load_quips()
    pool = next(r["quips"] for r in q["rule"] if "apt" in r["match"])
    assert quips.pick_quip("sudo apt update") in pool


def test_repeat_detection(monkeypatch):
    always(monkeypatch, 0.0)
    q = quips.load_quips()
    expected = {s.format_map(quips._Safe(cmd="make", tool="make", n=3)) for s in q["repeat"]["quips"]}
    assert quips.pick_quip("make", 0, repeat=3) in expected


# ── Quote engine ──

def test_pentakill_on_5th_command(monkeypatch):
    monkeypatch.setenv("MEMETERM_TOPICS", "lol")
    line = quotes.pick_quote("ls", 0, 5, counts_only=True)
    assert line and "PENTAKILL" in line.text


def test_no_announcer_on_4th_command():
    assert quotes.pick_quote("ls", 0, 4, counts_only=True) is None


def test_match_targets_command(monkeypatch):
    always(monkeypatch, 0.0)
    monkeypatch.setenv("MEMETERM_TOPICS", "games")
    for _ in range(30):
        text = quotes.pick_quote("git rebase -i main").text
        assert "rebase" in text or "barrel roll" in text


def test_on_fail_entry_only_fires_on_failure(monkeypatch):
    always(monkeypatch, 0.0)
    monkeypatch.setenv("MEMETERM_TOPICS", "games")
    for _ in range(30):
        assert "PYTHO" not in quotes.pick_quote("python app.py", 0).text
    assert "PYTHOOOON" in quotes.pick_quote("python app.py", 1).text


def test_topic_groups(monkeypatch):
    monkeypatch.setenv("MEMETERM_TOPICS", "sports")
    assert quotes._topics() == {"cricket", "football", "basketball", "f1", "chess"}


def test_credits():
    assert "apocryphal" in quotes._credit({"kind": "quote", "by": "X", "status": "apocryphal"})
    assert "legend" in quotes._credit({"kind": "fact", "status": "myth"})
    assert "apologies" in quotes._credit({"kind": "riff", "nod": "Portal"})


def test_user_pack_is_loaded(monkeypatch, tmp_path):
    always(monkeypatch, 0.0)
    (tmp_path / "packs").mkdir()
    (tmp_path / "packs" / "mine.toml").write_text(
        "[[riff]]\ntext = \"HELLO TEST\"\nnod = \"tests\"\nmatch = 'zzzz'\n")
    assert quotes.pick_quote("zzzz").text == "HELLO TEST"


def test_broken_user_pack_is_ignored(tmp_path):
    (tmp_path / "packs").mkdir()
    (tmp_path / "packs" / "bad.toml").write_text("this is [not toml")
    assert quotes.pick_quote("ls") is not None


# ── Images ──

def test_halfblock_render():
    buf = io.StringIO()
    image.render(sprites.to_image(sprites.BUILTIN["cat"]), "halfblock", buf, pixel_art=True)
    out = buf.getvalue()
    assert ("▀" in out or "▄" in out) and out.endswith("\x1b[0m\n")


def test_kitty_escape():
    buf = io.StringIO()
    image.render(Image.new("RGBA", (40, 20), (255, 0, 0, 255)), "kitty", buf)
    out = buf.getvalue()
    assert out.startswith("\x1b_Ga=T,f=100") and "q=2" in out


def test_iterm_escape():
    buf = io.StringIO()
    image.render(Image.new("RGBA", (40, 20), "red"), "iterm", buf)
    assert buf.getvalue().startswith("\x1b]1337;File=inline=1")


def test_forced_protocol(monkeypatch):
    monkeypatch.setenv("MEMETERM_GRAPHICS", "halfblock")
    assert image.detect_protocol() == "halfblock"
    monkeypatch.setenv("MEMETERM_GRAPHICS", "ascii")
    assert image.detect_protocol() == "none"


def test_caption_keeps_size():
    out = image.add_caption(Image.new("RGBA", (400, 300), "blue"), "it works on my machine")
    assert out.size == (400, 300)


def test_sprite_sheet_skips_empty_tiles():
    sheet = Image.new("RGBA", (17, 8), (0, 0, 0, 0))
    sheet.paste((255, 0, 0, 255), (0, 0, 8, 8))
    assert len(sprites._slice(sheet, 8, 8, spacing=1)) == 1


def test_builtin_sprite_when_no_assets():
    img = sprites.random_sprite()
    assert img.mode == "RGBA" and img.width > 0


# ── CLI ──

def test_show_ascii_end_to_end(monkeypatch, capsys):
    monkeypatch.setenv("MEMETERM_GRAPHICS", "ascii")
    assert cli.cmd_show("git push --force", 1, 5, 1) == 0  # not main(): errors surface
    assert "memeterm" in capsys.readouterr().err


def test_off_switch(monkeypatch, capsys):
    monkeypatch.setenv("MEMETERM_OFF", "1")
    cli.cmd_show("ls", 0, 5, 1)
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("shell", ["bash", "zsh", "fish"])
def test_init_prints_hook(shell, capsys):
    assert cli.main(["init", shell]) == 0
    assert "memeterm show" in capsys.readouterr().out


def test_init_rejects_unknown_shell():
    assert cli.main(["init", "tcsh"]) == 1


# ── Real shell integration ──

@pytest.mark.skipif(not shutil.which("bash"), reason="bash not installed")
def test_bash_hook_fires_every_5th(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls.log"
    stub = bindir / "memeterm"  # fake memeterm that just logs its arguments
    stub.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\n')
    stub.chmod(0o755)

    rc = tmp_path / "rc"
    rc.write_text((resources.files("memeterm") / "shells" / "memeterm.bash").read_text())
    script = "\n".join(f"true {i}" for i in range(1, 11)) + "\nexit\n"
    env = {"PATH": f"{bindir}:/usr/bin:/bin", "HOME": str(tmp_path),
           "HISTFILE": str(tmp_path / "hist"), "TERM": "dumb"}
    subprocess.run(["bash", "--rcfile", str(rc), "-i"], input=script, text=True,
                   env=env, capture_output=True, timeout=15)

    calls = log.read_text().splitlines()
    assert len(calls) == 2, calls
    assert "--cmd true 5" in calls[0] and "--count 5" in calls[0]
    assert "--cmd true 10" in calls[1] and "--count 10" in calls[1]
