"""Box-drawn table renderer."""

from __future__ import annotations

from typing import Any

from .canvas import EMOJI_DOWN, EMOJI_EMPTY, EMOJI_FILL, EMOJI_NEUTRAL, EMOJI_UP, EMOJI_WARN
from .theme import Theme
from .width import display_width, pad, sanitize, truncate, wrap_text

TABLE_TYPES = ("text", "number", "delta", "status", "bar", "sparkline", "badge")

STATUS_TONES = {
    "ok": "up",
    "pass": "up",
    "passed": "up",
    "done": "up",
    "success": "up",
    "active": "up",
    "yes": "up",
    "complete": "up",
    "completed": "up",
    "healthy": "up",
    "warn": "warn",
    "warning": "warn",
    "pending": "warn",
    "in progress": "warn",
    "review": "warn",
    "degraded": "warn",
    "fail": "down",
    "failed": "down",
    "error": "down",
    "blocked": "down",
    "no": "down",
    "critical": "down",
    "offline": "down",
    "down": "down",
    "neutral": "neutral",
    "idle": "neutral",
    "todo": "neutral",
    "new": "neutral",
    "draft": "neutral",
    "unknown": "neutral",
}

TONE_EMOJI = {"up": EMOJI_UP, "down": EMOJI_DOWN, "warn": EMOJI_WARN, "neutral": EMOJI_NEUTRAL}
TONE_GLYPH = {"up": "▲", "down": "▼", "warn": "!", "neutral": "•"}
TONE_GLYPH_ASCII = {"up": "^", "down": "v", "warn": "!", "neutral": "-"}
SPARK_CHARS = "▁▂▃▄▅▆▇█"
SPARK_ASCII = "_.-~^*#@"
BAR_GLYPH_CELLS = 10
BAR_EMOJI_SEGMENTS = 5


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


def _delta_tone(text: str, value: Any = None) -> str:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value > 0:
            return "up"
        if value < 0:
            return "down"
        return "neutral"
    clean = text.strip()
    if clean.startswith(("▲", "+")) or clean.lower() in ("up", "increase", "gain", "rise"):
        return "up"
    if clean.startswith(("▼", "-")) or clean.lower() in ("down", "decrease", "loss", "drop"):
        return "down"
    return "neutral"


def _strip_tone_prefix(text: str) -> str:
    for prefix in ("▲ ", "▼ ", "• ", "^ ", "v ", "- ", "! "):
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


def _tone_marker(tone: str, ascii_mode: bool, emoji: bool) -> str:
    if emoji and not ascii_mode:
        return TONE_EMOJI[tone]
    return TONE_GLYPH_ASCII[tone] if ascii_mode else TONE_GLYPH[tone]


def _format_delta(value: Any, ascii_mode: bool, emoji: bool) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        tone = _delta_tone("", value)
        text = _format_number(value)
        if value > 0:
            text = "+" + text
        return f"{_tone_marker(tone, ascii_mode, emoji)} {text}"
    text = sanitize(value).replace("\n", " ").strip()
    tone = _delta_tone(text)
    clean = _strip_tone_prefix(text)
    return f"{_tone_marker(tone, ascii_mode, emoji)} {clean}"


def _format_status(value: Any, ascii_mode: bool, emoji: bool) -> str:
    if value is None:
        return ""
    text = sanitize(value).replace("\n", " ").strip()
    tone = STATUS_TONES.get(text.lower(), "neutral")
    return f"{_tone_marker(tone, ascii_mode, emoji)} {text}"


def _format_badge(value: Any, ascii_mode: bool) -> str:
    if value is None:
        return ""
    text = sanitize(value).replace("\n", " ").strip()
    if not text:
        return ""
    if ascii_mode:
        return f"[{text}]"
    return f"▐ {text} ▌"


def _format_bar(value: Any, column: dict[str, Any], maximum: float, ascii_mode: bool, emoji: bool) -> str:
    if value is None:
        return ""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return _format_value(value, "text")
    fraction = 0.0 if maximum <= 0 else max(0.0, min(1.0, abs(float(value)) / maximum))
    if emoji and not ascii_mode:
        filled = round(fraction * BAR_EMOJI_SEGMENTS)
        bar = EMOJI_FILL * filled + EMOJI_EMPTY * (BAR_EMOJI_SEGMENTS - filled)
    else:
        filled = round(fraction * BAR_GLYPH_CELLS)
        fill = "#" if ascii_mode else "█"
        empty = "." if ascii_mode else "░"
        bar = fill * filled + empty * (BAR_GLYPH_CELLS - filled)
    return f"{bar} {_format_number(value)}"


