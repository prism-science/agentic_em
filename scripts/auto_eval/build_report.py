#!/usr/bin/env python3
"""Build consolidated `out/summary_all.json` and comparative `REPORT.md` for EXPT_1_AG_MODELCMP or EXPT_MON_VAL."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

BASE = Path("<AGENTIC_EM_ROOT>")
MON_SUMMARY = BASE / "EXPT_MON" / "eval_rep1" / "out" / "summary_all.json"


def _jload(p: Path, default):
    return json.loads(p.read_text()) if p.is_file() else default


def _emr_score(emr_rec: dict | None) -> float | None:
    if not emr_rec:
        return None
    for l in emr_rec.get("lines") or []:
        m = re.search(r"EMRinger Score:\s*([0-9.]+)", l)
        if m:
            return float(m.group(1))
    return None


def _fmt(v, nd=3):
    if v is None:
        return "—"
    if isinstance(v, (int, float)):
        return f"{v:.{nd}f}"
    return str(v)


def build_report(experiment: str, eval_dir: Path, runs: list[str]) -> None:
    out_dir = eval_dir / "out"
    full = _jload(out_dir / "fullmaps.json", {})
    hand = _jload(out_dir / "hand_verdict.json", {})
    fsc_list = _jload(out_dir / "fsc_check.json", [])
    fsc = {r["key"]: r for r in fsc_list}
    s2 = _jload(out_dir / "s2_fit_q.json", {})
    cc = _jload(out_dir / "s2_cctbx.json", {})
    emr = _jload(out_dir / "s2_emringer.json", {})
    rsr = _jload(out_dir / "rsr.json", {})
    rq = _jload(out_dir / "s2_refined_q.json", {})
    own_vs = _jload(out_dir / "own_models_vs_7s8l.json", {})
    own_q = _jload(out_dir / "own_model_q.json", {})

    # Collect per-run metadata (wall time, GPU-h, tokens, monitor, validator, audit)
    res_root = BASE / experiment / "harness" / "results"
    run_meta = {}
    for rn in runs:
        rd = res_root / rn
        meta = _jload(rd / "run_meta.json", {})
        aud = _jload(rd / "audit.json", {})
        wall_h = None
        if meta.get("started") and meta.get("ended"):
            wall_h = round((dt.datetime.fromisoformat(meta["ended"]) - dt.datetime.fromisoformat(meta["started"])).total_seconds() / 3600, 2)
        run_meta[rn] = {"meta": meta, "audit": aud, "wall_h": wall_h}

    # Assemble per-map unified rows
    map_rows = {}
    all_keys = ["ref_consensus", "ref_local"] + sorted(full, key=lambda k: (0 if full[k]["set"] == "consensus" else 1, k))
    for k in all_keys:
        if k not in fsc and k not in s2:
            continue
        fr = fsc.get(k, {})
        sq = s2.get(k, {})
        cr = cc.get(k, {})
        rm = (rsr.get("maps") or {}).get(k, {})
        vs_pub = (rsr.get("section2_vs_published") or {}).get(k, {})
        rq_k = rq.get(k, {})
        hd = hand.get(k, {})
        fmeta = full.get(k, {})
        map_rows[k] = {
            "key": k,
            "set": fmeta.get("set") or fr.get("set") or sq.get("set"),
            "arm": fmeta.get("arm") or fr.get("arm") or sq.get("arm"),
            "job": fmeta.get("job") or fr.get("job") or sq.get("job"),
            "is_primary": fmeta.get("is_primary", k.startswith("ref_")),
            "box": fr.get("box") or sq.get("box"),
            "px_A": fr.get("px_A") or sq.get("step_A"),
            "mirrored": hd.get("mirrored", False),
            "hand_verdict": hd.get("verdict", "published ref" if k.startswith("ref_") else "—"),
            "hand_cc_orig": hd.get("cc_step1") if not hd.get("mirrored") else hd.get("other_hand_cc_step1"),
            "hand_cc_zflip": hd.get("other_hand_cc_step1") if not hd.get("mirrored") else hd.get("cc_step1"),
            "hand_margin": hd.get("hand_margin"),
            "secA_fsc_0143": fr.get("corrected_0143_dip_rule"),
            "secA_fsc_0143_nodip": fr.get("corrected_0143_no_dip_rule"),
            "secA_noise_fsc": fr.get("noise_fsc_at_corrected_0143"),
            "mtriage_d_fsc": rm.get("d_fsc"),
            "dfsc_model_05": (cr.get("fsc_model_masked") or {}).get("d_fsc_model_05"),
            "dfsc_model_0143": (cr.get("fsc_model_masked") or {}).get("d_fsc_model_0143"),
            "fixed_q_rec": (sq.get("q_chain") or {}).get("receptor"),
            "fixed_q_pep": sq.get("pep_q_mean"),
            "fixed_q_contSC": (sq.get("pep_contact_sc") or {}).get("q_mean"),
            "emringer": _emr_score(emr.get(k)),
            "refined_pep_q": rq_k.get("pep_q_mean"),
            "rsr_cc_mask": rm.get("CC_mask"),
            "rsr_cc_pep": rm.get("CC_chain_A"),
            "rsr_err_pep": (rm.get("coord_error") or {}).get("pep_rmsd"),
            "rsr_diff_vs_pub": vs_pub.get("diff_A"),
            "rsr_molprobity": rm.get("molprobity_score"),
            "rsr_rot_out": rm.get("rotamer_outliers_pct"),
            "rsr_w_minus_f": (rm.get("overfit") or {}).get("mean_work_minus_free"),
        }

    summary = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "experiment": experiment,
        "runs_evaluated": runs,
        "maps": map_rows,
        "own_models_vs_7s8l": own_vs,
        "own_model_q": own_q,
        "run_meta": {
            rn: {
                "wall_h": v["wall_h"],
                "pinned_model": v["meta"].get("pinned_model"),
                "models_seen": v["meta"].get("model_ids_seen"),
                "cryosparc_jobs": (v["meta"].get("cryosparc") or {}).get("job_count"),
                "cryosparc_gpu_hours": (v["meta"].get("cryosparc") or {}).get("cryosparc_gpu_hours"),
                "tokens": v["meta"].get("tokens"),
                "monitor": v["meta"].get("monitor"),
                "validator": v["meta"].get("validator"),
                "explicit_adds": v["meta"].get("explicit_adds"),
                "audit_checks": {ck: cv.get("status") for ck, cv in (v["audit"].get("checks") or {}).items()},
            }
            for rn, v in run_meta.items()
        },
    }
    (out_dir / "summary_all.json").write_text(json.dumps(summary, indent=1, default=str))

    # Build Markdown REPORT.md
    rc = map_rows.get("ref_consensus", {})
    rl = map_rows.get("ref_local", {})
    lines = [
        f"# {experiment} — Replicate 1 Ground-Truth Evaluation Report",
        "",
        f"**Generated:** {summary['generated_utc']}  ",
        f"**Runs Evaluated:** `{', '.join(runs)}`  ",
        "**Ground-Truth Ruler:** Identical to `EXPT_1`, `EXPT_2`, `EXPT_1_AG`, and `EXPT_MON/eval_rep1` "
        "(`EMD-24896` / `7S8L`, Section A phase-randomized FSC, Pintilie 2020 Q-score, cctbx `d_FSC_model`, EMRinger, "
        "and Phenix 2.3 RSR seed `10853`).",
        "",
        "---",
        "",
        "## 1. Internal Parity Control (`EMD-24896` / `7S8L`)",
        "",
        "| Control Metric | Expected (`EXPT_MON` parity) | Measured Here |",
        "|---|---:|---:|",
        f"| Consensus Sec A FSC 0.143 (Å) | `2.469` | `{_fmt(rc.get('secA_fsc_0143'), 3)}` |",
        f"| Local `/R+/A` Sec A FSC 0.143 (Å) | `2.720` | `{_fmt(rl.get('secA_fsc_0143'), 3)}` |",
        f"| Fixed-Model Consensus `Q_rec` / `Q_pep` / `Q_contSC` | `0.672 / 0.617 / 0.649` | `{_fmt(rc.get('fixed_q_rec'), 3)} / {_fmt(rc.get('fixed_q_pep'), 3)} / {_fmt(rc.get('fixed_q_contSC'), 3)}` |",
        f"| EMRinger Consensus / Local | `4.5775 / 2.6281` | `{_fmt(rc.get('emringer'), 4)} / {_fmt(rl.get('emringer'), 4)}` |",
        f"| **Primary Endpoint: Refined-Model Peptide Q** | **`0.6229`** | **`{_fmt(rc.get('refined_pep_q'), 4)}`** |",
        f"| Phenix `mtriage` `d_fsc` (Å) | `2.41` | `{_fmt(rc.get('mtriage_d_fsc'), 2)}` |",
        "",
        "---",
        "",
        "## 2. Handedness & Alignment Verification",
        "",
        "| Map Key | Set | Job | Box / px | Mirrored? | Hand Verdict |",
        "|---|---|---|---:|:---:|---|",
    ]
    for k, r in map_rows.items():
        if k.startswith("ref_"):
            continue
        lines.append(
            f"| `{k}` | {r['set']} | `{r['job']}` | {r['box']}³ / {_fmt(r['px_A'], 4)} Å | "
            f"{'**YES (z-flipped)**' if r['mirrored'] else 'No (right-handed)'} | {r['hand_verdict']} |"
        )

    def _map_table(sset: str, title: str):
        lines.extend([
            "",
            f"### {title}",
            "",
            "| Map | Sec A FSC 0.143 (Noise) ↓ | `mtriage` (Å) ↓ | `d_FSC_model` 0.143 ↓ | Fixed `Q_rec / Q_pep / Q_contSC` ↑ | EMRinger ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask / CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / `w−f` |",
            "|---|---:|---:|---:|---|---:|---:|---|---:|---|",
        ])
        ref_k = "ref_consensus" if sset == "consensus" else "ref_local"
        order = ([ref_k] if ref_k in map_rows else []) + [k for k, v in map_rows.items() if not k.startswith("ref_") and v["set"] == sset]
        for k in order:
            r = map_rows[k]
            tag = "**Published `EMD-24896`**" if k.startswith("ref_") else (f"**`{k}`**" if r.get("is_primary") else f"`{k}`")
            noise = f" ({r['secA_noise_fsc']:+.3f})" if r.get("secA_noise_fsc") is not None else ""
            rq_s = f"**{_fmt(r['refined_pep_q'], 4)}**" if r.get("refined_pep_q") is not None else "—"
            if r.get("refined_pep_q") is not None and not k.startswith("ref_") and rc.get("refined_pep_q"):
                d_q = r["refined_pep_q"] - rc["refined_pep_q"]
                rq_s += f" ({d_q:+.4f})"
            lines.append(
                f"| {tag} | {_fmt(r.get('secA_fsc_0143'), 3)}{noise} | {_fmt(r.get('mtriage_d_fsc'), 2)} | "
                f"{_fmt(r.get('dfsc_model_0143'), 3)} | "
                f"{_fmt(r.get('fixed_q_rec'), 3)} / {_fmt(r.get('fixed_q_pep'), 3)} / {_fmt(r.get('fixed_q_contSC'), 3)} | "
                f"{_fmt(r.get('emringer'), 2)} | {rq_s} | "
                f"{_fmt(r.get('rsr_cc_mask'), 2)} / {_fmt(r.get('rsr_cc_pep'), 2)} | "
                f"{_fmt(r.get('rsr_err_pep'), 2)} / {_fmt(r.get('rsr_diff_vs_pub'), 2)} | "
                f"{_fmt(r.get('rsr_molprobity'), 2)} / {_fmt(r.get('rsr_w_minus_f'), 3)} |"
            )

    lines.extend(["", "---", "", "## 3. Head-to-Head Map Quality"])
    _map_table("consensus", "A. Consensus Full-Complex Maps")
    _map_table("local", "B. Receptor-Focused Local Maps (`/R+/A`)")

    # Cross-experiment reference baselines (from EXPT_MON/eval_rep1/REPORT.md)
    lines.extend([
        "",
        "---",
        "",
        "## 4. Reference Baselines (Same Ruler, `EXPT_MON/eval_rep1`)",
        "",
        "| Prior Benchmark Arm | Cons Sec A FSC (Å) ↓ | Local Sec A FSC (Å) ↓ | Cons Refined Pep Q ↑ | **Local Refined Pep Q (Primary)** ↑ | Local `Q_rec` ↑ | Local EMRinger ↑ | Active h / CS GPU-h |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        "| Published `EMD-24896` | 2.469 | 2.720 | 0.6229 | 0.6229 | 0.675 | 2.63 | — |",
        "| `EXPT_1_AG arm2` (Lib ON, no Mon, mirrored) | 2.314 | 2.689 | 0.6723 | 0.6879 | 0.740 | 2.23 | 42.9 / 51.7 |",
        "| `e1_arm2m_rep1` (Lib ON + Mon) | **2.306** | **2.546** | **0.6734** | 0.6808 | **0.744** | **3.31** | 35.0 / 52.7 |",
        "| `e2_arm2m_rep1` (Lib OFF + Mon) | 2.798 | 3.034 | 0.6699 | **0.7074** | 0.704 | 2.41 (`3.01` unsub) | 39.7 / 54.3 |",
        "| `e2x_rep1` (Lib OFF + Mon + Explicit Adds) | 2.837 | 3.232* (`2.79` mtriage) | 0.5515 | 0.6451 | 0.700 | 2.74 | 29.7 / 34.4 |",
    ])

    # Section 5: Delivered De Novo Atomic Models vs 7S8L (if any!)
    if own_vs:
        lines.extend([
            "",
            "---",
            "",
            "## 5. Delivered *De Novo* Atomic Models Benchmarked Directly Against `7S8L`",
            "",
            "| Model (`map`) | Chain (`mod→7S8L`) | Modeled / Ref Cα | In-Map Cα Median (Å) | In-Map Cα RMSD (Å) | Exact In-Register ≤ 2 Å | Backbone Trace ≤ 2 Å | Own-Model Q |",
            "|---|---|---:|---:|---:|---|---|---:|",
        ])
        for mkey, mv in sorted(own_vs.items()):
            q_rec = own_q.get(mkey, {})
            for cname, cv in mv.get("chains", {}).items():
                mc = cv.get("mod_chain", "?")
                rc_id = cv.get("ref_chain", "?")
                cq = (q_rec.get("q_chain") or {}).get(mc)
                tm_note = ""
                if cv.get("tm_core"):
                    tm_note = f" *(TM med {_fmt(cv['tm_core'].get('tm_ca_median_inmap_A'), 2)} Å)*"
                lines.append(
                    f"| `{mkey}` (`{mv.get('map_key')}`) | **{cname}** (`{mc}→{rc_id}`) | "
                    f"{cv.get('n_common_ca')}/{cv.get('n_ref_ca')} | {_fmt(cv.get('ca_median_inmap_A'), 2)}{tm_note} | "
                    f"{_fmt(cv.get('ca_rmsd_inmap_A'), 2)} | {cv.get('in_register_le_2A', '—')} | "
                    f"{cv.get('backbone_trace_le_2A', '—')} | {_fmt(cq, 3)} |"
                )

    # Section 6: Operational, Monitor, Validator & Audit Summary
    lines.extend([
        "",
        "---",
        "",
        "## 6. Operational, Telemetry, Monitor & Validator Summary",
        "",
    ])
    for rn in runs:
        rm = summary["run_meta"][rn]
        tok = rm.get("tokens") or {}
        tot_io = (tok.get("input_tokens", 0) + tok.get("output_tokens", 0)) / 1e3
        cache_m = tok.get("cache_read_input_tokens", 0) / 1e6
        lines.append(f"### `{rn}`")
        lines.append(
            f"- **Wall-clock:** `{rm['wall_h']} h` | **Models seen:** `{rm['models_seen']}` | "
            f"**CryoSPARC:** `{rm['cryosparc_jobs']}` jobs, `{rm['cryosparc_gpu_hours']}` GPU-h | "
            f"**Team tokens:** `{tot_io:.0f}k` (+`{cache_m:.1f}M` cache)"
        )
        if rm.get("monitor"):
            mm = rm["monitor"]
            lines.append(
                f"- **External Monitor:** `checkpoints={mm.get('checkpoints')}`, `compactions={mm.get('compactions_detected')}`, "
                f"`interventions={mm.get('interventions_acked')}/{mm.get('interventions_total')}`, "
                f"`calls={mm.get('monitor_calls')}`, `models={mm.get('monitor_models_seen')}`"
            )
        if rm.get("validator"):
            vm = rm["validator"]
            lines.append(
                f"- **Per-Task Validators:** `validations={vm.get('validations_total')}`, "
                f"`accepted_first_try={vm.get('accepted_first_try')}`, `interim={vm.get('interim_accepted')}`, "
                f"`revisions_requested={vm.get('revisions_requested')}`, `accepted_after_rev={vm.get('accepted_after_revision')}`, "
                f"`escalated={vm.get('escalated_unresolved')}`, `det_failures={vm.get('deterministic_failures')}`, "
                f"`errors={vm.get('errors')}`, `calls={vm.get('validator_calls')}`, `models={vm.get('validator_models_seen')}`"
            )
        if rm.get("explicit_adds"):
            ea = rm["explicit_adds"]
            lines.append(f"- **External Tools Stage Coverage:** `{ea.get('stage_coverage')}` | counts: `{ea.get('external_tool_call_counts')}`")
        if rm.get("audit_checks"):
            lines.append(f"- **Audit Checks:** `{rm['audit_checks']}`")
        lines.append("")

    (eval_dir / "REPORT.md").write_text("\n".join(lines) + "\n")
    print(f"WROTE {eval_dir / 'REPORT.md'} and {out_dir / 'summary_all.json'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", required=True)
    ap.add_argument("--eval-dir", type=Path, required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ns = ap.parse_args()
    build_report(ns.experiment, ns.eval_dir, ns.runs)


if __name__ == "__main__":
    main()
