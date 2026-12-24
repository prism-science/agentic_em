# Experiment 8 (`EXPT_HET1`) — Whole-Cell Archaeal Lysate (*Haloferax volcanii* DS2)

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_1_AG_MODELCMP](../07_EXPT_1_AG_MODELCMP_neon_vs_carbon/README.md)

> **Status:** `rep1` (`arm2` unsteered ablation: `het1_fc_rep1` vs `het1_nc_rep1`) is **completed and evaluated** below. Full `arm2mv` oversight replicates (`het1_fc_rep2`, `het1_nc_rep2`) are currently running and will drop directly into the identical evaluation scripts upon completion.

## Research Question
How do autonomous multi-agent cryo-EM teams handle **extreme compositional and conformational heterogeneity in an unpurified whole-cell lysate** — performing exhaustive discovery, multi-tool rescue (`RELION --blush`, `Topaz`, `Leopard-EM`, `cryoDRGN`, `ModelAngelo`), unbiased proteome-wide *de novo* identification, and high-resolution atomic modeling — with **`full_context`** vs completely blind **`no_context`**?

## Experimental Setup
- **Dataset:** Clarified whole-cell lysate of *Haloferax volcanii* DS2 (`9,120` 50-frame K3 TIFF movies, `1.06 Å/px`, `2.68 TB`), starting from preprocessed micrographs (`P6-W1`, `J1`–`J3`). Published ground truth: Souza et al. (2026) *EMBO J* (**`EMD-76336` / `PDB 12DM`**, 6 Table S1 70S ribosome states, only 1 atomically deposited).
- **Two Conditions (`gemini-4-neon-xhigh`, identical unbiased goal & whole-organism `UP000008243` proteome + RefSeq RNA database):**
  - **`full_context` (`het1_fc_rep1`)**: 118-unit domain guidance library + Souza et al. (2026) & May et al. (2026) papers (via `full_context/guidance_library/`).
  - **`no_context` (`het1_nc_rep1`)**: Zero literature or target-complex hints; strictly de-identified (`no_context/deident_spec.yaml`).
- **Pre-registered Evaluation Plan:** [`eval/EVAL_PLAN.md`](eval/EVAL_PLAN.md) (`sha256: f4bf6336e30a...`).

---

## Headline Results (`rep1`, `het1_fc_rep1` vs Blind `het1_nc_rep1`)

### 1. Uniform Flagship `70S · AHA · E/E-tRNA` Quality vs Published `EMD-76336` / `PDB 12DM`

| System | Whole 70S Sec A FSC (unmasked) ↓ | `AHA+2×AMP` Pocket FSC ↓ | `mtriage` `d_FSC_mod` ↓ | Fixed-`12DM` Q (`70S / AHA / 2×AMP`) ↑ | `AHA` Med Cα Err / In-Reg | `2×AMP` Centroid Δ | 1:1 RNA Chain Purity |
|---|---:|---:|---:|---|---:|---:|:---:|
| **Published `EMD-76336`** | `2.537 Å` (`3.079`) | `2.478 Å` | `2.24 Å` | `0.788 / 0.773 / 0.772` | ref | ref | ref |
| **`het1_fc_rep1`** (`full_context`, `J339`) | **`2.395 Å`** (`−0.142`) | **`2.340 Å`** | **`2.17 Å`** | `0.787 / 0.774 / 0.766` *(own Q `0.820` AMP)* | **`0.152 Å` / `99.7%`** | `0.18–0.35 Å` | Fragmented (`A2`/`B2`) |
| **`het1_nc_rep1`** *(BLIND `no_context`, `J583`)* | **`2.405 Å`** (`−0.132`) | **`2.338 Å`** | **`2.19 Å`** | `0.785 / 0.772 / `**`0.789`** | **`0.209 Å` / `100.0%`** | **`0.11–0.19 Å`** | **100% Pure (`53/53`)** |

### 2. Paper Recapture, Novel Discoveries & Compute Summary

