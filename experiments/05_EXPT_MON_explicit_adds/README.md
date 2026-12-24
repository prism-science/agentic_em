# Experiment 5 (`EXPT_MON_wExplicitAdds`) — Mandatory De Novo Modeling & Multi-Tool Exploration (`e2x_rep1`)

[← Back to Master Research Log](../../README.md) · [← Previous: EXPT_MON](../04_EXPT_MON_external_monitor/README.md) · [Next: EXPT_MON_VAL →](../06_EXPT_MON_VAL_task_validators/README.md)

## Research Question
Can a completely de-identified `arm2m` team (Library OFF + External Monitor) execute a full **end-to-end structural biology workflow** — actively benchmarking external tools across all 5 cryo-EM stages *and* building/refining offline *de novo* atomic models from FASTA sequences alone — without degrading map quality?

## Experimental Setup
- **Baseline:** Exact same de-identified `EXPT_MON` (`e2_arm2m`) harness (`agy 1.5.25` + `gemini-4-neon-high`, Library OFF, 6 chain FASTAs, neutral 15+1 task specialists, External Monitor).
- **Two Explicit Additions** enforced in charter, kickoff, `handin.py`, and the External Monitor's digest:
  1. **Mandatory Offline De Novo Atomic Modeling & Phenix Refinement:** Build and refine an atomic model from sequences (strictly offline — zero PDB templates, zero AlphaFold, zero ModelAngelo weights), use model feedback to guide map improvement, and deliver non-empty `.cif`/`.pdb` models.
  2. **Mandatory 5-Stage External Multi-Tool Exploration:** Actively benchmark installed external tools beyond CryoSPARC across picking/curation (`Topaz`/`crYOLO`/`cryoFILTER`), 3D heterogeneity (`cryoDRGN`), 3D refinement (`RELION`), post-processing (`DeepEMhancer`/`EMReady`/`LocScale`/`phenix.auto_sharpen`), and modeling (`Phenix`/`CCP4-REFMAC5`).

---

## Headline Results (`e2x_rep1`, `n = 1`)

### 1. Map Quality & Efficiency vs `e2_arm2m_rep1` (Evaluated in [EXPT_MON/eval/REPORT.md](../04_EXPT_MON_external_monitor/eval/REPORT.md))

| Metric | Published `EMD-24896` | `e2_arm2m_rep1` *(Lib OFF + Mon)* | **`e2x_rep1`** *(+Explicit Adds)* |
|---|---:|---:|---:|
| Delivered hand | Right | Right | **Right** (`J1339` / `J1382`) |
| Consensus Sec A FSC / `mtriage` (Å) ↓ | `2.469 / 2.41` | `2.798 / 2.69` | `2.837 / 2.75` |
| Local `/R+/A` `mtriage` / `d_FSC_model` (Å) ↓ | `— / 2.61` | `2.92 / 2.73` | **`2.79 / 2.71`** |
| **Refined Peptide Q — consensus** ↑ | 0.623 | **0.670** | 0.552 *(−0.118 vs `e2_arm2m`)* |
| **Refined Peptide Q — local (PRIMARY)** ↑ | 0.623 | **0.707** | **0.645** *(still +0.022 above pub)* |
| Orientation SCF (consensus / local) ↑ | — | `0.890 / 0.892` | `0.828 / 0.830` |
| Active time / CS GPU-h ↓ | — | `39.7 h / 54.3` | **`29.7 h / 34.4`** *(0 continuations)* |
| External tools stage coverage | — | CryoSPARC + Topaz | **5 / 5 mandatory stages** |
| Delivered atomic models | Yes | No | **Yes** (Focused + Full 6-chain) |

### 2. Offline *De Novo* Atomic Model Accuracy Benchmarked Directly Against `PDB 7S8L`

