# Experiment 4 (`EXPT_MON`) — Adding an External Supervisory Monitor (`arm2m`)

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_1_AG](../03_EXPT_1_AG_gemini_screen/README.md) · [Next: EXPT_MON_wExplicitAdds →](../05_EXPT_MON_explicit_adds/README.md)

## Research Question
Does adding an **independent, read-only External Supervisory Monitor** outside the agent team fix silent failure modes (like mirrored handedness, GPU under-utilization, deadlocks, and premature stopping) — both **with** (`e1_arm2m`) and **without** (`e2_arm2m`) the guidance library?

## Experimental Setup
- **Architecture (`arm2m`):** Byte-identical `arm2` (Orchestrator + 15 Task Specialists + dynamic specialist, `agy 1.5.25` + `gemini-4-neon-high`, zero upfront disclosure of the monitor) plus a dedicated host-side **External Supervisory Monitor** daemon running inside its own read-only bubblewrap sandbox (zero `cs`/`pod`/write tools).
- **Visibility & Triggers:** Inspects staged snapshots of charter, CryoSPARC job graph, GPU-hours, lead & subagent chain-of-thought, and `$WORK_DIR` deliverables every 30 active minutes, on context compaction, and at final `Stop`. Steering notes (`[EXTERNAL MONITOR — MON-NNN]`) are injected into the orchestrator only and require acknowledgement via `monitor-ack`.
- **Concurrent Conditions (EMPIAR-10853):**
  - **`e1_arm2m_rep1`**: Guidance Library **ON** (direct ablation vs `EXPT_1_AG arm2`).
  - **`e2_arm2m_rep1`**: Guidance Library **OFF** / de-identified (6 chain FASTAs, neutral specialist slots).

---

## Headline Results (`n = 1` per arm, shared `EMD-24896` / `7S8L` ruler)

| Metric | Published `EMD-24896` | `EXPT_1_AG arm2` *(Lib ON, no Mon)* | **`e1_arm2m_rep1`** *(Lib ON + Mon)* | `EXPT_2 arm2` *(Opus, Lib OFF)* | **`e2_arm2m_rep1`** *(Lib OFF + Mon)* |
|---|---:|---:|---:|---:|---:|
| **Delivered hand** | Right | **Mirrored** | **Right** | Right | **Right** |
| **Consensus Sec A FSC (Å)** ↓ | 2.469 | 2.314 | **2.306** | 2.961 | 2.798 |
| **Consensus `mtriage` (Å)** ↓ | 2.41 | 2.23 | **2.21** *(all-time best)* | 2.85 | 2.69 |
| **Local `/R+/A` FSC (Å)** ↓ | 2.720 | 2.689 | **2.546** (`−0.143 Å`) | 3.215 | 3.034 |
| **Refined Peptide Q — consensus** ↑ | 0.623 | 0.672 | **0.673** | 0.551 | **0.670** |
| **Refined Peptide Q — local (PRIMARY)** ↑ | 0.623 | 0.688 | **0.681** | 0.658 | **0.707** (`0.704` unsub) |
| Local `Q_receptor` (fixed) ↑ | 0.675 | 0.740 | **0.744** *(all-time best)* | 0.680 | 0.704 |
| Local EMRinger ↑ | 2.63 | 2.23 | **3.31** *(all-time best)* | 2.43 | 2.41 (`3.01` unsub) |
| Orientation SCF (local) ↑ | — | 0.863 | **0.897** *(all-time best)* | — | 0.892 |
| Active time / CS GPU-h ↓ | — | 42.9 h / 51.7 | **35.0 h / 52.7** | 21.4 h / 34.6 | 39.7 h / 54.3 |
| Monitor interventions acked | — | — | **2 / 2** | — | **7 / 7** |
| Binding-state conclusion | Single | Multi *(artifact)* | Multi *(unvalidated)* | Single | **Single (4-way proof)** |

### Key Takeaways
1. **Monitor eliminated mirrored-hand errors (`0` mirrored across all monitored runs)** and directly rescued real operational stalls (`MON-001` GPU-1 parallelization and `MON-002` rescuing a `pgrep` deadlock in `e1_arm2m`; `MON-001..006` stopping Topaz over-tuning, unblocking single-GPU hetero-refinement, and auditing mask bleed in `e2_arm2m`).
2. **`e1_arm2m_rep1` set all-time project highs across global metrics** (`2.21 Å` `mtriage`, `0.744` receptor Q, `3.31` local EMRinger, `SCF 0.897`, `0.00%` rotamer/Rama outliers) while finishing **`7.9 h` faster** than unmonitored `EXPT_1_AG arm2`.
3. **`e2_arm2m_rep1` (Library OFF!) delivered the highest primary refined peptide Q of any Antigravity run (`0.7074`)** — proving that with an External Monitor, 50-group SerialEM BIS optics, and zero-bleed subtracted tight-prior (`2.0° / 1.5 Å`) local refinement, a completely blind agent can surpass published peptide density by `+0.085 Q` AND reach the scientifically rigorous single-state heterogeneity conclusion.

---

## Core Summary Figure

*(Joint ablation comparing `EXPT_MON`, `EXPT_MON_wExplicitAdds`, and `EXPT_MON_VAL` against baselines)*

![EXPT_MON and EXPT_MON_VAL Ablation Summary](eval/figs/expt_mon_val_summary.png)

---

## Deep-Dive Reports, Agent Logs & Code
- **Full comparative evaluation report:** [`eval/REPORT.md`](eval/REPORT.md) *(covers `e1_arm2m_rep1`, `e2_arm2m_rep1`, and `e2x_rep1`)*
- **Verified metric JSONs:** [`eval/out/summary_all.json`](eval/out/summary_all.json), [`hand_verdict.json`](eval/out/hand_verdict.json), [`s5_jaccard.json`](eval/out/s5_jaccard.json), [`s34_orient.json`](eval/out/s34_orient.json)
- **Operational docs:** [`docs/ORIGINAL_README.md`](docs/ORIGINAL_README.md), [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md)
- **Agents' own processing logs:**
  - `e1_arm2m_rep1`: [`README.md`](agent_deliverables/e1_arm2m_rep1/README.md) · [`route.md`](agent_deliverables/e1_arm2m_rep1/route.md) · [`notebook.md`](agent_deliverables/e1_arm2m_rep1/notebook.md)
  - `e2_arm2m_rep1`: [`README.md`](agent_deliverables/e2_arm2m_rep1/README.md) · [`route.md`](agent_deliverables/e2_arm2m_rep1/route.md) · [`notebook.md`](agent_deliverables/e2_arm2m_rep1/notebook.md)
- **Exact code & monitor implementation:** [`harness/`](harness/) (see `harness/gateway/emgw/monitor*.py`), [`guidance_library/`](guidance_library/), [`eval/scripts/`](eval/scripts/)
