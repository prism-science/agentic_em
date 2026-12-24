# Processing Route & Multi-Tool Benchmark Report — MRGPRX2–Cortistatin-14–mini-GαqiN–Gβ1–Gγ2–scFv16

**Project / Workspace:** `X2_C14` / `monv_e2xv_rep1` (`W27`)  
**Starting Data:** `preprocessing` (`W1`), `J5` (4,161 micrographs, Session 1 `20210311*`, 50.74 e⁻/Å²) + `J6` (8,137 micrographs, Session 2 `20210312*`, 47.87 e⁻/Å²) = **12,298** micrographs (`200 keV` Talos Arctica, Gatan K3 counting, `0.91 Å/px`, `Cs = 2.7 mm`, 60 frames, SerialEM 5×5 multishot).  
**Notebook:** `/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL/runs/e2xv_rep1/notebook.md`

---

## Executive Summary

Starting from 12,298 preprocessed micrographs, we systematically benchmarked CryoSPARC alongside every major external cryo-EM software suite (**Topaz**, **crYOLO**, **cryoFILTER**, **cryoDRGN**, **RELION 5.1.1**, **DeepEMhancer**, **EMReady 1.3**, **LocScale 2.4.1**, **Phenix 2.1**, and **CCP4 `cbuccaneer` / `servalcat` / `findmysequence` / `checkmysequence`**), keeping only methods that objectively improved map or model quality:

1. **Micrograph QC & 50 SerialEM Optics Groups (`J1604`, `J1730`):** Curated **12,190** high-quality micrographs (median CTF fit `3.19 Å`; visually retained a 391-micrograph ultra-thin-ice cluster with median CTF fit `2.77 Å`). Discovered strong beam-image-shift–dependent astigmatism (`49–363 Å`) across the 5×5 SerialEM array (`_000.._024`) in both sessions and mapped 100% of particles to **50 optics groups `(session, shot % 25)`**, which later removed `0.28%` anisotropic magnification and sharpened the global B-factor by **`+16.1 Å²`**.
2. **Multi-Tool Picking & Filtering Benchmark (`J1605`–`J1680`):** On a fixed 1,000-micrograph benchmark (`J1605.split_0`), **CryoSPARC Template Picker** doubled clean intact complex yield vs Blob Picker (`209.2` vs `91.2–100.7/mic`), **fine-tuned Topaz (`resnet8_u64`)** outperformed general **crYOLO** by `+32.0 pp` held-out clean recall (`87.8%` vs `55.8%`, `3×` better at low defocus) with zero overfitting, and **cryoFILTER v1.0** achieved `ROC-AUC = 0.941` for crystalline ice contamination (`99.6%` clean retention) while showing `ROC-AUC = 0.482` for micelle vs complex separation. Deploying a **deduplicated `Template 12k ∪ Unique Topaz 12k`** union (`7,892,674` extracted particles) followed by 2-round multi-reference 3D Heterogeneous Refinement (`J1696`–`J1707`) and one fast 2D cleanup (`J1714`–`J1715`) yielded **2,565,182 ultra-pure intact complexes** — with **unique Topaz picks contributing 521,528 clean particles (`20.33%`) and 31–46% of rare tilted/top-oblique views**, producing near-perfect 3D angular isotropy (`SCF* = 0.803`, `0.00%` empty Fourier bins, `cFAR = 0.65`).
3. **Absolute Handedness Verification & 2.89 Å Full-Complex Consensus (`J1718`–`J1785`):** 6D right-handed α-helix fitting + `phenix.map_correlations` (`CC_mask = 0.723` flipped vs `0.378` original) caught and corrected inverted handedness on the 500k scout (`J1733`, `3.05 Å`) before modeling. Full 2.56M consensus NU-Refinement with 50-group higher-order CTF + per-particle defocus (`J1732` → right-handed `J1783`, `2,534,187` ptcls) reached **`2.89 Å` GSFSC** (`2.60 Å` median local res at G-protein vs `2.79 Å` at MRGPRX2 and `2.85 Å` at the cortistatin-14 pocket).
4. **3D Heterogeneity (cryoDRGN v4.3.1, `J1779`–`J1782`, `J1799`–`J1800`):** Standalone cryoDRGN (`zdim=8`, 495,539 particles, `D=128`) revealed a **single predominant cortistatin-14–bound state** (no apo/empty-pocket subpopulation ≥5%), plus four raw-image–validated modes: a `19.7%` low-SNR tail (`PC1`), `+76%` detergent micelle asymmetry (`PC2`), `2.24 Å` receptor–G-protein hinge shifting (`PC3`), and a minor `10.15%` internal 7TM/waist conformational variant (`PC4`, `C6+C11`). Removing the `19.7%` cryoDRGN low-SNR tail (`J1799` vs `J1800`) preserved/slightly improved pocket FSC (`2.98` vs `2.99 Å`) and B-factor with 20% fewer particles.
5. **RELION 5.1.1 vs CryoSPARC v5 Benchmark (`J1854`):** Fresh gold-standard CUDA `relion_refine` on the exact same 495,539 particles independently confirmed the right-handed complex (`CC = 0.755`), while identical-mask `relion_postprocess` / `--locres` proved CryoSPARC NU-Refine outperforms RELION Global by `0.32–0.46 Å` FSC (`3.08` vs `3.40 Å` auto-tight; `3.24` vs `3.69 Å` receptor+pocket) and `0.50–0.60 Å` median local resolution.
6. **Closed-Loop Atomic Modeling & Model-Guided Map Improvement (Phenix 2.1 + CCP4 `servalcat`/`findmysequence`/`checkmysequence`):**
   - **Phase 1 (3.05 Å `J1733_RH`):** De novo `phenix.map_to_model` traced 899 residues across 5 large subunits and generated 4 exact right-handed model-guided masks (`mask_receptor_pocket.mrc`, `mask_gprotein_subtract.mrc`, `mask_orthosteric_pocket.mrc`, `mask_full_protein_tight.mrc`).
   - **Phase 2 (2.89 Å `J1732_RH`):** Built and Phenix-refined a complete, register-verified **6-chain complex** (**797 res**, all 5 protein chains `checkmysequence SI = 100%, 0 shifts`; `CC_mask = 0.635` opt / `0.676` unsharp, `EMRinger = 2.514`, `med Q = 0.621`, `Clashscore = 3.71`, `Rama Fav = 92.33%`, `Rot Out = 0.00%`, `S:C159–C229 = 2.04 Å`), diagnosing that CryoSPARC's global `B = -129.7 Å²` over-sharpened the receptor vs half-map-optimal `B = -69.4 Å²`.
   - **Model-Guided Local Refinement (`J1790_RH` vs `J1798`):** Feeding `mask_receptor_pocket.mrc` into unsubtracted Local Refinement (`J1790`, `refine_FSC_noise_sub=true`) improved the cortistatin-14 orthosteric pocket masked GSFSC by **`+0.20 Å` (`2.87 → 2.67 Å`, `2.64 Å` at `d_rand = 7 Å`)**, whereas G-protein-subtracted `J1798` (`refine_FSC_noise_sub=false`) peaked at Iter 4 (`2.74 Å`) and suffered mask-boundary overfitting thereafter.
   - **Phase 3 (2.67 Å `J1790_RH`):** Re-refining against our model-guided focused map unlocked **de novo resolution of MRGPRX2 ECL2 (`165–180`) and the non-canonical TM4–TM5 disulfide `R:C168–C180` (`SG–SG = 2.03 Å`, `Q = 0.661/0.597`)**, added **+35 MRGPRX2 residues (`191 → 226` aa; `checkmysequence` E-value `1.8e-09 → 1.6e-55`)**, lowered `d_FSC_model(0.5)` by **`-3.93 Å` (`7.25 → 3.32 Å`)**, **more than doubled cortistatin-14 `CC(P)` (`0.336 → 0.6965` opt / `0.7245` unsharp)**, and lifted **cortistatin-14 Pintilie Q-score `2.6×` (`0.227 → 0.593`, all 6 residues `R3–K8` `Q = 0.500–0.694`, unbiased `servalcat` omit Fo–Fc `+6.39σ`)**, unambiguously resolving **`P:3 ARG` forming dual salt bridges to MRGPRX2 `D184` (`3.13 Å`) and `E164` (`3.44 Å`)**.
