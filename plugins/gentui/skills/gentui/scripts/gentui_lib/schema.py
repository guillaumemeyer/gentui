"""Validation for the compact gentui block schema."""

from __future__ import annotations

import math
from typing import Any

BLOCK_TYPES = (
    "chart",
    "table",
    "timeline",
    "photos",
    "flow",
    "progress",
    "tiles",
    "sources",
    "mermaid",
    "text",
)

CHART_KINDS = (
    "line",
    "bar",
    "scatter",
    "histogram",
    "sparkline",
    "range",
    "waterfall",
    "heatmap",
    "donut",
)
ALIGNMENTS = ("left", "right", "center")
TABLE_TYPES = ("text", "number", "delta", "status", "bar", "sparkline", "badge")
PROGRESS_KINDS = ("bar", "ring", "gauge")
TONES = ("up", "down", "neutral")
TEXT_STYLES = ("plain", "note", "info", "ok", "warn", "error")
LAYOUT_COLUMNS = (1, 2, 3, 4)


class ValidationError(ValueError):
    """Raised when input does not match the gentui schema."""


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_keys(obj: dict[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(obj) - allowed)
    if unknown:
        raise ValidationError(
            f"{where}: unknown field(s): {', '.join(unknown)}. Allowed: {', '.join(sorted(allowed))}"
        )


def _require_str(obj: dict[str, Any], key: str, where: str, allow_empty: bool = False) -> str:
    value = obj.get(key)
    if not isinstance(value, str):
        raise ValidationError(f"{where}: '{key}' must be a string")
    if not allow_empty and not value.strip():
        raise ValidationError(f"{where}: '{key}' must not be empty")
    return value


def _optional_str(obj: dict[str, Any], key: str, where: str) -> None:
    if key in obj and not isinstance(obj[key], str):
        raise ValidationError(f"{where}: '{key}' must be a string")


def _validate_common(block: dict[str, Any], where: str, extra: set[str]) -> None:
    _check_keys(block, {"type", "title", "subtitle", "span"} | extra, where)
    _optional_str(block, "title", where)
    _optional_str(block, "subtitle", where)
    if "span" in block:
        span = block["span"]
        if not _is_int(span) or not 1 <= span <= 4:
            raise ValidationError(f"{where}: 'span' must be an integer between 1 and 4")


def _validate_values_list(values: Any, where: str, pairs: bool = False) -> int:
    if not isinstance(values, list) or not values:
        raise ValidationError(f"{where}: 'values' must be a non-empty list")
    for index, item in enumerate(values):
        if pairs:
            if (
                not isinstance(item, (list, tuple))
                or len(item) != 2
                or not _is_number(item[0])
                or not _is_number(item[1])
            ):
                raise ValidationError(f"{where}: values[{index}] must be a [low, high] pair")
            if item[0] > item[1]:
                raise ValidationError(f"{where}: values[{index}] has low > high")
        elif not _is_number(item):
            raise ValidationError(f"{where}: values[{index}] must be a number")
    return len(values)


def _validate_labels(block: dict[str, Any], where: str) -> None:
    if "labels" not in block:
        return
    labels = block["labels"]
    if not isinstance(labels, list):
        raise ValidationError(f"{where}: 'labels' must be a list")
    for index, label in enumerate(labels):
        if isinstance(label, bool) or not isinstance(label, (str, int, float)):
            raise ValidationError(f"{where}: labels[{index}] must be a string or number")


def _validate_annotations(block: dict[str, Any], where: str, kind: str) -> None:
    if "annotations" not in block:
        return
    if kind not in ("line", "scatter"):
        raise ValidationError(f"{where}: 'annotations' is only valid for line and scatter charts")
    annotations = block["annotations"]
    if not isinstance(annotations, list):
        raise ValidationError(f"{where}: 'annotations' must be a list")
    for index, annotation in enumerate(annotations):
        item_where = f"{where}.annotations[{index}]"
        if not isinstance(annotation, dict):
            raise ValidationError(f"{item_where}: must be an object")
        _check_keys(annotation, {"label", "x", "y"}, item_where)
        _require_str(annotation, "label", item_where)
        if "x" not in annotation:
            raise ValidationError(f"{item_where}: 'x' is required")
        x_value = annotation["x"]
        if isinstance(x_value, str):
            if not x_value.strip():
                raise ValidationError(f"{item_where}: 'x' must not be empty")
        elif isinstance(x_value, int) and not isinstance(x_value, bool) and x_value >= 0:
            pass
        else:
            raise ValidationError(f"{item_where}: 'x' must be a label string or a non-negative integer")
        if "y" in annotation and not _is_number(annotation["y"]):
            raise ValidationError(f"{item_where}: 'y' must be a number")


def _validate_chart_items(block: dict[str, Any], where: str, kind: str) -> None:
    items = block["items"]
    if not isinstance(items, list) or not items:
        raise ValidationError(f"{where}: 'items' must be a non-empty list")
    for index, item in enumerate(items):
        item_where = f"{where}.items[{index}]"
        if not isinstance(item, dict):
            raise ValidationError(f"{item_where}: must be an object")
        if kind == "bar":
            _check_keys(item, {"label", "value", "tone"}, item_where)
            _require_str(item, "label", item_where)
            if not _is_number(item.get("value")):
                raise ValidationError(f"{item_where}: 'value' must be a number")
            if "tone" in item and item["tone"] not in TONES:
                raise ValidationError(f"{item_where}: 'tone' must be one of {', '.join(TONES)}")
        elif kind == "donut":
            _check_keys(item, {"label", "value"}, item_where)
            _require_str(item, "label", item_where)
            if not _is_number(item.get("value")) or item["value"] <= 0:
                raise ValidationError(f"{item_where}: 'value' must be a positive number")
        else:
            _check_keys(item, {"label", "value"}, item_where)
            _require_str(item, "label", item_where)
            if not _is_number(item.get("value")):
                raise ValidationError(f"{item_where}: 'value' must be a number")


def _validate_heatmap(block: dict[str, Any], where: str) -> None:
    for field in ("labels", "series", "items", "bins", "height", "target", "annotations", "stacked", "show_share"):
        if field in block:
            raise ValidationError(f"{where}: '{field}' is not valid for heatmap charts")
    rows = block.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValidationError(f"{where}: heatmap needs a non-empty 'rows' list")
    for index, row in enumerate(rows):
        if not isinstance(row, str) or not row.strip():
            raise ValidationError(f"{where}: rows[{index}] must be a non-empty string")
    columns = block.get("columns")
    if not isinstance(columns, list) or not columns:
        raise ValidationError(f"{where}: heatmap needs a non-empty 'columns' list")
    for index, column in enumerate(columns):
        if not isinstance(column, str) or not column.strip():
            raise ValidationError(f"{where}: columns[{index}] must be a non-empty string")
    values = block.get("values")
    if not isinstance(values, list) or len(values) != len(rows):
        raise ValidationError(f"{where}: 'values' must have one list per heatmap row")
    for row_index, row in enumerate(values):
        if not isinstance(row, list) or len(row) != len(columns):
            raise ValidationError(f"{where}: values[{row_index}] must have one number per column")
        for column_index, value in enumerate(row):
            if not _is_number(value):
                raise ValidationError(f"{where}: values[{row_index}][{column_index}] must be a number")


def _validate_donut(block: dict[str, Any], where: str) -> None:
    for field in ("series", "bins", "height", "target", "annotations", "stacked", "show_share"):
        if field in block:
            raise ValidationError(f"{where}: '{field}' is not valid for donut charts")
    if "items" in block:
        if "values" in block:
            raise ValidationError(f"{where}: use 'items' or 'values', not both")
        _validate_chart_items(block, where, "donut")
        return
    values = block.get("values")
    if values is None:
        raise ValidationError(f"{where}: donut needs 'items' or 'values'")
    _validate_values_list(values, where)
    for index, value in enumerate(values):
        if value <= 0:
            raise ValidationError(f"{where}: values[{index}] must be a positive number")
    if "labels" in block and len(block["labels"]) != len(values):
        raise ValidationError(
            f"{where}: 'labels' length {len(block['labels'])} does not match values length {len(values)}"
        )


def _validate_chart(block: dict[str, Any], where: str) -> None:
    _validate_common(
        block,
        where,
        {
            "kind",
            "labels",
            "series",
            "values",
            "items",
            "bins",
            "height",
            "target",
            "annotations",
            "stacked",
            "show_share",
            "rows",
            "columns",
        },
    )
    kind = block.get("kind")
    if kind not in CHART_KINDS:
        raise ValidationError(f"{where}: 'kind' must be one of {', '.join(CHART_KINDS)}")
    _validate_labels(block, where)

    if kind == "heatmap":
        _validate_heatmap(block, where)
        return
    if kind == "donut":
        _validate_donut(block, where)
        return
    if "rows" in block or "columns" in block:
        raise ValidationError(f"{where}: 'rows' and 'columns' are only valid for heatmap charts")

    if "target" in block:
        if kind not in ("line", "scatter", "bar"):
            raise ValidationError(f"{where}: 'target' is only valid for line, bar and scatter charts")
        if not _is_number(block["target"]):
            raise ValidationError(f"{where}: 'target' must be a number")
    _validate_annotations(block, where, kind)
    if "stacked" in block:
        if kind != "bar":
            raise ValidationError(f"{where}: 'stacked' is only valid for bar charts")
        if not isinstance(block["stacked"], bool):
            raise ValidationError(f"{where}: 'stacked' must be true or false")
    if "show_share" in block:
        if kind != "bar":
            raise ValidationError(f"{where}: 'show_share' is only valid for bar charts")
        if not isinstance(block["show_share"], bool):
            raise ValidationError(f"{where}: 'show_share' must be true or false")

    pairs = kind == "range"
    series = block.get("series")
    values = block.get("values")
    items = block.get("items")
    if series is not None and values is not None:
        raise ValidationError(f"{where}: use 'series' or 'values', not both")

    lengths: list[int] = []
    if series is not None:
        if not isinstance(series, list) or not series:
            raise ValidationError(f"{where}: 'series' must be a non-empty list")
        for index, entry in enumerate(series):
            entry_where = f"{where}.series[{index}]"
            if not isinstance(entry, dict):
                raise ValidationError(f"{entry_where}: must be an object")
            _check_keys(entry, {"name", "values"}, entry_where)
            _optional_str(entry, "name", entry_where)
            if "values" not in entry:
                raise ValidationError(f"{entry_where}: 'values' is required")
            lengths.append(_validate_values_list(entry["values"], entry_where, pairs))
    elif values is not None:
        lengths.append(_validate_values_list(values, where, pairs))
    elif items is None:
        raise ValidationError(f"{where}: 'series', 'values' or 'items' is required")

    if items is not None:
        if kind not in ("waterfall", "bar"):
            raise ValidationError(f"{where}: 'items' is only valid for bar and waterfall charts")
        if series is not None or values is not None:
            raise ValidationError(f"{where}: use 'items' or 'values', not both")
        _validate_chart_items(block, where, kind)
    elif kind == "waterfall":
        if values is None:
            raise ValidationError(f"{where}: waterfall needs 'values' or 'items'")
        if "labels" in block and len(block["labels"]) != lengths[0]:
            raise ValidationError(f"{where}: 'labels' length must match 'values'")

    if kind == "bar" and block.get("stacked"):
        if series is None:
            raise ValidationError(f"{where}: 'stacked' needs 'series'")
        for index, entry in enumerate(block["series"]):
            for value_index, value in enumerate(entry["values"]):
                if value < 0:
                    raise ValidationError(
                        f"{where}: series[{index}].values[{value_index}] must not be negative for stacked bars"
                    )

    if "labels" in block and lengths:
        label_count = len(block["labels"])
        for index, length in enumerate(lengths):
            if length != label_count:
                subject = "values" if series is None else f"series[{index}].values"
                raise ValidationError(
                    f"{where}: {subject} length {length} does not match labels length {label_count}"
                )

    if "bins" in block:
        if kind != "histogram":
            raise ValidationError(f"{where}: 'bins' is only valid for histogram charts")
        if not _is_int(block["bins"]):
            raise ValidationError(f"{where}: 'bins' must be an integer")
        if not 2 <= block["bins"] <= 20:
            raise ValidationError(f"{where}: 'bins' must be between 2 and 20")
    if "height" in block:
        if not _is_int(block["height"]):
            raise ValidationError(f"{where}: 'height' must be an integer")
        if not 3 <= block["height"] <= 20:
            raise ValidationError(f"{where}: 'height' must be between 3 and 20")


def _validate_columns(block: dict[str, Any], where: str) -> list[str]:
    columns = block.get("columns")
    if not isinstance(columns, list) or not columns:
        raise ValidationError(f"{where}: 'columns' must be a non-empty list")
    keys: list[str] = []
    for index, column in enumerate(columns):
        col_where = f"{where}.columns[{index}]"
        if not isinstance(column, dict):
            raise ValidationError(f"{col_where}: must be an object")
        _check_keys(column, {"key", "label", "align", "type", "group", "max"}, col_where)
        key = _require_str(column, "key", col_where)
        if key in keys:
            raise ValidationError(f"{col_where}: duplicate key '{key}'")
        keys.append(key)
        _optional_str(column, "label", col_where)
        _optional_str(column, "group", col_where)
        if "align" in column and column["align"] not in ALIGNMENTS:
            raise ValidationError(f"{col_where}: 'align' must be one of {', '.join(ALIGNMENTS)}")
        if "type" in column and column["type"] not in TABLE_TYPES:
            raise ValidationError(f"{col_where}: 'type' must be one of {', '.join(TABLE_TYPES)}")
        if "max" in column:
            if column.get("type") != "bar":
                raise ValidationError(f"{col_where}: 'max' is only valid for bar columns")
            if not _is_number(column["max"]) or column["max"] <= 0:
                raise ValidationError(f"{col_where}: 'max' must be a positive number")
    return keys


def _validate_cell_value(column_type: str, value: Any, where: str) -> None:
    if value is None:
        return
    if column_type == "sparkline":
        if not isinstance(value, list) or not value:
            raise ValidationError(f"{where}: must be a non-empty list of numbers")
        for index, item in enumerate(value):
            if not _is_number(item):
                raise ValidationError(f"{where}[{index}]: must be a number")
        return
    if not isinstance(value, (str, int, float, bool)):
        raise ValidationError(f"{where}: must be a scalar value")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValidationError(f"{where}: must be finite")


def _validate_table(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"columns", "rows", "totals", "max_rows", "total_label"})
    columns = block.get("columns")
    keys = _validate_columns(block, where)
    column_types = {column["key"]: column.get("type", "text") for column in columns}
    key_set = set(keys)
    rows = block.get("rows")
    if not isinstance(rows, list):
        raise ValidationError(f"{where}: 'rows' must be a list")
    for index, row in enumerate(rows):
        row_where = f"{where}.rows[{index}]"
        if not isinstance(row, dict):
            raise ValidationError(f"{row_where}: must be an object")
        unknown = sorted(set(row) - key_set)
        if unknown:
            raise ValidationError(
                f"{row_where}: unknown column(s): {', '.join(unknown)}"
            )
        for key, value in row.items():
            _validate_cell_value(column_types[key], value, f"{row_where}.{key}")
    if "totals" in block:
        totals = block["totals"]
        if not isinstance(totals, dict):
            raise ValidationError(f"{where}: 'totals' must be an object")
        unknown = sorted(set(totals) - key_set)
        if unknown:
            raise ValidationError(f"{where}: totals has unknown column(s): {', '.join(unknown)}")
        for key, value in totals.items():
            _validate_cell_value(column_types[key], value, f"{where}.totals.{key}")
    if "max_rows" in block:
        value = block["max_rows"]
        if not _is_int(value) or not 1 <= value <= 1000:
            raise ValidationError(f"{where}: 'max_rows' must be an integer between 1 and 1000")
    _optional_str(block, "total_label", where)


