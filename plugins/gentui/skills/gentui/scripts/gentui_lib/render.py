"""Top-level document rendering."""

from __future__ import annotations

from typing import Any

from . import charts, diagrams, progress, tables
from .canvas import RESET, paint, rule
from .mermaid_adapter import render_mermaid
from .schema import validate_document
from .width import display_width, sanitize, truncate, wrap_text

BOLD_CYAN = "1;36"


def _heading(
    title: str,
    width: int,
    ascii_mode: bool,
    color: bool,
    board: bool = False,
) -> list[str]:
    wrapped = wrap_text(sanitize(title), width)
    if not wrapped or not wrapped[0].strip():
        return []
    underline_width = min(width, max(display_width(line) for line in wrapped))
    char = "═" if board else "─"
    lines = list(wrapped)
    lines.append(rule(underline_width, char, ascii_mode))
    if color:
        lines = [paint(line, BOLD_CYAN, True) if index < len(wrapped) else line for index, line in enumerate(lines)]
    return lines


_RENDERERS = {
    "chart": charts.render_chart,
    "table": tables.render_table,
    "timeline": diagrams.render_timeline,
    "photos": diagrams.render_photos,
    "flow": diagrams.render_flow,
    "progress": progress.render_progress,
    "tiles": progress.render_tiles,
    "sources": diagrams.render_sources,
    "mermaid": render_mermaid,
    "text": diagrams.render_text,
}


def _clean_body(lines: list[str], width: int, ascii_mode: bool) -> list[str]:
    ellipsis = "..." if ascii_mode else "…"
    cleaned = []
    for line in lines:
        text_line = str(line).rstrip()
        if "\x1b" in text_line:
            cleaned.append(text_line)
        else:
            cleaned.append(truncate(text_line, width, ellipsis).rstrip())
    return cleaned or [""]


def render_block(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    color: bool = True,
) -> list[str]:
    """Render one block, including its optional heading."""
    width = max(4, width)
    renderer = _RENDERERS[block["type"]]
    lines: list[str] = []
    title = block.get("title")
    if title:
        lines.extend(_heading(title, width, ascii_mode, color))
        lines.append("")
    if block["type"] == "mermaid":
        body_lines = renderer(block, width, ascii_mode)
    else:
        body_lines = renderer(block, width, ascii_mode, color=color)
    body = _clean_body(body_lines, width, ascii_mode)
    lines.extend(body)
    return lines


def render_document(
    data: dict[str, Any],
    width: int = 80,
    ascii_mode: bool = False,
    color: bool = True,
    validate: bool = True,
) -> str:
    """Validate and render a single block or a board to text."""
    if validate:
        validate_document(data)
    width = max(4, width)
    lines: list[str] = []
    if "blocks" in data:
        board_title = data.get("title")
        if board_title:
            lines.extend(_heading(board_title, width, ascii_mode, color, board=True))
            lines.append("")
        for index, block in enumerate(data["blocks"]):
            if index:
                lines.append("")
            lines.extend(render_block(block, width, ascii_mode, color))
    else:
        lines.extend(render_block(data, width, ascii_mode, color))
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n" if lines else ""
