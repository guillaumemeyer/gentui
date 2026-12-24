"""Progress indicators and summary tiles."""

from __future__ import annotations

from typing import Any

from .canvas import (
    EMOJI_DOWN,
    EMOJI_EMPTY,
    EMOJI_FILL,
    EMOJI_NEUTRAL,
    EMOJI_UP,
    hstack,
)
from .theme import Theme
from .width import display_width, pad, sanitize, truncate, wrap_text


RING_CHARS = ["○", "◔", "◑", "◕", "●"]
RING_ASCII = ["o", "o", "O", "O", "@"]
BAR_FILL = "█"
BAR_EMPTY = "░"
SPARK_CHARS = "▁▂▃▄▅▆▇█"
SPARK_ASCII = "_.-~^*#@"


def _progress_items(block: dict[str, Any]) -> list[dict[str, Any]]:
    if "items" in block:
        return list(block["items"])
    return [
        {
            "label": block["label"],
            "value": block["value"],
            "max": block.get("max", 100),
            "kind": block.get("kind", "bar"),
        }
    ]


def render_progress(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render bar, ring and gauge progress indicators."""
    lines: list[str] = []
    for item in _progress_items(block):
        label = sanitize(item["label"])
        maximum = float(item.get("max", 100))
        value = float(item["value"])
        fraction = max(0.0, min(1.0, value / maximum if maximum else 0.0))
        percent = round(fraction * 100)
        percent_text = f"{percent}%"
        kind = item.get("kind", "bar")

        percent_width = display_width(percent_text)
        if kind == "ring":
            ring_index = min(4, int(fraction * 5))
            ring_char = RING_ASCII[ring_index] if ascii_mode else RING_CHARS[ring_index]
            ring = f"({ring_char})"
            available_label = max(1, width - display_width(ring) - percent_width - 2)
            label_text = truncate(label, available_label, "..." if ascii_mode else "…")
            line = f"{label_text} {ring} {percent_text}"
            if display_width(line) > width:
                line = truncate(line, width)
            lines.append(line)
            continue

        bracket_open, bracket_close = ("[", "]") if ascii_mode or kind == "gauge" else ("", "")
        if kind == "gauge":
            bracket_open, bracket_close = ("[", "]")
        overhead = 2 + 1 + percent_width + display_width(bracket_open) + display_width(bracket_close)
        label_room = max(1, width - overhead - 4)
        label_text = truncate(label, label_room, "..." if ascii_mode else "…")
        fixed = display_width(label_text) + overhead + 1
        bar_width = max(1, min(30, width - fixed))
        filled = round(fraction * bar_width)
        if emoji and not ascii_mode and bar_width >= 2:
            segments = bar_width // 2
            filled_segments = round(fraction * segments)
            bar = (
                EMOJI_FILL * filled_segments
                + EMOJI_EMPTY * (segments - filled_segments)
                + " " * (bar_width - 2 * segments)
            )
        else:
            fill_char = "#" if ascii_mode else BAR_FILL
            empty_char = "." if ascii_mode else BAR_EMPTY
            bar = fill_char * filled + empty_char * (bar_width - filled)
            if theme is not None and filled:
                bar = theme.paint("accent", fill_char * filled) + empty_char * (bar_width - filled)
        line = f"{label_text} {bracket_open}{bar}{bracket_close} {percent_text}"
        if display_width(line) > width:
            line = truncate(line, width)
        lines.append(line)
    return lines or [""]


def _format_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        if value.is_integer():
            return f"{int(value):,}"
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    return sanitize(value)


def _sparkline(values: list[Any], width: int, ascii_mode: bool) -> str:
    chars = SPARK_ASCII if ascii_mode else SPARK_CHARS
    numbers = [float(value) for value in values]
    if not numbers:
        return ""
    if width > 0 and len(numbers) > width:
        step = (len(numbers) - 1) / max(1, width - 1)
        numbers = [numbers[round(index * step)] for index in range(width)]
    low, high = min(numbers), max(numbers)
    if high == low:
        return chars[len(chars) // 2] * len(numbers)
    return "".join(
        chars[min(len(chars) - 1, int((value - low) / (high - low) * (len(chars) - 1) + 0.5))]
        for value in numbers
    )


def _mini_progress(value: float, width: int, ascii_mode: bool, emoji: bool) -> str:
    fraction = max(0.0, min(1.0, value / 100.0))
    percent_text = f"{round(fraction * 100)}%"
    if width < 7:
        bar_width = max(1, width)
        percent_text = ""
    else:
        bar_width = max(1, width - display_width(percent_text) - 1)
    if emoji and not ascii_mode and bar_width >= 2:
        segments = bar_width // 2
        filled = round(fraction * segments)
        bar = EMOJI_FILL * filled + EMOJI_EMPTY * (segments - filled)
        bar += " " * (bar_width - 2 * segments)
    else:
        filled = round(fraction * bar_width)
        fill = "#" if ascii_mode else BAR_FILL
        empty = "." if ascii_mode else BAR_EMPTY
        bar = fill * filled + empty * (bar_width - filled)
    return (bar + " " + percent_text).rstrip() if percent_text else bar


def _tile_content(
    item: dict[str, Any],
    inner: int,
    ascii_mode: bool,
    emoji: bool,
    ellipsis: str,
) -> list[tuple[str, str, str | None]]:
    """Build tile content rows as (text, align, theme_role)."""
    use_emoji = emoji and not ascii_mode
    label_lines = wrap_text(sanitize(item["label"]), inner)
    value_lines = wrap_text(_format_value(item["value"]), inner)
    rows: list[tuple[str, str, str | None]] = []
    rows.extend((line, "left", "dim") for line in label_lines)
    divider = ("-" if ascii_mode else "─") * inner
    rows.append((divider, "left", "border"))
    rows.extend((line, "center", "title") for line in value_lines)
    if "progress" in item:
        progress = float(item["progress"])
        rows.append((truncate(_mini_progress(progress, inner, ascii_mode, emoji), inner, ellipsis), "left", None))
    if "sparkline" in item:
        spark = _sparkline(item["sparkline"], inner, ascii_mode)
        rows.append((truncate(spark, inner, ellipsis), "left", "accent"))
    detail = sanitize(item.get("detail", ""))
    if detail:
        tone = item.get("tone")
        prefix = ""
        if tone == "up":
            prefix = EMOJI_UP + " " if use_emoji else ("^ " if ascii_mode else "▲ ")
        elif tone == "down":
            prefix = EMOJI_DOWN + " " if use_emoji else ("v " if ascii_mode else "▼ ")
        elif tone == "neutral":
            prefix = EMOJI_NEUTRAL + " " if use_emoji else ("- " if ascii_mode else "• ")
        for line in wrap_text(detail, inner, initial_indent=prefix, subsequent_indent=""):
            rows.append((line, "left", None))
    return rows


def _tile_box(
    item: dict[str, Any],
    box_width: int,
    ascii_mode: bool,
    emoji: bool,
    theme: Theme | None = None,
    min_height: int = 0,
) -> list[str]:
    inner = max(1, box_width - 4)
    ellipsis = "..." if ascii_mode else "…"
    rows = _tile_content(item, inner, ascii_mode, emoji, ellipsis)
    target_rows = max(len(rows), max(0, min_height - 2))
    while len(rows) < target_rows:
        rows.append(("", "left", None))

    if ascii_mode:
        border_top = "+" + "-" * (box_width - 2) + "+"
        border_bottom = border_top
        vt = "|"
    else:
        border_top = "╭" + "─" * (box_width - 2) + "╮"
        border_bottom = "╰" + "─" * (box_width - 2) + "╯"
        vt = "│"

    if theme is not None:
        border_top = theme.paint("border", border_top)
        border_bottom = theme.paint("border", border_bottom)
        side = theme.paint("border", vt)
    else:
        side = vt

    lines = [border_top]
    for text, align, role in rows:
        if theme is not None and role is not None and text:
            text = theme.paint(role, text)
        clipped = truncate(text, inner, ellipsis)
        padded = pad(clipped, inner, align)
        lines.append(side + " " + padded + " " + side)
    lines.append(border_bottom)
    return lines


def render_tiles(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render summary cards side by side with equal heights per row."""
    items: list[dict[str, Any]] = list(block["items"])
    natural = 0
    use_emoji = emoji and not ascii_mode
    for item in items:
        detail = sanitize(item.get("detail", ""))
        detail_prefix_width = 0
        if detail and item.get("tone") in ("up", "down", "neutral"):
            if use_emoji:
                prefix = EMOJI_UP + " "
            elif ascii_mode:
                prefix = "^ "
            else:
                prefix = "▲ "
            detail_prefix_width = display_width(prefix)
        chunks = [
            sanitize(item["label"]),
            _format_value(item["value"]),
            (" " * detail_prefix_width) + detail,
        ]
        natural = max(natural, max(display_width(chunk) for chunk in chunks) + 4)
    box_width = max(8, min(natural, width))
    columns = max(1, min(len(items), (width + 1) // (box_width + 1)))
    while columns > 1:
        candidate = (width - (columns - 1)) // columns
        if candidate >= 8:
            box_width = min(natural, candidate)
            break
        columns -= 1
    if columns == 1:
        box_width = min(natural, width)

    rows: list[str] = []
    for start in range(0, len(items), columns):
        group = items[start : start + columns]
        inner = max(1, box_width - 4)
        ellipsis = "..." if ascii_mode else "…"
        heights = [
            len(_tile_content(item, inner, ascii_mode, emoji, ellipsis)) + 2
            for item in group
        ]
        target_height = max(heights) if heights else 0
        boxes = [
            _tile_box(item, box_width, ascii_mode, emoji, theme, target_height)
            for item in group
        ]
        if len(rows):
            rows.append("")
        rows.extend(hstack(boxes, gap=1))
    return rows or [""]
