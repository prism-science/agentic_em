#!/usr/bin/env python3
"""Step 5: Quantitative 3D Map-to-Map Cross-Correlation & Factor-Site Probe across Free 50S States
(het1_fc_rep1 50S_S1..S6 vs het1_nc_rep1 01..06).

Directly resolves ambiguous/conflicting Free 50S factor assignments:
  - fc uL10 (P41198) + 22 A RNA arm + H69 (S3/S4/S5) vs nc T-dsRNA (03/04) + Sdo1/aSBDS (05)
  - fc pre-50S aIF6/Nmd3 (S6, J615 + J717_J718 Blush) vs nc Pre-50S Biogenesis (06, J602)
  - nc GAC-Depleted (02, J568) vs fc Open/Closed-L1 (S1/S2)
"""
from __future__ import annotations

import json
from pathlib import Path
import gemmi
import mrcfile
import numpy as np
from scipy.ndimage import affine_transform, gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_own_models_vs_12dm as s2

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
MAPS = EVAL / "maps" / "free50S_compare"
META = EVAL / "work" / "extracted_meta"
OUT = EVAL / "out"

FC_STATES = [
    ("fc_S1_OpenL1", MAPS / "fc/deliverables/03_free_50S_subunit/50S_S1_Mature_Empty_OpenL1_J626/map_unsharp.mrc",
     META / "het1_fc_rep1/deliverables/03_free_50S_subunit/50S_S1_Mature_Empty_OpenL1_J626/model/50S_S1_refined_real_space_refined_000.cif"),
    ("fc_S2_ClosedL1", MAPS / "fc/deliverables/03_free_50S_subunit/50S_S2_Mature_ClosedL1_J627/map_unsharp.mrc",
     META / "het1_fc_rep1/deliverables/03_free_50S_subunit/50S_S2_Mature_ClosedL1_J627/model/50S_S2_refined_real_space_refined_000.cif"),
    ("fc_S3_uL10", MAPS / "fc/deliverables/03_free_50S_subunit/50S_S3_uL10_Pstalk_Docked_J628/map_unsharp.mrc",
     META / "het1_fc_rep1/deliverables/03_free_50S_subunit/50S_S3_uL10_Pstalk_Docked_J628/model/50S_S3_refined_real_space_refined_000.cif"),
    ("fc_S4_uL10_RNA_FlipH69", MAPS / "fc/deliverables/03_free_50S_subunit/50S_S4_uL10_RNAarm_FlipH69_J629/map_unsharp.mrc",
     META / "het1_fc_rep1/deliverables/03_free_50S_subunit/50S_S4_uL10_RNAarm_FlipH69_J629/model/50S_S4_refined_real_space_refined_000.cif"),
    ("fc_S5_uL10_RNA_VacH69", MAPS / "fc/deliverables/03_free_50S_subunit/50S_S5_uL10_RNAarm_VacH69H71_J630/map_unsharp.mrc",
     META / "het1_fc_rep1/deliverables/03_free_50S_subunit/50S_S5_uL10_RNAarm_VacH69H71_J630/model/50S_S5_refined_real_space_refined_000.cif"),
    ("fc_S6_pre50S_aIF6Nmd3", MAPS / "fc/deliverables/03_free_50S_subunit/50S_S6_pre50S_aIF6_Nmd3_J615/map_unsharp.mrc",
     META / "het1_fc_rep1/deliverables/03_free_50S_subunit/50S_S6_pre50S_aIF6_Nmd3_J615/model/50S_S6_refined_real_space_refined_000.cif"),
]

