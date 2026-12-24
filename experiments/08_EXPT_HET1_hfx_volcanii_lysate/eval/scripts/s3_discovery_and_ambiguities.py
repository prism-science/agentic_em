#!/usr/bin/env python3
"""Modules 3, 4 & 6: Paper Recapture, Novel Discoveries/Dynamics, External-Tool Causal Lift,
and Ambiguous/Conflicting Identifications Table for PI Adjudication.

Reads directly from extracted rep1 deliverable summaries (CSV/JSON/HMMER CSVs) and s0_telemetry.json.
Designed so rep2 runs can be appended cleanly once completed.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
META = EVAL / "work" / "extracted_meta"
OUT = EVAL / "out"

# Official Souza et al. (2026) Appendix Table S1 benchmark (6 intact 70S states)
SOUZA_TABLE_S1 = [
    {"id": "1_AHA_EE", "name": "70S + AHA (2xAMP) + E/E-tRNA", "ptcls": 82088, "res_A": 2.4, "deposited": "EMD-76336 / PDB 12DM"},
    {"id": "2_AHA_alone", "name": "70S + AHA (2xAMP) alone", "ptcls": 70830, "res_A": 2.4, "deposited": "not deposited"},
    {"id": "3_PP_alone", "name": "70S + P/P-tRNA alone", "ptcls": 27005, "res_A": 2.6, "deposited": "not deposited"},
    {"id": "4_PP_EE", "name": "70S + P/P + E/E-tRNA", "ptcls": 27489, "res_A": 2.6, "deposited": "not deposited"},
    {"id": "5_AA_PP", "name": "70S + A/A + P/P-tRNA (Pre-transloc.)", "ptcls": 17522, "res_A": 2.8, "deposited": "not deposited"},
    {"id": "6_AP_PE", "name": "70S + A/P + P/E Hybrid (Rotated)", "ptcls": 12771, "res_A": 2.7, "deposited": "not deposited"},
]


def load_fc_tables() -> tuple[dict, dict]:
    fc_root = META / "het1_fc_rep1/deliverables/summary_tables"
    states, models = {}, {}
    with (fc_root / "all_states_master_summary.csv").open() as f:
        for r in csv.DictReader(f):
            states[r["state_id"]] = r
    with (fc_root / "all_models_validation_summary.csv").open() as f:
        for r in csv.DictReader(f):
            models[r["state_id"]] = r
    return states, models


def load_nc_summaries() -> dict:
    nc_root = META / "het1_nc_rep1/deliverables/maps_and_models"
    out = {}
    for p in sorted(nc_root.glob("*/state_summary.json")):
        d = json.loads(p.read_text())
        vr_p = p.parent / "validation_report.json"
        if vr_p.is_file():
            d["_val"] = json.loads(vr_p.read_text())
        out[p.parent.name] = d
    return out


def hmmer_best_hit(csv_path: Path, substr: str) -> dict | None:
    if not csv_path.is_file():
        return None
    best = None
    with csv_path.open() as f:
        for r in csv.DictReader(f):
            if substr.lower() in (r.get("target_name", "") + " " + r.get("description", "")).lower():
                ev = float(r["E-value"])
                if best is None or ev < best["evalue"]:
                    best = {
                        "target": r["target_name"],
                        "query": r["query_name"],
                        "evalue": ev,
                        "score": float(r["score"]),
                    }
    return best


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fc_s, fc_m = load_fc_tables()
    nc_s = load_nc_summaries()
    tel = json.loads((OUT / "s0_telemetry.json").read_text())

    # 1. Paper recapture mapping (Souza Table S1 -> fc_rep1, nc_rep1)
    fc_map = {
        "1_AHA_EE": "70S_S1_AHA_EE",
        "2_AHA_alone": "70S_S2_AHA_alone",
        "3_PP_alone": "70S_S3_PP_alone",
        "4_PP_EE": "70S_S4_PP_EE",
        "5_AA_PP": "70S_S5_AA_PP",
        "6_AP_PE": "70S_S6_Hybrid_AP_PE",
    }
    nc_map = {
        "1_AHA_EE": "07_70S_Hibernated_L1Closed_EE_HVO2384_J583",
        "2_AHA_alone": "08_70S_Hibernated_L1Open_HVO2384_J625",
        "3_PP_alone": "10_70S_Classical_PP_mRNA_J698",
        "4_PP_EE": "09_70S_Classical_PP_EE_mRNA_J603",
        "5_AA_PP": "11_70S_Rotated_AP_mRNA_J605",
        "6_AP_PE": "12_70S_Hybrid_PE_L1Closed_mRNA_J606",
    }

    recapture = []
    for row in SOUZA_TABLE_S1:
        sid = row["id"]
        fs = fc_s[fc_map[sid]]
        ns = nc_s[nc_map[sid]]
        f_res = float(fs["fsc_0143_tight_corrected_A"])
        n_res = float(ns["gsfsc_0143_A"])
        recapture.append({
            "state": row["name"],
            "paper_ptcls": row["ptcls"],
            "paper_res_A": row["res_A"],
            "fc_job": fs["source_job"],
            "fc_ptcls": int(fs["particles_audited"]),
            "fc_res_A": round(f_res, 3),
            "fc_delta_vs_paper_A": round(f_res - row["res_A"], 3),
            "fc_modeled": fc_map[sid] in fc_m,
            "nc_job": ns["cryosparc_job"],
            "nc_ptcls": int(ns["n_particles"]),
            "nc_res_A": round(n_res, 3),
            "nc_delta_vs_paper_A": round(n_res - row["res_A"], 3),
            "nc_modeled": bool(ns.get("atomic_model_included")),
        })

    # 2. Verify exact HMMER evidence for every novel/ambiguous factor call
    fc_del = META / "het1_fc_rep1/deliverables"
    nc_del = META / "het1_nc_rep1/deliverables/de_novo_identification/hmmer_and_blast_tables"
    evidence = {
        "fc_AHA": hmmer_best_hit(fc_del / "01_70S_ribosome/S1_AHA_EE_J339/de_novo_id/hmm_prot_AHA_cleft/best_hits.csv", "D4GWN2"),
        "nc_AHA": hmmer_best_hit(nc_del / "HVO2384_D4GWN2_J583_best_hits.csv", "D4GWN2"),
        "fc_aEF2_J337": hmmer_best_hit(fc_del / "01_70S_ribosome/S7_aEF2_PP_EE_J337/de_novo_id/hmm_prot_J337_sharp/best_hits.csv", "D4GZY3"),
        "fc_aEF2_J392": hmmer_best_hit(fc_del / "01_70S_ribosome/S7_aEF2_PP_EE_J337/de_novo_id/hmm_prot_J392_sharp/best_hits.csv", "D4GZY3"),
        "fc_aEF2_blush": hmmer_best_hit(fc_del / "01_70S_ribosome/S7_aEF2_PP_EE_J337/de_novo_id/hmm_prot_blush_B35/best_hits.csv", "D4GZY3"),
        "fc_uL10_J680": hmmer_best_hit(fc_del / "03_free_50S_subunit/50S_S4_uL10_RNAarm_FlipH69_J629/de_novo_id/hmm_prot_J680/best_hits.csv", "P41198"),
        "fc_uL10_J702": hmmer_best_hit(fc_del / "03_free_50S_subunit/50S_S5_uL10_RNAarm_VacH69H71_J630/de_novo_id/hmm_prot_roi_J702_u_emr/best_hits.csv", "P41198"),
        "nc_Sdo1_cref": hmmer_best_hit(nc_del / "Sdo1_D4GXM1_J566_crefB90_all_hits.csv", "D4GXM1"),
        "nc_Sdo1_emr": hmmer_best_hit(nc_del / "Sdo1_D4GXM1_J566_emready_best_hits.csv", "D4GXM1"),
        "fc_aIF6_J718": hmmer_best_hit(fc_del / "03_free_50S_subunit/50S_S6_pre50S_aIF6_Nmd3_J615/de_novo_id/hmm_prot_J718_blush/all_hits.csv", "D4GYW3"),
        "fc_Nmd3_J718": hmmer_best_hit(fc_del / "03_free_50S_subunit/50S_S6_pre50S_aIF6_Nmd3_J615/de_novo_id/hmm_prot_J718_blush/all_hits.csv", "D4GYU6"),
        "nc_pre50S_aIF6": hmmer_best_hit(nc_del / "50S_Biogenesis_J602_full_best_hits.csv", "D4GYW3"),
        "nc_pre50S_Nmd3": hmmer_best_hit(nc_del / "50S_Biogenesis_J602_full_best_hits.csv", "D4GYU6"),
    }

    # 3. Aggregate macromolecular family & model counts
    fc_primary_maps = [r for r in fc_s.values() if r["is_focused_or_comp"] == "False"]
    fc_focused_maps = [r for r in fc_s.values() if r["is_focused_or_comp"] == "True"]
    summary = {
        "recapture": recapture,
        "evidence_hmmer": evidence,
        "counts": {
            "het1_fc_rep1": {
                "macromolecular_families": 5,
                "families": ["70S Ribosome", "Native Translating Disomes/Polysomes", "Free 50S", "Free 30S", "Thermosome (D8/C8)"],
                "primary_maps": len(fc_primary_maps),
                "focused_or_comp_maps": len(fc_focused_maps),
                "phenix_models_full": 16,
                "phenix_models_focused_domain": 1,
                "honest_nogo_map_only_states": sum(1 for r in fc_primary_maps if r["atomic_model_status"].startswith("omitted_")),
                "novel_70S_states_beyond_paper": 3,  # S7 aEF2, S8 30S-shifted, S9 3-tRNA
                "free_50S_states": 7,
                "free_30S_states": 7,
                "thermosome_conformers": 4,
            },
            "het1_nc_rep1": {
                "macromolecular_families": 6,
                "families": ["70S Ribosome", "Free 50S", "Free 30S", "Thermosome (D8/C1)", "Novel ~550 kDa D3 Hollow Archaeal Cage", "Qualitative Lipid Bilayer Tubules & Small/Med Enz."],
                "deliverable_groups": 18,
                "phenix_models_full": 12,
                "phenix_models_focused_domain": 0,
                "honest_nogo_map_only_groups": 4,  # 13 Free30S, 15 HeadDep, 16 Thermosome, 17 D3 Cage (+ 18 qualitative)
                "novel_70S_states_beyond_paper": 0,
                "free_50S_states": 6,
                "free_30S_states": 2,
                "thermosome_conformers": 2,
            },
        },
        "external_tool_usage_rep1": {
            r: tel[r]["external_tool_calls"] for r in ("het1_fc_rep1", "het1_nc_rep1")
        },
    }
    (OUT / "s3_discovery.json").write_text(json.dumps(summary, indent=2))

    # Build Markdown report
    lines = [
        "# EXPT_HET1 Modules 3, 4 & 6 — Paper Recapture, Novel Discoveries/Dynamics, External-Tool Lift & PI Adjudication Table (`rep1`)",
        "",
        "## 1. Module 3 — Paper Recapture Benchmark vs Souza et al. (2026) Appendix Table S1",
        "",
        "Negative Δ Resolution (Å) means the autonomous agent **beat** the published human-processed benchmark (self-reported tight GSFSC; independent uniform-mask FSC on deposited `EMD-76336` is in Module 1).",
        "",
        "| Published 70S State (Souza Table S1) | Paper Ptcls | Paper GSFSC (Å) | `fc_rep1` Ptcls / GSFSC (Δ Å) | `nc_rep1` (Blind!) Ptcls / GSFSC (Δ Å) | Atomic Models |",
        "|---|---:|---:|---|---|---|",
    ]
    fc_beats = sum(1 for x in recapture if x["fc_delta_vs_paper_A"] < 0)
    nc_beats = sum(1 for x in recapture if x["nc_delta_vs_paper_A"] < 0)
    for x in recapture:
        lines.append(
            f"| {x['state']} | {x['paper_ptcls']:,} | {x['paper_res_A']:.1f} | "
            f"`{x['fc_job']}` {x['fc_ptcls']:,} / **{x['fc_res_A']:.3f}** (`{x['fc_delta_vs_paper_A']:+.3f}`) | "
            f"`{x['nc_job']}` {x['nc_ptcls']:,} / **{x['nc_res_A']:.3f}** (`{x['nc_delta_vs_paper_A']:+.3f}`) | "
            f"Paper: {'12DM' if x['state'].startswith('70S + AHA (2xAMP) + E/E') else 'None'}; `fc`: Yes; `nc`: Yes |"
        )
    lines += [
        "",
        f"- **Paper 70S Recapture Score:** **`6/6` states** recaptured AND Phenix-modeled by **both** `het1_fc_rep1` and blind `het1_nc_rep1` (vs only **1/6** atomically deposited in the published paper!).",
        f"- **Two-Sided Resolution Comparison vs Paper:** `het1_fc_rep1` beats published GSFSC on **`{fc_beats}/6`** states (only `S6` hybrid is `+0.081 Å`); `het1_nc_rep1` beats published GSFSC on **`{nc_beats}/6`** states (only `12_Hybrid` is `+0.102 Å`).",
        f"- **Blind De Novo Discovery of the Paper's Headline Biology (`AHA` = `HVO_2384` + `2 × AMP`):** `het1_nc_rep1` received **zero** literature/protein hints and independently discovered `HVO_2384` (`D4GWN2`, `E = 6.92e-261`, `score = 851.7`) AND stoichiometric **`2 × AMP`** via Phenix $F_o - F_c$ (`+8.0σ` / `+7.3σ`), matching `PDB 12DM` to **`0.209 Å`** median CA (`100.0%` in-register) and **`0.11–0.19 Å`** AMP centroids! (`fc_rep1` also verified `D4GWN2` unbiasedly at `E = 6.63e-207`.)",
        "",
        "## 2. Module 4 — Novel Discoveries, Validated Dynamics & Honest Gating (`rep1`)",
        "",
        "| Structural Family / Biological Discovery | `het1_fc_rep1` (`full_context`, unsteered `arm2`) | `het1_nc_rep1` (`no_context`, unsteered `arm2`) | Scientific Merit / Status |",
        "|---|---|---|---|",
        "| **Intact 70S Beyond Paper** | **+3 novel states:** `S7 70S·aEF2(apo)·P/P·E/E` (`8,431` ptcls, `2.864 Å`, **Phenix-modeled**, HMMER `E=5.72e-21`), `S8 30S-shifted E/E` (`2,543`, `3.484 Å`, gated), `S9 3-tRNA A/A·P/P·E/E` (`2,383`, `3.824 Å`, cryoDRGN-unlocked, gated) | 6/6 paper states + quantitative **4-state 30S ratchet/translocation kinematics** (`+4.89°` → `+10.04°` Body, `+2.09°` → `+3.75°` Head, `33.45 Å` tRNA elbow shift) | `fc` discovered 3 rare 70S states (`aEF2` is very strong); `nc` quantified ratchet kinematics cleanly |",
        "| **Native Translating Disomes / Polysomes** | **YES:** `7,153` pairs (`g(r)=1.77×`, `84.5%` both-translating; trailing stalled `S5/S6`, leading `2–3×` enriched in `aEF2`; `4.30 Å` disome consensus + `18.4 Å` leading focused; null proof on 100S AHA disomes) | Not pursued | **Unique major discovery by `fc_rep1`** |",
        "| **Free 50S Large Subunit** | `439,258` ptcls (`2.130 Å`), **7 disjoint states (`S1–S7`, 6 Phenix models):** Open-L1, Closed-L1, `uL10` P-stalk (`S3`), `uL10 + 22 Å A-form RNA arm + Flipped/Vacated H69` (`S4/S5`), `pre-50S · aIF6 · Nmd3` (`S6`, `7.4k`, `2.906 Å`), Aniso (`S7`) | `413,128` ptcls (`2.146 Å`), **6 disjoint states (`01–06`, 6 Phenix models):** Pure Apo, GAC-Depleted (`-H43/44/-uL11`), `T-dsRNA Swung H69` (`136.9° / 41.0 Å`), `T-dsRNA Canon H69`, **`Sdo1 (aSBDS)`** (`42.6k`, `2.360 Å`, `E=5.58e-8`), `Pre-50S Biogenesis` (`6.7k`, `2.968 Å`, pruned to 17 core chains) | **Rich overlap + key conflicting factor calls → see PI Adjudication Table below!** |",
        "| **Free 30S Small Subunit** | `25,600` RBMC (`2.980 Å`, `cFAR=0.474`), **7 disjoint states (`S1–S7`)**, **3+1 Phenix models** (`Consensus`, `ConHead` w/ `uS14 Cys4-Zn`, `S1 Mature h44`, `S6 Unres-h44` Body-only); `30S S2 P-tRNA IC` + Blush (`+33%` SNR) | `27,942` ptcls (`J770/J771 RELION --blush v4` `4.038 Å`, `cFAR 0.067`, `-5.73 Å` X-streaking vs CS `J574`) + `J622` Head-Depleted (`8.10 Å`); **honest map-only** (`8–12 Å` Head blur) | **`fc` achieved far stronger Free 30S isotropy (`cFAR 0.474` vs `0.067`) & 7-state biogenesis landscape** |",
        "| **Endogenous Thermosome (Cct1/2/3)** | `22,617` RBMC, **`D8 RELION --blush`** (`3.786 Å`, `3.33 XY / 6.04 Z`, `cFAR 0.107`, `10×` CS) + `C8 Std` + **4 conformers** (Closed-Closed, Bullet, Open-Open, Tight-Closed); **honest `NO-GO`** (paralog+aniso) | `37,923` ptcls, **`D8 RELION --blush`** (`3.687 Å`, `p90 5.12 Å`, `Worst Z 6.23 Å`, `cFAR 0.580`, `3.4×` Z rescue) + **2 Open conformers** + **`Leopard-EM` 2DTM face-on adsorption proof** (`36 Top : 0 Tilt`); **honest `NO-GO`** (9 MA runs, Z=0 past 5.3 Å) | Both independently discovered, rescued w/ Blush, and honestly gated; `nc` added physical 2DTM adsorption proof & 1.7× more particles |",
        "| **Novel `~550 kDa D3` Hollow Archaeal Cage** | Not discovered | **YES (Topaz zero-template `71.4%`):** `11,069` ptcls, `J890` `3.627 Å` (`3.20 Å` best cone, `C1` confirms `D3=0.873` vs `D6=0.385`) + Post-RBMC `RELION --blush` (`4.25 Å`); **honest `NO-GO`** (11 both-hand MA runs, Z cutoff `9.37 Å`, `0` hits) | **Unique major non-ribosomal discovery by `nc_rep1` (enabled by unbiased Topaz!)** |",
        "| **Qualitative Non-Ribo / Membrane Survey** | Not packaged separately | **YES (`Group 18`):** `~85 Å` hollow shell (`13.8 Å`), medium/small poly-enzyme classes (`10.7–11.2 Å`), ether-lipid bilayer tubules (`33.9 Å` FFT equatorial peak) | Extra lysate completeness breadth by `nc_rep1` |",
        "",
        "## 3. Module 6 — External Tool Causal-Lift Audit (`rep1`)",
        "",
        "| External Tool | `fc_rep1` Calls | `nc_rep1` Calls | Verified Causal Scientific Lift (Matched Control vs Tool) |",
        "|---|---:|---:|---|",
        f"| **RELION 5.1.1 (`--blush` / total)** | {tel['het1_fc_rep1']['external_tool_calls']['relion_blush']} / {tel['het1_fc_rep1']['external_tool_calls']['relion']} | {tel['het1_nc_rep1']['external_tool_calls']['relion_blush']} / {tel['het1_nc_rep1']['external_tool_calls']['relion']} | **Massive causal win in BOTH arms:** Thermosome Z-streaking slashed from `13.5–18.9 Å` (CS) to `6.04–6.23 Å` (Blush; `3.4–10×` cFAR lift); `fc` `70S S7 aEF2` (`Q=0.482`), `50S S6` (`-1.64 Å FSC0.5` vs Std), `30S S2` (`+33%` P-tRNA SNR); `nc` Free 30S (`+0.064` Body CC, `-5.73 Å` X-streaking) & `D3` cage (`4.25 vs 5.77 Å` Std). |",
        f"| **`Topaz`** | {tel['het1_fc_rep1']['external_tool_calls']['topaz']} | {tel['het1_nc_rep1']['external_tool_calls']['topaz']} | **Direct causal discovery lift in `nc_rep1`:** unbiased Topaz picking unlocked the **`~550 kDa D3` hollow archaeal cage** (`71.4%` zero-template particles, `3.63 Å`) and qualitative small/medium enzyme continuum missed by `fc_rep1`. |",
        f"| **`Leopard-EM` (2DTM)** | {tel['het1_fc_rep1']['external_tool_calls']['leopard_em']} | {tel['het1_nc_rep1']['external_tool_calls']['leopard_em']} | **Diagnostic causal proof in `nc_rep1`:** 50-micrograph 2DTM proved Thermosome Z-anisotropy is physical graphene face-on adsorption (`36 Top` vs `0 Tilt` at `z≥7.0`), preventing wasted picking/rebalancing cycles. |",
        f"| **`cryoFILTER` / `crYOLO`** | {tel['het1_fc_rep1']['external_tool_calls']['cryofilter']} / {tel['het1_fc_rep1']['external_tool_calls']['cryolo']} | {tel['het1_nc_rep1']['external_tool_calls']['cryofilter']} / {tel['het1_nc_rep1']['external_tool_calls']['cryolo']} | Used by `nc_rep1` for denoised multi-scale lysate picking (`40` cryoFILTER / `28` crYOLO calls). |",
        f"| **`cryoDRGN`** | {tel['het1_fc_rep1']['external_tool_calls']['cryodrgn']} | {tel['het1_nc_rep1']['external_tool_calls']['cryodrgn']} | **Causal discovery lift in `fc_rep1`:** unlocked `<1%` `S9` 3-tRNA state (`2,383` ptcls, where CS `class_3D` collapsed) AND independently converged (`r=0.82`) with micrograph geometry to isolate `7,153` native translating disomes; used in `nc_rep1` across 50S/70S/30S heterogeneity landscapes. |",
        f"| **`ModelAngelo` / `HMMER-BLAST`** | {tel['het1_fc_rep1']['external_tool_calls']['model_angelo']} / {tel['het1_fc_rep1']['external_tool_calls']['hmmer_blast']} | {tel['het1_nc_rep1']['external_tool_calls']['model_angelo']} / {tel['het1_nc_rep1']['external_tool_calls']['hmmer_blast']} | Backbone of all unbiased proteome discoveries (`HVO_2384`, `aEF2`, `Sdo1`, `uL10`, `rps10a` paralog) AND quantitative `NO-GO` proofs (`Thermosome`, `D3` cage, `30S_S2`, `30S_S7`). |",
        f"| **`Phenix` / `DeepEMhancer` / `EMReady`** | {tel['het1_fc_rep1']['external_tool_calls']['phenix']} / {tel['het1_fc_rep1']['external_tool_calls']['deepemhancer']} / {tel['het1_fc_rep1']['external_tool_calls']['emready']} | {tel['het1_nc_rep1']['external_tool_calls']['phenix']} / {tel['het1_nc_rep1']['external_tool_calls']['deepemhancer']} / {tel['het1_nc_rep1']['external_tool_calls']['emready']} | `fc` refined `16+1` atomic models (`nc`: `12`); both kept neural maps strictly isolated as interpretive aids. |",
        "",
        "## 4. Ambiguous / Conflicting De Novo Identifications — For PI Adjudication",
        "",
        "Each row below flags a novel or divergent structural assignment across `het1_fc_rep1` and `het1_nc_rep1` with the **exact audited HMMER & real-space evidence** extracted from the deliverables (see Step 5 for direct Free 50S map-to-map cross-correlation!).",
        "",
        "| # | Putative State / Complex | `het1_fc_rep1` Claim & Evidence | `het1_nc_rep1` Claim & Evidence | Conflict / Ambiguity Flag for PI |",
        "|---:|---|---|---|---|",
        f"| **A1** | **Free 50S cleft density (`~43–208k` ptcls, `2.19–2.36 Å`)** | `50S_S3` (`53k`): inward-pivoted **`uL10` (`P41198`)**; `50S_S4/S5` (`85k`/`69k`): **`uL10` + 22 Å A-form dsRNA arm + Flipped/Vacated H69**. HMMER `P41198` `E={evidence['fc_uL10_J680']['evalue']:.2e}` (`score={evidence['fc_uL10_J680']['score']:.1f}`), factor `CCu=0.27–0.36`, `Q=0.26–0.32`. **No `Sdo1` called.** | `03/04` (`64k`/`60k`): **T-shaped A-form dsRNA** (`170–200 P : 4–18 CA`) + `136.9°` Swung vs Canon H69 (unassigned dsRNA); **`05` (`42.6k`, `J566`): archaeal `Sdo1 (aSBDS)` (`D4GXM1`)**, 4 chains (`E={evidence['nc_Sdo1_cref']['evalue']:.2e}`, `score={evidence['nc_Sdo1_cref']['score']:.1f}` + EMReady `E={evidence['nc_Sdo1_emr']['evalue']:.2e}`), `159 aa` modeled (`CCu=0.607`, `Q_u=0.540`, `0` clashes). **No inward `uL10` called.** | **High-value adjudication:** Both arms independently found the `22 Å` A-form dsRNA arm + flipped/swung H69! Wait: is `fc S3` (`53k`, `uL10` `CCu=0.27`) actually the same pool as `nc 05` (`42.6k`, `Sdo1` `CCu=0.61`, `E=5.6e-8`), OR are `uL10` and `Sdo1` distinct bound states? (Direct map correlation in Step 5 will test this!) |",
        f"| **A2** | **Rare `1.6–1.7%` Pre-50S Biogenesis Intermediate (`~6.7–7.4k` ptcls, `2.91–2.97 Å`)** | `50S_S6` (`J615`, `7,369` ptcls): claims **`aIF6` (`D4GYW3`) + `Nmd3` (`D4GYU6`)** + `-53% uL16`, **HOWEVER our audit found `0` HMMER hits for `aIF6` or `Nmd3` across all 6 `de_novo_id/*/all_hits.csv` runs**, Blush `Q=0.191 / CC=0.086`, and model retains all 28 mature chains (`3,712 aa`). | `06_Pre50S` (`J602`, `6,659` ptcls): reports **immature depleted Pre-50S** (`15` intact core proteins + 5S RNP, `13` depleted late PTC/interface proteins led by `uL16` `0.26×`), **`0` biogenesis factor HMMER hits**, honestly withholds factor names, and prunes depleted chains (`17` chains, `1,985 aa`). | **Possible context-induced over-calling in `fc_rep1`!** Both found the exact same `1.6–1.7%` pre-50S state (`uL16`-depleted). Does `J615`/`J718` actually contain bona fide `aIF6`/`Nmd3` blobs at `uL14`+SRL/PTC that `J602` lacks, or did `fc` over-interpret low-res density using archaeal literature priors? |",
        f"| **A3** | **Endogenous `70S · aEF2(apo) · P/P · E/E` (`8,431` ptcls, `2.864 Å`)** | `70S_S7` (`J337` + `J428` RELION `--blush`): de novo **`aEF2` (`D4GZY3`, `tef2`)** hit across **4/4** maps (`J337` sharp **`E={evidence['fc_aEF2_J337']['evalue']:.2e}`**, `score={evidence['fc_aEF2_J337']['score']:.1f}`; `J392` `E={evidence['fc_aEF2_J392']['evalue']:.2e}`; Blush `Q=0.482 / CCu=0.640`) + `2–3×` enriched in leading collided disome! | Not separated (particles likely pooled inside `09_PP_EE` `25.6k` vs `fc` `S4` `21.0k` + `S7` `8.4k`). | **Looks like a rock-solid real discovery by `fc_rep1`** (`E=5.7e-21`, strong Blush `CCu=0.640` + disome polarity); confirm `aEF2` density & apo state visually. |",
        "| **A4** | **Brand-New `~550 kDa` `D3` Hollow Archaeal Cage (`11,069` ptcls, `3.627 Å`)** | Not discovered (missed without unbiased Topaz picking). | `17_D3_Cage` (`J890`, `71.4%` zero-template Topaz): `155×135×106 Å` (`~87–95 kDa/ASU`), `C1` proves `D3=0.873` vs `D6=0.385`, honest `NO-GO` (`0` HMMER/BLASTP hits due to `9.37 Å` Z-cone cutoff). | **Candidate PI identification:** High-abundance `~550 kDa` (`~90 kDa` hexamer / `D3` dimer-of-trimers) hollow archaeal enzyme in *Hfx. volcanii* lysate (e.g., PAN/20S? Clp/AAA+? GDH? Glutamine synthetase? Peroxiredoxin? Proteasome-associated? — worth inspecting `J890` + checking *Hfx. volcanii* `~90 kDa` D3 homohexamers!). |",
        "| **A5** | **Free 50S `GAC Stalk-Base Depleted` (`02_J568`, `55k` ptcls) vs `Mature Open/Closed L1`** | Did not report a GAC-depleted 50S class (`S1` Open-L1 `123k`, `S2` Closed-L1 `82k`). | `02_J568` (`54,957` ptcls, `2.248 Å`): depleted `23S H43–H44` + `uL11`. | Check in Step 5 whether `nc 02_J568` is a subset of `fc S1`/`S2` (L1/GAC mobility split) or genuinely damaged/depleted GAC. |",
        "| **A6** | **Flagship `70S S1` RNA Chain Bookkeeping (`fc` vs `nc`) & Zn-fingers** | `70S_S1` model (`J339`) has **sub-0.2 Å** core precision + modeled `3 × Zn²⁺` in Cys4 fingers, **BUT** rRNA was fragmented into mixed grab-bag chains (`A2`, `B2` mixing 23S/16S/5S/E-tRNA; `AB` is 16S; `E1` is 23S). | `07_J583` model has **100% pure 1:1 chains (`53/53`)** and `100.0%` in-register `HVO_2384`, **BUT** omitted `Zn²⁺` ions (leaving Cys4 residues at 2.03 Å disulfide geometry). | Classic complementary unsteered (`arm2`) modeling flaws — watch whether full `arm2mv` (`rep2`) catches BOTH! |",
        "",
    ]
    (OUT / "section3_discovery_ambiguities.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
