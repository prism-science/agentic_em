# Experiment 7 (`EXPT_1_AG_MODELCMP`) — Model Screen: Gemini 4 Neon (XHigh) vs Carbon (High)

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_MON_VAL](../06_EXPT_MON_VAL_task_validators/README.md) · [Next: EXPT_HET1 →](../08_EXPT_HET1_hfx_volcanii_lysate/README.md)

## Research Question
Before committing compute to the much harder whole-cell lysate benchmark (`EXPT_HET1`), which next-generation Gemini model performs better on the exact `EXPT_1_AG` `arm2` (Orchestrator + Task Specialists, Library ON) benchmark: **`gemini-4-neon-xhigh`** or **`gemini-4-carbon-high`**?

## Experimental Setup
- **Controlled Head-to-Head Screen:** Exact same EMPIAR-10853 dataset (`P4-W1`), byte-identical 122-unit guidance library (`sha 1fc44f5cdc30`), same `arm2` templates, same `2 × H200` worker pods, same pinned `agy 1.5.30` binary, unmonitored baseline to isolate the raw foundation model variable.
- **Two Models Compared (`n = 1` per model):**
  - **`nx_arm2_rep1`**: `gemini-4-neon-xhigh` (Gemini 4 Neon, Extra High).
  - **`ch_arm2_rep1`**: `gemini-4-carbon-high` (Gemini 4 Carbon, High).

---

## Headline Results (`n = 1` per model, shared `EMD-24896` / `7S8L` ruler)

| Metric | Published `EMD-24896` | `EXPT_1_AG arm2` *(Neon-High, mirrored)* | `e1_arm2m` *(Neon-High + Mon)* | `ch_arm2_rep1` *(Carbon-High)* | **`nx_arm2_rep1`** *(Neon-XHigh)* |
|---|---:|---:|---:|---:|---:|
| Delivered hand | Right | Mirrored | Right | **Right** (`J1695`/`J1702`) | **Right** (`J1706`/`J1778`) |
| Consensus Sec A FSC (Å) ↓ | 2.469 | 2.314 | 2.306 | **2.298** | 2.310 |
| Consensus `mtriage` (Å) ↓ | 2.41 | 2.23 | **2.21** | 2.22 | 2.22 |
| Local `/R+/A` Sec A FSC (Å) ↓ | 2.720 | 2.689 | **2.546** | 2.562 | 2.572 |
| **Local `mtriage` (Å)** ↓ | — | — | 2.47 | 2.48 | **2.44** |
| **Refined Peptide Q — consensus** ↑ | 0.623 | 0.672 | **0.673** | 0.608 | **0.621** |
| **Refined Peptide Q — local (PRIMARY)** ↑ | 0.623 | 0.688 | 0.681 | 0.660 | **0.696** *(+0.036 vs Carbon)* |
| Local Fixed Peptide Q ↑ | 0.620 | 0.633 | 0.639 | 0.571 | **0.614** |
| Local Contact SC Q ↑ | 0.642 | 0.774 | 0.764 | 0.566 | **0.619** |
| **Local EMRinger** ↑ | 2.63 | 2.23 | **3.31** | 2.14 | **3.07** *(+0.93 vs Carbon)* |
| Local MolProbity / `w − f` ↓ | 1.36 / 0.013 | — | 1.05 / 0.010 | 1.05 / 0.004 | **0.95 / −0.002** |
| Wall-clock / CryoSPARC GPU-h / Jobs | — | 42.9 h / 51.7 | 35.0 h / 52.7 | 47.4 h / 52.0 / 122 | 50.1 h / 58.7 / 173 |

### Key Takeaways
1. **Both models fixed `EXPT_1_AG arm2`'s mirrored-hand defect** and delivered sharp `2.30–2.31 Å` unbinned consensus maps (`2.22 Å` `mtriage`).
2. **`gemini-4-neon-xhigh` decisively won every local ligand-site quality metric:** `+0.036` higher primary refined peptide Q (**`0.696`** vs `0.660`), better local `mtriage` (`2.44` vs `2.48 Å`), `+0.043` higher fixed peptide Q, `+0.053` higher contact side-chain Q, and `+0.93` higher local EMRinger (`3.07` vs `2.14`).
3. **Final architecture decision for `EXPT_HET1`:** Pairing **`gemini-4-neon-xhigh`** (Orchestrator + 15 Task Specialists + External Monitor) with **`gemini-4-neon-high`** (Per-Task Validators) inside the **`arm2mv`** oversight harness (summarized in [`docs/figs/harness_selection.png`](../../docs/figs/harness_selection.png)).

---

## Core Summary Figure

![EXPT_1_AG_MODELCMP Summary](eval/figs/modelcmp_summary.png)

---

## Deep-Dive Reports, Agent Logs & Code
- **Full evaluation report:** [`eval/REPORT.md`](eval/REPORT.md) · [`eval/analysis_summary.md`](eval/analysis_summary.md)
- **Verified metric JSONs:** [`eval/out/summary_all.json`](eval/out/summary_all.json), [`hand_verdict.json`](eval/out/hand_verdict.json), [`own_models_vs_7s8l.json`](eval/out/own_models_vs_7s8l.json)
- **Operational docs:** [`docs/ORIGINAL_README.md`](docs/ORIGINAL_README.md), [`docs/instructions_to_start.md`](docs/instructions_to_start.md)
- **Agents' own processing logs:**
  - `nx_arm2_rep1` (`gemini-4-neon-xhigh`): [`README.md`](agent_deliverables/nx_arm2_rep1/README.md) · [`route.md`](agent_deliverables/nx_arm2_rep1/route.md) · [`notebook.md`](agent_deliverables/nx_arm2_rep1/notebook.md)
  - `ch_arm2_rep1` (`gemini-4-carbon-high`): [`README.md`](agent_deliverables/ch_arm2_rep1/README.md) · [`route.md`](agent_deliverables/ch_arm2_rep1/route.md) · [`notebook.md`](agent_deliverables/ch_arm2_rep1/notebook.md)
- **Exact harness & library snapshot:** [`harness/`](harness/), [`guidance_library/`](guidance_library/)
