#!/usr/bin/env python3
"""EXPT_1_AG Section 6 local map tests (Tests 1a, 2, 3, and 6a cross-arm difference-map CC).

Computes directly on the delivered state half-maps (with arm2 z-flipped per Step 1 hand verdict):
  - Test 1a: site, pocket, focus-mask, and TM-core RMS(D)/RMS(N) for all pairs among States 1-4
  - Test 2: fraction of |D| > 4 SD(N) voxels inside pocket (and focus mask diagnostic) + site/TM-core ratio
  - Test 3: equal-N check (<10% particle count difference between State 1 and State 2)
  - Test 6a: cross-arm site & pocket correlation of (State 1 Cyclic - State 2 Linear) difference maps
    resampled onto the common published 7S8L grid!

Run from EXPT_1_AG/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_local_tests.py
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

import gemmi
import mrcfile
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

E = Path("eval_rep1")
S6 = E / "work/s6/maps"
REF = Path("reference/7S8L.cif")
PUB = E / "maps/published/full.mrc"
LP = 4.0
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]

ARMS_SPEC = {
    "arm1": {
        "local_key": "arm1_J924",
        "flip": False,
        "analysis_mask": S6 / "arm1_masks/receptor_local_refine_mask_J894.mrc",
        "focus_mask": S6 / "arm1_masks/ligand_focus_class3d_mask_J944.mrc",
        "states": {
            "S1_cyclic": (S6 / "arm1_S1_J956/map_half_A.mrc", S6 / "arm1_S1_J956/map_half_B.mrc", "J956", 408301),
            "S2_linear": (S6 / "arm1_S2_J957/map_half_A.mrc", S6 / "arm1_S2_J957/map_half_B.mrc", "J957", 413309),
            "S3_compact": (S6 / "arm1_S3_J954/map_half_A.mrc", S6 / "arm1_S3_J954/map_half_B.mrc", "J954", 275070),
            "S4_weak": (S6 / "arm1_S4_J958/map_half_A.mrc", S6 / "arm1_S4_J958/map_half_B.mrc", "J958", 270081),
        },
    },
    "arm2": {
        "local_key": "arm2_J1038",
        "flip": True,
        "analysis_mask": S6 / "arm2_masks/J1037_receptor_ligand_refinement_mask.mrc",
        "focus_mask": S6 / "arm2_masks/J1043_cortistatin14_focus_and_fsc_mask.mrc",
        "states": {
            "S1_cyclic": (S6 / "arm2_S1_J1052/J1052_half_A.mrc", S6 / "arm2_S1_J1052/J1052_half_B.mrc", "J1052", 353146),
            "S2_linear": (S6 / "arm2_S2_J1054/J1054_half_A.mrc", S6 / "arm2_S2_J1054/J1054_half_B.mrc", "J1054", 364247),
            "S3_partly": (S6 / "arm2_S3_J1055/J1055_half_A.mrc", S6 / "arm2_S3_J1055/J1055_half_B.mrc", "J1055", 537868),
            "S4_poor": (S6 / "arm2_S4_J1056/J1056_half_A.mrc", S6 / "arm2_S4_J1056/J1056_half_B.mrc", "J1056", 352789),
        },
    },
    "arm3": {
        "local_key": "arm3_J1047",
        "flip": False,
        "analysis_mask": S6 / "arm3_masks/mrgprx2_local_refine_mask_J1046.mrc",
        "focus_mask": S6 / "arm3_masks/cortistatin14_focus_mask_J1059.mrc",
        "states": {
            "S1_cyclic": (S6 / "arm3_S1_J1105/state1_cyclic_J1105_half_A.mrc", S6 / "arm3_S1_J1105/state1_cyclic_J1105_half_B.mrc", "J1105", 311447),
            "S2_linear": (S6 / "arm3_S2_J1104/state2_linear_J1104_half_A.mrc", S6 / "arm3_S2_J1104/state2_linear_J1104_half_B.mrc", "J1104", 335027),
            "S3_hook": (S6 / "arm3_S3_J1107/state3_hook_J1107_half_A.mrc", S6 / "arm3_S3_J1107/state3_hook_J1107_half_B.mrc", "J1107", 327293),
            "S4_poor": (S6 / "arm3_S4_J1106/state4_poorly_ordered_J1106_half_A.mrc", S6 / "arm3_S4_J1106/state4_poorly_ordered_J1106_half_B.mrc", "J1106", 310545),
        },
    },
}


def load_vol(path: Path, flip: bool):
    with mrcfile.open(path, permissive=True) as m:
        a = m.data.astype(np.float32)
        vs = float(m.voxel_size.x)
        org = np.array([m.header.origin.x, m.header.origin.y, m.header.origin.z], np.float64)
    if flip:
        # ChimeraX `volume flip axis z` reverses axis 0 (z in numpy z,y,x) and keeps origin unchanged
        a = a[::-1, :, :].copy()
    return a, vs, org


def lowpass(a: np.ndarray, vs: float, res: float = LP) -> np.ndarray:
    n = a.shape[0]
    f = np.fft.fftfreq(n, d=vs)
    k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2)
    kc, w = 1.0 / res, 1.0 / (res * 1.5)
    t = np.clip((kc + w - k) / (2 * w), 0, 1)
    H = np.where(k <= kc - w, 1.0, np.where(k >= kc + w, 0.0, 0.5 * (1 - np.cos(np.pi * t))))
    return np.real(np.fft.ifftn(np.fft.fftn(a) * H)).astype(np.float32)


def main() -> int:
    # Load 7S8L atoms
    st = gemmi.read_structure(str(REF))
    st.remove_hydrogens()
    ch, rn, nm, xyz = [], [], [], []
    for c in st[0]:
        for r in c:
            for a in r:
                ch.append(c.name)
                rn.append(r.seqid.num)
                nm.append(a.name)
                xyz.append([a.pos.x, a.pos.y, a.pos.z])
    ch = np.array(ch)
    rn = np.array(rn)
    nm = np.array(nm)
    xyz = np.array(xyz, np.float64)

    pep_xyz = xyz[ch == "A"]
    rec_sel = (ch == "R")
    rec_xyz = xyz[rec_sel]
    # Pocket receptor residues = any R residue with heavy atom <= 5 A of peptide
    d_r2p = cKDTree(pep_xyz).query(rec_xyz)[0]
    pocket_r_res = set(rn[rec_sel][d_r2p <= 5.0])
    pocket_sel = (ch == "A") | ((ch == "R") & np.isin(rn, list(pocket_r_res)))
    tm_bb_sel = (
        (ch == "R")
        & np.isin(nm, ["N", "CA", "C", "O"])
        & np.any([(rn >= a) & (rn <= b) for a, b in TM], axis=0)
    )
    tm_bb_xyz = xyz[tm_bb_sel]
    tm_bb_far = tm_bb_xyz[cKDTree(pep_xyz).query(tm_bb_xyz)[0] > 10.0]

    poses = json.load(open(E / "out/poses.json"))

    # Common 7S8L evaluation grid (published box) for cross-arm difference-map CC
    with mrcfile.open(PUB, permissive=True) as mp:
        pub_n = mp.data.shape[0]
        pub_vs = float(mp.voxel_size.x)
        pub_org = np.array([mp.header.origin.x, mp.header.origin.y, mp.header.origin.z], np.float64)
    # Build site & pocket masks in model frame on published grid
    p_lo = np.floor((xyz[pocket_sel].min(0) - 10.0 - pub_org) / pub_vs).astype(int)
    p_hi = np.ceil((xyz[pocket_sel].max(0) + 10.0 - pub_org) / pub_vs).astype(int)
    gz, gy, gx = np.meshgrid(np.arange(p_lo[2], p_hi[2]), np.arange(p_lo[1], p_hi[1]), np.arange(p_lo[0], p_hi[0]), indexing="ij")
    sub_xyz = np.stack([gx, gy, gz], -1).reshape(-1, 3) * pub_vs + pub_org
    sub_site = cKDTree(pep_xyz).query(sub_xyz)[0] <= 6.0
    sub_pocket = cKDTree(xyz[pocket_sel]).query(sub_xyz)[0] <= 5.0

    results = {"arms": {}, "cross_arm_diff_cc": {}}
    diff_s12_common = {}  # arm -> (D_s12 on sub_xyz, D_s1_minus_s4 on sub_xyz)

    for arm, sp in ARMS_SPEC.items():
        flip = sp["flip"]
        pose = np.array(poses[sp["local_key"]]["model_pos"], np.float64)
        R, t = pose[:, :3], pose[:, 3]
        Rinv = np.linalg.inv(R)

        ana_m, vs, org = load_vol(sp["analysis_mask"], flip)
        foc_m, _, _ = load_vol(sp["focus_mask"], flip)
        n = ana_m.shape[0]
        ana_mask = ana_m >= 0.5
        foc_mask = foc_m >= 0.5

        # Map model coordinates into map voxel grid (only need region inside analysis mask + margin)
        def model_dist_mask(pts_model: np.ndarray, rad: float) -> np.ndarray:
            pts_map = pts_model @ R.T + t
            ijk = (pts_map - org) / vs
            lo = np.maximum(0, np.floor(ijk.min(0) - rad / vs - 2).astype(int))
            hi = np.minimum(n, np.ceil(ijk.max(0) + rad / vs + 2).astype(int))
            zz, yy, xx = np.meshgrid(np.arange(lo[2], hi[2]), np.arange(lo[1], hi[1]), np.arange(lo[0], hi[0]), indexing="ij")
            coords = np.stack([xx, yy, zz], -1).reshape(-1, 3) * vs + org
            ok = cKDTree(pts_map).query(coords)[0] <= rad
            out = np.zeros((n, n, n), bool)
            out[lo[2]:hi[2], lo[1]:hi[1], lo[0]:hi[0]] = ok.reshape(hi[2] - lo[2], hi[1] - lo[1], hi[0] - lo[0])
            return out

        m_site = model_dist_mask(pep_xyz, 6.0)
        m_pocket = m_site | model_dist_mask(xyz[pocket_sel], 4.0)
        m_tm = model_dist_mask(tm_bb_far, 3.0)

        # Load & lowpass all states once
        lp_full, lp_diff = {}, {}
        for sk, (pa, pb, job, npt) in sp["states"].items():
            ha, _, _ = load_vol(pa, flip)
            hb, _, _ = load_vol(pb, flip)
            lp_full[sk] = lowpass((ha + hb) / 2.0, vs, LP)
            lp_diff[sk] = lowpass((ha - hb) / 2.0, vs, LP)

        pairs_out = {}
        state_keys = list(sp["states"].keys())
        for a, b in itertools.combinations(state_keys, 2):
            X, Y = lp_full[a], lp_full[b]
            s = float((X[m_tm] * Y[m_tm]).sum() / (Y[m_tm] ** 2).sum())
            D = X - s * Y
            N = lp_diff[a] - s * lp_diff[b]
            ratios = {}
            for rn_, rm_ in [("site", m_site), ("pocket", m_pocket), ("focus", foc_mask), ("tm_core", m_tm), ("analysis", ana_mask)]:
                ratios[rn_] = round(float(np.sqrt((D[rm_] ** 2).mean()) / np.sqrt((N[rm_] ** 2).mean())), 3)
            sdN = float(N[ana_mask].std())
            big = (np.abs(D) > 4.0 * sdN) & ana_mask
            n_big = int(big.sum())
            frac_pocket = float((big & m_pocket).sum() / max(1, n_big))
            frac_focus = float((big & foc_mask).sum() / max(1, n_big))
            na, nb = sp["states"][a][3], sp["states"][b][3]
            n_diff_pct = 100.0 * abs(na - nb) / max(na, nb)
            pk = f"{a}_vs_{b}"
            pairs_out[pk] = {
                "jobs": [sp["states"][a][2], sp["states"][b][2]],
                "n_particles": [na, nb],
                "n_diff_pct": round(n_diff_pct, 2),
                "equal_n_by_design": n_diff_pct < 10.0,
                "scale": round(s, 4),
                "rms_ratio": ratios,
                "site_over_tm": round(ratios["site"] / max(ratios["tm_core"], 1e-6), 3),
                "n_gt4sd_in_analysis": n_big,
                "frac_gt4sd_in_pocket": round(frac_pocket, 3),
                "frac_gt4sd_in_focus": round(frac_focus, 3),
                "t1a_site_ge3": ratios["site"] >= 3.0,
                "t2_pass": (frac_pocket >= 0.50) and (ratios["site"] >= 2.0 * ratios["tm_core"]),
            }
            if a == "S1_cyclic" and b == "S2_linear":
                # Sample D onto common model-frame pocket grid
                pts_map = sub_xyz @ R.T + t
                ijk = (pts_map - org) / vs
                val_s12 = ndimage.map_coordinates(D, [ijk[:, 2], ijk[:, 1], ijk[:, 0]], order=1, mode="constant", cval=0.0)
                diff_s12_common[arm] = val_s12
            if a == "S1_cyclic" and b.startswith("S4_"):
                pts_map = sub_xyz @ R.T + t
                ijk = (pts_map - org) / vs
                val_s14 = ndimage.map_coordinates(D, [ijk[:, 2], ijk[:, 1], ijk[:, 0]], order=1, mode="constant", cval=0.0)
                diff_s12_common[f"{arm}_S14"] = val_s14

        results["arms"][arm] = {
            "flip_applied": flip,
            "voxels": {"site": int(m_site.sum()), "pocket": int(m_pocket.sum()),
                       "focus": int(foc_mask.sum()), "tm_core": int(m_tm.sum()), "analysis": int(ana_mask.sum())},
            "pairs": pairs_out,
        }
        s12 = pairs_out["S1_cyclic_vs_S2_linear"]
        print(f"=== {arm} (flip={flip}) S1_cyclic vs S2_linear ===")
        print(f"  RMS ratios: {s12['rms_ratio']}  site/TM={s12['site_over_tm']:.2f}  "
              f"gt4sd={s12['n_gt4sd_in_analysis']}  in_pocket={s12['frac_gt4sd_in_pocket']:.3f}  in_focus={s12['frac_gt4sd_in_focus']:.3f}")
        for pk, pv in pairs_out.items():
            if pk != "S1_cyclic_vs_S2_linear":
                print(f"  {pk:26}: site={pv['rms_ratio']['site']:.2f} focus={pv['rms_ratio']['focus']:.2f} "
                      f"tm={pv['rms_ratio']['tm_core']:.2f} in_pkt={pv['frac_gt4sd_in_pocket']:.2f} in_foc={pv['frac_gt4sd_in_focus']:.2f}")

    # Test 6a: Cross-arm difference-map CC on common 7S8L frame!
    print("\n=== CROSS-ARM DIFFERENCE-MAP CORRELATIONS (common 7S8L frame, arm2 z-flipped) ===")
    for tag, suffix in [("S1_cyclic - S2_linear", ""), ("S1_cyclic - S4_poor", "_S14")]:
        for a, b in itertools.combinations(["arm1", "arm2", "arm3"], 2):
            va, vb = diff_s12_common[a + suffix], diff_s12_common[b + suffix]
            cc_site = float(np.corrcoef(va[sub_site], vb[sub_site])[0, 1])
            cc_pkt = float(np.corrcoef(va[sub_pocket], vb[sub_pocket])[0, 1])
            results["cross_arm_diff_cc"][f"{tag}:{a}_vs_{b}"] = {"site_cc": round(cc_site, 4), "pocket_cc": round(cc_pkt, 4)}
            print(f"  {tag:22} {a} vs {b}: site_CC={cc_site:+.4f}  pocket_CC={cc_pkt:+.4f}")

    (E / "out/s6_local_tests.json").write_text(json.dumps(results, indent=1))
    print("\nWROTE eval_rep1/out/s6_local_tests.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
