#!/bin/bash
# H3/H4/H5b re-run for the new context layout (incident 2026-11-03). One fresh setup_test2 sandbox per arm, prompt mode.
# Waits for the account gate first (no request before the usage window resets).
set -u
H=$(cd "$(dirname "$0")/.." && pwd); cd "$H"
G=$(python3 -c "import json;print(int(json.load(open('results/account_gate.json'))['until']))" 2>/dev/null || echo 0)
while [ "$(date +%s)" -lt "$G" ]; do sleep 30; done
OUT=$H/logs/ctx_tests; mkdir -p "$OUT"
for arm in arm3 arm2 arm1; do
  .venv/bin/python render_runs.py --out runs --test-run setup_test=arm2 --test-run setup_test2=$arm >/dev/null || { echo "render failed"; exit 1; }
  [ -d sandboxes/setup_test2 ] && mv sandboxes/setup_test2 "$OUT/sandbox_before_$arm.$(date +%s)"
  (cd gateway && PYTHONPATH=. ../.venv/bin/python -c "
from emgw import registry as R, launcher
print('staged', launcher.stage_run_dir(R.run('setup_test2', test_arm='$arm')))") || exit 1
  echo "== $arm $(date -u +%T)"
  local/sandbox-run setup_test2 $arm prompt accept_ctx_$arm.txt 40 > "$OUT/$arm.stream.jsonl" 2> "$OUT/$arm.stderr"
  echo "exit $? $(date -u +%T)"
  mv sandboxes/setup_test2 "$OUT/sandbox_$arm"
done
echo CTX-TESTS-DONE
