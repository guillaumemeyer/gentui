"""Renderers for timeline, photos, sources, flow and text blocks."""

from __future__ import annotations

from typing import Any

from .canvas import box, paint
from .width import display_width, pad, sanitize, truncate, wrap_text


def _fit(plain: str, colored: str, width: int, ascii_mode: bool, color: bool) -> str:
    if color and display_width(plain) <= width:
        return colored
    return truncate(plain, width, "..." if ascii_mode else "…")


def render_timeline(
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
) -> list[str]:
    """Render timeline items as a vertical tree."""
    items = block["items"]
    dates = [sanitize(item.get("date", "")) for item in items]
    date_width = max((display_width(date) for date in dates), default=0)
    if date_width > max(0, width // 3):
        date_width = max(0, width // 3)
    marker = "*" if ascii_mode else "●"
    connector = "|" if ascii_mode else "│"

    lines: list[str] = []
    has_dates = date_width > 0
    for index, item in enumerate(items):
        date = truncate(dates[index], date_width, "..." if ascii_mode else "…")
        prefix_plain = f"{marker} "
        prefix_colored = paint(marker, "36", color) + " "
        cont = "  "
        if has_dates:
            date_field = pad(date, date_width)
            prefix_plain += date_field + "  "
            prefix_colored += paint(date_field, "2", color) + "  "
            cont += " " * date_width + "  "
        base = display_width(prefix_plain)
        available = max(1, width - base)
        title_lines = wrap_text(sanitize(item["title"]), available)
        lines.append(
            _fit(
                prefix_plain + title_lines[0],
                prefix_colored + title_lines[0],
                width,
                ascii_mode,
                color,
            )
        )
        for extra in title_lines[1:]:
            lines.append(truncate(cont + extra, width))
        detail = item.get("detail")
        if detail:
            detail_prefix_plain = connector + " "
            detail_prefix_colored = paint(connector, "2", color) + " "
            if has_dates:
                detail_prefix_plain += " " * date_width + "  "
                detail_prefix_colored += " " * date_width + "  "
            detail_lines = wrap_text(
                sanitize(detail),
                max(1, width - display_width(detail_prefix_plain)),
                subsequent_indent="",
            )
            for detail_line in detail_lines:
                lines.append(
                    _fit(
                        detail_prefix_plain + detail_line,
                        detail_prefix_colored + detail_line,
                        width,
                        ascii_mode,
                        color,
                    )
                )
        if index < len(items) - 1:
            lines.append(paint(connector, "2", color))
    return lines or [""]


def render_photos(
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
) -> list[str]:
    """Render link cards."""
    lines: list[str] = []
    for index, item in enumerate(block["items"]):
        if index:
            lines.append("")
        content = [sanitize(item["title"])]
        if item.get("credit"):
            content.append(sanitize(item["credit"]))
        content.append(sanitize(item["url"]))
        lines.extend(
            box(
                content,
                max_width=width,
                ascii_mode=ascii_mode,
                style="round",
                color=color,
            )
        )
    return lines


def render_sources(
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
) -> list[str]:
    """Render a numbered source list."""
    lines: list[str] = []
    for index, item in enumerate(block["items"], start=1):
        if index > 1:
            lines.append("")
        number = f"[{index}] "
        continuation = " " * display_width(number)
        available = max(1, width - display_width(number))
        title_lines = wrap_text(sanitize(item["title"]), available)
        lines.append(
            _fit(
                number + title_lines[0],
                paint(number, "36", color) + title_lines[0],
                width,
                ascii_mode,
                color,
            )
        )
        for extra in title_lines[1:]:
            lines.append(truncate(continuation + extra, width))
        url_lines = wrap_text(sanitize(item["url"]), max(1, width - len(continuation)))
        for url_line in url_lines:
            lines.append(
                _fit(
                    continuation + url_line,
                    continuation + paint(url_line, "34", color),
                    width,
                    ascii_mode,
                    color,
                )
            )
        note = item.get("note")
        if note:
            for note_line in wrap_text(sanitize(note), max(1, width - len(continuation))):
                lines.append(
                    _fit(
                        continuation + note_line,
                        continuation + paint(note_line, "2", color),
                        width,
                        ascii_mode,
                        color,
                    )
                )
    return lines or [""]


def render_flow(
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
) -> list[str]:
    """Render flow steps as boxes with labeled connectors."""
    steps: list[dict[str, Any]] = block["steps"]
    step_ids: list[str] = []
    id_to_label: dict[str, str] = {}
    for index, step in enumerate(steps):
        step_id = step.get("id") or str(index)
        step_ids.append(step_id)
        id_to_label[step_id] = sanitize(step["label"])
    edges: list[dict[str, Any]] = list(block.get("edges", []))
    outgoing: dict[str, list[dict[str, Any]]] = {step_id: [] for step_id in step_ids}
    for edge in edges:
        outgoing[edge["from"]].append(edge)

    arrow_down = "▼" if not ascii_mode else "v"
    arrow_right = "▶" if not ascii_mode else ">"
    branch_mid = "├" if not ascii_mode else "+"
    branch_end = "└" if not ascii_mode else "+"
    rail = "│" if not ascii_mode else "|"

    lines: list[str] = []
    connected_from_prev = False
    for index, step in enumerate(steps):
        if index and not connected_from_prev:
            lines.append("")
        step_id = step_ids[index]
        content = [sanitize(step["label"])]
        if step.get("detail"):
            content.append(sanitize(step["detail"]))
        lines.extend(
            box(
                content,
                max_width=width,
                ascii_mode=ascii_mode,
                style="round",
                color=color,
            )
        )
        step_edges = outgoing.get(step_id, [])
        next_id = step_ids[index + 1] if index + 1 < len(steps) else None
        if not step_edges:
            connected_from_prev = False
            continue
        if len(step_edges) == 1 and step_edges[0]["to"] == next_id:
            edge = step_edges[0]
            label = sanitize(edge.get("label", ""))
            connector = "  " + rail
            if label:
                connector += " " + label
            lines.append(paint(truncate(connector, width), "33", color))
            lines.append(paint(truncate("  " + arrow_down, width), "33", color))
            connected_from_prev = True
        else:
            for edge_index, edge in enumerate(step_edges):
                last = edge_index == len(step_edges) - 1
                branch = branch_end if last else branch_mid
                label = sanitize(edge.get("label", ""))
                target = id_to_label.get(edge["to"], edge["to"])
                stem = "-" if ascii_mode else "─"
                if label:
                    line = f"  {branch}{stem} {label} {stem}{arrow_right} {target}"
                else:
                    line = f"  {branch}{stem}{stem}{arrow_right} {target}"
                lines.append(paint(truncate(line, width), "33", color))
            connected_from_prev = False
    return lines or [""]


def render_text(
    block: dict[str, Any], width: int, ascii_mode: bool = False, color: bool = False
) -> list[str]:
    """Render a paragraph or note."""
    body = sanitize(block["body"])
    if block.get("style") == "note":
        prefix = "| " if ascii_mode else "│ "
        plain_lines = wrap_text(body, width, initial_indent=prefix, subsequent_indent=prefix)
        if not color:
            return plain_lines
        colored_lines = []
        for line in plain_lines:
            if line.startswith(prefix):
                colored_lines.append(paint(prefix, "36", True) + line[len(prefix) :])
            else:
                colored_lines.append(line)
        return colored_lines
    return wrap_text(body, width)
