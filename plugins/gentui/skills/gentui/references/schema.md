# gentui block schema

Input is one block object or a board object.

```json
{"title": "Board title", "subtitle": "Board subtitle", "layout": {"columns": 2}, "blocks": [{"type": "text", "body": "Hello"}]}
```

- A board object has `title` (optional string), `subtitle` (optional string), `layout` (optional object) and `blocks` (non-empty list).
- `layout` has `columns`, an integer from 1 to 4. The default is 1.
- A single block object has `type` and its fields.
- Every block accepts optional `title` (string), `subtitle` (string) and `span` (integer 1 to 4).
  - `title` is embedded in the panel border.
  - `subtitle` appears as a summary line at the top of the panel.
  - `span` lets a block cover multiple layout columns. It must not exceed `layout.columns`. Without `layout`, blocks stack in one column.
- Unknown fields are errors. Every listed field is optional unless marked required.
- All strings are sanitized. Control characters and ANSI escapes are removed.

## chart

Fields: `type`, `title`, `subtitle`, `span`, `kind` (required), `labels`, `series`, `values`, `items`, `bins`, `height`, `target`, `annotations`, `stacked`, `show_share`, `rows`, `columns`.

- `kind`: `line`, `bar`, `scatter`, `histogram`, `sparkline`, `range`, `waterfall`, `heatmap` or `donut`.
- `labels`: list of strings or numbers. The length must match every `values` list.
- `series`: list of objects with optional `name` and required `values`. Do not send `series` and `values` together.
- `values`: shorthand for one series with no name.
- `range` values are `[low, high]` pairs with `low <= high`.
- `waterfall`, `bar` and `donut` accept `items`:
  - waterfall item: `{"label": "Revenue", "value": 120}` (value may be negative).
  - bar item: `{"label": "North", "value": 30, "tone": "up"}` (`tone`: `up`, `down` or `neutral`).
  - donut item: `{"label": "Starter", "value": 420}` (value must be positive).
- `histogram` accepts `bins` from 2 to 20. The default is `min(8, max(3, round(sqrt(n))))`.
- `height` sets plot rows for line and scatter charts, from 3 to 20. The default is 8, or 5 below width 50.
- `target` (line, scatter, bar): number. Line and scatter charts draw a dashed target line and a caption; bar charts draw a target tick and color missed bars differently.
- `annotations` (line, scatter): list of objects with required `label` and `x`, and optional `y`.
  - `x` is a label string or a 0-based index integer.
  - With `y`, a point marker is drawn at that value. Without `y`, a vertical dotted marker is drawn.
  - Each annotation adds a caption line below the chart.
- `stacked` (bar): boolean. Requires `series`; values must not be negative. Draws one bar per label with segments per series.
- `show_share` (bar): boolean. Appends a percentage share of the total to each value.
- `heatmap` needs `rows` (non-empty list of strings), `columns` (non-empty list of strings) and `values` (one list of numbers per row, matching the column count). It does not accept `labels`, `series`, `items`, `bins`, `height`, `target`, `annotations`, `stacked` or `show_share`.
- `donut` needs `items` or `labels` plus `values`. It does not accept `series`, `bins`, `height`, `target`, `annotations`, `stacked` or `show_share`.

Line and scatter charts use braille cells; bars use `█`; heatmaps use shaded blocks or emoji squares; donuts use a segmented bar and legend. `--ascii` uses `#` and ASCII axes.

```json
{"type": "chart", "kind": "line", "title": "Signups", "labels": ["Jan", "Feb", "Mar"], "series": [{"name": "2026", "values": [12, 18, 15]}], "target": 16}
```

```json
{"type": "chart", "kind": "bar", "labels": ["North", "South"], "values": [30, 45], "target": 35, "show_share": true}
```

```json
{"type": "chart", "kind": "bar", "labels": ["Q1", "Q2"], "series": [{"name": "Core", "values": [22, 26]}, {"name": "Add-ons", "values": [9, 11]}], "stacked": true}
```

```json
{"type": "chart", "kind": "line", "labels": ["Jan", "Feb", "Mar"], "values": [1, 3, 2], "target": 2.5, "annotations": [{"label": "Peak", "x": "Feb", "y": 3}, {"label": "Launch", "x": "Mar"}]}
```

