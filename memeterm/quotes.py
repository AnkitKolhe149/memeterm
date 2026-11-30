from __future__ import annotations

import os
import random
import re
from dataclasses import dataclass
from importlib import resources

from .quips import CONFIG_DIR, SUDO_PREFIX, _Safe, tomllib

STATUS_SUFFIX = {
    "attributed": " (attributed)",
    "apocryphal": " (apocryphal: probably never said it)",
}
TARGET_KEYS = ("match", "exit", "count", "on_fail")
GROUPS = {
    "sports": {"cricket", "football", "basketball", "f1", "chess"},
    "gaming": {"games", "lol", "valorant"},
    "esports": {"lol", "valorant"},
}


@dataclass
class Line:
    text: str
    credit: str
    note: str = ""


def _as_list(v):
    return v if isinstance(v, list) else [v]


def _pack_files():
    files = []
    pkg = resources.files("memeterm") / "packs"
    if pkg.is_dir():
        files += [f for f in pkg.iterdir() if f.name.endswith(".toml")]
    user_dir = CONFIG_DIR / "packs"
    if user_dir.is_dir():
        files += sorted(user_dir.glob("*.toml"))
    files.append(CONFIG_DIR / "quotes.toml")  # single-file override also works
    return files


def _load() -> list[dict]:
    entries = []
    for f in _pack_files():
        pack = f.name[:-5]  # strip ".toml"
        try:
            data = tomllib.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for kind in ("quote", "riff", "fact"):
            for e in data.get(kind, []):
                if "text" in e:
                    entries.append({"tags": [pack], **e, "kind": kind})
    return entries


def _topics() -> set[str]:
    raw = {t.strip().lower()
           for t in os.environ.get("MEMETERM_TOPICS", "").split(",") if t.strip()}
    out = set()
    for t in raw:
        out |= GROUPS.get(t, {t})
    return out


def _relevant(e: dict, cmd: str, bare: str, status: int, count: int) -> bool:
    if e.get("on_fail") and status in (0, 130):
        return False
    hit = False
    if "count" in e:
        hit |= count in _as_list(e["count"])
    if "exit" in e:
        hit |= status in _as_list(e["exit"])
    if "match" in e:
        try:
            pat = re.compile(e["match"])
        except re.error:
            return hit
        hit |= bool(pat.search(cmd) or pat.search(bare))
    return hit


def _credit(e: dict) -> str:
    kind = e["kind"]
    if kind == "quote":
        c = f"— {e.get('by', 'Unknown')}"
        if e.get("year"):
            c += f", {e['year']}"
        return c + STATUS_SUFFIX.get(e.get("status", "verified"), "")
    if kind == "riff":
        return f"— with apologies to {e.get('nod', 'the classics')}"
    if e.get("status") == "myth":
        return "— popular legend (almost certainly untrue)"
    return "— true story" + (f", {e['year']}" if e.get("year") else "")


def pick_quote(cmd: str, status: int = 0, count: int = 0,
               counts_only: bool = False) -> Line | None:
    entries = _load()
    topics = _topics()
    if topics:
        entries = [e for e in entries if topics & set(e.get("tags", []))]

    bare = SUDO_PREFIX.sub("", cmd).strip()

    if counts_only:
        pool = [e for e in entries if "count" in e and count in _as_list(e["count"])]
    else:
        failed = status not in (0, 130)
        targeted = [e for e in entries
                    if any(k in e for k in ("match", "exit", "count"))
                    and _relevant(e, cmd, bare, status, count)]
        on_fail = [e for e in entries if e.get("on_fail")
                   and not any(k in e for k in ("match", "exit", "count"))] if failed else []
        general = [e for e in entries if not any(k in e for k in TARGET_KEYS)]

        if targeted and random.random() < 0.85:
            pool = targeted
        elif on_fail:
            pool = on_fail
        else:
            pool = general

    if not pool:
        return None
    e = random.choice(pool)
    ctx = _Safe(
        cmd=cmd[:30],
        tool=(bare.split() or ["?"])[0],
        user=os.environ.get("USER") or os.environ.get("USERNAME") or "Dave",
        count=count,
    )
    return Line(e["text"].format_map(ctx), _credit(e), e.get("note", ""))
