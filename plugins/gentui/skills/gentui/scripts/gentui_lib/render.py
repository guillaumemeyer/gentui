"""Top-level document rendering."""

from __future__ import annotations

from typing import Any

from . import charts, diagrams, progress, tables
from .canvas import panel, rule
from .mermaid_adapter import render_mermaid
from .schema import validate_document
from .theme import Theme
from .width import display_width, sanitize, truncate, wrap_text

SPACING_PRESETS = {
    "compact": {"gap": 0, "pad_x": 1, "pad_y": 0},
    "normal": {"gap": 1, "pad_x": 1, "pad_y": 0},
    "cozy": {"gap": 2, "pad_x": 2, "pad_y": 1},
}
MIN_COLUMN_WIDTH = 26


def _board_heading(
    title: str,
    subtitle: str,
    width: int,
    ascii_mode: bool,
    theme: Theme | None = None,
) -> list[str]:
    clean_title = sanitize(title)
    if not clean_title.strip() and not sanitize(subtitle).strip():
        return []
    lines: list[str] = []
    plain_lines: list[str] = []
    if clean_title.strip():
        for line in wrap_text(clean_title, width):
            plain_lines.append(line)
            lines.append(theme.paint("title", line) if theme is not None else line)
    clean_subtitle = sanitize(subtitle).strip()
    if clean_subtitle:
        for line in wrap_text(clean_subtitle, width):
            plain_lines.append(line)
            lines.append(theme.paint("subtitle", line) if theme is not None else line)
    underline_width = min(width, max((display_width(line) for line in plain_lines), default=0))
    char = "-" if ascii_mode else "═"
    banner = rule(underline_width, char, ascii_mode)
    lines.append(theme.paint("border", banner) if theme is not None else banner)
    return lines


def _renderer_for(block_type: str):
    return {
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
    }[block_type]


def _render_body(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool,
    emoji: bool,
    theme: Theme | None,
) -> list[str]:
    renderer = _renderer_for(block["type"])
    if block["type"] == "mermaid":
        return renderer(block, width, ascii_mode, theme=theme)
    return renderer(block, width, ascii_mode, emoji=emoji, theme=theme)


def _block_content(
    block: dict[str, Any],
    inner_width: int,
    ascii_mode: bool,
    emoji: bool,
    theme: Theme | None,
    ellipsis: str,
) -> list[str]:
    """Render block body plus optional subtitle, sized for a panel interior."""
    lines: list[str] = []
    subtitle = sanitize(block.get("subtitle", "")).strip()
    if subtitle:
        sub_lines = wrap_text(subtitle, max(1, inner_width))
        if theme is not None:
            sub_lines = [theme.paint("subtitle", line) for line in sub_lines]
        lines.extend(sub_lines)
        lines.append("")
    lines.extend(_render_body(block, inner_width, ascii_mode, emoji, theme))
    return [truncate(str(line).rstrip(), inner_width, ellipsis) for line in lines]


def render_block(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    emoji: bool = True,
    style: str = "round",
    spacing: str = "normal",
    theme: Theme | None = None,
    min_inner_height: int = 0,
) -> list[str]:
    """Render one block as a titled panel."""
    width = max(4, width)
    preset = SPACING_PRESETS.get(spacing, SPACING_PRESETS["normal"])
    pad_x = int(preset["pad_x"])
    pad_y = int(preset["pad_y"])
    inner_width = max(1, width - 2 - 2 * pad_x)
    ellipsis = "..." if ascii_mode else "…"
    content = _block_content(block, inner_width, ascii_mode, emoji, theme, ellipsis)
    return panel(
        content,
        width,
        title=str(block.get("title", "")),
        ascii_mode=ascii_mode,
        style=style,
        pad_x=pad_x,
        pad_y=pad_y,
        min_inner_height=min_inner_height,
        theme=theme,
        ellipsis=ellipsis,
    )


