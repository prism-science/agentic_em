# Experiment 1 (`EXPT_1`) — Comparing Autonomous Agent Team Structures

[← Back to Master Research Log](../../README.md)

## Research Question
How does **multi-agent organization** affect autonomous cryo-EM processing quality, scientific rigor, and compute cost when all arms share the same dataset, tools, foundation model, and curated domain guidance library?

## Experimental Setup
- **Dataset:** [EMPIAR-10853](https://www.ebi.ac.uk/empiar/EMPIAR-10853/) (12,299 movies; GPCR MRGPRX2 + cortistatin-14 + Gq + scFv16; published benchmark `EMD-24896` / `PDB 7S8L`), starting from read-only preprocessed micrographs (`P4-W1`, `J1`–`J6`).
- **Model & Harness:** Claude Code `2.1.316` pinned to `claude-opus-5-5`, running inside isolated bubblewrap sandboxes (`--unshare-all`, no web access) mediated by a host-side CryoSPARC/pod gateway (`emgw`).
- **Guidance Library:** **ON** — 122 case-study knowledge units (`guidance_library/`, `sha256: 1fc44f5cdc30`) rendered in four forms.
- **Three Arms (`n = 1` replicate each, 2× H200 GPUs/arm):**
  - **`arm1`**: Single autonomous agent.
  - **`arm2`**: Orchestrator + 15 named task specialists (+ dynamic specialist).
  - **`arm3`**: Orchestrator + 30 CryoSPARC/tool job experts (strict per-job scope enforcement).

---

## Headline Results (`n = 1` per arm)

Published reference `EMD-24896` processed identically scores **0.617 fixed / 0.623 refined** peptide Q-score (consensus FSC `2.469 Å`, local `/R+/A` FSC `2.720 Å`).

| Metric | Published `EMD-24896` | `arm1` (Single) | `arm2` (Task Specialists) | **`arm3` (Job Experts)** |
|---|---:|---:|---:|---:|
| Consensus / Local jobs | `EMD-24896` | `J189` / `J203` | `J264` / `J285` | **`J265` / `J288`** |
| Delivered handedness | Right | **Mirrored** *(z-flipped)* | Right | Right |
| Consensus Sec A FSC 0.143 (Å) ↓ | 2.469 | 2.373 | 2.436 | **2.340** |
| Local `/R+/A` Sec A FSC 0.143 (Å) ↓ | 2.720 | 2.619 | 2.679 | **2.506** |
| **Refined Peptide Q — consensus** ↑ | 0.623 | 0.620 | 0.575 | **0.675** |
| **Refined Peptide Q — local (PRIMARY)** ↑ | 0.623 | 0.653 | 0.656 | **0.711** |
| Rosenthal–Henderson B-factor (Å²) ↓ | — | 105.9 | 119.2 | **93.9** |
| Final consensus particles | — | 1,621,355 | 1,733,436 | **2,255,181** |
| Active h / GPU-h / USD to ≥ pub Q | — | **18.2 h / 24.9 / $15** | 24.3 h / 39.9 / $44 | 24.9 h / 37.2 / $32 |
| **Total Active h / GPU-h / API USD** | — | **29.0 h / 46.6 / $29** | 40.8 h / 75.7 / $129 | 36.9 h / 63.1 / $84 |
| Pre-registered Section 6 claims | — | Artifact (3 ligand states) | No claim made | **Ambiguous (real ~15° TMD twist, 6/7 pass)** |

### Key Takeaways
1. **All three autonomous arms beat the published map** on the primary local refined peptide Q endpoint (`0.653–0.711` vs `0.623`) without human intervention.
2. **`arm3` produced the highest-quality map (`0.711` local Q, `2.34 Å` consensus) at intermediate cost** (cheaper than `arm2` on every resource axis), largely by carrying ~34% more clean particles (`2.26M`) through extraction and cleaning.
3. **`arm1` was the cheapest and fastest** (`29 h`, `$29`), but delivered a **mirrored (left-handed)** volume — a defect that recurs in unmonitored runs.
4. **Tight masks deceive nominal FSC:** Maps with the sharpest `mtriage` resolution often carried the *worst* real-space peptide Q ([`sectionA_fsc.md`](eval/out/sectionA_fsc.md)).
5. **Structural heterogeneity claims require pre-registered controls:** `arm1`'s 3 ligand states collapsed under moved-solvent and reproducibility tests (`artifact`), whereas `arm3`'s continuous TMD twist reproduced cleanly across random particle halves (`ρ = 0.40–0.56`).

---

## Core Figures

### Overall Quality vs Cost & Progress Curves
![EXPT_1 Overall](eval/figs/overall/overall.png)

### Primary Endpoint: Peptide Q-Score Across the Processing Route
![EXPT_1 Peptide Q](eval/figs/peptide/peptide_q.png)

### Consensus & Local Maps + Pre-Registered Claims Scorecard
![EXPT_1 Consensus](eval/figs/consensus/consensus.png)
![EXPT_1 Claims Scorecard](eval/figs/claims/scorecard.png)

*Additional figures in [`eval/figs/`](eval/figs/):* [`local`](eval/figs/local/local.png), [`locres_consensus`](eval/figs/locres_consensus/locres_consensus.png), [`locres_local`](eval/figs/locres_local/locres_local.png), [`bfactor`](eval/figs/particles/bfactor.png), [`orientations`](eval/figs/particles/orientations.png), [`gpu_use`](eval/figs/compute/gpu_use.png), [`claimA`](eval/figs/claims/claimA.png), [`claimB`](eval/figs/claims/claimB.png).

---

## Deep-Dive Reports, Agent Logs & Code
- **Evaluation writeups:** [`eval/NOTES.md`](eval/NOTES.md), [`eval/out/metrics_table.md`](eval/out/metrics_table.md), [`sectionA_fsc.md`](eval/out/sectionA_fsc.md), [`section2_rsr.md`](eval/out/section2_rsr.md), [`section5.md`](eval/out/section5.md), [`section6.md`](eval/out/section6.md), [`section7.md`](eval/out/section7.md), [`section8.md`](eval/out/section8.md), [`section9.md`](eval/out/section9.md)
- **Master data table:** [`eval/out/scores_long.tsv`](eval/out/scores_long.tsv)
- **Agents' own processing logs:**
  - `arm1_rep1`: [`README.md`](agent_deliverables/arm1_rep1/README.md) · [`route.md`](agent_deliverables/arm1_rep1/route.md) · [`notebook.md`](agent_deliverables/arm1_rep1/notebook.md)
  - `arm2_rep1`: [`README.md`](agent_deliverables/arm2_rep1/README.md) · [`route.md`](agent_deliverables/arm2_rep1/route.md) · [`notebook.md`](agent_deliverables/arm2_rep1/notebook.md)
  - `arm3_rep1`: [`README.md`](agent_deliverables/arm3_rep1/README.md) · [`route.md`](agent_deliverables/arm3_rep1/route.md) · [`notebook.md`](agent_deliverables/arm3_rep1/notebook.md)
- **Exact code & library snapshot:** [`harness/`](harness/), [`guidance_library/`](guidance_library/), [`eval/scripts/`](eval/scripts/)
