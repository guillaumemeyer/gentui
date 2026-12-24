---
name: gentui
description: Render data, diagrams and summaries as rich terminal text in the chat. Use when the user asks to chart data, show a table, draw a flowchart, render a Mermaid diagram, visualize metrics, build a dashboard, show a terminal board, or asks for a tldr, tl;dr, make this visual, viz this, render this dense, or highest-bandwidth recap of the preceding answer.
---

# gentui

Draw static terminal boards from compact JSON, CSV or Markdown tables. Render Mermaid diagrams through the bundled termaid package. The output is plain Unicode or ASCII text that fits the chat transcript.

Every block renders as a titled panel. Boards can arrange panels in up to four columns with block spans. No block saves state. Every run gives the same bytes for the same input and width.

## Commands

Resolve `<skill-dir>` to the directory that holds this `SKILL.md`.

```bash
python3 <skill-dir>/scripts/gentui.py render <file|-> [--width N] [--ascii] [--no-emoji] [--copy]
    [--style round|single|double|heavy] [--compact|--cozy]
    [--theme midnight|paper|ocean|mono] [--color-mode auto|truecolor|256|16|8] [--no-color]
    [--chart bar|line|scatter|donut --x COL --y COL [--y COL ...] [--title TEXT]]
python3 <skill-dir>/scripts/gentui.py mermaid <file|-> [--width N] [--ascii] [--copy] [--theme ...]
python3 <skill-dir>/scripts/gentui.py demo [render options]
python3 <skill-dir>/scripts/gentui.py template list|<name>
```

- `render` takes a block object, a board object with a `blocks` list, a CSV file or a Markdown pipe table.
- `mermaid` takes raw Mermaid source.
- `demo` renders the showcase board with every block type and chart kind.
- `template list` lists bundled boards; `template <name>` prints one as JSON to adapt.
- `--width N` sets the output width in cells. Omit it to use `COLUMNS`, the terminal size, the calling agent's terminal minus its transcript chrome (20 cells for Grok Build, 8 for Claude Code, Codex and unknown agents), or 80.
- `--ascii` uses `+ - |` and ASCII arrows.
- Emoji accents are on by default for data markers: `🟢` up, `🔴` down, `🟡` warn, `⚪` neutral, `🟩`/`⬜` fills, `🟥` negative or missed bars, colored chart legends, heatmap squares and table trend markers. Panel titles and borders stay plain box-drawing. Pass `--no-emoji` for plain text. `--emoji` is still accepted. `--ascii` keeps output ASCII and turns off emoji accents. Mermaid stays plain unless a theme is active.
- `--style` picks the panel border style. `--compact` removes blank lines between panels; `--cozy` adds blank space inside and between panels.
- `--theme` enables ANSI colors for terminals and styled outputs. Keep themes off for plain chat fences unless the user asks for colored terminal output. `NO_COLOR` disables a theme from `GENTUI_THEME`; `--no-color` always disables ANSI.
- `--copy` also copies the rendered output to the system clipboard. Use it only when the user asks to copy.

## Workflow

1. Choose a template when one matches, or build a compact JSON block/board. Read `references/schema.md` for fields. Read `references/mermaid.md` for diagrams.
2. Run the renderer. Pass JSON on stdin to avoid temp files:

```bash
python3 <skill-dir>/scripts/gentui.py render - --width 80 <<'JSON'
{
  "title": "Weekly signups",
  "layout": {"columns": 2},
  "blocks": [
    {"type": "tiles", "title": "KPIs", "span": 2, "items": [{"label": "Signups", "value": 12450, "detail": "+18%", "tone": "up"}]},
    {"type": "chart", "kind": "bar", "title": "By channel", "labels": ["Organic", "Paid"], "values": [30, 18], "target": 25}
  ]
}
JSON
```

For CSV or Markdown data, point `render` at the file and optionally choose a chart:

```bash
python3 <skill-dir>/scripts/gentui.py render data.csv --width 80
python3 <skill-dir>/scripts/gentui.py render data.csv --width 80 --chart bar --x region --y sales
```

3. Show the script output verbatim in one fenced `text` code block. Do not redraw, edit or reflow it. Keep the emoji accents.
4. Tell the user how to copy it in this host:
   - Grok Build: the `[Copy]` button under the block, or `y` in the viewer.
   - Claude Code: `/copy` and pick the code block.
   - Codex: select the block, or use the terminal copy key.
   - Any host: rerun with `--copy` when the user asks to copy.

