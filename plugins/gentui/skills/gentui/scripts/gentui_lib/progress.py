"""Progress indicators and summary tiles."""

from __future__ import annotations

from typing import Any

from .canvas import hstack, paint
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
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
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
            plain_line = f"{label_text} {ring} {percent_text}"
            if color:
                line = (
                    f"{paint(label_text, '1', color)} "
                    f"{paint(ring, '36', color)} "
                    f"{paint(percent_text, '1', color)}"
                )
            else:
                line = plain_line
            if display_width(plain_line) > width:
                line = truncate(plain_line, width)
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
        fill_char = "#" if ascii_mode else BAR_FILL
        empty_char = "." if ascii_mode else BAR_EMPTY
        bar = fill_char * filled + empty_char * (bar_width - filled)
        plain_line = f"{label_text} {bracket_open}{bar}{bracket_close} {percent_text}"
        if color:
            line = (
                f"{paint(label_text, '1', color)} "
                f"{paint(bracket_open, '36', color)}"
                f"{paint(fill_char * filled, '32', color)}"
                f"{paint(empty_char * (bar_width - filled), '2', color)}"
                f"{paint(bracket_close, '36', color)} "
                f"{paint(percent_text, '1', color)}"
            )
        else:
            line = plain_line
        if display_width(plain_line) > width:
            line = truncate(plain_line, width)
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
    item: dict[str, Any], box_width: int, ascii_mode: bool, color: bool
) -> list[str]:
    inner = max(1, box_width - 4)
    ellipsis = "..." if ascii_mode else "…"
    label_lines = wrap_text(sanitize(item["label"]), inner)
    value_text = _format_value(item["value"])
    value_lines = wrap_text(value_text, inner)
    detail = sanitize(item.get("detail", ""))
    detail_lines: list[str] = []
    detail_code = "2"
    if detail:
        tone = item.get("tone")
        prefix = ""
        if tone == "up":
            prefix = "^ " if ascii_mode else "▲ "
            detail_code = "32"
        elif tone == "down":
            prefix = "v " if ascii_mode else "▼ "
            detail_code = "31"
        elif tone == "neutral":
            prefix = "- " if ascii_mode else "• "
        detail_lines = wrap_text(detail, inner, initial_indent=prefix, subsequent_indent="")

    content: list[tuple[str, str, str]] = []
    content.extend((line, "left", "2") for line in label_lines)
    content.extend((line, "center", "1") for line in value_lines)
    content.extend((line, "left", detail_code) for line in detail_lines)
    if ascii_mode:
        top = "+" + "-" * (box_width - 2) + "+"
        bottom = top
        vt = "|"
    else:
        top = "╭" + "─" * (box_width - 2) + "╮"
        bottom = "╰" + "─" * (box_width - 2) + "╯"
        vt = "│"
    border_top = (
        paint("+", "36", color)
        + paint("-" * (box_width - 2), "36", color)
        + paint("+", "36", color)
        if ascii_mode
        else paint("╭", "36", color)
        + paint("─" * (box_width - 2), "36", color)
        + paint("╮", "36", color)
    )
    border_bottom = (
        paint("+", "36", color)
        + paint("-" * (box_width - 2), "36", color)
        + paint("+", "36", color)
        if ascii_mode
        else paint("╰", "36", color)
        + paint("─" * (box_width - 2), "36", color)
        + paint("╯", "36", color)
    )
    vt_painted = paint(vt, "36", color)
    lines = [border_top]
    for text, align, code in content:
        clipped = truncate(text, inner, ellipsis)
        padded = pad(clipped, inner, align)
        lines.append(
            vt_painted + " " + paint(padded, code, color) + " " + vt_painted
        )
    lines.append(border_bottom)
    return lines


def render_tiles(
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
) -> list[str]:
    """Render summary cards side by side."""
    items: list[dict[str, Any]] = list(block["items"])
    natural = 0
    for item in items:
        detail = sanitize(item.get("detail", ""))
        chunks = [
            sanitize(item["label"]),
            _format_value(item["value"]),
            detail,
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
        boxes = [_tile_box(item, box_width, ascii_mode, color) for item in group]
        if len(rows):
            rows.append("")
        rows.extend(hstack(boxes, gap=1))
    return rows or [""]
