#!/usr/bin/env python3
"""Compile unified EXPT_HET1 preliminary evaluation report (REPORT_rep1.md) from all module outputs."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
OUT = EVAL / "out"
FIGS = EVAL / "figs"


def main():
    s0 = json.loads((OUT / "s0_telemetry.json").read_text())
    s1 = json.loads((OUT / "s1_flagship_fsc_q.json").read_text())
    s2 = json.loads((OUT / "s2_own_models_vs_12dm.json").read_text())
    s3 = json.loads((OUT / "s3_discovery.json").read_text())
    s4 = json.loads((OUT / "s4_phenix_flagship.json").read_text()) if (OUT / "s4_phenix_flagship.json").is_file() else {}
    s5 = json.loads((OUT / "s5_free50s_crosscorr.json").read_text())

    sec1 = (OUT / "section1_flagship_fsc_q.md").read_text().strip()
    sec2 = (OUT / "section2_own_models_vs_12dm.md").read_text().strip()
    sec3 = (OUT / "section3_discovery_ambiguities.md").read_text().strip()
    sec4 = (OUT / "section4_phenix_flagship.md").read_text().strip() if (OUT / "section4_phenix_flagship.md").is_file() else "_Pending `s4_phenix_flagship.py`_"
    sec5 = (OUT / "section5_free50s_crosscorr.md").read_text().strip()
    sec7 = (OUT / "section7_compute_cost.md").read_text().strip()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    pub_fsc = s1["published"]["fsc_whole_70S"]["corrected_0143_dip_rule"]
    fc_fsc = s1["het1_fc_rep1"]["fsc_whole_70S"]["corrected_0143_dip_rule"]
    nc_fsc = s1["het1_nc_rep1"]["fsc_whole_70S"]["corrected_0143_dip_rule"]

    lines = [
        "# EXPT_HET1 — Preliminary `rep1` Evaluation Report (*Haloferax volcanii* DS2 Whole-Cell Lysate)",
        "",
        f"**Generated:** {now} | **Pre-registered plan:** [`EVAL_PLAN.md`](./EVAL_PLAN.md) (`sha256: f4bf6336e30a...`)  ",
        "**Factorial Cell Covered Here:** `rep1` (`arm2` unsteered ablation after min 50): **`het1_fc_rep1`** (`full_context`) vs **`het1_nc_rep1`** (`no_context`) against published Souza et al. (2026) ground truth (**`EMD-76336` + `PDB 12DM`**). Full `arm2mv` replicates (`het1_fc_rep2`, `het1_nc_rep2`) are currently running and drop directly into these identical scripts upon hand-in.",
        "",
        "## Executive Summary (Headline Findings)",
        "",
        f"1. **Both Agents Beat Published `EMD-76336` on the Identical Uniform Ruler:** Using ONE shared `PDB 12DM` soft mask (`EXPT_1` Section A rule), **`het1_fc_rep1` (`{fc_fsc:.3f} Å`, `{fc_fsc - pub_fsc:+.3f} Å`)** and completely blind **`het1_nc_rep1` (`{nc_fsc:.3f} Å`, `{nc_fsc - pub_fsc:+.3f} Å`)** both outperform published **`EMD-76336` (`{pub_fsc:.3f} Å`)** on whole 70S, unmasked FSC, AND the `AHA + 2×AMP` pocket (`2.340 / 2.338 Å` vs `2.478 Å`). Both match or exceed published fixed-`12DM` Pintilie Q-scores (`nc` reaches `0.7891` on `2×AMP` vs `0.7716` published; `fc` own-model raw Q reaches `0.7905` / `0.7980` AHA / `0.8196` `2×AMP`).",
        "2. **Blind De Novo Recovery of Headline Biology (`6/6` Paper States Modeled):** Without any literature or protein hints, `het1_nc_rep1` rediscovered `AHA` (`HVO_2384` / `D4GWN2`, `E = 6.92e-261`) and both stoichiometric `AMP` ligands (`+7.3–8.0σ` $F_o - F_c$) to **`0.209 Å` median CA (`100.0%` in-register)** and **`0.11–0.19 Å` AMP centroid error** vs `PDB 12DM`. Both arms recaptured AND Phenix-modeled **`6/6`** Souza et al. Table S1 70S states (vs only `1/6` atomically deposited in the paper), beating published GSFSC on `4/6` (`fc`) and `5/6` (`nc`) states.",
        "3. **3D Map Cross-Correlation Resolves the Free 50S Factor Conflict:** Direct alignment of all 12 Free 50S maps proves `fc_S3/S4/S5` correspond 1-to-1 with `nc_05/04/03` (factor-shell `r = 0.957 / 0.995 / 0.998`; difference-map `r = 0.832 / 0.935 / 0.940`). `fc`'s called `uL10` (`L0`) is already present at `0.67–0.70` in pure Apo (`Δ = +0.02..+0.06`), whereas `nc`'s `Sdo1` (`aSBDS`, `D4GXM1`, `78.3 Å` away) jumps from `0.03` in Apo to **`0.35–0.56` inside `fc`'s own `S3/S4/S5` maps** (`0.67` in `nc_05`) — proving `nc` discovered `Sdo1` while `fc` missed it. Conversely, in the rare `1.6–1.7%` pre-50S intermediate, BOTH `fc_S6` and `nc_06` contain strong **`+0.59`** excess density right in the `uL14`/SRL (`aIF6`) shell (`3,002` and `2,789` voxels `> +0.15`), though `fc` had `0` whole-proteome HMMER hits for `aIF6`/`Nmd3` and failed to prune depleted `uL16` from its model, whereas `nc_06` isolated an earlier `uL16`-depleted state (`0.39` vs `0.51`) and cleanly pruned 13 depleted chains.",
        "4. **Complementary Novel Discoveries Driven by Context vs External Tool Choice:**",
        "   - **`full_context` (`het1_fc_rep1`, `\$312.31`, `77.0 h`):** Unique discoveries of **`70S · aEF2(apo)`** (`D4GZY3`, `E = 5.72e-21`, Blush `CCu = 0.640`), **native collided translating disomes/polysomes** (`7,153` pairs, leading 70S `2–3×` enriched in `aEF2`), cryoDRGN-unlocked `S9` 3-tRNA (`2,383` ptcls), and isotropic **Free 30S** (`cFAR = 0.474`, 7 states, `3+1` models).",
        "   - **`no_context` (`het1_nc_rep1`, `\$378.84`, `87.8 h`):** Heavier unbiased discovery tooling (`Topaz` 58 calls, `Leopard-EM` 51, `cryoFILTER` 40, `crYOLO` 28) unlocked the **brand-new `~550 kDa D3` hollow archaeal cage** (`J890`, `3.627 Å`, `71.4%` zero-template Topaz), **archaeal `Sdo1 (aSBDS)`** on Free 50S, `Leopard-EM` 2DTM physical face-on Thermosome adsorption proof (`36 Top : 0 Tilt`), `100%` pure `1:1` RNA chain bookkeeping on `70S` (catching `fc`'s fragmented grab-bag chains `A2`/`B2`), and quantitative 4-state 30S translocation ratchet kinematics.",
        "   - **Universal External-Tool Winner (`RELION 5.1.1 --blush`):** Delivered massive causal isotropy gains in BOTH arms (`3.4–10×` Thermosome cFAR lift, cutting Z-streaking from `13.5–18.9 Å` down to `6.04–6.23 Å`).",
        "5. **Complementary Unsteered (`arm2`) Modeling Flaws to Watch in Full `arm2mv` (`rep2`):** `fc_rep1` had fragmented/mixed grab-bag RNA chains (`A2`, `B2`, mislabeled `AB`/`E1`) on `70S_S1` and kept depleted proteins in `50S_S6`; `nc_rep1` omitted `Zn²⁺` in Cys4 fingers (leaving `2.03 Å` disulfides) and achieved weaker Free 30S isotropy (`cFAR 0.067`).",
        "",
        "## Figures",
        "- [`figs/fig1_flagship_fsc_and_q.pdf`](./figs/fig1_flagship_fsc_and_q.pdf) ([PNG](./figs/fig1_flagship_fsc_and_q.png)) — Uniform Section A FSC, sub-region Pintilie Q-scores, and Phenix 2.3 validation.",
        "- [`figs/fig2_free50s_crosscorr_and_probes.pdf`](./figs/fig2_free50s_crosscorr_and_probes.pdf) ([PNG](./figs/fig2_free50s_crosscorr_and_probes.png)) — 5×5 Free 50S difference-map cross-correlation and 12-map site-occupancy probe (`uL10` vs `Sdo1` vs `H69` vs `aIF6`).",
        "- [`figs/fig3_recapture_tools_and_cost.pdf`](./figs/fig3_recapture_tools_and_cost.pdf) ([PNG](./figs/fig3_recapture_tools_and_cost.png)) — 6-state Souza et al. recapture deltas, external tool strategy, and compute/API cost.",
        "",
        "---",
        "",
        sec1,
        "",
        "---",
        "",
        sec4,
        "",
        "---",
        "",
        sec2,
        "",
        "---",
        "",
        sec3,
        "",
        "---",
        "",
        sec5,
        "",
        "---",
        "",
        sec7,
        "",
    ]
    out_p = EVAL / "REPORT_rep1.md"
    out_p.write_text("\n".join(lines))
    print(f"Wrote {out_p} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