7. **Post-Processing Benchmark (`J1855`–`J1858`):** Quantitatively benchmarked **DeepEMhancer** (`highRes`/`tightTarget`/`wideTarget`), **EMReady 1.3**, **LocScale 2.4.1** (`EMmerNet`/`Baseline`), `phenix.auto_sharpen`, `phenix.map_sharpening`, `phenix.resolve_cryo_em`, and `relion_postprocess`. Discovered that DeepEMhancer `tightTarget`/`highRes` severely clip flexible N-terminal cortistatin-14 (`ARG3 Q: 0.339 → 0.091`), whereas `wideTarget` preserves it (`Q = 0.341`), **EMReady 1.3** wins receptor clarity + 99% micelle suppression (`Q_R med = 0.657–0.666`), **LocScale EMmerNet** wins peptide+receptor CC (`CC_P = 0.350`, `Q_P = 0.231`), and **conservative half-map analytical sharpening** is optimal for non-ML atomic refinement.

---

## Stage-by-Stage Processing Account & Quantitative Benchmarks

### Stage 1: Exposure QC, Micrograph Curation & Optics Groups (`J5`/`J6` → `J1604`)
- **Inputs:** `J5.exposures` (4,161, S1 `20210311*`, `50.74 e⁻/Å²`) and `J6.exposures` (8,137, S2 `20210312*`, `47.87 e⁻/Å²`), total `12,298` micrographs (`0` NaNs).
- **Quality:** Median CTF fit `3.19 Å` (`P99 = 3.65 Å`), median defocus `1.19 µm`, median astigmatism `171 Å`, median rigid motion `11.0 px` (`10.0 Å`).
- **Key QC catch:** Scatter analysis revealed 391 micrographs (48 S1, 343 S2) with low relative ice thickness (`0.974–0.985`, median CTF fit `2.77 Å`). Visual inspection (`figures/sample_micrographs.png`) confirmed ultra-thin, high-contrast vitrified ice packed with particles → retained. Conversely, local defocus span `>1,500 Å` cleanly isolated foil-edge micrographs.
- **Curation (`J1604`, `curate_exposures_v2`):** Thresholds `ctf_fit ≤ 4.5 Å`, `df_avg 0.30–3.50 µm`, `astig ≤ 1,000 Å`, `ice_rel 0.80–1.10`, `motion ≤ 60 px`, `df_range ≤ 1,500 Å` → **12,190 accepted** (`4,080` S1 [98.05%], `8,110` S2 [99.67%]), 108 rejected (`0.88%`).
- **Optics Groups:** 100% of filenames follow `<session>_<nav>_<shot>.tif` with a 5×5 SerialEM beam-image-shift array (`_000.._024`; 50 second-pass shots `_025.._049` folded via `mod 25`) exhibiting systematic shot-dependent astigmatism (`49–284 Å` in S1; `87–363 Å` in S2) → mapped to **50 optics groups** in `J1730`.

