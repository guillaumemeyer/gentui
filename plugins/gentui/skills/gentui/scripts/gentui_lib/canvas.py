"""Line-oriented drawing helpers for terminal boxes."""

from __future__ import annotations

from .width import display_width, pad, sanitize, wrap_text

BOX_STYLES = {
    "round": ("╭", "─", "╮", "│", "╰", "╯"),
    "single": ("┌", "─", "┐", "│", "└", "┘"),
    "double": ("╔", "═", "╗", "║", "╚", "╝"),
}

# Emoji accents give data markers visible color in plain-text chat transcripts.
EMOJI_BAR = "🟦"
EMOJI_UP = "🟢"
EMOJI_DOWN = "🔴"
EMOJI_NEUTRAL = "⚪"
EMOJI_FILL = "🟩"
EMOJI_EMPTY = "⬜"
EMOJI_NEG = "🟥"
SERIES_EMOJI = ("🟦", "🟨", "🟩", "🟥", "🟪", "🟧")


def box(
    lines: list[str],
    max_width: int | None = None,
    ascii_mode: bool = False,
    style: str = "round",
    pad_x: int = 1,
    pad_y: int = 0,
) -> list[str]:
    """Draw a box around content lines, wrapping when max_width is set."""
    if ascii_mode:
        tl, hz, tr, vt, bl, br = ("+", "-", "+", "|", "+", "+")
    else:
        tl, hz, tr, vt, bl, br = BOX_STYLES.get(style, BOX_STYLES["round"])

    clean_lines: list[str] = []
    for raw in lines:
        parts = sanitize(raw).split("\n")
        clean_lines.extend(parts or [""])
    if not clean_lines:
        clean_lines = [""]

    inner_limit = None
    if max_width is not None:
        inner_limit = max(1, max_width - 2 - 2 * pad_x)

    wrapped: list[str] = []
    for line in clean_lines:
        if inner_limit is not None and display_width(line) > inner_limit:
            wrapped.extend(wrap_text(line, inner_limit))
        else:
            wrapped.append(line)
    if not wrapped:
        wrapped = [""]

    inner_width = max(display_width(line) for line in wrapped)
    if inner_limit is not None:
        inner_width = min(inner_width, inner_limit)
    outer_width = inner_width + 2 + 2 * pad_x

    top = tl + hz * (outer_width - 2) + tr
    bottom = bl + hz * (outer_width - 2) + br
    pad_text = " " * pad_x
    side_lines: list[str] = []
    for _ in range(max(0, pad_y)):
        side_lines.append(vt + " " * (outer_width - 2) + vt)
    for line in wrapped:
        side_lines.append(
            vt + pad_text + pad(line, inner_width) + pad_text + vt
        )
    for _ in range(max(0, pad_y)):
        side_lines.append(vt + " " * (outer_width - 2) + vt)
    return [top, *side_lines, bottom]


def hstack(blocks: list[list[str]], gap: int = 1, align: str = "top") -> list[str]:
    """Join blocks of lines side by side."""
    if not blocks:
        return []
    widths = [max((display_width(line) for line in block), default=0) for block in blocks]
    height = max(len(block) for block in blocks)
    result: list[str] = []
    for row in range(height):
        parts = []
        for index, block in enumerate(blocks):
            if row < len(block):
                line = block[row]
            else:
                line = ""
            parts.append(pad(line, widths[index], align))
        result.append((" " * gap).join(parts).rstrip())
    return result


def rule(width: int, char: str = "─", ascii_mode: bool = False) -> str:
    """Return a horizontal rule of the requested width."""
    if ascii_mode:
        return "-" * max(0, width)
    return char * max(0, width)


ASCII_TRANSLATION = str.maketrans(
    {
        "─": "-",
        "━": "-",
        "═": "=",
        "│": "|",
        "┃": "|",
        "║": "|",
        "┌": "+",
        "┐": "+",
        "└": "+",
        "┘": "+",
        "├": "+",
        "┤": "+",
        "┬": "+",
        "┴": "+",
        "┼": "+",
        "╭": "+",
        "╮": "+",
        "╰": "+",
        "╯": "+",
        "╔": "+",
        "╗": "+",
        "╚": "+",
        "╝": "+",
        "▶": ">",
        "◀": "<",
        "▼": "v",
        "▲": "^",
        "►": ">",
        "◄": "<",
        "●": "*",
        "○": "o",
        "…": "...",
        "·": "-",
        "«": "<<",
        "»": ">>",
    }
)


def to_ascii(text: str) -> str:
    """Translate common Unicode drawing characters to ASCII."""
    return text.translate(ASCII_TRANSLATION)
