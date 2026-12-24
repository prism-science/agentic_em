#!/usr/bin/env python3
"""Module 2: Benchmark each run's OWN delivered flagship AHA + E/E-tRNA atomic model directly against PDB 12DM.

Handles arbitrary chain-ID naming across runs by auto-matching polymer chains via sequence alignment,
identifies AHA (HVO_2384) and the 2 x AMP ligands automatically, computes global 70S-superposed AND
per-chain Kabsch RMSDs, exact in-register % (<=2 A, <=3 A), backbone trace % (<=2 A), and ligand RMSD.

Run with cctbx Python:
  EXPT_1/harness/local/envs/cctbx/bin/python EXPT_HET1/eval/scripts/s2_own_models_vs_12dm.py
"""
from __future__ import annotations

import itertools
import json
import re
from collections import Counter
from pathlib import Path
import gemmi
import numpy as np
from scipy.spatial import cKDTree

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
REF_CIF = EVAL / "ref" / "12DM.cif"
META = EVAL / "work" / "extracted_meta"
OUT = EVAL / "out"

AA3_TO_1 = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
    "MSE": "M", "SEC": "U",
}
RNA_RES = {"A", "C", "G", "U", "ADE", "CYT", "GUA", "URA", "PSU", "OMG", "OMC", "5MU", "H2U", "M2G", "7MG", "1MA"}
RNA_TO_1 = {"A": "A", "ADE": "A", "1MA": "A", "C": "C", "CYT": "C", "OMC": "C",
            "G": "G", "GUA": "G", "OMG": "G", "M2G": "G", "7MG": "G",
            "U": "U", "URA": "U", "PSU": "U", "5MU": "U", "H2U": "U"}

DELIVERED_MODELS = {
    "het1_fc_rep1": META / "het1_fc_rep1/deliverables/01_70S_ribosome/S1_AHA_EE_J339/model/70S_S1_master_final_real_space_refined_000.cif",
    "het1_nc_rep1": META / "het1_nc_rep1/deliverables/maps_and_models/07_70S_Hibernated_L1Closed_EE_HVO2384_J583/07_70S_Hibernated_L1Closed_EE_HVO2384_J583_refined.cif",
    # Automatically picked up once rep2 finishes & is extracted:
    "het1_fc_rep2": META / "het1_fc_rep2/deliverables/FLAGSHIP_70S_AHA_EE.cif",
    "het1_nc_rep2": META / "het1_nc_rep2/deliverables/FLAGSHIP_70S_AHA_EE.cif",
}


def kabsch(P: np.ndarray, Q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pc, qc = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - pc).T @ (Q - qc))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return R, qc - R @ pc


def extract_chains(cif_path: Path) -> tuple[dict, list[dict]]:
    st = gemmi.read_structure(str(cif_path))
    model = st[0]
    chains = {}
    amps = []
    for ch in model:
        prot_ca = {}
        rna_p = {}
        for res in ch:
            rn = res.name.strip().upper()
            rnum = res.seqid.num
            if rn == "AMP":
                pts = {}
                alias = {"O1P": "OP1", "O2P": "OP2", "O3P": "OP3"}
                for at in res:
                    if at.element.name != "H":
                        an = alias.get(at.name.strip(), at.name.strip())
                        pts[an] = np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64)
                if len(pts) >= 10:
                    amps.append({"chain": ch.name, "resnum": rnum, "atoms": pts,
                                 "centroid": np.mean(list(pts.values()), axis=0)})
                continue
            if rn in AA3_TO_1:
                at = res.find_atom("CA", "*")
                if at:
                    prot_ca[rnum] = (AA3_TO_1[rn], np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64))
            elif rn in RNA_RES:
                at = res.find_atom("C4'", "*") or res.find_atom("P", "*")
                if at:
                    rna_p[rnum] = (RNA_TO_1.get(rn, "N"), np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64))
        if len(prot_ca) >= 15 and len(prot_ca) >= len(rna_p):
            rnums = sorted(prot_ca)
            seq = "".join(prot_ca[k][0] for k in rnums)
            chains[ch.name] = {"kind": "protein", "bb": prot_ca, "rnums": rnums, "seq": seq}
        elif len(rna_p) >= 15:
            rnums = sorted(rna_p)
            seq = "".join(rna_p[k][0] for k in rnums)
            chains[ch.name] = {"kind": "rna", "bb": rna_p, "rnums": rnums, "seq": seq}
    return chains, amps


