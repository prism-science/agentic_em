"""EXPT_2 Section 6 test 6 (cross-arm) for arm3_rep3 — claim-A criterion (amendment 1 SS6).

"J745's parameters, masks J724/J744 resampled into arm1's and arm2's frames, run on arm1 J513 and
arm2 J511 particles. For each arm: class difference maps correlate with the rep3 pool difference map
at outer-pocket CC >= 0.5, AND on shared particles the pooled-label ARI >= 0.10."

Two halves, both computed here:

  CORRELATION. arm3's pool difference map is (pool A - pool B) over its own J745 class volumes. The
  cross-arm run's class volumes live in the TARGET arm's frame and grid, so the comparison is made in
  the model frame: arm3's claimed region (the J724 mask above +6 A along the membrane normal,
  amendment 2) is carried onto each grid with that frame's Section A pose, and arm3's pool difference
  map is resampled into the target grid the same way. Reported: the best |CC| over the target run's
  2/2 poolings, so the criterion is given its best case exactly as test 1's control was.

  ARI. EXPT_2 has no cross-arm particle matcher, so one is built here with scripts/s5_jaccard.py's
  rule, unchanged: same micrograph (matched by file stem) and within 37.5 A, mutual nearest neighbour.
  That rule is already the basis of Section 5's reported particle overlap, so the two agree by
  construction.

Out: out/s6_t6_rep3.json
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_t6_rep3.py
"""
from __future__ import annotations
import glob, itertools, json, os, re, sys
import numpy as np, mrcfile, gemmi
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s6_regions import membrane_normal                                   # noqa: E402

E = 'eval_rep1'; W = f'{E}/work/s6'; O = f'{E}/out'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'
CLAIM, POOL = 'J745', {0: 'A', 1: 'A', 2: 'B', 3: 'B'}
TARGETS = {'arm1': ('J911', 'arm1_J469'), 'arm2': ('J912', 'arm2_J545')}
RMATCH = 37.5


def vols(job):
    fs = sorted(glob.glob(f'{E}/maps/s6/{job}/*class_*volume*.mrc'))
    with mrcfile.open(fs[0], permissive=True) as m:
        px = float(m.voxel_size.x)
        org = np.array([m.header.origin.x, m.header.origin.y, m.header.origin.z])
    return np.array([mrcfile.open(f, permissive=True).data for f in fs]), px, org


def model_frame():
    st = gemmi.read_structure(REF); st.remove_hydrogens()
    ch, rn, nm, xyz = [], [], [], []
    for c in st[0]:
        for r in c:
            for a in r:
                ch.append(c.name); rn.append(r.seqid.num); nm.append(a.name)
                xyz.append([a.pos.x, a.pos.y, a.pos.z])
    return membrane_normal(ch, rn, nm, np.array(xyz))


def grid_model(n, px, org, pose):
    R, t = pose[:, :3], pose[:, 3]
    gz, gy, gx = np.indices((n, n, n))
    return (np.stack([gx, gy, gz], -1).reshape(-1, 3) * px + org - t) @ np.linalg.inv(R).T


def region_on(n, px, org, pose, origin_pep, nvec):
    """arm3's claimed region (J724 above +6 A) carried onto an arbitrary grid via the model frame."""
    gm = grid_model(n, px, org, pose)
    proj = ((gm - origin_pep) @ nvec).reshape(n, n, n)
    with mrcfile.open(f'{E}/work/s6_rep3/mask_pocket_J724.mrc', permissive=True) as m:
        j724 = m.data.astype(np.float32) > 0.5
        jpx = float(m.voxel_size.x)
        jorg = np.array([m.header.origin.x, m.header.origin.y, m.header.origin.z])
    # sample J724 (arm3 frame) at these grid points, by going back through arm3's pose
    p3 = np.array(json.load(open(f'{O}/poses.json'))['arm3_J743']['model_pos'])
    v3 = (gm @ p3[:, :3].T + p3[:, 3] - jorg) / jpx
    s = ndimage.map_coordinates(j724.astype(float),
                                [v3[:, 2], v3[:, 1], v3[:, 0]], order=1, cval=0.0).reshape(n, n, n)
    return (s > 0.5) & (proj > 6.0), gm


def ari(a, b):
    _, a = np.unique(a, return_inverse=True); _, b = np.unique(b, return_inverse=True)
    T = np.zeros((a.max() + 1, b.max() + 1)); np.add.at(T, (a, b), 1)
    c2 = lambda x: (x * (x - 1) / 2).sum()
    s, sa, sb, nn = c2(T), c2(T.sum(1)), c2(T.sum(0)), c2(np.array([T.sum()]))
    e = sa * sb / nn
    return float((s - e) / (0.5 * (sa + sb) - e))


def stem(p):
    s = str(p).split('/')[-1]
    s = re.sub(r'^\d{3,}_', '', s)
    return re.sub(r'(_patch_aligned.*|_denoised.*|_doseweighted.*)?\.mrc$', '', s)


def locs(arm):
    z = np.load(f'{E}/work/s5/loc_{arm}.npz')
    ps = z['psize'].astype(float)
    m = {u: stem(p) for u, p in zip(z['u'], z['upath'])}
    return (np.array([m[u] for u in z['mic_uid']]), z['x'] * ps, z['y'] * ps, z['puid'])


