# Section 6 claim B test 5/6: per-particle twist = the TMD rotation (relative to the G protein, s6_claimB_fit.py) of the
# particle's class, projected on the main twist axis (first principal axis of J278's class rotation vectors); Spearman rho
# between two classifications on the same particles. Also the axis of the new run and its angle to J278's axis.
# Usage: python s6_claimB_repro.py <name> <ref fit set> <ref post job> <new fit set> <new post job> [<uid match npz> <side>]
import json, sys, numpy as np
from scipy.stats import spearmanr
E = 'eval_rep1'; W = f'{E}/work/s6'
name, rs, rj, ns, nj = sys.argv[1:6]
F = json.load(open(f'{E}/out/s6_claimB_fit.json'))
def cls(fs): return np.array([v['rotvec_deg'] for k, v in sorted(F[fs].items()) if 'class_' in k])
def axis(R):
    R = R - R.mean(0); u = np.linalg.svd(R)[2][0]; return u if u[np.argmax(abs(u))] > 0 else -u
Rr, Rn = cls(rs), cls(ns); ax = axis(Rr); axn = axis(Rn)
tr, tn = (Rr - Rr.mean(0)) @ ax, (Rn - Rn.mean(0)) @ ax
pr, pn = np.load(f'{W}/post_{rj}.npz'), np.load(f'{W}/post_{nj}.npz')
cr, cn = pr['alignments3D_multi__class_posterior'].argmax(1), pn['alignments3D_multi__class_posterior'].argmax(1)
ur, un = pr['uid'], pn['uid']
if len(sys.argv) > 6:                                                 # cross-arm: translate uids through the match table
    m = np.load(sys.argv[6]); a, b = (m['uid_a'], m['uid_b']) if sys.argv[7] == 'a_is_ref' else (m['uid_b'], m['uid_a'])
    _, i1, i2 = np.intersect1d(a, ur, return_indices=True); ref_uid = ur[i2]; new_uid = b[i1]
    _, j1, j2 = np.intersect1d(new_uid, un, return_indices=True); ia = np.searchsorted(ur, ref_uid[j1], sorter=np.argsort(ur)); ia = np.argsort(ur)[ia]; ib = j2
else:
    _, ia, ib = np.intersect1d(ur, un, return_indices=True)
rho = float(spearmanr(tr[cr[ia]], tn[cn[ib]])[0])
res = {'n_common': int(len(ia)), 'spearman_twist': rho, 'twist_axis_ref': ax.round(3).tolist(), 'twist_axis_new': axn.round(3).tolist(),
       'axis_angle_deg': float(np.degrees(np.arccos(min(1, abs(ax @ axn))))),
       'class_twist_ref_deg': tr.round(2).tolist(), 'class_twist_new_deg': tn.round(2).tolist(),
       'range_new_deg_on_own_axis': float(np.ptp((Rn - Rn.mean(0)) @ axn)), 'range_ref_deg': float(np.ptp(tr))}
O = f'{E}/out/s6_claimB_repro.json'
try: allr = json.load(open(O))
except FileNotFoundError: allr = {}
allr[name] = res; json.dump(allr, open(O, 'w'), indent=1); print('BREPRO', name, json.dumps(res))
