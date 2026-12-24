# GenTUI

[![Grok Build](https://img.shields.io/badge/Grok%20Build-plugin-5b5bd6)](https://github.com/guillaumemeyer/gentui)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-d97706)](https://github.com/guillaumemeyer/gentui)
[![OpenAI Codex](https://img.shields.io/badge/OpenAI%20Codex-plugin-111827)](https://github.com/guillaumemeyer/gentui)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

Render data, diagrams and summaries as plain terminal text in coding agents. GenTUI is a plugin and skill for Grok Build, Claude Code and OpenAI Codex.

GenTUI renders in Python, so panel widths, column alignment, chart scales, axis labels and totals are computed from the input. The same JSON at the same width produces the same bytes on every machine, which makes boards reproducible in transcripts, easy to diff and safe to pin in templates. The renderer validates every field before drawing, so a malformed block fails with the block and field name. Golden tests in `tests/golden/` lock the layout.

It turns compact JSON, CSV or Markdown table data into Unicode or ASCII text:

- titled panels and multi-column boards
- charts: line, bar, stacked bar, scatter, histogram, sparkline, range, waterfall, heatmap and donut
- tables with grouped headers, delta, status, bar, sparkline and badge cells
- timelines and link cards
- numbered flow diagrams
- progress bars, rings and gauges
- summary tiles with sparklines and progress
- source lists
- Mermaid diagrams through bundled termaid
- plain text, notes and info, ok, warn and error callouts

Every run is static and deterministic. GenTUI makes no network calls. It needs Python 3.10 or later and no pip packages.

## Demo

![GenTUI in a Grok Build session](demo/gentui-demo.gif)

One prompt renders the weekly report inside a Grok Build session: metric tiles with sparklines and progress, a target bar chart, goals, a line chart, an info callout and a grouped status table.

The deterministic renderer tour shows more examples with the same bytes on every take:

![GenTUI renderer tour](demo/gentui-demo-render.gif)

A release dashboard in the plain and `ocean` styles, a Mermaid sequence diagram, and a CSV table rendered as a multi-series line chart. The tapes, sample data and recording script are in `demo/`.

## Install

### Grok Build

```bash
grok plugin install guillaumemeyer/gentui#plugins/gentui --trust
```

### Claude Code

```bash
claude plugin install gentui --marketplace guillaumemeyer/gentui
```

### OpenAI Codex

```bash
codex plugin marketplace add guillaumemeyer/gentui
codex plugin add gentui
```

### Skills CLI

Install for Claude Code, Codex, Cursor, OpenCode and other agents that support the `skills` CLI:

```bash
npx skills add guillaumemeyer/gentui
```

Add `-g` to install globally, or `-a claude-code` to pick a target agent.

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
python3 plugins/gentui/skills/gentui/scripts/gentui.py mermaid examples/mermaid-flow.mmd --width 80
python3 plugins/gentui/skills/gentui/scripts/gentui.py demo --width 80
python3 plugins/gentui/skills/gentui/scripts/gentui.py template list
```

The CLI accepts a file or `-` for stdin.

```text
gentui.py render <file|-> [--width N] [--ascii] [--no-emoji] [--copy]
                          [--style round|single|double|heavy] [--compact|--cozy]
                          [--theme midnight|paper|ocean|mono] [--color-mode auto|truecolor|256|16|8] [--no-color]
                          [--chart bar|line|scatter|donut --x COL --y COL [--y COL ...] [--title TEXT]]
gentui.py mermaid <file|-> [--width N] [--ascii] [--copy] [--theme ...] [--color-mode ...] [--no-color]
gentui.py demo [render options]
gentui.py template list|<name>
```

- `--width N` sets the width in cells. Without it, GenTUI reads `COLUMNS`, the terminal size, the calling agent's terminal minus its transcript chrome (20 cells for Grok Build, 8 for Claude Code, Codex and unknown agents), or 80.
- `--ascii` uses ASCII borders and arrows.
- Emoji accents are on by default for data markers: `🟢`/`🔴`/`⚪` tones, `🟡` status warnings, `🟩`/`⬜` fills, `🟥` negative or missed bars, colored chart legends, heatmap squares and table trend markers. Panel titles and borders stay plain box-drawing. Pass `--no-emoji` to get plain text, or `--ascii` to keep output ASCII. `--emoji` is still accepted. Mermaid output stays plain unless a theme is active.
- `--style` picks the panel border: `round` (default), `single`, `double` or `heavy`.
- `--compact` removes blank lines between panels; `--cozy` adds blank space inside and between panels.
- `--copy` also copies the rendered output to the clipboard through `wl-copy`, `xclip`, `xsel`, `pbcopy` or `clip`.

## Boards and layout

A board object holds `title`, an optional `subtitle`, an optional `layout` and `blocks`. Every block accepts an optional `title` (shown embedded in its panel border), `subtitle` (a summary line inside the panel) and `span`.

```json
{
  "title": "Weekly signups",
  "subtitle": "North region focus",
  "layout": {"columns": 2},
  "blocks": [
    {"type": "tiles", "title": "KPIs", "span": 2, "items": [{"label": "Signups", "value": 12450, "detail": "+18%", "tone": "up"}]},
    {"type": "chart", "kind": "bar", "title": "By channel", "labels": ["Organic", "Paid"], "values": [30, 18]},
    {"type": "chart", "kind": "donut", "title": "Plan mix", "items": [{"label": "Starter", "value": 60}, {"label": "Growth", "value": 40}]},
    {"type": "text", "style": "info", "title": "Takeaway", "body": "Organic leads this week.", "action": "Double referral budget", "span": 2}
  ]
}
```

`layout.columns` accepts 1 to 4 columns. Blocks fill rows in order; give a block `"span": 2` (up to the column count) to cover multiple columns. Narrow widths collapse the grid to fewer columns automatically. Without `layout`, blocks stack in one column.

Read `plugins/gentui/skills/gentui/references/schema.md` for every block field and example.

## Charts

Chart kinds: `line`, `bar`, `scatter`, `histogram`, `sparkline`, `range`, `waterfall`, `heatmap` and `donut`.

- Line, scatter and bar charts accept a `target` value. Line charts show a dashed target line and bar charts show a target tick plus met/missed bar colors.
- Line and scatter charts accept `annotations`: `[{"label": "Launch", "x": "Mar", "y": 24}]`. Give a label or 0-based index for `x`; omit `y` for a vertical marker.
- Bar charts accept `show_share: true` for percentage shares, `items` with per-bar `tone`, and `stacked: true` with multiple `series`.
- Heatmaps take `rows`, `columns` and a `values` matrix. Donuts take `items` or `labels` plus `values`.
- Line and scatter charts shrink their default height on narrow widths.

## Tables

Column types are `text`, `number`, `delta`, `status`, `bar`, `sparkline` and `badge`.

- `delta` adds up/down markers from the sign or leading arrow.
- `status` maps common states (`ok`, `pending`, `failed`, `todo`, and variants) to tone markers.
- `bar` draws an inline bar; set the column `max` to fix the scale.
- `sparkline` expects a list of numbers per cell.
- `badge` wraps the value as a pill.
- Set `group` on consecutive columns to add a merged header row.
- Header and total rows use double rules; total rows are tinted when a theme is active.

## Tabular input

`render` also accepts CSV and Markdown pipe tables. By default they render as a table block. Use `--chart` with `--x` and one or more `--y` columns to chart numeric data.

```bash
python3 plugins/gentui/skills/gentui/scripts/gentui.py render sales.csv --width 80
python3 plugins/gentui/skills/gentui/scripts/gentui.py render sales.csv --width 80 --chart bar --x region --y sales --title "Sales by region"
printf '| Region | Users |\n|---|---:|\n| North | 1,200 |\n' | python3 plugins/gentui/skills/gentui/scripts/gentui.py render - --width 60
```

`--chart` from columns supports `bar`, `line`, `scatter` and `donut`. Numeric cells with thousands separators are parsed as numbers.

## Templates and demo

`gentui.py template list` prints the bundled boards and `gentui.py template <name>` prints one as JSON you can edit or pass to `render`:

| Template | Shows |
|---|---|
| `dashboard` | Two-column layout, KPI tiles, line with target, donut, table and callout |
| `weekly-report` | Tiles, bar target and shares, progress, line chart and sparkline table |
| `comparison` | Grouped headers, delta and status cells, stacked bars, donut and verdict callouts |
| `project-plan` | Milestones, workstream progress, numbered flow and risk callout |
| `release-notes` | Status callouts, badge table, bar shares and migration notes |
| `incident-summary` | Severity callout, timeline, status table and availability line |
| `showcase` | Every block type and chart kind on one board |

`gentui.py demo` renders the showcase board at the current width, for example `gentui.py demo --width 80`.

## Themes

GenTUI stays plain by default so chat transcripts keep their look. Opt in with `--theme midnight`, `paper`, `ocean` or `mono` (or set `GENTUI_THEME`). `mono` uses bold, dim and reverse attributes without hue. Themes accent titles, dim axis labels, tint total rows and color panel borders, chart bars, progress fills and Mermaid nodes and edges through termaid's styled output.

- Color depth is auto-detected from the environment (`truecolor`, xterm `256`, `16` or the `8`-color fallback). Override with `--color-mode`.
- `NO_COLOR` disables a theme set through `GENTUI_THEME`; an explicit `--theme` flag wins, and `--no-color` always disables ANSI themes.
- Theme objects expose `rgb(role)` and `series_rgb(index)` for HTML or PNG exporters.
- ANSI themes are for terminals and styled outputs. Keep them off for plain chat code fences.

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

## Releasing

Bump the version and push a tag. The default bump is minor (for example `0.1.0` to `0.2.0`):

```bash
python3 scripts/bump_version.py            # minor bump
python3 scripts/bump_version.py patch      # or major, minor, patch, or an explicit X.Y.Z
git commit -am "Release v0.2.0"
git tag v0.2.0
git push origin main --tags
```

The `release` workflow runs when a `v*` tag is pushed. It runs the tests and vendor check, fails if the tag does not match the manifests, and creates a GitHub Release with generated notes and a zip of the skill folder.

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
    templates/                     bundled board templates and showcase
    scripts/gentui.py
    scripts/gentui_lib/            renderers, layout, theme and tabular input
    scripts/update_vendor.py
    scripts/vendor/                bundled termaid
examples/                          example boards and diagrams
tests/                             unittest suite and golden files
```

## Licence

MIT. See `LICENSE`. Vendored termaid keeps its own MIT notice in `plugins/gentui/skills/gentui/scripts/vendor/LICENSE.termaid`.
