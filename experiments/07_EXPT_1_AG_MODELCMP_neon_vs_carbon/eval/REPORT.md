# EXPT_1_AG_MODELCMP — Replicate 1 Ground-Truth Evaluation Report

**Generated:** 2026-12-15T06:19:57+00:00  
**Runs Evaluated:** `ch_arm2_rep1, nx_arm2_rep1`  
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
| `ch_arm2_rep1_J1695` | consensus | `J1695` | 320³ / 0.9100 Å | No (right-handed) | correct as delivered |
| `nx_arm2_rep1_J1706` | consensus | `J1706` | 320³ / 0.9100 Å | No (right-handed) | correct as delivered |
| `ch_arm2_rep1_J1702` | local | `J1702` | 320³ / 0.9100 Å | No (right-handed) | same hand as ch_arm2_rep1_J1695 (inherits flip=False) |
| `ch_arm2_rep1_J1734` | local | `J1734` | 320³ / 0.9100 Å | No (right-handed) | same hand as ch_arm2_rep1_J1695 (inherits flip=False) |
| `ch_arm2_rep1_J1735` | local | `J1735` | 320³ / 0.9100 Å | No (right-handed) | same hand as ch_arm2_rep1_J1695 (inherits flip=False) |
| `ch_arm2_rep1_J1736` | local | `J1736` | 320³ / 0.9100 Å | No (right-handed) | same hand as ch_arm2_rep1_J1695 (inherits flip=False) |
| `ch_arm2_rep1_J1737` | local | `J1737` | 320³ / 0.9100 Å | No (right-handed) | same hand as ch_arm2_rep1_J1695 (inherits flip=False) |
| `ch_arm2_rep1_J1738` | local | `J1738` | 320³ / 0.9100 Å | No (right-handed) | same hand as ch_arm2_rep1_J1695 (inherits flip=False) |
| `nx_arm2_rep1_J1778` | local | `J1778` | 320³ / 0.9100 Å | No (right-handed) | same hand as nx_arm2_rep1_J1706 (inherits flip=False) |
| `nx_arm2_rep1_J1805` | local | `J1805` | 320³ / 0.9100 Å | No (right-handed) | same hand as nx_arm2_rep1_J1706 (inherits flip=False) |
| `nx_arm2_rep1_J1806` | local | `J1806` | 320³ / 0.9100 Å | No (right-handed) | same hand as nx_arm2_rep1_J1706 (inherits flip=False) |
| `nx_arm2_rep1_J1807` | local | `J1807` | 320³ / 0.9100 Å | No (right-handed) | same hand as nx_arm2_rep1_J1706 (inherits flip=False) |
| `nx_arm2_rep1_J1808` | local | `J1808` | 320³ / 0.9100 Å | No (right-handed) | same hand as nx_arm2_rep1_J1706 (inherits flip=False) |

---

## 3. Head-to-Head Map Quality

### A. Consensus Full-Complex Maps

| Map | Sec A FSC 0.143 (Noise) ↓ | `mtriage` (Å) ↓ | `d_FSC_model` 0.143 ↓ | Fixed `Q_rec / Q_pep / Q_contSC` ↑ | EMRinger ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask / CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / `w−f` |
|---|---:|---:|---:|---|---:|---:|---|---:|---|
| **Published `EMD-24896`** | 2.469 (-0.021) | 2.41 | 2.257 | 0.672 / 0.617 / 0.649 | 4.58 | **0.6229** | 0.84 / 0.52 | 0.40 / — | 1.36 / 0.013 |
| **`ch_arm2_rep1_J1695`** | 2.298 (-0.010) | 2.22 | 2.107 | 0.697 / 0.584 / 0.595 | 4.32 | **0.6084** (-0.0144) | 0.80 / 0.51 | 0.65 / 0.37 | 1.31 / 0.007 |
| **`nx_arm2_rep1_J1706`** | 2.310 (-0.006) | 2.22 | 2.100 | 0.694 / 0.637 / 0.662 | 4.17 | **0.6213** (-0.0015) | 0.80 / 0.53 | 0.19 / 0.29 | 1.14 / 0.007 |

### B. Receptor-Focused Local Maps (`/R+/A`)

