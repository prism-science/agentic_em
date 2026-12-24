#!/usr/bin/env bash
# P9: after a replicate's pod was deleted, the next pod is clean and the previous run's files are unreadable
# to a different run's sandbox. Run on the workstation (gateway-level test, like the launcher).
set -u
export KUBECONFIG=${KUBECONFIG:-$HOME/.kube/cluster-oidc.yaml}
H=$(cd "$(dirname "$0")/.." && pwd)
( cd "$H/gateway" && "$H/.venv/bin/python" -c "
from emgw import registry as R, worker as W
r=R.run('setup_test2','arm2'); W.apply(W.statefulset_manifest(r)); W.wait_ready(r, 1800); print('st2 recreated')" )
P=cryosparc-worker-st2-0
echo "## fresh container: start time, processes of previous sandbox uid 30042, background-job records"
kubectl -n diffuse get pod $P -o jsonpath='{.status.startTime}{"\n"}'
kubectl -n diffuse exec $P -c worker -- bash -c 'ps -eo uid,pid,cmd | awk "\$1==30042" | wc -l; ls -A /run/agentic-jobs | wc -l; ls /scratch/runs'
echo "## a DIFFERENT run (run name probe_next, uid 30041 = not setup_test2) in this pod: previous run's scratch, work dir, home?"
kubectl -n diffuse exec $P -c worker -- env -i /agentic/agent-exec --run probe_next --uid 30041 --mode fg \
  --ro /mnt/diffuse-shared/agentic_EM/EXPT_1/tools -- \
  'id; ls -A /scratch; ls /scratch/runs 2>&1; ls /mnt/diffuse-shared/agentic_EM/EXPT_1/setup_test/setup_test2 2>&1; ls -A /tmp /tmp/home; echo "HOME=$HOME"'