---

### Stage 2: Picking & Filtering Multi-Tool Benchmark (CryoSPARC Blob & Template vs Topaz vs crYOLO vs cryoFILTER)

We established a fixed 1,000-micrograph benchmark set (`J1605.split_0`) from `J1604.exposures_accepted` (`box = 320 px` cropped to `96 px`, `3.033 Å/px`, Nyquist `6.07 Å`) to benchmark all five picking/filtering tools apples-to-apples:

| Tool / Method | Job UID(s) | Picks (1k mics) | Picks/mic | `J1636` Clean Recall (≤40 Å) | Q1 Low-df Recall (`<0.96 µm`) | Clean Intact 2D Yield (1k) | Ice `#20` Overlap | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **CryoSPARC Blob Picker** (`90–150 Å`) | `J1606`→`J1610`→`J1617`→`J1631`→`J1636` | 498,844 (429,965 ext) | 498.8 | 100.0% (ref: 100,690) | ref | **100,690 (100.7/mic)** (13 classes) | 100% (4,841) | **Bootstrap only** (used to seed templates & Topaz) |
| **CryoSPARC Template Picker** (13 templates, `140 Å`) | `J1637`→`J1646`→`J1647`→`J1649`→`J1661` | 702,673 (626,385 ext) | 702.7 | **81.1%** (recentered) | high | **209,244 (209.2/mic)** Tier-1 (19 classes; `230.7/mic` T1+2; `2.29×` Blob!) | low | **KEPT (full 12k)** |
| **crYOLO 1.9.9** (`gmodel_phosnet_202005_N63_c17.h5`, `t≥0.40`) | `J1648` (External) | 497,423 | 497.4 | **55.8%** (55.1% of `J1649`) | **25.7%** (vs 61.5% Q4) | — *(dropped: severe low-df bias)* | **7.3%** | **DROPPED** (severe low-defocus bias & lower recall than Topaz) |
| **Topaz 0.3.20** (fine-tuned `resnet8_u64`, ep11, 300 train / 700 test, `t≥+7.0`) | `J1665` (External) | 474,729 | 474.7 | **87.8%** held-out (`63.1%` of `J1649`, zero overfit!) | **75.7%** (`3×` crYOLO!) | Adds **137,730 unique picks** (>40 Å from `J1646`) | 14.3% (`0.58%` in cryoFILTER mask) | **KEPT (full 12k deduplicated union with Template!)** |
| **cryoFILTER v1.0** (`22700873`, chosen over v1.1 after pilot `0.00%` vs `4.26%` false-pos) | Standalone GPU 1 | 1,000 mics (med `1.00%` area masked) | — | **99.60%** clean retention at `75 Å` | — | Ice `#20` vs clean: **`ROC-AUC = 0.941`, `PR-AUC = 0.708`**; Complex vs micelle: `ROC-AUC = 0.482` | Removes **56.2%** of `#20` | **Benchmarked & documented** (grids already 99% clean; Topaz + 2D remove >99% ice `#20`) |

- **Full-Dataset Deduplicated `Template 12k ∪ Unique Topaz 12k` Production (`J1663`–`J1680`):**
  - 19 refined templates from `J1661` picked across all 12,190 mics (`J1666`/`J1667` → `J1675` `CalNCC ≥ 0.41`, power `750–1300`: `7,098,913` picks) → **`J1676`**: **6,327,819** extracted particles (`320 → 96 px`).
  - Topaz `model_best_epoch11.sav` deployed across all 12,190 mics (`J1671`, `5,772,416` picks at `t ≥ +7.0`). CPU KD-tree deduplication (`≤40 Å`) against `J1675` exported **`J1677`** (`1,576,389` ultra-high-confidence unique Topaz picks at `t ≥ +10.5`, verified on `1k` to lift Tier-1 recall from `77.6% → 85.9%`) → **`J1680`**: **1,564,855** extracted particles.
  - **Combined deduplicated full-dataset stack:** **7,892,674 particles** (`647.5/mic`).

---

### Stage 3: 3D Multi-Reference Cleaning, 2D Curation & Picker Provenance (`J1672`–`J1715`)
- **Ab-Initio References & Decoys (`J1672`–`J1674`):** 3-class intact Ab-Initio on `J1661` (`209k`) produced crisp intact GPCR–G-protein–scFv16 reference `J1672.volume_class_0` (`54.9%`) and flexible-hinge `volume_class_2` (`27.0%`); 3-class decoy Ab-Initio on 24 pure empty-micelle/junk classes (`J1673` → `J1674`, `131.7k`) produced noise, smooth empty-micelle, and aggregate decoy sinks.
- **2-Round Multi-Reference 3D Heterogeneous Refinement (`J1696`–`J1707`):** Randomized 50/50 split (`J1697`) across both H200 GPUs converged identically to `0.02%`:
  - **Round 1 (`J1696`/`J1698`, 5 classes):** Class 0 intact = **3,532,592 (`44.8%`)**, Nyquist-limited `6.26 Å` (`FSC@Nyq = 0.728/0.723`); rejected streaked C1 (`15.9%`) and decoys C2–C4 (`39.3%`).
  - **Round 2 (`J1704`/`J1705`, 6 classes: 3× intact + 3× decoys):** **3,180,591 (`90.0%`)** intact (`FSC@Nyq = 0.64–0.72`).
  - **3D-Recentered Duplicate Removal (`J1707`, 40 Å):** **3,168,033 unique intact particles** (0.39% duplicates removed).
