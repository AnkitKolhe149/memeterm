import random
from importlib import resources
from pathlib import Path

from PIL import Image

from .quips import CONFIG_DIR, tomllib

PALETTE = {
    "K": (25, 25, 35), "O": (240, 150, 60), "W": (250, 250, 250),
    "P": (240, 120, 150), "R": (220, 50, 50), "B": (70, 130, 230),
}

# Original hand-drawn fallback sprites, so it works with no assets at all
BUILTIN = {
    "cat": """
.K........K.
KOK......KOK
KOOK....KOOK
KOOOKKKKOOOK
KOOOOOOOOOOK
KOWKOOOOWKOK
KOKKOOOOKKOK
KOOOOPPOOOOK
.KOOOOOOOOK.
..KKKKKKKK..
""",
    "bug": """
..K......K..
...K....K...
....KKKK....
...KRRRRK...
..KRRKKRRK..
.KKRRKKRRKK.
..KRRKKRRK..
.KKRRKKRRKK.
..KRRRRRRK..
...KKKKKK...
""",
    "coffee": """
....W..W....
...W..W.....
....W..W....
.KKKKKKKKK..
.KBBBBBBBKKK
.KBBBBBBBK.K
.KBBBBBBBK.K
.KBBBBBBBKKK
..KBBBBBK...
...KKKKK....
""",
}


def to_image(art: str) -> Image.Image:
    rows = art.strip("\n").splitlines()
    img = Image.new("RGBA", (max(map(len, rows)), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in PALETTE:
                img.putpixel((x, y), PALETTE[ch] + (255,))
    return img


def _slice(sheet: Image.Image, tw: int, th: int, spacing: int = 0, margin: int = 0):
    tiles = []
    for y in range(margin, sheet.height - th + 1, th + spacing):
        for x in range(margin, sheet.width - tw + 1, tw + spacing):
            tile = sheet.crop((x, y, x + tw, y + th))
            if tile.getchannel("A").getbbox():  # skip empty tiles
                tiles.append(tile)
    return tiles


def _load_dir(d: Path) -> list:
    if not d.is_dir():
        return []
    found, sheet_files = [], set()

    cfg = d / "sheets.toml"
    if cfg.is_file():
        try:
            sheets = tomllib.loads(cfg.read_text(encoding="utf-8")).get("sheet", [])
        except ValueError:
            sheets = []
        for s in sheets:
            path = d / s.get("file", "")
            if not path.is_file():
                continue
            sheet_files.add(path.name)
            sheet = Image.open(path).convert("RGBA")
            tw = s.get("tile_w", s.get("tile", 16))
            th = s.get("tile_h", s.get("tile", 16))
            found += _slice(sheet, tw, th, s.get("spacing", 0), s.get("margin", 0))

    for p in d.glob("*.png"):
        if p.name not in sheet_files:
            found.append(Image.open(p).convert("RGBA"))
    return found


def random_sprite() -> Image.Image:
    pool = _load_dir(Path(str(resources.files("memeterm") / "sprite_assets")))
    pool += _load_dir(CONFIG_DIR / "sprites")
    if not pool:
        return to_image(random.choice(list(BUILTIN.values())))
    return random.choice(pool)
