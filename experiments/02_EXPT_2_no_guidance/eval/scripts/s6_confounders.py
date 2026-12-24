# Section 6 test 4 (confounders): Cramér's V between a classification's labels and exposure group, defocus decile,
# ice-thickness decile (patch CTF ice_thickness_rel of the particle's micrograph, preprocessing J5/J6) and view direction
# (48 equal-area bins; view = third column of the CryoSPARC pose matrix, Section 3). Criterion (section6_criteria.md):
# V < 0.10 for all four. Also reports the largest enrichment (observed / expected) in any cell.
# Usage: python s6_confounders.py <name> <meta.npz> <labels.npz> [pool map "0,1:A;2,3:B"]
#
# EXPT_2 port of EXPT_1 scripts/s6_confounders.py. The script text is UNCHANGED -- it was already
# parameterised by the pool map, so arm3_rep3's 2-pool K=4 claim needs "0,1:A;2,3:B" and nothing else.
# Run with the cctbx python (numpy + scipy):
#   ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_confounders.py \
#       arm3_rep3_J745 eval_rep1/work/s6/meta_J745.npz eval_rep1/work/s6/post_J745.npz "0,1:A;2,3:B"
import json, sys, numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
W = 'eval_rep1/work/s6'
name, meta, lab = sys.argv[1:4]
z = np.load(meta); L = np.load(lab)
assert np.array_equal(z['uid'], L['uid'])
c = L['alignments3D_multi__class_posterior'].argmax(1)
if len(sys.argv) > 4:
    m = {int(k): g for part in sys.argv[4].split(';') for g in [part.split(':')[1]] for k in part.split(':')[0].split(',')}
    c = np.array([m[x] for x in c])
def decile(x): return np.searchsorted(np.quantile(x, np.linspace(0.1, 0.9, 9)), x)
ice = {}
for J in ('J5', 'J6'):
    e = np.load(f'{W}/exp_{J}.npz'); ice.update(zip(e['uid'].tolist(), e['ctf_stats__ice_thickness_rel'].tolist()))
it = np.array([ice.get(u, np.nan) for u in z['location__micrograph_uid'].tolist()])
R = Rotation.from_rotvec(z['alignments3D__pose'].astype(float)).as_matrix(); v = R[:, :, 2]
i = np.arange(48) + 0.5; zz = 1 - 2 * i / 48; r = np.sqrt(1 - zz ** 2); p = np.pi * (1 + 5 ** 0.5) * i
B = np.stack([r * np.cos(p), r * np.sin(p), zz], 1)
props = {'exposure_group': z['ctf__exp_group_id'], 'defocus_decile': decile((z['ctf__df1_A'] + z['ctf__df2_A']) / 2),
         'ice_thickness_decile': decile(np.nan_to_num(it, nan=np.nanmedian(it))), 'view_bin48': cKDTree(B).query(v)[1]}
def cramer(a, b):
    _, a = np.unique(a, return_inverse=True); _, b = np.unique(b, return_inverse=True)
    T = np.zeros((a.max() + 1, b.max() + 1)); np.add.at(T, (a, b), 1)
    E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / T.sum()
    chi2 = ((T - E) ** 2 / E).sum(); k = min(T.shape) - 1
    return float(np.sqrt(chi2 / T.sum() / k)), float((T / E)[E > 100].max())
res = {k: dict(zip(('cramers_v', 'max_enrichment'), cramer(c, x))) for k, x in props.items()}
res['_n'] = int(len(c)); res['_n_ice_missing'] = int(np.isnan(it).sum()); res['_labels'] = np.unique(c).tolist()
res['_pass_all_v_lt_0.10'] = all(v['cramers_v'] < 0.10 for k, v in res.items() if not k.startswith('_'))
out = 'eval_rep1/out/s6_confounders.json'
try: allr = json.load(open(out))
except FileNotFoundError: allr = {}
allr[name] = res; json.dump(allr, open(out, 'w'), indent=1)
print(name, json.dumps(res))
