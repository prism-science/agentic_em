# Section 6 test 6: particle-uid pairs shared between arms (same matching as Section 5: same micrograph, mutual nearest
# neighbours within 37.5 A), from the final consensus stacks (work/s5/loc_<arm>.npz). Out: work/s6/match_<a>_<b>.npz (uid_a, uid_b)
import numpy as np
from itertools import combinations
from scipy.spatial import cKDTree
src = open('eval_rep1/scripts/s5_jaccard.py').read(); exec(src[:src.index('def match(')])
for arm in L: L[arm]['puid'] = np.load(f'{E}/work/s5/loc_{arm}.npz')['puid']
for a, b in combinations(L, 2):
    A, B = L[a], L[b]; ua, ub = [], []
    ia = {}; [ia.setdefault(k, []).append(i) for i, k in enumerate(A['mic'])]
    ib = {}; [ib.setdefault(k, []).append(i) for i, k in enumerate(B['mic'])]
    for k in ia.keys() & ib.keys():
        xa, xb = np.array(ia[k]), np.array(ib[k])
        pa = np.c_[A['xA'][xa], A['yA'][xa]]; pb = np.c_[B['xA'][xb], B['yA'][xb]]
        da, ja = cKDTree(pb).query(pa, distance_upper_bound=37.5); db, jb = cKDTree(pa).query(pb, distance_upper_bound=37.5)
        ok = np.isfinite(da); ok[ok] = jb[ja[ok]] == np.nonzero(ok)[0]
        ua.append(A['puid'][xa[ok]]); ub.append(B['puid'][xb[ja[ok]]])
    ua, ub = np.concatenate(ua), np.concatenate(ub)
    np.savez_compressed(f'{E}/work/s6/match_{a}_{b}.npz', uid_a=ua, uid_b=ub); print('MATCH', a, b, len(ua), flush=True)
