#!/bin/bash
# H3/H4/H5/H5b/H7/S3 local context, hook, attribution, and scope acceptance tests for EXPT_1_AG (agy).
# Read-only on PRISM/CryoSPARC (runs cs info and scope-denied cs create only; creates no workspaces or jobs).
set -euo pipefail
H=$(cd "$(dirname "$0")/.." && pwd); cd "$H"
PY=$H/../../EXPT_1/harness/.venv/bin/python
OUT=$H/logs/ctx_tests; mkdir -p "$OUT"

"$PY" render_runs.py --out runs --test-run setup_test=arm3 --test-run setup_test2=arm1 >/dev/null
for pair in "setup_test2:arm1:accept_ag_arm1.txt:240" "setup_test:arm3:accept_ag_arm3.txt:300"; do
  IFS=: read -r run arm pf timeout_s <<< "$pair"
  rm -rf "sandboxes/$run"
  (cd gateway && PYTHONPATH=. "$PY" -c "
import json
from emgw import registry as R, launcher
R.RESULTS.mkdir(parents=True, exist_ok=True)
ta = R.RESULTS / 'test_arms.json'
d = json.loads(ta.read_text()) if ta.exists() else {}
d['$run'] = '$arm'
ta.write_text(json.dumps(d))
print('staged', '$run', '$arm', launcher.stage_run_dir(R.run('$run', test_arm='$arm'))[:12])")
  echo "== $run ($arm) $(date -u +%T)"
  local/sandbox-run "$run" "$arm" prompt "$pf" "$timeout_s" > "$OUT/$arm.stream.jsonl" 2> "$OUT/$arm.stderr"
  echo "exit $? $(date -u +%T)"
done
echo "CTX-TESTS-DONE"
