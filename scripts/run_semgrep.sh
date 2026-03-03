#!/usr/bin/env bash
# Run Semgrep SAST and output JSON for Cursor/Claude auto-fix PoC.
# Usage: ./scripts/run_semgrep.sh [target_dir]
# Default target: markitdown/

set -e
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-$REPO_ROOT/markitdown}"
OUT_JSON="$REPO_ROOT/semgrep-findings.json"

echo "Running Semgrep on: $TARGET"
echo "Output (JSON): $OUT_JSON"
echo ""

# Use python3 -m semgrep so it works when scripts aren't on PATH
if ! python3 -m semgrep --help &>/dev/null; then
  echo "Semgrep not found. Install with: python3 -m pip install semgrep"
  exit 1
fi

# Scan with Python security rules; output JSON for tooling
python3 -m semgrep scan \
  --config "p/python" \
  --config "p/security-audit" \
  --json \
  -o "$OUT_JSON" \
  "$TARGET" \
  || true

# Also print human-readable summary
echo ""
echo "--- Summary (human-readable) ---"
python3 -m semgrep scan --config "p/python" --config "p/security-audit" "$TARGET" || true

echo ""
echo "Done. Feed $OUT_JSON to Cursor/Claude for auto-fix suggestions."
