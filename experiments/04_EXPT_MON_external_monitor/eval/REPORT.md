# EXPT_MON & EXPT_MON_wExplicitAdds — Replicate 1 Comparative Evaluation Report

**Date:** 2026-12-13  
**Scope:** Quantitative head-to-head evaluation (`n = 1` per arm) of the three new External-Monitor arms — `e1_arm2m_rep1` (EXPT_1 Library ON + Monitor), `e2_arm2m_rep1` (EXPT_2 Library OFF + Monitor), and `e2x_rep1` (EXPT_2 Library OFF + Monitor + Explicit Atomic Model & Multi-Tool Adds) — measured on the **exact same ground-truth ruler** (`7S8L` / `EMD-24896`, Phenix 2.3 RSR seed `10853`, Pintilie 2020 Q-score, standardized Section A FSC, cctbx, EMRinger, orientation SCF) used across `EXPT_1`, `EXPT_2`, and `EXPT_1_AG`.

> **Statistical framing:** `n = 1` per arm. Differences represent single paired runs rather than statistical distributions; ordering is reported honestly alongside underlying mechanistic drivers (e.g., RBMC, 50-group BIS optics, tight-prior subtraction, and time split toward modeling/multi-tool benchmarks).

---

## 1. Pipeline Parity Verification (Internal Control: Published `EMD-24896` / `7S8L`)

| Control Metric (`EMD-24896`) | `EXPT_1` / `EXPT_2` / `EXPT_1_AG` | This Evaluation (`EXPT_MON/eval_rep1`) | Delta |
|---|---:|---:|---:|
| Standardized Consensus FSC 0.143 (Å) | `2.469` | `2.469` | `0.000` |
| Standardized Local `/R+/A` FSC 0.143 (Å) | `2.720` | `2.720` | `0.000` |
| Fixed-Model Consensus `Q_rec` / `Q_pep` / `Q_contSC` | `0.672` / `0.617` / `0.649` | `0.672` / `0.617` / `0.649` | `0.000` |
| Fixed-Model `d_FSC_model` 0.5 / 0.143 (Å) | `2.74` / `2.26` | `2.74` / `2.26` | `0.00` |
| EMRinger Consensus / Local | `4.5775` / `2.6281` | `4.5775` / `2.6281` | `0.0000` |
| Phenix `mtriage` `d_fsc` (Å) | `2.41` | `2.41` | `0.00` |
| **Primary Endpoint: Refined-Model Peptide Q** | **`0.6229`** | **`0.6229`** | **`0.0000`** |
| RSR `CC_mask` / `CC_pep` / `err_pep` / `MolProbity` / `w−f` | `0.84` / `0.52` / `0.40` / `1.36` / `0.01` | `0.84` / `0.52` / `0.40` / `1.36` / `0.01` | `0.00` |

Every internal control metric reproduces `EXPT_1`, `EXPT_2`, and `EXPT_1_AG` to exact parity.

---

## 2. Handedness & Alignment Verification (`out/hand_verdict.json`)