def _format_sparkline(value: Any, ascii_mode: bool, max_cells: int = 24) -> str:
    if value is None:
        return ""
    if not isinstance(value, list):
        return sanitize(value)
    chars = SPARK_ASCII if ascii_mode else SPARK_CHARS
    numbers = [float(item) for item in value]
    if not numbers:
        return ""
    if len(numbers) > max_cells:
        step = (len(numbers) - 1) / max(1, max_cells - 1)
        numbers = [numbers[round(index * step)] for index in range(max_cells)]
    low, high = min(numbers), max(numbers)
    if high == low:
        return chars[len(chars) // 2] * len(numbers)
    return "".join(
        chars[min(len(chars) - 1, int((item - low) / (high - low) * (len(chars) - 1) + 0.5))]
        for item in numbers
    )


def _format_cell(
    value: Any,
    column: dict[str, Any],
    maximum: float,
    ascii_mode: bool,
    emoji: bool,
    total: bool = False,
) -> str:
    column_type = column.get("type", "text")
    if column_type == "delta":
        return _format_delta(value, ascii_mode, emoji)
    if column_type == "status":
        return _format_status(value, ascii_mode, emoji)
    if column_type == "badge":
        return _format_badge(value, ascii_mode)
    if column_type == "sparkline":
        if isinstance(value, list):
            return _format_sparkline(value, ascii_mode)
        return _format_value(value, "number")
    if column_type == "bar":
        if total:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return _format_number(value)
            return _format_value(value, "text")
        return _format_bar(value, column, maximum, ascii_mode, emoji)
    return _format_value(value, column_type)


def _column_max(column: dict[str, Any], rows: list[dict[str, Any]]) -> float:
    if isinstance(column.get("max"), (int, float)) and column["max"] > 0:
        return float(column["max"])
    values = []
    for row in rows:
        value = row.get(column["key"])
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values.append(abs(float(value)))
    return max(values) if values else 0.0


def _natural_align(column: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    if "align" in column:
        return column["align"]
    column_type = column.get("type")
    if column_type == "number":
        return "right"
    if column_type in ("delta", "status", "bar", "sparkline", "badge"):
        return "left"
    values = [row.get(column["key"]) for row in rows if row.get(column["key"]) is not None]
    numeric = bool(values) and all(
        isinstance(value, (int, float)) and not isinstance(value, bool) for value in values
    )
    return "right" if numeric else "left"


def render_table(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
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
            lines.append(
                truncate(
                    _format_cell(row.get(column["key"]), column, _column_max(column, rows), ascii_mode, emoji),
                    width,
                    ellipsis,
                )
            )
        if totals:
            lines.append(
                truncate(
                    total_label
                    + ": "
                    + _format_cell(totals.get(column["key"]), column, _column_max(column, rows), ascii_mode, emoji, total=True),
                    width,
                    ellipsis,
                )
            )
        if hidden_rows:
            lines.append(truncate(f"{ellipsis} {hidden_rows} more rows", width, ellipsis))
        return lines or [""]

    headers = [
        sanitize(column.get("label") or column["key"]).replace("\n", " ") for column in columns
    ]
    aligns = [_natural_align(column, rows) for column in columns]
    maxima = [_column_max(column, all_rows) for column in columns]
    formatted_rows = [
        [
            _format_cell(row.get(column["key"]), column, maxima[index], ascii_mode, emoji)
            for index, column in enumerate(columns)
        ]
        for row in rows
    ]
    formatted_totals: list[str] | None = None
    if isinstance(totals, dict):
        formatted_totals = [
            _format_cell(
                totals.get(column["key"]),
                column,
                maxima[index],
                ascii_mode,
                emoji,
                total=True,
            )
            for index, column in enumerate(columns)
        ]
        if not formatted_totals[0] and total_label:
            formatted_totals[0] = total_label

    use_emoji = emoji and not ascii_mode
    if use_emoji:
        def tone_emoji(text: str) -> str:
            if text.startswith("▲ "):
                return EMOJI_UP + " " + text[2:]
            if text.startswith("▼ "):
                return EMOJI_DOWN + " " + text[2:]
            if text.startswith("• "):
                return EMOJI_NEUTRAL + " " + text[2:]
            return text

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
        line = left + mid.join(horizontal * (w + 2) for w in widths) + right
        return theme.paint("border", line) if theme is not None else line

    def render_row(cells: list[str], role: str | None = None) -> str:
        bar = "|" if ascii_mode else "│"
        styled_bar = theme.paint("border", bar) if theme is not None else bar
        parts = []
        for index, cell in enumerate(cells):
            clipped = truncate(cell, widths[index], ellipsis)
            padded = " " + pad(clipped, widths[index], aligns[index]) + " "
            parts.append(padded)
        line = styled_bar + styled_bar.join(parts) + styled_bar
        if theme is not None and role is not None:
            line = theme.paint(role, line)
        return line

    if ascii_mode:
        top = border("+", "+", "+", "-")
        mid = border("+", "+", "+", "-")
        bottom = border("+", "+", "+", "-")
        double = border("+", "+", "+", "=")
    else:
        top = border("┌", "┬", "┐", "─")
        mid = border("├", "┼", "┤", "─")
        bottom = border("└", "┴", "┘", "─")
        double = border("╞", "╪", "╡", "═")

    lines: list[str] = [top]
    has_groups = any(column.get("group") for column in columns)
    if has_groups:
        groups: list[tuple[str, int, int]] = []
        for index, column in enumerate(columns):
            name = sanitize(column.get("group", ""))
            if groups and groups[-1][0] == name:
                previous = groups[-1]
                groups[-1] = (name, previous[1], previous[2] + 1)
            else:
                groups.append((name, index, index))
        bar = "|" if ascii_mode else "│"
        styled_bar = theme.paint("border", bar) if theme is not None else bar
        group_cells: list[str] = []
        for name, start, end in groups:
            span_width = sum(widths[i] + 2 for i in range(start, end + 1)) + (end - start)
            clipped = truncate(name, span_width, ellipsis)
            group_cells.append(pad(clipped, span_width, "center"))
        group_line = styled_bar + styled_bar.join(group_cells) + styled_bar
        if theme is not None:
            group_line = theme.paint("header", group_line)
        lines.append(group_line)
        lines.append(mid)

    lines.append(render_row(headers, "header"))
    lines.append(double)
    for row in formatted_rows:
        lines.append(render_row(row))
    if formatted_totals is not None:
        lines.append(double)
        lines.append(render_row(formatted_totals, "total"))
    lines.append(bottom)

    if hidden_rows:
        lines.extend(wrap_text(f"{ellipsis} {hidden_rows} more rows", width))
    if hidden_columns:
        lines.extend(wrap_text(f"{ellipsis} {hidden_columns} columns hidden", width))
    return lines