```json
{"type": "chart", "kind": "histogram", "values": [1, 2, 2, 3, 5, 8, 9], "bins": 4}
```

```json
{"type": "chart", "kind": "sparkline", "series": [{"name": "signups", "values": [1, 3, 2, 8, 5, 9, 7]}]}
```

```json
{"type": "chart", "kind": "range", "labels": ["Q1", "Q2"], "values": [[10, 20], [15, 30]]}
```

```json
{"type": "chart", "kind": "waterfall", "items": [{"label": "Revenue", "value": 120}, {"label": "Costs", "value": -45}]}
```

```json
{"type": "chart", "kind": "heatmap", "title": "Activity", "rows": ["Mon", "Tue"], "columns": ["W1", "W2", "W3"], "values": [[1, 2, 4], [0, 3, 6]]}
```

```json
{"type": "chart", "kind": "donut", "title": "Plan mix", "items": [{"label": "Starter", "value": 60}, {"label": "Growth", "value": 40}]}
```

## table

Fields: `type`, `title`, `subtitle`, `span`, `columns` (required), `rows` (required), `totals`, `max_rows`, `total_label`.

- `columns`: non-empty list of objects.
  - `key` (required string), `label` (string, default key), `align` (`left`, `right`, `center`), `type`, `group` (string), `max` (positive number).
  - `type`: `text`, `number`, `delta`, `status`, `bar`, `sparkline` or `badge`. The default is `text`.
    - `number` adds digit grouping and trims float zeros and aligns right by default.
    - `delta` adds up/down/neutral markers from the sign or leading arrow (`+7%`, `-2%`, `▲ 4`, or a number).
    - `status` maps common states to markers: `ok`, `pass`, `done`, `success`, `active`, `yes`, `complete`, `healthy` use the positive tone; `warn`, `warning`, `pending`, `in progress`, `review`, `degraded` use warning; `fail`, `failed`, `error`, `blocked`, `no`, `critical`, `offline`, `down` use the negative tone; other text uses neutral. Unknown values keep their text with a neutral marker.
    - `bar` draws an inline bar from the numeric value and the formatted value. Set `max` to fix the scale; otherwise the largest absolute value in the column is the scale. `max` is only valid for `bar` columns.
    - `sparkline` expects a non-empty list of numbers per cell.
    - `badge` wraps the value in a pill (`▐ text ▌`; `[text]` in ASCII).
  - Without `align`, numeric columns align right and other columns align left.
  - Consecutive columns with the same non-empty `group` get a merged group header row above the column labels.
- `rows`: list of objects. Keys must be column keys. Values are strings, numbers, booleans, null, or a list of numbers for `sparkline` columns.
- `totals`: object with column keys. It adds a tinted total row separated by double rules.
- `max_rows`: from 1 to 1000. The default is 20. Extra rows show a footer caption.
- `total_label`: label for the first total cell. The default is `Total`.
- Cells shorten with `…` when the table exceeds the width. Trailing columns drop when the width cannot hold them, and a footer caption states how many columns were hidden.

```json
{"type": "table", "title": "Regions", "columns": [{"key": "region", "label": "Region"}, {"key": "sales", "label": "Sales", "type": "number"}], "rows": [{"region": "North", "sales": 1200}, {"region": "South", "sales": 980}], "totals": {"sales": 2180}}
```

```json
{"type": "table", "title": "Service health", "columns": [{"key": "service", "label": "Service"}, {"key": "status", "label": "Status", "type": "status", "group": "Health"}, {"key": "change", "label": "Change", "type": "delta", "group": "Health"}, {"key": "load", "label": "Load", "type": "bar", "max": 100, "group": "Capacity"}, {"key": "trend", "label": "Trend", "type": "sparkline", "group": "Capacity"}, {"key": "tier", "label": "Tier", "type": "badge"}], "rows": [{"service": "Payments", "status": "ok", "change": "+4.2%", "load": 82, "trend": [1, 2, 3, 4], "tier": "critical"}], "totals": {"load": 82}}
```

## timeline

Fields: `type`, `title`, `subtitle`, `span`, `items` (required). Each item has required `title` and optional `date` and `detail`. The date gutter pads every date to the widest date, so titles start in one column.

