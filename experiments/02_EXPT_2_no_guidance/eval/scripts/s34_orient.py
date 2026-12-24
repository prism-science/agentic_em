# EXPT_2 Section 3: orientation distribution of the particles behind each arm's final maps (poses pulled read-only by
# s34_pull_poses.py). Port of EXPT_1 scripts/s34_orient.py; method identical.
#
# View direction = third COLUMN of the CryoSPARC pose matrix (R = exp(rotvec)), taken into the 7S8L model frame with
# the same map pose as Sections A/2. The row/column convention is checked against the data again here: the sampling
# predicted from the views must correlate with the measured directional resolution (out/s34_maps.json); BOTH
# conventions are computed and reported, and 'chosen' is whichever correlates better -- exactly as in EXPT_1, which
# found the column convention wins (Spearman 0.63-0.83 vs 0.07-0.51).
#
# Per arm: fraction of side / oblique / top views relative to the membrane normal (out/s34_frame.json); SCF
# (Baldwin & Lyumkis 2020): S(u) = number of views whose central section contains u (|u.d| < sin 5 deg), over 3072
# uniformly spread u; SCF = 1 / (<S> <1/S>); Spearman correlation of S(u) with 1/d(u) (masked cone FSC 0.143).
#
# EXPT_2 difference: no map is z-flipped, so the flip matrix F below is always the identity (kept for line-for-line
# comparability with EXPT_1, where arm1's maps were mirrored).
#
# Out: out/s34_orient.json, work/s34/views_<key>.npz (model-frame unit view vectors, float16).
# Run from EXPT_2/: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s34_orient.py
import json, numpy as np
from scipy.spatial.transform import Rotation
from scipy.stats import spearmanr
from scipy.spatial import cKDTree
E = 'eval_rep1'; O = f'{E}/out'
exec(open(f'{E}/scripts/maplist.py').read())
MP = json.load(open(f'{O}/s34_maps.json')); n_mem = np.array(json.load(open(f'{O}/s34_frame.json'))['normal_model_frame'])
def fib(n):
    i = np.arange(n) + 0.5; z = 1 - 2 * i / n; r = np.sqrt(1 - z * z); p = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(p), r * np.sin(p), z], 1)
B = fib(6144); AX = B[B[:, 2] > 0]
BAND = (np.abs(AX @ B.T) < np.sin(np.radians(5))).astype(np.float64)
out = {}
for key, st_, arm, job, h1, h2, flip, mpos, _ in MAPS:
    if arm == 'published': continue
    z = np.load(f'{E}/work/s34/pose_{job}.npz'); R = Rotation.from_rotvec(z['pose'].astype(np.float64)).as_matrix()
    Rm = np.array(mpos)[:3, :3]; F = np.diag([1.0, 1.0, -1.0 if flip else 1.0])
    o = {'n_particles': int(len(R)), 'job': job, 'set': st_}
    for conv, d in (('row', R[:, 2, :]), ('col', R[:, :, 2])):
        dm = (d @ F) @ Rm                                       # map frame -> model frame: Rm^T F d
        dm /= np.linalg.norm(dm, axis=1, keepdims=True)
        H = np.bincount(cKDTree(B).query(dm, workers=-1)[1], minlength=6144).astype(float)   # nearest of 6144 directions
        S = BAND @ H; scf = float(1 / (S.mean() * np.mean(1 / np.maximum(S, 1e-9))))
        dres = np.array(MP[key]['dir_mask']['d143_per_axis'])
        rho = float(spearmanr(S, 1 / dres)[0])
        el = np.degrees(np.arcsin(np.clip(np.abs(dm @ n_mem), 0, 1)))
        o[conv] = {'scf': scf, 'spearman_S_vs_1_over_d': rho, 'S_min_over_mean': float(S.min() / S.mean()),
                   'frac_side_lt30': float(np.mean(el < 30)), 'frac_oblique_30_60': float(np.mean((el >= 30) & (el < 60))),
                   'frac_top_ge60': float(np.mean(el >= 60)), 'max_bin_over_uniform': float(H.max() / H.mean()),
                   'frac_bins_below_quarter_uniform': float(np.mean(H < 0.25 * H.mean()))}
        if conv == 'col': np.savez_compressed(f'{E}/work/s34/views_{key}.npz', d=dm.astype(np.float16))
        print('ORIENT', key, conv, json.dumps({k: round(v, 3) for k, v in o[conv].items()}), flush=True)
    o['chosen'] = max(('row', 'col'), key=lambda c: o[c]['spearman_S_vs_1_over_d']); out[key] = o
out['_uniform_reference'] = {'frac_side_lt30': 0.5, 'frac_oblique_30_60': float(np.sin(np.radians(60)) - 0.5), 'frac_top_ge60': float(1 - np.sin(np.radians(60))), 'scf': 1.0}
json.dump(out, open(f'{O}/s34_orient.json', 'w'), indent=1)
print('WROTE', f'{O}/s34_orient.json')
