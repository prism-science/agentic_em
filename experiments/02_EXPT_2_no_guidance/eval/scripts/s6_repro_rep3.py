"""EXPT_2 Section 6 test 5 (reproducibility) for arm3_rep3 — EXPT_1 claim-A method, 2 pools instead of 3.

EXPT_1's s6_repro.py is written around arm1's claim A: K=10 classes pooled into A/B/C, correlated in
the `site` region. arm3_rep3's claim has K=4 pooled 2/2 (A = classes 0+1 -> J773, B = 2+3 -> J774) and
its claimed region is the OUTER POCKET (amendment 2), so the pool map and the region are parameters
here rather than literals. Everything else is EXPT_1's method unchanged:

  * map each class of a new classification to the pool whose difference map it correlates with best,
    where a difference map is (class - run mean) for the new run and (pool - claim mean) for the claim,
    both restricted to the claimed region on the class-volume grid;
  * ARI between the claim's pooled labels and the new run's mapped labels, on shared particles.

Scored (pass criterion, amendment 1 SS6 test 5): the two evaluator reruns of J745's exact parameters on
random halves of J741 (J839, J840). Median pooled ARI >= 0.30.
Diagnostic, NOT scored: J727, the arm's own earlier independent pocket classification (K=6, 6 A). The
arm itself reports this agrees only weakly, and amendment 1 says to report it as a diagnostic.

Out: out/s6_repro_rep3.json
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_repro_rep3.py
"""
from __future__ import annotations
import glob, json, os, sys
import numpy as np, mrcfile, gemmi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s6_regions import membrane_normal                                  # noqa: E402

E = 'eval_rep1'; W = f'{E}/work/s6'; O = f'{E}/out'
CLAIM_JOB = 'J745'
POOL = {0: 'A', 1: 'A', 2: 'B', 3: 'B'}
RERUNS = {'half0': 'J839', 'half1': 'J840'}
DIAG = {'J727_independent': 'J727'}


def ari(a, b):
    _, a = np.unique(a, return_inverse=True); _, b = np.unique(b, return_inverse=True)
    T = np.zeros((a.max() + 1, b.max() + 1)); np.add.at(T, (a, b), 1)
    c2 = lambda x: (x * (x - 1) / 2).sum()
    s, sa, sb, n = c2(T), c2(T.sum(1)), c2(T.sum(0)), c2(np.array([T.sum()]))
    e = sa * sb / n
    return float((s - e) / (0.5 * (sa + sb) - e))


def vols(job):
    fs = sorted(glob.glob(f'{E}/maps/s6/{job}/*class_*volume*.mrc'))
    with mrcfile.open(fs[0], permissive=True) as m:
        px = float(m.voxel_size.x); org = np.array([m.header.origin.x, m.header.origin.y, m.header.origin.z])
    return np.array([mrcfile.open(f, permissive=True).data for f in fs]), px, org


def outer_mask(n, px, org):
    """The claimed region (amendment 2) on a class-volume grid: J724 voxels more than +6 A along the
    membrane normal from the deposited peptide centroid, resampled to this grid."""
    st = gemmi.read_structure('../EXPT_1/harness/eval_rep1/ref/7S8L.cif'); st.remove_hydrogens()
    ch, rn, nm, xyz = [], [], [], []
    for c in st[0]:
        for r in c:
            for a in r:
                ch.append(c.name); rn.append(r.seqid.num); nm.append(a.name)
                xyz.append([a.pos.x, a.pos.y, a.pos.z])
    origin_pep, nvec = membrane_normal(ch, rn, nm, np.array(xyz))
    pose = np.array(json.load(open(f'{O}/poses.json'))['arm3_J743']['model_pos'])
    R, t = pose[:, :3], pose[:, 3]
    gz, gy, gx = np.indices((n, n, n))
    gm = (np.stack([gx, gy, gz], -1).reshape(-1, 3) * px + org - t) @ np.linalg.inv(R).T
    proj = ((gm - origin_pep) @ nvec).reshape(n, n, n)
    with mrcfile.open(f'{E}/work/s6_rep3/mask_pocket_J724.mrc', permissive=True) as m:
        j724 = m.data.astype(np.float32) > 0.5
        jpx = float(m.voxel_size.x)
    if j724.shape[0] != n or abs(jpx - px) > 1e-3:
        from scipy import ndimage
        c = np.arange(n) * px / jpx
        g = np.meshgrid(c, c, c, indexing='ij')
        j724 = ndimage.map_coordinates(j724.astype(float), g, order=1) > 0.5
    return j724 & (proj > 6.0)


