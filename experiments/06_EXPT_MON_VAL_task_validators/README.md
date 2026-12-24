# Experiment 6 (`EXPT_MON_VAL`) — Adding Per-Task-Agent Validators (`arm2vm`)

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_MON_wExplicitAdds](../05_EXPT_MON_explicit_adds/README.md) · [Next: EXPT_1_AG_MODELCMP →](../07_EXPT_1_AG_MODELCMP_neon_vs_carbon/README.md)

## Research Question
On top of the External Orchestrator Monitor (`EXPT_MON_wExplicitAdds`), does adding **Per-Task-Agent Validators** — intercepting and auditing every specialist's report *before* it reaches the lead — catch subtle upstream errors and measurably improve both map quality and *de novo* atomic model accuracy?

## Experimental Setup
- **Single Controlled Variable Added:** **Two-Stage Per-Task-Agent Validators** (`harness/gateway/emgw/validator_core.py`) operating completely outside the agent team:
  - **Primary Gate (`PreToolUse` on subagent `send_message` → lead):** Intercepts every specialist handoff before delivery.
  - **Stage 1 (Deterministic Checks):** Verifies every referenced CryoSPARC job UID (`J\d+`), claimed status, `$WORK_DIR` file/size, and de-identification constraint against live workspace snapshots.
  - **Stage 2 (Read-Only LLM Validator):** Runs `agy 1.5.25` + `gemini-4-neon-high` in its own read-only bubblewrap sandbox (strictly blind to ground truth `7S8L`/`EMD-24896`), auditing brief completeness, evidence grounding, handedness, mask/FSC rigor, external-tool benchmarking fairness, and per-chain/per-region atomic model register.
  - **Bounded Revisions & Escalation:** Up to `max_revisions = 2` per task turn; unresolved findings escalate directly to both the lead and External Monitor; fail-open on error.
- **Byte-Identical Prompt Parity:** Zero upfront disclosure of either monitor or validators; every prompt, specialist definition, and FASTA sequence is byte-identical to `EXPT_MON_wExplicitAdds` (`e2x_rep1`).

---

## Headline Results: `e2x_rep1` (Monitor Only) → `e2xv_rep1` (Monitor + Per-Task Validators)

| Metric | Published `EMD-24896` | `e2x_rep1` *(Monitor only)* | **`e2xv_rep1`** *(+Per-Task Validators)* | Delta (`e2x → e2xv`) |
|---|---:|---:|---:|---:|
| Delivered hand | Right | Right (`J1339` / `J1382`) | **Right** (`J1732` / `J1790`, `J1868`) | Both right |
| **Refined Peptide Q — consensus** ↑ | 0.623 | 0.552 | **0.634** | **`+0.082`** *(now beats pub!)* |
| **Refined Peptide Q — local (PRIMARY)** ↑ | 0.623 | 0.645 | **0.683** (`J1790`) / **0.679** (`J1868`) | **`+0.038`** |
| Local `mtriage` resolution (Å) ↓ | — | 2.79 | **2.75** (`J1868`) / `2.84` (`J1790`) | `−0.04 Å` |
| Local EMRinger ↑ | 2.63 | 2.74 | **3.11** (`J1790`) / **3.59** (`J1867`) | **`+0.37`** |
| Local MolProbity / `w − f` ↓ | 1.36 / 0.013 | 1.18 / 0.016 | **0.90–1.08 / 0.007–0.008** | Cleaner geometry & zero overfitting |
| **Focused MRGPRX2 in-register ≤ 2 Å** ↑ | — | `74.1%` (`0.51 Å` med) | **`81.0%` (`0.36 Å` med; TM `0.34 Å`, RMSD `1.82 Å`)** | **`+6.9%` (`−1.46 Å` RMSD)** |
| **Full 6-chain `Gγ2` in-register ≤ 2 Å** ↑ | — | `0.0%` (`26.55 Å` med) | **`73.1%` (`0.49 Å` med)** | **`+73.1%`** |
| Full 6-chain `Gβ1` in-register ≤ 2 Å ↑ | — | `25.1%` | **`30.9%`** | `+5.8%` |
| Cortistatin-14 peptide register | — | `0.0%` (−1 slip) | `0.0%` (misplaced) | Still open bottleneck |
| Wall-clock / CryoSPARC GPU-h | — | `29.7 h / 34.4` | `31.6 h / 36.8` | Only `+1.9 h / +2.4 GPU-h` overhead |
| **Oversight Telemetry** | — | 4/4 monitor acked | **5/5 monitor acked · 29 validations (20 pass 1st try, 5 interim, 2 revisions caught & fixed, 0 escalations, 0 errors)** | Clean low-friction gating |

### Key Takeaways
1. **Substantial scientific lift for minimal compute overhead:** Adding Per-Task Validators cost only `+1.9 h` wall time and `+2.4 GPU-h`, while lifting **consensus refined peptide Q by `+0.082`** (crossing above published `EMD-24896`), **local refined peptide Q by `+0.038`** (`0.645 → 0.683`), and **local EMRinger (`2.74 → 3.11`)**.
2. **Caught real *de novo* modeling flaws in flight:** The validator gate caught deterministic/modeling errors (`2/2` revisions fixed before handoff), lifting focused GPCR accuracy from `74.1% → 81.0%` (cutting Cα RMSD nearly in half, `3.28 → 1.82 Å`, rescuing `TM6`) and rescuing `Gγ2` from complete misassignment (`0% → 73.1%`).
3. **Completed 5/5 external tool stages with deeper benchmarking:** `RELION` (`64` calls), `Topaz` (`48`), `cryoFILTER` (`29`), `cryoDRGN` (`26`), `crYOLO` (`21`), `Phenix` (`95`), `REFMAC5/CCP4` (`89`), `EMReady`/`LocScale`/`DeepEMhancer` (`55`).
4. **Established the winning `arm2mv` architecture:** Combined with Experiment 7's model screen, `arm2` + External Monitor + Per-Task Validators (`arm2mv`) was selected as the production architecture for `EXPT_HET1`.

---

## Core Summary Figure

![EXPT_MON and EXPT_MON_VAL Ablation Summary](eval/figs/expt_mon_val_summary.png)

---

## Deep-Dive Reports, Agent Logs & Code
- **Full evaluation report:** [`eval/REPORT.md`](eval/REPORT.md)
- **Verified metric JSONs:** [`eval/out/summary_all.json`](eval/out/summary_all.json), [`own_models_vs_7s8l.json`](eval/out/own_models_vs_7s8l.json), [`own_model_q.json`](eval/out/own_model_q.json)
- **Operational docs & config:** [`docs/ORIGINAL_README.md`](docs/ORIGINAL_README.md), [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md), [`harness/config/monitor.yaml`](harness/config/monitor.yaml)
- **Agent's own processing logs (`e2xv_rep1`):** [`README.md`](agent_deliverables/e2xv_rep1/README.md) · [`route.md`](agent_deliverables/e2xv_rep1/route.md) · [`notebook.md`](agent_deliverables/e2xv_rep1/notebook.md)
- **Per-task validator engine & harness:** [`harness/gateway/emgw/validator_core.py`](harness/gateway/emgw/validator_core.py), [`harness/`](harness/)