def _validate_object_list(
    block: dict[str, Any],
    key: str,
    where: str,
    allowed: set[str],
    required: tuple[str, ...],
) -> list[dict[str, Any]]:
    items = block.get(key)
    if not isinstance(items, list) or not items:
        raise ValidationError(f"{where}: '{key}' must be a non-empty list")
    for index, item in enumerate(items):
        item_where = f"{where}.{key}[{index}]"
        if not isinstance(item, dict):
            raise ValidationError(f"{item_where}: must be an object")
        _check_keys(item, allowed, item_where)
        for field in required:
            _require_str(item, field, item_where)
        for field in allowed - set(required):
            _optional_str(item, field, item_where)
    return items


def _validate_timeline(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"items"})
    _validate_object_list(block, "items", where, {"date", "title", "detail"}, ("title",))


def _validate_photos(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"items"})
    _validate_object_list(block, "items", where, {"title", "credit", "url"}, ("title", "url"))


def _validate_flow(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"steps", "edges"})
    steps = block.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValidationError(f"{where}: 'steps' must be a non-empty list")
    ids: list[str] = []
    for index, step in enumerate(steps):
        step_where = f"{where}.steps[{index}]"
        if not isinstance(step, dict):
            raise ValidationError(f"{step_where}: must be an object")
        _check_keys(step, {"id", "label", "detail"}, step_where)
        _require_str(step, "label", step_where)
        _optional_str(step, "id", step_where)
        _optional_str(step, "detail", step_where)
        step_id = step.get("id") or str(index)
        if not step_id.strip():
            raise ValidationError(f"{step_where}: 'id' must not be empty")
        if step_id in ids:
            raise ValidationError(f"{step_where}: duplicate id '{step_id}'")
        ids.append(step_id)
    if "edges" in block:
        edges = block["edges"]
        if not isinstance(edges, list):
            raise ValidationError(f"{where}: 'edges' must be a list")
        for index, edge in enumerate(edges):
            edge_where = f"{where}.edges[{index}]"
            if not isinstance(edge, dict):
                raise ValidationError(f"{edge_where}: must be an object")
            _check_keys(edge, {"from", "to", "label"}, edge_where)
            for field in ("from", "to"):
                value = _require_str(edge, field, edge_where)
                if value not in ids:
                    raise ValidationError(
                        f"{edge_where}: unknown step id '{value}'"
                    )
            _optional_str(edge, "label", edge_where)


