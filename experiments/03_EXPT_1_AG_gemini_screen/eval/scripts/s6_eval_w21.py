#!/usr/bin/env python3
"""EXPT_1_AG Section 6 — evaluate W21 Test 1b (solvent control) and Test 5 (reproducibility)
strictly following the pre-registered criteria in out/section6_criteria.md.

Out:
  - eval_rep1/out/s6_test1b_ctrl.json
  - eval_rep1/out/s6_test5_repro.json
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path
import gemmi
import mrcfile
import numpy as np
from scipy import ndimage
from scipy.fft import rfftn, irfftn

E = Path("eval_rep1")
W = E / "work/s6"
OUT = E / "out"
REF_MODEL = Path("../EXPT_1/harness/eval_rep1/ref/7S8L.cif")
TM_RANGES = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]


def adjusted_rand_score(labels_true: np.ndarray, labels_pred: np.ndarray) -> float:
    _, i1 = np.unique(labels_true, return_inverse=True)
    _, i2 = np.unique(labels_pred, return_inverse=True)
    n1, n2 = int(i1.max()) + 1, int(i2.max()) + 1
    tab = np.zeros((n1, n2), dtype=np.int64)
    np.add.at(tab, (i1, i2), 1)
    n = int(tab.sum())
    if n < 2:
        return 0.0
    c2 = lambda x: x * (x - 1) / 2.0
    sc = float(c2(tab).sum())
    a = float(c2(tab.sum(1)).sum())
    b = float(c2(tab.sum(0)).sum())
    tot = float(c2(n))
    exp = a * b / tot if tot > 0 else 0.0
    den = 0.5 * (a + b) - exp
    return float((sc - exp) / den) if abs(den) > 1e-12 else 0.0


def lowpass_4A(vol: np.ndarray, vs: float, d_cut: float = 4.0, edge_shells: int = 3) -> np.ndarray:
    N = vol.shape[0]
    fz = np.fft.fftfreq(N, vs)
    fy = np.fft.fftfreq(N, vs)
    fx = np.fft.rfftfreq(N, vs)
    r = np.sqrt(fz[:, None, None] ** 2 + fy[None, :, None] ** 2 + fx[None, None, :] ** 2)
    fcut = 1.0 / d_cut
    df = edge_shells / (N * vs)
    w = np.where(r <= fcut - df / 2, 1.0,
                 np.where(r >= fcut + df / 2, 0.0,
                          0.5 * (1.0 + np.cos(np.pi * (r - (fcut - df / 2)) / df))))
    return irfftn(rfftn(vol.astype(np.float32), workers=8) * w.astype(np.float32),
                  s=vol.shape, axes=(0, 1, 2), workers=8).astype(np.float32)


def get_region_masks(arm: str, shape: tuple[int, int, int], vs: float, orig: np.ndarray, flip: bool):
    """Build site (<=6 A of peptide) and tm_core masks in the volume's voxel coordinates (matching s6_local_tests.py)."""
    poses = json.loads((OUT / "poses.json").read_text())
    local_key = {"arm1": "arm1_J924", "arm2": "arm2_J1038", "arm3": "arm3_J1047"}[arm]
    M = np.array(poses[local_key]["model_pos"], dtype=np.float64)
    st = gemmi.read_structure(str(REF_MODEL))
    pep_xyz, tm_xyz = [], []
    for ch in st[0]:
        for res in ch:
            rn = res.seqid.num
            for at in res:
                if at.element.name == "H":
                    continue
                p = np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64)
                p = M[:3, :3] @ p + M[:3, 3]
                if ch.name == "A":
                    pep_xyz.append(p)
                elif ch.name == "R" and at.name in ("N", "CA", "C", "O") and any(a <= rn <= b for a, b in TM_RANGES):
                    tm_xyz.append(p)
    pep_xyz = np.array(pep_xyz)
    tm_xyz = np.array(tm_xyz)
    N = shape[0]
    # Note: poses[local_key]['model_pos'] is in the Z-FLIPPED frame for arm2!
    # So we compute masks in the flipped frame and flip volumes along axis 0 for arm2 (matching s6_local_tests.py).
    ijk_p = np.round((pep_xyz - orig) / vs).astype(int)
    ijk_p = ijk_p[np.all((ijk_p >= 0) & (ijk_p < N), axis=1)]
    sp = np.zeros(shape, dtype=bool); sp[ijk_p[:, 2], ijk_p[:, 1], ijk_p[:, 0]] = True
    dp = ndimage.distance_transform_edt(~sp) * vs

    ijk_t = np.round((tm_xyz - orig) / vs).astype(int)
    ijk_t = ijk_t[np.all((ijk_t >= 0) & (ijk_t < N), axis=1)]
    st_m = np.zeros(shape, dtype=bool); st_m[ijk_t[:, 2], ijk_t[:, 1], ijk_t[:, 0]] = True
    dt = ndimage.distance_transform_edt(~st_m) * vs

    site = dp <= 6.0
    tm_core = (dt <= 3.0) & (dp > 10.0)
    return site, tm_core


