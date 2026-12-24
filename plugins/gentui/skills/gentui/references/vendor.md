# Vendored termaid

gentui bundles termaid for offline Mermaid rendering.

| Field | Value |
|---|---|
| Package | termaid |
| Version | 0.16.0 |
| Tag | v0.16.0 |
| Source | https://github.com/fasouto/termaid |
| Licence | MIT, Copyright (c) 2026 Fabio Souto |
| Tree checksum | `df64c539ea3fae666fd6399b24ca69acd7050f2ba9952bf65677b74fa1b65e88` |

`scripts/vendor/VENDOR.json` is the machine-readable record. It holds the tag, version, tree checksum and licence checksum. `scripts/vendor/LICENSE.termaid` holds the licence text.

## Included files

`scripts/vendor/termaid/` is a copy of termaid `src/termaid` at tag `v0.16.0`. It leaves out tests, the `rich` and `textual` extras, Claude Code hooks and marketplace files.

gentui needs Python 3.10 or later. termaid needs Python 3.9 or later, so one interpreter runs both.

## Update

```bash
python3 scripts/update_vendor.py
```

The script downloads the pinned tag archive, checks all paths, checks the package version, replaces `scripts/vendor/termaid`, copies the licence and rewrites `VENDOR.json`.

```bash
python3 scripts/update_vendor.py --check
```

The check compares the files with `VENDOR.json`. It exits 1 on a version or checksum difference. CI runs this check.

To move to another termaid release, change `TAG` and `VERSION` in `scripts/update_vendor.py`, run the update, update the table above and run the tests.
