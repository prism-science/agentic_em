# Experiment 2 (`EXPT_2`) — Removing the Guidance Library (De-Identified Benchmark)

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_1](../01_EXPT_1_team_structures/README.md) · [Next: EXPT_1_AG →](../03_EXPT_1_AG_gemini_screen/README.md)

## Research Question
How much of `EXPT_1`'s performance came from the **curated 122-unit domain guidance library** versus the autonomous agents' native cryo-EM reasoning?

## Experimental Setup
- **Single Variable Changed:** Removed the guidance library completely (**Library OFF**) and **strictly de-identified** the dataset (stripped accession `EMPIAR-10853`, PDB `7S8L`, EMD `24896`, paper, and protein names; provided only raw chain FASTA sequences and microscope imaging parameters). Closed the CryoSPARC `exec_path` egress loophole discovered during Phase 0 reconnaissance ([`RECON.md`](harness/RECON.md)).
- **Everything Else Fixed:** Same dataset, same 3 arm structures (`arm1`, `arm2`, `arm3`), same `claude-opus-5-5` model, same evaluation pipeline (internal control `EMD-24896` reproduces to `Δ = 0.0000` across all metrics).
- **Evaluated Runs (`n = 1` per arm):** `arm1_rep1`, `arm2_rep1`, and `arm3_rep3` (three `arm3` replicates were run, showing substantial stochasticity: `19.7 h`, `33.6 h`, and `53.5 h`).

---

## Headline Results: `EXPT_1` (Library ON) → `EXPT_2` (Library OFF)

| Metric | `arm1` (E1 → E2) | `arm2` (E1 → E2) | `arm3` (E1 → E2*) |
|---|---:|---:|---:|
| **Consensus Sec A FSC 0.143 (Å)** ↓ | `2.37 → 3.09` (+0.72) | `2.44 → 2.96` (+0.52) | `2.34 → 2.77` (+0.43) |
| **Local `/R+/A` FSC 0.143 (Å)** ↓ | `2.62 → 3.25` (+0.63) | `2.68 → 3.21` (+0.54) | `2.51 → 3.61` (+1.10) |
| **Refined Peptide Q — consensus** ↑ | `0.620 → 0.592` (−0.028) | `0.575 → 0.551` (−0.024) | `0.675 → 0.615` (−0.060) |
| **Refined Peptide Q — local (PRIMARY)** ↑ | `0.653 → 0.591` (−0.062) | `0.656 → 0.658` (**+0.002**) | `0.711 → 0.542` (−0.169) |
| Consensus EMRinger ↑ | `4.02 → 3.31` (−0.72) | `4.11 → 3.69` (−0.43) | `3.53 → 3.31` (−0.22) |
| Final consensus particles | `1.62M → 0.78M` (0.48×) | `1.73M → 0.87M` (0.50×) | `2.26M → 1.73M` (0.77×) |
| **Rosenthal–Henderson B-factor (Å²)** ↓ | `105.9 → 321.7` (**3.0×**) | `119.2 → 187.8` (**1.6×**) | `93.9 → 324.4` (**3.5×**) |
| Active h / GPU-h / API USD | `14.9 h / 22.6 / $12` | `21.4 h / 34.6 / $57` | `31.3 h / 47.9 / $55` |
| Section 6 Claims Verdict | Artifact | Artifact *(passes cross-arm transfer!)* | Artifact |

*\*EXPT_2 `arm3` evaluated run is `arm3_rep3`. Published `EMD-24896` baseline = `2.469 Å` consensus, `0.623` refined peptide Q.*

