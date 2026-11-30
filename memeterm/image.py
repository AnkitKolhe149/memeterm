"""Render images in the terminal using the best protocol available."""
import base64
import io
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap

from PIL import Image, ImageDraw, ImageFont

MAX_COLS = int(os.environ.get("MEMETERM_MAX_COLS", 40))
MAX_ROWS = int(os.environ.get("MEMETERM_MAX_ROWS", 18))


def detect_protocol() -> str:
    forced = os.environ.get("MEMETERM_GRAPHICS", "auto").lower()
    if forced in {"kitty", "iterm", "chafa", "halfblock"}:
        return forced
    if forced in {"ascii", "none", "off"} or not sys.stderr.isatty():
        return "none"

    env = os.environ
    term, prog = env.get("TERM", ""), env.get("TERM_PROGRAM", "")
    in_mux = "TMUX" in env or term.startswith(("screen", "tmux"))

    if not in_mux:  # pixel protocols need extra passthrough setup in tmux/screen
        if "KITTY_WINDOW_ID" in env or term == "xterm-kitty" or prog == "ghostty":
            return "kitty"
        if prog in {"iTerm.app", "WezTerm"}:
            return "iterm"
    if shutil.which("chafa"):
        return "chafa"
    if env.get("COLORTERM") in {"truecolor", "24bit"} or "WT_SESSION" in env:
        return "halfblock"
    return "none"


def _fit(img: Image.Image):
    """Size in terminal cells. A cell is roughly 1:2 (width:height)."""
    term_cols = shutil.get_terminal_size((80, 24)).columns
    cols = min(MAX_COLS, term_cols - 2)
    rows = cols * img.height / img.width / 2
    if rows > MAX_ROWS:
        cols = int(MAX_ROWS * 2 * img.width / img.height)
        rows = MAX_ROWS
    return max(cols, 4), max(round(rows), 1)


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _kitty(img, cols, rows, out):
    data = base64.standard_b64encode(_png(img)).decode()
    chunks = [data[i:i + 4096] for i in range(0, len(data), 4096)]
    for i, chunk in enumerate(chunks):
        more = 1 if i < len(chunks) - 1 else 0
        # q=2 stops the terminal from replying into the user's input line
        ctrl = f"a=T,f=100,c={cols},q=2,m={more}" if i == 0 else f"m={more}"
        out.write(f"\x1b_G{ctrl};{chunk}\x1b\\")
    out.write("\n")


def _iterm(img, cols, rows, out):
    raw = _png(img)
    b64 = base64.b64encode(raw).decode()
    out.write(f"\x1b]1337;File=inline=1;size={len(raw)};width={cols};"
              f"preserveAspectRatio=1:{b64}\x07\n")


def _chafa(img, cols, rows, out):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(_png(img))
        path = f.name
    try:
        out.flush()
        subprocess.run(["chafa", f"--size={cols}x{rows}", path],
                       stdout=out, timeout=3, check=False)
    finally:
        os.unlink(path)


def _halfblock(img, cols, rows, out, pixel_art):
    """Each cell = 2 vertical pixels: '▀' with fg = top pixel, bg = bottom pixel."""
    if pixel_art:  # integer scaling keeps pixel art crisp
        scale = max(1, min(cols // img.width, (MAX_ROWS * 2) // img.height))
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    else:
        img = img.resize((cols, rows * 2), Image.LANCZOS)

    px, w, h = img.load(), img.width, img.height
    lines = []
    for y in range(0, h, 2):
        row = []
        for x in range(w):
            r1, g1, b1, a1 = px[x, y]
            r2, g2, b2, a2 = px[x, y + 1] if y + 1 < h else (0, 0, 0, 0)
            top, bot = a1 > 127, a2 > 127
            if top and bot:
                row.append(f"\x1b[38;2;{r1};{g1};{b1};48;2;{r2};{g2};{b2}m▀")
            elif top:
                row.append(f"\x1b[49;38;2;{r1};{g1};{b1}m▀")
            elif bot:
                row.append(f"\x1b[49;38;2;{r2};{g2};{b2}m▄")
            else:
                row.append("\x1b[0m ")
        lines.append("".join(row) + "\x1b[0m")
    out.write("\n".join(lines) + "\n")


def add_caption(img: Image.Image, text: str) -> Image.Image:
    """Classic meme bottom text: white, uppercase, black outline."""
    img = img.convert("RGBA").copy()
    img.thumbnail((800, 800))
    W, H = img.size
    size = max(16, W // 14)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        font = ImageFont.load_default(size=size)

    draw = ImageDraw.Draw(img)
    lines = textwrap.wrap(text.upper(), max(10, int(W / (size * 0.6))))
    y = H - len(lines) * (size + 6) - size // 2
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(((W - w) / 2, y), line, font=font, fill="white",
                  stroke_width=max(2, size // 12), stroke_fill="black")
        y += size + 6
    return img


def render(img: Image.Image, proto: str, out=sys.stderr, pixel_art=False):
    img = img.convert("RGBA")
    cols, rows = _fit(img)
    if proto == "halfblock":
        _halfblock(img, cols, rows, out, pixel_art)
    else:
        if pixel_art:  # upscale so the terminal doesn't blur tiny sprites
            s = max(1, 256 // img.width)
            img = img.resize((img.width * s, img.height * s), Image.NEAREST)
        img.thumbnail((800, 800))
        {"kitty": _kitty, "iterm": _iterm, "chafa": _chafa}[proto](img, cols, rows, out)
    out.flush()