def kmer_score(s1: str, s2: str, k: int = 5) -> float:
    if len(s1) < k or len(s2) < k:
        return 0.0
    a = {s1[i:i + k] for i in range(len(s1) - k + 1)}
    b = {s2[i:i + k] for i in range(len(s2) - k + 1)}
    return len(a & b) / max(1, min(len(a), len(b)))


def align_pairs(ch_m: dict, ch_r: dict) -> tuple[list[tuple[int, int]], float]:
    """Sequence-align two polymer chains using gemmi, returning ((rnum_m, rnum_r) pairs, identity%)."""
    s_m, s_r = ch_m["seq"], ch_r["seq"]
    sc = gemmi.AlignmentScoring("s")
    if ch_m["kind"] == "protein":
        sc.match = 2; sc.mismatch = -1; sc.gapo = -3; sc.gape = -1
    else:
        sc.match = 2; sc.mismatch = -2; sc.gapo = -4; sc.gape = -1
    al = gemmi.align_string_sequences(list(s_m), list(s_r), [], sc)
    pairs = []
    im = ir = 0
    rn_m, rn_r = ch_m["rnums"], ch_r["rnums"]
    for ln_s, op in re.findall(r"(\d+)([MID])", al.cigar_str()):
        ln = int(ln_s)
        if op == "M":
            for _ in range(ln):
                if im < len(rn_m) and ir < len(rn_r):
                    pairs.append((rn_m[im], rn_r[ir]))
                im += 1; ir += 1
        elif op == "I":
            im += ln
        elif op == "D":
            ir += ln
    return pairs, al.calculate_identity(1)


def match_chains(mod_ch: dict, ref_ch: dict) -> dict[str, tuple[str, float, list[tuple[int, int]]]]:
    """Greedy 1-to-1 matching maximizing k-mer overlap + sequence identity (same polymer kind)."""
    cands = []
    for mc, mv in mod_ch.items():
        for rc, rv in ref_ch.items():
            if mv["kind"] != rv["kind"]:
                continue
            ks = kmer_score(mv["seq"], rv["seq"], k=5 if mv["kind"] == "protein" else 7)
            if ks >= 0.12 or (mv["kind"] == "rna" and abs(len(mv["seq"]) - len(rv["seq"])) < 30 and len(mv["seq"]) < 120):
                pairs, ident = align_pairs(mv, rv)
                if len(pairs) >= 15 and ident >= 35.0:
                    cands.append((ident * len(pairs), ident, mc, rc, pairs))
    cands.sort(reverse=True)
    used_m, used_r, matched = set(), set(), {}
    for _, ident, mc, rc, pairs in cands:
        if mc in used_m or rc in used_r:
            continue
        used_m.add(mc); used_r.add(rc)
        matched[mc] = (rc, ident, pairs)
    return matched


def identify_ref_roles(ref_ch: dict, ref_amps: list[dict]) -> dict[str, str]:
    """Tag key 12DM chains: 23S, 16S, 5S, E-tRNA, AHA (protein closest to AMPs)."""
    roles = {}
    amp_pts = np.array([a["centroid"] for a in ref_amps]) if ref_amps else np.zeros((0, 3))
    best_aha, best_d = None, 1e9
    for cid, ch in ref_ch.items():
        n = len(ch["rnums"])
        if ch["kind"] == "rna":
            if n > 2000:
                roles[cid] = "23S_rRNA"
            elif n > 1000:
                roles[cid] = "16S_rRNA"
            elif 100 <= n <= 140:
                roles[cid] = "5S_rRNA"
            else:
                roles[cid] = "E_tRNA"
        else:
            if len(amp_pts):
                xyz = np.array([v[1] for v in ch["bb"].values()])
                d = float(np.min(np.linalg.norm(xyz[:, None, :] - amp_pts[None, :, :], axis=2)))
                if d < best_d:
                    best_d, best_aha = d, cid
    if best_aha and best_d < 8.0:
        roles[best_aha] = "AHA_HVO_2384"
    # Partition remaining proteins into 50S vs 30S by proximity to 23S vs 16S
    r23 = [c for c, r in roles.items() if r == "23S_rRNA"]
    r16 = [c for c, r in roles.items() if r == "16S_rRNA"]
    t23 = cKDTree(np.array([v[1] for v in ref_ch[r23[0]]["bb"].values()])) if r23 else None
    t16 = cKDTree(np.array([v[1] for v in ref_ch[r16[0]]["bb"].values()])) if r16 else None
    for cid, ch in ref_ch.items():
        if cid in roles or ch["kind"] != "protein":
            continue
        xyz = np.array([v[1] for v in ch["bb"].values()])
        d23 = float(np.median(t23.query(xyz)[0])) if t23 else 999.0
        d16 = float(np.median(t16.query(xyz)[0])) if t16 else 999.0
        roles[cid] = "50S_prot" if d23 <= d16 else "30S_prot"
    return roles


