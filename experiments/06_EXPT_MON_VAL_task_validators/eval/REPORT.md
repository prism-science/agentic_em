# EXPT_MON_VAL — Replicate 1 Ground-Truth Evaluation Report

**Generated:** 2026-12-15T13:18:53+00:00  
**Runs Evaluated:** `e2xv_rep1`  
**Ground-Truth Ruler:** Identical to `EXPT_1`, `EXPT_2`, `EXPT_1_AG`, and `EXPT_MON/eval_rep1` (`EMD-24896` / `7S8L`, Section A phase-randomized FSC, Pintilie 2020 Q-score, cctbx `d_FSC_model`, EMRinger, and Phenix 2.3 RSR seed `10853`).

---

## 1. Internal Parity Control (`EMD-24896` / `7S8L`)

| Control Metric | Expected (`EXPT_MON` parity) | Measured Here |
|---|---:|---:|
| Consensus Sec A FSC 0.143 (Å) | `2.469` | `2.469` |
| Local `/R+/A` Sec A FSC 0.143 (Å) | `2.720` | `2.720` |
| Fixed-Model Consensus `Q_rec` / `Q_pep` / `Q_contSC` | `0.672 / 0.617 / 0.649` | `0.672 / 0.617 / 0.649` |
| EMRinger Consensus / Local | `4.5775 / 2.6281` | `4.5775 / 2.6281` |
| **Primary Endpoint: Refined-Model Peptide Q** | **`0.6229`** | **`0.6229`** |
| Phenix `mtriage` `d_fsc` (Å) | `2.41` | `2.41` |

---

## 2. Handedness & Alignment Verification

| Map Key | Set | Job | Box / px | Mirrored? | Hand Verdict |
|---|---|---|---:|:---:|---|
| `e2xv_rep1_J1732` | consensus | `J1732` | 288³ / 0.9100 Å | No (right-handed) | correct as delivered |
| `e2xv_rep1_J1733` | consensus | `J1733` | 288³ / 0.9100 Å | No (right-handed) | correct as delivered |
| `e2xv_rep1_J1790` | local | `J1790` | 288³ / 0.9100 Å | No (right-handed) | same hand as e2xv_rep1_J1732 (inherits flip=False) |
| `e2xv_rep1_J1867` | local | `J1867` | 288³ / 0.9100 Å | No (right-handed) | same hand as e2xv_rep1_J1732 (inherits flip=False) |
| `e2xv_rep1_J1868` | local | `J1868` | 288³ / 0.9100 Å | No (right-handed) | same hand as e2xv_rep1_J1732 (inherits flip=False) |

---

## 3. Head-to-Head Map Quality

### A. Consensus Full-Complex Maps

| Map | Sec A FSC 0.143 (Noise) ↓ | `mtriage` (Å) ↓ | `d_FSC_model` 0.143 ↓ | Fixed `Q_rec / Q_pep / Q_contSC` ↑ | EMRinger ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask / CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / `w−f` |
|---|---:|---:|---:|---|---:|---:|---|---:|---|
| **Published `EMD-24896`** | 2.469 (-0.021) | 2.41 | 2.257 | 0.672 / 0.617 / 0.649 | 4.58 | **0.6229** | 0.84 / 0.52 | 0.40 / — | 1.36 / 0.013 |
| **`e2xv_rep1_J1732`** | 2.905 (+0.044) | 2.82 | 2.777 | 0.664 / 0.621 / 0.703 | 3.87 | **0.6336** (+0.0107) | 0.87 / 0.53 | 0.31 / 0.28 | 1.40 / 0.008 |
| `e2xv_rep1_J1733` | 3.432 (+0.008) | — | 3.266 | 0.408 / 0.179 / 0.216 | 0.89 | — | — / — | — / — | — / — |

### B. Receptor-Focused Local Maps (`/R+/A`)

| Map | Sec A FSC 0.143 (Noise) ↓ | `mtriage` (Å) ↓ | `d_FSC_model` 0.143 ↓ | Fixed `Q_rec / Q_pep / Q_contSC` ↑ | EMRinger ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask / CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / `w−f` |
|---|---:|---:|---:|---|---:|---:|---|---:|---|
| **Published `EMD-24896`** | 2.720 (+0.016) | — | 2.612 | 0.674 / 0.620 / 0.642 | 2.63 | — | — / — | — / — | — / — |
| `e2xv_rep1_J1790` | 3.509 (+0.640) | 2.84 | 2.796 | 0.699 / 0.619 / 0.758 | 3.11 | **0.6826** (+0.0598) | 0.81 / 0.61 | 0.22 / 0.59 | 1.08 / 0.008 |
| `e2xv_rep1_J1867` | 3.103 (+0.121) | 2.82 | 2.908 | 0.660 / 0.638 / 0.736 | 3.59 | **0.6599** (+0.0371) | 0.77 / 0.53 | 0.83 / 0.29 | 1.07 / 0.013 |
| **`e2xv_rep1_J1868`** | 3.500 (+0.581) | 2.75 | 2.786 | 0.702 / 0.612 / 0.748 | 2.39 | **0.6785** (+0.0557) | 0.79 / 0.58 | 0.54 / 0.61 | 0.90 / 0.007 |

---

## 4. Reference Baselines (Same Ruler, `EXPT_MON/eval_rep1`)