```json
{"type": "timeline", "title": "Plan", "items": [{"date": "2026-01", "title": "Launch", "detail": "Ship version 1"}, {"date": "2026-02", "title": "Iterate"}]}
```

## photos

Fields: `type`, `title`, `subtitle`, `span`, `items` (required). Each item has required `title` and `url` and optional `credit`. Items show as link cards.

```json
{"type": "photos", "items": [{"title": "Product shot", "credit": "Photo: Jane", "url": "https://example.com/photo"}]}
```

## flow

Fields: `type`, `title`, `subtitle`, `span`, `steps` (required), `edges`.

- `steps`: non-empty list. Each step has required `label` and optional `id` and `detail`. Steps are numbered in their box title. Without `id`, the step id is its index as a string (`"0"`, `"1"`, ...).
- `edges`: list of objects with required `from` and `to` step ids and optional `label`.
- A single edge to the next step draws a vertical arrow. Other edges draw labeled branch lines with the target label; branch labels are padded so arrows line up.

```json
{"type": "flow", "steps": [{"id": "a", "label": "Start"}, {"id": "b", "label": "Check"}, {"id": "c", "label": "Done"}], "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c", "label": "yes"}]}
```

## progress

Fields: `type`, `title`, `subtitle`, `span`, `items` or one item.

- One item uses `label` (required), `value` (required number), `max` (positive number, default 100), `kind` (`bar`, `ring`, `gauge`).
- `items` is a non-empty list of the same item fields. Do not mix `items` with single-item fields.
- The value clamps between 0 and `max`. The percentage is rounded.

```json
{"type": "progress", "items": [{"label": "Build", "value": 72}, {"label": "Review", "value": 35, "kind": "ring"}, {"label": "Launch", "value": 0.8, "max": 1, "kind": "gauge"}]}
```

## tiles

Fields: `type`, `title`, `subtitle`, `span`, `items` (required). Each item has required `label` and `value` (string or number) and optional:

- `detail` (string), `tone` (`up`, `down`, `neutral`).
- `sparkline`: non-empty list of numbers, drawn as a mini trend under the value.
- `progress`: number from 0 to 100, drawn as a mini bar with a percentage.

Cards in a row share the same height. Cards wrap to new rows.

```json
{"type": "tiles", "items": [{"label": "Revenue", "value": "$89k", "detail": "+7%", "tone": "up", "sparkline": [42, 51, 67, 89]}, {"label": "Churn", "value": "3.1%", "detail": "-0.4%", "tone": "down", "progress": 31}]}
```

## sources

Fields: `type`, `title`, `subtitle`, `span`, `items` (required). Each item has required `title` and `url` and optional `note`.

```json
{"type": "sources", "items": [{"title": "Example", "url": "https://example.com", "note": "Reference page"}]}
```

## mermaid

Fields: `type`, `title`, `subtitle`, `span`, `source` (required string). The renderer passes source to bundled termaid. A parse or layout error prints a warning and the source text. With an active `--theme`, termaid's styled output is mapped to the palette.

```json
{"type": "mermaid", "source": "graph LR\nA-->B\nB-->C"}
```

## text

Fields: `type`, `title`, `subtitle`, `span`, `body` (required string), `style`, `action`.

- `style`: `plain` (default), `note`, `info`, `ok`, `warn` or `error`.
  - `plain` wraps the body.
  - `note` adds a vertical rail at the left.
  - `info`, `ok`, `warn` and `error` add a tone marker and label (for example `ℹ INFO`, `✓ OK`, `! WARN`, `✗ ERROR`; emoji markers `🔵`, `🟢`, `🟡`, `🔴` are used when emoji accents are on).
- `action` (optional string): a follow-up line shown with an arrow (`→ action`; `-> action` in ASCII).

```json
{"type": "text", "style": "warn", "title": "Risk", "body": "Docs lag behind core.", "action": "Confirm owners at standup"}
```

## Errors

The CLI exits 1 and writes one message to stderr when input fails validation, JSON parse, table parsing or file read. The message names the block and field, for example:

```text
gentui: blocks[1]: 'kind' must be one of line, bar, scatter, histogram, sparkline, range, waterfall, heatmap, donut
```
