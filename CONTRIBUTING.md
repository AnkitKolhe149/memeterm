# Contributing to memeterm

Thanks for helping make terminals funnier.

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/memeterm
cd memeterm
pip install -e ".[dev]"
pytest -v
```

## Easiest contributions

### 1. Add a command remark (`memeterm/quips.toml`)

```toml
[[rule]]
match = '^\s*htop\b'          # Python regex, single-quoted
quips = ["Watching processes like a nature documentary."]
```

Rules are checked top to bottom, and the first match wins, so put specific
patterns before general ones.

### 2. Add to a quote pack (`memeterm/packs/*.toml`)

Three kinds of entry:

| Kind | Use for | Required fields |
|---|---|---|
| `[[quote]]` | Something a real person said | `text`, `by`, `status` |
| `[[riff]]` | A twist on a famous movie or game line | `text`, `nod` |
| `[[fact]]` | A true (or famously untrue) story | `text` |

Optional targeting fields:

| Field | Meaning |
|---|---|
| `match` | Regex on the command (e.g. `'git\s+push'`) |
| `exit` | Exit code(s), e.g. `[127]` |
| `count` | Session command count(s), e.g. `[5]` for announcer moments |
| `on_fail` | `true` = only when the command failed |
| `year`, `note`, `tags` | Extra context. Tags default to the pack's filename. |

Placeholders: `{cmd}`, `{tool}`, `{user}`, `{count}`.

Test your entry:

```bash
MEMETERM_QUOTE_CHANCE=1 MEMETERM_TOPICS=f1 memeterm show --cmd "git push --force" --status 1
```

## Content rules

1. **Real quotes need a source.** Link an interview, paper, broadcast clip or
   a page like Quote Investigator in your PR.
2. **Be honest about `status`.** `verified` = solid source. `attributed` =
   widely credited, shaky source. `apocryphal` = probably never said.
   Misattributed quotes are welcome. Marking them is half the joke.
3. **Movies and games: write riffs, don't copy.** Twist the line to fit a
   command and credit it with `nod`. Don't paste script dialogue or voice lines.
4. **Keep it short.** Ideally under 25 words.
5. **Punch up.** Laugh at failed predictions, famous bugs, market bubbles and
   ourselves. Never at people's identity or groups.

## Adding art

- Only add images you made yourself, or that are CC0 or another license that
  allows redistribution (CC-BY is fine with credit).
- Add a row to `memeterm/sprite_assets/LICENSES.md` with the source link.
- **Not allowed:** ripped game sprites, famous meme photos, characters or logos
  owned by someone else. Users can add those to their own local folder; they
  just can't live in this repo.

## Pull request checklist

- [ ] `pytest` passes (it validates every pack automatically)
- [ ] New quotes include a source link in the PR description
- [ ] New art has a row in `LICENSES.md`
