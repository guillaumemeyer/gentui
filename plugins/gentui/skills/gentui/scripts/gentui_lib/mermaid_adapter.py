"""Render Mermaid diagrams through the vendored termaid package."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from .theme import Theme
from .width import display_width, sanitize, strip_ansi, truncate, wrap_text

VENDOR_DIR = Path(__file__).resolve().parent.parent / "vendor"


def _fallback(source: str, width: int, reason: str, ascii_mode: bool) -> list[str]:
    ellipsis = "..." if ascii_mode else "…"
    warning = truncate(f"[mermaid] could not render: {reason}", width, ellipsis)
    lines = [warning]
    for raw_line in source.splitlines() or [source]:
        if not raw_line.strip():
            lines.append("")
            continue
        for wrapped in wrap_text(raw_line, width):
            lines.append(truncate(wrapped, width, ellipsis))
    return lines


def _run_termaid(
    source: str, width: int, ascii_mode: bool, styled: bool
) -> tuple[subprocess.CompletedProcess[str] | None, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(VENDOR_DIR) + (os.pathsep + existing if existing else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    command = [
        sys.executable,
        "-m",
        "termaid",
        "--width",
        str(max(10, width)),
    ]
    if ascii_mode:
        command.append("--ascii")
    if styled:
        command.extend(["--format", "styled-json"])
    try:
        completed = subprocess.run(
            command,
            input=source,
            text=True,
            capture_output=True,
            timeout=30,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError as error:
        return None, sanitize(error)
    if completed.returncode != 0 or not completed.stdout.strip():
        reason_source = completed.stderr.strip().splitlines()
        reason = sanitize(reason_source[0]) if reason_source else f"exit {completed.returncode}"
        if len(reason) > 120:
            reason = reason[:117] + "..."
        return None, reason
    return completed, ""


def _fit_styled(line: str, width: int, ellipsis: str) -> str:
    if display_width(line) <= width:
        return line
    return truncate(strip_ansi(line), width, ellipsis)


def render_mermaid(
    block: dict[str, Any],
    width: int,
    ascii_mode: bool = False,
    theme: Theme | None = None,
) -> list[str]:
    """Render Mermaid source through termaid with a source fallback.

    When a theme is active, termaid's styled-json output is mapped to the
    gentui palette so diagram nodes, edges and labels follow the theme.
    """
    source = sanitize(block["source"])
    if not source.strip():
        return ["[mermaid] empty source"]
    if not VENDOR_DIR.is_dir():
        return _fallback(source, width, "vendored termaid is missing", ascii_mode)

    ellipsis = "..." if ascii_mode else "…"
    if theme is not None:
        completed, reason = _run_termaid(source, width, ascii_mode, styled=True)
        if completed is not None:
            try:
                payload = json.loads(completed.stdout)
                styled_lines = payload["lines"]
                output: list[str] = []
                for chunks in styled_lines:
                    line = "".join(
                        theme.paint_key(str(chunk.get("style", "default")), str(chunk.get("text", "")))
                        for chunk in chunks
                    )
                    output.append(_fit_styled(line.rstrip(), width, ellipsis))
                if output:
                    return output
            except (ValueError, KeyError, TypeError):
                pass
        else:
            return _fallback(source, width, reason, ascii_mode)

    completed, reason = _run_termaid(source, width, ascii_mode, styled=False)
    if completed is None:
        return _fallback(source, width, reason, ascii_mode)
    output = []
    for line in strip_ansi(completed.stdout).splitlines():
        output.append(truncate(line.rstrip(), width, ellipsis))
    return output or _fallback(source, width, "empty output", ascii_mode)
