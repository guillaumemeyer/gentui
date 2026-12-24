"""Renderers for timeline, photos, sources, flow and text blocks."""

from __future__ import annotations

from typing import Any

from .canvas import box
from .theme import Theme
from .width import display_width, pad, sanitize, truncate, wrap_text

CALLOUTS = {
    "info": ("🔵", "ℹ", "i", "INFO", "info"),
    "ok": ("🟢", "✓", "+", "OK", "ok"),
    "warn": ("🟡", "!", "!", "WARN", "warn"),
    "error": ("🔴", "✗", "x", "ERROR", "error"),
}


def render_timeline(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render timeline items as a vertical tree."""
    items = block["items"]
    dates = [sanitize(item.get("date", "")) for item in items]
    date_width = max((display_width(date) for date in dates), default=0)
    if date_width > max(0, width // 3):
        date_width = max(0, width // 3)
    marker = "*" if ascii_mode else "●"
    connector = "|" if ascii_mode else "│"
    ellipsis = "..." if ascii_mode else "…"

    lines: list[str] = []
    has_dates = date_width > 0
    for index, item in enumerate(items):
        date = truncate(dates[index], date_width, ellipsis)
        prefix = f"{marker} "
        styled_prefix = prefix
        if theme is not None:
            styled_prefix = theme.paint("accent", marker) + " "
        cont = "  "
        if has_dates:
            padded_date = pad(date, date_width)
            prefix += padded_date + "  "
            cont += " " * date_width + "  "
            styled_prefix += (theme.paint("dim", padded_date) if theme is not None else padded_date) + "  "
        base = display_width(prefix)
        available = max(1, width - base)
        title_lines = wrap_text(sanitize(item["title"]), available)
        first_title = title_lines[0]
        lines.append(truncate(styled_prefix + theme.paint("title", first_title) if theme is not None else prefix + first_title, width, ellipsis))
        for extra in title_lines[1:]:
            lines.append(truncate(cont + extra, width))
        detail = item.get("detail")
        if detail:
            detail_prefix = connector + " "
            if has_dates:
                detail_prefix += " " * date_width + "  "
            detail_lines = wrap_text(
                sanitize(detail),
                max(1, width - display_width(detail_prefix)),
                subsequent_indent="",
            )
            for detail_line in detail_lines:
                lines.append(truncate(detail_prefix + detail_line, width, ellipsis))
        if index < len(items) - 1:
            lines.append(connector)
    return lines or [""]


def render_photos(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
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
                theme=theme,
            )
        )
    return lines


def render_sources(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render a numbered source list."""
    lines: list[str] = []
    ellipsis = "..." if ascii_mode else "…"
    for index, item in enumerate(block["items"], start=1):
        if index > 1:
            lines.append("")
        number = f"[{index}] "
        continuation = " " * display_width(number)
        available = max(1, width - display_width(number))
        title_lines = wrap_text(sanitize(item["title"]), available)
        styled_number = theme.paint("accent", f"[{index}]") + " " if theme is not None else number
        lines.append(truncate(styled_number + title_lines[0], width, ellipsis))
        for extra in title_lines[1:]:
            lines.append(truncate(continuation + extra, width))
        url_lines = wrap_text(sanitize(item["url"]), max(1, width - len(continuation)))
        for url_line in url_lines:
            url_text = theme.paint("dim", url_line) if theme is not None else url_line
            lines.append(truncate(continuation + url_text, width, ellipsis))
        note = item.get("note")
        if note:
            for note_line in wrap_text(sanitize(note), max(1, width - len(continuation))):
                lines.append(truncate(continuation + note_line, width, ellipsis))
    return lines or [""]


def render_flow(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render flow steps as numbered boxes with labeled connectors."""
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
    ellipsis = "..." if ascii_mode else "…"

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
                title=str(index + 1),
                theme=theme,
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
            lines.append(truncate(connector, width, ellipsis))
            lines.append(truncate("  " + arrow_down, width, ellipsis))
            connected_from_prev = True
        else:
            labels = [sanitize(edge.get("label", "")) for edge in step_edges]
            max_label = max((display_width(label) for label in labels), default=0)
            stem = "-" if ascii_mode else "─"
            for edge_index, edge in enumerate(step_edges):
                last = edge_index == len(step_edges) - 1
                branch = branch_end if last else branch_mid
                label = labels[edge_index]
                target = id_to_label.get(edge["to"], edge["to"])
                if max_label == 0:
                    line = f"  {branch}{stem}{stem}{arrow_right} {target}"
                elif label:
                    line = f"  {branch}{stem} {pad(label, max_label)} {stem}{arrow_right} {target}"
                else:
                    line = f"  {branch}{stem * (max_label + 4)}{arrow_right} {target}"
                lines.append(truncate(line, width, ellipsis))
            connected_from_prev = False
    return lines or [""]


def render_text(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    theme: Theme | None = None,
) -> list[str]:
    """Render a paragraph, note or callout."""
    body = sanitize(block["body"])
    style = block.get("style", "plain")
    action = sanitize(block.get("action", ""))
    ellipsis = "..." if ascii_mode else "…"
    lines: list[str] = []

    if style in ("plain", "note"):
        if style == "note":
            prefix = "| " if ascii_mode else "│ "
            lines = wrap_text(body, width, initial_indent=prefix, subsequent_indent=prefix)
        else:
            lines = wrap_text(body, width)
        if action:
            arrow = "-> " if ascii_mode else "→ "
            lead = ("| " if ascii_mode else "│ ") if style == "note" else ""
            action_prefix = lead + arrow
            action_cont = lead + " " * display_width(arrow)
            lines.extend(wrap_text(action, width, initial_indent=action_prefix, subsequent_indent=action_cont))
        return lines or [""]

    emoji_marker, plain_marker, ascii_marker, label, role = CALLOUTS[style]
    if emoji and not ascii_mode:
        marker = emoji_marker
    elif ascii_mode:
        marker = ascii_marker
    else:
        marker = plain_marker
    rail = "| " if ascii_mode else "│ "
    label_text = f"{marker} {label}"
    prefix = rail + label_text + "  "
    continuation = " " * display_width(prefix)
    if width - display_width(prefix) < 4:
        prefix = rail
        continuation = " " * display_width(rail)
        label_text = ""

    wrapped = wrap_text(body, width, initial_indent=prefix, subsequent_indent=continuation)
    if wrapped and theme is not None and label_text:
        styled_prefix = theme.paint("border", rail) + theme.paint(role, label_text) + "  "
        wrapped[0] = styled_prefix + wrapped[0][len(prefix):]
    lines.extend(truncate(line, width, ellipsis) for line in wrapped)
    if action:
        arrow = "-> " if ascii_mode else "→ "
        initial = continuation + arrow
        subsequent = continuation + " " * display_width(arrow)
        action_lines = wrap_text(action, width, initial_indent=initial, subsequent_indent=subsequent)
        if theme is not None and action_lines:
            styled = continuation + theme.paint(role, arrow) + action_lines[0][len(initial):]
            action_lines[0] = styled
        lines.extend(truncate(line, width, ellipsis) for line in action_lines)
    return lines or [""]
