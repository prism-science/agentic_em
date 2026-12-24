#!/usr/bin/env bash
# Setup test driver: run sandbox_probe.sh in a run's sandbox through agent-exec (as the gateway would).
# Usage: run_sandbox_probe.sh <pod> <run> <sandbox-uid> <work_dir>
set -euo pipefail
POD=$1 RUN=$2 UID_=$3 WORK=$4
export KUBECONFIG=${KUBECONFIG:-$HOME/.kube/cluster-oidc.yaml}
P2=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853
ARGS=()
for j in J1 J2 J3 J4 J5 J6; do ARGS+=(--ro "$P2/$j"); done
ARGS+=(--ro /mnt/cryosparc-data/raw/EMPIAR-10853 --ro /mnt/diffuse-shared/agentic_EM/EXPT_1/tools --rw "$WORK")
kubectl -n diffuse exec -i "$POD" -c worker -- env -i /agentic/agent-exec --run "$RUN" --uid "$UID_" --mode fg "${ARGS[@]}" \
  -- "$(cat "$(dirname "$0")/sandbox_probe.sh")"