def _validate_progress_item(item: dict[str, Any], where: str, allowed: set[str]) -> None:
    _check_keys(item, allowed, where)
    _require_str(item, "label", where)
    if not _is_number(item.get("value")):
        raise ValidationError(f"{where}: 'value' must be a number")
    if "max" in item:
        maximum = item["max"]
        if not _is_number(maximum) or maximum <= 0:
            raise ValidationError(f"{where}: 'max' must be a positive number")
    if "kind" in item and item["kind"] not in PROGRESS_KINDS:
        raise ValidationError(f"{where}: 'kind' must be one of {', '.join(PROGRESS_KINDS)}")


def _validate_progress(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"items", "label", "value", "max", "kind"})
    if "items" in block:
        for extra in ("label", "value", "max", "kind"):
            if extra in block:
                raise ValidationError(f"{where}: use 'items' or '{extra}', not both")
        items = block["items"]
        if not isinstance(items, list) or not items:
            raise ValidationError(f"{where}: 'items' must be a non-empty list")
        for index, item in enumerate(items):
            item_where = f"{where}.items[{index}]"
            if not isinstance(item, dict):
                raise ValidationError(f"{item_where}: must be an object")
            _validate_progress_item(item, item_where, {"label", "value", "max", "kind"})
    else:
        _validate_progress_item(
            block,
            where,
            {"type", "title", "subtitle", "span", "label", "value", "max", "kind"},
        )