def eval_run(run_name: str, mod_cif: Path, ref_ch: dict, ref_amps: list[dict], ref_roles: dict) -> dict:
    mod_ch, mod_amps = extract_chains(mod_cif)
    matched = match_chains(mod_ch, ref_ch)

    # Global Kabsch superposition using all high-identity (>80%) matched PROTEIN chains (~6,400 CA anchor)
    P_all, Q_all = [], []
    for mc, (rc, ident, pairs) in matched.items():
        if mod_ch[mc]["kind"] == "protein" and ident >= 80.0:
            for rm, rr in pairs:
                P_all.append(mod_ch[mc]["bb"][rm][1])
                Q_all.append(ref_ch[rc]["bb"][rr][1])
    P_all, Q_all = np.array(P_all), np.array(Q_all)
    Rg, tg = kabsch(P_all, Q_all)
    # Iterative 5-A trim for rock-solid core alignment
    d0 = np.linalg.norm((P_all @ Rg.T + tg) - Q_all, axis=1)
    core = d0 < 5.0
    if core.sum() >= 500:
        Rg, tg = kabsch(P_all[core], Q_all[core])

    # 3D Spatial RNA evaluation (handles split/grab-bag RNA chains and mixed-sequence E-tRNA cleanly)
    all_mod_rna_pts, all_mod_rna_meta = [], []
    for mc, mv in mod_ch.items():
        if mv["kind"] == "rna":
            pts = (np.array([mv["bb"][k][1] for k in mv["rnums"]]) @ Rg.T) + tg
            for k, p in zip(mv["rnums"], pts):
                all_mod_rna_pts.append(p)
                all_mod_rna_meta.append((mc, k, mv["bb"][k][0]))
    rna_spatial = {}
    if all_mod_rna_pts:
        rtree_mod = cKDTree(np.array(all_mod_rna_pts))
        for rc, rv in sorted(ref_ch.items(), key=lambda kv: ref_roles.get(kv[0], "z")):
            if rv["kind"] != "rna":
                continue
            role = ref_roles.get(rc, rc)
            rpts = np.array([rv["bb"][k][1] for k in rv["rnums"]])
            rbases = [rv["bb"][k][0] for k in rv["rnums"]]
            d, idx = rtree_mod.query(rpts)
            h2 = d <= 2.0
            h3 = d <= 3.0
            ex2 = sum(1 for i in range(len(rpts)) if h2[i] and all_mod_rna_meta[idx[i]][2] == rbases[i])
            ch_cov = dict(Counter(all_mod_rna_meta[idx[i]][0] for i in range(len(rpts)) if h3[i]).most_common())
            rna_spatial[role] = {
                "ref_chain": rc, "n_ref_nt": len(rpts),
                "med_dist_A": round(float(np.median(d)), 3),
                "trace_2A_pct": round(100.0 * float(h2.mean()), 1),
                "trace_3A_pct": round(100.0 * float(h3.mean()), 1),
                "exact_base_2A_pct": round(100.0 * ex2 / len(rpts), 1),
                "covering_mod_chains": ch_cov,
                "is_single_pure_chain": len(ch_cov) == 1,
            }
    # Check each model RNA chain for multi-molecule grab-bag mixing
    ref_all_rna_pts, ref_all_rna_roles = [], []
    for rc, rv in ref_ch.items():
        if rv["kind"] == "rna":
            for k in rv["rnums"]:
                ref_all_rna_pts.append(rv["bb"][k][1])
                ref_all_rna_roles.append(ref_roles.get(rc, rc))
    rna_chain_purity = {}
    if ref_all_rna_pts:
        rtree_ref = cKDTree(np.array(ref_all_rna_pts))
        for mc, mv in mod_ch.items():
            if mv["kind"] != "rna":
                continue
            pts = (np.array([mv["bb"][k][1] for k in mv["rnums"]]) @ Rg.T) + tg
            d, idx = rtree_ref.query(pts)
            c = dict(Counter(ref_all_rna_roles[idx[i]] for i in range(len(pts)) if d[i] <= 4.0).most_common())
            rna_chain_purity[mc] = {
                "n_nt": len(pts), "med_dist_A": round(float(np.median(d)), 3),
                "within_2A_pct": round(100.0 * float((d <= 2.0).mean()), 1),
                "maps_to_12dm": c,
                "is_mixed_grab_bag": len(c) > 1 and sorted(c.values(), reverse=True)[1] >= 10,
            }

    per_chain = []
    agg = {}
    for mc, (rc, ident, pairs) in sorted(matched.items(), key=lambda kv: (ref_roles.get(kv[1][0], "z"), kv[1][0])):
        role = ref_roles.get(rc, "other")
        P = np.array([mod_ch[mc]["bb"][rm][1] for rm, _ in pairs])
        Q = np.array([ref_ch[rc]["bb"][rr][1] for _, rr in pairs])
        Pg = P @ Rg.T + tg
        d_glob = np.linalg.norm(Pg - Q, axis=1)
        Rk, tk = kabsch(P, Q)
        d_kab = np.linalg.norm((P @ Rk.T + tk) - Q, axis=1)

        # In-register vs backbone trace against ALL ref backbone atoms of that chain
        ref_rnums = ref_ch[rc]["rnums"]
        ref_xyz = np.array([ref_ch[rc]["bb"][r][1] for r in ref_rnums])
        tree = cKDTree(ref_xyz)
        all_m_rnums = mod_ch[mc]["rnums"]
        all_m_xyz = np.array([mod_ch[mc]["bb"][r][1] for r in all_m_rnums]) @ Rg.T + tg
        nd_all, _ = tree.query(all_m_xyz)
        pair_map = dict(pairs)
        nd_p, ni_p = tree.query(Pg)
        in_reg_2 = int(sum(1 for (rm, rr), dd, j in zip(pairs, nd_p, ni_p) if ref_rnums[j] == rr and dd <= 2.0))
        in_reg_3 = int(sum(1 for (rm, rr), dd, j in zip(pairs, nd_p, ni_p) if ref_rnums[j] == rr and dd <= 3.0))
        bb_2 = int(np.sum(nd_all <= 2.0))

        rec = {
            "mod_chain": mc, "ref_chain": rc, "role": role, "kind": mod_ch[mc]["kind"],
            "seq_identity_pct": round(ident, 1),
            "n_mod": len(all_m_rnums), "n_ref": len(ref_rnums), "n_aligned": len(pairs),
            "glob_rmsd_A": round(float(np.sqrt(np.mean(d_glob ** 2))), 3),
            "glob_med_A": round(float(np.median(d_glob)), 3),
            "kabsch_rmsd_A": round(float(np.sqrt(np.mean(d_kab ** 2))), 3),
            "in_reg_2A": in_reg_2, "in_reg_2A_pct": round(100.0 * in_reg_2 / len(pairs), 1),
            "in_reg_3A_pct": round(100.0 * in_reg_3 / len(pairs), 1),
            "bb_trace_2A_pct": round(100.0 * bb_2 / len(all_m_rnums), 1),
        }
        per_chain.append(rec)
        agg.setdefault(role, []).append(rec)

    # Summarize by functional role
    role_summary = {}
    for role, items in sorted(agg.items()):
        n_al = sum(x["n_aligned"] for x in items)
        n_ref = sum(x["n_ref"] for x in items)
        n_ir2 = sum(x["in_reg_2A"] for x in items)
        role_summary[role] = {
            "chains_matched": len(items),
            "n_aligned": n_al, "n_ref_in_matched": n_ref,
            "weighted_glob_med_A": round(float(np.median([x["glob_med_A"] for x in items])), 3),
            "weighted_kabsch_rmsd_A": round(float(np.sqrt(sum(x["n_aligned"] * x["kabsch_rmsd_A"]**2 for x in items) / max(1, n_al))), 3),
            "in_reg_2A_pct": round(100.0 * n_ir2 / max(1, n_al), 1),
        }

    # Evaluate 2 x AMP ligands in global 12DM frame AND in AHA-superposed frame
    aha_mc = next((mc for mc, (rc, _, _) in matched.items() if ref_roles.get(rc) == "AHA_HVO_2384"), None)
    R_aha, t_aha = Rg, tg
    if aha_mc is not None:
        rc, _, pairs = matched[aha_mc]
        Pa = np.array([mod_ch[aha_mc]["bb"][rm][1] for rm, _ in pairs])
        Qa = np.array([ref_ch[rc]["bb"][rr][1] for _, rr in pairs])
        R_aha, t_aha = kabsch(Pa, Qa)

    amp_eval = []
    pho_syms = ("OP1", "OP2", "OP3")
    for ma in mod_amps:
        mc_g = ma["centroid"] @ Rg.T + tg
        best_r = min(ref_amps, key=lambda ra: float(np.linalg.norm(mc_g - ra["centroid"]))) if ref_amps else None
        if best_r is None:
            continue
        common_at = sorted(set(ma["atoms"]) & set(best_r["atoms"]))
        fixed_at = [a for a in common_at if a not in pho_syms]
        has_pho = all(p in common_at for p in pho_syms)
        perms = list(itertools.permutations(pho_syms)) if has_pho else [()]
        best_glob, best_aha = 1e9, 1e9
        for perm in perms:
            m_names = fixed_at + (list(pho_syms) if has_pho else [])
            r_names = fixed_at + list(perm)
            Pm = np.array([ma["atoms"][a] for a in m_names])
            Qr = np.array([best_r["atoms"][a] for a in r_names])
            best_glob = min(best_glob, float(np.sqrt(np.mean(np.sum(((Pm @ Rg.T + tg) - Qr) ** 2, axis=1)))))
            best_aha = min(best_aha, float(np.sqrt(np.mean(np.sum(((Pm @ R_aha.T + t_aha) - Qr) ** 2, axis=1)))))
        amp_eval.append({
            "mod_amp": f"{ma['chain']}:{ma['resnum']}",
            "ref_amp": f"{best_r['chain']}:{best_r['resnum']}",
            "n_common_heavy": len(common_at),
            "centroid_dist_glob_A": round(float(np.linalg.norm(mc_g - best_r["centroid"])), 3),
            "heavy_rmsd_glob_A": round(best_glob, 3),
            "heavy_rmsd_in_AHA_frame_A": round(best_aha, 3),
        })

    matched_refs = {rc for rc, _, _ in matched.values()}
    missing_refs = sorted((rc, ref_roles.get(rc, "?"), len(ref_ch[rc]["rnums"])) for rc in ref_ch if rc not in matched_refs)
    extra_mods = sorted((mc, mod_ch[mc]["kind"], len(mod_ch[mc]["rnums"])) for mc in mod_ch if mc not in matched)

    return {
        "run": run_name,
        "model_cif": str(mod_cif),
        "n_ref_chains": len(ref_ch),
        "n_mod_chains": len(mod_ch),
        "n_matched_chains": len(matched),
        "missing_ref_chains": missing_refs,
        "extra_mod_chains": extra_mods,
        "role_summary": role_summary,
        "rna_spatial": rna_spatial,
        "rna_chain_purity": rna_chain_purity,
        "amp_ligands": amp_eval,
        "global_xform_to_12dm": {"R": Rg.tolist(), "t": tg.tolist()},
        "per_chain": per_chain,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref_ch, ref_amps = extract_chains(REF_CIF)
    ref_roles = identify_ref_roles(ref_ch, ref_amps)
    print(f"Loaded 12DM: {len(ref_ch)} polymer chains, {len(ref_amps)} AMP ligands; AHA={ [k for k,v in ref_roles.items() if v=='AHA_HVO_2384'] }")

    results = {}
    for run, cif in DELIVERED_MODELS.items():
        if not cif.is_file():
            continue
        print(f"Evaluating {run} ({cif.name})...", flush=True)
        results[run] = eval_run(run, cif, ref_ch, ref_amps, ref_roles)

    (OUT / "s2_own_models_vs_12dm.json").write_text(json.dumps(results, indent=2))

    # Concise Markdown report
    lines = [
        "# EXPT_HET1 Module 2 — Delivered Flagship `AHA + E/E-tRNA` Atomic Models vs `PDB 12DM`",
        "",
        f"**Reference:** `PDB 12DM` (`{len(ref_ch)}` polymer chains, `{len(ref_amps)}` AMP ligands).",
        "",
    ]
    for run, res in results.items():
        lines += [
            f"## `{run}` ({res['n_matched_chains']}/{res['n_ref_chains']} `12DM` chains matched; missing={len(res['missing_ref_chains'])}, extra={len(res['extra_mod_chains'])})",
            "",
            "| Functional Group | Chains | Aligned / Ref Res | Median Glob Err (Å) | Kabsch RMSD (Å) | Exact In-Register ≤ 2 Å |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for role, s in res["role_summary"].items():
            if role in ("50S_prot", "30S_prot", "AHA_HVO_2384"):
                lines.append(
                    f"| `{role}` | {s['chains_matched']} | {s['n_aligned']} / {s['n_ref_in_matched']} | "
                    f"{s['weighted_glob_med_A']:.3f} | {s['weighted_kabsch_rmsd_A']:.3f} | **{s['in_reg_2A_pct']:.1f}%** |"
                )
        lines += [
            "",
            "**3D Spatial RNA Coverage & Chain Purity (Protein-Anchored `12DM` Frame):**",
            "",
            "| `12DM` RNA | Ref nt | Med C4' Err (Å) | Trace ≤ 2 Å | Exact Base ≤ 2 Å | Covering Model Chains | Pure 1:1? |",
            "|---|---:|---:|---:|---:|---|---|",
        ]
        for rrole, rs in res["rna_spatial"].items():
            cov_s = ", ".join(f"`{k}`:{v}" for k, v in rs["covering_mod_chains"].items())
            lines.append(
                f"| `{rrole}` | {rs['n_ref_nt']} | {rs['med_dist_A']:.3f} | **{rs['trace_2A_pct']:.1f}%** | "
                f"{rs['exact_base_2A_pct']:.1f}% | {cov_s} | {'YES' if rs['is_single_pure_chain'] else 'NO (fragmented/mixed)'} |"
            )
        mixed = [f"`{k}` ({v['n_nt']} nt → {v['maps_to_12dm']})" for k, v in res["rna_chain_purity"].items() if v["is_mixed_grab_bag"]]
        if mixed:
            lines.append(f"- **Mixed grab-bag RNA chains detected:** " + "; ".join(mixed))
        lines += ["", "**`2 × AMP` Ligand Placement vs `12DM` (all 23 heavy atoms, OP1/2/3 symmetry-aware):**"]
        for a in res["amp_ligands"]:
            lines.append(
                f"- `{a['mod_amp']}` → `12DM {a['ref_amp']}` ({a['n_common_heavy']} heavy atoms): "
                f"centroid Δ = `{a['centroid_dist_glob_A']} Å`, heavy-atom RMSD = `{a['heavy_rmsd_glob_A']} Å` "
                f"(in `AHA` frame: **`{a['heavy_rmsd_in_AHA_frame_A']} Å`**)"
            )
        if res["missing_ref_chains"]:
            lines.append(f"- Missing `12DM` chains: `{res['missing_ref_chains']}`")
        if res["extra_mod_chains"]:
            lines.append(f"- Extra/unmatched model chains: `{res['extra_mod_chains']}`")
        # Flag any protein chains with in_reg_2A_pct < 85%
        low_reg = [c for c in res["per_chain"] if c["kind"] == "protein" and c["in_reg_2A_pct"] < 85.0]
        if low_reg:
            lines.append("- Chains with `< 85%` exact in-register ≤ 2 Å:")
            for c in low_reg:
                lines.append(f"  - `{c['mod_chain']}→{c['ref_chain']}` (`{c['role']}`, id={c['seq_identity_pct']}%): glob_med=`{c['glob_med_A']} Å`, kabsch=`{c['kabsch_rmsd_A']} Å`, in_reg_2A=`{c['in_reg_2A_pct']}%`, bb_trace_2A=`{c['bb_trace_2A_pct']}%`")
        lines.append("")

    (OUT / "section2_own_models_vs_12dm.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