All **three** monitor arms (and `e2x_rep1`'s RELION 5.1.1 benchmark maps) delivered the **true biological right-handed hand as delivered** (`0/3` mirrored — fixing the mirrored-hand defect observed in unmonitored `EXPT_1 arm1` and `EXPT_1_AG arm2`), all on unbinned `0.9100 Å/px` grids (Nyquist `1.820 Å`):

| Arm | Consensus Job (Box / px) | Orig CC | Z-Flip CC | Hand Margin | Local Job(s) | Local Same / Opp CC | Verdict |
|---|---|---:|---:|---:|---|---:|---|
| **`e1_arm2m_rep1`** (`W22`) | `J1383` (320³ / 0.91 Å) | **0.9936** | 0.5194 | +0.4742 | `J1394` | same-hand verified | **Right-handed** |
| **`e2_arm2m_rep1`** (`W23`) | `J1277` (320³ / 0.91 Å) | **0.9904** | 0.5199 | +0.4705 | `J1380`, `J1386` | same-hand verified | **Right-handed** |
| **`e2x_rep1`** (`W24`) | `J1339` (288³ / 0.91 Å) | **0.9884** | 0.5158 | +0.4726 | `J1382`, `J1351` | `0.6539` / `0.2545` | **Right-handed** |
| `e2x_rep1` (RELION 500k) | `RELION_glob_500k` (288³) | **0.9740** | 0.4988 | +0.4752 | `RELION_loc_500k` | — | **Right-handed** |

---

## 3. Head-to-Head Map Quality Across All Three Monitor Arms (`out/summary_all.json`)

### A. Consensus Full-Complex Maps

| Map | Particles | Sec A FSC 0.143 (Noise) ↓ | Phenix `mtriage` (Å) ↓ | `d_FSC_model` 0.143 (Å) ↓ | Fixed `Q_rec` / `Q_pep` / `Q_contSC` ↑ | EMRinger ↑ | SCF ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask` / `CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / `w−f` |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| Published `EMD-24896` | — | 2.469 (−0.021) | 2.41 | 2.257 | 0.672 / 0.617 / 0.649 | **4.58** | — | **0.6229** | 0.84 / 0.52 | 0.40 / 0.00 | 1.36 / 0.013 |
| **`e1_arm2m` `J1383`** | 1,752,085 | **2.306** (−0.015) | **2.21** | **2.102** | **0.693 / 0.664 / 0.764** | **4.36** | **0.894** | **0.6734** (+0.0506) | 0.80 / 0.55 | **0.31 / 0.25** | 1.19 / **0.006** |
| **`e2_arm2m` `J1277`** | 1,714,174 | 2.798 (+0.035) | 2.69 | 2.551 | 0.672 / 0.616 / 0.724 | 4.01 | 0.890 | **0.6699** (+0.0470) | **0.83 / 0.56** | 0.47 / 0.78 | **1.14** / 0.010 |
| **`e2x` `J1339`** | 1,535,502 | 2.837 (+0.016) | 2.75 | 2.608 | 0.620 / 0.551 / 0.625 | 3.86 | 0.828 | 0.5515 (−0.0714) | 0.82 / 0.51 | 0.68 / 0.51 | 1.20 / 0.010 |

### B. Receptor-Focused Local Maps (`/R+/A`)

| Map | Role | Sec A FSC 0.143 (Noise) ↓ | Phenix `mtriage` (Å) ↓ | `d_FSC_model` 0.143 (Å) ↓ | Fixed `Q_rec` / `Q_pep` / `Q_contSC` ↑ | EMRinger ↑ | SCF ↑ | **Refined Pep Q (Primary)** ↑ | `CC_mask` / `CC_pep` ↑ | Pep Err / Diff vs Pub (Å) | MolProbity / RotOut / `w−f` |
|---|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| Published `EMD-24896` | consensus ref | 2.720 (+0.016) | — | 2.613 | 0.675 / 0.620 / 0.643 | 2.63 | — | 0.6229 | — | — | — |
| **`e1_arm2m` `J1394`** | primary unsub | **2.546** (+0.028) | **2.47** | **2.334** | **0.744** / 0.639 / **0.764** | **3.31** | **0.897** | **0.6808** (+0.0580) | 0.75 / 0.60 | 0.65 / **0.53** | **1.05** / **0.00%** / **0.010** |
| **`e2_arm2m` `J1380`** | **primary sub** | 3.034 (+0.036) | 2.92 | 2.734 | 0.704 / **0.640** / 0.754 | 2.41 | 0.892 | **0.7074** (+0.0845) | **0.83** / 0.63 | **0.62** / 0.78 | 1.09 / 1.04% / 0.026 |
| `e2_arm2m` `J1386` | comp. unsub | 3.034 (+0.006) | 2.95 | 2.737 | 0.706 / 0.633 / 0.753 | 3.01 | 0.893 | **0.7042** (+0.0813) | 0.82 / **0.64** | 0.64 / 0.81 | 1.21 / 0.52% / 0.027 |
| **`e2x` `J1382`** | primary unsub | 3.232* (+0.366*) | 2.79 | 2.712 | 0.700 / 0.604 / 0.718 | 2.74 | 0.830 | **0.6451** (+0.0223) | 0.79 / 0.59 | 0.94 / 0.62 | 1.18 / 1.04% / 0.016 |
| `e2x` `J1351` | comp. loose | 3.662* (+0.612*) | — | 2.735 | 0.688 / 0.610 / 0.690 | 2.52 | 0.835 | — | — | — | — |

*\*Diagnostic note on `e2x_J1382`/`J1351` Section A `k0` noise FSC:* In `fsc_check.py`, `k0` triggers where unmasked FSC first drops below `0.80`. For `e2_arm2m_J1380`/`J1386`, the ~6 Å micelle dip triggered `k0 = 7.10 Å` (45+ shells before crossing). For unsubtracted `e2x_J1382`, strong G-protein signal outside the mask kept unmasked FSC `> 0.80` until `k0 = 4.10 Å` (only 16 shells before `3.2 Å`), causing `/R+/A` mask-kernel convolution bleed into the phase-randomized curve. Mask-randomization-independent metrics (`phenix.mtriage = 2.79 Å`, `d_FSC_model 0.143 = 2.712 Å`, `CC_mask = 0.822`, `w − f = 0.016`) confirm `e2x_J1382` is genuine ~`2.71–2.79 Å` density without overfitting.

---

## 4. Cross-Experiment Benchmarking (`EXPT_1` vs `EXPT_2` vs `EXPT_1_AG` vs `EXPT_MON`)

| Metric | Published | `EXPT_1` arm2 (Opus, Lib ON) | `EXPT_1_AG` arm2 (AG, Lib ON) | `EXPT_1_AG` arm3 (AG, Lib ON, prev best) | **`e1_arm2m`** (AG, Lib ON + Mon) | `EXPT_2` arm2 (Opus, Lib OFF) | `EXPT_2` arm3_rep3 (Opus, Lib OFF, prev best) | **`e2_arm2m`** (AG, Lib OFF + Mon) | **`e2x`** (AG, Lib OFF + Mon + Adds) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Delivered hand | Right | Right | **Mirrored** | Right | **Right** | Right | Right | **Right** | **Right** |
| Consensus Sec A FSC (Å) ↓ | 2.469 | 2.436 | 2.314 | **2.298** | **2.306** | 2.961 | 2.771 | 2.798 | 2.837 |
| Consensus `mtriage` (Å) ↓ | 2.41 | — | 2.23 | 2.22 | **2.21** | 2.85 | 2.74 | 2.69 | 2.75 |
| Local Sec A FSC (Å) ↓ | 2.720 | 2.679 | 2.689 | **2.531** | **2.546** | 3.215 | 3.609 (dropped) | 3.034 | 3.232* (2.79 `mtriage`) |
| **Refined Pep Q (Cons)** ↑ | 0.6229 | 0.5753 | 0.6723 | 0.6711 | **0.6734** | 0.5512 | 0.6150 | 0.6699 | 0.5515 |
| **Refined Pep Q (Local, Primary)** ↑ | 0.6229 | 0.6560 | 0.6879 | 0.6907 | **0.6808** | 0.6582 | 0.5417 | **0.7074** (`0.7042` unsub) | **0.6451** |
| Local `Q_receptor` (fixed) ↑ | 0.675 | — | 0.740 | 0.737 | **0.744** | 0.680 | 0.577 | 0.704 | 0.700 |
| Local EMRinger ↑ | 2.63 | — | 2.23 | 2.78 | **3.31** | 2.43 | 1.23 | 2.41 (`3.01` unsub) | 2.74 |
| Orientation SCF (Local) ↑ | — | — | 0.863 | 0.846 | **0.897** | — | — | 0.892 | 0.830 |
| Active time (h) / CS GPU-h ↓ | — | 40.8 / 75.7 | 42.9 / 51.7 | 47.7 / 55.4 | **35.0 / 52.7** | — | — | 39.7 / 54.3 | **29.7 / 34.4** |
| Delivered Atomic Model | Yes | No | No | No | No | No | No | No | **Yes (Focused + 6-chain)** |
| Binding-state verdict | Single | — | Multi (artifact) | Multi (artifact) | Multi (3 pure states, unvalidated) | Single | Single | **Single (4-way proof)** | **Single (cryoDRGN + class3D)** |

---

## 5. Evaluation of `e2x_rep1` Explicit Adds (`out/e2x_models_vs_7s8l.json`, `out/e2x_model_q.json`)

### A. Offline *De Novo* Atomic Models Benchmarked Directly Against Deposited `7S8L`

Built strictly offline from FASTA sequences via Phenix `map_to_model` / `sequence_from_map` / `real_space_refine` (zero PDB templates, zero AlphaFold, zero ModelAngelo):

| Chain (`e2x` → `7S8L`) | Modeled / Ref Cα | In-Map Cα Median (Å) | In-Map Cα RMSD (Å) | Exact In-Register ≤ 2 Å | Backbone Trace ≤ 2 Å | Own-Model Q on Raw Map | Diagnosis |
|---|---:|---:|---:|---:|---:|---:|---|
| **Gα α5** (`A`→`B`, `J1382`) | 20 / 20 | **0.27** | **0.30** | **20/20 (100.0%)** | 20/20 (100.0%) | **0.747** | Publication-grade exact |
| **mini-GαqiN** (`A`→`B`, `J1339`) | 176 / 221 | **0.41** | **1.47** | **153/176 (86.9%)** | 166/176 (94.3%) | **0.690** | High accuracy |
| **MRGPRX2** (`R`→`R`, `J1382`) | 228 / 250 | **0.51** (`0.45` TM) | 3.28 (`2.97` TM) | **169/228 (74.1%)** (`79.9%` TM) | **217/233 (93.1%)** | **0.669** | **6/7 TMs spot-on** (`TM1–5, TM7` med `0.21–0.50 Å`, `92.8%` in-reg); **`TM6` slipped 3–6 res** (`0/27` in-reg) |
| **Cortistatin-14** (`P`→`A`, `J1382`) | 6 overlap (14 built) | 3.64 | 3.54 | 0/6 (0.0%) | 4/14 (28.6%) | 0.302 (`0.344` core) | **Found true binding pocket & backbone, shifted −1 residue in register** (`R3→N4 1.61 Å`, `N4→F5 1.10 Å`, `F6→W7 0.44 Å`) |
| **scFv16** (`S`→`E`, `J1339`) | 160 / 231 | 4.68 | 12.91 | 68/160 (42.5%) | 140/169 (82.8%) | 0.576 | Backbone traced well (`82.8%`), partial Ig-loop register swaps |
| **Gβ1** (`B`→`C`, `J1339`) | 319 / 337 | 6.74 | 16.73 | 80/319 (25.1%) | 234/319 (73.4%) | 0.527 | 7-bladed β-propeller trace good, inter-blade register swaps |
| **Gγ2** (`G`→`D`, `J1339`) | 20 / 51 | 26.55 | 24.75 | 0/20 (0.0%) | 6/20 (30.0%) | 0.449 | Flexible peripheral helix misassigned |

### B. Multi-Tool Coverage (5/5 Mandatory Stages Satisfied)

`e2x_rep1` ran quantitative controlled benchmarks across **Topaz** (`34` calls, kept + merged for `+725k` polar-enriched picks), **crYOLO** (`23`, dropped: `47–55%` recall), **cryoFILTER** (`15`, dropped: clean micrographs), **cryoDRGN 4.3.1** (`33`, kept: proved 100% peptide occupancy & `5.24°` rocking), **RELION 5.1.1** (`38`, 500k global + focused benchmark maps confirming CryoSPARC NU `+0.14 Å` lead and `+0.10 Å` pocket sharpening), **EMReady / LocScale / Phenix `map_sharpening` / DeepEMhancer** (`27+` calls; kept EMReady, Phenix, LocScale; dropped DeepEMhancer for 39% peptide clipping), **Phenix** (`63` calls, 19 subcommands), and **CCP4/REFMAC5** (`2`).

---

## 6. Operational & External Monitor Impact

- **Monitor Interventions (100% acked across all 3 arms; 0 crashes; 0 compactions):**
  - `e1_arm2m_rep1`: `2/2` acked (`MON-001` GPU-1 parallelization; `MON-002` rescued `task-p16` `pgrep` deadlock). Cut active time from `42.9 h` (`EXPT_1_AG arm2`) to **`35.0 h`** while fixing the mirrored-hand defect and lifting local FSC by `+0.143 Å`!
  - `e2_arm2m_rep1`: `7/7` acked (`MON-001`/`MON-002` stopped Topaz pilot over-tuning; `MON-003` broke single-GPU `hetero_refine` bottleneck; `MON-005`/`MON-006` audited mask bleed & local refinement).
  - `e2x_rep1`: `4/4` acked (`MON-001` caught a hung `topaz preprocess -t 8` fork deadlock; `MON-002`–`MON-004` kept 3 parallel closing tracks moving to finish in `29.7 h` active / `34.4 GPU-h` with `0` continuations!).
- **Cross-arm particle overlap (`out/s5_jaccard.json`, 37.5 Å match radius):** `e1_arm2m` vs `e2_arm2m` = `0.278`, `e2_arm2m` vs `e2x` = `0.231`, `e1_arm2m` vs `e2x` = `0.192` — reflecting genuinely distinct picking pipelines (Denoised Template + `rebalance_3D` vs Pure Topaz ResNet8 vs Template ∪ Topaz-unique).
- **Recovered files:** `J1382_emready_J1405.mrc` (`95.5 MB`) was recovered read-only from `cryosparc-master-0:/mnt/cryosparc-data/.../J1405/emready_j1382.mrc` to `EXPT_MON/eval_rep1/recovered/J1382_emready_J1405.mrc`. The sole remaining uncollected file on PRISM NFS is the derivative `J1339_relion_postprocess_Global.mrc` (not needed for any ground-truth metric).

---

## 7. Decision Synthesis: Which Arm Does Best?

1. **Best Overall Map Quality & Resolution (All-Around Winner): `e1_arm2m_rep1` (EXPT_1 Library ON + Monitor)**
   - Wins **consensus resolution** (`2.21 Å` `mtriage` — all-time best across all experiments; `2.306 Å` Section A FSC; `2.102 Å` `d_FSC_model 0.143`), **local resolution** (`2.47 Å` `mtriage`; `2.546 Å` Section A FSC; `2.334 Å` `d_FSC_model 0.143`), **receptor Q-score** (`0.744` — all-time best), **EMRinger** (`4.36` cons / `3.31` local — all-time best agent scores), **orientation isotropy** (`SCF = 0.897` — all-time best), **coordinate precision** (`0.31 Å` cons err, `0.25 Å` diff vs pub), **lowest overfitting** (`w − f = 0.006 / 0.010`), and **0.00% rotamer & Rama outliers**, all in `35.0 h` active time (`7.9 h` faster than unmonitored `EXPT_1_AG arm2`) and **right-handed**.
   - *Sole caveat:* Like `EXPT_1_AG`, it claimed 3 discrete peptide states (`J1439`–`J1441`) which have not yet been put through Section 6 solvent-control tests (and in `EXPT_1_AG`, similar splits failed Section 6).
2. **Best Primary-Endpoint Peptide Clarity & Best Library-OFF Performance: `e2_arm2m_rep1` (EXPT_2 Library OFF + Monitor)**
   - Delivered the **highest refined-model peptide Q-score of any `agy` run in project history** (**`0.7074`** primary subtracted `J1380`, confirmed by **`0.7042`** unsubtracted `J1386`, **`+0.0845`** above published `0.6229`, `CC_pep = 0.63–0.64`) **without the guidance library and without RBMC**, while also making the **scientifically sound single-state heterogeneity conclusion** (4-way proof).
   - **Massive recipe takeaway:** Combining `e1_arm2m`'s **RBMC + `view_norm_alpha`/`rebalance_3D`** with `e2_arm2m`'s **50-group SerialEM BIS optics + zero-bleed subtracted tight-prior (`2.0° / 1.5 Å`) local refinement + anti-artifact 4-way heterogeneity discipline** would likely push past **both** `2.20 Å` global AND `> 0.72` refined peptide Q!
3. **Best End-to-End Structural Biology Workflow & Multi-Tool Discipline: `e2x_rep1` (EXPT_2 + Monitor + Explicit Adds)**
   - Completed fastest (`29.7 h` active, `34.4` CryoSPARC GPU-h, `0` continuations), beat published `EMD-24896` on local refined peptide Q (`0.6451` vs `0.6229`), satisfied **5/5** mandatory external-tool stages, and proved offline template-free Phenix modeling can already nail **6/7 GPCR TM helices at `0.21–0.50 Å` median error** and **`Gα α5` at `0.30 Å` RMSD** — while honestly exposing the current offline de novo ceiling (`TM6` slip, `-1` peptide register shift, Gβ1 propeller swaps) and the map-quality opportunity cost (`-0.062` peptide Q vs `e2_arm2m`) when splitting a single run's time budget across 10+ external tools and de novo model building without ModelAngelo/AlphaFold weights.
