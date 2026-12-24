#!/usr/bin/env python3
"""EXPT_2 Section 5 overlap: pull the particle locations of each arm's final consensus stack.

Port of EXPT_1 scripts/s5_pull_locations.py, verbatim in method: read-only `cryosparcm cli` on the
master, `api.jobs.load_output` in memory, nothing written on PRISM. Only the job uids change
(EXPT_2 finals: arm1 J513, arm2 J511, arm3 J743 -- arm3 = rep3 from 2026-12-08).

Saves work/s5/loc_<arm>.npz: micrograph uid, micrograph path, x/y in pixels of the micrograph,
micrograph shape and pixel size.

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s5_pull_locations.py \
        arm1=J513 arm2=J511 arm3=J743
"""
import base64
import io
import os
import subprocess
import sys
import zlib

import numpy as np

KC = os.path.expanduser('~/.kube/cluster-oidc.yaml')
CODE = r'''
import numpy as np, io, base64, zlib
d = api.jobs.load_output("P4", JOB, "particles", slots=["location"])
f = {k: d[k] for k in d.fields()}
uid = f["location/micrograph_uid"]; u, inv = np.unique(uid, return_inverse=True)
path = f["location/micrograph_path"]
first = np.zeros(len(u), int); first[inv[::-1]] = np.arange(len(uid))[::-1]
sh = f["location/micrograph_shape"]
b = io.BytesIO()
np.savez(b, mic_uid=uid, x=f["location/center_x_frac"] * sh[:, 1], y=f["location/center_y_frac"] * sh[:, 0], shape=sh,
         psize=f.get("location/micrograph_psize_A", np.zeros(len(uid))), u=u, upath=np.array([str(path[i]) for i in first]),
         puid=f["uid"])
OUT = base64.b64encode(zlib.compress(b.getvalue())).decode()
'''

os.makedirs('eval_rep1/work/s5', exist_ok=True)
for arm, job in [a.split('=') for a in sys.argv[1:]]:
    expr = f'(lambda g: (exec({CODE!r}, g), g["OUT"])[1])({{"api": api, "JOB": "{job}"}})'
    r = subprocess.run(['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'cryosparcm', 'cli', expr],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       env={**os.environ, 'KUBECONFIG': KC}, timeout=3600)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(1)
    raw = zlib.decompress(base64.b64decode(r.stdout.strip().splitlines()[-1].strip('"')))
    open(f'eval_rep1/work/s5/loc_{arm}.npz', 'wb').write(raw)
    z = np.load(io.BytesIO(raw))
    print(arm, job, len(z['x']), 'mics', len(z['u']), 'psize', np.unique(z['psize'])[:3],
          z['upath'][:2], flush=True)
