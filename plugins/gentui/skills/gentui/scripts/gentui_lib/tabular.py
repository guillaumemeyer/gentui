"""Parse CSV and Markdown tables into gentui blocks."""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from .schema import ValidationError

MARKDOWN_SEPARATOR_RE = re.compile(
    r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$"
)
INT_RE = re.compile(r"^[+-]?\d+$")
FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")
GROUPED_RE = re.compile(r"^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$")


def detect_format(raw: str) -> str:
    """Detect JSON, Markdown table or CSV from input text."""
    stripped = raw.lstrip()
    if stripped.startswith("{") or stripped.startswith("["):
        return "json"
    lines = [line for line in raw.splitlines() if line.strip()]
    if len(lines) >= 2 and "|" in lines[0] and MARKDOWN_SEPARATOR_RE.match(lines[1]):
        return "markdown"
    if len(lines) >= 2 and ("\t" in lines[0] or "," in lines[0] or ";" in lines[0]):
        return "csv"
    return "json"


def _parse_number(text: str) -> Any:
    cleaned = text.strip()
    if not cleaned:
        return ""
    if GROUPED_RE.fullmatch(cleaned):
        cleaned = cleaned.replace(",", "")
        if "." in cleaned:
            number = float(cleaned)
            return int(number) if number.is_integer() else number
        return int(cleaned)
    if INT_RE.fullmatch(cleaned):
        digits = cleaned.lstrip("+-")
        if len(digits) > 1 and digits.startswith("0"):
            return cleaned
        return int(cleaned)
    if FLOAT_RE.fullmatch(cleaned):
        try:
            number = float(cleaned)
        except ValueError:
            return cleaned
        if number.is_integer() and "." not in cleaned and "e" not in cleaned.lower():
            return int(number)
        return number
    return cleaned


def _split_markdown_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    placeholder = "\x00PIPE\x00"
    stripped = stripped.replace("\\|", placeholder)
    return [cell.replace(placeholder, "|").strip() for cell in stripped.split("|")]


def _unique_headers(headers: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    result: list[str] = []
    for index, raw in enumerate(headers):
        header = raw.strip() or f"Column {index + 1}"
        if header in seen:
            seen[header] += 1
            header = f"{header} ({seen[header]})"
        else:
            seen[header] = 1
        result.append(header)
    return result


def _build_table_block(
    headers: list[str],
    records: list[list[str]],
    aligns: list[str | None] | None,
    title: str | None,
) -> dict[str, Any]:
    headers = _unique_headers(headers)
    values: list[list[Any]] = []
    for record in records:
        padded = (record + [""] * len(headers))[: len(headers)]
        values.append([_parse_number(cell) for cell in padded])
    columns: list[dict[str, Any]] = []
    for index, header in enumerate(headers):
        column_values = [row[index] for row in values if row[index] != ""]
        numeric = bool(column_values) and all(
            isinstance(value, (int, float)) and not isinstance(value, bool)
            for value in column_values
        )
        column: dict[str, Any] = {"key": header, "label": header}
        column["type"] = "number" if numeric else "text"
        if aligns and index < len(aligns) and aligns[index]:
            column["align"] = aligns[index]
        columns.append(column)
    rows = [
        {headers[index]: row[index] for index in range(len(headers))}
        for row in values
    ]
    block: dict[str, Any] = {"type": "table", "columns": columns, "rows": rows}
    if title:
        block["title"] = title
    return block


def parse_csv(raw: str, title: str | None = None) -> dict[str, Any]:
    """Convert CSV text into a gentui table block."""
    sample = "\n".join(line for line in raw.splitlines() if line.strip())[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(raw), dialect)
    records = [row for row in reader if any(cell.strip() for cell in row)]
    if not records:
        raise ValidationError("CSV input is empty")
    headers = [cell.strip() for cell in records[0]]
    if len(headers) < 1:
        raise ValidationError("CSV input needs a header row")
    return _build_table_block(headers, records[1:], None, title)


def parse_markdown_table(raw: str, title: str | None = None) -> dict[str, Any]:
    """Convert a Markdown pipe table into a gentui table block."""
    lines = [line for line in raw.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValidationError("Markdown table needs a header and a separator row")
    headers = _split_markdown_row(lines[0])
    separator = _split_markdown_row(lines[1])
    aligns: list[str | None] = []
    for cell in separator:
        left = cell.startswith(":")
        right = cell.endswith(":")
        if left and right:
            aligns.append("center")
        elif right:
            aligns.append("right")
        elif left:
            aligns.append("left")
        else:
            aligns.append(None)
    records = [_split_markdown_row(line) for line in lines[2:] if "|" in line]
    return _build_table_block(headers, records, aligns, title)


def parse_tabular(raw: str, title: str | None = None) -> dict[str, Any]:
    """Parse CSV or Markdown table input into a table block."""
    fmt = detect_format(raw)
    if fmt == "markdown":
        return parse_markdown_table(raw, title)
    if fmt == "csv":
        return parse_csv(raw, title)
    raise ValidationError("could not detect a CSV or Markdown table")


def _find_column(block: dict[str, Any], name: str, where: str) -> dict[str, Any]:
    for column in block["columns"]:
        if column["key"] == name or column.get("label") == name:
            return column
    choices = ", ".join(column["key"] for column in block["columns"])
    raise ValidationError(f"{where}: unknown column '{name}'. Available: {choices}")


def table_to_chart(
    block: dict[str, Any],
    kind: str,
    x: str,
    ys: list[str],
    title: str | None = None,
) -> dict[str, Any]:
    """Build a chart block from a table block using x and y columns."""
    if not ys:
        raise ValidationError("--chart needs at least one --y column")
    if kind not in ("bar", "line", "scatter", "donut"):
        raise ValidationError("--chart from columns supports bar, line, scatter and donut")
    if kind == "donut" and len(ys) > 1:
        raise ValidationError("donut charts take a single --y column")
    x_column = _find_column(block, x, "--x")
    y_columns = [_find_column(block, y, "--y") for y in ys]
    rows = block["rows"]
    if not rows:
        raise ValidationError("table has no rows to chart")
    labels = [row.get(x_column["key"]) for row in rows]
    labels = [value if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value or "") for value in labels]
    series_values: list[list[float]] = []
    for column in y_columns:
        values: list[float] = []
        for row_index, row in enumerate(rows):
            value = row.get(column["key"])
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValidationError(
                    f"--y column '{column['key']}' must be numeric (row {row_index + 1} has {value!r})"
                )
            values.append(value)
        series_values.append(values)
    chart: dict[str, Any]
    if kind == "donut":
        chart = {
            "type": "chart",
            "kind": "donut",
            "items": [
                {"label": str(label), "value": value}
                for label, value in zip(labels, series_values[0])
            ],
        }
    elif len(series_values) == 1:
        chart = {
            "type": "chart",
            "kind": kind,
            "labels": labels,
            "values": series_values[0],
        }
    else:
        chart = {
            "type": "chart",
            "kind": kind,
            "labels": labels,
            "series": [
                {"name": column["key"], "values": values}
                for column, values in zip(y_columns, series_values)
            ],
        }
    if title:
        chart["title"] = title
    return chart