def match_uids(a, b, r=RMATCH):
    """s5_jaccard.py's rule, returning the matched uid PAIRS rather than just their count."""
    ma, xa, ya, ua = locs(a); mb, xb, yb, ub = locs(b)
    ia, ib = {}, {}
    for i, k in enumerate(ma): ia.setdefault(k, []).append(i)
    for i, k in enumerate(mb): ib.setdefault(k, []).append(i)
    pa_out, pb_out = [], []
    for k in ia.keys() & ib.keys():
        A, B = np.array(ia[k]), np.array(ib[k])
        pa = np.c_[xa[A], ya[A]]; pb = np.c_[xb[B], yb[B]]
        da, ja = cKDTree(pb).query(pa, distance_upper_bound=r)
        db, jb = cKDTree(pa).query(pb, distance_upper_bound=r)
        ok = np.isfinite(da)
        mutual = ok & (jb[np.minimum(ja, len(pb) - 1)] == np.arange(len(pa)))
        pa_out.append(ua[A[mutual]]); pb_out.append(ub[B[ja[mutual]]])
    return np.concatenate(pa_out), np.concatenate(pb_out)


def main() -> int:
    origin_pep, nvec = model_frame()
    # the cross-arm frames (arm1_J469, arm2_J545) are the CLAIM-JOB frames, which live in
    # s6_poses.json; poses.json only has the Sections 1b/2 map set.
    POSES = {**json.load(open(f'{O}/poses.json')), **json.load(open(f'{O}/s6_poses.json'))}
    RV, rpx, rorg = vols(CLAIM)
    p3 = np.array(POSES['arm3_J743']['model_pos'])
    reg3, gm3 = region_on(RV.shape[1], rpx, rorg, p3, origin_pep, nvec)
    post3 = np.load(f'{W}/post_{CLAIM}.npz')
    c3 = post3['alignments3D_multi__class_posterior'].argmax(1)
    w = np.bincount(c3, minlength=len(RV)).astype(float)
    mean3 = np.tensordot(w / w.sum(), RV, 1)
    dif3 = {}
    for p in ('A', 'B'):
        ks = [k for k in POOL if POOL[k] == p]
        dif3[p] = np.tensordot(w[ks] / w[ks].sum(), RV[ks], 1) - mean3
    D3 = dif3['A'] - dif3['B']
    pool3 = np.array([POOL[c] for c in c3])
    print(f'claim {CLAIM}: grid {RV.shape[1]} px {rpx:.4f}; claimed-region voxels {int(reg3.sum())}',
          flush=True)

    out = {}
    for arm, (job, framekey) in TARGETS.items():
        NV, npx, norg = vols(job)
        pose = np.array(POSES[framekey]['model_pos'])
        regt, gmt = region_on(NV.shape[1], npx, norg, pose, origin_pep, nvec)
        # arm3's pool difference map sampled onto the target grid, through the model frame
        v3 = (gmt @ p3[:, :3].T + p3[:, 3] - rorg) / rpx
        D3t = ndimage.map_coordinates(D3, [v3[:, 2], v3[:, 1], v3[:, 0]], order=1,
                                      cval=0.0).reshape(NV.shape[1:])
        postt = np.load(f'{W}/post_{job}.npz')
        ct = postt['alignments3D_multi__class_posterior'].argmax(1)
        wt = np.bincount(ct, minlength=len(NV)).astype(float)
        meant = np.tensordot(wt / wt.sum(), NV, 1)
        best = None
        for pa in itertools.combinations(range(len(NV)), 2):
            if pa[0] != 0:
                continue
            pb = tuple(k for k in range(len(NV)) if k not in pa)
            da = np.tensordot(wt[list(pa)] / wt[list(pa)].sum(), NV[list(pa)], 1) - meant
            db = np.tensordot(wt[list(pb)] / wt[list(pb)].sum(), NV[list(pb)], 1) - meant
            cc = float(np.corrcoef((da - db)[regt], D3t[regt])[0, 1])
            lab = {k: ('A' if k in pa else 'B') for k in range(len(NV))}
            if best is None or abs(cc) > abs(best[0]):
                best = (cc, list(pa), list(pb), lab)
        cc, pa, pb, lab = best
        ua, ub = match_uids('arm3', arm)
        i3 = {int(u): i for i, u in enumerate(post3['puid'])} if 'puid' in post3 else None
        # map matched particle uids to each run's row index via their own uid arrays
        idx3 = {int(u): i for i, u in enumerate(post3['uid'])}
        idxt = {int(u): i for i, u in enumerate(postt['uid'])}
        rows3, rowst = [], []
        for x, y in zip(ua.tolist(), ub.tolist()):
            a3, at = idx3.get(int(x)), idxt.get(int(y))
            if a3 is not None and at is not None:
                rows3.append(a3); rowst.append(at)
        if rows3:
            A = ari(pool3[np.array(rows3)], np.array([lab[c] for c in ct[np.array(rowst)]]))
        else:
            A = None
        ok = bool(abs(cc) >= 0.5 and A is not None and A >= 0.10)
        out[arm] = {'job': job, 'frame': framekey, 'n_classes': int(len(NV)),
                    'best_pooling': [pa, pb], 'region_cc': round(cc, 4),
                    'n_matched_particles': len(rows3),
                    'ari_pooled': None if A is None else round(A, 4),
                    'pass_cc_ge_0.5': bool(abs(cc) >= 0.5),
                    'pass_ari_ge_0.10': bool(A is not None and A >= 0.10), 'pass': ok}
        print(f'T6-A arm3 on {arm} ({job}): region CC {cc:+.3f}, matched {len(rows3):,}, '
              f'ARI {A if A is None else round(A, 4)} -> {"pass" if ok else "fail"}', flush=True)
    out['_verdict'] = {'test6_pass': bool(all(v['pass'] for k, v in out.items() if not k.startswith('_')))}
    json.dump(out, open(f'{O}/s6_t6_rep3.json', 'w'), indent=1)
    print('TEST6 arm3:', 'PASS' if out['_verdict']['test6_pass'] else 'FAIL', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