- **Final Binned 2D Cleanup (`J1714` → `J1715`):** A 200k purity check (`J1709`) revealed `78.8%` intact complexes and `21.2%` residual double-micelle/neighbor contamination. One fast 100-class binned 2D cleanup (`J1714`, 32 min) + `select_2D` (`J1715`, 59 clean intact classes, preserving rare tilted/top views) yielded **2,565,182 ultra-pure intact complexes** (`80.97%` retention).
- **Exact Final Picker Provenance (Major Topaz Contribution):**
  - CryoSPARC Template (`J1676`): **2,043,654 (`79.67%`)**
  - **Unique Topaz (`J1680`, >40 Å from Template): `521,528 (20.33%, +25.5% gain)`** — with higher R1–R2 survival (`45.47%` vs `38.82%`) and **31–46% enrichment in crisp 6.3 Å tilted/top-oblique views (`#79: 46%`, `#91: 44%`, `#71: 42%`, `#40: 40%`)**, directly rescuing under-represented views!

---

### Stage 4: Full-Resolution Refinement, Handedness Verification & Consensus Map (`J1718`–`J1785`)
- **Full-Res Extraction (`J1718`):** `288 px` (`0.91 Å/px`, `262.1 Å`, `output_f16=true`, 3D-recentered) → **2,564,132 particles** (`99.96%` retained, median shift `0.425 px`).
- **50 SerialEM Optics Groups (`J1730`):** Assigned 100% of particles to `0..24` (S1) and `25..49` (S2) (min `26.5k`, med `47.3k`, max `75.0k`/group).
- **500k Scout NU-Refine & Handedness Verification (`J1731` → `J1733` → `J1752`):** Reached **`3.05 Å` GSFSC** (`B = -125.6 Å²`, `cFAR = 0.59`). 6D fitting of an ideal right-handed 16-aa α-helix proved `J1733`/`J1696` were **left-handed**: Original `CC_mask = 0.3779` vs **Flipped (`vol_flip` / `xyz_roll1`) `CC_mask = 0.7230` (`+0.3451`)**. Flipped all downstream deliverables via CryoSPARC's exact `vol_flip` operator (`max_abs_diff = 1.79e-7`).
- **Full 2.56M Consensus NU-Refinement (`J1732` → `J1783` RH, `J1784` LocRes, `J1785` Orient):**
  - **2,534,187 accepted particles → `2.89 Å` GSFSC** (auto-tight corr; `2.84 Å` uncorr; `2.87 Å` resmask).
  - **50-Group CTF & Per-Particle Defocus Refinement:** Removed median `0.279%` anisotropic magnification (`0.232–0.326%`), `0.168 mrad` beam tilt, `666 Å` trefoil, `101.6k Å` tetrafoil, and `89.6 Å` median per-particle `|Δdf|`, sharpening global B-factor from **`-145.8 → -129.7 Å²` (`+16.1 Å²`)**.
  - **Orientation Diagnostics (`J1785`):** **`0.00%` empty bins**, **`SCF* = 0.803`**, **`cFAR = 0.65`** (`2.66–3.02 Å`), **`tFAR = 0.74`** (`2.53–2.96 Å`).
  - **Local Resolution (`J1784`, strict `FSC = 0.500`):** Best `2.39 Å`; median **`2.60 Å`** (G-protein+scFv16), **`2.79 Å`** (MRGPRX2+α5), **`2.85 Å`** (cortistatin-14 pocket; masked `0.143` GSFSC = `2.87 Å`) — identifying a clear `0.19–0.25 Å` hinge-flexibility gradient limiting receptor/pocket resolution.
  - Zero coordinate drift vs `J1733_RH` (`<0.01 Å`, masked CC = `0.9855`).

---

### Stage 5: 3D Heterogeneity — Standalone cryoDRGN v4.3.1 (`J1779`–`J1782`, `J1799`–`J1800`)
- **Setup:** Exported `J1733` (`495,539` aligned particles), downsampled to `D = 128` (`2.0475 Å/px`, Nyquist `4.10 Å`; `backproject_voxel` sanity check `CC = +0.8947`), trained `cryodrgn train_vae` (`zdim = 8`, 512×3 enc/dec, `--enc-mask 61`, `--amp`, 25 epochs, loss `0.5500 → 0.5479`), and ran `cryodrgn analyze --pc 4 --ksample 20` (weighted mean vs `J1733_RH_128`: `CC_full = 0.964`, `CC_rec = 0.953`, `CC_pocket = 0.976`).
- **Conformational & Binding-State Findings:**
  - **Single predominant cortistatin-14–bound state:** All 20 k-means clusters retain stoichiometric scFv16 (`0.92–1.01`) and strong orthosteric cortistatin-14 density (`Cst14_FoFc_peak / G = 1.99–2.33`); no apo/empty-pocket subpopulation ≥5% exists under 100 µM saturating peptide.
  - **PC1 (`19.8%` var):** Isolates a `19.7%` low-SNR tail (`C0–C3`, `97,624` ptcls). Equal-N raw-image `backproject_voxel` proved **`+0.098` higher half-map FSC at `4.1 Å`** (`0.505` vs `0.407`) for curated vs `C0–C3`.
  - **PC2 (`14.8%` var):** `+76%` asymmetric detergent micelle belt variation (`mic/G: 0.213 → 0.409`), directly explaining why model-guided micelle exclusion is critical.
  - **PC3 (`12.7%` var):** `2.24 Å` diagonal receptor–G-protein shift vs rigid G-protein/scFv16 (`CC_scfv = 0.994`), motivating receptor-focused Local Refinement.
  - **PC4 (`12.0%` var):** Genuine internal 7TM/intracellular-waist conformational variant (`C6+C11`, `50,301` ptcls = `10.15%`, high SNR `cross_cor = 113–117`): raw-image inter-state `CC_rec` drops to `0.924` (well below `0.951` half-map ceiling) while G-protein stays `0.980`.
