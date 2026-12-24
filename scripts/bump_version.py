#!/usr/bin/env python3
"""Bump the GentUI version in every manifest and the package init.

Usage:
    bump_version.py            bump minor (default)
    bump_version.py major      bump major
    bump_version.py minor      bump minor
    bump_version.py patch      bump patch
    bump_version.py 1.2.3      set an explicit version
    bump_version.py --check v1.2.3
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
JSON_FILES = [
    "plugins/gentui/plugin.json",
    "plugins/gentui/.claude-plugin/plugin.json",
    "plugins/gentui/.codex-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".grok-plugin/marketplace.json",
]
INIT_FILE = "plugins/gentui/skills/gentui/scripts/gentui_lib/__init__.py"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
JSON_VERSION_RE = re.compile(r'("version"\s*:\s*")[^"]*(")')
INIT_VERSION_RE = re.compile(r'(__version__\s*=\s*")[^"]*(")')


def _normalize(value: str) -> str:
    return value[1:] if value.startswith("v") else value


def _require_valid(value: str) -> str:
    if not VERSION_RE.match(value):
        raise SystemExit(f"invalid version {value!r}: expected MAJOR.MINOR.PATCH")
    return value


def read_versions(root: pathlib.Path = ROOT) -> dict[str, str]:
    versions = {}
    for relative in JSON_FILES:
        text = (root / relative).read_text(encoding="utf-8")
        matches = re.findall(r'"version"\s*:\s*"([^"]+)"', text)
        if len(matches) != 1:
            raise SystemExit(f"expected one version field in {relative}, found {len(matches)}")
        versions[relative] = matches[0]
    init_text = (root / INIT_FILE).read_text(encoding="utf-8")
    matches = re.findall(r'__version__\s*=\s*"([^"]+)"', init_text)
    if len(matches) != 1:
        raise SystemExit(f"expected one __version__ in {INIT_FILE}, found {len(matches)}")
    versions[INIT_FILE] = matches[0]
    return versions


def current_version(root: pathlib.Path = ROOT) -> str:
    versions = read_versions(root)
    unique = set(versions.values())
    if len(unique) != 1:
        details = "\n".join(f"  {path}: {version}" for path, version in versions.items())
        raise SystemExit(f"version fields disagree:\n{details}")
    return unique.pop()


def bump_version(current: str, part: str) -> str:
    major, minor, patch = (int(piece) for piece in current.split("."))
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    if part == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise SystemExit(f"unknown bump part {part!r}")


def next_version(current: str, argument: str | None) -> str:
    if argument is None:
        return bump_version(current, "minor")
    if argument in {"major", "minor", "patch"}:
        return bump_version(current, argument)
    return _require_valid(_normalize(argument))


def write_version(new_version: str, root: pathlib.Path = ROOT) -> None:
    _require_valid(new_version)
    for relative in JSON_FILES:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        updated, count = JSON_VERSION_RE.subn(rf"\g<1>{new_version}\g<2>", text)
        if count != 1:
            raise SystemExit(f"expected one version field in {relative}, found {count}")
        path.write_text(updated, encoding="utf-8")
    path = root / INIT_FILE
    text = path.read_text(encoding="utf-8")
    updated, count = INIT_VERSION_RE.subn(rf"\g<1>{new_version}\g<2>", text)
    if count != 1:
        raise SystemExit(f"expected one __version__ in {INIT_FILE}, found {count}")
    path.write_text(updated, encoding="utf-8")


def check_version(expected: str, root: pathlib.Path = ROOT) -> None:
    expected = _normalize(expected)
    versions = read_versions(root)
    bad = {path: version for path, version in versions.items() if version != expected}
    if bad:
        details = "\n".join(f"  {path}: {version}" for path, version in bad.items())
        raise SystemExit(f"version fields do not match {expected}:\n{details}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?", help="major, minor, patch, or an explicit X.Y.Z")
    parser.add_argument("--check", metavar="REF", help="verify all version fields match REF")
    args = parser.parse_args(argv)

    if args.check is not None:
        check_version(args.check)
        print(f"all version fields match {_normalize(args.check)}")
        return 0

    current = current_version()
    target = next_version(current, args.version)
    write_version(target)
    print(f"{current} -> {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