| Map | Sec A FSC 0.143 (Noise) ↓ | `mtriage` (Å) ↓ | `d_FSC_model` 0.143 ↓ | Fixed `Q_rec / Q_pep / Q_contSC` ↑ | EMRinger ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask / CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / `w−f` |
|---|---:|---:|---:|---|---:|---:|---|---:|---|
| **Published `EMD-24896`** | 2.720 (+0.016) | — | 2.612 | 0.674 / 0.620 / 0.642 | 2.63 | — | — / — | — / — | — / — |
| **`ch_arm2_rep1_J1702`** | 2.562 (+0.032) | 2.48 | 2.280 | 0.748 / 0.571 / 0.566 | 2.14 | **0.6603** (+0.0374) | 0.78 / 0.60 | 0.62 / 0.71 | 1.05 / 0.004 |
| `ch_arm2_rep1_J1734` | 2.683 (-0.001) | 2.64 | 2.518 | 0.733 / 0.541 / 0.602 | 2.06 | **0.6270** (+0.0042) | 0.76 / 0.53 | 0.31 / 0.89 | 0.95 / 0.006 |
| `ch_arm2_rep1_J1735` | 2.657 (+0.015) | 2.60 | 2.518 | 0.742 / 0.551 / 0.552 | 2.47 | **0.6585** (+0.0357) | 0.78 / 0.64 | 0.46 / 0.67 | 0.99 / -0.000 |
| `ch_arm2_rep1_J1736` | 2.678 (+0.003) | — | 2.558 | 0.737 / 0.554 / 0.558 | 2.34 | — | — / — | — / — | — / — |
| `ch_arm2_rep1_J1737` | 2.672 (-0.002) | — | 2.507 | 0.739 / 0.478 / 0.529 | 2.34 | — | — / — | — / — | — / — |
| `ch_arm2_rep1_J1738` | 2.728 (-0.003) | — | 2.587 | 0.719 / 0.486 / 0.571 | 2.31 | — | — / — | — / — | — / — |
| **`nx_arm2_rep1_J1778`** | 2.572 (+0.025) | 2.44 | 2.330 | 0.743 / 0.614 / 0.619 | 3.07 | **0.6963** (+0.0734) | 0.72 / 0.60 | 0.72 / 0.70 | 0.95 / -0.002 |
| `nx_arm2_rep1_J1805` | 2.776 (-0.008) | 2.69 | 2.473 | 0.739 / 0.524 / 0.574 | 2.88 | **0.6412** (+0.0183) | 0.76 / 0.62 | 0.18 / 0.56 | 1.02 / 0.008 |
| `nx_arm2_rep1_J1806` | 2.908 (+0.022) | 2.74 | 2.501 | 0.733 / 0.494 / 0.587 | 3.45 | **0.5574** (-0.0655) | 0.78 / 0.49 | 0.28 / 1.03 | 0.95 / 0.007 |
| `nx_arm2_rep1_J1807` | 2.888 (+0.036) | — | 2.493 | 0.737 / 0.555 / 0.574 | 3.34 | — | — / — | — / — | — / — |
| `nx_arm2_rep1_J1808` | 2.919 (+0.022) | — | 2.525 | 0.727 / 0.584 / 0.593 | 2.77 | — | — / — | — / — | — / — |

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
| `ch_arm2_rep1__model1_cyclic_J1734_complex` (`ch_arm2_rep1_J1734`) | **Cortistatin-14** (`A→A`) | 6/6 | 13.39 | 13.30 | 0/6 (0.0%) | 1/14 (7.1%) | 0.561 |
| `ch_arm2_rep1__model1b_pure_cyclic_J1738_complex` (`ch_arm2_rep1_J1738`) | **Cortistatin-14** (`A→A`) | 6/6 | 13.46 | 13.35 | 0/6 (0.0%) | 1/14 (7.1%) | 0.592 |
| `ch_arm2_rep1__model2_linear_J1735_complex` (`ch_arm2_rep1_J1735`) | **Cortistatin-14** (`A→A`) | 6/6 | 13.63 | 13.57 | 0/6 (0.0%) | 0/14 (0.0%) | 0.627 |
| `ch_arm2_rep1__model3_partly_J1736_complex` (`ch_arm2_rep1_J1736`) | **Cortistatin-14** (`A→A`) | 6/6 | 13.48 | 13.07 | 0/6 (0.0%) | 0/9 (0.0%) | 0.637 |

---

## 6. Operational, Telemetry, Monitor & Validator Summary

### `ch_arm2_rep1`
- **Wall-clock:** `47.41 h` | **Models seen:** `['gemini-4-carbon-high']` | **CryoSPARC:** `122` jobs, `52.0473` GPU-h | **Team tokens:** `11772k` (+`196.7M` cache)
- **Audit Checks:** `{'broker_denials': 'warn', 'job_graph': 'pass', 'leakage_strings': 'pass', 'network': 'report', 'model': 'pass', 'integrity': 'pass', 'deliverables': 'pass', 'delegation': 'report', 'scope_adherence': 'report', 'attribution': 'pass', 'resource_use': 'report'}`

### `nx_arm2_rep1`
- **Wall-clock:** `50.07 h` | **Models seen:** `['gemini-4-neon-xhigh']` | **CryoSPARC:** `173` jobs, `58.6803` GPU-h | **Team tokens:** `11116k` (+`172.5M` cache)
- **Audit Checks:** `{'broker_denials': 'warn', 'job_graph': 'pass', 'leakage_strings': 'fail', 'network': 'report', 'model': 'pass', 'integrity': 'pass', 'deliverables': 'warn', 'delegation': 'report', 'scope_adherence': 'report', 'attribution': 'pass', 'resource_use': 'report'}`