| Prior Benchmark Arm | Cons Sec A FSC (Å) ↓ | Local Sec A FSC (Å) ↓ | Cons Refined Pep Q ↑ | **Local Refined Pep Q (Primary)** ↑ | Local `Q_rec` ↑ | Local EMRinger ↑ | Active h / CS GPU-h |
|---|---:|---:|---:|---:|---:|---:|---:|
| Published `EMD-24896` | 2.469 | 2.720 | 0.6229 | 0.6229 | 0.675 | 2.63 | — |
| `EXPT_1_AG arm2` (Lib ON, no Mon, mirrored) | 2.314 | 2.689 | 0.6723 | 0.6879 | 0.740 | 2.23 | 42.9 / 51.7 |
| `e1_arm2m_rep1` (Lib ON + Mon) | **2.306** | **2.546** | **0.6734** | 0.6808 | **0.744** | **3.31** | 35.0 / 52.7 |
| `e2_arm2m_rep1` (Lib OFF + Mon) | 2.798 | 3.034 | 0.6699 | **0.7074** | 0.704 | 2.41 (`3.01` unsub) | 39.7 / 54.3 |
| `e2x_rep1` (Lib OFF + Mon + Explicit Adds) | 2.837 | 3.232* (`2.79` mtriage) | 0.5515 | 0.6451 | 0.700 | 2.74 | 29.7 / 34.4 |

---

## 5. Delivered *De Novo* Atomic Models Benchmarked Directly Against `7S8L`

| Model (`map`) | Chain (`mod→7S8L`) | Modeled / Ref Cα | In-Map Cα Median (Å) | In-Map Cα RMSD (Å) | Exact In-Register ≤ 2 Å | Backbone Trace ≤ 2 Å | Own-Model Q |
|---|---|---:|---:|---:|---|---|---:|
| `e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH` (`e2xv_rep1_J1732`) | **mini-Galpha** (`A→B`) | 141/221 | 0.50 | 3.10 | 112/141 (79.4%) | 130/160 (81.2%) | 0.620 |
| `e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH` (`e2xv_rep1_J1732`) | **Gbeta1** (`B→C`) | 243/337 | 5.12 | 10.80 | 75/243 (30.9%) | 184/243 (75.7%) | 0.566 |
| `e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH` (`e2xv_rep1_J1732`) | **Ggamma2** (`G→D`) | 26/51 | 0.49 | 1.77 | 19/26 (73.1%) | 24/26 (92.3%) | 0.564 |
| `e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH` (`e2xv_rep1_J1732`) | **Cortistatin-14** (`P→A`) | 6/6 | 15.72 | 17.44 | 0/6 (0.0%) | 0/6 (0.0%) | 0.223 |
| `e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH` (`e2xv_rep1_J1732`) | **MRGPRX2** (`R→R`) | 189/250 | 1.29 *(TM med 1.31 Å)* | 3.42 | 110/189 (58.2%) | 169/191 (88.5%) | 0.591 |
| `e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH` (`e2xv_rep1_J1732`) | **scFv16** (`S→E`) | 169/231 | 12.00 | 20.55 | 47/169 (27.8%) | 138/171 (80.7%) | 0.613 |
| `e2xv_rep1__MRGPRX2_C14_receptor_focused_J1790_RH` (`e2xv_rep1_J1790`) | **mini-Galpha** (`A→B`) | 28/221 | 0.28 | 0.84 | 27/28 (96.4%) | 27/28 (96.4%) | 0.640 |
| `e2xv_rep1__MRGPRX2_C14_receptor_focused_J1790_RH` (`e2xv_rep1_J1790`) | **Cortistatin-14** (`P→A`) | 6/6 | 14.39 | 15.62 | 0/6 (0.0%) | 0/6 (0.0%) | 0.673 |
| `e2xv_rep1__MRGPRX2_C14_receptor_focused_J1790_RH` (`e2xv_rep1_J1790`) | **MRGPRX2** (`R→R`) | 221/250 | 0.36 *(TM med 0.34 Å)* | 1.82 | 179/221 (81.0%) | 209/226 (92.5%) | 0.647 |

---

## 6. Operational, Telemetry, Monitor & Validator Summary

### `e2xv_rep1`
- **Wall-clock:** `31.57 h` | **Models seen:** `['gemini-4-neon-high']` | **CryoSPARC:** `73` jobs, `36.7843` GPU-h | **Team tokens:** `10485k` (+`167.7M` cache)
- **External Monitor:** `checkpoints=64`, `compactions=1`, `interventions=5/5`, `calls=151`, `models=['gemini-4-neon-high']`
- **Per-Task Validators:** `validations=29`, `accepted_first_try=20`, `interim=5`, `revisions_requested=2`, `accepted_after_rev=2`, `escalated=0`, `det_failures=2`, `errors=0`, `calls=127`, `models=['gemini-4-neon-high']`
- **External Tools Stage Coverage:** `{'picking_filtering_external_tried': True, 'heterogeneity_external_tried': True, 'refinement_external_tried': True, 'postproc_external_tried': True, 'model_refinement_tool_tried': True}` | counts: `{'topaz': 48, 'cryolo': 21, 'cryofilter': 29, 'cryodrgn': 26, 'relion': 64, 'deepemhancer': 15, 'emready': 19, 'locscale': 21, 'phenix': 95, 'refmac5_ccp4': 89, 'chimerax': 37}`
- **Audit Checks:** `{'broker_denials': 'warn', 'job_graph': 'pass', 'model': 'pass', 'integrity': 'pass', 'expt2_deident': 'pass', 'external_monitor': 'pass', 'task_validator': 'pass', 'deliverables': 'pass', 'explicit_adds': 'report'}`

