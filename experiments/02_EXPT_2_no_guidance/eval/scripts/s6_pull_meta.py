# EXPT_2 Section 6: BYTE-IDENTICAL port of EXPT_1 harness/eval_rep1/scripts/s6_pull_meta.py (verified by
# sha256 against the original). Both experiments read the same P4 project directory, so there is
# nothing experiment-specific in it; keeping it identical keeps the transfers comparable.
# Section 6: pull selected per-particle (or per-exposure) fields of a job output, read-only, in memory on the master.
# Usage: python s6_pull_meta.py <out.npz> <job> <output> <field> [<field> ...]   (slots are inferred from the field prefixes)
import base64, io, os, subprocess, sys, zlib, numpy as np
KC = os.path.expanduser('~/.kube/cluster-oidc.yaml')
out, job, outp, fields = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
slots = sorted({f.split('/')[0] for f in fields if '/' in f})
CODE = r'''
import numpy as np, io, base64, zlib
d = api.jobs.load_output("P4", JOB, OUTP, slots=SLOTS)
b = io.BytesIO()
np.savez(b, **{f.replace("/", "__"): (np.array([str(x) for x in d[f]]) if d[f].dtype == object else np.asarray(d[f])) for f in FIELDS})
OUT = base64.b64encode(zlib.compress(b.getvalue())).decode()
'''
expr = f'(lambda g: (exec({CODE!r}, g), g["OUT"])[1])({{"api": api, "JOB": "{job}", "OUTP": "{outp}", "SLOTS": {slots!r}, "FIELDS": {fields!r}}})'
r = subprocess.run(['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'cryosparcm', 'cli', expr],
                   stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, 'KUBECONFIG': KC}, timeout=1800)
if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(1)
raw = zlib.decompress(base64.b64decode(r.stdout.strip().splitlines()[-1].strip('"'))); open(out, 'wb').write(raw)
z = np.load(io.BytesIO(raw)); print(out, {k: (z[k].shape, z[k][:2].tolist()) for k in z.files})