def _layout_rows(blocks: list[dict[str, Any]], columns: int) -> list[list[tuple[dict[str, Any], int, int]]]:
    """Pack blocks into rows according to layout columns and block spans."""
    rows: list[list[tuple[dict[str, Any], int, int]]] = []
    current: list[tuple[dict[str, Any], int, int]] = []
    column = 0
    for block in blocks:
        span = int(block.get("span", 1) or 1)
        span = max(1, min(columns, span))
        if column and column + span > columns:
            rows.append(current)
            current = []
            column = 0
        current.append((block, column, span))
        column += span
        if column >= columns:
            rows.append(current)
            current = []
            column = 0
    if current:
        rows.append(current)
    return rows


def _effective_columns(requested: int, width: int) -> int:
    if requested <= 1:
        return 1
    columns = min(4, requested)
    while columns > 1:
        candidate = (width - (columns - 1)) // columns
        if candidate >= MIN_COLUMN_WIDTH:
            return columns
        columns -= 1
    return 1


def render_document(
    data: dict[str, Any],
    width: int = 80,
    ascii_mode: bool = False,
    emoji: bool = True,
    validate: bool = True,
    style: str = "round",
    spacing: str = "normal",
    theme: Theme | None = None,
) -> str:
    """Validate and render a single block or a board to text."""
    if validate:
        validate_document(data)
    width = max(4, width)
    preset = SPACING_PRESETS.get(spacing, SPACING_PRESETS["normal"])
    gap = int(preset["gap"])
    ellipsis = "..." if ascii_mode else "…"
    lines: list[str] = []

    if "blocks" not in data:
        lines.extend(render_block(data, width, ascii_mode, emoji, style, spacing, theme))
        while lines and not lines[-1].strip():
            lines.pop()
        return "\n".join(lines) + "\n" if lines else ""

    board_title = data.get("title")
    board_subtitle = data.get("subtitle", "")
    if board_title or board_subtitle:
        lines.extend(_board_heading(str(board_title or ""), str(board_subtitle or ""), width, ascii_mode, theme))
        lines.append("")

    blocks: list[dict[str, Any]] = list(data["blocks"])
    layout = data.get("layout") or {}
    requested_columns = int(layout.get("columns", 1)) if isinstance(layout, dict) else 1
    columns = _effective_columns(requested_columns, width)
    pad_x = int(preset["pad_x"])
    pad_y = int(preset["pad_y"])

    if columns == 1:
        for index, block in enumerate(blocks):
            if index:
                lines.extend([""] * gap)
            lines.extend(render_block(block, width, ascii_mode, emoji, style, spacing, theme))
    else:
        base_available = width - (columns - 1)
        base_width = base_available // columns
        remainder = base_available % columns
        column_widths = [base_width + (1 if index < remainder else 0) for index in range(columns)]
        rows = _layout_rows(blocks, columns)
        for row_index, row in enumerate(rows):
            if row_index:
                lines.extend([""] * gap)
            rendered: list[tuple[int, int, list[str]]] = []
            target_height = 0
            for block, start, span in row:
                block_width = sum(column_widths[start : start + span]) + (span - 1)
                inner_width = max(1, block_width - 2 - 2 * pad_x)
                content = _block_content(block, inner_width, ascii_mode, emoji, theme, ellipsis)
                target_height = max(target_height, len(content))
                rendered.append((start, span, content))
            panels: list[list[str]] = []
            for (block, start, span), (_, _, content) in zip(row, rendered):
                block_width = sum(column_widths[start : start + span]) + (span - 1)
                panels.append(
                    panel(
                        content,
                        block_width,
                        title=str(block.get("title", "")),
                        ascii_mode=ascii_mode,
                        style=style,
                        pad_x=pad_x,
                        pad_y=pad_y,
                        min_inner_height=target_height,
                        theme=theme,
                        ellipsis=ellipsis,
                    )
                )
            # Join side by side with a one-cell gap between packed blocks.
            from .canvas import hstack

            lines.extend(hstack(panels, gap=1))

    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n" if lines else ""