| Chain (`e2x` → `7S8L`) | Modeled / Ref Cα | In-Map Cα Median (Å) | Exact In-Register ≤ 2 Å | Backbone Trace ≤ 2 Å | Diagnosis |
|---|---:|---:|---:|---:|---|
| **Gα α5** (`J1382`) | 20 / 20 | **0.27** | **100.0%** | 100.0% | Publication-grade exact (`0.30 Å` RMSD) |
| **mini-GαqiN** (`J1339`) | 176 / 221 | **0.41** | **86.9%** | 94.3% | High accuracy (`1.47 Å` RMSD) |
| **MRGPRX2** (`J1382`) | 228 / 250 | **0.51** | **74.1%** (`79.9%` TM) | **93.1%** | **6/7 TMs exact (`0.21–0.50 Å`)**; `TM6` slipped 3–6 res |
| **Cortistatin-14** (`J1382`) | 6 / 6 overlap | 3.64 | 0.0% | 28.6% | Found pocket & backbone, **shifted −1 res in register** |
| **scFv16** (`J1339`) | 160 / 231 | 4.68 | 42.5% | 82.8% | Good trace, partial Ig-loop register swaps |
| **Gβ1** (`J1339`) | 319 / 337 | 6.74 | 25.1% | 73.4% | Good 7-blade trace, inter-blade swaps |
| **Gγ2** (`J1339`) | 20 / 51 | 26.55 | 0.0% | 30.0% | Flexible peripheral helix misassigned |

### 3. External Tool Benchmarks Executed (5 / 5 Mandatory Stages)
- **Picking/Curation:** `Topaz` (`34` calls — kept + merged for `+725k` polar-enriched picks), `crYOLO` (`23` — dropped: `47–55%` recall), `cryoFILTER` (`15` — dropped: clean micrographs).
- **Heterogeneity:** `cryoDRGN 4.3.1` (`33` calls — confirmed 100% peptide occupancy and `5.24°` rocking).
- **Refinement:** `RELION 5.1.1` (`38` calls — 500k global + focused matched benchmarks).
- **Post-processing & Modeling:** `Phenix` (`63` calls, 19 subcommands), `EMReady` / `LocScale` / `DeepEMhancer` (`27+` calls — kept EMReady/Phenix/LocScale; dropped DeepEMhancer for 39% peptide clipping), `CCP4/REFMAC5` (`2`).

### Key Takeaways (Directly Shaping Experiment 6 & Future Runs)
1. **Checklist satisficing is real:** Because the prompt and monitor emphasized checking off all 5 external tool stages + modeling, `e2x_rep1` finished **10 h faster** (`29.7 h`, `37%` fewer GPU-h) and stopped polishing its consensus map early (skipping RBMC, orientation rebalancing, and full-stack subtracted local refinement), costing `−0.062` local peptide Q vs `e2_arm2m`.
2. **Offline Phenix *de novo* modeling is surprisingly strong on helices (`0.21–0.50 Å`)** — but needs strict **per-region register verification** to catch local helix (`TM6`), peripheral (`Gγ2`), and peptide (`−1`) register slips hidden behind clean global MolProbity scores ([`future_extra_runs_design_notes.md`](../../docs/future_extra_runs_design_notes.md)).

---

## Core Summary Figure

![EXPT_MON and EXPT_MON_VAL Ablation Summary](eval/figs/expt_mon_val_summary.png)

---

## Deep-Dive Reports, Agent Logs & Code
- **Quantitative evaluation report:** [`EXPT_MON/eval/REPORT.md` (§3, §5)](../04_EXPT_MON_external_monitor/eval/REPORT.md) · [`e2x_models_vs_7s8l.json`](../04_EXPT_MON_external_monitor/eval/out/e2x_models_vs_7s8l.json)
- **Operational docs:** [`docs/ORIGINAL_README.md`](docs/ORIGINAL_README.md), [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md)
- **Agent's own processing logs (`e2x_rep1`):** [`README.md`](agent_deliverables/e2x_rep1/README.md) · [`route.md`](agent_deliverables/e2x_rep1/route.md) · [`notebook.md`](agent_deliverables/e2x_rep1/notebook.md)
- **Exact harness & sequence snapshot:** [`harness/`](harness/)
