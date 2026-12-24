#!/usr/bin/env bash
# agentic-em arm worker entrypoint (PID 1 is tini). Runs as root only to prepare root-owned helper
# state, then execs the stock CryoSPARC worker entrypoint as cryosparcuser (1500).
# Agent commands never pass through here; the gateway runs them via `kubectl exec ... agent-exec`.
set -euo pipefail
install -d -o root -g root -m 0711 /scratch /scratch/runs
install -d -o root -g root -m 0700 /run/agentic-jobs
install -d -o 1500 -g 1500 -m 0750 /scratch/cryosparc-cache
install -d -o 1500 -g 1500 -m 0750 /opt/cryosparc/home
exec setpriv --reuid=1500 --regid=1500 --init-groups --inh-caps=-all --no-new-privs \
  env HOME=/opt/cryosparc/home /usr/local/bin/cryosparc-worker