def main() -> int:
    RV, rpx, rorg = vols(CLAIM_JOB)
    ref = np.load(f'{W}/post_{CLAIM_JOB}.npz')
    rc = ref['alignments3D_multi__class_posterior'].argmax(1)
    rp = np.array([POOL[c] for c in rc])
    reg = outer_mask(RV.shape[1], rpx, rorg)
    print(f'claim {CLAIM_JOB}: {len(RV)} classes, grid {RV.shape[1]} px {rpx:.4f} A; '
          f'claimed-region voxels {int(reg.sum())}', flush=True)
    w = np.bincount(rc, minlength=len(RV)).astype(float)
    mean = np.tensordot(w / w.sum(), RV, 1)
    pools = sorted(set(POOL.values()))
    pd = {}
    for p in pools:
        ks = [k for k in POOL if POOL[k] == p]
        pd[p] = np.tensordot(w[ks] / w[ks].sum(), RV[ks], 1) - mean

    allr = json.load(open(f'{O}/s6_repro_rep3.json')) if os.path.exists(f'{O}/s6_repro_rep3.json') else {}
    for name, job in {**RERUNS, **DIAG}.items():
        NV, npx, _ = vols(job)
        if NV.shape[1:] != RV.shape[1:] or abs(npx - rpx) > 1e-3:
            # The SCORED reruns use the claim's own parameters, so they land on the claim's grid and
            # this never fires for them. The diagnostic J727 is a different classification (K=6 at
            # 6 A) and comes back on an 84 px / 2.773 A grid, so it is resampled onto the claim grid
            # rather than dropped -- it is reported, not scored, and a missing diagnostic would read
            # as "not checked" instead of "checked and weak".
            if job in RERUNS.values():
                raise SystemExit(f'{job}: scored rerun is off-grid {NV.shape[1:]} px {npx}')
            from scipy import ndimage
            n = RV.shape[1]
            c = np.arange(n) * rpx / npx
            g = np.meshgrid(c, c, c, indexing='ij')
            NV = np.array([ndimage.map_coordinates(v.astype(float), g, order=1) for v in NV])
            print(f'  {job}: resampled {npx:.4f} -> {rpx:.4f} A for the diagnostic', flush=True)
        new = np.load(f'{W}/post_{job}.npz')
        nc = new['alignments3D_multi__class_posterior'].argmax(1)
        wn = np.bincount(nc, minlength=len(NV)).astype(float)
        nmean = np.tensordot(wn / wn.sum(), NV, 1)
        cc = {k: {p: float(np.corrcoef((NV[k] - nmean)[reg], pd[p][reg])[0, 1]) for p in pools}
              for k in range(len(NV))}
        cmap = {k: max(v, key=v.get) for k, v in cc.items()}
        common, ia, ib = np.intersect1d(ref['uid'], new['uid'], return_indices=True)
        np_ = np.array([cmap[c] for c in nc])
        res = {'job': job, 'n_common': int(len(common)), 'n_classes': len(NV),
               'class_to_pool': cmap, 'class_region_cc': cc,
               'class_sizes': wn.astype(int).tolist(),
               'ari_pooled': ari(rp[ia], np_[ib]), 'ari_classes_K': ari(rc[ia], nc[ib]),
               'pools_recovered': sorted(set(cmap.values())),
               'scored': name in RERUNS}
        allr[name] = res
        print('REPRO', name, job, json.dumps({k: res[k] for k in
              ('n_common', 'ari_pooled', 'ari_classes_K', 'pools_recovered', 'scored')}), flush=True)

    scored = [allr[n]['ari_pooled'] for n in RERUNS if n in allr]
    allr['_verdict'] = {'median_ari_pooled_scored': round(float(np.median(scored)), 4),
                        'threshold': 0.30, 'test5_pass': bool(np.median(scored) >= 0.30),
                        'scored_runs': list(RERUNS.values()),
                        'diagnostic_runs': list(DIAG.values())}
    json.dump(allr, open(f'{O}/s6_repro_rep3.json', 'w'), indent=1)
    print('TEST5', json.dumps(allr['_verdict']), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
