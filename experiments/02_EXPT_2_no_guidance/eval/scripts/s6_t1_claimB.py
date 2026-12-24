"""EXPT_2 Section 6 tests 1 and 2 for arm1 and arm2 (EXPT_1 claim-B set, region substituted).

Completes the gap `section6.md` records: arm1's and arm2's evaluator jobs ran (J709-J713) but the
claim-B analysis was never ported from EXPT_1 to EXPT_2, so neither arm had a verdict.

Claim-B test 1 (out/section6_criteria.md SS4): "The two classes with the most different pose in the
claimed region (from rigid fits to the class volumes) are reconstructed with half maps in W14. Region
RMS ratio >= 3." Which two classes those are is s6_fit.py's measurement, read from out/s6_fit.json and
out/s6_jobs.json `test1_plan`, not chosen here.

Test 2: ">= 50 % of voxels with |D| > 4 SD(N) lie within 4 A of receptor atoms of the claimed region
(a rigid-body pattern), not at the micelle or box edge; AND the rigid-fit rotation in that region
between those classes is >= 1 deg."

Difference and noise are SS3's, identical to arm3's s6_t1_rep3.py so the three arms are on one footing:
    D = X - Y after low-pass to 4 A and least-squares scaling of Y onto X over TM-core voxels
    N = [(h1X - h2X) - (h1Y - h2Y)] / 2, same filter and scale
    RMS ratio of a region = RMS(D) / RMS(N) over its voxels

Regions come from scripts/s6_regions.py (one definition for every consumer) and are carried onto the
class grid with the arm's CLAIM-FRAME pose (out/s6_poses.json), which is the frame the class volumes
and their particles live in.

NOTE on the selection-bias control: claim B has none. EXPT_1 specified the moved-focus-mask control for
claim A only, and arm3_rep3 inherits it because its claim is claim-A-shaped. arm1 and arm2 are scored
without one, exactly as EXPT_1 scored its claim B. That asymmetry is EXPT_1's and is preserved so the
two experiments compare; section6.md must state it.

Out: out/s6_t1_claimB.json
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_t1_claimB.py
"""
from __future__ import annotations
import json, os, sys
import numpy as np, mrcfile, gemmi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s6_regions import regions, ARM_REGION, ARM_REFERENCE               # noqa: E402

E = 'eval_rep1'; M = f'{E}/maps/s6_claimB'; O = f'{E}/out'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'
LP = 4.0
JOBS = {'arm1': {'classes': (1, 5), 'uids': ('J710', 'J711')},
        'arm2': {'classes': (1, 2), 'uids': ('J712', 'J713')}}


def half(j, w):
    with mrcfile.open(f'{M}/{j}_volume_map_half_{w}.mrc', permissive=True) as m:
        return (m.data.astype(np.float32), float(m.voxel_size.x),
                np.array([m.header.origin.x, m.header.origin.y, m.header.origin.z]))


def lowpass(a, vs, res):
    n = a.shape[0]
    f = np.fft.fftfreq(n, d=vs)
    k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2)
    kc, w = 1.0 / res, 1.0 / (res * 1.5)
    t = np.clip((kc + w - k) / (2 * w), 0, 1)
    H = np.where(k <= kc - w, 1.0, np.where(k >= kc + w, 0.0, 0.5 * (1 - np.cos(np.pi * t))))
    return np.real(np.fft.ifftn(np.fft.fftn(a) * H)).astype(np.float32)


def main() -> int:
    st = gemmi.read_structure(REF); st.remove_hydrogens()
    ch, rn, nm, xyz = [], [], [], []
    for c in st[0]:
        for r in c:
            for a in r:
                ch.append(c.name); rn.append(r.seqid.num); nm.append(a.name)
                xyz.append([a.pos.x, a.pos.y, a.pos.z])
    xyz = np.array(xyz)
    reg = regions(ch, rn, nm, xyz)
    poses = json.load(open(f'{O}/s6_poses.json'))
    fits = json.load(open(f'{O}/s6_fit.json'))
    out = {'_method': 'EXPT_1 claim-B test 1/2; no selection-bias control (claim B never had one)'}

    for arm, spec in JOBS.items():
        ja, jb = spec['uids']
        (h1a, vs, org), (h2a, _, _) = half(ja, 'A'), half(ja, 'B')
        h1b, h2b = half(jb, 'A')[0], half(jb, 'B')[0]
        n = h1a.shape[0]
        key = {'arm1': 'arm1_J469', 'arm2': 'arm2_J545'}[arm]
        pose = np.array(poses[key]['model_pos'])
        R, t = pose[:, :3], pose[:, 3]
        gz, gy, gx = np.indices((n, n, n))
        gm = (np.stack([gx, gy, gz], -1).reshape(-1, 3) * vs + org - t) @ np.linalg.inv(R).T

        def on_grid(sel, d=4.0):
            m = np.zeros(n ** 3, bool)
            if sel.sum():
                m[cKDTree(xyz[sel]).query(gm)[0] <= d] = True
            return m.reshape(n, n, n)

        rname = ARM_REGION[arm]
        REGS = {rname: on_grid(reg[rname]), 'tm_core': on_grid(reg['tm_core'], 3.0),
                'site': on_grid(reg['site'])}
        X = lowpass((h1a + h2a) / 2, vs, LP); Y = lowpass((h1b + h2b) / 2, vs, LP)
        tm = REGS['tm_core']
        s = float((X[tm] * Y[tm]).sum() / (Y[tm] ** 2).sum())
        D = X - s * Y
        N = (lowpass(h1a - h2a, vs, LP) - s * lowpass(h1b - h2b, vs, LP)) / 2
        ratio = {k: round(float(np.sqrt((D[v] ** 2).mean()) / np.sqrt((N[v] ** 2).mean())), 3)
                 for k, v in REGS.items()}
        sdN = float(N[REGS[rname] | REGS['tm_core']].std())
        big = np.abs(D) > 4 * sdN
        near = on_grid(reg[rname] & (np.array(ch) == 'R'), 4.0)
        frac = float((big & near).sum() / max(1, big.sum()))
        # rotation between the two compared classes in the claimed region
        cls = fits[arm]['classes']
        def rot(idx):
            k = [x for x in cls if f'_class_{idx:02d}_' in x]
            return np.array(cls[k[0]]['rel_to_reference']['rotvec_deg']) if k else None
        ra, rb = rot(spec['classes'][0]), rot(spec['classes'][1])
        drot = float(np.linalg.norm(ra - rb)) if ra is not None and rb is not None else None
        out[arm] = {'classes': list(spec['classes']), 'uids': [ja, jb], 'region': rname,
                    'reference_body': ARM_REFERENCE[arm], 'scale': round(s, 4),
                    'region_voxels': {k: int(v.sum()) for k, v in REGS.items()},
                    'rms_ratio': ratio,
                    'test1_pass': bool(ratio[rname] >= 3.0),
                    'test2': {'n_gt4sd': int(big.sum()), 'frac_near_region_atoms': round(frac, 3),
                              'rotation_deg': round(drot, 2) if drot else None,
                              'pass_frac_ge_0.5': bool(frac >= 0.5),
                              'pass_rot_ge_1deg': bool(drot is not None and drot >= 1.0)}}
        print(arm, json.dumps(out[arm]), flush=True)
    json.dump(out, open(f'{O}/s6_t1_claimB.json', 'w'), indent=1)
    print('-> out/s6_t1_claimB.json')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