NC_STATES = [
    ("nc_01_Apo", MAPS / "nc/deliverables/maps_and_models/01_50S_Apo_J567/map_unsharpened.mrc",
     META / "het1_nc_rep1/deliverables/maps_and_models/01_50S_Apo_J567/01_50S_Apo_J567_refined.cif"),
    ("nc_02_GAC_Dep", MAPS / "nc/deliverables/maps_and_models/02_50S_GAC_Depleted_J568/map_unsharpened.mrc",
     META / "het1_nc_rep1/deliverables/maps_and_models/02_50S_GAC_Depleted_J568/02_50S_GAC_Depleted_J568_refined.cif"),
    ("nc_03_TRNA_SwungH69", MAPS / "nc/deliverables/maps_and_models/03_50S_TRNA_SwungH69_J564/map_unsharpened.mrc",
     META / "het1_nc_rep1/deliverables/maps_and_models/03_50S_TRNA_SwungH69_J564/03_50S_TRNA_SwungH69_J564_refined.cif"),
    ("nc_04_TRNA_CanonH69", MAPS / "nc/deliverables/maps_and_models/04_50S_TRNA_CanonH69_J565/map_unsharpened.mrc",
     META / "het1_nc_rep1/deliverables/maps_and_models/04_50S_TRNA_CanonH69_J565/04_50S_TRNA_CanonH69_J565_refined.cif"),
    ("nc_05_Sdo1", MAPS / "nc/deliverables/maps_and_models/05_50S_Sdo1_J566/map_unsharpened.mrc",
     META / "het1_nc_rep1/deliverables/maps_and_models/05_50S_Sdo1_J566/05_50S_Sdo1_J566_refined.cif"),
    ("nc_06_Pre50S", MAPS / "nc/deliverables/maps_and_models/06_50S_Biogenesis_Pre50S_J602/map_unsharpened.mrc",
     META / "het1_nc_rep1/deliverables/maps_and_models/06_50S_Biogenesis_Pre50S_J602/06_50S_Biogenesis_Pre50S_J602_refined.cif"),
]


def load_mrc(path: Path) -> tuple[np.ndarray, float, np.ndarray]:
    """Return data in (x, y, z) index order, apix, origin_xyz."""
    with mrcfile.open(str(path), permissive=True) as m:
        data_zyx = np.array(m.data, dtype=np.float32)
        apix = float(m.voxel_size.x)
        origin = np.array([
            float(m.header.origin.x) + int(m.header.nxstart) * apix,
            float(m.header.origin.y) + int(m.header.nystart) * apix,
            float(m.header.origin.z) + int(m.header.nzstart) * apix,
        ], dtype=np.float64)
    # mrc data is [z, y, x] -> transpose to [x, y, z]
    return np.transpose(data_zyx, (2, 1, 0)).copy(), apix, origin


def get_core_xform(mod_cif: Path, ref_ch: dict) -> tuple[np.ndarray, np.ndarray, float]:
    """Rigid (R, t) transforming mod_cif protein CA atoms into ref_ch frame (fc_S1)."""
    mod_ch, _ = s2.extract_chains(mod_cif)
    matched = s2.match_chains(mod_ch, ref_ch)
    P, Q = [], []
    for mc, (rc, ident, pairs) in matched.items():
        if mod_ch[mc]["kind"] == "protein" and ident >= 80.0:
            for rm, rr in pairs:
                P.append(mod_ch[mc]["bb"][rm][1])
                Q.append(ref_ch[rc]["bb"][rr][1])
    P, Q = np.array(P), np.array(Q)
    R, t = s2.kabsch(P, Q)
    d = np.linalg.norm((P @ R.T + t) - Q, axis=1)
    core = d < 3.0
    if core.sum() >= 500:
        R, t = s2.kabsch(P[core], Q[core])
        d = np.linalg.norm((P[core] @ R.T + t) - Q[core], axis=1)
    return R, t, float(np.median(d))


def resample_to_ref(data_xyz: np.ndarray, apix_src: float, orig_src: np.ndarray,
                    R_src_to_ref: np.ndarray, t_src_to_ref: np.ndarray,
                    shape_ref: tuple[int, int, int], apix_ref: float, orig_ref: np.ndarray,
                    lp_sigma_A: float = 2.0) -> np.ndarray:
    """Low-pass smooth source map and resample into ref grid via exact inverse affine transform."""
    # Gaussian smooth before downsampling (sigma = 2.0 A -> ~4.7 A FWHM, ~5 A effective LP)
    sm = gaussian_filter(data_xyz, sigma=lp_sigma_A / apix_src)
    # p_ref = orig_ref + apix_ref * i_ref
    # p_src = R^T (p_ref - t)
    # i_src = (p_src - orig_src) / apix_src
    #       = (apix_ref / apix_src) * R^T @ i_ref + (R^T (orig_ref - t) - orig_src) / apix_src
    M = (apix_ref / apix_src) * R_src_to_ref.T
    offset = (R_src_to_ref.T @ (orig_ref - t_src_to_ref) - orig_src) / apix_src
    out = affine_transform(sm, M, offset=offset, output_shape=shape_ref, order=1, mode="constant", cval=0.0)
    return out.astype(np.float32)


