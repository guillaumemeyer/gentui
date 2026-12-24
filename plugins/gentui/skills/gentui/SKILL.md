---
name: gentui
description: Render data, diagrams and summaries as plain terminal text in the chat. Use when the user asks to chart data, show a table, draw a flowchart, render a Mermaid diagram, visualize metrics, or show a terminal board.
---

# gentui

Draw static terminal blocks from compact JSON. Render Mermaid diagrams through the bundled termaid package. The output is plain Unicode or ASCII text that fits the chat transcript.

No block saves state. Every run gives the same bytes for the same input and width.

## Commands

Resolve `<skill-dir>` to the directory that holds this `SKILL.md`.

```bash
python3 <skill-dir>/scripts/gentui.py render <file|-> [--width N] [--ascii] [--no-emoji] [--copy]
python3 <skill-dir>/scripts/gentui.py mermaid <file|-> [--width N] [--ascii] [--copy]
```

- `render` takes one block object or a board object with a `blocks` list.
- `mermaid` takes raw Mermaid source.
- `--width N` sets the output width in cells. Omit it to use `COLUMNS`, the terminal size or 80.
- `--ascii` uses `+ - |` and ASCII arrows.
- Emoji accents are on by default for data markers: `🟢` up, `🔴` down, `⚪` neutral, `🟩`/`⬜` fills, `🟥` negative bars, colored chart legends and table trend markers. Headings and borders stay plain box-drawing. Pass `--no-emoji` for plain text. `--emoji` is still accepted. `--ascii` keeps output ASCII and turns off emoji accents. Mermaid stays plain.
- `--copy` also copies the rendered output to the system clipboard. Use it only when the user asks to copy.

## Workflow

1. Build a compact JSON block or board. Read `references/schema.md` for fields. Read `references/mermaid.md` for diagrams.
2. Run the renderer. Pass JSON on stdin to avoid temp files:

```bash
python3 <skill-dir>/scripts/gentui.py render - --width 80 <<'JSON'
{
  "title": "Weekly signups",
  "blocks": [
    {"type": "chart", "kind": "bar", "labels": ["Mon", "Tue", "Wed"], "values": [12, 18, 15]}
  ]
}
JSON
```

3. Show the script output verbatim in one fenced `text` code block. Do not redraw, edit or reflow it. Keep the emoji accents.
4. Tell the user how to copy it in this host:
   - Grok Build: the `[Copy]` button under the block, or `y` in the viewer.
   - Claude Code: `/copy` and pick the code block.
   - Codex: select the block, or use the terminal copy key.
   - Any host: rerun with `--copy` when the user asks to copy.

If `--copy` fails, show the error and point the user to the host copy key.

## Rules

- Keep one board under one fenced code block.
- Use `--width` near the terminal width. Use 80 when the width is unknown.
- Use `--ascii` when the terminal or font lacks Unicode box characters.
- Pass Mermaid source to the `mermaid` command or a `mermaid` block. Do not draw Mermaid by hand.
- Never invent block fields. The renderer rejects unknown fields and gives an error message.
- Do not add forms, sliders, saved checklists or follow-up buttons. gentui has no state.

## Block types

`chart`, `table`, `timeline`, `photos`, `flow`, `progress`, `tiles`, `sources`, `mermaid`, `text`.