def _validate_tiles(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"items"})
    items = block.get("items")
    if not isinstance(items, list) or not items:
        raise ValidationError(f"{where}: 'items' must be a non-empty list")
    for index, item in enumerate(items):
        item_where = f"{where}.items[{index}]"
        if not isinstance(item, dict):
            raise ValidationError(f"{item_where}: must be an object")
        _check_keys(item, {"label", "value", "detail", "tone", "sparkline", "progress"}, item_where)
        _require_str(item, "label", item_where)
        value = item.get("value")
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise ValidationError(f"{item_where}: 'value' must be a string or number")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValidationError(f"{item_where}: 'value' must be finite")
        _optional_str(item, "detail", item_where)
        if "tone" in item and item["tone"] not in TONES:
            raise ValidationError(f"{item_where}: 'tone' must be one of {', '.join(TONES)}")
        if "sparkline" in item:
            sparkline = item["sparkline"]
            if not isinstance(sparkline, list) or not sparkline:
                raise ValidationError(f"{item_where}: 'sparkline' must be a non-empty list of numbers")
            for number_index, number in enumerate(sparkline):
                if not _is_number(number):
                    raise ValidationError(f"{item_where}: sparkline[{number_index}] must be a number")
        if "progress" in item:
            if not _is_number(item["progress"]) or not 0 <= item["progress"] <= 100:
                raise ValidationError(f"{item_where}: 'progress' must be a number between 0 and 100")


