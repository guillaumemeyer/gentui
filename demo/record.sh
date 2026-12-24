#!/usr/bin/env bash
# Record the demo clips with VHS. Run from anywhere; output lands in demo/.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DEMO="$ROOT/demo"
WORKDIR=/tmp/gentui-demo
MODE=grok
FORMAT=gif

while [[ $# -gt 0 ]]; do
  case "$1" in
    grok|render) MODE=$1; shift ;;
    gif|mp4|webm) FORMAT=$1; shift ;;
    -h|--help)
      echo "Usage: demo/record.sh [grok|render] [gif|mp4|webm]"
      echo "  grok   live Grok Build session (default), output demo/gentui-demo.<fmt>"
      echo "  render deterministic renderer demo, output demo/gentui-demo-render.<fmt>"
      exit 0
      ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

command -v vhs >/dev/null || { echo "vhs is required: https://github.com/charmbracelet/vhs" >&2; exit 1; }

if [[ $MODE == grok ]]; then
  command -v grok >/dev/null || { echo "grok is required for the live session demo" >&2; exit 1; }
  rm -rf "$WORKDIR"
  mkdir -p "$WORKDIR"
  # Remove any stored trust decision for the scratch directory so the tape
  # sees the same trust prompt on every take.
  python3 - "$WORKDIR" <<'PY'
import re, sys
from pathlib import Path

workdir = sys.argv[1]
path = Path.home() / ".grok" / "trusted_folders.toml"
if path.exists():
    text = path.read_text()
    blocks = re.split(r"(?m)^(?=\[)", text)
    header = f'[folders."{workdir}"]'
    kept = [b for b in blocks if not b.startswith(header)]
    path.write_text("".join(kept))
PY
  tape="$DEMO/grok-session.tape"
  output="$DEMO/gentui-demo.$FORMAT"
else
  tape="$DEMO/render.tape"
  output="$DEMO/gentui-demo-render.$FORMAT"
fi

cd "$ROOT"
vhs "$tape" -o "$output"
ls -lh "$output"
