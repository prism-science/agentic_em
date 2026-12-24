#!/bin/sh
# Offline unit tests (no network). Host python with pytest vendored in .pydeps (pip --target; no system install).
cd "$(dirname "$0")"
PY=../EXPT_1/harness/local/envs/cctbx/bin/python
TMPDIR=../EXPT_1/harness/tmp PYTHONPATH=.pydeps:. PYTHONDONTWRITEBYTECODE=1 exec "$PY" -m pytest "$@"
