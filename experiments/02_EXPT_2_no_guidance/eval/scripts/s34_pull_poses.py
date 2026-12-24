# EXPT_2 Section 3: pull the per-particle 3D poses of the arms' final maps, READ-ONLY.
#
# Port of EXPT_1 scripts/s34_pull_poses.py. The DATA pulled is identical (alignments3D/pose, the CryoSPARC
# rotation vector in rad, plus the half-set split); only the transport differs:
#   EXPT_1: kubectl exec on the master -> cryosparcm cli -> api.jobs.load_output in memory, base64 back.
#   EXPT_2: the local emgw gateway client (harness/gateway) -> the same api.jobs.load_output over the
#           CryoSPARC API. Nothing is created, queued, modified or deleted on PRISM; this only reads
#           the already-written output .cs of a completed job.
#
# Saves work/s34/pose_<job>.npz: pose (float32, N x 3), split (int8).
# Usage (from EXPT_2/):
#   ../EXPT_1/harness/.venv/bin/python eval_rep1/scripts/s34_pull_poses.py J513 J511 J553 J483 J545 J593
import io
import sys

import numpy as np

sys.path.insert(0, 'harness/gateway')
from emgw import registry as R                                    # noqa: E402
from emgw.broker import Broker                                    # noqa: E402

OUT = 'eval_rep1/work/s34'
api = Broker(R.run('arm1_rep1')).cs.api                           # unscoped, read-only use

for job in sys.argv[1:]:
    d = api.jobs.load_output(R.PROJECT_UID, job, 'particles', slots=['alignments3D'])
    pose = np.asarray(d['alignments3D/pose'], np.float32)
    split = np.asarray(d['alignments3D/split'], np.int8)
    b = io.BytesIO(); np.savez(b, pose=pose, split=split)
    open(f'{OUT}/pose_{job}.npz', 'wb').write(b.getvalue())
    print(job, len(pose), pose[:2].tolist(), np.bincount(split).tolist(), flush=True)
