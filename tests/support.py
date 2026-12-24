"""Shared paths and helpers for the gentui tests."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins" / "gentui"
SKILL_DIR = PLUGIN_DIR / "skills" / "gentui"
SCRIPTS_DIR = SKILL_DIR / "scripts"
VENDOR_DIR = SCRIPTS_DIR / "vendor"
EXAMPLES_DIR = ROOT / "examples"
GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
ENTRY_SCRIPT = SCRIPTS_DIR / "gentui.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from gentui_lib.render import render_document  # noqa: E402
from gentui_lib.width import display_width, strip_ansi  # noqa: E402


def render(
    data,
    width=80,
    ascii_mode=False,
    emoji=False,
    style="round",
    spacing="normal",
    theme=None,
):
    return render_document(
        data,
        width=width,
        ascii_mode=ascii_mode,
        emoji=emoji,
        style=style,
        spacing=spacing,
        theme=theme,
    )


def assert_fits(testcase, text, width):
    for number, line in enumerate(text.splitlines(), start=1):
        testcase.assertLessEqual(
            display_width(line),
            width,
            f"line {number} exceeds width {width}: {line!r}",
        )


def assert_no_ansi(testcase, text):
    testcase.assertNotIn("\x1b", text)
