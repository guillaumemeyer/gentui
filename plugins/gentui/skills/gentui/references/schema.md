# gentui block schema

Input is one block object or a board object.

```json
{"title": "Board title", "blocks": [{"type": "text", "body": "Hello"}]}
```

- A board object has `title` (optional string) and `blocks` (non-empty list).
- A single block object has `type` and its fields.
- Every block accepts an optional `title` string.
- Unknown fields are errors. Every listed field is optional unless marked required.
- All strings are sanitized. Control characters and ANSI escapes are removed.

## chart

Fields: `type`, `title`, `kind` (required), `labels`, `series`, `values`, `items`, `bins`, `height`.

- `kind`: `line`, `bar`, `scatter`, `histogram`, `sparkline`, `range` or `waterfall`.
- `labels`: list of strings or numbers. The length must match every `values` list.
- `series`: list of objects with optional `name` and required `values`.
- `values`: shorthand for one series with no name. Do not send `series` and `values` together.
- `range` values are `[low, high]` pairs with `low <= high`.
- `waterfall` takes `items` (`label`, `value` numbers) or `labels` and `values`.
- `histogram` accepts `bins` from 2 to 20. The default is `min(8, max(3, round(sqrt(n))))`.
- `height` sets plot rows for line and scatter charts, from 3 to 20. The default is 8.

Line and scatter charts use braille cells. Bars use `█`. `--ascii` uses `#` and ASCII axes.

```json
{"type": "chart", "kind": "line", "title": "Signups", "labels": ["Jan", "Feb", "Mar"], "series": [{"name": "2026", "values": [12, 18, 15]}]}
```

```json
{"type": "chart", "kind": "bar", "labels": ["North", "South"], "values": [30, 45]}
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

## table

Fields: `type`, `title`, `columns` (required), `rows` (required), `totals`, `max_rows`, `total_label`.

- `columns`: non-empty list of objects.
  - `key` (required string), `label` (string, default key), `align` (`left`, `right`, `center`), `type` (`text`, `number`).
  - Without `align`, numeric columns align right and other columns align left.
  - `type: "number"` adds digit grouping and trims float zeros.
- `rows`: list of objects. Keys must be column keys. Values are strings, numbers, booleans or null.
- `totals`: object with column keys. It adds a total row at the bottom.
- `max_rows`: from 1 to 1000. The default is 20. Extra rows show a count line.
- `total_label`: label for the first total cell. The default is `Total`.
- Cells shorten with `…` when the table exceeds the width. Trailing columns drop when the width cannot hold them.

```json
{"type": "table", "title": "Regions", "columns": [{"key": "region", "label": "Region"}, {"key": "sales", "label": "Sales", "type": "number"}], "rows": [{"region": "North", "sales": 1200}, {"region": "South", "sales": 980}], "totals": {"sales": 2180}}
```

## timeline

Fields: `type`, `title`, `items` (required). Each item has required `title` and optional `date` and `detail`.

```json
{"type": "timeline", "title": "Plan", "items": [{"date": "2026-01", "title": "Launch", "detail": "Ship version 1"}, {"date": "2026-02", "title": "Iterate"}]}
```

## photos

Fields: `type`, `title`, `items` (required). Each item has required `title` and `url` and optional `credit`. Items show as link cards.

```json
{"type": "photos", "items": [{"title": "Product shot", "credit": "Photo: Jane", "url": "https://example.com/photo"}]}
```

## flow

Fields: `type`, `title`, `steps` (required), `edges`.

- `steps`: non-empty list. Each step has required `label` and optional `id` and `detail`. Without `id`, the step id is its index as a string (`"0"`, `"1"`, ...).
- `edges`: list of objects with required `from` and `to` step ids and optional `label`.
- A single edge to the next step draws a vertical arrow. Other edges draw labeled branch lines with the target label.

```json
{"type": "flow", "steps": [{"id": "a", "label": "Start"}, {"id": "b", "label": "Check"}, {"id": "c", "label": "Done"}], "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c", "label": "yes"}]}
```

## progress

Fields: `type`, `title`, `items` or one item.

- One item uses `label` (required), `value` (required number), `max` (positive number, default 100), `kind` (`bar`, `ring`, `gauge`).
- `items` is a non-empty list of the same item fields. Do not mix `items` with single-item fields.
- The value clamps between 0 and `max`. The percentage is rounded.

```json
{"type": "progress", "items": [{"label": "Build", "value": 72}, {"label": "Review", "value": 35, "kind": "ring"}, {"label": "Launch", "value": 0.8, "max": 1, "kind": "gauge"}]}
```

## tiles

Fields: `type`, `title`, `items` (required). Each item has required `label` and `value` (string or number) and optional `detail` and `tone` (`up`, `down`, `neutral`). Cards sit side by side and wrap to new rows.

```json
{"type": "tiles", "items": [{"label": "Revenue", "value": "$89k", "detail": "+7%", "tone": "up"}, {"label": "Churn", "value": "3.1%", "detail": "-0.4%", "tone": "down"}]}
```

## sources

Fields: `type`, `title`, `items` (required). Each item has required `title` and `url` and optional `note`.

```json
{"type": "sources", "items": [{"title": "Example", "url": "https://example.com", "note": "Reference page"}]}
```

## mermaid

Fields: `type`, `title`, `source` (required string). The renderer passes source to bundled termaid. A parse or layout error prints a warning and the source text.

```json
{"type": "mermaid", "source": "graph LR\nA-->B\nB-->C"}
```

## text

Fields: `type`, `title`, `body` (required string), `style` (`plain`, `note`). The default style is `plain`. `note` adds a vertical bar at the left.

```json
{"type": "text", "style": "note", "body": "This board has no saved state."}
```

## Errors

The CLI exits 1 and writes one message to stderr when input fails validation, JSON parse or file read. The message names the block and field, for example:

```text
gentui: blocks[1]: 'kind' must be one of line, bar, scatter, histogram, sparkline, range, waterfall
```
