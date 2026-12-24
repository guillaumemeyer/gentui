"""Command-line interface for gentui."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import fcntl
    import termios
except ImportError:  # Windows
    fcntl = None
    termios = None

AGENT_TERMINAL_MARGINS = {
    "grok": 20,
    "claude": 8,
    "codex": 8,
}
DEFAULT_TERMINAL_MARGIN = 8
MAX_ANCESTORS = 16

from .canvas import BOX_STYLE_NAMES
from .mermaid_adapter import render_mermaid
from .render import render_document
from .schema import ValidationError, validate_document
from .tabular import detect_format, parse_tabular, table_to_chart
from .theme import COLOR_MODES, THEME_NAMES, Theme, theme_from_env

TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "templates"
TEMPLATE_INFO = {
    "dashboard": "KPI tiles, trend, breakdown and table in a two-column layout",
    "weekly-report": "Week-over-week KPIs, bar target, progress and notes",
    "comparison": "Grouped columns, delta and status cells, stacked bars",
    "project-plan": "Milestones, progress, numbered flow and tiles",
    "release-notes": "Status callouts, badges, metrics and checklist",
    "incident-summary": "Severity callout, timeline, status table and trend",
    "showcase": "Every block type and chart kind on one board",
}


def _tty_columns(path: str) -> int | None:
    """Read the column count of a terminal device without using it for I/O."""
    if fcntl is None or termios is None:
        return None
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0)
    try:
        handle = os.open(path, flags)
    except OSError:
        return None
    try:
        rows, columns, _, _ = struct.unpack(
            "HHHH", fcntl.ioctl(handle, termios.TIOCGWINSZ, b"\0" * 8)
        )
    except OSError:
        return None
    finally:
        os.close(handle)
    return columns if columns > 0 else None


def _parent_pid(pid: int) -> int | None:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        return int(stat.rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        pass
    value = _ps_field(pid, "ppid")
    return int(value) if value.isdigit() else None


def _ps_field(pid: int, field: str) -> str:
    try:
        completed = subprocess.run(
            ["ps", "-o", f"{field}=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return completed.stdout.strip()


def _agent_name(pid: int) -> str | None:
    """Name the known TUI agent process, if `pid` is one."""
    comm = _ps_field(pid, "comm").replace("\\", "/").rsplit("/", 1)[-1].lower()
    for agent in AGENT_TERMINAL_MARGINS:
        if agent in comm:
            return agent
    for token in _ps_field(pid, "args").lower().split():
        for part in token.replace("\\", "/").split("/"):
            for agent in AGENT_TERMINAL_MARGINS:
                if part == agent or part.startswith(f"{agent}-"):
                    return agent
    return None


def _ancestor_terminal() -> tuple[int, str | None] | None:
    """Find the width and agent name of the terminal that owns this process."""
    pid = os.getpid()
    for _ in range(MAX_ANCESTORS):
        parent = _parent_pid(pid)
        if not parent or parent <= 1 or parent == pid:
            return None
        tty = _ps_field(parent, "tty")
        if tty and tty not in ("?", "??", "-"):
            path = tty if tty.startswith("/") else f"/dev/{tty}"
            columns = _tty_columns(path)
            if columns:
                return columns, _agent_name(parent)
        pid = parent
    return None


def detect_width() -> int:
    """Find the terminal width from COLUMNS, a TTY, /dev/tty or an agent's terminal."""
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
    ancestor = _ancestor_terminal()
    if ancestor:
        columns, agent = ancestor
        margin = AGENT_TERMINAL_MARGINS.get(agent or "", DEFAULT_TERMINAL_MARGIN)
        return max(1, columns - margin)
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


def _add_output_options(
    parser: argparse.ArgumentParser,
    *,
    allow_emoji: bool = True,
    allow_panel: bool = True,
) -> None:
    parser.add_argument(
        "--width",
        type=int,
        default=None,
        help="output width in cells (default: COLUMNS, the terminal, or the agent's terminal)",
    )
    parser.add_argument("--ascii", action="store_true", help="use ASCII-only output")
    if allow_emoji:
        parser.add_argument(
            "--emoji",
            action=argparse.BooleanOptionalAction,
            default=True,
            help="use emoji color accents (default); --no-emoji disables them",
        )
    if allow_panel:
        parser.add_argument(
            "--style",
            choices=BOX_STYLE_NAMES,
            default="round",
            help="panel border style (default: round)",
        )
        spacing_group = parser.add_mutually_exclusive_group()
        spacing_group.add_argument("--compact", action="store_true", help="tight spacing with no blank lines between panels")
        spacing_group.add_argument("--cozy", action="store_true", help="airy spacing with padded panels")
    parser.add_argument(
        "--theme",
        choices=THEME_NAMES,
        default=None,
        help="enable ANSI palette theme (default: plain; env: GENTUI_THEME)",
    )
    parser.add_argument(
        "--color-mode",
        choices=COLOR_MODES,
        default=None,
        help="ANSI color depth for themes (default: auto)",
    )
    parser.add_argument("--no-color", action="store_true", help="disable ANSI themes")
    parser.add_argument("--copy", action="store_true", help="also copy the rendered output to the clipboard")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gentui.py",
        description="Render compact JSON blocks, tabular data and Mermaid diagrams as terminal text.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    render_parser = subparsers.add_parser("render", help="render a block, board, CSV or Markdown table")
    render_parser.add_argument("input", help="JSON, CSV or Markdown table file path, or - for stdin")
    _add_output_options(render_parser)
    render_parser.add_argument(
        "--chart",
        default=None,
        help="render CSV/Markdown data as a chart kind: bar, line, scatter or donut",
    )
    render_parser.add_argument("--x", default=None, help="label column for --chart")
    render_parser.add_argument(
        "--y",
        action="append",
        default=None,
        help="numeric value column for --chart (repeat for multiple series)",
    )
    render_parser.add_argument("--title", default=None, help="title for CSV or Markdown input")

    mermaid_parser = subparsers.add_parser("mermaid", help="render a Mermaid source file")
    mermaid_parser.add_argument("input", help="Mermaid file path, or - for stdin")
    _add_output_options(mermaid_parser, allow_emoji=False, allow_panel=False)

    demo_parser = subparsers.add_parser("demo", help="render the showcase board with every block type")
    _add_output_options(demo_parser)

    template_parser = subparsers.add_parser("template", help="list templates or print one as JSON")
    template_parser.add_argument("name", help="template name, or 'list'")
    return parser