- **High-Res CryoSPARC Validation (`J1799` vs `J1800`):** Imported curated subsets into `W27` (`J1779` high-SNR 397.9k, `J1780` core 347.6k, `J1781` PC4-neg 50.3k, `J1782` compact-micelle 74.7k). Focused Local Refinement on `J1779` (`J1799`) vs unfiltered `J1733` (`J1800`) gave slightly better pocket FSC (`2.98` corr / `2.96` raw vs `2.99 / 2.99 Å`) and sharper B-factor (`-133.9` vs `-134.4 Å²`) with 20% fewer particles, confirming `C0–C3` contributed zero net high-resolution signal.

---

### Stage 6: 3D Refinement — RELION 5.1.1 vs CryoSPARC v5 Benchmark (`J1854`)
- **Apples-to-Apples Setup:** Exported `J1733` (`495,539` ptcls, `288³`, `0.91 Å/px`, 50 optics groups) via `csparc2star.py` (5k-ptcl `relion_reconstruct` sanity check `LP8 CC = +0.9483`). Because Open MPI 4.1.6 aborts on underscores in the pod hostname `pod-e2xv_rep1`, we ran genuine gold-standard disjoint half-sets (`247,835` / `247,704`) independently with standalone CUDA `relion_refine` (fresh global search from `15 Å` against right-handed `J1733_RH`, `hp2 → hp6`, `sigma_ang = 1.0`, `pad = 2`, Scheres 2012 Wiener FSC regularization), followed by full-box `288³` `relion_reconstruct --ctf` on converged Iter 11 poses.

| Metric (Identical 495,539 ptcls & Identical Masks) | CryoSPARC v5 `J1733_RH` NU-Refine | RELION 5.1.1 Global (`J1854`) | Δ (RL − CS) | Map-to-Map CC |
|---|---:|---:|---:|---:|
| `relion_postprocess` Auto-Tight (`J1733_RH_mask_fsc_auto`) | **3.08 Å** (`B = -88.5 Å²`) | 3.40 Å (`B = -95.2 Å²`) | **+0.32 Å (CS better)** | 0.755 |
| `relion_postprocess` 6-Chain Protein (`mask_full_protein_tight`) | **3.12 Å** (`B = -90.5 Å²`) | 3.45 Å (`B = -83.0 Å²`) | **+0.33 Å (CS better)** | 0.728 |
| `relion_postprocess` MRGPRX2+Pocket (`mask_receptor_pocket`) | **3.24 Å** (`B = -98.3 Å²`) | 3.69 Å (`B = -104.3 Å²`) | **+0.46 Å (CS better)** | 0.704 |
| `relion_locres` Median Full Protein / G-Protein | **3.29 Å / 3.27 Å** | 3.87 Å / 3.87 Å | **+0.58 / +0.60 Å (CS better)** | — |
| `relion_locres` Median MRGPRX2 / Cortistatin-14 Pocket | **3.51 Å / 3.52 Å** | 4.03 Å / 4.01 Å | **+0.52 / +0.50 Å (CS better)** | — |

- **Decision:** RELION 5.1.1 independently validated our right-handed complex structure (`CC = 0.755`), while CryoSPARC NU-Refine decisively won by `0.32–0.46 Å` FSC and `0.50–0.60 Å` local resolution due to non-uniform micelle regularization and 50-group higher-order CTF aberration refinement (not exported by `csparc2star.py`). **Kept CryoSPARC NU/Local Refinement as primary; imported RELION map as `J1854`.**

---

### Stage 7: Model-Guided Receptor-Focused Local Refinement & Subtraction (`J1786`–`J1802`)
Using our Phase 1 atomic-model-derived masks (`J1786` `mask_receptor_pocket_LH`, `J1787` `mask_gprotein_subtract_LH`, `J1788` `mask_orthosteric_pocket_LH`), we benchmarked unsubtracted vs G-protein-subtracted focused Local Refinement on all `2,534,187` particles:

