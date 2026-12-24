"""Display width, sanitizing and wrapping helpers for terminal text."""

from __future__ import annotations

import re
import unicodedata

ANSI_CSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
ANSI_OSC_RE = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
ANSI_OTHER_RE = re.compile(r"\x1b[@-_]")

_EMOJI_RANGES = (
    (0x231A, 0x231B),
    (0x23E9, 0x23EC),
    (0x23F0, 0x23F3),
    (0x25FD, 0x25FE),
    (0x2614, 0x2615),
    (0x2648, 0x2653),
    (0x267F, 0x267F),
    (0x2693, 0x2693),
    (0x26A1, 0x26A1),
    (0x26AA, 0x26AB),
    (0x26BD, 0x26BE),
    (0x26C4, 0x26C5),
    (0x26CE, 0x26CE),
    (0x26D4, 0x26D4),
    (0x26EA, 0x26EA),
    (0x26F2, 0x26F3),
    (0x26F5, 0x26F5),
    (0x26FA, 0x26FA),
    (0x26FD, 0x26FD),
    (0x2705, 0x2705),
    (0x270A, 0x270B),
    (0x2728, 0x2728),
    (0x274C, 0x274C),
    (0x274E, 0x274E),
    (0x2753, 0x2755),
    (0x2757, 0x2757),
    (0x2795, 0x2797),
    (0x27B0, 0x27B0),
    (0x27BF, 0x27BF),
    (0x2B1B, 0x2B1C),
    (0x2B50, 0x2B50),
    (0x2B55, 0x2B55),
    (0x1F000, 0x1FAFF),
)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    if "\x1b" not in text:
        return text
    text = ANSI_OSC_RE.sub("", text)
    text = ANSI_CSI_RE.sub("", text)
    return ANSI_OTHER_RE.sub("", text)


def sanitize(value: object) -> str:
    """Convert a value to a safe single terminal string."""
    if value is None:
        return ""
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    text = strip_ansi(text)
    text = text.replace("\t", "    ")
    out = []
    for ch in text:
        if ch == "\n":
            out.append(ch)
            continue
        if ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F:
            continue
        out.append(ch)
    return "".join(out)


def _is_wide_emoji(code: int) -> bool:
    for low, high in _EMOJI_RANGES:
        if low <= code <= high:
            return True
    return False


def char_width(ch: str) -> int:
    """Return the cell width of one character."""
    if not ch:
        return 0
    code = ord(ch)
    if code < 0x20 or code == 0x7F:
        return 0
    if ch == "\u200d" or ch in ("\ufe0e", "\ufe0f"):
        return 0
    category = unicodedata.category(ch)
    if category in ("Mn", "Me", "Cf"):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    if _is_wide_emoji(code):
        return 2
    return 1


def display_width(text: str) -> int:
    """Return the terminal cell width of text, ignoring ANSI codes."""
    plain = strip_ansi(text)
    return sum(char_width(ch) for ch in plain)


def truncate(text: str, limit: int, ellipsis: str = "…") -> str:
    """Fit text inside limit cells, adding an ellipsis when it is cut.

    Text that already fits keeps any ANSI styling. Text that is cut loses
    styling because escape sequences inside the cut cannot be balanced safely.
    """
    if limit <= 0:
        return ""
    if display_width(text) <= limit:
        return text
    text = strip_ansi(text)
    ellipsis = strip_ansi(ellipsis)
    ell_width = display_width(ellipsis)
    if ell_width >= limit:
        out = []
        used = 0
        for ch in ellipsis:
            w = char_width(ch)
            if used + w > limit:
                break
            out.append(ch)
            used += w
        return "".join(out)
    budget = limit - ell_width
    out = []
    used = 0
    for ch in text:
        w = char_width(ch)
        if used + w > budget:
            break
        out.append(ch)
        used += w
    return "".join(out).rstrip() + ellipsis


def pad(text: str, width: int, align: str = "left") -> str:
    """Pad text to exactly width cells. Text must already fit."""
    filler = max(0, width - display_width(text))
    if align == "right":
        return " " * filler + text
    if align == "center":
        left = filler // 2
        right = filler - left
        return " " * left + text + " " * right
    return text + " " * filler


def _chunks_for_width(word: str, width: int) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    used = 0
    for ch in word:
        w = char_width(ch)
        if w > width:
            continue
        if used + w > width and current:
            chunks.append("".join(current))
            current = []
            used = 0
        current.append(ch)
        used += w
    if current:
        chunks.append("".join(current))
    return chunks or [""]


def wrap_text(
    text: str,
    width: int,
    initial_indent: str = "",
    subsequent_indent: str = "",
) -> list[str]:
    """Wrap text to width cells, preserving explicit line breaks."""
    if width <= 0:
        return [""]
    text = sanitize(text)
    width = max(1, width)
    lines: list[str] = []
    emitted = False

    def append_line(content: str) -> None:
        nonlocal emitted
        prefix = initial_indent if not emitted else subsequent_indent
        lines.append((prefix + content).rstrip())
        emitted = True

    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        words = paragraph.split()
        current = ""
        for word in words:
            prefix = initial_indent if not emitted else subsequent_indent
            avail = max(1, width - display_width(prefix))
            if display_width(word) > avail:
                if current:
                    append_line(current)
                    current = ""
                pieces = _chunks_for_width(word, avail)
                for piece in pieces[:-1]:
                    append_line(piece)
                current = pieces[-1]
                continue
            candidate = word if not current else current + " " + word
            if display_width(candidate) <= avail:
                current = candidate
            else:
                if current:
                    append_line(current)
                current = word
        if current:
            append_line(current)
    return lines or [""]


def flatten_lines(lines: list[str], width: int) -> list[str]:
    """Truncate every line to width cells."""
    return [truncate(line, width) for line in lines]