def _validate_sources(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"items"})
    _validate_object_list(block, "items", where, {"title", "url", "note"}, ("title", "url"))


def _validate_mermaid(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"source"})
    _require_str(block, "source", where)


def _validate_text(block: dict[str, Any], where: str) -> None:
    _validate_common(block, where, {"body", "style", "action"})
    _require_str(block, "body", where, allow_empty=True)
    _optional_str(block, "action", where)
    if "style" in block and block["style"] not in TEXT_STYLES:
        raise ValidationError(f"{where}: 'style' must be one of {', '.join(TEXT_STYLES)}")


_VALIDATORS = {
    "chart": _validate_chart,
    "table": _validate_table,
    "timeline": _validate_timeline,
    "photos": _validate_photos,
    "flow": _validate_flow,
    "progress": _validate_progress,
    "tiles": _validate_tiles,
    "sources": _validate_sources,
    "mermaid": _validate_mermaid,
    "text": _validate_text,
}


def validate_block(block: Any, index: int | None = None) -> None:
    """Validate one block against the gentui schema."""
    where = "block" if index is None else f"blocks[{index}]"
    if not isinstance(block, dict):
        raise ValidationError(f"{where}: must be an object")
    block_type = block.get("type")
    if block_type not in _VALIDATORS:
        raise ValidationError(
            f"{where}: 'type' must be one of {', '.join(BLOCK_TYPES)}"
        )
    _VALIDATORS[block_type](block, where)


