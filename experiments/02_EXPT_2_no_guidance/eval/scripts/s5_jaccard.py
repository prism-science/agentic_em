#!/usr/bin/env python3
# EXPT_2 Section 5 overlap between the arms' final consensus stacks (work/s5/loc_<arm>.npz from
# s5_pull_locations.py). Port of EXPT_1 scripts/s5_jaccard.py -- method unchanged, only the job uids
# behind the npz files differ (arm1 J513, arm2 J511, arm3 J743).
# Match: same micrograph (matched by micrograph file stem, so raw / denoised paths of the same exposure agree), particle
# centres in Angstrom (centre fraction x micrograph shape x micrograph pixel size), one-to-one mutual nearest neighbours
# within R_MATCH = half the particle radius (particle diameter 150 A, the arms' picking diameter -> radius 75 A -> 37.5 A).
# Jaccard = matched / (N_a + N_b - matched). Also reports sensitivity at 20 and 60 A.
# Run from EXPT_2/: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s5_jaccard.py  -> out/s5_jaccard.json
import json, re, numpy as np
from itertools import combinations
from scipy.spatial import cKDTree
E = 'eval_rep1'; RAW_PSIZE = 0.91
def stem(p):
    s = p.split('/')[-1]
    s = re.sub(r'^\d{3,}_', '', s)                  # CryoSPARC uid prefix
    return re.sub(r'(_patch_aligned.*|_denoised.*|_doseweighted.*)?\.mrc$', '', s)
L = {}
for arm in ('arm1', 'arm2', 'arm3'):
    z = np.load(f'{E}/work/s5/loc_{arm}.npz')
    ps = z['psize'].astype(float); sh = z['shape'].astype(float)
    if not np.all(ps > 0): ps = np.full(len(ps), np.nan)
    # Angstrom per pixel of the micrograph the picks refer to; fall back to raw pixel x (raw width / this width)
    xA, yA = z['x'] * ps, z['y'] * ps
    m = {u: stem(str(p)) for u, p in zip(z['u'], z['upath'])}
    mic = np.array([m[u] for u in z['mic_uid']])
    L[arm] = dict(mic=mic, xA=xA, yA=yA, n=len(mic), shape=np.unique(sh, axis=0).tolist(), psize=np.unique(z['psize']).tolist())
    print(arm, L[arm]['n'], 'shapes', L[arm]['shape'][:3], 'psize', L[arm]['psize'][:3], 'example', mic[0])
def match(a, b, r):
    A, B = L[a], L[b]; n = 0
    ia = {}; [ia.setdefault(k, []).append(i) for i, k in enumerate(A['mic'])]
    ib = {}; [ib.setdefault(k, []).append(i) for i, k in enumerate(B['mic'])]
    for k in ia.keys() & ib.keys():
        pa = np.c_[A['xA'][ia[k]], A['yA'][ia[k]]]; pb = np.c_[B['xA'][ib[k]], B['yA'][ib[k]]]
        da, ja = cKDTree(pb).query(pa, distance_upper_bound=r); db, jb = cKDTree(pa).query(pb, distance_upper_bound=r)
        ok = np.isfinite(da); n += int(np.sum(ok & (jb[np.minimum(ja, len(pb) - 1)] == np.arange(len(pa)))))
    return n
out = {'r_match_A': 37.5, 'pairs': {}}
for a, b in combinations(L, 2):
    rr = {}
    for r in (20.0, 37.5, 60.0):
        m = match(a, b, r); rr[str(r)] = {'matched': m, 'jaccard': m / (L[a]['n'] + L[b]['n'] - m)}
    out['pairs'][f'{a}-{b}'] = {'n_a': L[a]['n'], 'n_b': L[b]['n'], **rr}
    print(a, b, {k: round(v['jaccard'], 3) for k, v in rr.items()}, flush=True)
json.dump(out, open(f'{E}/out/s5_jaccard.json', 'w'), indent=1)
