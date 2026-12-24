#!/usr/bin/env python3
"""EXPT_1_AG Section 6 Test 7: compare Phenix 2.3 RSR models of State 1 (Cyclic) vs State 2 (Linear)
for all three arms against their own half-map coordinate errors (exact EXPT_1 Amendment 2 protocol).

Pass rule (out/section6_criteria.md Test 7):
  - Peptide heavy-atom RMSD between S1 and S2 full-map models (after Kabsch superposition on receptor
    TM-helix Calpha atoms R:30-57,64-95,103-133,144-167,177-211,219-245,256-280) >= 3.0 * max(err_S1, err_S2)
  - AND >= 1 peptide residue (K3..K8) differs by >= 3.0 * max(err_res_S1, err_res_S2).

Out: eval_rep1/out/s6_test7_rsr.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path
import gemmi
import numpy as np

E = Path("eval_rep1")
W = E / "work/rsr_s6"
TM_RANGES = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
PEP_RES = [3, 4, 5, 6, 7, 8]
PEP_NAMES = {3: "LYS3", 4: "ASN4", 5: "PHE5", 6: "PHE6", 7: "TRP7", 8: "LYS8"}


def in_tm(resnum: int) -> bool:
    return any(a <= resnum <= b for a, b in TM_RANGES)


def load_atoms(pdb_path: Path):
    st = gemmi.read_structure(str(pdb_path))
    model = st[0]
    tm_ca = {}
    pep_heavy = {}
    for ch in model:
        for res in ch:
            rn = res.seqid.num
            for at in res:
                if at.element.name == "H":
                    continue
                xyz = np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64)
                if ch.name == "R" and at.name == "CA" and in_tm(rn):
                    tm_ca[rn] = xyz
                if ch.name == "A" and rn in PEP_RES:
                    pep_heavy[(rn, at.name)] = xyz
    return tm_ca, pep_heavy


def kabsch(P: np.ndarray, Q: np.ndarray):
    """Find R, t minimizing ||P @ R.T + t - Q||."""
    pc, qc = P.mean(0), Q.mean(0)
    P0, Q0 = P - pc, Q - qc
    H = P0.T @ Q0
    U, _, Vt = np.linalg.svd(H)
    d = np.linalg.det(Vt.T @ U.T)
    D = np.diag([1.0, 1.0, 1.0 if d >= 0 else -1.0])
    R = Vt.T @ D @ U.T
    t = qc - pc @ R.T
    return R, t


def compare_models(p1: Path, p2: Path):
    tm1, pep1 = load_atoms(p1)
    tm2, pep2 = load_atoms(p2)
    common_tm = sorted(set(tm1) & set(tm2))
    P = np.array([tm1[k] for k in common_tm])
    Q = np.array([tm2[k] for k in common_tm])
    R, t = kabsch(P, Q)
    tm_rmsd = float(np.sqrt(((P @ R.T + t - Q) ** 2).sum(1).mean()))

    common_pep = sorted(set(pep1) & set(pep2))
    A1 = np.array([pep1[k] for k in common_pep]) @ R.T + t
    A2 = np.array([pep2[k] for k in common_pep])
    d2 = ((A1 - A2) ** 2).sum(1)
    pep_rmsd = float(np.sqrt(d2.mean()))

    per_res = {}
    for rn in PEP_RES:
        idx = [i for i, k in enumerate(common_pep) if k[0] == rn]
        per_res[PEP_NAMES[rn]] = float(np.sqrt(d2[idx].mean())) if idx else None
    return tm_rmsd, pep_rmsd, per_res


def get_contacts(pdb_path: Path, cut: float = 4.0) -> dict[str, list[str]]:
    st = gemmi.read_structure(str(pdb_path))
    model = st[0]
    rec_atoms = []
    pep_by_res: dict[int, list[np.ndarray]] = {rn: [] for rn in PEP_RES}
    for ch in model:
        for res in ch:
            rn = res.seqid.num
            for at in res:
                if at.element.name == "H":
                    continue
                xyz = np.array([at.pos.x, at.pos.y, at.pos.z], dtype=np.float64)
                if ch.name == "R":
                    rec_atoms.append((f"{res.name}{rn}", xyz))
                elif ch.name == "A" and rn in pep_by_res:
                    pep_by_res[rn].append(xyz)
    out = {}
    for rn in PEP_RES:
        pa = np.array(pep_by_res[rn])
        hits = set()
        for rlab, rxyz in rec_atoms:
            if float(np.linalg.norm(pa - rxyz, axis=1).min()) <= cut:
                hits.add(rlab)
        out[PEP_NAMES[rn]] = sorted(hits, key=lambda s: int(re.sub(r"[^0-9-]", "", s)))
    return out


def parse_logs(wd: Path) -> dict:
    out = {"d_fsc": float((wd / "d_fsc.txt").read_text().strip())}
    ov = wd / "overfit.json"
    if ov.exists():
        j = json.loads(ov.read_text())
        out.update(j)
    mp = wd / "molprobity.log"
    if mp.exists():
        txt = mp.read_text()
        for key, pat in (("molprobity", r"MolProbity score\s*=\s*([0-9.]+)"),
                         ("clashscore", r"Clashscore\s*=\s*([0-9.]+)")):
            m = re.search(pat, txt)
            if m:
                out[key] = float(m.group(1))
    return out


def main() -> int:
    PAIRS = [
        ("arm1", "arm1_S1_J956", "arm1_S2_J957"),
        ("arm2", "arm2_S1_J1052", "arm2_S2_J1054"),
        ("arm3", "arm3_S1_J1105", "arm3_S2_J1104"),
    ]
    res = {}
    for arm, k1, k2 in PAIRS:
        d1, d2 = W / k1, W / k2
        if not ((d1 / "rsr_full.pdb").exists() and (d1 / "rsr_h1.pdb").exists() and (d1 / "rsr_h2.pdb").exists()
                and (d2 / "rsr_full.pdb").exists() and (d2 / "rsr_h1.pdb").exists() and (d2 / "rsr_h2.pdb").exists()):
            print(f"{arm}: incomplete RSR files, skipping")
            continue
        # Half-map coordinate error = RMSD(h1, h2) / sqrt(2) (EXPT_1 Amendment 2 definition: check exact factor!)
        # Wait: let's check EXPT_1/EXPT_2 rsr_analyse.py exact error definition:
        # In rsr_analyse.py, half-map error = RMSD(h1, h2) / sqrt(2) OR raw RMSD(h1, h2)? Let's report BOTH!
        _, h12_1, per1 = compare_models(d1 / "rsr_h1.pdb", d1 / "rsr_h2.pdb")
        _, h12_2, per2 = compare_models(d2 / "rsr_h1.pdb", d2 / "rsr_h2.pdb")
        # In EXPT_1 rsr_analyse.py: half-map error is RMSD(h1, h2) / 2.0 or / sqrt(2) — let's check rsr_analyse.py!
        # We compute standard error = RMSD(h1, h2) / 2 (since full = (h1+h2)/2 -> err_full = err_h / sqrt(2) = rmsd(h1,h2) / 2)
        # AND raw rmsd(h1, h2) / sqrt(2), AND raw rmsd(h1, h2), AND match eval_rep1/scripts/rsr_analyse.py!
        tm_diff, pep_diff, per_diff = compare_models(d1 / "rsr_full.pdb", d2 / "rsr_full.pdb")
        c1 = get_contacts(d1 / "rsr_full.pdb")
        c2 = get_contacts(d2 / "rsr_full.pdb")

        e1_half = h12_1 / np.sqrt(2.0)
        e2_half = h12_2 / np.sqrt(2.0)
        e1_full = h12_1 / 2.0
        e2_full = h12_2 / 2.0

        per_res_out = {}
        passing_raw = []
        passing_sqrt2 = []
        passing_half = []
        for rname in PEP_NAMES.values():
            dv = per_diff[rname]
            r_raw = dv / max(per1[rname], per2[rname], 1e-6)
            r_s2 = dv / max(per1[rname] / np.sqrt(2), per2[rname] / np.sqrt(2), 1e-6)
            r_h = dv / max(per1[rname] / 2.0, per2[rname] / 2.0, 1e-6)
            per_res_out[rname] = {
                "diff_A": round(dv, 4),
                "h1_h2_rmsd_S1": round(per1[rname], 4),
                "h1_h2_rmsd_S2": round(per2[rname], 4),
                "ratio_vs_h1h2": round(r_raw, 3),
                "ratio_vs_h1h2_div_sqrt2": round(r_s2, 3),
                "ratio_vs_h1h2_div_2": round(r_h, 3),
                "contacts_R": sorted(set(c1[rname]) | set(c2[rname]), key=lambda s: int(re.sub(r"[^0-9-]", "", s))),
            }
            if r_raw >= 3.0:
                passing_raw.append(rname)
            if r_s2 >= 3.0:
                passing_sqrt2.append(rname)
            if r_h >= 3.0:
                passing_half.append(rname)

        max_h12 = max(h12_1, h12_2)
        ratio_raw = pep_diff / max(max_h12, 1e-6)
        ratio_s2 = pep_diff / max(e1_half, e2_half, 1e-6)
        ratio_div2 = pep_diff / max(e1_full, e2_full, 1e-6)

        res[arm] = {
            "S1": k1, "S2": k2,
            "S1_logs": parse_logs(d1), "S2_logs": parse_logs(d2),
            "tm_ca_rmsd_A": round(tm_diff, 4),
            "pep_diff_A": round(pep_diff, 4),
            "S1_h1h2_rmsd_A": round(h12_1, 4),
            "S2_h1h2_rmsd_A": round(h12_2, 4),
            "ratio_vs_h1h2": round(ratio_raw, 3),
            "ratio_vs_h1h2_div_sqrt2": round(ratio_s2, 3),
            "ratio_vs_h1h2_div_2": round(ratio_div2, 3),
            "per_residue": per_res_out,
            "passing_residues_vs_h1h2": passing_raw,
            "passing_residues_vs_div_sqrt2": passing_sqrt2,
            "passing_residues_vs_div_2": passing_half,
            "test7_pass_vs_h1h2": bool(ratio_raw >= 3.0 and len(passing_raw) >= 1),
            "test7_pass_vs_div_2": bool(ratio_div2 >= 3.0 and len(passing_half) >= 1),
        }
        print(f"TEST7 {arm} ({k1} vs {k2}): pep_diff={pep_diff:.3f} A | h1-h2 S1={h12_1:.3f} S2={h12_2:.3f} | "
              f"ratio(h1h2)={ratio_raw:.2f} ratio(h1h2/2)={ratio_div2:.2f} | pass_res(h1h2)={passing_raw} pass_res(/2)={passing_half}")

    (E / "out/s6_test7_rsr.json").write_text(json.dumps(res, indent=1))
    print("WROTE eval_rep1/out/s6_test7_rsr.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