def eval_test1b():
    local_tests = json.loads((OUT / "s6_local_tests.json").read_text())
    # Partition class counts matching each arm's S1 vs S2 claim:
    # arm1: S1(J956)=3 classes vs S2(J957)=3 classes (also check 1 vs 1 for pure states);
    # arm2: S1(J1052)=2 classes vs S2(J1054)=2 classes;
    # arm3: S1(J1105)=1 class vs S2(J1104)=1 class.
    PART_SIZES = {"arm1": (3, 3, 10), "arm2": (2, 2, 10), "arm3": (1, 1, 6)}
    out_p = OUT / "s6_test1b_ctrl.json"
    out = json.loads(out_p.read_text()) if out_p.exists() else {}
    for arm, (m1, m2, K) in PART_SIZES.items():
        if arm in out and out[arm].get("n_partitions_evaluated", 0) > 0:
            print(f"TEST1B {arm}: cached (ratio={out[arm]['ratio_claim_over_ctrl_focus']:.2f}x, PASS={out[arm]['test1_pass']})", flush=True)
            continue
        flip = (arm == "arm2")
        cdirs = [W / "ctrl_maps" / f"t1_{arm}_ctrl_c{k}" for k in range(K)]
        if not all((d / "DONE").exists() for d in cdirs):
            done_n = sum((d / "DONE").exists() for d in cdirs)
            print(f"TEST1B {arm}: only {done_n}/{K} control classes pulled, skipping")
            continue
        # Load moved solvent control mask (in native frame; flip axis 0 if arm2)
        with mrcfile.open(W / "ctrl" / f"{arm}_focus_solvent_ctrl.mrc", permissive=True) as mf:
            fctrl = mf.data.astype(np.float32)
            vs = float(mf.voxel_size.x)
            orig = np.array([float(mf.header.origin.x), float(mf.header.origin.y), float(mf.header.origin.z)])
        if flip:
            fctrl = fctrl[::-1].copy()
        ctrl_mask = fctrl >= 0.5
        site_mask, tm_mask = get_region_masks(arm, fctrl.shape, vs, orig, flip)

        # Load & 4 A low-pass all K control class half maps; keep ONLY the 3 mask vectors in RAM!
        h1_f, h2_f, h1_s, h2_s, h1_t, h2_t, ns = [], [], [], [], [], [], []
        for k, d in enumerate(cdirs):
            info = json.loads((d / "DONE").read_text())
            ns.append(info["n_particles"])
            fa = sorted(d.glob("*half_A.mrc"))[-1]
            fb = sorted(d.glob("*half_B.mrc"))[-1]
            with mrcfile.open(fa, permissive=True) as ma, mrcfile.open(fb, permissive=True) as mb:
                a = ma.data.astype(np.float32)
                b = mb.data.astype(np.float32)
            if flip:
                a = a[::-1].copy(); b = b[::-1].copy()
            la, lb = lowpass_4A(a, vs), lowpass_4A(b, vs)
            h1_f.append(la[ctrl_mask]); h2_f.append(lb[ctrl_mask])
            h1_s.append(la[site_mask]); h2_s.append(lb[site_mask])
            h1_t.append(la[tm_mask]);   h2_t.append(lb[tm_mask])

        ns = np.array(ns, dtype=np.float64)
        h1_f, h2_f = np.stack(h1_f), np.stack(h2_f)
        h1_s, h2_s = np.stack(h1_s), np.stack(h2_s)
        h1_t, h2_t = np.stack(h1_t), np.stack(h2_t)

        def score_pool(idxA, idxB):
            wA = ns[list(idxA)]; wA = wA / wA.sum()
            wB = ns[list(idxB)]; wB = wB / wB.sum()
            # TM core least-squares scale of Y onto X
            tA = 0.5 * (wA @ (h1_t[list(idxA)] + h2_t[list(idxA)]))
            tB = 0.5 * (wB @ (h1_t[list(idxB)] + h2_t[list(idxB)]))
            sc = float(np.dot(tA, tB) / max(np.dot(tB, tB), 1e-12))

            def ratio(A1, A2, B1, B2):
                X = 0.5 * (wA @ (A1 + A2))
                Y = 0.5 * (wB @ (B1 + B2)) * sc
                D = X - Y
                N = 0.5 * ((wA @ (A1 - A2)) - sc * (wB @ (B1 - B2)))
                return float(np.sqrt((D * D).mean()) / max(np.sqrt((N * N).mean()), 1e-12))

            rf = ratio(h1_f[list(idxA)], h2_f[list(idxA)], h1_f[list(idxB)], h2_f[list(idxB)])
            rs = ratio(h1_s[list(idxA)], h2_s[list(idxA)], h1_s[list(idxB)], h2_s[list(idxB)])
            rt = ratio(h1_t[list(idxA)], h2_t[list(idxA)], h1_t[list(idxB)], h2_t[list(idxB)])
            return rf, rs, rt

        best_f = (-1.0, None, None)
        best_s = (-1.0, None, None)
        n_tested = 0
        for idxA in itertools.combinations(range(K), m1):
            rem = [i for i in range(K) if i not in idxA]
            for idxB in itertools.combinations(rem, m2):
                if m1 == m2 and idxB < idxA:
                    continue
                rf, rs, rt = score_pool(idxA, idxB)
                n_tested += 1
                if rf > best_f[0]:
                    best_f = (rf, idxA, idxB, rs, rt)
                if rs > best_s[0]:
                    best_s = (rs, idxA, idxB, rf, rt)

        # Also check 1v1 max pair for all arms as a diagnostic
        best_1v1_f, best_1v1_s = -1.0, -1.0
        for i in range(K):
            for j in range(i + 1, K):
                rf, rs, _ = score_pool((i,), (j,))
                best_1v1_f = max(best_1v1_f, rf)
                best_1v1_s = max(best_1v1_s, rs)

        # Compare against arm's S1 vs S2 delivered claim from s6_local_tests.json
        cl = local_tests["arms"][arm]["pairs"]["S1_cyclic_vs_S2_linear"]
        cl_focus = cl["rms_ratio"]["focus"]
        cl_site = cl["rms_ratio"]["site"]
        pass_1a = cl_site >= 3.0
        pass_1b = cl_focus >= 1.5 * best_f[0]
        pass_1c = cl_site >= 1.5 * best_s[0]
        out[arm] = {
            "partition_sizes": [m1, m2],
            "n_partitions_evaluated": n_tested,
            "claim_S1_vs_S2_focus_rms_ratio": round(cl_focus, 3),
            "claim_S1_vs_S2_site_rms_ratio": round(cl_site, 3),
            "ctrl_best_focus_rms_ratio": round(best_f[0], 3),
            "ctrl_best_focus_partition": [list(best_f[1]), list(best_f[2])],
            "ctrl_best_site_rms_ratio": round(best_s[0], 3),
            "ctrl_best_site_partition": [list(best_s[1]), list(best_s[2])],
            "ctrl_1v1_max_focus": round(best_1v1_f, 3),
            "ctrl_1v1_max_site": round(best_1v1_s, 3),
            "ratio_claim_over_ctrl_focus": round(cl_focus / max(best_f[0], 1e-6), 3),
            "ratio_claim_over_ctrl_site": round(cl_site / max(best_s[0], 1e-6), 3),
            "pass_1a_site_ge_3": pass_1a,
            "pass_1b_focus_ge_1_5x_ctrl": pass_1b,
            "pass_1c_site_ge_1_5x_ctrl": pass_1c,
            "test1_pass": bool(pass_1a and pass_1b and pass_1c),
        }
        print(f"TEST1B {arm}: claim focus={cl_focus:.2f} vs ctrl={best_f[0]:.2f} ({cl_focus/best_f[0]:.2f}x) | "
              f"claim site={cl_site:.2f} vs ctrl={best_s[0]:.2f} ({cl_site/best_s[0]:.2f}x) | PASS={out[arm]['test1_pass']}", flush=True)
    (OUT / "s6_test1b_ctrl.json").write_text(json.dumps(out, indent=1))
    print("WROTE eval_rep1/out/s6_test1b_ctrl.json")


