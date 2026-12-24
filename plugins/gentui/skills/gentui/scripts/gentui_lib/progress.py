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
from .width import display_width, pad, sanitize, truncate, wrap_text


RING_CHARS = ["○", "◔", "◑", "◕", "●"]
RING_ASCII = ["o", "o", "O", "O", "@"]
BAR_FILL = "█"
BAR_EMPTY = "░"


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
    block: dict[str, Any], width: int, ascii_mode: bool = False, emoji: bool = True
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


def _tile_box(
    item: dict[str, Any], box_width: int, ascii_mode: bool, emoji: bool
) -> list[str]:
    inner = max(1, box_width - 4)
    ellipsis = "..." if ascii_mode else "…"
    label_lines = wrap_text(sanitize(item["label"]), inner)
    value_lines = wrap_text(_format_value(item["value"]), inner)
    detail = sanitize(item.get("detail", ""))
    detail_lines: list[str] = []
    use_emoji = emoji and not ascii_mode
    if detail:
        tone = item.get("tone")
        prefix = ""
        if tone == "up":
            prefix = EMOJI_UP + " " if use_emoji else ("^ " if ascii_mode else "▲ ")
        elif tone == "down":
            prefix = EMOJI_DOWN + " " if use_emoji else ("v " if ascii_mode else "▼ ")
        elif tone == "neutral":
            prefix = EMOJI_NEUTRAL + " " if use_emoji else ("- " if ascii_mode else "• ")
        detail_lines = wrap_text(detail, inner, initial_indent=prefix, subsequent_indent="")

    if ascii_mode:
        border_top = "+" + "-" * (box_width - 2) + "+"
        border_bottom = border_top
        vt = "|"
    else:
        border_top = "╭" + "─" * (box_width - 2) + "╮"
        border_bottom = "╰" + "─" * (box_width - 2) + "╯"
        vt = "│"

    content: list[tuple[str, str]] = []
    content.extend((line, "left") for line in label_lines)
    content.extend((line, "center") for line in value_lines)
    content.extend((line, "left") for line in detail_lines)
    lines = [border_top]
    for text, align in content:
        clipped = truncate(text, inner, ellipsis)
        padded = pad(clipped, inner, align)
        lines.append(vt + " " + padded + " " + vt)
    lines.append(border_bottom)
    return lines


def render_tiles(
    block: dict[str, Any], width: int, ascii_mode: bool = False, emoji: bool = True
) -> list[str]:
    """Render summary cards side by side."""
    items: list[dict[str, Any]] = list(block["items"])
    natural = 0
    use_emoji = emoji and not ascii_mode
    for item in items:
        detail = sanitize(item.get("detail", ""))
        detail_prefix_width = 0
        if use_emoji and detail and item.get("tone") in ("up", "down", "neutral"):
            detail_prefix_width = display_width(EMOJI_UP + " ")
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
        boxes = [_tile_box(item, box_width, ascii_mode, emoji) for item in group]
        if len(rows):
            rows.append("")
        rows.extend(hstack(boxes, gap=1))
    return rows or [""]
