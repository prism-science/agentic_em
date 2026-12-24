# Experiment 3 (`EXPT_1_AG`) — Antigravity CLI (`agy`) + Gemini 4 Neon (High) Screen

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_2](../02_EXPT_2_no_guidance/README.md) · [Next: EXPT_MON →](../04_EXPT_MON_external_monitor/README.md)

## Research Question
How does **Antigravity CLI (`agy 1.5.25`) + `gemini-4-neon-high`** compare head-to-head against **`EXPT_1` (Claude Code + `claude-opus-5-5`)** when holding the dataset, 3 team structures, CryoSPARC environment, 122-unit guidance library, and evaluation pipeline completely fixed?

## Experimental Setup
- **Controlled Swap:** Replaced Claude Code `2.1.316` + `claude-opus-5-5` with **`agy 1.5.25` + `gemini-4-neon-high`** (joint CLI + model screen; adapters documented in [`MODEL_SWAP.md`](docs/MODEL_SWAP.md) and [`DEVIATIONS.md`](docs/DEVIATIONS.md)).
- **Held Fixed:** Exact same EMPIAR-10853 preprocessed micrographs (`P4-W1`), byte-identical 122-unit guidance library (`sha 1fc44f5cdc30`), same `arm1`/`arm2`/`arm3` team structures, same evaluation pipeline (`239/240` published `EMD-24896` control metrics match `EXPT_1` to `0.0000`).

---

## Headline Results: `EXPT_1_AG` vs `EXPT_1` (`n = 1` per cell)

| Metric | Published `EMD-24896` | `EXPT_1` arm1 | `EXPT_1_AG` arm1 | `EXPT_1` arm2 | `EXPT_1_AG` arm2 | `EXPT_1` arm3 | `EXPT_1_AG` arm3 | Paired Win |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Delivered hand | Right | Mirrored | **Right** | **Right** | Mirrored | Right | Right | Tie (1 mirrored each) |
| Unbinned `0.91 Å/px`? | Yes | Yes | No (`1.14`) | No (`1.14`) | **Yes** | No (`1.14`) | **Yes** | **AG 2–1** |
| **Consensus Sec A FSC (Å)** ↓ | 2.469 | 2.373 | **2.355** | 2.436 | **2.314** | 2.340 | **2.298** | **AG 3–0** |
| **Local `/R+/A` FSC (Å)** ↓ | 2.720 | 2.619 | **2.615** | **2.679** | 2.689 | **2.506** | 2.531 | EXPT_1 2–1 |
| **Refined Peptide Q (cons)** ↑ | 0.623 | 0.620 | **0.659** | 0.575 | **0.672** | **0.675** | 0.671 | **AG 2–1** |
| **Refined Peptide Q (local)** ↑ | 0.623 | 0.653 | **0.680** | 0.656 | **0.688** | **0.711** | 0.691 | **AG 2–1** *(E1 arm3 top)* |
| **Fixed Contact SC Q (local)** ↑ | 0.642 | 0.614 | **0.771** | 0.553 | **0.774** | 0.649 | **0.776** | **AG 3–0** |
| **Rosenthal–Henderson B (Å²)** ↓ | — | 105.9 | **91.1** | 119.2 | **91.5** | 93.9 | **86.2** | **AG 3–0** |
| GPU-h to ≥ published Q ↓ | — | 24.9 | **22.3** | 39.9 | **27.8** | 37.2 | **24.8** | **AG 3–0** |
| **Total CryoSPARC GPU-h** ↓ | — | 46.6 | **44.8** | 75.7 | **51.7** | 63.1 | **55.4** | **AG 3–0 (−18%)** |
| Total wall hours ↓ | — | 41.7 | **25.3** | 69.9 | **42.9** | 66.0 | **47.7** | **AG 3–0** |
| Total tokens (M) | — | **38.5** | 88.1 | 93.0 | **78.0** | **73.7** | 123.1 | EXPT_1 2–1 |
| Section 6 Claims Verdict | — | Artifact | Artifact | No claim | Artifact | **Ambiguous (6/7)** | Artifact | **EXPT_1 arm3** |

