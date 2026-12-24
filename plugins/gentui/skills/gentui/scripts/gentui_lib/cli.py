"""Command-line interface for gentui."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .render import render_document
from .schema import ValidationError


def detect_width() -> int:
    """Find the terminal width from COLUMNS, a TTY or the /dev/tty device."""
    env_width = os.environ.get("COLUMNS", "").strip()
    if env_width.isdigit():
        value = int(env_width)
        if value > 0:
            return value
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        try:
            size = os.get_terminal_size(stream.fileno())
            if size.columns > 0:
                return size.columns
        except (OSError, ValueError, AttributeError):
            pass
    try:
        with open("/dev/tty", "rb") as tty:
            size = os.get_terminal_size(tty.fileno())
            if size.columns > 0:
                return size.columns
    except OSError:
        pass
    return 80


def _read_input(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def _clipboard_commands() -> list[list[str]]:
    commands: list[list[str]] = []
    if sys.platform == "darwin":
        commands.append(["pbcopy"])
    elif os.name == "nt":
        commands.append(["clip"])
    else:
        if os.environ.get("WAYLAND_DISPLAY"):
            commands.append(["wl-copy"])
        commands.extend(
            [
                ["wl-copy"],
                ["xclip", "-selection", "clipboard"],
                ["xsel", "--clipboard", "--input"],
            ]
        )
    seen: set[tuple[str, ...]] = set()
    unique: list[list[str]] = []
    for command in commands:
        key = tuple(command)
        if key in seen:
            continue
        seen.add(key)
        unique.append(command)
    return unique


def copy_to_clipboard(text: str) -> tuple[bool, str]:
    """Copy text with the first available system clipboard tool."""
    errors: list[str] = []
    for command in _clipboard_commands():
        executable = shutil.which(command[0])
        if not executable:
            errors.append(f"{command[0]} not found")
            continue
        try:
            completed = subprocess.run(
                [executable, *command[1:]],
                input=text,
                text=True,
                capture_output=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as error:
            errors.append(f"{command[0]}: {error}")
            continue
        if completed.returncode == 0:
            return True, command[0]
        detail = (completed.stderr or "").strip()
        errors.append(f"{command[0]} failed: {detail or completed.returncode}")
    return False, "; ".join(errors) or "no clipboard tool available"


def _add_common(parser: argparse.ArgumentParser, allow_emoji: bool = True) -> None:
    parser.add_argument("input", help="JSON file path, or - for stdin")
    parser.add_argument("--width", type=int, default=None, help="output width in cells (default: COLUMNS or 80)")
    parser.add_argument("--ascii", action="store_true", help="use ASCII-only output")
    if allow_emoji:
        parser.add_argument(
            "--emoji",
            action=argparse.BooleanOptionalAction,
            default=True,
            help="use emoji color accents (default); --no-emoji disables them",
        )
    parser.add_argument("--copy", action="store_true", help="also copy the rendered output to the clipboard")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gentui.py",
        description="Render compact JSON blocks and Mermaid diagrams as terminal text.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    render_parser = subparsers.add_parser("render", help="render a block or board JSON file")
    _add_common(render_parser)
    mermaid_parser = subparsers.add_parser("mermaid", help="render a Mermaid source file")
    _add_common(mermaid_parser, allow_emoji=False)
    return parser


def _load_document(command: str, raw: str) -> dict[str, Any]:
    if command == "mermaid":
        return {"type": "mermaid", "source": raw}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValidationError(f"invalid JSON: {error.msg} at line {error.lineno} column {error.colno}") from error
    if not isinstance(data, dict):
        raise ValidationError("input must be a JSON object")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.width is not None and args.width <= 0:
        parser.error("--width must be positive")
    width = args.width if args.width is not None else detect_width()
    try:
        raw = _read_input(args.input)
    except OSError as error:
        print(f"gentui: cannot read {args.input}: {error}", file=sys.stderr)
        return 1
    try:
        document = _load_document(args.command, raw)
        ascii_mode = bool(args.ascii)
        emoji = bool(getattr(args, "emoji", False))
        output = render_document(document, width=width, ascii_mode=ascii_mode, emoji=emoji)
    except ValidationError as error:
        print(f"gentui: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(output)
    sys.stdout.flush()
    if args.copy:
        ok, detail = copy_to_clipboard(output)
        if not ok:
            print(f"gentui: could not copy to clipboard: {detail}", file=sys.stderr)
            return 1
    return 0