def eval_test5():
    state_idx = json.loads((W / "state_uids_index.json").read_text())
    PRIMARY_JOB = {"arm1": "J945", "arm2": "J1044", "arm3": "J1100"}
    CONS_MAP = {
        "arm1": ("eval_rep1/maps/arm1_J924/map_half_A.mrc", "eval_rep1/maps/arm1_J924/map_half_B.mrc"),
        "arm2": ("eval_rep1/maps/arm2_J1038/J1038_half_A.mrc", "eval_rep1/maps/arm2_J1038/J1038_half_B.mrc"),
        "arm3": ("eval_rep1/maps/arm3_J1047/consensus_receptor_J1047_half_A.mrc", "eval_rep1/maps/arm3_J1047/consensus_receptor_J1047_half_B.mrc"),
    }
    STATE_DIRS = {
        "arm1": {"S1": "arm1_S1_J956", "S2": "arm1_S2_J957", "S3": "arm1_S3_J954", "S4": "arm1_S4_J958"},
        "arm2": {"S1": "arm2_S1_J1052", "S2": "arm2_S2_J1054", "S3": "arm2_S3_J1055", "S4": "arm2_S4_J1056"},
        "arm3": {"S1": "arm3_S1_J1105", "S2": "arm3_S2_J1104", "S3": "arm3_S3_J1107", "S4": "arm3_S4_J1106"},
    }
    out_p = OUT / "s6_test5_repro.json"
    out = json.loads(out_p.read_text()) if out_p.exists() else {}
    for arm in ("arm1", "arm2", "arm3"):
        if arm in out and out[arm].get("n_reruns", 0) == 4:
            print(f"TEST5 SUMMARY {arm}: cached (n=4, median_state_ARI={out[arm]['median_state_ari']})", flush=True)
            continue
        flip = (arm == "arm2")
        # Load original class labels and state labels
        orig_d = np.load(W / f"c3d_{PRIMARY_JOB[arm]}.npz")
        orig_puid = orig_d["puid"]
        orig_cls = orig_d["cls"]
        ord_o = np.argsort(orig_puid)
        sp_o = orig_puid[ord_o]

        # Build clean state labels (for arm1, note J956 overlaps J954; evaluate disjoint S1(J960)/S2(J957)/S3(J954)/S4(J958) AND binary S1(J956) vs S2(J957)!)
        st_lbl = np.full(len(orig_puid), -1, dtype=np.int16)
        st_names = ["S1", "S2", "S3", "S4"]
        for si, sk in enumerate(st_names):
            su = np.load(state_idx[arm][sk]["file"])
            pos = np.searchsorted(sp_o, su)
            inb = pos < len(sp_o)
            ok = sp_o[pos[inb]] == su[inb]
            st_lbl[ord_o[pos[inb][ok]]] = si

        # Load consensus + 4 state maps (4 A LP, site region)
        with mrcfile.open(CONS_MAP[arm][0], permissive=True) as ma, mrcfile.open(CONS_MAP[arm][1], permissive=True) as mb:
            cvol = 0.5 * (ma.data.astype(np.float32) + mb.data.astype(np.float32))
            vs = float(ma.voxel_size.x)
            orig = np.array([float(ma.header.origin.x), float(ma.header.origin.y), float(ma.header.origin.z)])
        if flip:
            cvol = cvol[::-1].copy()
        site_mask, tm_mask = get_region_masks(arm, cvol.shape, vs, orig, flip)
        c_lp = lowpass_4A(cvol, vs)
        c_site = c_lp[site_mask]
        c_tm = c_lp[tm_mask]

        ref_diffs = {}
        for si, sk in enumerate(st_names):
            sd = W / "maps" / STATE_DIRS[arm][sk]
            fa = sorted(sd.glob("*half_A.mrc"))[0]
            fb = sorted(sd.glob("*half_B.mrc"))[0]
            with mrcfile.open(fa, permissive=True) as ma, mrcfile.open(fb, permissive=True) as mb:
                sv = 0.5 * (ma.data.astype(np.float32) + mb.data.astype(np.float32))
            if flip:
                sv = sv[::-1].copy()
            slp = lowpass_4A(sv, vs)
            sc = float(np.dot(c_tm, slp[tm_mask]) / max(np.dot(slp[tm_mask], slp[tm_mask]), 1e-12))
            d_site = slp[site_mask] * sc - c_site
            ref_diffs[si] = d_site - d_site.mean()

        reruns = {}
        for tag in ("half0", "half1", "seed1", "seed2"):
            rdir = W / "repro" / f"t5_{arm}_{tag}"
            if not (rdir / "DONE").exists():
                continue
            info = json.loads((rdir / "DONE").read_text())
            rd = np.load(rdir / "labels.npz")
            rpuid, rcls = rd["puid"], rd["cls"]
            # Match by particle UID
            pos = np.searchsorted(sp_o, rpuid)
            inb = pos < len(sp_o)
            hit = sp_o[pos[inb]] == rpuid[inb]
            ir = np.flatnonzero(inb)[hit]
            io_ = ord_o[pos[inb][hit]]

            ari_raw = adjusted_rand_score(orig_cls[io_], rcls[ir])

            # Map each rerun class k to original state S1..S4 by highest site CC of (class - mean) vs (state - consensus)
            vols = sorted(info["volumes"])
            cls_to_state = {}
            if vols:
                k_sites = []
                k_tms = []
                for vf in vols:
                    with mrcfile.open(rdir / vf, permissive=True) as mv:
                        arr = mv.data.astype(np.float32)
                    if flip:
                        arr = arr[::-1].copy()
                    # Resample if class_3D saved volume at a different box size than local refine!
                    if arr.shape != cvol.shape:
                        zoom_f = cvol.shape[0] / arr.shape[0]
                        arr = ndimage.zoom(arr, zoom_f, order=1)
                    lp = lowpass_4A(arr, vs)
                    k_sites.append(lp[site_mask])
                    k_tms.append(lp[tm_mask])
                k_sites = np.stack(k_sites)
                k_tms = np.stack(k_tms)
                mean_site = k_sites.mean(0)
                mean_tm = k_tms.mean(0)
                for ki in range(len(vols)):
                    sc = float(np.dot(mean_tm, k_tms[ki]) / max(np.dot(k_tms[ki], k_tms[ki]), 1e-12))
                    dv = k_sites[ki] * sc - mean_site
                    dv = dv - dv.mean()
                    dn = np.linalg.norm(dv)
                    best_si, best_cc = 0, -2.0
                    for si, rdv in ref_diffs.items():
                        cc = float(np.dot(dv, rdv) / max(dn * np.linalg.norm(rdv), 1e-12))
                        if cc > best_cc:
                            best_cc, best_si = cc, si
                    cls_to_state[ki] = {"state": st_names[best_si], "state_idx": best_si, "site_cc": round(best_cc, 4)}

            ok_st = st_lbl[io_] >= 0
            s_orig = st_lbl[io_[ok_st]]
            rc_sub = rcls[ir[ok_st]]
            # Pre-registered map-based state ARI
            if cls_to_state:
                s_pred = np.array([cls_to_state[int(k)]["state_idx"] for k in rc_sub], dtype=np.int16)
                ari_state = adjusted_rand_score(s_orig, s_pred)
            else:
                ari_state = None
            # Oracle upper-bound many-to-one mapping (diagnostic)
            oracle = {}
            for k in np.unique(rc_sub):
                vals, cnts = np.unique(s_orig[rc_sub == k], return_counts=True)
                oracle[int(k)] = int(vals[np.argmax(cnts)])
            s_orac = np.array([oracle[int(k)] for k in rc_sub], dtype=np.int16)
            ari_oracle = adjusted_rand_score(s_orig, s_orac)

            reruns[tag] = {
                "uid": info["uid"],
                "n_shared": int(len(ir)),
                "ari_raw_k": round(ari_raw, 5),
                "ari_state_map_matched": round(ari_state, 5) if ari_state is not None else None,
                "ari_state_oracle_upper": round(ari_oracle, 5),
                "class_to_state": cls_to_state,
            }
            print(f"TEST5 {arm} {tag:5s} ({info['uid']}): n={len(ir):,} rawK_ARI={ari_raw:.5f} "
                  f"state_ARI={ari_state if ari_state is None else round(ari_state,5)} oracle_ARI={ari_oracle:.5f}", flush=True)

        aris = [r["ari_state_map_matched"] for r in reruns.values() if r["ari_state_map_matched"] is not None]
        med_ari = float(np.median(aris)) if aris else None
        out[arm] = {
            "reruns": reruns,
            "n_reruns": len(reruns),
            "median_state_ari": round(med_ari, 5) if med_ari is not None else None,
            "test5_pass_ge_030": bool(med_ari is not None and med_ari >= 0.30),
            "test5_artifact_lt_010": bool(med_ari is not None and med_ari < 0.10),
        }
        print(f"TEST5 SUMMARY {arm}: n={len(reruns)} median_state_ARI={med_ari}", flush=True)
    (OUT / "s6_test5_repro.json").write_text(json.dumps(out, indent=1))
    print("WROTE eval_rep1/out/s6_test5_repro.json")


if __name__ == "__main__":
    eval_test1b()
    eval_test5()