def _resolve_theme(args: argparse.Namespace, parser: argparse.ArgumentParser) -> Theme | None:
    try:
        return theme_from_env(
            getattr(args, "theme", None),
            disabled=bool(getattr(args, "no_color", False)),
            mode=getattr(args, "color_mode", None),
        )
    except ValueError as error:
        parser.error(str(error))
        return None


def _spacing(args: argparse.Namespace) -> str:
    if getattr(args, "compact", False):
        return "compact"
    if getattr(args, "cozy", False):
        return "cozy"
    return "normal"


def _load_json(raw: str) -> dict[str, Any]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValidationError(f"invalid JSON: {error.msg} at line {error.lineno} column {error.colno}") from error
    if not isinstance(data, dict):
        raise ValidationError("input must be a JSON object")
    return data


def _render_input(args: argparse.Namespace, raw: str, theme: Theme | None) -> str:
    if detect_format(raw) != "json":
        if args.chart and (not args.x or not args.y):
            raise ValidationError("--chart needs --x and --y columns")
        if not args.chart and (args.x or args.y):
            raise ValidationError("'--x' and '--y' require '--chart'")
        table = parse_tabular(raw, title=args.title)
        if args.chart:
            document = table_to_chart(table, args.chart, args.x, args.y, title=args.title)
        else:
            document = table
    else:
        if args.chart or args.x or args.y:
            raise ValidationError("--chart, --x and --y only apply to CSV or Markdown table input")
        if args.title:
            raise ValidationError("--title only applies to CSV or Markdown table input")
        document = _load_json(raw)
    return render_document(
        document,
        width=args._width,
        ascii_mode=bool(args.ascii),
        emoji=bool(getattr(args, "emoji", False)),
        style=getattr(args, "style", "round"),
        spacing=_spacing(args),
        theme=theme,
    )


def _template_names() -> list[str]:
    if not TEMPLATE_DIR.is_dir():
        return []
    return sorted(path.stem for path in TEMPLATE_DIR.glob("*.json"))


def _run_template(name: str) -> int:
    names = _template_names()
    if name == "list":
        for template_name in names:
            description = TEMPLATE_INFO.get(template_name, "")
            print(f"{template_name:16} {description}".rstrip())
        return 0
    if name not in names:
        print(
            f"gentui: unknown template '{name}'. Available: {', '.join(names) or 'none'}",
            file=sys.stderr,
        )
        return 1
    raw = (TEMPLATE_DIR / f"{name}.json").read_text(encoding="utf-8")
    sys.stdout.write(raw if raw.endswith("\n") else raw + "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "template":
        return _run_template(args.name)
    if args.width is not None and args.width <= 0:
        parser.error("--width must be positive")
    args._width = args.width if args.width is not None else detect_width()
    theme = _resolve_theme(args, parser)

    if args.command == "mermaid":
        try:
            raw = _read_input(args.input)
        except OSError as error:
            print(f"gentui: cannot read {args.input}: {error}", file=sys.stderr)
            return 1
        lines = render_mermaid(
            {"type": "mermaid", "source": raw},
            width=args._width,
            ascii_mode=bool(args.ascii),
            theme=theme,
        )
        output = "\n".join(lines) + "\n" if lines else ""
    elif args.command == "demo":
        path = TEMPLATE_DIR / "showcase.json"
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as error:
            print(f"gentui: cannot read showcase template: {error}", file=sys.stderr)
            return 1
        try:
            document = _load_json(raw)
            output = render_document(
                document,
                width=args._width,
                ascii_mode=bool(args.ascii),
                emoji=bool(args.emoji),
                style=args.style,
                spacing=_spacing(args),
                theme=theme,
            )
        except ValidationError as error:
            print(f"gentui: {error}", file=sys.stderr)
            return 1
    else:
        try:
            raw = _read_input(args.input)
        except OSError as error:
            print(f"gentui: cannot read {args.input}: {error}", file=sys.stderr)
            return 1
        try:
            output = _render_input(args, raw, theme)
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
