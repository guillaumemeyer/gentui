# GenTUI

Render data, diagrams and summaries as plain terminal text in coding agents. GenTUI is a plugin and skill for Grok Build, Claude Code and OpenAI Codex.

It turns compact JSON blocks into Unicode or ASCII text:

- charts
- tables
- timelines
- link cards
- flow diagrams
- progress bars, rings and gauges
- summary tiles
- source lists
- Mermaid diagrams through bundled termaid
- text notes

Every run is static and deterministic. GenTUI makes no network calls. It needs Python 3.10 or later and no pip packages.

## Demo

![GenTUI in a Grok Build session](demo/gentui-demo.gif)

One prompt builds a release dashboard inside a Grok Build session. The tapes and recording script are in `demo/`.

## Install

### Grok Build

```bash
grok plugin install guillaumemeyer/gentui#plugins/gentui --trust
```

Or add the marketplace and install by name:

```bash
grok plugin marketplace add guillaumemeyer/gentui
grok plugin install gentui
```

### Claude Code

In Claude Code:

```text
/plugin marketplace add guillaumemeyer/gentui
/plugin install gentui@gentui
```

Or from a shell:

```bash
claude plugin marketplace add guillaumemeyer/gentui
claude plugin install gentui@gentui
```

### OpenAI Codex

```bash
codex plugin marketplace add guillaumemeyer/gentui
codex plugin add gentui
```

### Standalone skill

The skill folder is self-contained, including its scripts and bundled termaid.

```bash
git clone https://github.com/guillaumemeyer/gentui /tmp/gentui
ln -s /tmp/gentui/plugins/gentui/skills/gentui ~/.agents/skills/gentui   # Grok Build
ln -s /tmp/gentui/plugins/gentui/skills/gentui ~/.claude/skills/gentui   # Claude Code
ln -s /tmp/gentui/plugins/gentui/skills/gentui ~/.codex/skills/gentui    # Codex
```

## Use

Ask the agent for a chart, table or diagram. The skill builds JSON, runs the renderer and shows the text in a fenced block.

You can also run the renderer directly:

```bash
python3 plugins/gentui/skills/gentui/scripts/gentui.py render examples/tour.json --width 80
python3 plugins/gentui/skills/gentui/scripts/gentui.py render examples/tour.json --width 60 --ascii
python3 plugins/gentui/skills/gentui/scripts/gentui.py mermaid examples/flow.mmd --width 80
```

The CLI accepts a file or `-` for stdin.

```text
gentui.py render <file|-> [--width N] [--ascii] [--no-emoji] [--copy]
gentui.py mermaid <file|-> [--width N] [--ascii] [--copy]
```

- `--width N` sets the width in cells. Without it, GenTUI reads `COLUMNS`, the terminal size or 80.
- `--ascii` uses ASCII borders and arrows.
- Emoji accents are on by default for data markers: `🟢`/`🔴`/`⚪` tones, `🟩`/`⬜` fills, `🟥` negative bars, colored chart legends and table trend markers. Headings and borders stay plain box-drawing. Pass `--no-emoji` to get plain text, or `--ascii` to keep output ASCII. `--emoji` is still accepted. Mermaid output stays plain.
- `--copy` also copies the rendered output to the clipboard through `wl-copy`, `xclip`, `xsel`, `pbcopy` or `clip`.

## Blocks

```json
{
  "title": "Weekly signups",
  "blocks": [
    {"type": "chart", "kind": "bar", "labels": ["Mon", "Tue", "Wed"], "values": [12, 18, 15]},
    {"type": "progress", "label": "Target", "value": 72},
    {"type": "text", "style": "note", "body": "Signups rose for three days."}
  ]
}
```

Read `plugins/gentui/skills/gentui/references/schema.md` for every block field and example.

## Mermaid

The skill bundles termaid 0.16.0 for offline Mermaid rendering. It covers 19 diagram types, including flowcharts, sequence, state, class, ER, gantt, pie, mindmap and XY charts.

Mermaid is MIT licensed. The vendored copy is in `plugins/gentui/skills/gentui/scripts/vendor/`. Read `references/vendor.md` for the pinned tag, checksum and update steps.

## Copy support

A skill cannot add a button to the transcript. Use the copy path each host provides:

| Host | Copy path |
|---|---|
| Grok Build | `[Copy]` under fenced blocks, `y` in the viewer, or `Ctrl+O` / `/copy` for the reply |
| Claude Code | `/copy`, then pick the code block |
| Codex | Select the block and copy it |
| Any host | Rerun with `--copy` |

`--copy` can fail inside a sandbox. In that case, use the host copy path.

## Development

Run the tests and vendor check:

```bash
python3 -m unittest discover -s tests -v
python3 plugins/gentui/skills/gentui/scripts/update_vendor.py --check
```

The test suite uses only `unittest` from the standard library. GitHub Actions runs Python 3.10 to 3.13 on Ubuntu and macOS.

## Repository layout

```text
.grok-plugin/marketplace.json      Grok Build marketplace index
.claude-plugin/marketplace.json    Claude Code marketplace index
.agents/plugins/marketplace.json   Codex marketplace index
plugins/gentui/                    plugin folder
  plugin.json                      Grok Build manifest
  .claude-plugin/plugin.json       Claude Code manifest
  .codex-plugin/plugin.json        Codex manifest
  skills/gentui/                   portable skill folder
    SKILL.md
    references/
    scripts/gentui.py
    scripts/gentui_lib/
    scripts/update_vendor.py
    scripts/vendor/                bundled termaid
examples/                          example boards and diagrams
tests/                             unittest suite and golden files
```

## Licence

MIT. See `LICENSE`. Vendored termaid keeps its own MIT notice in `plugins/gentui/skills/gentui/scripts/vendor/LICENSE.termaid`.
