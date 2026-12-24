"""Render Mermaid diagrams through the vendored termaid package."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from .width import sanitize, strip_ansi, truncate, wrap_text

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


def render_mermaid(block: dict[str, Any], width: int, ascii_mode: bool = False) -> list[str]:
    """Render Mermaid source through termaid with a source fallback."""
    source = sanitize(block["source"])
    if not source.strip():
        return ["[mermaid] empty source"]
    if not VENDOR_DIR.is_dir():
        return _fallback(source, width, "vendored termaid is missing", ascii_mode)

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
        return _fallback(source, width, "timeout", ascii_mode)
    except OSError as error:
        return _fallback(source, width, sanitize(error), ascii_mode)

    if completed.returncode != 0 or not completed.stdout.strip():
        reason_source = completed.stderr.strip().splitlines()
        reason = sanitize(reason_source[0]) if reason_source else f"exit {completed.returncode}"
        if len(reason) > 120:
            reason = reason[:117] + "..."
        return _fallback(source, width, reason, ascii_mode)

    ellipsis = "..." if ascii_mode else "…"
    output: list[str] = []
    for line in strip_ansi(completed.stdout).splitlines():
        output.append(truncate(line.rstrip(), width, ellipsis))
    return output or _fallback(source, width, "empty output", ascii_mode)
