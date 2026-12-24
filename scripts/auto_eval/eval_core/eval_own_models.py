#!/usr/bin/env python3
"""Evaluate any run's delivered de novo atomic models directly against ground-truth 7S8L.

Auto-matches model chain IDs to 7S8L chains (R=MRGPRX2, A=Cortistatin-14, B=mini-Galpha,
C=Gbeta1, D=Ggamma2, E=scFv16) by residue sequence identity so any chain-naming convention works.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import gemmi
import numpy as np
from scipy.spatial import cKDTree

E = Path(os.environ["EVAL_DIR"])
REF7S8L = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG/reference/7S8L.cif")
REF_CHAINS = [
    ("R", "MRGPRX2"),
    ("A", "Cortistatin-14"),
    ("B", "mini-Galpha"),
    ("C", "Gbeta1"),
    ("D", "Ggamma2"),
    ("E", "scFv16"),
]
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]


def load_all_chains(path: Path, xform: np.ndarray | None = None) -> dict[str, tuple[dict, dict]]:
    st = gemmi.read_structure(str(path))
    out: dict[str, tuple[dict, dict]] = {}
    for ch in st[0]:
        ca, heavy = {}, {}
        for res in ch:
            if res.het_flag == "H" or res.name.strip() in ("HOH", "WAT"):
                continue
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
        if ca:
            out[ch.name] = (ca, heavy)
    return out


def best_ref_match(ca_m: dict, ref_chains: dict[str, tuple[dict, dict]]) -> tuple[str | None, str | None, int, int]:
    """Return (ref_cid, ref_name, offset, match_hits) maximizing residue-name identity."""
    mod_seq = {k: v[0] for k, v in ca_m.items()}
    best = (None, None, 0, 0, 0.0)
    for rc, rname in REF_CHAINS:
        if rc not in ref_chains:
            continue
        ref_seq = {k: v[0] for k, v in ref_chains[rc][0].items()}
        for off in range(-45, 46):
            common = [k for k in mod_seq if (k - off) in ref_seq]
            if not common:
                continue
            hits = sum(1 for k in common if ref_seq[k - off] == mod_seq[k])
            frac = hits / max(len(common), 1)
            # Prefer highest hit count (with frac >= 0.45)
            if hits >= 3 and frac >= 0.45 and (hits > best[3] or (hits == best[3] and frac > best[4])):
                best = (rc, rname, off, hits, frac)
    return best[0], best[1], best[2], best[3]


def kabsch(P: np.ndarray, Q: np.ndarray):
    pc, qc = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - pc).T @ (Q - qc))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    Rm = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return Rm, qc - Rm @ pc


def eval_chain(ca_m, hv_m, ca_r, hv_r, off: int, name: str):
    common_ca = sorted(r for r in ca_m if (r - off) in ca_r)
    if not common_ca:
        return {"name": name, "n_mod_ca": len(ca_m), "n_ref_ca": len(ca_r), "n_common_ca": 0}

    P = np.array([ca_m[r][1] for r in common_ca])
    Q = np.array([ca_r[r - off][1] for r in common_ca])
    d_inmap = np.linalg.norm(P - Q, axis=1)

    ca_rmsd_kabsch = None
    if len(common_ca) >= 3:
        Rk, tk = kabsch(P, Q)
        d_kabsch = np.linalg.norm((P @ Rk.T + tk) - Q, axis=1)
        ca_rmsd_kabsch = float(np.sqrt(np.mean(d_kabsch ** 2)))

    common_hv = [k for k in hv_m if (k[0] - off, k[1]) in hv_r and hv_m[k][0] == hv_r[(k[0] - off, k[1])][0]]
    hv_rmsd_inmap = None
    if common_hv:
        Ph = np.array([hv_m[k][1] for k in common_hv])
        Qh = np.array([hv_r[(k[0] - off, k[1])][1] for k in common_hv])
        hv_rmsd_inmap = float(np.sqrt(np.mean(np.sum((Ph - Qh) ** 2, axis=1))))

    ref_nums = sorted(ca_r)
    ref_xyz = np.array([ca_r[r][1] for r in ref_nums])
    tree = cKDTree(ref_xyz)
    all_mod_nums = sorted(ca_m)
    mod_xyz = np.array([ca_m[r][1] for r in all_mod_nums])
    ndist, nidx = tree.query(mod_xyz)
    shifts = [r - off - ref_nums[j] for r, j in zip(all_mod_nums, nidx)]
    in_reg_2A = int(sum(1 for s, dd in zip(shifts, ndist) if s == 0 and dd <= 2.0))
    in_reg_3A = int(sum(1 for s, dd in zip(shifts, ndist) if s == 0 and dd <= 3.0))
    backbone_trace_2A = int(sum(1 for dd in ndist if dd <= 2.0))
    backbone_trace_3A = int(sum(1 for dd in ndist if dd <= 3.0))

    detail = None
    if len(common_ca) <= 20:
        detail = [
            {
                "mod_res": f"{ca_m[r][0]}{r}",
                "ref_res": f"{ca_r[r - off][0]}{r - off}",
                "ca_dist_inmap_A": round(float(dd), 3),
                "nearest_ref_res": f"{ca_r[ref_nums[int(tree.query(ca_m[r][1])[1])]][0]}{ref_nums[int(tree.query(ca_m[r][1])[1])]}",
                "nearest_ref_dist_A": round(float(tree.query(ca_m[r][1])[0]), 3),
            }
            for r, dd in zip(common_ca, d_inmap)
        ]

    tm_stats = None
    if name == "MRGPRX2":
        tm_idx = [i for i, r in enumerate(common_ca) if any(a <= (r - off) <= b for a, b in TM)]
        if tm_idx:
            dtm = d_inmap[tm_idx]
            per_tm = {}
            for ti, (a, b) in enumerate(TM, 1):
                sub = [i for i, r in enumerate(common_ca) if a <= (r - off) <= b]
                if sub:
                    ds = d_inmap[sub]
                    per_tm[f"TM{ti}"] = {
                        "n": len(sub),
                        "med_A": round(float(np.median(ds)), 2),
                        "in_reg_2A": f"{int(np.sum(ds <= 2.0))}/{len(sub)}",
                    }
            tm_stats = {
                "n_tm_ca": len(tm_idx),
                "tm_ca_rmsd_inmap_A": round(float(np.sqrt(np.mean(dtm ** 2))), 3),
                "tm_ca_median_inmap_A": round(float(np.median(dtm)), 3),
                "tm_frac_lt_2A": round(float(np.mean(dtm <= 2.0)), 4),
                "per_tm": per_tm,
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
        "in_register_le_2A": f"{in_reg_2A}/{len(common_ca)} ({100 * in_reg_2A / len(common_ca):.1f}%)",
        "in_register_le_3A": f"{in_reg_3A}/{len(common_ca)} ({100 * in_reg_3A / len(common_ca):.1f}%)",
        "backbone_trace_le_2A": f"{backbone_trace_2A}/{len(all_mod_nums)} ({100 * backbone_trace_2A / len(all_mod_nums):.1f}%)",
        "backbone_trace_le_3A": f"{backbone_trace_3A}/{len(all_mod_nums)} ({100 * backbone_trace_3A / len(all_mod_nums):.1f}%)",
        "tm_core": tm_stats,
        "detail": detail,
    }


def main():
    mod_man_p = E / "out" / "models_manifest.json"
    if not mod_man_p.is_file():
        print("No models_manifest.json; skipping own-model eval.")
        return
    mods = json.loads(mod_man_p.read_text())
    if not mods:
        (E / "out" / "own_models_vs_7s8l.json").write_text("{}\n")
        print("No delivered models found.")
        return
    poses = json.loads((E / "out" / "poses.json").read_text())
    s2 = json.loads((E / "out" / "s2_fit_q.json").read_text()) if (E / "out" / "s2_fit_q.json").is_file() else {}
    full = json.loads((E / "out" / "fullmaps.json").read_text())

    out = {}
    for mkey, mv in sorted(mods.items()):
        mod_path = Path(mv["model_path"])
        map_key = mv.get("map_key")
        if not mod_path.is_file() or not map_key or map_key not in poses:
            print(f"SKIP MODEL {mkey} (missing file or map pose {map_key})", flush=True)
            continue
        mpos = (s2.get(map_key, {}).get("fit", {}).get("model_pos") or poses[map_key]["model_pos"])
        xform = np.array(mpos, dtype=np.float64)
        flip = bool(poses[map_key]["flip"])
        ref_chains = load_all_chains(REF7S8L, xform=xform)
        mod_chains = load_all_chains(mod_path, xform=None)
        if flip:
            # If the delivered map was z-flipped when aligning 7S8L, reflect model z about box center too
            box_n = full[map_key]["shape"][0]
            vox = full[map_key]["voxel_A"]
            zmax = (box_n - 1) * vox
            flipped_mc = {}
            for cid, (ca, hv) in mod_chains.items():
                ca2 = {r: (rn, np.array([p[0], p[1], zmax - p[2]])) for r, (rn, p) in ca.items()}
                hv2 = {k: (rn, np.array([p[0], p[1], zmax - p[2]])) for k, (rn, p) in hv.items()}
                flipped_mc[cid] = (ca2, hv2)
            mod_chains = flipped_mc

        rec = {"run": mv["run"], "model_file": str(mod_path), "map_key": map_key, "flipped": flip, "chains": {}}
        print(f"\n================ {mkey} (vs 7S8L in {map_key} frame) ================", flush=True)
        for mc, (ca_m, hv_m) in sorted(mod_chains.items()):
            rc, cname, off, hits = best_ref_match(ca_m, ref_chains)
            if rc is None:
                print(f"  chain {mc:3s} (n={len(ca_m)}): unmatched to 7S8L", flush=True)
                continue
            ca_r, hv_r = ref_chains[rc]
            res = eval_chain(ca_m, hv_m, ca_r, hv_r, off, cname)
            res["mod_chain"] = mc
            res["ref_chain"] = rc
            key_c = cname if cname not in rec["chains"] else f"{cname}_{mc}"
            rec["chains"][key_c] = res
            print(f"  {key_c:16s} ({mc}->{rc}, off={off:+d}): n={res['n_common_ca']}/{res['n_mod_ca']} | "
                  f"in-map Cα RMSD={res['ca_rmsd_inmap_A']} Å (med={res['ca_median_inmap_A']} Å) | "
                  f"in-reg ≤2Å: {res['in_register_le_2A']} | trace ≤2Å: {res['backbone_trace_le_2A']}", flush=True)
            if res.get("tm_core"):
                print(f"    TM-core: med={res['tm_core']['tm_ca_median_inmap_A']} Å, rmsd={res['tm_core']['tm_ca_rmsd_inmap_A']} Å, per_tm={res['tm_core']['per_tm']}", flush=True)
        out[mkey] = rec

    (E / "out" / "own_models_vs_7s8l.json").write_text(json.dumps(out, indent=1))
    print(f"\nWROTE {E / 'out' / 'own_models_vs_7s8l.json'} ({len(out)} models)")


if __name__ == "__main__":
    main()
