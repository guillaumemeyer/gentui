"""Box-drawn table renderer."""

from __future__ import annotations

from typing import Any

from .canvas import EMOJI_DOWN, EMOJI_NEUTRAL, EMOJI_UP
from .width import display_width, pad, sanitize, truncate, wrap_text


def _format_number(value: int | float) -> str:
    if isinstance(value, int):
        return f"{value:,}"
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def _format_value(value: Any, column_type: str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if column_type == "number" and isinstance(value, (int, float)):
        return _format_number(value)
    return sanitize(value).replace("\n", " ")


def _natural_align(column: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    if "align" in column:
        return column["align"]
    if column.get("type") == "number":
        return "right"
    values = [row.get(column["key"]) for row in rows if row.get(column["key"]) is not None]
    numeric = bool(values) and all(
        isinstance(value, (int, float)) and not isinstance(value, bool) for value in values
    )
    return "right" if numeric else "left"


def render_table(
    block: dict[str, Any], width: int, ascii_mode: bool = False, emoji: bool = True
) -> list[str]:
    """Render a table block as box-drawn lines."""
    width = max(4, width)
    columns: list[dict[str, Any]] = list(block["columns"])
    all_rows: list[dict[str, Any]] = list(block["rows"])
    max_rows = int(block.get("max_rows", 20))
    hidden_rows = max(0, len(all_rows) - max_rows)
    rows = all_rows[:max_rows]
    totals = block.get("totals")
    total_label = sanitize(block.get("total_label", "Total"))

    ellipsis = "..." if ascii_mode else "…"
    hidden_columns = 0

    def min_table_width(count: int) -> int:
        return count * 3 + 1 + count

    while len(columns) > 1 and min_table_width(len(columns)) > width:
        columns.pop()
        hidden_columns += 1
    if len(columns) == 1 and min_table_width(1) > width:
        # Extreme narrow width: render a plain list of values.
        lines: list[str] = []
        column = columns[0]
        for row in rows:
            lines.append(truncate(_format_value(row.get(column["key"]), column.get("type")), width, ellipsis))
        if totals:
            lines.append(truncate(total_label + ": " + _format_value(totals.get(column["key"]), column.get("type")), width, ellipsis))
        if hidden_rows:
            lines.append(truncate(f"... {hidden_rows} more rows", width, ellipsis))
        return lines or [""]

    headers = [
        sanitize(column.get("label") or column["key"]).replace("\n", " ") for column in columns
    ]
    aligns = [_natural_align(column, rows) for column in columns]
    formatted_rows = [
        [_format_value(row.get(column["key"]), column.get("type")) for column in columns]
        for row in rows
    ]
    formatted_totals: list[str] | None = None
    if isinstance(totals, dict):
        formatted_totals = [
            _format_value(totals.get(column["key"]), column.get("type")) for column in columns
        ]
        if not formatted_totals[0] and total_label:
            formatted_totals[0] = total_label

    use_emoji = emoji and not ascii_mode

    def tone_emoji(text: str) -> str:
        if text.startswith("▲ "):
            return EMOJI_UP + " " + text[2:]
        if text.startswith("▼ "):
            return EMOJI_DOWN + " " + text[2:]
        if text.startswith("• "):
            return EMOJI_NEUTRAL + " " + text[2:]
        return text

    if use_emoji:
        formatted_rows = [[tone_emoji(cell) for cell in row] for row in formatted_rows]
        if formatted_totals is not None:
            formatted_totals = [tone_emoji(cell) for cell in formatted_totals]

    natural: list[int] = []
    for index, header in enumerate(headers):
        values = [display_width(header)]
        values.extend(display_width(row[index]) for row in formatted_rows)
        if formatted_totals is not None:
            values.append(display_width(formatted_totals[index]))
        natural.append(max(1, max(values)))

    count = len(columns)
    available = width - (3 * count + 1)
    min_width = 3 if available >= 3 * count else 1
    widths = [min(natural[i], max(min_width, 1)) for i in range(count)]
    # Grow columns with their content, capped by natural width.
    remaining = available - sum(widths)
    if remaining > 0:
        for index in range(count):
            extra = min(remaining, natural[index] - widths[index])
            if extra > 0:
                widths[index] += extra
                remaining -= extra
            if remaining <= 0:
                break
    # Shrink the widest columns until the table fits.
    while sum(widths) > available:
        candidates = [i for i in range(count) if widths[i] > 1]
        if not candidates:
            break
        widest = max(candidates, key=lambda i: (widths[i], -i))
        widths[widest] -= 1

    def border(left: str, mid: str, right: str, horizontal: str) -> str:
        return left + mid.join(horizontal * (w + 2) for w in widths) + right

    def render_row(cells: list[str]) -> str:
        parts = []
        for index, cell in enumerate(cells):
            clipped = truncate(cell, widths[index], ellipsis)
            padded = " " + pad(clipped, widths[index], aligns[index]) + " "
            parts.append(padded)
        bar = "|" if ascii_mode else "│"
        return bar + bar.join(parts) + bar

    if ascii_mode:
        top = border("+", "+", "+", "-")
        mid = border("+", "+", "+", "-")
        bottom = border("+", "+", "+", "-")
    else:
        top = border("┌", "┬", "┐", "─")
        mid = border("├", "┼", "┤", "─")
        bottom = border("└", "┴", "┘", "─")

    lines: list[str] = [
        top,
        render_row(headers),
        mid,
    ]
    for row in formatted_rows:
        lines.append(render_row(row))
    if formatted_totals is not None:
        lines.append(mid)
        lines.append(render_row(formatted_totals))
    lines.append(bottom)

    if hidden_rows:
        lines.extend(wrap_text(f"... {hidden_rows} more rows", width))
    if hidden_columns:
        lines.extend(wrap_text(f"... {hidden_columns} columns hidden", width))
    return lines
