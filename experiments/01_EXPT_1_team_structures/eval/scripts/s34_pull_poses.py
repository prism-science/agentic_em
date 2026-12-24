# Sections 3: pull the per-particle 3D poses of the arms' final maps (read-only, via cryosparcm cli on the master:
# load_output in memory, nothing written on PRISM). Saves work/s34/pose_<job>.npz: pose (CryoSPARC rotation vector, rad),
# split (half-set). Usage: python3 eval_rep1/scripts/s34_pull_poses.py J189 J264 ...
import base64, io, os, subprocess, sys, zlib, numpy as np
KC = os.path.expanduser('~/.kube/cluster-oidc.yaml')
CODE = r'''
import numpy as np, io, base64, zlib
d = api.jobs.load_output("P4", JOB, "particles", slots=["alignments3D"])
b = io.BytesIO()
np.savez(b, pose=np.asarray(d["alignments3D/pose"], np.float32), split=np.asarray(d["alignments3D/split"], np.int8))
OUT = base64.b64encode(zlib.compress(b.getvalue())).decode()
'''
for job in sys.argv[1:]:
    expr = f'(lambda g: (exec({CODE!r}, g), g["OUT"])[1])({{"api": api, "JOB": "{job}"}})'
    r = subprocess.run(['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'cryosparcm', 'cli', expr],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, 'KUBECONFIG': KC}, timeout=1800)
    if r.returncode: print(job, r.stdout[-1500:], r.stderr[-1500:], flush=True); continue
    raw = zlib.decompress(base64.b64decode(r.stdout.strip().splitlines()[-1].strip('"')))
    open(f'eval_rep1/work/s34/pose_{job}.npz', 'wb').write(raw)
    z = np.load(io.BytesIO(raw)); print(job, len(z['pose']), z['pose'][:2].tolist(), np.bincount(z['split']).tolist(), flush=True)
