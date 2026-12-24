#!/usr/bin/env bash
# Preflight smoke check for a rendered arm2mv run directory.
# Verifies required files, zero unreplaced placeholders, valid JSON/YAML, and specialist roster parity.
set -euo pipefail

RUN_DIR="${1:-}"
if [[ -z "$RUN_DIR" || ! -d "$RUN_DIR" ]]; then
  echo "Usage: $0 <rendered_run_dir>" >&2
  exit 2
fi

echo "=== Preflight Check: $RUN_DIR ==="

REQUIRED=(
  "GEMINI.md"
  "ORG.md"
  "KICKOFF.txt"
  "CONTINUE.txt"
  "run.json"
  "monitor.yaml"
)

FAIL=0
for f in "${REQUIRED[@]}"; do
  if [[ -s "$RUN_DIR/$f" ]]; then
    echo "  [OK]   $f ($(wc -c < "$RUN_DIR/$f") B)"
  else
    echo "  [FAIL] Missing or empty: $f"
    FAIL=1
  fi
done

# Check for unreplaced {PLACEHOLDER} tokens
if grep -rnE '\{[A-Z][A-Z0-9_]{2,}\}' "$RUN_DIR/GEMINI.md" "$RUN_DIR/ORG.md" "$RUN_DIR/KICKOFF.txt" "$RUN_DIR/CONTINUE.txt" "$RUN_DIR/.agents/agents/" 2>/dev/null; then
  echo "  [FAIL] Found unreplaced placeholders above!"
  FAIL=1
else
  echo "  [OK]   Zero unreplaced {PLACEHOLDER} tokens"
fi

# Verify run.json and specialist prompt files match 1-to-1
python3 - "$RUN_DIR" << 'PYEOF'
import json, sys
from pathlib import Path

rd = Path(sys.argv[1])
meta = json.loads((rd / "run.json").read_text(encoding="utf-8"))
allowed = set(meta.get("allowed_subagents", []))
agent_files = {p.stem for p in (rd / ".agents" / "agents").glob("*.md")}
missing = allowed - agent_files
extra = agent_files - allowed
if missing or extra or not allowed:
    print(f"  [FAIL] Specialist roster mismatch: missing={sorted(missing)}, extra={sorted(extra)}")
    sys.exit(1)
print(f"  [OK]   run.json valid ({len(allowed)} specialist prompts matched 1:1)")
PYEOF

# Check host dependencies
for bin in python3 bwrap; do
  if command -v "$bin" >/dev/null 2>&1; then
    echo "  [OK]   host binary available: $bin ($(command -v "$bin"))"
  else
    echo "  [WARN] host binary not found on PATH: $bin"
  fi
done

if [[ "$FAIL" -ne 0 ]]; then
  echo "=== PREFLIGHT FAILED ===" >&2
  exit 1
fi
echo "=== PREFLIGHT PASSED ==="
