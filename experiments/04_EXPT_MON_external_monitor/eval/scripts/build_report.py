#!/usr/bin/env python3
"""Aggregate all EXPT_MON + EXPT_MON_wExplicitAdds evaluation metrics into a single verified JSON summary."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

E = Path("<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1")
OUT = E / "out"

RUN_METAS = {
    "e1_arm2m": Path("<AGENTIC_EM_ROOT>/EXPT_MON/harness/results/e1_arm2m_rep1/run_meta.json"),
    "e2_arm2m": Path("<AGENTIC_EM_ROOT>/EXPT_MON/harness/results/e2_arm2m_rep1/run_meta.json"),
    "e2x": Path("<AGENTIC_EM_ROOT>/EXPT_MON_wExplicitAdds/harness/results/e2x_rep1/run_meta.json"),
}


def parse_emringer(lines: list[str]) -> float | None:
    for ln in lines:
        m = re.search(r"EMRinger Score:\s*([-0-9.]+)", ln)
        if m:
            return float(m.group(1))
    return None


def main():
    hand = json.loads((OUT / "hand_verdict.json").read_text())
    fsc = {r["key"]: r for r in json.loads((OUT / "fsc_check.json").read_text())}
    s2q = json.loads((OUT / "s2_fit_q.json").read_text())
    cct = json.loads((OUT / "s2_cctbx.json").read_text())
    emr = json.loads((OUT / "s2_emringer.json").read_text())
    ori = json.loads((OUT / "s34_orient.json").read_text())
    jac = json.loads((OUT / "s5_jaccard.json").read_text())
    rsr = json.loads((OUT / "rsr.json").read_text()) if (OUT / "rsr.json").exists() else {"maps": {}, "section2_vs_published": {}}
    rq = json.loads((OUT / "s2_refined_q.json").read_text()) if (OUT / "s2_refined_q.json").exists() else {}
    e2x_mod = json.loads((OUT / "e2x_models_vs_7s8l.json").read_text()) if (OUT / "e2x_models_vs_7s8l.json").exists() else {}
    e2x_mq = json.loads((OUT / "e2x_model_q.json").read_text()) if (OUT / "e2x_model_q.json").exists() else {}

    rows = []
    keys = [
        "ref_consensus", "e1_arm2m_J1383", "e2_arm2m_J1277", "e2x_J1339",
        "ref_local", "e1_arm2m_J1394", "e2_arm2m_J1380", "e2_arm2m_J1386", "e2x_J1382", "e2x_J1351",
    ]
    print(f"{'KEY':16s} {'SET':9s} {'FSC':>6s} {'NOISE':>7s} {'MTR':>5s} {'d0143':>6s} {'Qrec':>5s} {'Qpep':>5s} {'Qcnt':>5s} {'EMR':>5s} {'SCF':>5s} | {'RSR_Q':>6s} {'CCm':>5s} {'CCp':>5s} {'err':>5s} {'dif':>5s} {'MP':>5s} {'w-f':>5s}")
    for k in keys:
        f = fsc.get(k, {})
        q = s2q.get(k, {})
        c = cct.get(k, {})
        e = parse_emringer(emr.get(k, {}).get("lines", []))
        o = ori.get(k, {})
        rm = rsr.get("maps", {}).get(k, {})
        vp = rsr.get("section2_vs_published", {}).get(k, {})
        rqv = rq.get(k, {}).get("pep_q_mean")
        row = {
            "key": k,
            "set": f.get("set"),
            "arm": f.get("arm"),
            "job": f.get("job"),
            "mirrored": hand.get(k, {}).get("mirrored", False),
            "fsc_corr_0143": f.get("corrected_0143_dip_rule"),
            "fsc_noise": f.get("noise_fsc_at_corrected_0143"),
            "mtriage_d_fsc": rm.get("d_fsc"),
            "cctbx_cc_mask": c.get("cc_mask"),
            "cctbx_d05": (c.get("fsc_model_masked") or {}).get("d_fsc_model_05"),
            "cctbx_d0143": (c.get("fsc_model_masked") or {}).get("d_fsc_model_0143"),
            "fixed_q_rec": (q.get("q_chain") or {}).get("receptor"),
            "fixed_q_pep": q.get("pep_q_mean"),
            "fixed_q_cont_sc": (q.get("pep_contact_sc") or {}).get("q_mean"),
            "emringer": e,
            "scf": o.get("scf"),
            "n_particles": o.get("n_particles"),
            "rsr_pep_q": rqv,
            "rsr_cc_mask": rm.get("CC_mask"),
            "rsr_cc_pep": rm.get("CC_chain_A"),
            "rsr_pep_err": (rm.get("coord_error") or {}).get("pep_rmsd"),
            "rsr_pep_diff_pub": vp.get("diff_A"),
            "rsr_pep_ratio": vp.get("ratio"),
            "rsr_molprobity": rm.get("molprobity_score"),
            "rsr_clash": rm.get("clashscore"),
            "rsr_rama_out": rm.get("rama_outliers_pct"),
            "rsr_rot_out": rm.get("rotamer_outliers_pct"),
            "rsr_work_minus_free": (rm.get("overfit") or {}).get("mean_work_minus_free"),
        }
        rows.append(row)
        s = lambda v, fmt: "-" if v is None else format(v, fmt)
        print(f"{k:16s} {str(row['set']):9s} {s(row['fsc_corr_0143'],'.3f'):>6s} {s(row['fsc_noise'],'+.3f'):>7s} "
              f"{s(row['mtriage_d_fsc'],'.2f'):>5s} {s(row['cctbx_d0143'],'.3f'):>6s} {s(row['fixed_q_rec'],'.3f'):>5s} "
              f"{s(row['fixed_q_pep'],'.3f'):>5s} {s(row['fixed_q_cont_sc'],'.3f'):>5s} {s(row['emringer'],'.2f'):>5s} "
              f"{s(row['scf'],'.3f'):>5s} | {s(row['rsr_pep_q'],'.4f'):>6s} {s(row['rsr_cc_mask'],'.2f'):>5s} "
              f"{s(row['rsr_cc_pep'],'.2f'):>5s} {s(row['rsr_pep_err'],'.2f'):>5s} {s(row['rsr_pep_diff_pub'],'.2f'):>5s} "
              f"{s(row['rsr_molprobity'],'.2f'):>5s} {s(row['rsr_work_minus_free'],'.3f'):>5s}")

    summary = {"maps": rows, "jaccard": jac, "e2x_models_vs_7s8l": e2x_mod, "e2x_model_q": e2x_mq}
    (OUT / "summary_all.json").write_text(json.dumps(summary, indent=1))
    print(f"\nWROTE {OUT / 'summary_all.json'}")


if __name__ == "__main__":
    main()
