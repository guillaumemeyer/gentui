"""Line-oriented drawing helpers for terminal boxes."""

from __future__ import annotations

from .theme import Theme
from .width import display_width, pad, sanitize, truncate, wrap_text

BOX_STYLES = {
    "round": ("╭", "─", "╮", "│", "╰", "╯"),
    "single": ("┌", "─", "┐", "│", "└", "┘"),
    "double": ("╔", "═", "╗", "║", "╚", "╝"),
    "heavy": ("┏", "━", "┓", "┃", "┗", "┛"),
}
BOX_STYLE_NAMES = ("round", "single", "double", "heavy")

# Emoji accents give data markers visible color in plain-text chat transcripts.
EMOJI_BAR = "🟦"
EMOJI_UP = "🟢"
EMOJI_DOWN = "🔴"
EMOJI_NEUTRAL = "⚪"
EMOJI_FILL = "🟩"
EMOJI_EMPTY = "⬜"
EMOJI_NEG = "🟥"
EMOJI_WARN = "🟡"
SERIES_EMOJI = ("🟦", "🟨", "🟩", "🟥", "🟪", "🟧")


def _style_chars(style: str, ascii_mode: bool) -> tuple[str, str, str, str, str, str]:
    if ascii_mode:
        return ("+", "-", "+", "|", "+", "+")
    if style == "heavy":
        return ("┏", "━", "┓", "┃", "┗", "┛")
    return BOX_STYLES.get(style, BOX_STYLES["round"])


def _top_border(
    left: str,
    horizontal: str,
    right: str,
    width: int,
    title: str = "",
    theme: Theme | None = None,
    title_role: str = "accent",
) -> str:
    """Build a top border, embedding a title when one fits."""
    clean = sanitize(title).replace("\n", " ").strip()
    if clean and width >= 7:
        clean = truncate(clean, width - 5)
        rest = width - 5 - display_width(clean)
        pieces = [left, horizontal, " "]
        if theme is not None:
            prefix = theme.paint("border", left + horizontal + " ")
            title_text = theme.paint(title_role, clean)
            suffix = theme.paint("border", " " + horizontal * max(0, rest) + right)
            return prefix + title_text + suffix
        return "".join(pieces) + clean + " " + horizontal * max(0, rest) + right
    if theme is not None:
        return theme.paint("border", left + horizontal * max(0, width - 2) + right)
    return left + horizontal * max(0, width - 2) + right


def box(
    lines: list[str],
    max_width: int | None = None,
    ascii_mode: bool = False,
    style: str = "round",
    pad_x: int = 1,
    pad_y: int = 0,
    title: str = "",
    theme: Theme | None = None,
) -> list[str]:
    """Draw a box around content lines, wrapping when max_width is set."""
    tl, hz, tr, vt, bl, br = _style_chars(style, ascii_mode)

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

    clean_title = sanitize(title).replace("\n", " ").strip() if title else ""
    if clean_title:
        needed = display_width(clean_title) + 5
        if max_width is not None:
            needed = min(needed, max_width)
        outer_width = max(outer_width, needed)
        inner_width = max(1, outer_width - 2 - 2 * pad_x)

    top = _top_border(tl, hz, tr, outer_width, clean_title, theme)
    if theme is not None:
        bottom = theme.paint("border", bl + hz * max(0, outer_width - 2) + br)
        side = theme.paint("border", vt)
    else:
        bottom = bl + hz * max(0, outer_width - 2) + br
        side = vt

    pad_text = " " * pad_x
    side_lines: list[str] = []
    blank = side + " " * (outer_width - 2) + side
    for _ in range(max(0, pad_y)):
        side_lines.append(blank)
    for line in wrapped:
        side_lines.append(side + pad_text + pad(line, inner_width) + pad_text + side)
    for _ in range(max(0, pad_y)):
        side_lines.append(blank)
    return [top, *side_lines, bottom]


def panel(
    content: list[str],
    width: int,
    title: str = "",
    *,
    ascii_mode: bool = False,
    style: str = "round",
    pad_x: int = 1,
    pad_y: int = 0,
    min_inner_height: int = 0,
    theme: Theme | None = None,
    ellipsis: str = "…",
) -> list[str]:
    """Draw a titled panel of exactly `width` cells around content lines."""
    outer_width = max(4, width)
    inner_width = max(1, outer_width - 2 - 2 * pad_x)
    tl, hz, tr, vt, bl, br = _style_chars(style, ascii_mode)

    lines: list[str] = []
    for raw in content:
        if not raw:
            lines.append("")
            continue
        lines.append(truncate(raw, inner_width, ellipsis))
    while len(lines) < min_inner_height:
        lines.append("")

    top = _top_border(tl, hz, tr, outer_width, title, theme)
    if theme is not None:
        bottom = theme.paint("border", bl + hz * max(0, outer_width - 2) + br)
        side = theme.paint("border", vt)
    else:
        bottom = bl + hz * max(0, outer_width - 2) + br
        side = vt

    pad_text = " " * pad_x
    blank = side + " " * (outer_width - 2) + side
    result = [top]
    for _ in range(max(0, pad_y)):
        result.append(blank)
    for line in lines:
        result.append(side + pad_text + pad(line, inner_width) + pad_text + side)
    for _ in range(max(0, pad_y)):
        result.append(blank)
    result.append(bottom)
    return result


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
        "┏": "+",
        "┓": "+",
        "┗": "+",
        "┛": "+",
        "╞": "+",
        "╪": "+",
        "╡": "+",
        "╟": "+",
        "┊": ":",
        "┄": "-",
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
