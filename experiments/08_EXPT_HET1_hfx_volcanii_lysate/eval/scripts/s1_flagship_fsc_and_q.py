#!/usr/bin/env python3
"""Module 1: Uniform EXPT_1 Section A FSC + Pintilie 2020 Q-score on flagship 70S (AHA + E/E-tRNA).

Compares published EMD-76336 directly against each run's delivered AHA + E/E-tRNA map on its NATIVE grid
using ONE identical reference model (PDB 12DM) and ONE identical soft-mask formula (5 A dilation + 6 A cosine edge,
phase randomization beyond unmasked FSC < 0.8, RELION noise substitution from k0+2, dip rule at k0+6).
Computes FSC & Q-scores globally (whole 70S) AND on key biological sub-regions:
  - 50S subunit, 30S subunit, E/E-tRNA, AHA (HVO_2384), and the 2 x AMP ligands (Site 3 & Site 4).
Also evaluates each run's OWN delivered model in its own raw unsharpened half-map average with the exact same Q-score code.

Run with cctbx Python:
  EXPT_1/harness/local/envs/cctbx/bin/python EXPT_HET1/eval/scripts/s1_flagship_fsc_and_q.py
"""
from __future__ import annotations

import gc
import json
import os
import resource
import time
from pathlib import Path
import gemmi
import mrcfile
import numpy as np
from scipy import fft as sp_fft, ndimage
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
REF = EVAL / "ref"
MAPS = EVAL / "maps"
OUT = EVAL / "out"

# Pintilie et al. 2020 Q-score sampling constants (identical to EXPT_1/harness/eval_rep1/scripts/s2_fit_q.py)
NF = 64
_i = np.arange(NF) + 0.5
FIB = np.stack([
    np.cos(np.pi * (1 + 5 ** 0.5) * _i) * np.sqrt(1 - (1 - 2 * _i / NF) ** 2),
    np.sin(np.pi * (1 + 5 ** 0.5) * _i) * np.sqrt(1 - (1 - 2 * _i / NF) ** 2),
    1 - 2 * _i / NF,
], 1)
RAD = np.round(np.arange(0, 2.01, 0.1), 2)
SIG = 0.6
NP = 8


def load_mrc(path: Path) -> tuple[np.ndarray, np.ndarray, float]:
    """Return (data_zyx_float32, origin_xyz_A, apix_A)."""
    with mrcfile.open(str(path), permissive=True) as m:
        arr = np.asarray(m.data, dtype=np.float32).copy()
        apix = float(m.voxel_size.x)
        # Standard MRC origin: origin.{x,y,z} + nstart * apix
        ox = float(m.header.origin.x) + float(m.header.nxstart) * apix
        oy = float(m.header.origin.y) + float(m.header.nystart) * apix
        oz = float(m.header.origin.z) + float(m.header.nzstart) * apix
    return arr, np.array([ox, oy, oz], dtype=np.float64), apix


def interp_map(vol_zyx: np.ndarray, origin_xyz: np.ndarray, apix: float, pts_xyz: np.ndarray) -> np.ndarray:
    """Trilinear interpolation at Cartesian pts_xyz (N, 3) into MRC array indexed [z, y, x]."""
    ijk = (pts_xyz - origin_xyz[None, :]) / apix  # (N, 3) -> x, y, z indices
    coords = np.vstack([ijk[:, 2], ijk[:, 1], ijk[:, 0]])
    return ndimage.map_coordinates(vol_zyx, coords, order=1, mode="constant", cval=0.0)


