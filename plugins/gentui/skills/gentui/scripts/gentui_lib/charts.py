"""Terminal charts: braille plots, block bars, sparklines, ranges and heatmaps."""

from __future__ import annotations

import math
from typing import Any

from .canvas import EMOJI_BAR, EMOJI_FILL, EMOJI_NEG, SERIES_EMOJI
from .theme import Theme
from .width import display_width, pad, sanitize, truncate, wrap_text

BRAILLE_DOTS = (
    (0, 0, 0x01),
    (0, 1, 0x02),
    (0, 2, 0x04),
    (0, 3, 0x40),
    (1, 0, 0x08),
    (1, 1, 0x10),
    (1, 2, 0x20),
    (1, 3, 0x80),
)
BRAILLE_BITS = {(x, y): bit for x, y, bit in BRAILLE_DOTS}
SPARK_CHARS = "▁▂▃▄▅▆▇█"
SPARK_ASCII = "_.-~^*#@"
STACK_GLYPHS = ("█", "▓", "▒", "░")
STACK_ASCII = ("#", "=", "+", ".")
DONUT_GLYPHS = STACK_GLYPHS
DONUT_ASCII = STACK_ASCII
HEATMAP_EMOJI = ("⬜", "🟨", "🟧", "🟥")
HEATMAP_GLYPHS = ("░", "▒", "▓", "█")
HEATMAP_ASCII = (".", ":", "+", "#")


def _fit(plain: str, decorated: str, width: int, ascii_mode: bool, emoji: bool) -> str:
    text = decorated if emoji else plain
    return truncate(text, width, "..." if ascii_mode else "…")


def _fmt(value: float | int) -> str:
    if isinstance(value, int) or float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def _series(block: dict[str, Any]) -> list[tuple[str, list[Any]]]:
    if "series" in block:
        result = []
        multiple = len(block["series"]) > 1
        for index, entry in enumerate(block["series"]):
            name = sanitize(entry.get("name", ""))
            if not name and multiple:
                name = f"Series {index + 1}"
            result.append((name, list(entry["values"])))
        return result
    if "values" in block:
        return [(sanitize(block.get("title", "")), list(block["values"]))]
    return []


def _labels(block: dict[str, Any], count: int) -> list[str]:
    raw = block.get("labels")
    if raw:
        return [sanitize(item) for item in raw]
    return [str(index + 1) for index in range(count)]


def _pack_legend(
    entries: list[tuple[str, str]],
    width: int,
    ascii_mode: bool,
    theme: Theme | None = None,
) -> list[str]:
    """Pack (marker, label) entries into one or more lines."""
    if not entries:
        return []
    ellipsis = "..." if ascii_mode else "…"
    plain_entries = [f"{marker} {label}" for marker, label in entries]
    lines: list[str] = []
    current: list[tuple[str, str]] = []
    used = 0
    for index_entry, (marker, label) in enumerate(entries):
        plain = plain_entries[index_entry]
        if display_width(plain) > width:
            if current:
                lines.append(_compose_legend(current, theme))
                current = []
                used = 0
            for piece in wrap_text(plain, width, subsequent_indent=""):
                lines.append(truncate(piece, width, ellipsis))
            continue
        needed = display_width(plain) + (2 if current else 0)
        if current and used + needed > width:
            lines.append(_compose_legend(current, theme))
            current = []
            used = 0
            needed = display_width(plain)
        current.append((marker, label))
        used += needed
    if current:
        lines.append(_compose_legend(current, theme))
    return lines


def _compose_legend(entries: list[tuple[str, str]], theme: Theme | None) -> str:
    parts: list[str] = []
    for index, (marker, label) in enumerate(entries):
        styled_marker = theme.paint_series(index, marker) if theme is not None else marker
        parts.append(f"{styled_marker} {label}")
    return "  ".join(parts)


def _bar_symbol(value: float, tone: str | None, target: float | None) -> str:
    if tone == "down":
        return EMOJI_NEG
    if tone == "neutral":
        return EMOJI_BAR
    if tone == "up":
        return EMOJI_FILL
    if target is not None:
        return EMOJI_FILL if value >= target else EMOJI_NEG
    return EMOJI_NEG if value < 0 else EMOJI_FILL


def _bar_axis(
    label_width: int,
    bar_width: int,
    value_width: int,
    max_text: str,
    width: int,
    ascii_mode: bool,
    theme: Theme | None,
) -> str:
    corner_l = "+" if ascii_mode else "└"
    corner_r = "+" if ascii_mode else "┘"
    horizontal = "-" if ascii_mode else "─"
    axis = corner_l + horizontal * max(0, bar_width - 2) + corner_r if bar_width >= 2 else corner_l
    axis = pad(axis, bar_width)
    if theme is not None:
        axis = theme.paint("dim", axis)
    line = (
        pad("", label_width)
        + " "
        + axis
        + " "
        + pad(max_text, value_width, "right")
    )
    return truncate(line, width, "..." if ascii_mode else "…")


