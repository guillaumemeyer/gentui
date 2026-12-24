#!/usr/bin/env python3
"""Vendor, verify or refresh the bundled copy of termaid.

Usage:
    python3 update_vendor.py            # fetch the pinned tag and refresh vendor/
    python3 update_vendor.py --check    # compare vendor/ with VENDOR.json
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

TAG = "v0.16.0"
VERSION = "0.16.0"
SOURCE_URL = "https://github.com/fasouto/termaid"
ARCHIVE_URL = f"https://github.com/fasouto/termaid/archive/refs/tags/{TAG}.tar.gz"
SCRIPT_DIR = Path(__file__).resolve().parent
VENDOR_DIR = SCRIPT_DIR / "vendor"
TERMAID_DIR = VENDOR_DIR / "termaid"
LICENSE_PATH = VENDOR_DIR / "LICENSE.termaid"
META_PATH = VENDOR_DIR / "VENDOR.json"


def tree_hash(root: Path) -> str:
    """Return a deterministic SHA-256 over relative paths and file bytes."""
    digest = hashlib.sha256()
    files = [
        path
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    ]
    for path in sorted(files, key=lambda item: item.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\x00")
        digest.update(path.read_bytes())
        digest.update(b"\x00")
    return digest.hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_version(termaid_dir: Path) -> str:
    init_file = termaid_dir / "__init__.py"
    text = init_file.read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise RuntimeError("no __version__ found in termaid/__init__.py")


def build_meta() -> dict[str, str]:
    return {
        "package": "termaid",
        "tag": TAG,
        "version": read_version(TERMAID_DIR),
        "source": SOURCE_URL,
        "sha256": tree_hash(TERMAID_DIR),
        "license_sha256": file_hash(LICENSE_PATH),
    }


def write_meta() -> None:
    meta = build_meta()
    META_PATH.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def check_vendor() -> list[str]:
    errors: list[str] = []
    if not TERMAID_DIR.is_dir():
        return ["vendor/termaid is missing"]
    if not LICENSE_PATH.is_file():
        errors.append("vendor/LICENSE.termaid is missing")
    if not META_PATH.is_file():
        errors.append("vendor/VENDOR.json is missing")
        return errors
    try:
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"vendor/VENDOR.json is invalid JSON: {error}"]
    if meta.get("tag") != TAG:
        errors.append(f"VENDOR.json tag {meta.get('tag')!r} differs from pinned {TAG!r}")
    version = read_version(TERMAID_DIR)
    if version != VERSION or meta.get("version") != VERSION:
        errors.append(
            f"version mismatch: package {version!r}, meta {meta.get('version')!r}, pinned {VERSION!r}"
        )
    actual = tree_hash(TERMAID_DIR)
    if actual != meta.get("sha256"):
        errors.append(f"termaid tree checksum mismatch: {actual} != {meta.get('sha256')}")
    if LICENSE_PATH.is_file():
        actual_license = file_hash(LICENSE_PATH)
        if actual_license != meta.get("license_sha256"):
            errors.append("LICENSE.termaid checksum mismatch")
    return errors


def _safe_extract_members(archive: tarfile.TarFile, prefix: str) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for member in archive.getmembers():
        if not member.isfile():
            continue
        name = member.name
        if not name.startswith(prefix):
            continue
        relative = name[len(prefix) :]
        if ".." in Path(relative).parts or Path(relative).is_absolute():
            raise RuntimeError(f"unsafe archive path: {name}")
        handle = archive.extractfile(member)
        if handle is None:
            continue
        result[relative] = handle.read()
    return result


def update_vendor() -> None:
    print(f"Fetching {ARCHIVE_URL}")
    with urllib.request.urlopen(ARCHIVE_URL, timeout=60) as response:
        payload = response.read()
    archive_prefix = f"termaid-{VERSION}/"
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
        package_files = _safe_extract_members(archive, archive_prefix + "src/termaid/")
        license_files = _safe_extract_members(archive, archive_prefix)
    if not package_files:
        raise RuntimeError("archive did not contain src/termaid")
    if "LICENSE" not in license_files:
        raise RuntimeError("archive did not contain LICENSE")

    with tempfile.TemporaryDirectory() as temp_dir:
        staging = Path(temp_dir)
        package_dir = staging / "termaid"
        for relative, content in package_files.items():
            destination = package_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
        if read_version(package_dir) != VERSION:
            raise RuntimeError(
                f"tag {TAG} contains version {read_version(package_dir)!r}, expected {VERSION!r}"
            )
        VENDOR_DIR.mkdir(parents=True, exist_ok=True)
        if TERMAID_DIR.exists():
            shutil.rmtree(TERMAID_DIR)
        shutil.copytree(package_dir, TERMAID_DIR)
        LICENSE_PATH.write_bytes(license_files["LICENSE"])
    write_meta()
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    print(f"Vendored termaid {meta['version']} ({meta['tag']}) sha256={meta['sha256']}")
    print(f"Updated {META_PATH}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the vendored tree")
    args = parser.parse_args(argv)
    if args.check:
        errors = check_vendor()
        if errors:
            for error in errors:
                print(f"update_vendor: {error}", file=sys.stderr)
            return 1
        print(f"Vendored termaid {VERSION} matches VENDOR.json")
        return 0
    update_vendor()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