def validate_document(data: Any) -> dict[str, Any]:
    """Validate a single block or a board and return it unchanged."""
    if not isinstance(data, dict):
        raise ValidationError("input must be a JSON object")
    if "blocks" in data:
        _check_keys(data, {"title", "subtitle", "blocks", "layout"}, "board")
        _optional_str(data, "title", "board")
        _optional_str(data, "subtitle", "board")
        layout = data.get("layout")
        columns = 1
        if layout is not None:
            if not isinstance(layout, dict):
                raise ValidationError("board: 'layout' must be an object")
            _check_keys(layout, {"columns"}, "board.layout")
            if "columns" in layout:
                value = layout["columns"]
                if not _is_int(value) or value not in LAYOUT_COLUMNS:
                    raise ValidationError(
                        "board.layout: 'columns' must be an integer between 1 and 4"
                    )
                columns = value
        blocks = data["blocks"]
        if not isinstance(blocks, list) or not blocks:
            raise ValidationError("board: 'blocks' must be a non-empty list")
        for index, block in enumerate(blocks):
            validate_block(block, index)
            if isinstance(block, dict) and "span" in block and block["span"] > columns:
                raise ValidationError(
                    f"blocks[{index}]: 'span' {block['span']} exceeds layout columns {columns}"
                )
        return data
    if "type" in data:
        validate_block(data)
        return data
    raise ValidationError("input must have a 'type' field or a 'blocks' list")
