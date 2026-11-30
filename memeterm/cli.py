import argparse
import os
import random
import sys
from importlib import resources
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.text import Text

from . import __version__
from .quips import CONFIG_DIR, pick_quip
from .quotes import pick_quote

SHELLS = {"bash", "zsh", "fish"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def load_ascii() -> list:
    d = resources.files("memeterm") / "memes"
    return [p.read_text(encoding="utf-8").rstrip("\n")
            for p in d.iterdir() if p.name.endswith(".txt")]


def user_images() -> list:
    d = Path(os.environ.get("MEMETERM_MEMES_DIR", CONFIG_DIR / "memes")).expanduser()
    return [p for p in d.iterdir() if p.suffix.lower() in IMAGE_EXTS] if d.is_dir() else []


def print_credit(console: Console, credit, note):
    if credit:
        console.print(Text(credit, style="dim"))
    if note:
        console.print(Text(note, style="dim italic"))


def show_image(console: Console, quip: str, credit=None, note="") -> bool:
    from PIL import Image

    from . import image, sprites  # lazy: the ASCII path stays fast

    proto = image.detect_protocol()
    if proto == "none":
        return False

    files = user_images()
    if files:
        img = Image.open(random.choice(files)).convert("RGBA")
        pixel_art = max(img.size) <= 64
    else:
        img = sprites.random_sprite()
        pixel_art = True

    captioned = (not pixel_art and proto != "halfblock" and len(quip) <= 90
                 and os.environ.get("MEMETERM_CAPTION", "1") != "0")
    if captioned:
        img = image.add_caption(img, quip)

    image.render(img, proto, sys.stderr, pixel_art=pixel_art)
    if not captioned:
        console.print(Text(quip, style="italic cyan"))
    print_credit(console, credit, note)
    return True


def cmd_show(cmd: str, status: int, count: int, repeat: int) -> int:
    if os.environ.get("MEMETERM_OFF"):
        return 0
    console = Console(stderr=True)

    quip, credit, note = pick_quip(cmd, status, count, repeat), None, ""

    line = pick_quote(cmd, status, count, counts_only=True)  # announcer moments always fire
    chance = float(os.environ.get("MEMETERM_QUOTE_CHANCE", "0.35"))
    if not line and random.random() < chance:
        line = pick_quote(cmd, status, count)
    if line:
        quip, credit, note = line.text, line.credit, line.note

    try:
        if show_image(console, quip, credit, note):
            return 0
    except Exception:
        if os.environ.get("MEMETERM_DEBUG"):
            raise

    body = Text(random.choice(load_ascii()), style="bold yellow")
    body.append("\n\n")
    body.append(quip, style="italic cyan")
    if credit:
        body.append(f"\n{credit}", style="dim")
    if note:
        body.append(f"\n{note}", style="dim italic")
    console.print(Panel(body, title="[magenta]memeterm[/]", expand=False,
                        subtitle=f"[dim]$ {escape(cmd[:40])}[/]" if cmd else None))
    return 0


def cmd_init(shell: str) -> int:
    if shell not in SHELLS:
        print(f"memeterm: unsupported shell '{shell}' (try: {', '.join(sorted(SHELLS))})",
              file=sys.stderr)
        return 1
    script = resources.files("memeterm") / "shells" / f"memeterm.{shell}"
    print(script.read_text(encoding="utf-8"))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="memeterm",
                                     description="A meme and a witty remark every 5th command.")
    parser.add_argument("--version", action="version", version=f"memeterm {__version__}")
    sub = parser.add_subparsers(dest="action", required=True)

    p_init = sub.add_parser("init", help="print shell integration code")
    p_init.add_argument("shell", help="bash, zsh or fish")

    p_show = sub.add_parser("show", help="show a meme (called by the shell hook)")
    p_show.add_argument("--cmd", default="")
    p_show.add_argument("--status", type=int, default=0)
    p_show.add_argument("--count", type=int, default=0)
    p_show.add_argument("--repeat", type=int, default=1)

    args = parser.parse_args(argv)
    try:
        if args.action == "init":
            return cmd_init(args.shell)
        return cmd_show(args.cmd, args.status, args.count, args.repeat)
    except Exception:
        if os.environ.get("MEMETERM_DEBUG"):
            raise
        return 0  # never break the user's shell


if __name__ == "__main__":
    sys.exit(main())
