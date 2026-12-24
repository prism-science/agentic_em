# Section 6 claim A test 5 (and the class-volume part of test 6 after resampling into arm1's frame): map each class of a
# new classification to pool A/B/C by site correlation of (class - run mean) with (pool - J225 mean), both in J225's class-
# volume grid (arm1 unflipped frame); then ARI with arm1's pool labels on the same particles. Also K=10 class-level ARI.
# Usage: python s6_repro.py <name> <new job> [<volume dir if not maps/s6/<job>>]   Out: out/s6_repro.json[name]
import glob, json, sys, numpy as np, mrcfile
from scipy import ndimage
E = 'eval_rep1'; W = f'{E}/work/s6'
POOL = {0: 'A', 1: 'A', 9: 'A', 3: 'B', 4: 'B', 5: 'B', 2: 'C', 6: 'C', 7: 'C', 8: 'C'}
name, job = sys.argv[1], sys.argv[2]; vdir = sys.argv[3] if len(sys.argv) > 3 else f'{E}/maps/s6/{job}'
def ari(a, b):
    _, a = np.unique(a, return_inverse=True); _, b = np.unique(b, return_inverse=True)
    T = np.zeros((a.max() + 1, b.max() + 1)); np.add.at(T, (a, b), 1); c2 = lambda x: (x * (x - 1) / 2).sum()
    s, sa, sb, n = c2(T), c2(T.sum(1)), c2(T.sum(0)), c2(np.array([T.sum()]))
    e = sa * sb / n; return float((s - e) / (0.5 * (sa + sb) - e))
def vols(d):
    fs = sorted(glob.glob(f'{d}/*class_*volume*.mrc')); m = mrcfile.open(fs[0]); return np.array([mrcfile.open(f).data for f in fs]), float(m.voxel_size.x)
reg = np.load(f'{W}/arm1_regions.npz')
def site_on(n, px):                                                   # site mask (0.91 A, 320) -> class grid
    c = np.arange(n) * px / float(reg['px']); g = np.meshgrid(c, c, c, indexing='ij')
    return ndimage.map_coordinates(reg['site'].astype(float), g, order=1) > 0.5
ref = np.load(f'{W}/post_J225.npz'); rc = ref['alignments3D_multi__class_posterior'].argmax(1); rp = np.array([POOL[c] for c in rc])
RV, rpx = vols(f'{E}/maps/s6/J225'); site = site_on(RV.shape[1], rpx)
w = np.bincount(rc, minlength=10).astype(float)
mean = np.tensordot(w / w.sum(), RV, 1)
pd = {p: np.tensordot(w[[k for k in POOL if POOL[k] == p]] / w[[k for k in POOL if POOL[k] == p]].sum(), RV[[k for k in POOL if POOL[k] == p]], 1) - mean for p in 'ABC'}
new = np.load(f'{W}/post_{job}.npz'); nc = new['alignments3D_multi__class_posterior'].argmax(1)
NV, npx = vols(vdir); assert NV.shape[1:] == RV.shape[1:] and abs(npx - rpx) < 1e-3, (NV.shape, npx, rpx)
wn = np.bincount(nc, minlength=len(NV)).astype(float); nmean = np.tensordot(wn / wn.sum(), NV, 1)
cc = {k: {p: float(np.corrcoef((NV[k] - nmean)[site], pd[p][site])[0, 1]) for p in 'ABC'} for k in range(len(NV))}
cmap = {k: max(v, key=v.get) for k, v in cc.items()}
if len(sys.argv) > 4:                                                # cross-arm: arm1 uid <-> other-arm uid via Section 5 matching
    m = np.load(sys.argv[4]); _, i1, i2 = np.intersect1d(m['uid_a'], ref['uid'], return_indices=True)
    tr = dict(zip(m['uid_b'][i1].tolist(), i2.tolist())); ib = np.array([i for i, u in enumerate(new['uid'].tolist()) if u in tr]); ia = np.array([tr[u] for u in new['uid'][ib].tolist()]); common = ia
else:
    common, ia, ib = np.intersect1d(ref['uid'], new['uid'], return_indices=True)
np_ = np.array([cmap[c] for c in nc])
res = {'n_common': int(len(common)), 'class_to_pool': cmap, 'class_site_cc': cc, 'class_sizes': wn.astype(int).tolist(),
       'ari_pooled': ari(rp[ia], np_[ib]), 'ari_classes_K': ari(rc[ia], nc[ib]),
       'pools_recovered': sorted(set(cmap.values())), 'max_cc_per_pool': {p: max(v[p] for v in cc.values()) for p in 'ABC'}}
O = f'{E}/out/s6_repro.json'
try: allr = json.load(open(O))
except FileNotFoundError: allr = {}
allr[name] = res; json.dump(allr, open(O, 'w'), indent=1)
print('REPRO', name, job, json.dumps({k: res[k] for k in ('n_common', 'ari_pooled', 'ari_classes_K', 'pools_recovered', 'max_cc_per_pool')}))