### Key Takeaways
1. **`EXPT_1_AG` swept `EXPT_1` 3–0 on global map quality and compute efficiency:** Better consensus FSC (`2.30–2.36 Å`), cleaner per-particle B-factors (`86–92 Å²`), faster time-to-published-quality (`12–25 h`), `18%` fewer GPU-hours, zero crashes, and zero account pauses.
2. **Inside `EXPT_1_AG`:** `arm3` achieved the best overall map (`2.298 Å`, `86.2 Å²` B-factor, `0.691` local Q); `arm1` was remarkably fast (`25.3 h`, `89%` GPU utilization, beat published Q on its very first NU-refinement at `12.1 h`); `arm2` used the fewest tokens (`78M`) and highest orientation isotropy (`SCF 0.848`), **but delivered mirrored maps**.
3. **Two persistent frontier-model failure modes motivated Experiment 4 (`EXPT_MON`):**
   - **Handedness:** 1 of 3 arms in *both* `EXPT_1` (`arm1`) and `EXPT_1_AG` (`arm2`) forgot to check/flip handedness before hand-in.
   - **Small-pocket focused `class_3D` overfitting:** All three `EXPT_1_AG` arms claimed 4 cortistatin-14 binding states, yet moving their focus masks into **empty solvent** produced `15.5–18.6×` RMS noise differences (`0.91–1.15×` signal/control, failing all pre-registered tests).

---

## Core Figures

### Head-to-Head: `EXPT_1` (Opus 5.5) vs `EXPT_1_AG` (Gemini 4 Neon High)
![EXPT_1 vs EXPT_1_AG](eval/figs/compare/expt1_vs_expt1ag.png)

### Efficiency Frontier & Section 6 Pre-Registered Claims Scorecard
![Overall Compare](eval/figs/compare/overall_compare.png)
![EXPT_1_AG Claims Scorecard](eval/figs/claims/scorecard.png)

*Additional figures in [`eval/figs/`](eval/figs/):* [`overall`](eval/figs/overall/overall.png), [`peptide_q`](eval/figs/peptide/peptide_q.png), [`consensus`](eval/figs/consensus/consensus.png), [`local`](eval/figs/local/local.png), [`locres_local_capped`](eval/figs/locres_local_capped/locres_local_capped.png), [`bfactor`](eval/figs/particles/bfactor.png), [`orientations`](eval/figs/particles/orientations.png), [`gpu_use`](eval/figs/compute/gpu_use.png), [`claims`](eval/figs/claims/claims.png).

---

## Deep-Dive Reports, Agent Logs & Code
- **Full comparison report:** [`docs/COMPARISON.md`](docs/COMPARISON.md) · [`eval/compare/compare.md`](eval/compare/compare.md) · [`scores_compare.tsv`](eval/compare/scores_compare.tsv)
- **Design & protocol docs:** [`docs/BRIEF.md`](docs/BRIEF.md), [`docs/MODEL_SWAP.md`](docs/MODEL_SWAP.md), [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md), [`docs/baseline/BASELINE.md`](docs/baseline/BASELINE.md)
- **Section reports:** [`eval/NOTES.md`](eval/NOTES.md), [`sectionA_fsc.md`](eval/out/sectionA_fsc.md), [`section2_rsr.md`](eval/out/section2_rsr.md), [`section5.md`](eval/out/section5.md), [`section6.md`](eval/out/section6.md), [`section7.md`](eval/out/section7.md), [`section8.md`](eval/out/section8.md), [`section9.md`](eval/out/section9.md)
- **Agents' own processing logs:**
  - `arm1_rep1`: [`README.md`](agent_deliverables/arm1_rep1/README.md) · [`route.md`](agent_deliverables/arm1_rep1/route.md) · [`notebook.md`](agent_deliverables/arm1_rep1/notebook.md)
  - `arm2_rep1`: [`README.md`](agent_deliverables/arm2_rep1/README.md) · [`route.md`](agent_deliverables/arm2_rep1/route.md) · [`notebook.md`](agent_deliverables/arm2_rep1/notebook.md)
  - `arm3_rep1`: [`README.md`](agent_deliverables/arm3_rep1/README.md) · [`route.md`](agent_deliverables/arm3_rep1/route.md) · [`notebook.md`](agent_deliverables/arm3_rep1/notebook.md)
- **Exact code & library snapshot:** [`harness/`](harness/), [`guidance_library/`](guidance_library/), [`eval/scripts/`](eval/scripts/)
