# memeterm

[![tests](https://github.com/AnkitKolhe149/memeterm/actions/workflows/test.yml/badge.svg)](https://github.com/AnkitKolhe149/memeterm/actions/workflows/test.yml)

> A lightweight, Python-powered shell plugin that shows a meme and a witty
> remark every fifth command.

![Illustration of memeterm running in a terminal, showing a command, pixel-art cat, and witty remark](docs/assets/memeterm-terminal.svg)

memeterm observes commands in **Bash, Zsh, and Fish**, then launches its Python
CLI every configured number of commands (five by default). It selects a
command-aware quip, quote, riff, or fact and renders it as terminal art. For
example, it can respond to `rm -rf`, celebrate a fifth command, or show a quote
when a command fails.

## Project at a glance

| | |
|---|---|
| Purpose | Context-aware memes and remarks in the terminal |
| Language | Python 3.9+ |
| Shell integrations | Bash, Zsh, Fish |
| Rendering | Kitty, iTerm2-compatible terminals, Chafa, Unicode half-blocks, ASCII |
| Configuration | Environment variables and TOML files |
| Runtime dependencies | Rich, Pillow; Tomli on Python versions below 3.11 |
| Optional renderer | Chafa, for additional terminal graphics protocols |
| License | MIT code; bundled art licenses are listed in [`memeterm/sprite_assets/LICENSES.md`](memeterm/sprite_assets/LICENSES.md) |

## Tech stack

| Layer | Technology | Role |
|---|---|---|
| Shell hooks | Bash, Zsh, Fish | Track command count, command text, repeat count, and exit status |
| CLI and selection | Python 3.9+ | Choose context-aware remarks and quote-pack entries |
| Terminal output | Rich | Format text and the ASCII fallback |
| Image handling | Pillow | Load sprites, add captions, and render image output |
| Content and user configuration | TOML | Define built-in and custom quips, quote packs, and sprite sheets |
| Optional graphics conversion | Chafa | Render graphics in terminals without a supported native image protocol |
| Tests | pytest | Validate project behavior and quote packs |

## Architecture

The shell hook counts commands without starting Python for each one. At the
configured interval, it passes the command, exit status, and session counters
to the CLI. The CLI selects content and renders an image when supported, or a
text fallback otherwise.

```mermaid
flowchart LR
    A["Bash / Zsh / Fish"] -->|"Each prompt: track command and status"| B{"Due to show?"}
    B -->|No| A
    B -->|Yes| C["memeterm CLI"]
    C --> D["Quip rules<br/>memeterm/quips.toml + user TOML"]
    C --> E["Quotes, riffs, and facts<br/>memeterm/packs/*.toml + user packs"]
    D --> F["Choose remark"]
    E --> F
    F --> G{"Image rendering available?"}
    G -->|Yes| H["Sprites or user image<br/>Pillow + terminal protocol / Chafa"]
    G -->|No| I["Rich text + ASCII fallback"]
    H --> J["Terminal output"]
    I --> J
```

### Content and configuration

- Built-in command rules and quips: [`memeterm/quips.toml`](memeterm/quips.toml)
- Built-in quote, riff, and fact packs: [`memeterm/packs/`](memeterm/packs/)
- Shell integrations: [`memeterm/shells/`](memeterm/shells/)
- CLI and content selection: [`memeterm/cli.py`](memeterm/cli.py), [`memeterm/quips.py`](memeterm/quips.py), and [`memeterm/quotes.py`](memeterm/quotes.py)
- Image and sprite rendering: [`memeterm/image.py`](memeterm/image.py) and [`memeterm/sprites.py`](memeterm/sprites.py)
- Dependencies, supported Python version, and CLI entry point: [`pyproject.toml`](pyproject.toml)

## Features

- **Real pixel images** in Kitty, Ghostty, iTerm2 and WezTerm; sixel and more
  via [chafa](https://hpjansson.org/chafa/); a Unicode half-block fallback;
  plain ASCII everywhere else.
- **Context-aware remarks** for git, docker, kubectl, npm, pip, vim, sudo,
  `rm -rf` and 50+ other commands.
- **Exit-code humour**: 127 (command not found), 137 (OOM-killed), 139 (segfault)...
- **Typo detection**: `gti`, `sl`, `pyhton`, `claer`...
- **Quote packs**: tech and finance irony, movie riffs, classic video games,
  League of Legends, Valorant, chess, cricket, football, basketball and F1.
- **Honest quotes**: every real quote is tagged *verified*, *attributed* or
  *apocryphal*.
- **Zero lag**: commands are counted inside your shell. Python only runs when
  a meme is due.
- **Never breaks your shell**: if anything goes wrong, memeterm stays silent.

## Install

Requires Python 3.9+.

```bash
pipx install git+https://github.com/AnkitKolhe149/memeterm
```

Then add one line to your shell config:

| Shell | File | Line |
|---|---|---|
| bash | `~/.bashrc` | `eval "$(memeterm init bash)"` |
| zsh | `~/.zshrc` | `eval "$(memeterm init zsh)"` |
| fish | `~/.config/fish/config.fish` | `memeterm init fish \| source` |

Open a new terminal and run five commands.

For the best image support in more terminals, also install `chafa`
(`sudo pacman -S chafa`, `brew install chafa` or `sudo apt install chafa`).

> **bash users:** set `HISTCONTROL=ignorespace` rather than `ignoredups`,
> otherwise repeated commands can't be detected.

## Try it without installing the hook

```bash
memeterm show --cmd "git push --force" --count 5
MEMETERM_QUOTE_CHANCE=1 MEMETERM_TOPICS=f1 memeterm show --cmd "sudo rm -rf build"
MEMETERM_GRAPHICS=halfblock memeterm show --cmd "vim notes.txt"
```

## Configuration

All settings are environment variables.

| Variable | Default | What it does |
|---|---|---|
| `MEMETERM_EVERY` | `5` | Show a meme every N commands |
| `MEMETERM_OFF` | unset | Set to `1` to mute |
| `MEMETERM_GRAPHICS` | `auto` | `kitty`, `iterm`, `chafa`, `halfblock` or `ascii` |
| `MEMETERM_TOPICS` | all | e.g. `sports`, `gaming`, `esports`, `f1,cricket,tech` |
| `MEMETERM_QUOTE_CHANCE` | `0.35` | How often a quote, riff or fact replaces a quip (0 to 1) |
| `MEMETERM_MEMES_DIR` | `~/.config/memeterm/memes` | Folder of your own meme images |
| `MEMETERM_CAPTION` | `1` | Set to `0` to show the remark below images instead of on them |
| `MEMETERM_MAX_COLS` / `MEMETERM_MAX_ROWS` | `40` / `18` | Image size limits in cells |
| `MEMETERM_DEBUG` | unset | Set to `1` to show errors instead of failing silently |

Topic groups: `sports` = cricket, football, basketball, f1, chess.
`gaming` = games, lol, valorant. `esports` = lol, valorant.

## Make it yours

Everything lives in `~/.config/memeterm/` (or `$XDG_CONFIG_HOME/memeterm/`):

| Path | Purpose |
|---|---|
| `memes/*.png` | Your own meme images. The remark is drawn on as bottom text. |
| `sprites/*.png` + `sheets.toml` | Pixel-art sprites and sprite sheets |
| `quips.toml` | Extra command rules and remarks (checked before the built-ins) |
| `packs/*.toml` | Your own quote packs |

A minimal personal pack, `~/.config/memeterm/packs/mine.toml`:

```toml
[[riff]]
text = "Deploying on a Friday? Bold."
nod = "every on-call engineer"
match = 'deploy'
```

## Contributing

Contributions are very welcome. The easiest first PR is adding a quip or a
quote. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Code: MIT. Bundled art: see
[`memeterm/sprite_assets/LICENSES.md`](memeterm/sprite_assets/LICENSES.md).
Quotes are short, attributed excerpts. Movie and game references are original
riffs that credit their source.