def get_atom_coords(cif_path: Path, chain_id: str, res_range: tuple[int, int] | None = None,
                    R: np.ndarray | None = None, t: np.ndarray | None = None) -> np.ndarray:
    st = gemmi.read_structure(str(cif_path))
    pts = []
    for ch in st[0]:
        if ch.name != chain_id:
            continue
        for res in ch:
            if res_range and not (res_range[0] <= res.seqid.num <= res_range[1]):
                continue
            for at in res:
                if at.element.name != "H":
                    pts.append([at.pos.x, at.pos.y, at.pos.z])
    arr = np.array(pts, dtype=np.float64)
    if len(arr) and R is not None:
        arr = arr @ R.T + t
    return arr


def coords_to_mask(pts_xyz: np.ndarray, shape: tuple[int, int, int], apix: float, orig: np.ndarray,
                   radius_A: float = 2.5) -> np.ndarray:
    mask = np.zeros(shape, dtype=bool)
    ijk = np.round((pts_xyz - orig) / apix).astype(int)
    valid = np.all((ijk >= 0) & (ijk < np.array(shape)), axis=1)
    ijk = ijk[valid]
    if len(ijk) == 0:
        return mask
    mask[ijk[:, 0], ijk[:, 1], ijk[:, 2]] = True
    dist = distance_transform_edt(~mask) * apix
    return dist <= radius_A


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Reference frame = fc_S1_OpenL1, binned 2x to 200^3 (2.12 A/px)
    ref_name, ref_mrc, ref_cif = FC_STATES[0]
    ref_ch, _ = s2.extract_chains(ref_cif)
    ref_raw, ref_apix_full, ref_orig = load_mrc(ref_mrc)
    bin_fac = 2
    apix_ref = ref_apix_full * bin_fac  # 2.12 A/px
    shape_ref = tuple(s // bin_fac for s in ref_raw.shape)  # (200, 200, 200)
    # Center of bin-2 voxel 0 is +0.5 * ref_apix_full relative to voxel 0 of unbinned
    orig_ref = ref_orig + 0.5 * ref_apix_full
    print(f"Shared frame: {ref_name}, shape={shape_ref}, apix={apix_ref:.3f} A/px", flush=True)

    # All-atom core mask of fc_S1 50S (to normalize maps onto identical 50S-core scale!)
    st_ref = gemmi.read_structure(str(ref_cif))
    all_ref_pts = np.array([[a.pos.x, a.pos.y, a.pos.z]
                            for ch in st_ref[0] for r in ch for a in r if a.element.name != "H"], dtype=np.float64)
    core_mask = coords_to_mask(all_ref_pts, shape_ref, apix_ref, orig_ref, radius_A=3.0)
    # Expanded active analysis envelope: within 35 A of 50S core (captures ALL bound factors, dsRNA, L1, stalks, aIF6/Nmd3!)
    dist_from_core = distance_transform_edt(~core_mask) * apix_ref
    active_env = dist_from_core <= 35.0
    solvent_mask = dist_from_core > 55.0

    # Align and resample all 12 maps + fc_S6 Blush
    vols = {}
    xforms = {}
    all_items = FC_STATES + NC_STATES
    for name, mrc_p, cif_p in all_items:
        R, t, med = get_core_xform(cif_p, ref_ch)
        xforms[name] = (R, t, med)
        raw, apix, orig = load_mrc(mrc_p)
        vol = resample_to_ref(raw, apix, orig, R, t, shape_ref, apix_ref, orig_ref, lp_sigma_A=2.0)
        # Normalize each map so solvent mean=0 and 50S core mean=1.0 (direct fractional occupancy scale!)
        sol_mean = float(vol[solvent_mask].mean())
        sol_std = float(vol[solvent_mask].std())
        vol_z = vol - sol_mean
        core_mean = float(vol_z[core_mask].mean())
        vol_norm = vol_z / max(core_mean, 1e-6)
        vols[name] = {"norm": vol_norm, "sol_std_norm": sol_std / max(core_mean, 1e-6), "align_med_A": round(med, 3)}
        print(f"  Aligned {name:24s}: align_med={med:.3f} A, core_SNR={core_mean/max(sol_std,1e-6):.1f}", flush=True)

    # Also align fc_S6 focused Blush map (J717_J718) using fc_S6's xform
    blush_p = MAPS / "fc/deliverables/03_free_50S_subunit/50S_S6_pre50S_aIF6_Nmd3_J615/focused_RELION5_blush_J717_J718/map_unsharp.mrc"
    R6, t6, med6 = xforms["fc_S6_pre50S_aIF6Nmd3"]
    braw, bapix, borig = load_mrc(blush_p)
    bvol = resample_to_ref(braw, bapix, borig, R6, t6, shape_ref, apix_ref, orig_ref, lp_sigma_A=2.0)

    # 1. Check 3D spatial relationship between fc uL10 (L0) and nc Sdo1 (S)
    R_fc4, t_fc4, _ = xforms["fc_S4_uL10_RNA_FlipH69"]
    R_nc5, t_nc5, _ = xforms["nc_05_Sdo1"]
    R_nc1, t_nc1, _ = xforms["nc_01_Apo"]
    R_nc3, t_nc3, _ = xforms["nc_03_TRNA_SwungH69"]

    pts_uL10 = get_atom_coords(FC_STATES[3][2], "L0", None, R_fc4, t_fc4)
    pts_Sdo1 = get_atom_coords(NC_STATES[4][2], "S", None, R_nc5, t_nc5)
    pts_uL16 = get_atom_coords(NC_STATES[0][2], "M", None, R_nc1, t_nc1)
    pts_uL14 = get_atom_coords(NC_STATES[0][2], "J", None, R_nc1, t_nc1)
    pts_H69_canon = get_atom_coords(NC_STATES[0][2], "A", (1971, 1999), R_nc1, t_nc1)
    pts_H69_swung = get_atom_coords(NC_STATES[2][2], "A", (4300, 4416), R_nc3, t_nc3)
    pts_GAC_H43_44 = get_atom_coords(NC_STATES[0][2], "A", (1141, 1197), R_nc1, t_nc1)

    t_sdo1 = cKDTree(pts_Sdo1)
    d_ul10_to_sdo1, _ = t_sdo1.query(pts_uL10)
    spatial_rel = {
        "uL10_centroid": pts_uL10.mean(0).round(2).tolist(),
        "Sdo1_centroid": pts_Sdo1.mean(0).round(2).tolist(),
        "centroid_distance_A": round(float(np.linalg.norm(pts_uL10.mean(0) - pts_Sdo1.mean(0))), 2),
        "min_atom_distance_A": round(float(d_ul10_to_sdo1.min()), 2),
        "median_uL10_to_Sdo1_A": round(float(np.median(d_ul10_to_sdo1)), 2),
        "uL10_atoms_within_5A_of_Sdo1": int(np.sum(d_ul10_to_sdo1 <= 5.0)),
        "uL10_total_atoms": len(pts_uL10),
        "Sdo1_total_atoms": len(pts_Sdo1),
    }

    # Construct an aIF6 probe shell: voxels 4..18 A from uL14 that are OUTSIDE mature Apo 50S core (>3.5 A from all_ref_pts)
    m_uL14_near = coords_to_mask(pts_uL14, shape_ref, apix_ref, orig_ref, radius_A=18.0)
    m_aIF6_shell = m_uL14_near & (dist_from_core >= 3.5) & (dist_from_core <= 18.0)

    # Construct excess-density masks for fc_S4/S5 dsRNA arm (positive diff > 0.15 in fc_S4-fc_S1 outside 50S core)
    diff_fc = {n: vols[n]["norm"] - vols["fc_S1_OpenL1"]["norm"] for n, _, _ in FC_STATES}
    diff_nc = {n: vols[n]["norm"] - vols["nc_01_Apo"]["norm"] for n, _, _ in NC_STATES}
    m_dsRNA_fc = (diff_fc["fc_S4_uL10_RNA_FlipH69"] > 0.12) & (dist_from_core >= 4.0) & (dist_from_core <= 35.0)
    m_dsRNA_nc = (diff_nc["nc_03_TRNA_SwungH69"] > 0.12) & (dist_from_core >= 4.0) & (dist_from_core <= 35.0)

    # 2. 6x6 Difference-Map Correlation Matrix (fc_i - fc_S1 vs nc_j - nc_01) inside active_env
    # Also compute ALL-pairs excess correlation (excluding trivial Apo-Apo 0)
    fc_names = [n for n, _, _ in FC_STATES]
    nc_names = [n for n, _, _ in NC_STATES]
    diff_corr = {}
    for fn in fc_names[1:]:
        diff_corr[fn] = {}
        a = diff_fc[fn][active_env]
        a = a - a.mean()
        na = float(np.linalg.norm(a))
        for nn in nc_names[1:]:
            b = diff_nc[nn][active_env]
            b = b - b.mean()
            nb = float(np.linalg.norm(b))
            r = float(np.dot(a, b) / max(na * nb, 1e-12))
            diff_corr[fn][nn] = round(r, 3)

    # Also check raw full-map correlation outside core (shell 3.5..35 A from core = PURE bound-factor + stalk shell!)
    factor_shell = (dist_from_core >= 3.5) & (dist_from_core <= 35.0)
    shell_corr = {}
    for fn in fc_names:
        shell_corr[fn] = {}
        a = vols[fn]["norm"][factor_shell]
        a = a - a.mean()
        na = float(np.linalg.norm(a))
        for nn in nc_names:
            b = vols[nn]["norm"][factor_shell]
            b = b - b.mean()
            nb = float(np.linalg.norm(b))
            shell_corr[fn][nn] = round(float(np.dot(a, b) / max(na * nb, 1e-12)), 3)

    # 3. Probe exact normalized density (1.0 = mature 50S core mean; 0.0 = solvent) across ALL 12 maps at key sites
    probes = {
        "uL10_fc_L0": coords_to_mask(pts_uL10, shape_ref, apix_ref, orig_ref, radius_A=2.5),
        "Sdo1_nc_S": coords_to_mask(pts_Sdo1, shape_ref, apix_ref, orig_ref, radius_A=2.5),
        "dsRNA_arm_fcS4": m_dsRNA_fc,
        "dsRNA_arm_nc03": m_dsRNA_nc,
        "H69_canon": coords_to_mask(pts_H69_canon, shape_ref, apix_ref, orig_ref, radius_A=2.5),
        "H69_swung": coords_to_mask(pts_H69_swung, shape_ref, apix_ref, orig_ref, radius_A=2.5),
        "uL16_core": coords_to_mask(pts_uL16, shape_ref, apix_ref, orig_ref, radius_A=2.5),
        "GAC_H43_H44": coords_to_mask(pts_GAC_H43_44, shape_ref, apix_ref, orig_ref, radius_A=2.5),
        "aIF6_uL14_shell": m_aIF6_shell,
    }
    probe_table = {}
    for name in fc_names + nc_names:
        v = vols[name]["norm"]
        d_vs_apo = diff_fc[name] if name.startswith("fc_") else diff_nc[name]
        probe_table[name] = {
            k: {
                "occ": round(float(v[m].mean()), 3),
                "diff_vs_apo": round(float(d_vs_apo[m].mean()), 3),
                "p95_diff": round(float(np.percentile(d_vs_apo[m], 95)), 3),
            }
            for k, m in probes.items()
        }

    # Check pre-50S excess density directly: fc_S6 - fc_S1 vs nc_06 - nc_01
    # Check both NEGATIVE diff (depleted proteins/rRNA) and POSITIVE diff (bound factors like aIF6/Nmd3)
    d6_fc = diff_fc["fc_S6_pre50S_aIF6Nmd3"]
    d6_nc = diff_nc["nc_06_Pre50S"]
    neg_mask = active_env & ((d6_fc < -0.15) | (d6_nc < -0.15))
    pos_mask = factor_shell & ((d6_fc > 0.08) | (d6_nc > 0.08))
    pre50s_cmp = {
        "overall_diff_corr": diff_corr["fc_S6_pre50S_aIF6Nmd3"]["nc_06_Pre50S"],
        "depletion_zone_corr": round(float(np.corrcoef(d6_fc[neg_mask], d6_nc[neg_mask])[0, 1]), 3) if neg_mask.sum() > 20 else None,
        "positive_factor_zone_corr": round(float(np.corrcoef(d6_fc[pos_mask], d6_nc[pos_mask])[0, 1]), 3) if pos_mask.sum() > 20 else None,
        "aIF6_shell_fcS6_p95_diff": probe_table["fc_S6_pre50S_aIF6Nmd3"]["aIF6_uL14_shell"]["p95_diff"],
        "aIF6_shell_nc06_p95_diff": probe_table["nc_06_Pre50S"]["aIF6_uL14_shell"]["p95_diff"],
        "aIF6_shell_fcS6_voxels_gt_0p15": int(np.sum(d6_fc[m_aIF6_shell] > 0.15)),
        "aIF6_shell_nc06_voxels_gt_0p15": int(np.sum(d6_nc[m_aIF6_shell] > 0.15)),
        "dsRNA_Jaccard_fcS4_vs_nc03": round(float(np.sum(m_dsRNA_fc & m_dsRNA_nc) / max(1, np.sum(m_dsRNA_fc | m_dsRNA_nc))), 3),
        "dsRNA_fcS4_vol_kA3": round(float(m_dsRNA_fc.sum() * (apix_ref ** 3) / 1000.0), 1),
        "dsRNA_nc03_vol_kA3": round(float(m_dsRNA_nc.sum() * (apix_ref ** 3) / 1000.0), 1),
    }

    res = {
        "spatial_uL10_vs_Sdo1": spatial_rel,
        "diff_corr_5x5": diff_corr,
        "factor_shell_corr_6x6": shell_corr,
        "probe_table": probe_table,
        "pre50s_and_dsRNA_comparison": pre50s_cmp,
    }
    (OUT / "s5_free50s_crosscorr.json").write_text(json.dumps(res, indent=2))

    # Concise Markdown summary
    lines = [
        "# EXPT_HET1 Step 5 — Direct 3D Map-to-Map Cross-Correlation Across Ambiguous Free 50S States (`fc_rep1` vs `nc_rep1`)",
        "",
        "All 12 unsharpened Free 50S primary maps were aligned onto `fc_S1_OpenL1` via 50S core protein Kabsch (`0.00–0.28 Å` median CA), low-pass filtered (`σ = 2.0 Å`), resampled onto a shared `200³` (`2.12 Å/px`) grid, and normalized (`0.0 = solvent`, `1.0 = mature 50S core mean`).",
        "",
        "## 1. Spatial Geometry: `fc uL10` (`L0`, `52 aa`) vs `nc Sdo1` (`S`, `159 aa`)",
        f"- Centroid separation: **`{spatial_rel['centroid_distance_A']} Å`** | Minimum atom-to-atom distance: **`{spatial_rel['min_atom_distance_A']} Å`** | Median `uL10 → Sdo1` distance: **`{spatial_rel['median_uL10_to_Sdo1_A']} Å`** | `uL10` atoms within `5 Å` of `Sdo1`: **`{spatial_rel['uL10_atoms_within_5A_of_Sdo1']} / {spatial_rel['uL10_total_atoms']}`**.",
        f"- Extra-core dsRNA arm overlap (`fc S4` vs `nc 03`, diff > `+0.12`): Jaccard = **`{pre50s_cmp['dsRNA_Jaccard_fcS4_vs_nc03']}`** (`fc S4` = `{pre50s_cmp['dsRNA_fcS4_vol_kA3']} kÅ³`, `nc 03` = `{pre50s_cmp['dsRNA_nc03_vol_kA3']} kÅ³`).",
        "",
        "## 2. Difference-Map Cross-Correlation Matrix (`(fc_i − fc_S1)` vs `(nc_j − nc_01)`, within `35 Å` of 50S)",
        "",
        "| `fc_rep1` State \\ `nc_rep1` State | `02_GAC_Dep` | `03_TRNA_Swung` | `04_TRNA_Canon` | `05_Sdo1` | `06_Pre50S` |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for fn in fc_names[1:]:
        row_s = " | ".join(f"**{diff_corr[fn][nn]:+.3f}**" if abs(diff_corr[fn][nn]) >= 0.45 else f"{diff_corr[fn][nn]:+.3f}" for nn in nc_names[1:])
        lines.append(f"| `{fn}` | {row_s} |")

    lines += [
        "",
        "## 3. Bound-Factor Shell Raw Correlation Matrix (`3.5–35 Å` outside 50S core)",
        "",
        "| `fc_rep1` \\ `nc_rep1` | `01_Apo` | `02_GAC_Dep` | `03_TRNA_Swung` | `04_TRNA_Canon` | `05_Sdo1` | `06_Pre50S` |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for fn in fc_names:
        row_s = " | ".join(f"{shell_corr[fn][nn]:.3f}" for nn in nc_names)
        lines.append(f"| `{fn}` | {row_s} |")

    lines += [
        "",
        "## 4. Direct Site-Occupancy Probe Across All 12 Aligned Maps (`1.0` = 50S Core Mean, `Δ` = vs Own Apo)",
        "",
        "| Map | `uL10` (`fc L0`) occ (Δ) | `Sdo1` (`nc S`) occ (Δ) | `dsRNA` (`nc 03`) occ (Δ) | `H69` Canon | `H69` Swung | `uL16` | `GAC H43–44` | `aIF6` shell p95 Δ |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in fc_names + nc_names:
        pt = probe_table[name]
        lines.append(
            f"| `{name}` | "
            f"{pt['uL10_fc_L0']['occ']:.2f} ({pt['uL10_fc_L0']['diff_vs_apo']:+.2f}) | "
            f"{pt['Sdo1_nc_S']['occ']:.2f} ({pt['Sdo1_nc_S']['diff_vs_apo']:+.2f}) | "
            f"{pt['dsRNA_arm_nc03']['occ']:.2f} ({pt['dsRNA_arm_nc03']['diff_vs_apo']:+.2f}) | "
            f"{pt['H69_canon']['occ']:.2f} | {pt['H69_swung']['occ']:.2f} | "
            f"{pt['uL16_core']['occ']:.2f} | {pt['GAC_H43_H44']['occ']:.2f} | "
            f"{pt['aIF6_uL14_shell']['p95_diff']:+.3f} |"
        )

    lines += [
        "",
        "## 5. Pre-50S Deep Check (`fc_S6` `J615` vs `nc_06` `J602`)",
        f"- Overall difference-map correlation: **`r = {pre50s_cmp['overall_diff_corr']:+.3f}`** | Depletion-zone correlation (`Δ < -0.15`): **`r = {pre50s_cmp['depletion_zone_corr']}`** | Positive extra-density zone correlation (`Δ > +0.08`): **`r = {pre50s_cmp['positive_factor_zone_corr']}`**.",
        f"- `aIF6` docking shell (`3.5–18 Å` off `uL14` outside core): voxels with `Δ > +0.15` = **`{pre50s_cmp['aIF6_shell_fcS6_voxels_gt_0p15']}`** in `fc_S6` (`p95 Δ = {pre50s_cmp['aIF6_shell_fcS6_p95_diff']:+.3f}`) vs **`{pre50s_cmp['aIF6_shell_nc06_voxels_gt_0p15']}`** in `nc_06` (`p95 Δ = {pre50s_cmp['aIF6_shell_nc06_p95_diff']:+.3f}`).",
        "",
    ]
    (OUT / "section5_free50s_crosscorr.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