### Key Takeaways
1. **Removing the guidance library caused a consistent, cross-architecture drop:** Not a single `EXPT_2` arm matched its `EXPT_1` counterpart on global resolution (losses of `+0.43` to `+0.72 Å`).
2. **Both fewer particles AND worse per-particle information:** Particle stacks shrank to `48–77%` of `EXPT_1`, and B-factors worsened `1.6–3.5×` — proving the loss came primarily from poorer upstream curation/alignment per particle, not merely smaller stack size.
3. **`arm2` (task specialists) degraded the least:** It suffered the smallest B-factor hit (`1.6×`), was the **only** `EXPT_2` arm to exceed published local refined peptide Q (`0.658` vs `0.623`), and was the only arm whose claimed ECL motion transferred cleanly to the other arms' particle stacks (Test 6 pass).
4. **Methodology discoveries caught during `EXPT_2` evaluation:** (a) the Section A FSC dip rule is *not* inert (changed `arm3` local FSC by `0.96 Å`), and (b) windowed local-resolution maps pin unmeasurable voxels at Nyquist — motivating the new `locres_*_capped` figures that grey out sampling-limited voxels ([`compare.md`](eval/compare/compare.md)).

---

## Core Figures

### Direct Head-to-Head: `EXPT_1` (Library ON) vs `EXPT_2` (Library OFF)
![EXPT_1 vs EXPT_2](eval/figs/compare/expt1_vs_expt2.png)

### Efficiency Frontier Comparison & Claims Scorecard
![Overall Compare](eval/figs/compare/overall_compare.png)
![EXPT_2 Claims Scorecard](eval/figs/claims/scorecard.png)

*Additional figures in [`eval/figs/`](eval/figs/):* [`metrics_compare`](eval/figs/compare/metrics_compare.png), [`overall`](eval/figs/overall/overall.png), [`peptide_q`](eval/figs/peptide/peptide_q.png), [`consensus`](eval/figs/consensus/consensus.png), [`local`](eval/figs/local/local.png), [`locres_local_capped`](eval/figs/locres_local_capped/locres_local_capped.png), [`bfactor`](eval/figs/particles/bfactor.png), [`orientations`](eval/figs/particles/orientations.png), [`gpu_use`](eval/figs/compute/gpu_use.png).

---

## Deep-Dive Reports, Agent Logs & Code
- **Cross-experiment comparison:** [`eval/compare/compare.md`](eval/compare/compare.md) · [`scores_compare.tsv`](eval/compare/scores_compare.tsv) · [`metrics_compare.csv`](eval/compare/metrics_compare.csv)
- **Section reports:** [`eval/NOTES.md`](eval/NOTES.md), [`section1b.md`](eval/out/section1b.md), [`section2_rsr.md`](eval/out/section2_rsr.md), [`section5.md`](eval/out/section5.md), [`section6.md`](eval/out/section6.md), [`section7.md`](eval/out/section7.md), [`section8.md`](eval/out/section8.md), [`section9.md`](eval/out/section9.md)
- **Agents' own processing logs:**
  - `arm1_rep1`: [`README.md`](agent_deliverables/arm1_rep1/README.md) · [`route.md`](agent_deliverables/arm1_rep1/route.md) · [`notebook.md`](agent_deliverables/arm1_rep1/notebook.md)
  - `arm2_rep1`: [`README.md`](agent_deliverables/arm2_rep1/README.md) · [`route.md`](agent_deliverables/arm2_rep1/route.md) · [`notebook.md`](agent_deliverables/arm2_rep1/notebook.md)
  - `arm3_rep3` *(evaluated)*: [`README.md`](agent_deliverables/arm3_rep3/README.md) · [`route.md`](agent_deliverables/arm3_rep3/route.md) · [`notebook.md`](agent_deliverables/arm3_rep3/notebook.md) *(plus [`arm3_rep1`](agent_deliverables/arm3_rep1/) and [`arm3_rep2`](agent_deliverables/arm3_rep2/))*
- **Exact code & reconnaissance docs:** [`harness/RECON.md`](harness/RECON.md), [`harness/SETUP_NOTES.md`](harness/SETUP_NOTES.md), [`harness/`](harness/), [`eval/scripts/`](eval/scripts/)
