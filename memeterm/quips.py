import os
import random
import re
import sys
from datetime import datetime
from importlib import resources
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "memeterm"
SUDO_PREFIX = re.compile(r"^\s*sudo\s+(-\S+\s+)*")


def _merge(base: dict, extra: dict) -> dict:
    for key, val in extra.items():
        if key in ("rule", "typo"):
            base[key] = val + base.get(key, [])  # user rules win
        elif isinstance(val, list):
            base[key] = base.get(key, []) + val
        elif isinstance(val, dict):
            base[key] = _merge(base.get(key, {}), val)
        else:
            base[key] = val
    return base


def load_quips() -> dict:
    data = tomllib.loads((resources.files("memeterm") / "quips.toml").read_text(encoding="utf-8"))
    user_file = CONFIG_DIR / "quips.toml"
    if user_file.is_file():
        try:
            data = _merge(data, tomllib.loads(user_file.read_text(encoding="utf-8")))
        except ValueError:
            pass  # broken user file: ignore it rather than break
    return data


class _Safe(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _match(rules: list, cmd: str):
    bare = SUDO_PREFIX.sub("", cmd)  # "sudo apt update" should match the apt rule
    for rule in rules:
        try:
            pat = re.compile(rule["match"])
        except (re.error, KeyError):
            continue
        if pat.search(cmd) or pat.search(bare):
            return rule.get("quips")
    return None


def _time_slot(now: datetime):
    h, wd = now.hour, now.weekday()
    if h < 5:
        return "late_night"
    if h < 8:
        return "early_morning"
    if wd == 4 and h >= 16:
        return "friday_evening"
    if wd >= 5:
        return "weekend"
    if h == 13:
        return "lunch"
    return None


def pick_quip(cmd: str, status: int = 0, count: int = 0, repeat: int = 1) -> str:
    q = load_quips()
    now = datetime.now()
    bare = SUDO_PREFIX.sub("", cmd).strip()
    ctx = _Safe(
        cmd=cmd if len(cmd) <= 30 else cmd[:27] + "...",
        tool=(bare.split() or ["?"])[0],
        n=repeat, count=count, time=now.strftime("%H:%M"),
    )

    def pick(pool):
        return random.choice(pool).format_map(ctx)

    failed = status not in (0, 130)

    pool = q.get("milestone", {}).get(str(count))
    if pool:
        return pick(pool)
    pool = _match(q.get("typo", []), cmd)
    if pool:
        return pick(pool)
    pool = q.get("exit", {}).get(str(status))
    if pool:
        return pick(pool)

    rep = q.get("repeat", {})
    if repeat >= rep.get("min", 3) and rep.get("quips") and random.random() < 0.7:
        return pick(rep["quips"])

    rule_pool = _match(q.get("rule", []), cmd)
    if failed and (not rule_pool or random.random() < 0.5):
        return pick(q["failure"])
    if rule_pool:
        return pick(rule_pool)

    slot = _time_slot(now)
    if slot and random.random() < 0.35 and q.get("time", {}).get(slot):
        return pick(q["time"][slot])
    return pick(q["generic"])