| Reconstruction (`2,534,187` ptcls) | `mask_receptor_pocket` FSC (`d_rand=7Å / 5Å`) | `mask_orthosteric_pocket` FSC (`d_rand=7Å / 5Å`) | Blocres (`FSC=0.5`) Receptor / Pocket Med | Verdict |
|---|---:|---:|---:|---|
| **`J1732_RH`** (Global Consensus) | 2.86 / 2.87 Å | 2.86 / 2.87 Å | **2.79 Å** / 2.85 Å | **KEPT — Primary Full-Complex Map** |
| **`J1790_RH`** (Track 1 Unsub Focused, `noise_sub=true`) | **2.79 / 2.82 Å** | **2.64 / 2.67 Å (`+0.20 Å`!)** | 3.01 Å / **2.84 Å** (`p25 2.74 Å`) | **KEPT — Primary Receptor+Pocket Map** |
| `J1798_RH` Iter 4 (Track 2 Sub Peak, `noise_sub=false`) | 2.76 / 2.76 Å | 2.71 / 2.74 Å | — | **DROPPED** (Iter 4–11 suffered subtraction-edge overfitting: outer mask artificially climbed `2.76 → 2.40 Å` while pocket degraded `2.74 → 2.95 Å`) |

---

### Stage 8: Post-Processing Benchmark (`J1855`–`J1858`)
Benchmarked 13 methods on `J1790_RH` (2.67 Å pocket) and 10 on `J1732_RH` (2.89 Å full) against our audited Phase 2 model (`phase2_consensus_refined.cif`):