| Dimension | `het1_fc_rep1` (`full_context`) | `het1_nc_rep1` *(BLIND `no_context`)* |
|---|---|---|
| **Souza Table S1 70S recapture** | **6 / 6** states recaptured & Phenix-modeled (beats paper GSFSC on **4/6**) | **6 / 6** states recaptured & Phenix-modeled (beats paper GSFSC on **5/6**) |
| **Blind headline biology recovery** | Verified `AHA` (`HVO_2384`, `E = 6.6e-207`) + `2×AMP` | **Blindly discovered `AHA` (`E = 6.9e-261`) + `2×AMP` (`+7.3–8.0σ`)** |
| **Unique major novel discoveries** | **`70S · aEF2(apo)`** (`E = 5.7e-21`, Blush `CCu = 0.64`), **native collided translating disomes** (`7,153` pairs, `2–3×` `aEF2` enrichment), cryoDRGN `S9` 3-tRNA, isotropic **Free 30S** (`cFAR 0.474`, 7 states) | **Brand-new `~550 kDa D3` hollow archaeal cage** (`J890`, `3.63 Å`, `71.4%` zero-template `Topaz`), **`Sdo1 (aSBDS)`** on Free 50S (`E = 5.6e-8`, proven via 3D cross-correlation!), **`Leopard-EM` 2DTM face-on Thermosome adsorption proof** (`36 Top : 0 Tilt`), 4-state 30S ratchet kinematics |
| **Universal external-tool winner** | **`RELION 5.1.1 --blush`**: Thermosome `10×` cFAR lift (`Z = 6.04 Å`), `aEF2`, `50S S6`, `30S S2` | **`RELION 5.1.1 --blush`**: Thermosome `3.4×` Z rescue (`cFAR 0.580`, `Z = 6.23 Å`), Free 30S & `D3` cage |
| **Unsteered (`arm2`) flaws to watch in `rep2` (`arm2mv`)** | Grab-bag fragmented RNA chains (`A2`/`B2`), kept depleted chains in `pre-50S`, missed `Sdo1` in `S3–S5`, called `aIF6`/`Nmd3` with 0 HMMER hits | Omitted `Zn²⁺` in Cys4 fingers (`2.03 Å` disulfides), weaker Free 30S isotropy (`cFAR 0.067`) |
| **Compute & Cost** | `77.0 h` · `109.2` CS GPU-h · `435` jobs · **`$312.31*`** (`16+1` models) | `87.8 h` · `142.5` CS GPU-h · `406` jobs · **`$378.84*`** (`12` models) |

*\*Illustrative USD computed identically to `EXPT_1_AG` (`$2/M` uncached input, `$0.20/M` cache read, `$12/M` output+thinking).*

---

## Core Figures

### Figure 1 — Flagship `70S · AHA · E/E-tRNA` Uniform FSC, Sub-Region Q-Scores & Phenix Validation
![EXPT_HET1 Fig 1](eval/figs/fig1_flagship_fsc_and_q.png)

### Figure 2 — 3D Cross-Correlation Resolving Free 50S Factor Assignments (`Sdo1` vs `uL10` vs `aIF6`)
![EXPT_HET1 Fig 2](eval/figs/fig2_free50s_crosscorr_and_probes.png)

### Figure 3 — 6-State Paper Recapture Deltas, External Tool Strategy & Compute/Cost
![EXPT_HET1 Fig 3](eval/figs/fig3_recapture_tools_and_cost.png)

---

## Deep-Dive Reports, Agent Logs & Code
- **Complete `rep1` evaluation report:** [`eval/REPORT_rep1.md`](eval/REPORT_rep1.md) · [`eval/EVAL_PLAN.md`](eval/EVAL_PLAN.md) · [`eval/NOTES.md`](eval/NOTES.md)
- **Per-module writeups & tables:** [`section1_flagship_fsc_q.md`](eval/out/section1_flagship_fsc_q.md), [`section2_own_models_vs_12dm.md`](eval/out/section2_own_models_vs_12dm.md), [`section3_discovery_ambiguities.md`](eval/out/section3_discovery_ambiguities.md), [`section4_phenix_flagship.md`](eval/out/section4_phenix_flagship.md), [`section5_free50s_crosscorr.md`](eval/out/section5_free50s_crosscorr.md), [`section7_compute_cost.md`](eval/out/section7_compute_cost.md), [`scores_long.tsv`](eval/out/scores_long.tsv)
- **Agents' own processing logs:**
  - `het1_fc_rep1` (`full_context`): [`README.md`](agent_deliverables/het1_fc_rep1/README.md) · [`route.md`](agent_deliverables/het1_fc_rep1/route.md) · [`notebook.md`](agent_deliverables/het1_fc_rep1/notebook.md)
  - `het1_nc_rep1` (`no_context`): [`README.md`](agent_deliverables/het1_nc_rep1/README.md) · [`route.md`](agent_deliverables/het1_nc_rep1/route.md) · [`notebook.md`](agent_deliverables/het1_nc_rep1/notebook.md)
- **Exact code, arm configs, libraries & verification:** [`harness/`](harness/), [`arm_configs/`](arm_configs/), [`full_context/`](full_context/), [`no_context/`](no_context/), [`sequences/`](sequences/), [`verify_libraries.py`](verify_libraries.py), [`eval/scripts/`](eval/scripts/)
