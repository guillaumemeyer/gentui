# Mermaid diagrams

gentui renders Mermaid source through the bundled termaid package. Use the `mermaid` command or a `mermaid` block.

```bash
python3 <skill-dir>/scripts/gentui.py mermaid diagram.mmd --width 80
```

```json
{"type": "mermaid", "title": "Request flow", "source": "sequenceDiagram\nAlice->>Bob: Hello\nBob-->>Alice: Hi"}
```

## Supported diagram types

Termaid 0.16.0 supports 19 diagram types:

- Flowchart and graph
- Sequence
- Class
- Entity relationship
- State
- Block
- Git graph
- Gantt
- Architecture
- Pie
- Treemap
- Tree view
- Mindmap
- Timeline
- Kanban
- Quadrant
- XY chart
- User journey
- Packet

## Options

- `--width N` maps to termaid `--width N`. Termaid tightens spacing, then wraps labels, when a diagram is too wide.
- `--ascii` maps to termaid `--ascii` and uses `+ - |` and ASCII arrows.
- `--theme` (and `--color-mode` / `--no-color`) maps termaid's styled output to the gentui palette, coloring nodes, edges, labels and sections. Without a theme, Mermaid output stays plain. The emoji setting does not apply to Mermaid.

## Failures

When termaid exits non-zero or returns no output, gentui prints a one-line warning and the original source. Common causes are unknown diagram syntax, an empty source or a timeout. The rest of the board still renders.

Termaid is MIT licensed. See `references/vendor.md` for the pinned version and checksum.