| Method (on `J1790_RH` 2.67 Å Pocket) | `CC(MRGPRX2)` | `CC(Cst14)` | `EMRinger(R)` | `Q(R)` mean (med) | `Q(Cst14)` mean (med) | `Mic/R` (↓ better) | `P-surv` (peptide retention) | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `raw_unsharpened` | 0.680 | 0.300 | 1.75 | 0.504 (0.589) | 0.212 (0.356) | 0.521 | 42% | **PRIMARY DELIVERABLE** |
| **`phenix_halfmap_sharp`** (non-ML) | 0.633 | 0.268 | **2.15** | 0.502 (0.592) | 0.170 (0.268) | 0.488 | 31% | **KEPT (Primary refinement map; `B=-69.4` on `J1732`, `B=-81.5` on `J1790`)** |
| `relion_postprocess` (`B = -91.7 Å²`) | 0.608 | 0.243 | **2.15** | 0.500 (0.597) | 0.157 (0.272) | 0.215 | 27% | **KEPT (FSC/Guinier check)** |
| `cryosparc_sharp` / `phenix.auto_sharpen` | 0.557 / 0.553 | 0.207 / 0.210 | **2.15** | 0.488 / 0.486 | 0.135 / 0.139 | 0.463 | 23% | Over-sharpened for flexible receptor/peptide |
| `phenix.resolve_cryo_em` | 0.584 | 0.215 | 1.18 | 0.482 (0.592) | 0.107 (0.111) | 0.163 | 23% | Tracing aid only (lower `EMR_R` & `Q_P`) |
| `deepemhancer_highRes` / `tightTarget` | 0.594 / 0.613 | 0.265 / 0.261 | 1.38 / 1.24 | 0.417 / 0.410 | 0.079 / 0.087 | 0.018 / 0.008 | **22% / 20% (CLIPPED!)** | **DROPPED** (clips N-term Cst14 `ARG3 Q: 0.339→0.091`) |
| **`deepemhancer_wideTarget` (`J1857`)** | 0.633 | 0.287 | 1.63 | 0.437 (0.522) | 0.137 (0.168) | 0.046 | 31% | **KEPT (aux visual; restores `ARG3 Q=0.341`, 91% micelle cut)** |
| **`emready_1.3` (`J1855`, `J1858`)** | 0.682 | 0.279 | 1.52 (`2.96` J1732) | **0.527 (0.657)** | 0.135 (0.247) | **0.006** | 32% | **KEPT (aux visual; #1 receptor clarity & 99% micelle cut)** |
| **`locscale_emmernet` (`J1856`)** | **0.693** | **0.350** | 0.66 | 0.474 (0.566) | **0.231 (0.345)** | 0.467 | **53%** | **KEPT (aux visual; #1 peptide CC/Q without clipping)** |

---

### Stage 9: Atomic Model Building, Phenix Refinement, Model-Guided Improvement & Full Validation

- **Building Tool Benchmark (`phenix.map_to_model` vs CCP4 `cbuccaneer`):** `cbuccaneer` (5 cycles on unmasked P1 cell) bloomed into solvent and suffered widespread sequence mis-assignments caught by `checkmysequence`; we kept strictly **`phenix.map_to_model` + `phenix.fit_loops` + `findmysequence` / `checkmysequence`-verified chains + `servalcat` unbiased Fo–Fc omit maps + `phenix.real_space_refine`** (`scattering_table=electron`).
- **How the Atomic Model Improved the Map — and How the Improved Map Unlocked the Binding Site:**
  1. Phase 1 de novo tracing (`899 res` on 3.05 Å `J1733_RH`) yielded exact atomic-derived masks (`mask_receptor_pocket.mrc`, `mask_gprotein_subtract.mrc`, `mask_orthosteric_pocket.mrc`, `mask_full_protein_tight.mrc`) that excised the noisy LMNG/GDN/CHS micelle belt and G-protein hinge.
  2. Feeding `mask_receptor_pocket.mrc` into CryoSPARC Local Refinement (`J1790_RH`) improved the orthosteric pocket masked GSFSC by **`+0.20 Å` (`2.87 → 2.67 Å`, `2.64 Å` at `d_rand = 7 Å`; `mtriage` `2.90 → 2.73 Å`)**.
  3. Phase 3 modeling against `J1790_RH` resolved **MRGPRX2 ECL2 (`165–180`) + canonical TM4–TM5 disulfide `R:C168–C180` (`SG–SG = 2.03 Å`) de novo**, added **+35 MRGPRX2 residues** (`191 → 226` aa), fixed subtle TM3/TM7 shifts (`checkmysequence` E-value `1.8e-09 → 1.6e-55`), and unambiguously locked **cortistatin-14 (`R3–K8`: `RNFFWK`)** (`findmysequence` independent top hit; 8-pose RSR winner by `+0.05 to +0.26 ΔCC_P`), resolving **`P:3 ARG` forming dual salt bridges to `R:184 ASP` (`3.13 Å`) and `R:164 GLU` (`3.44 Å`)** while `F5–F6–W7–K8` pack against TM6/TM7/ECL2 (`F239/Q242/W243/H261/C180`). Solvent-exposed terminal residues `P1–C2` and `T9–K14` (including the outer `C2–C13` disulfide loop) fade cleanly into solvent and are honestly left unmodeled rather than over-built.

#### Complete Final Atomic Model Validation Metrics (Before vs After Model-Guided Map Improvement)

| Validation Metric | Phase 2 Full 6-Chain Model (`J1732_RH`, 2.89 Å Consensus) | Phase 2 Receptor Subset on `J1732_RH` (Before) | **Phase 3 Focused Model on `J1790_RH` (2.67 Å Pocket, After)** | Improvement (After − Before) |
|---|---:|---:|---:|---:|
| **Primary Refinement Map (Non-ML)** | `J1732_RH_opt_b69` (`B=-69.4 Å²`) | `J1732_RH_opt_b69` | **`J1790_RH_opt_xyz` (`B_eff=-81.5 Å²`)** | Model-guided Local Refine |
| **Residue Coverage (Total / Chains)** | **797 / 1,258 (63.4%)** (`R:191, P:6, A:160, B:243, G:26, S:171`) | 225 (`R:191, P:6, Aα5:28`) | **260 (`R:226 [68.5%], P:6 [42.9%], Aα5:28`)** | **`+35` MRGPRX2 res (+ECL2 `C168–C180`)** |
| **Disulfides Resolved** | `S:C159–C229 = 2.04 Å` | — | **`R:C168–C180 = 2.03 Å` (`Q=0.661/0.597`)** | **Resolved de novo** |
| **`checkmysequence` Register Check** | All 5 protein chains **`SI=100%, 0 shifts`** (`R: 1.8e-09`) | `R: 1.80e-09` (`0` shifts) | **`R: 1.60e-55`, `Aα5: 4.4e-09` (`SI=100%, 0 shifts`)** | **`10^46×` stronger!** |
| **`CC_mask` (opt / unsharp / CS-sharp)** | `0.6346 / 0.6763 / 0.5540` | `0.6959` (opt) | **`0.6828 / 0.7615 / 0.5821`** | Strong across all maps |
| **`CC_volume` / `CC_box` / `CC_peaks` (opt)** | `0.5984 / 0.5632 / 0.4344` | `0.6490 / 0.3933 / 0.2104` | **`0.6774 / 0.4465 / 0.3632`** | **`+0.028 / +0.053 / +0.153`** |
| **Per-Chain `CC(MRGPRX2 R)` (opt / unsharp)** | `0.6724` / — | `0.6725` | **`0.6663 / 0.7471`** (on +35 res) | — |
| **Per-Chain `CC(Cortistatin-14 P)` (opt / unsharp)** | `0.3358` / — | `0.3360` | **`0.6965 / 0.7245`** | **`+0.3605` (`2.07×`!)** |
| **Per-Chain `CC` (Other Chains, opt)** | `A:0.660, B:0.578, G:0.588, S:0.640` | `Aα5: 0.775` | `Aα5: 0.658 (0.754 unsharp)` | — |
| **`d_model` / `d_FSC_model` (`0.5 / 0.143 / 0`)** | `3.10 Å` / `7.43 / 2.83 / 2.58 Å` | `3.10 Å` / `7.25 / 2.87 / 2.57 Å` | **`3.30 Å` / `3.32 / 2.85 / 2.64 Å`** | **`d_FSC(0.5): -3.93 Å`!!** |
| **Unbiased `servalcat` Omit Fo–Fc on `Chain P`** | Positive `4.6–5.1σ` pocket blobs | — | **`mean +2.23σ, peak +6.39σ`** (all 6 res `+1.28–+3.28σ`) | Unambiguous peptide |
| **Pintilie Q-score Overall (mean / med)** | `0.515 / 0.621` | `0.524 / 0.619` | **`0.563 / 0.652`** | **`+0.039 / +0.033`** |
| **Pintilie Q-score `MRGPRX2 R` (mean / med)** | `0.523 / 0.604` | `0.519 / 0.609` | **`0.566 / 0.658`** (`E164=0.651, D184=0.630`) | **`+0.047 / +0.049`** |
| **Pintilie Q-score `Cortistatin-14 P` (mean / med)** | `0.264 / 0.263` | `0.227 / 0.238` | **`0.593 / 0.632`** (all 6 res `0.500–0.694`) | **`+0.366 / +0.394` (`2.6×`!)** |
| **`EMRinger` Score (`Rotamer-Ratio`)** | **`2.514`** (`0.794`) | `2.185` (135 TM res) | `1.208` opt / `1.270` unsharp (`174` res, `Rot-Ratio 1.00/0.86`) | — |
| **MolProbity Clashscore** | **`3.71`** | — | **`3.78`** (min nonbonded `2.411 Å`) | Clean |
| **Ramachandran Fav / Allow / Out** | `92.33% / 7.00% / 0.67%` | — | **`93.95% / 5.24% / 0.81%`** (Rama-Z `1.76`) | **`+1.62%` favored** |
| **Rotamer Fav / Out / Cβ Deviations** | `98.67% / 0.00% / 0.00%` | — | **`99.57% / 0.00% / 0.00%`** | **`+0.90%` favored** |
| **Cis-Pro / Cis-Gen / Twisted-Pro / Twisted-Gen** | `0.00% / 0.00% / 0.00% / 0.40%` | — | **`0.00% / 0.00% / 0.00% / 0.40%`** | Zero cis-nonPro |
| **Bonds RMSD / Angles RMSD** | `0.004 Å / 1.11°` | — | **`0.004 Å / 0.946°`** | **`-0.16°` tighter** |
| **Mean Atomic B-factor (Å²)** | `51.6` (`R:70.3, P:54.4, A:56.7, B:43.2, G:39.1, S:36.1`) | — | `92.7` (`R:95.4, P:68.2, Aα5:78.5`) | Physical |

---

## Summary of CryoSPARC Jobs in Workspace `monv_e2xv_rep1` (`W27`)

- **Exposure QC:** `J1604` (12,190 curated mics), `J1605` (1k benchmark split).
- **Picking & External Imports:** `J1606`–`J1636` (1k Blob), `J1637`–`J1661` (1k Template), `J1648` (crYOLO 1k), `J1665` (Topaz 1k), `J1663`/`J1666`/`J1667`/`J1675`/`J1676` (Full 12k Template), `J1671` (Full 12k Topaz), `J1677`/`J1680` (Unique Topaz 12k).
- **3D Cleaning & 2D Cleanup:** `J1672`–`J1674` (Ab-Initio refs & decoys), `J1696`–`J1698` (Hetero R1), `J1704`–`J1705` (Hetero R2), `J1707` (Deduplication, 3.17M), `J1708`–`J1709` (200k 2D check), `J1714`–`J1715` (Final 2D cleanup, **2,565,182 clean intact complexes**).
- **Full-Res Refinement & Handedness:** `J1718` (288 px extraction, 2.564M), `J1730` (50 optics groups), `J1731`/`J1733`/`J1752` (500k Scout 3.05 Å + right-handed flip), **`J1732`/`J1783`/`J1784`/`J1785`** (Full 2.534M Consensus **2.89 Å**, right-handed, LocRes, Orient).
- **cryoDRGN Subsets & Validation:** `J1779`–`J1782` (imported cryoDRGN subsets), `J1799`–`J1800` (focused local refinement benchmark).
- **Model-Guided Local Refinement & Subtraction:** `J1786`–`J1788` (model-guided masks), `J1789` (G-protein subtraction), **`J1790`/`J1801`/`J1802`** (Track 1 Unsubtracted Receptor-Focused Local Refinement **2.67 Å pocket**, right-handed, LocRes), `J1798` (Track 2 Subtracted, stopped after diagnosing Iter 4+ edge overfitting).
- **External Refinement & Post-Processing Imports:** `J1854` (RELION 5.1.1 global), `J1855` (`J1790` EMReady), `J1856` (`J1790` LocScale EMmerNet), `J1857` (`J1790` DeepEMhancer `wideTarget`), `J1858` (`J1732` EMReady).
- **Final Native Right-Handed CryoSPARC Refinements (`J1859`–`J1868`):** To eliminate post-hoc Python volume flipping and provide verbatim native right-handed CryoSPARC refinement outputs directly in `monv_e2xv_rep1` (`W27`), we verified the exact right-handed pose flip `R_RH = R_LH @ diag(-1,-1,1)` (`J1861`–`J1864`, `CC_masked = 0.9699` vs `0.0369`), transformed all `2,534,187` `J1732` particles (`J1865`), ran native right-handed `homo_reconstruct` (`J1866`, `2.908 Å`, `CC_masked = 0.9989` vs `J1783`), and completed two parallel native right-handed `new_local_refine` jobs using imported right-handed masks (`J1859`, `J1860`):
  - **`J1867`** (Full-Complex Native Right-Handed): **Official CryoSPARC GSFSC = `2.87 Å`** (`B = -111.2 Å²`, `+18.5 Å²` sharper than `J1732`; `0.022 Å` shift vs `J1732_RH`; `CC_mask = 0.6754` unsharp / `0.5660` sharp on Phase 2 full 6-chain model, beating `J1732_RH`).
  - **`J1868`** (Model-Guided Receptor-Focused Native Right-Handed): **Official CryoSPARC GSFSC = `2.87 Å`** (`+0.08 Å` sharper than `J1790`, `B = -119.3 Å²`; **`2.73 Å`** in `mask_receptor_pocket`, **`2.63 Å`** in `mask_orthosteric_pocket`; `0.0027 Å` shift vs `J1790_RH`; `CC_mask = 0.7527` unsharp / `0.5772` sharp on Phase 3 receptor+cortistatin-14 model, beating `J1867` by `+0.021/+0.037`). Verbatim unmodified `/project/J1867/` and `/project/J1868/` outputs are copied byte-for-byte into `deliverables/`.