If `--copy` fails, show the error and point the user to the host copy key.

## Visual recap

When the user asks for a tldr, a visual summary or a dense recap of the preceding answer:

1. Identify the source. Use the immediately preceding answer or the content under discussion. If the source is ambiguous, ask in one line.
2. Extract 3 to 6 load-bearing facts. Drop background, restated ideas and filler.
3. Map each fact to a block: magnitudes to `chart` (`bar`, `range`, `sparkline`), cross-comparisons to `table`, sequences to `flow` or `timeline`, hierarchy or branching to `flow` edges or `mermaid`, one takeaway to `text`. Use `tiles` for three or four headline numbers.
4. Order blocks by importance, heaviest insight first.
5. Run the renderer and show the output using the Workflow steps.
6. End with one `text` callout that fuses the insight.

## Style guide

- Lead with the single most compressed block. The first block should convey the core in a few seconds.
- Keep prose as a caption. Text blocks hold one or two short sentences; the blocks carry the structure.
- Match the user's language for titles, labels and callouts.
- Use alignment to encode meaning: the same column, indent or adjacency means the same thing.
- Pick blocks by the question:
  - KPIs and headline numbers: `tiles` (three or four cards; add `sparkline` or `progress` to a card when it adds context).
  - Trend over time: `chart` `line` (add `target` or `annotations` for goals and events).
  - Compare categories: `chart` `bar` (add `show_share` or `target`; use `stacked` for mix).
  - Part of a whole: `chart` `donut`.
  - Spread: `chart` `range`; distribution: `chart` `histogram`; correlation: `scatter`; compact trend: `sparkline`.
  - Additive changes: `chart` `waterfall`. Intensity across rows and columns: `chart` `heatmap`.
  - Structured comparison: `table` (use `delta`, `status`, `bar`, `sparkline` and `badge` cells; `group` headers for related columns).
  - Process or milestones: `flow` (numbered steps) or `timeline`.
  - Goals: `progress` (bar, ring or gauge).
  - Takeaway, risk, decision or next action: `text` with `style` `info`, `ok`, `warn` or `error` and an optional `action`.
- Keep a board scannable: three to six blocks, one or two callouts, and short titles. Use `subtitle` for one-line context.
- Use `layout: {"columns": 2}` for dashboards and `span` to give wide blocks the full row. Grids collapse automatically at narrow widths.
- Use `--width` near the terminal width. Use 80 when the width is unknown. A two-column layout needs about 52 cells and collapses below that.
- Use `--ascii` when the terminal or font lacks Unicode box characters.
- Prefer a `warn` or `error` callout for risks, `ok` for confirmed results and `info` for context or next steps.

## Rules

- Keep one board under one fenced code block.
- Pass Mermaid source to the `mermaid` command or a `mermaid` block. Do not draw Mermaid by hand.
- Never invent block fields. The renderer rejects unknown fields and gives an error message.
- Do not add forms, sliders, saved checklists or follow-up buttons. gentui has no state.
- Use bundled templates as starting points when they fit; print one with `template <name>`.

## Anti-patterns

- Long prose paragraphs in a `text` block that restate the board.
- "Introduction", "Background" or "Conclusion" sections. Use block titles and `subtitle` instead.
- Lists of full sentences in a `text` body.
- Repeating the same idea in more than one block.
- A tldr followed by prose that restates it.
- Closing pleasantries or "let me know" lines.
- Markdown headings nested three or more levels in the reply around the board.

## Block types

`chart`, `table`, `timeline`, `photos`, `flow`, `progress`, `tiles`, `sources`, `mermaid`, `text`.

Every block accepts optional `title`, `subtitle` and `span`. Boards accept `title`, `subtitle`, `layout` and `blocks`.

## Templates

| Template | Best for |
|---|---|
| `dashboard` | KPIs, trend, mix, region table and a next step |
| `weekly-report` | Weekly KPIs, channel bar, goals and detail table |
| `comparison` | Quarter or plan comparison with grouped columns and stacked mix |
| `project-plan` | Milestones, workstreams, numbered release flow and risks |
| `release-notes` | Status callouts, badge table and coverage bars |
| `incident-summary` | Severity callout, timeline, status table and availability trend |
| `showcase` | Every block type and chart kind, also used by `demo` |