def refine_rigid_to_map(vol_zyx: np.ndarray, origin_xyz: np.ndarray, apix: float,
                        sample_xyz: np.ndarray, R0: np.ndarray, t0: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Local 6-DOF rigid-body refinement maximizing mean density at heavy-atom positions on a 3 A smoothed map."""
    sm = ndimage.gaussian_filter(vol_zyx, sigma=max(0.5, 1.2 / apix))
    cen = sample_xyz.mean(0)
    pts0 = sample_xyz - cen

    def eval_pose(p):
        dR = Rotation.from_rotvec(p[:3]).as_matrix()
        R = dR @ R0
        t = dR @ (t0 + R0 @ cen) - R @ cen + p[3:6]
        xyz = (pts0 + cen) @ R.T + t
        return -float(interp_map(sm, origin_xyz, apix, xyz).mean())

    res = minimize(eval_pose, np.zeros(6), method="Powell",
                   options={"xtol": 1e-3, "ftol": 1e-4, "maxiter": 40})
    p = res.x
    dR = Rotation.from_rotvec(p[:3]).as_matrix()
    R = dR @ R0
    t = dR @ (t0 + R0 @ cen) - R @ cen + p[3:6]
    return R, t, -float(res.fun)


def load_heavy_atoms_with_roles(cif_path: Path, roles_map: dict[str, str] | None = None) -> tuple[np.ndarray, list[str], list[str]]:
    st = gemmi.read_structure(str(cif_path))
    pts, chains, tags = [], [], []
    for ch in st[0]:
        for res in ch:
            rn = res.name.strip().upper()
            is_amp = (rn == "AMP")
            if is_amp:
                tag = f"AMP_{ch.name}_{res.seqid.num}"
            elif roles_map is not None:
                tag = roles_map.get(ch.name, "other")
            else:
                tag = "other"
            for at in res:
                if at.element.name == "H":
                    continue
                if rn in ("HOH", "WAT"):
                    continue
                if not is_amp and roles_map is not None and ch.name not in roles_map:
                    continue
                pts.append([at.pos.x, at.pos.y, at.pos.z])
                chains.append(ch.name)
                tags.append(tag)
    return np.array(pts, dtype=np.float64), chains, tags


def compute_qscores(vol_zyx: np.ndarray, origin_xyz: np.ndarray, apix: float,
                    scored_xyz: np.ndarray, all_xyz: np.ndarray) -> np.ndarray:
    """Exact Pintilie 2020 Q-score in chunks so 140k-atom ribosomes use <1 GB RAM."""
    tree = cKDTree(all_xyz)
    n_at = len(scored_xyz)
    out = np.empty(n_at, dtype=np.float64)
    chunk = 8000
    for s0 in range(0, n_at, chunk):
        s1 = min(n_at, s0 + chunk)
        xyz = scored_xyz[s0:s1]
        m = s1 - s0
        pts_l, own_l, ref_l = [], [], []
        for r in RAD:
            g = np.exp(-0.5 * (r / SIG) ** 2)
            if r == 0:
                pts_l.append(xyz)
                own_l.append(np.arange(m))
                ref_l.append(np.full(m, g))
                continue
            cand = (xyz[:, None, :] + r * FIB[None]).reshape(-1, 3)
            d, _ = tree.query(cand, workers=4)
            ok = (d >= r - 1e-3).reshape(m, NF)
            keep = ok & (np.cumsum(ok, 1) <= NP)
            ia, ib = np.nonzero(keep)
            pts_l.append(cand.reshape(m, NF, 3)[ia, ib])
            own_l.append(ia)
            ref_l.append(np.full(len(ia), g))
        pts = np.concatenate(pts_l)
        own = np.concatenate(own_l)
        ref = np.concatenate(ref_l)
        u = interp_map(vol_zyx, origin_xyz, apix, pts).astype(np.float64)
        cnt = np.bincount(own, minlength=m).astype(np.float64)
        mu = np.bincount(own, u, minlength=m) / np.maximum(cnt, 1.0)
        mv = np.bincount(own, ref, minlength=m) / np.maximum(cnt, 1.0)
        du = u - mu[own]
        dv = ref - mv[own]
        num = np.bincount(own, du * dv, minlength=m)
        den = np.sqrt(np.bincount(own, du * du, minlength=m) * np.bincount(own, dv * dv, minlength=m) + 1e-30)
        out[s0:s1] = num / den
    return out


def make_soft_mask(shape_zyx: tuple[int, int, int], origin_xyz: np.ndarray, apix: float,
                   pts_xyz: np.ndarray, dilate_A: float = 5.0, edge_A: float = 6.0) -> np.ndarray:
    ijk = np.round((pts_xyz - origin_xyz[None, :]) / apix).astype(int)
    nz, ny, nx = shape_zyx
    ok = (ijk[:, 0] >= 0) & (ijk[:, 0] < nx) & (ijk[:, 1] >= 0) & (ijk[:, 1] < ny) & (ijk[:, 2] >= 0) & (ijk[:, 2] < nz)
    ijk = ijk[ok]
    pad = int(np.ceil((dilate_A + edge_A) / apix)) + 2
    x0, x1 = max(0, int(ijk[:, 0].min()) - pad), min(nx, int(ijk[:, 0].max()) + pad + 1)
    y0, y1 = max(0, int(ijk[:, 1].min()) - pad), min(ny, int(ijk[:, 1].max()) + pad + 1)
    z0, z1 = max(0, int(ijk[:, 2].min()) - pad), min(nz, int(ijk[:, 2].max()) + pad + 1)
    seed = np.zeros((z1 - z0, y1 - y0, x1 - x0), dtype=bool)
    seed[ijk[:, 2] - z0, ijk[:, 1] - y0, ijk[:, 0] - x0] = True
    dist = ndimage.distance_transform_edt(~seed).astype(np.float32) * np.float32(apix)
    sub = np.where(dist <= dilate_A, 1.0,
                   np.where(dist >= dilate_A + edge_A, 0.0,
                            0.5 * (1.0 + np.cos(np.pi * (dist - dilate_A) / edge_A)))).astype(np.float32)
    mask = np.zeros(shape_zyx, dtype=np.float32)
    mask[z0:z1, y0:y1, x0:x1] = sub
    return mask


def section_a_fsc_multi(a: np.ndarray, b: np.ndarray, masks: dict[str, np.ndarray], apix: float) -> dict[str, dict]:
    """Identical to EXPT_1/harness/eval_rep1/scripts/fsc_check.py, caching unmasked FSC & phase-rand once per map."""
    N = a.shape[0]
    assert a.shape == (N, N, N) and b.shape == (N, N, N)
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    fr = [np.fft.fftfreq(N, apix), np.fft.fftfreq(N, apix), np.fft.rfftfreq(N, apix)]
    shn = np.minimum(
        np.round(np.sqrt(fr[0][:, None, None]**2 + fr[1][None, :, None]**2 + fr[2][None, None, :]**2) * N * apix).astype(np.int32),
        N // 2,
    )
    ns = N // 2 + 1
    fq = np.arange(ns) / (N * apix)

    def fsc_from_fft(X, Y):
        num = np.bincount(shn.ravel(), (X.real * Y.real + X.imag * Y.imag).ravel(), ns)
        den = np.sqrt(np.bincount(shn.ravel(), (X.real**2 + X.imag**2).ravel(), ns) *
                      np.bincount(shn.ravel(), (Y.real**2 + Y.imag**2).ravel(), ns))
        q = num / np.maximum(den, 1e-30)
        q[0] = 1.0
        return q

    def fsc_pair(x, y):
        X = sp_fft.rfftn(x, workers=4)
        Y = sp_fft.rfftn(y, workers=4)
        q = fsc_from_fft(X, Y)
        del X, Y
        return q

    def cross(c, thr, start):
        for k in range(max(start, 1), len(c)):
            if c[k] < thr:
                t = (c[k - 1] - thr) / (c[k - 1] - c[k] + 1e-12)
                return float(1.0 / (fq[k - 1] + t * (fq[k] - fq[k - 1])))
        return float(1.0 / fq[-1])

    Xa = sp_fft.rfftn(a, workers=4)
    Xb = sp_fft.rfftn(b, workers=4)
    fu = fsc_from_fft(Xa, Xb)
    below = np.where(fu[1:] < 0.8)[0]
    k0 = int(below[0]) + 1 if len(below) else 2
    rng = np.random.default_rng(0)
    hi = shn >= k0
    n_hi = int(hi.sum())

    Xa[hi] = (np.abs(Xa[hi]) * np.exp(2j * np.pi * rng.random(n_hi))).astype(np.complex64)
    ra = sp_fft.irfftn(Xa, s=a.shape, axes=(0, 1, 2), workers=4).astype(np.float32)
    del Xa
    Xb[hi] = (np.abs(Xb[hi]) * np.exp(2j * np.pi * rng.random(n_hi))).astype(np.complex64)
    rb = sp_fft.irfftn(Xb, s=b.shape, axes=(0, 1, 2), workers=4).astype(np.float32)
    del Xb
    gc.collect()

    out = {}
    for mname, mask in masks.items():
        ft = fsc_pair(a * mask, b * mask)
        fn = fsc_pair(ra * mask, rb * mask)
        fc = ft.copy()
        fc[k0 + 2:] = (ft[k0 + 2:] - fn[k0 + 2:]) / np.maximum(1.0 - fn[k0 + 2:], 1e-6)
        c_dip = cross(fc, 0.143, k0 + 6)
        kc = int(np.argmin(np.abs(1.0 / np.maximum(fq, 1e-9) - c_dip)))
        out[mname] = {
            "px_A": round(apix, 4),
            "box": N,
            "nyquist_A": round(2.0 * apix, 4),
            "mask_voxels_eq": round(float(mask.sum()), 1),
            "k0_shell": k0,
            "k0_A": round(float(1.0 / fq[k0]), 3),
            "unmasked_0143": round(cross(fu, 0.143, 1), 4),
            "masked_uncorr_0143": round(cross(ft, 0.143, 1), 4),
            "masked_uncorr_05": round(cross(ft, 0.5, 1), 4),
            "corrected_0143_dip_rule": round(c_dip, 4),
            "corrected_0143_no_dip_rule": round(cross(fc, 0.143, k0 + 2), 4),
            "corrected_05": round(cross(fc, 0.5, 1), 4),
            "noise_fsc_at_corrected_0143": round(float(fn[kc]), 4),
            "curves": {
                "freq": fq.round(5).tolist(),
                "unmasked": fu.round(4).tolist(),
                "masked": ft.round(4).tolist(),
                "phase_rand": fn.round(4).tolist(),
                "corrected": fc.round(4).tolist(),
            },
        }
    del ra, rb, shn
    gc.collect()
    return out


def main():
    import sys
    sys.path.insert(0, str(EVAL / "scripts"))
    import s2_own_models_vs_12dm as s2m

    OUT.mkdir(parents=True, exist_ok=True)
    ref_cif = REF / "12DM.cif"
    ref_ch, ref_amps = s2m.extract_chains(ref_cif)
    ref_roles = s2m.identify_ref_roles(ref_ch, ref_amps)
    ref_pts, ref_chains, ref_tags = load_heavy_atoms_with_roles(ref_cif, ref_roles)
    ref_tags_arr = np.array(ref_tags)

    own_vs = json.loads((OUT / "s2_own_models_vs_12dm.json").read_text()) if (OUT / "s2_own_models_vs_12dm.json").is_file() else {}

    # Regions for Q-score & sub-region FSC
    is_aha = (ref_tags_arr == "AHA_HVO_2384")
    is_amp = np.array([t.startswith("AMP_") for t in ref_tags])
    is_50s = np.isin(ref_tags_arr, ["23S_rRNA", "5S_rRNA", "50S_prot"])
    is_30s = np.isin(ref_tags_arr, ["16S_rRNA", "30S_prot"])
    is_etrna = (ref_tags_arr == "E_tRNA")
    # AHA pocket = AHA + 2xAMP + ribosome heavy atoms within 6 A of AHA/AMP
    pocket_tree = cKDTree(ref_pts[is_aha | is_amp])
    d_pock, _ = pocket_tree.query(ref_pts, workers=-1)
    is_pocket = is_aha | is_amp | (d_pock <= 6.0)

    entries = [
        ("published", "published", "published", 0, "EMD-76336",
         REF / "emd_76336_half_map_1.map", REF / "emd_76336_half_map_2.map", None),
        ("het1_fc_rep1", "full_context", "arm2_ablation", 1, "J339",
         MAPS / "het1_fc_rep1/flagship_70S_AHA_EE/half_A.mrc",
         MAPS / "het1_fc_rep1/flagship_70S_AHA_EE/half_B.mrc",
         own_vs.get("het1_fc_rep1", {}).get("global_xform_to_12dm")),
        ("het1_nc_rep1", "no_context", "arm2_ablation", 1, "J583",
         MAPS / "het1_nc_rep1/flagship_70S_AHA_EE/map_half_A.mrc",
         MAPS / "het1_nc_rep1/flagship_70S_AHA_EE/map_half_B.mrc",
         own_vs.get("het1_nc_rep1", {}).get("global_xform_to_12dm")),
    ]

    out_all = {}
    score_rows = []
    # Subsample 8000 backbone/heavy atoms for fast 6-DOF pose refinement
    sub_idx = np.linspace(0, len(ref_pts) - 1, min(8000, len(ref_pts)), dtype=int)

    for run, cond, overs, rep, job, h1p, h2p, xform_to_12dm in entries:
        if not (h1p.is_file() and h2p.is_file()):
            print(f"Skipping {run}: missing half maps")
            continue
        print(f"\n=== Evaluating {run} ({job}) ===", flush=True)
        h1, orig, apix = load_mrc(h1p)
        h2, _, _ = load_mrc(h2p)
        full = 0.5 * (h1 + h2)

        # Initial 12DM -> map transform: identity for published, inverse of (mod->12DM) for agent maps
        if xform_to_12dm is not None:
            Rg = np.array(xform_to_12dm["R"], dtype=np.float64)
            tg = np.array(xform_to_12dm["t"], dtype=np.float64)
            R0 = Rg.T
            t0 = -Rg.T @ tg
        else:
            R0 = np.eye(3)
            t0 = np.zeros(3)

        # Refine 12DM pose into this map AND verify handedness (orig vs Z-flipped)
        R_fit, t_fit, dens_orig = refine_rigid_to_map(full, orig, apix, ref_pts[sub_idx], R0, t0)
        pts_in_map = ref_pts @ R_fit.T + t_fit
        # Hand check: density at Z-flipped map center
        h_zflip = full[::-1, :, :]
        dens_zflip = float(interp_map(ndimage.gaussian_filter(h_zflip, 1.0), orig, apix, pts_in_map[sub_idx]).mean())
        print(f"  Pose fit density: orig={dens_orig:.5f} vs zflip={dens_zflip:.5f} (right-handed={dens_orig > dens_zflip})", flush=True)

        t_s = time.time()
        print("  Building soft masks (bbox EDT)...", flush=True)
        m_whole = make_soft_mask(full.shape, orig, apix, pts_in_map, 5.0, 6.0)
        m_pock = make_soft_mask(full.shape, orig, apix, pts_in_map[is_pocket], 5.0, 6.0)
        m_30s = make_soft_mask(full.shape, orig, apix, pts_in_map[is_30s | is_etrna], 5.0, 6.0)
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
        print(f"  Masks ready in {time.time()-t_s:.1f}s (peak RSS {rss:.2f} GB); computing Section A FSC...", flush=True)
        fscs = section_a_fsc_multi(h1, h2, {"whole": m_whole, "pocket": m_pock, "30s": m_30s}, apix)
        fsc_whole, fsc_pock, fsc_30s = fscs["whole"], fscs["pocket"], fscs["30s"]
        del m_whole, m_pock, m_30s, h1, h2
        gc.collect()
        print(f"  FSC 0.143 (dip): whole={fsc_whole['corrected_0143_dip_rule']} A (unmasked={fsc_whole['unmasked_0143']} A) | "
              f"AHA+AMP_pocket={fsc_pock['corrected_0143_dip_rule']} A | 30S+EtRNA={fsc_30s['corrected_0143_dip_rule']} A", flush=True)

        print("  Computing fixed-12DM Pintilie 2020 Q-scores...", flush=True)
        q_all = compute_qscores(full, orig, apix, pts_in_map, pts_in_map)
        amp_tags = sorted({t for t in ref_tags if t.startswith("AMP_")})
        q_summary = {
            "whole_70S_mean": round(float(q_all.mean()), 4),
            "whole_70S_median": round(float(np.median(q_all)), 4),
            "50S_mean": round(float(q_all[is_50s].mean()), 4),
            "30S_mean": round(float(q_all[is_30s].mean()), 4),
            "E_tRNA_mean": round(float(q_all[is_etrna].mean()), 4),
            "AHA_HVO_2384_mean": round(float(q_all[is_aha].mean()), 4),
            "AHA_HVO_2384_median": round(float(np.median(q_all[is_aha])), 4),
            "AMP_both_mean": round(float(q_all[is_amp].mean()), 4) if is_amp.any() else None,
            "AMP_per_ligand": {t: round(float(q_all[ref_tags_arr == t].mean()), 4) for t in amp_tags},
        }
        print(f"  Fixed-12DM Q: 70S={q_summary['whole_70S_mean']} | 50S={q_summary['50S_mean']} | 30S={q_summary['30S_mean']} | "
              f"AHA={q_summary['AHA_HVO_2384_mean']} | 2xAMP={q_summary['AMP_both_mean']} | E-tRNA={q_summary['E_tRNA_mean']}", flush=True)

        # Own delivered model Q-score in the same raw unsharpened half-map average
        own_q = None
        if run in s2m.DELIVERED_MODELS and s2m.DELIVERED_MODELS[run].is_file():
            print(f"  Computing own-delivered-model Pintilie Q-scores ({s2m.DELIVERED_MODELS[run].name})...", flush=True)
            m_pts, m_ch, m_tags = load_heavy_atoms_with_roles(s2m.DELIVERED_MODELS[run], None)
            oq = compute_qscores(full, orig, apix, m_pts, m_pts)
            m_tags_arr = np.array(m_tags)
            is_m_amp = np.array([t.startswith("AMP_") for t in m_tags])
            # Identify own AHA chain from own_vs matching
            aha_own_c = next((c["mod_chain"] for c in own_vs.get(run, {}).get("per_chain", []) if c["role"] == "AHA_HVO_2384"), None)
            is_m_aha = (np.array(m_ch) == aha_own_c) if aha_own_c else np.zeros(len(m_pts), dtype=bool)
            own_q = {
                "n_heavy_atoms": int(len(m_pts)),
                "whole_70S_mean": round(float(oq.mean()), 4),
                "whole_70S_median": round(float(np.median(oq)), 4),
                "AHA_HVO_2384_mean": round(float(oq[is_m_aha].mean()), 4) if is_m_aha.any() else None,
                "AMP_both_mean": round(float(oq[is_m_amp].mean()), 4) if is_m_amp.any() else None,
            }
            print(f"  Own-model Q (raw unsharp): 70S={own_q['whole_70S_mean']} | AHA={own_q['AHA_HVO_2384_mean']} | 2xAMP={own_q['AMP_both_mean']}", flush=True)

        out_all[run] = {
            "run": run, "condition": cond, "oversight": overs, "replicate": rep, "job": job,
            "hand_verified_right_handed": bool(dens_orig > dens_zflip),
            "pose_12dm_to_map": {"R": R_fit.tolist(), "t": t_fit.tolist()},
            "fsc_whole_70S": fsc_whole,
            "fsc_AHA_AMP_pocket": fsc_pock,
            "fsc_30S_EtRNA": fsc_30s,
            "fixed_12dm_q": q_summary,
            "own_model_q": own_q,
        }

        meth_fsc = f"EXPT_1 Sec A uniform 12DM 5A+6A cosine mask; native grid {apix:.4f} A/px; phase rand beyond unmasked<0.8"
        src_s = f"{h1p.name} ; {h2p.name}"
        for reg, fd in [("whole_70S", fsc_whole), ("AHA_AMP_pocket", fsc_pock), ("30S_EtRNA", fsc_30s)]:
            for k in ("unmasked_0143", "masked_uncorr_0143", "corrected_0143_dip_rule", "corrected_05", "noise_fsc_at_corrected_0143"):
                score_rows.append([run, cond, overs, str(rep), "70S_AHA_EE", reg, job, f"fsc_{k}", f"{fd[k]:.4f}", meth_fsc, src_s])
        for k, val in q_summary.items():
            if isinstance(val, (int, float)):
                score_rows.append([run, cond, overs, str(rep), "70S_AHA_EE", "fixed_12DM", job, f"q_{k}", f"{val:.4f}",
                                   "Pintilie 2020 Q-score on raw (hA+hB)/2 native grid, fixed PDB 12DM", src_s])
        if own_q:
            for k in ("whole_70S_mean", "AHA_HVO_2384_mean", "AMP_both_mean"):
                if own_q.get(k) is not None:
                    score_rows.append([run, cond, overs, str(rep), "70S_AHA_EE", "own_model", job, f"own_q_{k}", f"{own_q[k]:.4f}",
                                       "Pintilie 2020 Q-score on raw (hA+hB)/2 native grid, delivered model", src_s])

    (OUT / "s1_flagship_fsc_q.json").write_text(json.dumps(out_all, indent=2))

    # Write scores_long.tsv (EXPT_1 aligned)
    sl_path = OUT / "scores_long.tsv"
    with sl_path.open("w") as f:
        f.write("run\tcondition\toversight\treplicate\tfamily\tregion\tmap_job\tmetric\tvalue\tmethod\tsource_file\n")
        for r in score_rows:
            f.write("\t".join(r) + "\n")

    # Summary Markdown
    pub = out_all.get("published")
    lines = [
        "# EXPT_HET1 Module 1 — Uniform Flagship `70S · AHA · E/E-tRNA` Map Quality vs Published `EMD-76336`",
        "",
        "All maps evaluated on their **native grid** (`(half_A + half_B)/2`, unsharpened) using **one shared `PDB 12DM` soft mask** (`5 Å` dilation + `6 Å` cosine edge, `EXPT_1` Section A noise-substitution + dip rule) and **exact Pintilie 2020 Q-scores**.",
        "",
        "## 1. Uniform Section A FSC (Å, lower is better) & Fixed-`12DM` Q-Score (higher is better)",
        "",
        "| Run | Job | Box / px | Whole 70S Sec A FSC (unmasked) ↓ | `AHA+2×AMP` Pocket FSC ↓ | `30S+E-tRNA` FSC ↓ | Fixed-`12DM` Q: 70S / 50S / 30S ↑ | **Fixed-`12DM` Q: `AHA` / `2×AMP` / `E-tRNA`** ↑ | **Own-Model Q (raw): 70S / `AHA` / `2×AMP`** ↑ |",
        "|---|---|---|---:|---:|---:|---|---|---|",
    ]
    for run, d in out_all.items():
        fw = d["fsc_whole_70S"]; fp = d["fsc_AHA_AMP_pocket"]; f3 = d["fsc_30S_EtRNA"]; q = d["fixed_12dm_q"]; oq = d.get("own_model_q")
        d_fsc = f" (`{fw['corrected_0143_dip_rule'] - pub['fsc_whole_70S']['corrected_0143_dip_rule']:+.3f}`)" if (pub and run != "published") else ""
        d_aha = f" (`{q['AHA_HVO_2384_mean'] - pub['fixed_12dm_q']['AHA_HVO_2384_mean']:+.4f}`)" if (pub and run != "published") else ""
        oq_s = f"{oq['whole_70S_mean']:.4f} / {oq['AHA_HVO_2384_mean']:.4f} / {oq['AMP_both_mean']:.4f}" if oq else "—"
        lines.append(
            f"| **{run}** | `{d['job']}` | `{fw['box']}³ / {fw['px_A']:.2f} Å` | "
            f"**{fw['corrected_0143_dip_rule']:.3f}**{d_fsc} ({fw['unmasked_0143']:.3f}) | "
            f"**{fp['corrected_0143_dip_rule']:.3f}** | {f3['corrected_0143_dip_rule']:.3f} | "
            f"{q['whole_70S_mean']:.4f} / {q['50S_mean']:.4f} / {q['30S_mean']:.4f} | "
            f"**{q['AHA_HVO_2384_mean']:.4f}**{d_aha} / **{q['AMP_both_mean']:.4f}** / {q['E_tRNA_mean']:.4f} | "
            f"{oq_s} |"
        )
    (OUT / "section1_flagship_fsc_q.md").write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()
