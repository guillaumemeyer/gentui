# Demo recordings

VHS tapes that record GenTUI demo clips for the project README.

## Files

- `gentui-demo.gif` — live Grok Build session that renders the weekly-report template. Embedded in the root README.
- `gentui-demo-render.gif` — deterministic renderer tour: a release dashboard in plain and `ocean`, a Mermaid sequence diagram, and a CSV table turned into a multi-series line chart. Embedded in the root README.
- `grok-session.tape` — VHS tape for the live Grok Build session.
- `render.tape` — VHS tape for the renderer-only tour.
- `board.json` — release dashboard shown in the tour. It exercises panels and layout, sparkline and progress tiles, a line chart with target and annotation, a donut, a grouped table with status, delta, bar, sparkline and badge cells, and an info callout with an action.
- `sales.csv` — monthly sales table rendered as a table and as a two-series line chart.
- `record.sh` — prepares the scratch directory and runs VHS.

## Record

Requirements: VHS 2.0 or later, `ffmpeg`, and `grok` signed in for the live clip.

```bash
./demo/record.sh              # live session -> demo/gentui-demo.gif
./demo/record.sh grok mp4     # live session -> demo/gentui-demo.mp4
./demo/record.sh render       # renderer only -> demo/gentui-demo-render.gif
./demo/record.sh render mp4   # renderer only -> demo/gentui-demo-render.mp4
```

The live clip runs `grok --always-approve --no-memory --no-plan` in `/tmp/gentui-demo`. `record.sh` recreates that directory and clears its stored trust entry so each take sees the same startup prompt. Every take calls the model, so wording and timing change between recordings.

## Embed in a README

GitHub renders animated GIFs committed to the repository:

```markdown
![GenTUI in a Grok Build session](demo/gentui-demo.gif)
```

For an MP4 or WebM, drag the file into a GitHub issue or PR and use the generated user-attachment URL in an HTML `<video>` tag, or host the file as a release asset. GitHub strips `<video>` tags that point at repository files.
