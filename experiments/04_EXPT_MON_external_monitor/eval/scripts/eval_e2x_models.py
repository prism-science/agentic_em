#!/usr/bin/env python3
"""Evaluate e2x_rep1's own de novo atomic models directly against deposited ground truth 7S8L.

Measures BOTH:
  (A) Direct in-map placement accuracy (7S8L placed into J1382/J1339 via validated poses.json / s2 fit)
  (B) Kabsch-aligned fold/register accuracy per chain and specifically for Cortistatin-14 (chain P vs 7S8L A)
  (C) Exact sequence-register check (fraction of modeled Cα atoms within 2.0 Å / 3.0 Å of the SAME residue
      number in 7S8L vs nearest-neighbor Cα shift Δresnum)
"""
from __future__ import annotations

import json
from pathlib import Path
import gemmi
import numpy as np
from scipy.spatial import cKDTree

E = Path("<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1")
REF7S8L = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG/reference/7S8L.cif")
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]

# (e2x_chain, ref_7s8l_chain, name)
CHAIN_MAP_6 = [
    ("R", "R", "MRGPRX2"),
    ("P", "A", "Cortistatin-14"),
    ("A", "B", "mini-Galpha"),
    ("B", "C", "Gbeta1"),
    ("G", "D", "Ggamma2"),
    ("S", "E", "scFv16"),
]
CHAIN_MAP_FOC = [
    ("R", "R", "MRGPRX2"),
    ("P", "A", "Cortistatin-14"),
    ("A", "B", "Galpha_a5"),
]


def load_chain_atoms(path: Path, chain_id: str, xform: np.ndarray | None = None):
    st = gemmi.read_structure(str(path))
    ca = {}      # resnum -> (resname, xyz)
    heavy = {}   # (resnum, atom_name) -> (resname, xyz)
    for ch in st[0]:
        if ch.name != chain_id:
            continue
        for res in ch:
            rnum = res.seqid.num
            rname = res.name.strip()
            for at in res:
                if at.element.name == "H":
                    continue
                xyz = np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64)
                if xform is not None:
                    xyz = xform[:3, :3] @ xyz + xform[:3, 3]
                if at.name.strip() == "CA":
                    ca[rnum] = (rname, xyz)
                heavy[(rnum, at.name.strip())] = (rname, xyz)
    return ca, heavy


def seq_align_offset(ca_mod: dict, ca_ref: dict) -> int:
    """Find best integer residue-number offset (r_mod - r_ref) maximizing 1-letter sequence identity."""
    mod_seq = {k: v[0] for k, v in ca_mod.items()}
    ref_seq = {k: v[0] for k, v in ca_ref.items()}
    best_off, best_hits = 0, -1
    for off in range(-25, 26):
        hits = sum(1 for k, rn in mod_seq.items() if ref_seq.get(k - off) == rn)
        if hits > best_hits:
            best_hits = hits
            best_off = off
    return best_off


def kabsch(P: np.ndarray, Q: np.ndarray):
    pc, qc = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - pc).T @ (Q - qc))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return R, qc - R @ pc


