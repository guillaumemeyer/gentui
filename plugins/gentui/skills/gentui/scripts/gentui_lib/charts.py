"""Terminal charts: braille plots, block bars, sparklines and ranges."""

from __future__ import annotations

import math
from typing import Any

from .canvas import EMOJI_BAR, EMOJI_FILL, EMOJI_NEG, SERIES_EMOJI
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


def _render_bars(
    labels: list[str],
    series: list[tuple[str, list[float | int]]],
    width: int,
    ascii_mode: bool,
    emoji: bool = True,
) -> list[str]:
    multiple = len(series) > 1
    use_emoji = emoji and not ascii_mode
    rows: list[tuple[str, float | int]] = []
    for index, label in enumerate(labels):
        for name, values in series:
            if index >= len(values):
                continue
            row_label = f"{label} · {name}" if multiple and name else label
            rows.append((row_label, values[index]))
    if not rows:
        return ["(no data)"]
    max_abs = max(abs(float(value)) for _, value in rows) or 1.0
    value_texts = [_fmt(value) for _, value in rows]
    value_width = max((display_width(text) for text in value_texts), default=1)
    label_width = min(
        max((display_width(label) for label, _ in rows), default=1),
        max(1, width // 3),
    )
    available = width - label_width - value_width - 2
    bar_width = max(1, min(40, available))
    fill_char = "#" if ascii_mode else "█"
    lines: list[str] = []
    for (label, value), value_text in zip(rows, value_texts):
        length = round(abs(float(value)) / max_abs * bar_width)
        bar = fill_char * length
        padded_label = pad(truncate(label, label_width), label_width)
        padded_value = pad(value_text, value_width, "right")
        plain_line = padded_label + " " + pad(bar, bar_width) + " " + padded_value
        if use_emoji and bar_width >= 2:
            segments = length // 2
            symbol = EMOJI_NEG if value < 0 else EMOJI_FILL
            bar_decorated = symbol * segments + " " * (bar_width - 2 * segments)
        else:
            bar_decorated = pad(bar, bar_width)
        decorated = padded_label + " " + bar_decorated + " " + padded_value
        lines.append(_fit(plain_line, decorated, width, ascii_mode, use_emoji))
    return lines


def _render_sparklines(
    series: list[tuple[str, list[float | int]]],
    width: int,
    ascii_mode: bool,
    emoji: bool = True,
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
        line = prefix + cells + suffix
        lines.append(truncate(line, width, "..." if ascii_mode else "…"))
    return lines or ["(no data)"]


def _render_histogram(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool = True
) -> list[str]:
    values: list[float] = []
    for _, series_values in _series(block):
        values.extend(float(value) for value in series_values)
    if not values:
        return ["(no data)"]
    low, high = min(values), max(values)
    if low == high:
        return _render_bars([_fmt(low)], [("", [len(values)])], width, ascii_mode, emoji)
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
    return _render_bars(labels, [("", counts)], width, ascii_mode, emoji)


def _render_range(
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool = True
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
    block: dict[str, Any], width: int, ascii_mode: bool, emoji: bool = True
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


def _braille_chart(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool,
    scatter: bool,
    emoji: bool = True,
) -> list[str]:
    use_emoji = emoji and not ascii_mode
    series_raw = _series(block)
    series = [(name, [float(value) for value in values]) for name, values in series_raw]
    if not series:
        return ["(no data)"]
    height = int(block.get("height", 8))
    all_values = [value for _, values in series for value in values]
    low, high = min(all_values), max(all_values)
    if low == high:
        delta = 1.0 if low == 0 else abs(low) * 0.1
        low -= delta
        high += delta
    ticks = [high, (high + low) / 2, low]
    tick_labels = [_fmt(value) for value in ticks]
    y_label_width = max(display_width(text) for text in tick_labels)
    plot_width = max(4, width - y_label_width - 2)
    plot_height = max(1, height)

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

    axis_char = "|" if ascii_mode else "│"
    corner = "+" if ascii_mode else "└"
    horizontal = "-" if ascii_mode else "─"
    lines: list[str] = []
    mid_row = plot_height // 2 if plot_height >= 3 else -1
    for row_index, plot_line in enumerate(plot_lines):
        plot_line = plot_line.rstrip()
        tick = ""
        if row_index == 0:
            tick = tick_labels[0]
        elif row_index == plot_height - 1:
            tick = tick_labels[2]
        elif row_index == mid_row:
            tick = tick_labels[1]
        prefix = pad(tick, y_label_width, "right") + " " + axis_char
        line = prefix + plot_line
        lines.append(truncate(line, width, "..." if ascii_mode else "…"))

    bottom_prefix = " " * (y_label_width + 1) + corner + horizontal * plot_width
    lines.append(truncate(bottom_prefix, width, "..." if ascii_mode else "…"))

    labels = block.get("labels")
    if labels:
        label_strings = [sanitize(item) for item in labels]
        max_points = max(len(values) for _, values in series)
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
            label_line = (" " * (y_label_width + 2) + "".join(canvas)).rstrip()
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
            legend = "  ".join(
                f"{SERIES_EMOJI[index % len(SERIES_EMOJI)]} {name}"
                for index, name in enumerate(legend_names)
            )
        else:
            legend = "  ".join(f"{marker} {name}" for name in legend_names)
        for legend_line in wrap_text(legend, max(1, width), subsequent_indent=""):
            lines.append(
                truncate(legend_line, width, "..." if ascii_mode else "…")
            )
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
    block: dict[str, Any], width: int, ascii_mode: bool = False, emoji: bool = True
) -> list[str]:
    """Render a chart block."""
    kind = block["kind"]
    if kind == "line":
        return _braille_chart(block, width, ascii_mode, scatter=False, emoji=emoji)
    if kind == "scatter":
        return _braille_chart(block, width, ascii_mode, scatter=True, emoji=emoji)
    if kind == "bar":
        series_raw = _series(block)
        series = [(name, [float(v) for v in values]) for name, values in series_raw]
        count = max((len(values) for _, values in series), default=0)
        labels = _labels(block, count)
        return _render_bars(labels, series, width, ascii_mode, emoji)
    if kind == "histogram":
        return _render_histogram(block, width, ascii_mode, emoji)
    if kind == "sparkline":
        return _render_sparklines(_series(block), width, ascii_mode, emoji)
    if kind == "range":
        return _render_range(block, width, ascii_mode, emoji)
    if kind == "waterfall":
        return _render_waterfall(block, width, ascii_mode, emoji)
    return ["(unsupported chart)"]