def _bar_target_line(
    label_width: int,
    bar_width: int,
    target: float,
    max_abs: float,
    width: int,
    ascii_mode: bool,
    theme: Theme | None,
) -> str:
    marker = ":" if ascii_mode else "┊"
    column = min(max(0, bar_width - 1), round(abs(target) / max_abs * bar_width)) if bar_width > 1 else 0
    text = marker + " target " + _fmt(target)
    room = width - (label_width + 1 + column)
    if room < display_width(text):
        column = 0
    line = " " * (label_width + 1 + column) + text
    if theme is not None:
        line = " " * (label_width + 1 + column) + theme.paint("target", text)
    return truncate(line, width, "..." if ascii_mode else "…")


def _render_bars(
    labels: list[str],
    series: list[tuple[str, list[float | int]]],
    width: int,
    ascii_mode: bool,
    emoji: bool = True,
    *,
    target: float | None = None,
    show_share: bool = False,
    tones: list[str | None] | None = None,
    theme: Theme | None = None,
) -> list[str]:
    multiple = len(series) > 1
    use_emoji = emoji and not ascii_mode
    rows: list[tuple[str, float | int, str | None, int]] = []
    for index, label in enumerate(labels):
        for series_index, (name, values) in enumerate(series):
            if index >= len(values):
                continue
            row_label = f"{label} · {name}" if multiple and name else label
            tone = None
            if tones is not None and series_index == 0 and index < len(tones):
                tone = tones[index]
            rows.append((row_label, values[index], tone, series_index))
    if not rows:
        return ["(no data)"]
    max_abs = max([abs(float(value)) for _, value, _, _ in rows] + [abs(target) if target is not None else 0.0]) or 1.0
    total_abs = sum(abs(float(value)) for _, value, _, _ in rows) or 1.0
    value_texts: list[str] = []
    for _, value, _, _ in rows:
        text = _fmt(value)
        if show_share:
            share = round(abs(float(value)) / total_abs * 100)
            text += f" ({share}%)"
        value_texts.append(text)
    value_width = max((display_width(text) for text in value_texts), default=1)
    label_width = min(
        max((display_width(label) for label, _, _, _ in rows), default=1),
        max(1, width // 3),
    )
    available = width - label_width - value_width - 2
    bar_width = max(1, min(40, available))
    fill_char = "#" if ascii_mode else "█"
    lines: list[str] = []
    for (label, value, tone, series_index), value_text in zip(rows, value_texts):
        length = round(abs(float(value)) / max_abs * bar_width)
        bar = fill_char * length
        padded_label = pad(truncate(label, label_width), label_width)
        padded_value = pad(value_text, value_width, "right")
        plain_line = padded_label + " " + pad(bar, bar_width) + " " + padded_value
        if use_emoji and bar_width >= 2:
            segments = length // 2
            symbol = _bar_symbol(float(value), tone, target)
            bar_decorated = symbol * segments + " " * (bar_width - 2 * segments)
        elif theme is not None and length:
            bar_decorated = theme.paint_series(series_index, bar) + " " * (bar_width - length)
        else:
            bar_decorated = pad(bar, bar_width)
        decorated = padded_label + " " + bar_decorated + " " + padded_value
        text = decorated if (use_emoji or theme is not None) else plain_line
        lines.append(truncate(text, width, "..." if ascii_mode else "…"))
    max_text = _fmt(max_abs if target is None else max(max_abs, abs(target)))
    lines.append(_bar_axis(label_width, bar_width, value_width, max_text, width, ascii_mode, theme))
    if target is not None:
        lines.append(
            _bar_target_line(label_width, bar_width, float(target), max_abs, width, ascii_mode, theme)
        )
    return lines


def _render_stacked_bars(
    block: dict[str, Any],
    labels: list[str],
    series: list[tuple[str, list[float]]],
    width: int,
    ascii_mode: bool,
    emoji: bool,
    theme: Theme | None,
) -> list[str]:
    use_emoji = emoji and not ascii_mode
    count = len(labels)
    series = [(name, values[:count]) for name, values in series]
    totals = [sum(float(values[index]) for _, values in series if index < len(values)) for index in range(count)]
    target = block.get("target")
    target_value = float(target) if target is not None else None
    show_share = bool(block.get("show_share"))
    grand_total = sum(totals) or 1.0
    max_total = max(totals + ([abs(target_value)] if target_value is not None else [0.0])) or 1.0

    value_texts: list[str] = []
    for total in totals:
        text = _fmt(total)
        if show_share:
            text += f" ({round(abs(total) / grand_total * 100)}%)"
        value_texts.append(text)
    value_width = max((display_width(text) for text in value_texts), default=1)
    label_width = min(max((display_width(label) for label in labels), default=1), max(1, width // 3))
    available = width - label_width - value_width - 2
    bar_width = max(1, min(40, available))
    glyphs = STACK_ASCII if ascii_mode else STACK_GLYPHS

    lines: list[str] = []
    for index, label in enumerate(labels):
        start = 0
        cells: list[str] = []
        if use_emoji and bar_width >= 2:
            segments = bar_width // 2
            cursor = 0
            cumulative = 0.0
            for series_index, (_, values) in enumerate(series):
                value = float(values[index]) if index < len(values) else 0.0
                cumulative += max(0.0, value)
                end = round(cumulative / max_total * segments)
                end = max(cursor, min(segments, end))
                symbol = SERIES_EMOJI[series_index % len(SERIES_EMOJI)]
                cells.append(symbol * (end - cursor))
                cursor = end
            if cursor < segments:
                cells.append(" " * (2 * (segments - cursor)))
            if bar_width - 2 * segments:
                cells.append(" " * (bar_width - 2 * segments))
            bar = "".join(cells)
            plain_len = round(totals[index] / max_total * bar_width)
            plain_bar = pad(glyphs[0] * plain_len, bar_width)
            plain_line = pad(truncate(label, label_width), label_width) + " " + plain_bar + " " + pad(value_texts[index], value_width, "right")
            decorated = pad(truncate(label, label_width), label_width) + " " + bar + " " + pad(value_texts[index], value_width, "right")
            lines.append(_fit(plain_line, decorated, width, ascii_mode, use_emoji))
            continue
        cursor = 0
        cumulative = 0.0
        bar_chars = [" "] * bar_width
        for series_index, (_, values) in enumerate(series):
            value = max(0.0, float(values[index]) if index < len(values) else 0.0)
            cumulative += value
            end = round(cumulative / max_total * bar_width)
            end = max(cursor, min(bar_width, end))
            glyph = glyphs[series_index % len(glyphs)]
            for position in range(cursor, end):
                bar_chars[position] = glyph
            cursor = end
        bar = "".join(bar_chars)
        if theme is not None:
            styled_parts: list[str] = []
            position = 0
            cumulative = 0.0
            for series_index, (_, values) in enumerate(series):
                value = max(0.0, float(values[index]) if index < len(values) else 0.0)
                cumulative += value
                end = round(cumulative / max_total * bar_width)
                end = max(position, min(bar_width, end))
                if end > position:
                    styled_parts.append(theme.paint_series(series_index, glyphs[series_index % len(glyphs)] * (end - position)))
                position = end
            if position < bar_width:
                styled_parts.append(" " * (bar_width - position))
            bar = "".join(styled_parts)
        row = pad(truncate(label, label_width), label_width) + " " + bar + " " + pad(value_texts[index], value_width, "right")
        lines.append(truncate(row, width, "..." if ascii_mode else "…"))

    max_text = _fmt(max_total)
    lines.append(_bar_axis(label_width, bar_width, value_width, max_text, width, ascii_mode, theme))
    if target_value is not None:
        lines.append(
            _bar_target_line(label_width, bar_width, target_value, max_total, width, ascii_mode, theme)
        )
    legend_entries = [
        (SERIES_EMOJI[index % len(SERIES_EMOJI)] if use_emoji else glyphs[index % len(glyphs)], name or f"Series {index + 1}")
        for index, (name, _) in enumerate(series)
    ]
    lines.extend(_pack_legend(legend_entries, width, ascii_mode, theme))
    return lines or ["(no data)"]


def _render_sparklines(
    series: list[tuple[str, list[float | int]]],
    width: int,
    ascii_mode: bool,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    chars = SPARK_ASCII if ascii_mode else SPARK_CHARS
    use_emoji = emoji and not ascii_mode
    lines: list[str] = []
    multiple = len(series) > 1
    for index, (name, values) in enumerate(series):
        if not values:
            continue
        display_name = name or (f"Series {index + 1}" if multiple else "")
        numeric = [float(value) for value in values]
        low, high = min(numeric), max(numeric)
        marker = SERIES_EMOJI[index % len(SERIES_EMOJI)] + " " if use_emoji else ""
        if display_name:
            prefix = f"{marker}{display_name}: " if marker else f"{display_name}: "
        else:
            prefix = marker
        suffix = ""
        if low != high:
            separator = ".." if ascii_mode else "–"
            suffix = f" [{_fmt(min(numeric))}{separator}{_fmt(max(numeric))}]"
        available = width - display_width(prefix) - display_width(suffix)
        if available < 4:
            suffix = ""
            available = width - display_width(prefix)
        available = max(1, min(available, 80))
        if len(values) > available:
            step = (len(values) - 1) / max(1, available - 1)
            sampled = [values[round(i * step)] for i in range(available)]
        else:
            sampled = values
        if high == low:
            cells = chars[len(chars) // 2] * len(sampled)
        else:
            cells = "".join(
                chars[min(len(chars) - 1, int((float(value) - low) / (high - low) * (len(chars) - 1) + 0.5))]
                for value in sampled
            )
        if theme is not None and cells:
            cells = theme.paint_series(index, cells)
        line = prefix + cells + suffix
        lines.append(truncate(line, width, "..." if ascii_mode else "…"))
    return lines or ["(no data)"]


def _render_histogram(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool = True, theme: Theme | None = None
) -> list[str]:
    values: list[float] = []
    for _, series_values in _series(block):
        values.extend(float(value) for value in series_values)
    if not values:
        return ["(no data)"]
    low, high = min(values), max(values)
    if low == high:
        return _render_bars([_fmt(low)], [("", [len(values)])], width, ascii_mode, emoji, theme=theme)
    bins = block.get("bins")
    if bins is None:
        bins = min(8, max(3, round(math.sqrt(len(values)))))
    step = (high - low) / bins
    counts = [0] * bins
    for value in values:
        index = int((value - low) / step)
        if index >= bins:
            index = bins - 1
        counts[index] += 1
    labels = []
    for index in range(bins):
        start = low + index * step
        end = low + (index + 1) * step
        if index == bins - 1:
            end = high
        separator = "-" if ascii_mode else "–"
        labels.append(f"{_fmt(start)}{separator}{_fmt(end)}")
    return _render_bars(labels, [("", counts)], width, ascii_mode, emoji, theme=theme)


def _render_range(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool = True, theme: Theme | None = None
) -> list[str]:
    use_emoji = emoji and not ascii_mode
    series = _series(block)
    if not series:
        return ["(no data)"]
    length = len(series[0][1])
    labels = _labels(block, length)
    all_values = [float(bound) for _, pairs in series for pair in pairs for bound in pair]
    low, high = min(all_values), max(all_values)
    if low == high:
        low -= 1.0
        high += 1.0
    multiple = len(series) > 1
    rows: list[tuple[str, list[Any]]] = []
    for index, label in enumerate(labels):
        for name, pairs in series:
            if index >= len(pairs):
                continue
            row_label = f"{label} · {name}" if multiple and name else label
            rows.append((row_label, pairs[index]))
    value_texts = []
    for _, pair in rows:
        sep = ".." if ascii_mode else "–"
        value_texts.append(f"{_fmt(pair[0])}{sep}{_fmt(pair[1])}")
    label_width = min(max((display_width(label) for label, _ in rows), default=1), max(1, width // 3))
    value_width = max((display_width(text) for text in value_texts), default=1)
    axis_width = max(1, min(40, width - label_width - value_width - 2))
    lines: list[str] = []
    for (label, pair), value_text in zip(rows, value_texts):
        start = round((float(pair[0]) - low) / (high - low) * (axis_width - 1)) if axis_width > 1 else 0
        end = round((float(pair[1]) - low) / (high - low) * (axis_width - 1)) if axis_width > 1 else 0
        if start > end:
            start, end = end, start
        if ascii_mode:
            axis = [" "] * axis_width
            if start == end:
                axis[start] = "#"
            else:
                for position in range(start, end + 1):
                    axis[position] = "-"
                axis[start] = "["
                axis[end] = "]"
        else:
            axis = [" "] * axis_width
            if start == end:
                axis[start] = "█"
            else:
                for position in range(start, end + 1):
                    axis[position] = "─"
                axis[start] = "├"
                axis[end] = "┤"
        bar = "".join(axis)
        padded_label = pad(truncate(label, label_width), label_width)
        padded_value = pad(value_text, value_width, "right")
        plain_line = padded_label + " " + pad(bar, axis_width) + " " + padded_value
        if use_emoji:
            span = end - start + 1
            squares = span // 2
            if squares >= 1:
                bar_decorated = (
                    " " * start
                    + EMOJI_BAR * squares
                    + " " * (axis_width - start - 2 * squares)
                )
            else:
                bar_decorated = bar
        else:
            bar_decorated = bar
        decorated = padded_label + " " + bar_decorated + " " + padded_value
        lines.append(_fit(plain_line, decorated, width, ascii_mode, use_emoji))
    return lines or ["(no data)"]


def _render_waterfall(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool = True, theme: Theme | None = None
) -> list[str]:
    use_emoji = emoji and not ascii_mode
    if "items" in block:
        items = [(sanitize(item["label"]), float(item["value"])) for item in block["items"]]
    else:
        values = [float(value) for value in block["values"]]
        labels = _labels(block, len(values))
        items = list(zip(labels, values))
    if not items:
        return ["(no data)"]
    points = [0.0]
    running = 0.0
    for _, value in items:
        running += value
        points.append(running)
    low, high = min(points), max(points)
    if low == high:
        low -= 1.0
        high += 1.0
    label_width = min(max((display_width(label) for label, _ in items), default=1), max(1, width // 3))
    value_texts = [f"{_fmt(value)}" if value >= 0 else f"-{_fmt(abs(value))}" for _, value in items]
    value_texts = [("+" + text if not text.startswith("-") else text) for text in value_texts]
    total_text = _fmt(running)
    value_width = max(
        [display_width(text) for text in value_texts] + [display_width(total_text)]
    )
    axis_width = max(1, min(40, width - label_width - value_width - 2))
    fill_char = "#" if ascii_mode else "█"
    lines: list[str] = []
    running = 0.0
    for (label, value), value_text in zip(items, value_texts):
        start_value = running
        running += value
        end_value = running
        start = round((start_value - low) / (high - low) * (axis_width - 1)) if axis_width > 1 else 0
        end = round((end_value - low) / (high - low) * (axis_width - 1)) if axis_width > 1 else 0
        left, right = min(start, end), max(start, end)
        axis = [" "] * axis_width
        for position in range(left, right + 1):
            axis[position] = fill_char
        bar = "".join(axis)
        padded_label = pad(truncate(label, label_width), label_width)
        padded_value = pad(value_text, value_width, "right")
        plain_line = padded_label + " " + bar + " " + padded_value
        if use_emoji:
            span = right - left + 1
            squares = span // 2
            if squares >= 1:
                symbol = EMOJI_FILL if value >= 0 else EMOJI_NEG
                bar_decorated = (
                    " " * left
                    + symbol * squares
                    + " " * (axis_width - left - 2 * squares)
                )
            else:
                bar_decorated = bar
        else:
            bar_decorated = bar
        decorated = padded_label + " " + bar_decorated + " " + padded_value
        lines.append(_fit(plain_line, decorated, width, ascii_mode, use_emoji))
    total_line = (
        pad("Total", label_width)
        + " "
        + " " * axis_width
        + " "
        + pad(total_text, value_width, "right")
    )
    lines.append(truncate(total_line, width, "..." if ascii_mode else "…"))
    return lines


def _overlay_char(text: str, column: int, char: str) -> str:
    if column < 0 or column >= len(text):
        return text
    return text[:column] + char + text[column + 1 :]


def _render_heatmap(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool, theme: Theme | None
) -> list[str]:
    rows = [sanitize(row) for row in block["rows"]]
    columns = [sanitize(column) for column in block["columns"]]
    values = [[float(value) for value in row] for row in block["values"]]
    flat = [value for row in values for value in row]
    if not flat:
        return ["(no data)"]
    low, high = min(flat), max(flat)
    use_emoji = emoji and not ascii_mode
    if use_emoji:
        glyphs = HEATMAP_EMOJI
    elif ascii_mode:
        glyphs = HEATMAP_ASCII
    else:
        glyphs = HEATMAP_GLYPHS
    cell_width = 2 if use_emoji else 1
    gap = " " if use_emoji else "  "
    slot = 3

    def level(value: float) -> int:
        if high == low:
            return 0 if high <= 0 else 2
        fraction = (value - low) / (high - low)
        return max(0, min(3, int(fraction * 4)))

    label_width = min(max((display_width(row) for row in rows), default=1), max(1, width // 3))
    available = width - label_width - 1
    # Every column uses a 3-cell slot with the chosen gap; both modes align headers.
    max_columns = max(1, (available + len(gap)) // 3)
    shown = min(len(columns), max_columns)
    hidden_columns = len(columns) - shown
    ellipsis = "..." if ascii_mode else "…"

    lines: list[str] = []
    header_canvas = [" "] * max(1, shown * slot)
    for index in range(shown):
        label = truncate(columns[index], 3, ellipsis)
        text = pad(label, 3, "center") if display_width(label) < 3 else label
        start = index * slot
        for offset, ch in enumerate(text):
            if start + offset < len(header_canvas):
                header_canvas[start + offset] = ch
    header_line = pad("", label_width) + " " + "".join(header_canvas).rstrip()
    if header_line.strip():
        lines.append(truncate(theme.paint("dim", header_line) if theme is not None else header_line, width, ellipsis))

    for row_index, row_label in enumerate(rows):
        cells: list[str] = []
        for column_index in range(shown):
            value = values[row_index][column_index] if column_index < len(values[row_index]) else low
            glyph = glyphs[level(value)]
            if theme is not None:
                glyph = theme.paint_series(level(value), glyph)
            cells.append(glyph)
        prefix = pad(truncate(row_label, label_width), label_width) + " "
        if theme is not None:
            prefix = theme.paint("dim", pad(truncate(row_label, label_width), label_width)) + " "
        line = prefix + gap.join(cells)
        lines.append(truncate(line, width, ellipsis))

    steps = [low]
    if high > low:
        steps = [low + (high - low) * index / 3 for index in range(4)]
    else:
        steps = [low] * 4
    legend_parts = []
    for index, glyph in enumerate(glyphs):
        styled = theme.paint_series(index, glyph) if theme is not None else glyph
        legend_parts.append(f"{styled} {_fmt(steps[index])}")
    legend_line = "  ".join(legend_parts)
    lines.append(truncate(legend_line, width, ellipsis))
    if hidden_columns:
        lines.append(truncate(f"{ellipsis} {hidden_columns} columns hidden", width, ellipsis))
    return lines or ["(no data)"]


def _render_donut(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool, theme: Theme | None
) -> list[str]:
    if "items" in block:
        items = [(sanitize(item["label"]), float(item["value"])) for item in block["items"]]
    else:
        labels = _labels(block, len(block["values"]))
        items = list(zip(labels, [float(value) for value in block["values"]]))
    if not items:
        return ["(no data)"]
    total = sum(value for _, value in items)
    if total <= 0:
        return ["(no data)"]
    use_emoji = emoji and not ascii_mode
    glyphs = STACK_ASCII if ascii_mode else DONUT_GLYPHS
    ellipsis = "..." if ascii_mode else "…"
    bar_width = max(10, min(40, width))
    lines: list[str] = []
    if use_emoji:
        segments = bar_width // 2
        parts: list[str] = []
        cursor = 0
        cumulative = 0.0
        for index, (_, value) in enumerate(items):
            cumulative += value
            end = round(cumulative / total * segments)
            end = max(cursor, min(segments, end))
            parts.append(SERIES_EMOJI[index % len(SERIES_EMOJI)] * (end - cursor))
            cursor = end
        if cursor < segments:
            parts.append(" " * (2 * (segments - cursor)))
        if bar_width - 2 * segments:
            parts.append(" " * (bar_width - 2 * segments))
        lines.append("".join(parts).rstrip())
    else:
        cells = [" "] * bar_width
        cursor = 0
        cumulative = 0.0
        for index, (_, value) in enumerate(items):
            cumulative += value
            end = round(cumulative / total * bar_width)
            end = max(cursor, min(bar_width, end))
            glyph = glyphs[index % len(glyphs)]
            for position in range(cursor, end):
                cells[position] = glyph
            cursor = end
        line = "".join(cells).rstrip()
        if theme is not None:
            # Color each run of the same glyph by its series color.
            styled: list[str] = []
            cursor = 0
            cumulative = 0.0
            for index, (_, value) in enumerate(items):
                cumulative += value
                end = round(cumulative / total * bar_width)
                end = max(cursor, min(bar_width, end))
                if end > cursor:
                    styled.append(theme.paint_series(index, glyphs[index % len(glyphs)] * (end - cursor)))
                cursor = end
            line = "".join(styled).rstrip()
        lines.append(line)

    for index, (label, value) in enumerate(items):
        percent = value / total * 100
        percent_text = f"{percent:.1f}%".replace(".0%", "%")
        marker = SERIES_EMOJI[index % len(SERIES_EMOJI)] if use_emoji else glyphs[index % len(glyphs)]
        if theme is not None and not use_emoji:
            marker = theme.paint_series(index, marker)
        line = f"{marker} {label}  {_fmt(value)} ({percent_text})"
        lines.append(truncate(line, width, ellipsis))
    return lines


def _render_braille_chart(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool,
    scatter: bool,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    use_emoji = emoji and not ascii_mode
    series_raw = _series(block)
    series = [(name, [float(value) for value in values]) for name, values in series_raw]
    if not series:
        return ["(no data)"]
    height = int(block.get("height", 8 if width >= 50 else 5))
    target = block.get("target")
    target_value = float(target) if target is not None else None
    all_values = [value for _, values in series for value in values]
    if target_value is not None:
        all_values.append(target_value)
    low, high = min(all_values), max(all_values)
    if low == high:
        delta = 1.0 if low == 0 else abs(low) * 0.1
        low -= delta
        high += delta
    ticks = [high, (high + low) / 2, low]
    tick_labels = [_fmt(value) for value in ticks]
    y_label_width = max(display_width(text) for text in tick_labels)
    plot_height = max(1, height)

    def row_for(value: float) -> int:
        norm = (value - low) / (high - low)
        return plot_height - 1 - round(norm * (plot_height - 1))

    end_labels: dict[int, list[str]] = {}
    end_width = 0
    if not scatter:
        for _, values in series:
            if not values:
                continue
            row = row_for(values[-1])
            end_labels.setdefault(row, []).append(_fmt(values[-1]))
        joined = {row: " ".join(labels) for row, labels in end_labels.items()}
        end_width = max((display_width(text) for text in joined.values()), default=0)
        if end_width and width < 30:
            end_labels = {}
            end_width = 0

    plot_width = max(4, width - y_label_width - 2 - (end_width + 1 if end_width else 0))

    # Resolve annotation positions before drawing.
    annotation_marks: list[tuple[int, int | None, str, str]] = []
    annotation_captions: list[str] = []
    max_points = max(len(values) for _, values in series)
    labels_raw = block.get("labels")
    label_strings = [sanitize(item) for item in labels_raw] if labels_raw else []
    for annotation in block.get("annotations", []):
        label = sanitize(annotation.get("label", ""))
        x_value = annotation.get("x")
        x_index: int | None = None
        x_text = ""
        if isinstance(x_value, (int, float)) and not isinstance(x_value, bool):
            x_index = int(x_value)
            x_text = label_strings[x_index] if 0 <= x_index < len(label_strings) else str(int(x_value))
        else:
            x_text = sanitize(str(x_value))
            if x_text in label_strings:
                x_index = label_strings.index(x_text)
            elif x_text.isdigit():
                x_index = int(x_text)
        if x_index is None or x_index < 0 or x_index >= max(max_points, len(label_strings)):
            continue
        count_points = max(max_points, len(label_strings))
        column = 0 if count_points <= 1 else round(x_index * (plot_width - 1) / (count_points - 1))
        column = max(0, min(plot_width - 1, column))
        y_value = annotation.get("y")
        mark_row: int | None = None
        if y_value is not None:
            mark_row = row_for(float(y_value))
            mark_row = max(0, min(plot_height - 1, mark_row))
        annotation_marks.append((column, mark_row, label, x_text))
        marker = ("*" if ascii_mode else "◆") if mark_row is not None else (":" if ascii_mode else "┊")
        annotation_captions.append(f"{marker} {label} ({x_text})")

    if ascii_mode:
        cells = [[" "] * plot_width for _ in range(plot_height)]
        for _, values in series:
            count = len(values)
            cell_points: list[tuple[int, int]] = []
            for index, value in enumerate(values):
                x = 0 if count == 1 else round(index * (plot_width - 1) / (count - 1))
                norm = (value - low) / (high - low)
                y = round(norm * (plot_height - 1))
                cell_points.append((x, plot_height - 1 - y))
            if scatter:
                for x, y in cell_points:
                    cells[y][x] = "#"
            else:
                for (x1, y1), (x2, y2) in zip(cell_points, cell_points[1:]):
                    self_points = _bresenham(x1, y1, x2, y2)
                    for x, y in self_points:
                        cells[y][x] = "#"
                if len(cell_points) == 1:
                    x, y = cell_points[0]
                    cells[y][x] = "#"
        if target_value is not None:
            target_row = row_for(target_value)
            if 0 <= target_row < plot_height:
                for column in range(plot_width):
                    if cells[target_row][column] == " ":
                        cells[target_row][column] = "-"
        for column, mark_row, _, _ in annotation_marks:
            if mark_row is None:
                for row_index in range(plot_height):
                    if cells[row_index][column] == " ":
                        cells[row_index][column] = ":"
            else:
                cells[mark_row][column] = "*"
        plot_lines = ["".join(row) for row in cells]
    else:
        dot_width = plot_width * 2
        dot_height = plot_height * 4
        masks = [[0] * plot_width for _ in range(plot_height)]
        for _, values in series:
            count = len(values)
            dot_points: list[tuple[int, int]] = []
            for index, value in enumerate(values):
                x = 0 if count == 1 else round(index * (dot_width - 1) / (count - 1))
                norm = (value - low) / (high - low)
                y = round(norm * (dot_height - 1))
                dot_points.append((x, (dot_height - 1) - y))
            if scatter:
                for x, y in dot_points:
                    _set_braille(masks, x, y)
            else:
                for (x1, y1), (x2, y2) in zip(dot_points, dot_points[1:]):
                    for x, y in _bresenham(x1, y1, x2, y2):
                        _set_braille(masks, x, y)
                if len(dot_points) == 1:
                    _set_braille(masks, *dot_points[0])
        plot_lines = []
        for row in masks:
            plot_lines.append(
                "".join(chr(0x2800 + mask) if mask else " " for mask in row)
            )
        if target_value is not None:
            target_row = row_for(target_value)
            if 0 <= target_row < plot_height:
                plot_lines[target_row] = "".join(
                    "┄" if ch == " " else ch for ch in plot_lines[target_row]
                )
        for column, mark_row, _, _ in annotation_marks:
            if mark_row is None:
                for row_index in range(plot_height):
                    if plot_lines[row_index][column] == " ":
                        plot_lines[row_index] = _overlay_char(plot_lines[row_index], column, "┊")
            else:
                plot_lines[mark_row] = _overlay_char(plot_lines[mark_row], column, "◆")

    axis_char = "|" if ascii_mode else "│"
    corner = "+" if ascii_mode else "└"
    horizontal = "-" if ascii_mode else "─"
    lines: list[str] = []
    mid_row = plot_height // 2 if plot_height >= 3 else -1
    single_series = len(series) == 1
    for row_index, plot_line in enumerate(plot_lines):
        plot_line = plot_line.rstrip()
        tick = ""
        if row_index == 0:
            tick = tick_labels[0]
        elif row_index == plot_height - 1:
            tick = tick_labels[2]
        elif row_index == mid_row:
            tick = tick_labels[1]
        tick_part = pad(tick, y_label_width, "right")
        if theme is not None:
            prefix = theme.paint("dim", tick_part) + " " + theme.paint("dim", axis_char)
        else:
            prefix = tick_part + " " + axis_char
        body = plot_line
        if theme is not None and body and single_series:
            body = theme.paint_series(0, body)
        if end_labels and row_index in end_labels:
            label = " ".join(end_labels[row_index])
            gap_width = max(0, plot_width - display_width(plot_line) + 1)
            if theme is not None:
                line = prefix + body + " " * gap_width + theme.paint("accent", label)
            else:
                line = prefix + body + " " * gap_width + label
        else:
            line = prefix + body
        lines.append(truncate(line, width, "..." if ascii_mode else "…"))

    bottom_prefix = " " * (y_label_width + 1) + corner + horizontal * plot_width
    if theme is not None:
        bottom_prefix = " " * (y_label_width + 1) + theme.paint("dim", corner + horizontal * plot_width)
    lines.append(truncate(bottom_prefix, width, "..." if ascii_mode else "…"))

    labels = block.get("labels")
    if labels:
        label_strings = [sanitize(item) for item in labels]
        count = len(label_strings)
        if count:
            if count > max_points and max_points > 1:
                label_strings = label_strings[:max_points]
                count = max_points
            slot = max((display_width(item) for item in label_strings), default=1) + 1
            max_labels = max(1, plot_width // slot)
            if count > max_labels:
                if max_labels == 1:
                    indices = [0]
                else:
                    indices = sorted(
                        {round(i * (count - 1) / (max_labels - 1)) for i in range(max_labels)}
                    )
            else:
                indices = list(range(count))
            canvas = [" "] * plot_width
            occupied_until = -1
            for index in indices:
                text = truncate(label_strings[index], max(1, slot - 1))
                if count == 1:
                    column = plot_width // 2
                else:
                    column = round(index * (plot_width - 1) / (count - 1))
                start_col = max(0, min(plot_width - display_width(text), column - display_width(text) // 2))
                if start_col <= occupied_until:
                    continue
                for offset, ch in enumerate(text):
                    if start_col + offset < plot_width:
                        canvas[start_col + offset] = ch
                occupied_until = start_col + display_width(text)
            label_line = " " * (y_label_width + 2) + "".join(canvas).rstrip()
            if theme is not None:
                label_line = " " * (y_label_width + 2) + theme.paint("dim", "".join(canvas).rstrip())
            lines.append(truncate(label_line, width, "..." if ascii_mode else "…"))

    names = [name for name, _ in series if name]
    if len(series) > 1 or names:
        if len(series) > 1:
            legend_names = [
                name or f"Series {index + 1}" for index, (name, _) in enumerate(series)
            ]
        else:
            legend_names = names
        marker = "*" if ascii_mode else "●"
        if use_emoji:
            entries = [
                (SERIES_EMOJI[index % len(SERIES_EMOJI)], name)
                for index, name in enumerate(legend_names)
            ]
        else:
            entries = [(marker, name) for name in legend_names]
        lines.extend(_pack_legend(entries, width, ascii_mode, theme))
    if target_value is not None:
        marker = "-" if ascii_mode else "┄"
        caption = f"{marker} target {_fmt(target_value)}"
        if theme is not None:
            caption = theme.paint("target", caption)
        lines.append(truncate(caption, width, "..." if ascii_mode else "…"))
    for caption in annotation_captions:
        styled = theme.paint("accent", caption) if theme is not None else caption
        lines.append(truncate(styled, width, "..." if ascii_mode else "…"))
    return lines or ["(no data)"]


def _set_braille(masks: list[list[int]], x: int, y: int) -> None:
    cell_x = x // 2
    cell_y = y // 4
    if cell_y < 0 or cell_y >= len(masks) or cell_x < 0 or cell_x >= len(masks[0]):
        return
    bit = BRAILLE_BITS.get((x % 2, y % 4))
    if bit:
        masks[cell_y][cell_x] |= bit


def _bresenham(x1: int, y1: int, x2: int, y2: int) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1
    error = dx - dy
    x, y = x1, y1
    while True:
        points.append((x, y))
        if x == x2 and y == y2:
            break
        double = 2 * error
        if double >= -dy:
            error -= dy
            x += sx
        if double <= dx:
            error += dx
            y += sy
    return points


def render_chart(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render a chart block."""
    kind = block["kind"]
    if kind == "line":
        return _render_braille_chart(block, width, ascii_mode, scatter=False, emoji=emoji, theme=theme)
    if kind == "scatter":
        return _render_braille_chart(block, width, ascii_mode, scatter=True, emoji=emoji, theme=theme)
    if kind == "bar":
        target = float(block["target"]) if "target" in block else None
        show_share = bool(block.get("show_share", False))
        if "items" in block:
            labels = [sanitize(item["label"]) for item in block["items"]]
            values = [float(item["value"]) for item in block["items"]]
            tones = [item.get("tone") for item in block["items"]]
            return _render_bars(
                labels,
                [("", values)],
                width,
                ascii_mode,
                emoji,
                target=target,
                show_share=show_share,
                tones=tones,
                theme=theme,
            )
        series_raw = _series(block)
        series = [(name, [float(v) for v in values]) for name, values in series_raw]
        count = max((len(values) for _, values in series), default=0)
        labels = _labels(block, count)
        if block.get("stacked") and len(series) > 1:
            return _render_stacked_bars(block, labels, series, width, ascii_mode, emoji, theme)
        return _render_bars(
            labels,
            series,
            width,
            ascii_mode,
            emoji,
            target=target,
            show_share=show_share,
            theme=theme,
        )
    if kind == "histogram":
        return _render_histogram(block, width, ascii_mode, emoji, theme)
    if kind == "sparkline":
        return _render_sparklines(_series(block), width, ascii_mode, emoji, theme)
    if kind == "range":
        return _render_range(block, width, ascii_mode, emoji, theme)
    if kind == "waterfall":
        return _render_waterfall(block, width, ascii_mode, emoji, theme)
    if kind == "heatmap":
        return _render_heatmap(block, width, ascii_mode, emoji, theme)
    if kind == "donut":
        return _render_donut(block, width, ascii_mode, emoji, theme)
    return ["(unsupported chart)"]