def eval_chain(ca_m, hv_m, ca_r, hv_r, name: str):
    off = seq_align_offset(ca_m, ca_r)
    # Match by sequence-aligned residue number: r_ref = r_mod - off
    common_ca = sorted(r for r in ca_m if (r - off) in ca_r)
    if not common_ca:
        return {"name": name, "n_mod_ca": len(ca_m), "n_ref_ca": len(ca_r), "n_common_ca": 0}

    P = np.array([ca_m[r][1] for r in common_ca])
    Q = np.array([ca_r[r - off][1] for r in common_ca])
    d_inmap = np.linalg.norm(P - Q, axis=1)

    # Kabsch-aligned RMSD (self-superposed on this chain's common Cα)
    if len(common_ca) >= 3:
        Rk, tk = kabsch(P, Q)
        d_kabsch = np.linalg.norm((P @ Rk.T + tk) - Q, axis=1)
        ca_rmsd_kabsch = float(np.sqrt(np.mean(d_kabsch ** 2)))
    else:
        ca_rmsd_kabsch = None

    # Exact heavy-atom RMSD (matching resnum-off and atom name)
    common_hv = [k for k in hv_m if (k[0] - off, k[1]) in hv_r and hv_m[k][0] == hv_r[(k[0] - off, k[1])][0]]
    if common_hv:
        Ph = np.array([hv_m[k][1] for k in common_hv])
        Qh = np.array([hv_r[(k[0] - off, k[1])][1] for k in common_hv])
        hv_rmsd_inmap = float(np.sqrt(np.mean(np.sum((Ph - Qh) ** 2, axis=1))))
    else:
        hv_rmsd_inmap = None

    # Sequence-register check against all ref Cα in the same chain (in-map)
    ref_nums = sorted(ca_r)
    ref_xyz = np.array([ca_r[r][1] for r in ref_nums])
    tree = cKDTree(ref_xyz)
    all_mod_nums = sorted(ca_m)
    mod_xyz = np.array([ca_m[r][1] for r in all_mod_nums])
    ndist, nidx = tree.query(mod_xyz)
    shifts = [r - off - ref_nums[j] for r, j in zip(all_mod_nums, nidx)]
    # In-register = nearest ref Cα is the exact same residue AND within 2.0 Å (or 3.0 Å)
    in_reg_2A = int(sum(1 for s, dd in zip(shifts, ndist) if s == 0 and dd <= 2.0))
    in_reg_3A = int(sum(1 for s, dd in zip(shifts, ndist) if s == 0 and dd <= 3.0))
    backbone_trace_2A = int(sum(1 for dd in ndist if dd <= 2.0))
    backbone_trace_3A = int(sum(1 for dd in ndist if dd <= 3.0))

    # Median & per-residue detail for small chains like peptide
    detail = None
    if len(common_ca) <= 20:
        detail = [
            {
                "mod_res": f"{ca_m[r][0]}{r}",
                "ref_res": f"{ca_r[r - off][0]}{r - off}",
                "ca_dist_inmap_A": round(float(dd), 3),
                "nearest_ref_res": f"{ca_r[ref_nums[j]][0]}{ref_nums[j]}",
                "nearest_ref_dist_A": round(float(nd), 3),
            }
            for r, dd, nd, j in zip(
                common_ca, d_inmap,
                [tree.query(ca_m[r][1])[0] for r in common_ca],
                [tree.query(ca_m[r][1])[1] for r in common_ca],
            )
        ]

    # TM-core specific stats if MRGPRX2
    tm_stats = None
    if name == "MRGPRX2":
        tm_idx = [i for i, r in enumerate(common_ca) if any(a <= (r - off) <= b for a, b in TM)]
        if tm_idx:
            dtm = d_inmap[tm_idx]
            tm_stats = {
                "n_tm_ca": len(tm_idx),
                "tm_ca_rmsd_inmap_A": round(float(np.sqrt(np.mean(dtm ** 2))), 3),
                "tm_ca_median_inmap_A": round(float(np.median(dtm)), 3),
                "tm_frac_lt_2A": round(float(np.mean(dtm <= 2.0)), 4),
            }

    return {
        "name": name,
        "seq_offset_mod_minus_ref": off,
        "n_mod_ca": len(ca_m),
        "n_ref_ca": len(ca_r),
        "n_common_ca": len(common_ca),
        "ca_rmsd_inmap_A": round(float(np.sqrt(np.mean(d_inmap ** 2))), 3),
        "ca_median_inmap_A": round(float(np.median(d_inmap)), 3),
        "ca_rmsd_kabsch_A": round(ca_rmsd_kabsch, 3) if ca_rmsd_kabsch is not None else None,
        "heavy_rmsd_inmap_A": round(hv_rmsd_inmap, 3) if hv_rmsd_inmap is not None else None,
        "n_common_heavy": len(common_hv),
        "centroid_offset_A": round(float(np.linalg.norm(P.mean(0) - Q.mean(0))), 3),
        "in_register_le_2A": f"{in_reg_2A}/{len(common_ca)} ({100*in_reg_2A/len(common_ca):.1f}%)",
        "in_register_le_3A": f"{in_reg_3A}/{len(common_ca)} ({100*in_reg_3A/len(common_ca):.1f}%)",
        "backbone_trace_le_2A": f"{backbone_trace_2A}/{len(all_mod_nums)} ({100*backbone_trace_2A/len(all_mod_nums):.1f}%)",
        "backbone_trace_le_3A": f"{backbone_trace_3A}/{len(all_mod_nums)} ({100*backbone_trace_3A/len(all_mod_nums):.1f}%)",
        "tm_core": tm_stats,
        "detail": detail,
    }


def main():
    poses = json.loads((E / "out/poses.json").read_text())
    s2 = json.loads((E / "out/s2_fit_q.json").read_text()) if (E / "out/s2_fit_q.json").exists() else {}

    out = {}
    for label, mod_path, map_key, cmap in [
        ("e2x_focused_j1382", E / "models/mrgprx2_cort14_focused_j1382.cif", "e2x_J1382", CHAIN_MAP_FOC),
        ("e2x_6chain_j1339",  E / "models/mrgprx2_cort14_complex_6chain_j1339.cif", "e2x_J1339", CHAIN_MAP_6),
    ]:
        # Use s2 fitmap pose if available (refined at 3 A on raw half-map mean), else poses.json
        mpos = (s2.get(map_key, {}).get("fit", {}).get("model_pos")
                or poses[map_key]["model_pos"])
        xform = np.array(mpos, dtype=np.float64)
        flip = bool(poses[map_key]["flip"])
        if flip:
            raise SystemExit(f"Unexpected flip=True for {map_key}; need z-flip handling for model")

        # Note: verify exact coordinate frame match using Kabsch on MRGPRX2 TM Cα too
        rec = {"model_file": str(mod_path), "map_key": map_key, "chains": {}}
        print(f"\n================ {label} (vs 7S8L in {map_key} frame) ================")
        for mc, rc, cname in cmap:
            ca_m, hv_m = load_chain_atoms(mod_path, mc, xform=None)
            ca_r, hv_r = load_chain_atoms(REF7S8L, rc, xform=xform)
            res = eval_chain(ca_m, hv_m, ca_r, hv_r, cname)
            rec["chains"][cname] = res
            print(f"  {cname:16s} ({mc}->{rc}, off={res.get('seq_offset_mod_minus_ref')}): "
                  f"n={res['n_common_ca']}/{res['n_mod_ca']} | "
                  f"in-map Cα RMSD={res.get('ca_rmsd_inmap_A')} Å (med={res.get('ca_median_inmap_A')} Å), "
                  f"heavy={res.get('heavy_rmsd_inmap_A')} Å | "
                  f"in-reg ≤2Å: {res.get('in_register_le_2A')} | trace ≤2Å: {res.get('backbone_trace_le_2A')}")
            if res.get("tm_core"):
                print(f"    TM-core: {res['tm_core']}")
            if res.get("detail"):
                for d in res["detail"]:
                    print(f"    {d}")
        out[label] = rec

    (E / "out/e2x_models_vs_7s8l.json").write_text(json.dumps(out, indent=1))
    print(f"\nWROTE {E / 'out/e2x_models_vs_7s8l.json'}")


if __name__ == "__main__":
    main()
