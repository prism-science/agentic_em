# Processing Notebook — MRGPRX2–cortistatin-14–mini-GαqiN–Gβ1–Gγ2–scFv16

- **CryoSPARC Project:** `X2_C14`
- **Read-only Preprocessing Workspace:** `W1` (`preprocessing`)
- **Active Workspace:** `W27` (`monv_e2xv_rep1`)
- **Server Work Directory:** `/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL/runs/e2xv_rep1`
- **Compute:** 2 × NVIDIA H200 (141 GB), 24 CPU cores, 240 GiB RAM

## Dataset Overview
- **Sample:** Human MRGPRX2 (BRIL cleaved, PNGase F deglycosylated) + cortistatin-14 (14 aa cyclic peptide, Cys2–Cys13 disulfide, 100 µM) + mini-GαqiN chimera + Gβ1 + Gγ2 + scFv16 in LMNG/GDN/CHS micelle, no nucleotide.
- **Microscope:** 200 keV Talos Arctica, Gatan K3 counting mode, 0.91 Å/pixel, Cs = 2.7 mm, SerialEM multishot.
- **Preprocessing jobs (W1):**
  - Session 1 (`20210311*`): J1 (4,161 movies, 50.74 e-/Å²) → J3 (Patch Motion, 4,161 mics) → J5 (Patch CTF, 4,161 exposures).
  - Session 2 (`20210312*`): J2 (8,138 movies, 47.87 e-/Å²) → J4 (Patch Motion, 8,137 mics, 1 failed) → J6 (Patch CTF, 8,137 exposures).
  - **Total starting exposures:** 12,298.

## Log

### 1. Exposure QC & Curation (`J1604`)
- **Input:** `J5.exposures` (4,161, S1 `20210311*`, 50.74 e-/Å²) + `J6.exposures` (8,137, S2 `20210312*`, 47.87 e-/Å²) = 12,298 micrographs (200 kV, Cs 2.7 mm, 0.91 Å/px, 4092×5760).
- **Quality overview:** Median CTF fit 3.19 Å (P99 3.65 Å), median defocus 1.19 µm, median astigmatism 171 Å, median rigid motion 11.0 px (10.0 Å). Zero NaNs.
- **Key findings:**
  - Low relative ice thickness cluster (`ice_rel` 0.974–0.985, 391 mics, median CTF fit 2.77 Å) visually verified as ultra-thin, high-contrast vitrified ice packed with particles → retained.
  - SerialEM 5×5 beam-image-shift array (`_000.._024`) confirmed across both sessions with systematic shot-dependent astigmatism (S1: 49–284 Å; S2: 87–363 Å) → will assign 50 optics groups `(session, shot_idx % 25)` prior to Global CTF refinement.
- **CryoSPARC Job `J1604`** (`curate_exposures_v2`, conservative QC):
  - Thresholds: `ctf_fit_to_A <= 4.5 Å`, `df_avg` 0.30–3.50 µm, `df_ast <= 1000 Å`, `ice_thickness_rel` 0.80–1.10, `motion_total_pix <= 60 px`, `df_range <= 1500 Å` (catches foil edges).
  - **Result:** **12,190 accepted** (4,080 S1 [98.05%] + 8,110 S2 [99.67%]), 108 rejected (0.88%).
  - QC plots saved: `plots/exposure_qc.png`, `plots/sample_micrographs.png`, `plots/outlier_diagnostics.png`.

### 2. 1,000-Micrograph Bootstrap Picking & Initial 2D (`J1605`–`J1631`)
- **`J1605`** (`exposure_sets`): deterministic split of `J1604.exposures_accepted` (12,190) into `split_0` = **1,000** benchmark/bootstrap micrographs and `remainder` = **11,190**.
- **`J1606`** (`blob_picker_gpu`): on `J1605.split_0`, diameter 90–150 Å (circle + ellipse), min_distance 0.5 → **1,496,044** raw picks (1,496/mic).
- **`J1610`** (`inspect_picks_v2`): `calibrate_ncc=true`, `calibrate_pow=true`, `ncc >= 0.35`, `cal_power` 450–950 (cleanly removes dark crystalline ice specks) → **498,844** kept picks (498.8/mic).
- **`J1617`** (`extract_micrographs_multi`): `box_size=320 px` (291.2 Å), Fourier-cropped to `96 px` (3.033 Å/px, Nyquist 6.07 Å) → **429,965** particles (430.0/mic).
- **`J1631`** (`class_2D_new`): K=100, inner mask 160 Å → 429,280 particles. Outstanding intact GPCR–G-protein–scFv16 complexes resolved to Nyquist (6.3 Å), showing clear TM helices inside detergent micelle, Gβ1 propeller, mini-GαqiN, and scFv16.
- **Selected 2D classes (13 classes, 100,690 particles = 100.7 clean particles/mic):** `86,79,78,92,90,71,19,49,60,99,81,11,84` (diverse side, oblique, and top-oblique intact views; ≤9.9 Å; excludes empty micelles and ice).
- **Observation from pick overlays (`plots/blob1k_sample_picks.png`):** Many valid particles fall in the low-NCC 0.25–0.35 rejected bin of Blob Picker → strong motivation to benchmark Template Picker, Topaz, crYOLO, and cryoFILTER head-to-head on `J1605.split_0`.

### 3. 1,000-Micrograph Multi-Tool Picking Benchmark (`J1605.split_0`)
- **CryoSPARC Template Picker (`J1636` → `J1637` → `J1646` → `J1647` → `J1649`):**
  - `J1636` (`select_2D` on `J1631`): 13 clean classes (`86,79,78,92,90,71,19,49,60,99,81,11,84`), **100,690** particles (100.7/mic).
  - `J1637` (`template_picker_gpu`, 140 Å, 20 Å LP, CTF-weighted): 1,371,446 raw picks (1,371.4/mic).
  - `J1646` (`inspect_picks_v2`, cal NCC ≥ 0.42, cal power 750–1300): 702,673 kept picks (702.7/mic); recalls **81.1%** of 2D-recentered `J1636` clean blob picks (median dist 8.7 Å).
  - `J1647` (`extract_micrographs_multi`, box 320 → 96 px): 626,385 extracted particles (626.4/mic).
  - `J1649` (`class_2D_new`, K=100): **209,244** Tier-1 ultra-crisp intact complex particles (19 classes, ≤8.8 Å, 14 at 6.3 Å Nyquist; **209.2/mic = 2.29× Blob Tier-1**; 230,718 Tier 1+2 = 230.7/mic). Discovered 151,323 brand-new intact complexes not in `J1636`.
- **crYOLO (`J1648`, external `gmodel_phosnet_202005_N63_c17.h5`, LP 0.1, anchors 150×150):**
  - Raw (`t ≥ 0.10`): 1,239,922 picks. Bimodal valley at `t = 0.40` → **497,423** picks (497.4/mic, matched budget to `J1610`), imported as External job **`J1648`**.
  - Strong ice rejection (only 7.3% overlap with `J1631` ice class #20), 296,557 unique picks vs `J1610`, recalls 55.8% of `J1636` clean blob picks, but shows strong low-defocus recall drop-off (25.7% in Q1 0.36–0.96 µm vs 61.5% in Q4 1.44–2.22 µm).
- **Topaz & cryoFILTER:** Benchmarking in progress on `J1605.split_0` (GPU 1).

- **cryoFILTER v1.0 (`22700873`, `cryoFILTER_FULL.pt`, selected over v1.1 after 3-mic pilot showed 0.00% vs 4.26% false-positive masking on clean complexes):**
  - Evaluated on all 1,000 `J1605.split_0` mics and all 429,280 `J1631` particles: median contaminated area 1.00% (mean 1.94%).
  - Intact complexes vs empty micelles/other: `ROC-AUC = 0.482` (both reside in clean vitreous ice; cryoFILTER is a contamination segmenter, not a micelle classifier).
  - Ice/contamination class `#20` (4,841) vs clean complexes (100,690): **`ROC-AUC = 0.9410`**, **`PR-AUC = 0.7076`** (15.4× baseline); at 75 Å exclusion removes 56.2% of ice#20 with **99.60%** clean complex retention.
- **Topaz (`topaz` v0.3.20 standalone, `resnet8_u64` fine-tuned on 300 stratified train mics / 30,368 2D-recentered `J1636` positives, evaluated on 700 held-out test mics) — External Job `J1665`:**
  - Best checkpoint: Epoch 11 (`model_best_epoch11.sav`, peak val AUPRC = 0.1962, TPR 80.1%, FPR 6.67%).
  - Inference (`topaz extract -r 7 -t -2.0 -x 8`): 26.9 s for 1,000 mics on GPU 1.
  - At matched budget (`t ≥ +7.0`, **474,729** picks = 474.7/mic): **`87.8%`** held-out `J1636` recall (vs crYOLO 55.8%, +32.0 pp at fewer picks), uniform across defocus (Q1 75.7% vs Q4 88.8%, 3× crYOLO at low defocus), only **0.58%** inside cryoFILTER contamination masks, and ~150k (31.6%) unique new picks vs Blob `J1610`. Imported as External Job **`J1665`**.

### 4. Full-Dataset Picking (12,190 Curated Micrographs, `J1604.exposures_accepted`)
- **Topaz 1k Complementarity vs Template Picker `J1649` (209,244 Tier-1 clean):**
  - Topaz (`t ≥ +7.0`, `J1665`) recalls 63.1% of `J1649` Tier-1 identically on all 1k vs 700 held-out test mics (zero overfitting; 2× crYOLO at low defocus Q1), while adding **137,730 unique new picks (29.0% = 138/mic)** completely missed by `J1646` Template Picker.
- **Full-Dataset Topaz (`J1671`, External Job):**
  - Deployed `model_best_epoch11.sav` across all 12,190 curated micrographs (27m 18s CPU preprocess `-s 8`, 3m 26s GPU 1 extraction).
  - Raw `t ≥ +5.0`: 7,012,590 picks (575.3/mic). Selected **`t ≥ +7.0`**: **5,772,416 picks** (473.5/mic, median 486/mic, across 12,181 mics — matches held-out 1k benchmark 472.2/mic). Imported as External Job **`J1671`**.
- **Full-Dataset Template Picker (`J1661` → `J1663` → `J1666`/`J1667`):**
  - `J1661` (`select_2D` on `J1649`, 19 Tier-1 classes): 209,244 clean particles, 19 refined templates.
  - NCC calibration on `J1649`: `CalNCC >= 0.43` retains 92.25% of Tier-1 clean complexes while cutting 14.7% junk (~615/mic).
  - `J1663` split `J1604.exposures_accepted` into two 6,095-mic halves (`J1666`, `J1667`) for parallel Template Picking.

### 5. Ab-Initio 3D References & Decoy Volumes (`J1672`–`J1674`)
- **`J1672`** (`homo_abinit`, K=3, C1, max_res=7.0 Å on `J1661` 209,244 Tier-1 particles, 96 px, 3.033 Å/px):
  - `volume_class_0` (**114,970 ptcls, 54.9%**): Crisp canonical MRGPRX2 (micelle + 7TM α-helices) – mini-GαqiN – Gβ1γ2 (β-propeller) – scFv16 complex.
  - `volume_class_2` (**56,495 ptcls, 27.0%**): Secondary intact complex with slightly wider receptor–G-protein hinge/tilt and weaker scFv16 (ChimeraX `fitmap` corr 0.875 vs Class 0).
  - `volume_class_1` (37,779 ptcls, 18.1%): Lower-res intact complex.
- **`J1673` → `J1674`** (`select_2D` 24 pure micelle/junk classes → 131,743 ptcls → `homo_abinit`, K=3, max_res=9.0 Å):
  - `volume_class_0` (25.6%, fragmented noise), `volume_class_1` (32.9%, smooth oblate empty micelle), `volume_class_2` (41.4%, distorted micelle/aggregate).
- Visualized in `plots/abinitio_refs.png` (central slices + projections + ChimeraX 3D isosurfaces).

- **Deduplicated `Template 12k ∪ Topaz 12k` Merge (`J1675` + `J1677`):**
  - `J1675` (`inspect_picks_v2` on `J1666`+`J1667`, 19 templates): **7,098,913** kept picks (582.4/mic across 12,099 mics); retains 77.6% of `J1649` Tier-1 complexes.
  - CPU KD-tree deduplication (`≤40 Å / 44 px`) of Topaz 12k (`J1671`, 5.77M) vs `J1675` (7.10M): 52.9% overlap, 47.1% unique Topaz.
  - **`J1677`** (External Job): **1,576,389** ultra-high-confidence unique Topaz picks (`t ≥ +10.5`, >40 Å from `J1675`, 129.3/mic) — verified on `J1605.split_0` to recover **+36.9% of `J1675`-missed Tier-1 complexes** (lifting Tier-1 recall from **77.6% → 85.9%**, ~210k+ recovered Tier-1 complexes plus brand-new Topaz-only complexes across 12,190 mics).
  - Combined deduplicated pick budget: **8,675,302** (`7.10M` Template + `1.58M` unique Topaz). Extracting both (`J1676` + unique Topaz extract) at `320 → 96 px`.

  - **`J1676`** (`extract_micrographs_multi` on `J1675`, box 320 → 96 px, 3.033 Å/px): **6,327,819** particles (519.1/mic across 12,092 mics).
  - **`J1680`** (`extract_micrographs_multi` on `J1677` unique Topaz `t≥+10.5`, box 320 → 96 px, 3.033 Å/px): **1,564,855** particles (128.4/mic across 12,181 mics).
  - **Total deduplicated `Template ∪ Topaz` full-dataset stack:** **7,892,674** particles (647.5/mic) across 12,190 curated micrographs.

### 6. Full-Dataset Multi-Reference 3D Heterogeneous Refinement Cleaning (`J1696`–`J1709`)
- **Strategy:** Randomized 50/50 split (`J1697`, 3,946,337 each) of `J1676` (Template 12k, 6.33M) + `J1680` (unique Topaz 12k, 1.56M) = **7,892,674 particles** (`96 px`, 3.033 Å/px) to run 1-GPU `hetero_refine` jobs in parallel across both H200 GPUs with built-in half-dataset cross-validation.
- **Round 1 (`J1696` + `J1698`, 5 classes: `J1672.c0`, `J1672.c2`, 3× `J1674` decoys):**
  - Converged identically to 0.02% across halves!
  - Class 0 (primary intact): **3,532,592 (44.8%)**, 6.26 Å (`FSC@Nyq = 0.728 / 0.723`, razor-sharp 7TM + Gα/Gβγ + scFv16) → kept.
  - Class 1 (streaked/soft, 15.9%) and Decoys C2–C4 (39.3%) → rejected.
- **Round 2 (`J1704` + `J1705`, 6 classes: 3× `J1696.c0` + 3× `J1674` decoys on 3.53M):**
  - All 3 intact classes in both halves converged to Nyquist (`6.26 Å`, `FSC@Nyq = 0.64–0.72`): **3,180,591 (90.0%)** intact; 352,001 (10.0%) decoys rejected.
- **Duplicate Removal (`J1707`, 40 Å 3D-aligned centers):** **3,168,033 unique intact particles** kept (12,558 duplicates removed = 0.39%).
- **Picker Provenance (MAJOR Topaz Benchmark Win):**
  - Template (`J1676`): 2,456,508 survived (38.82% survival, 77.54% of clean stack).
  - **Unique Topaz (`J1680`, >40 Å from Template):** **711,525 survived (45.47% survival — higher yield than Template! 22.46% of clean stack = +29.0% particle gain!)**.
  - Sessions: S1 = 1,133,275 (35.77%), S2 = 2,034,758 (64.23%), covering 100% of 12,190 curated micrographs.
- **2D Purity Check (`J1708` → `J1709`, K=50 on 200k random subset):** **78.8%** genuine intact complexes (~2.50M real intact particles; 60.9% ultra-crisp 6.3–9.0 Å side/oblique + 17.9% tilted/top views; Template 81.2% intact, unique Topaz 70.7% intact → ~503k unique intact Topaz complexes rescued!), **21.2%** residual double-micelle/neighbor contamination.

### 7. Final Binned 2D Cleanup & Picker Provenance (`J1714`–`J1715`)
- **`J1714`** (`class_2D_new` on `J1707.particles_kept`, 3,168,033 ptcls, 96 px, K=100, 1 full iter, batch 200, 2 GPUs, 32 min): cleanly separated intact complexes from residual double-micelles/neighbors.
- **`J1715`** (`select_2D`): selected **59 clean intact complex classes** (40 at 6.3 Å Nyquist + 19 clean tilted/top-down views; rejected 41 double-micelle/empty/fuzzy classes including `#84`).
  - **Final 2D-curated clean stack (`J1715.particles_selected`):** **2,565,182 ultra-pure intact complexes** (80.97% of `J1707`).
  - **Exact picker provenance:** Template (`J1676`) = **2,043,654 (79.67%)**; Unique Topaz (`J1680`, >40 Å from Template) = **521,528 (20.33%, +25.5% gain)**. Crucially, Topaz contributed **31–46%** of particles in crisp 6.3 Å tilted/top-oblique views (`#79`: 46%, `#91`: 44%, `#71`: 42%, `#40`: 40%), directly improving angular coverage.

### 8. Full-Resolution Extraction, 50 Optics Groups & 500k Scout NU-Refinement (`J1718`–`J1752`)
- **`J1718`** (`extract_micrographs_multi`, 2 GPUs, 1h16m): Full-res `288 px` (`0.91 Å/px`, `262.1 Å`, `output_f16=true`, recentered via `alignments3D`) on `J1715.particles_selected` → **2,564,132 particles extracted** (99.96% retained, median post-recenter shift 0.425 px).
- **`J1730`** (External Job): Assigned **50 SerialEM optics groups** `(session, shot_idx % 25)` to 100% of 2,564,132 particles (`0..24` S1, `25..49` S2; min 26,487, median 47,298, max 75,046 particles/group).
- **`J1731` → `J1733`** (`nonuniform_refine_new`, Track A — 500k random scout, C1, per-particle defocus + 50-group higher-order CTF [tilt, trefoil, tetrafoil, aniso mag], 53 min):
  - **GSFSC Resolution:** **`3.05 Å`** (495,539 accepted particles, B-factor `-125.6 Å²`, **cFAR = 0.59**, directional cFSC `2.81–3.25 Å`, full Euler coverage).
- **Absolute Handedness Verification (`J1752`):**
  - 6D fitting of ideal right-handed 16-aa α-helix + `phenix.map_correlations` proved `J1733` (and `J1696`) is **LEFT-HANDED**: Original `CC_mask = 0.3779` vs **Flipped `CC_mask = 0.7230` (+0.3451!)**.
  - Created right-handed reference **`J1752`** (`volume_tools`, `vol_flip=true`) and exact right-handed scout map/half-map/mask suite under `$WORK_DIR/data/scout500k_righthanded/`.
- **Track B (`J1732` — Full 2.56M Consensus NU-Refinement):** Running on GPU 0 (in Iter 6).
- **Parallel Launches:** Launched CPU Phenix de novo modeling (`task-specialist-10`) on right-handed 3.05 Å `J1733_RH` scout map, and GPU 1 cryoDRGN 3D heterogeneity (`task-specialist-06`) on 500k aligned `J1733` particles.

### 9. Phase 1 De Novo Atomic Modeling & Model-Guided Mask Generation (`J1733_RH`, 3.05 Å)
- **Map Triage & Density Modification (`task-specialist-10`, CPU-only `nproc=10`):**
  - `phenix.mtriage`: masked half-map `d_fsc = 3.04 Å` (unmasked 3.39 Å), `d99 = 3.68 Å`.
  - `phenix.resolve_cryo_em`: improved estimated resolution from `3.08 Å → 3.00 Å` (mean res in density region `4.03 → 2.99 Å`; transposed CCP4 `(3,2,1)` → `(1,2,3)` in `denmod_map_xyz.mrc`, Pearson CC = `0.9158` vs `J1733_RH_map_sharp.mrc`).
- **De Novo `phenix.map_to_model` + `findmysequence`/`checkmysequence` Verification:**
  - Merged Phase 1 draft (`phase1_complex_draft.pdb`): **899 residues** traced across all 5 large subunits (`servalcat` unrefined `FSCaverage = 0.4761` at 3.05 Å):
    - **MRGPRX2 (`R`, 179 res)**: TM1–TM7 helices verified (`E = 6.8e-11` TM3–ICL2–TM4, `1.2e-09` TM1–ICL1–TM2, `3.4e-07` TM5); extracellular orthosteric pocket centered at `xyz = (132.2, 125.6, 101.7) Å` (`vox = (145.3, 138.1, 111.7)`).
    - **mini-GαqiN (`A`+`T`, 175/246 res)**: Ras core (`E = 8.6e-13`) + C-terminal α5 helix (`res 228–243`, `E = 2.0e-10`) plunging into MRGPRX2 intracellular cavity.
    - **Gβ1 (`B`, 333/340 = 98%)**, **Gγ2 (`G`, 24/71, `E = 2.0e-06`)**, **scFv16 (`S`, 188/257, `E = 2.7e-08`)**.
  - Unbiased `servalcat` Fo–Fc pocket peaks currently **3.88σ** on the 500k global consensus map (limited by receptor-to-G-protein hinge flexibility → confirms high payoff of receptor-focused Local Refinement + G-protein subtraction on the 2.56M stack).
- **Model-Guided Masks Generated (`288³`, `0.91 Å/px`, right-handed, `$WORK_DIR/modeling/phase1_scout/masks/`):**
  - `mask_receptor_pocket.mrc` (152.7 kÅ³; 1.000 at MRGPRX2+α5+pocket, excludes micelle & Gβγ/scFv16)
  - `mask_gprotein_subtract.mrc` (382.2 kÅ³; 0.988 at G-protein+scFv16, **0.000** bleed into MRGPRX2/pocket/α5)
  - `mask_full_protein_tight.mrc` (439.5 kÅ³; 1.000 at all 6 chains, excludes micelle)
  - `mask_orthosteric_pocket.mrc` (18.1 kÅ³; tight 13 Å core around cortistatin-14 pocket for focused 3D classification).
  - Visual verification overlay: `plots/phase1_model_and_masks.png`.

### 10. Standalone cryoDRGN v4.3.1 3D Heterogeneity Analysis (`J1733` 495,539 ptcls, `D=128`, `2.0475 Å/px`)
- **Pipeline (`task-specialist-06`, GPU 1):**
  - Downsampled `J1733` (495,539 ptcls) to `D=128` (`2.0475 Å/px`, Nyquist 4.10 Å; 31m 29s); verified `backproject_voxel` + `vol_flip` against `J1733_RH_128` (`CC = +0.8947`).
  - Trained `cryodrgn train_vae` (`zdim=8`, 512×3 enc/dec, `--enc-mask 61`, `--amp`, 25 epochs, 1h 22m 11s; loss `0.5500 → 0.547924`), followed by `cryodrgn analyze --pc 4 --ksample 20` (weighted mean vs `J1733_RH_128`: `CC_full = 0.9636`, `CC_rec = 0.9531`, `CC_pocket = 0.9756`).
- **Key Findings:**
  - **Single predominant cortistatin-14-bound state:** No apo/empty-pocket subpopulation ≥5% (`Cst14_FoFc_peak / G = 1.99–2.33` and `scFv16/G = 0.92–1.01` across all 20 k-means clusters).
  - **PC1 (19.8% var):** High-SNR vs low-SNR tail (`C0–C3`, 97,624 ptcls, 19.7%). Raw-image equal-N `backproject_voxel` validation confirmed **+0.098 higher half-map FSC at 4.1 Å** (`0.505` vs `0.407`) for curated vs `C0–C3`.
  - **PC2 (14.8% var):** Massive **+76% detergent micelle belt asymmetry/size variation** (`mic/G: 0.213 → 0.409`, highest `Cst14/G = 2.331` in compact-micelle `C13`), reinforcing micelle exclusion via model-guided masking.
  - **PC3 (12.7% var):** `2.24 Å` diagonal receptor/micelle shift vs rigid G-protein/scFv16 (`CC_scfv = 0.994`), proving receptor–G-protein hinge motion.
  - **PC4 (12.0% var):** Physically real **internal 7TM / intracellular-waist conformational sub-state** (`C6+C11`, 50,301 ptcls = 10.15%): equal-N raw-image validation confirmed high self-consistency (`halfCC_rec = 0.952` vs `0.950`) yet inter-state `CC_rec` drops to `0.9238` while G-protein stays `0.9797`.
- **CryoSPARC External Jobs Imported (`W27`):**
  - `J1779`: Curated High-SNR (16/20 clusters, 397,915 ptcls)
  - `J1780`: Homogeneous High-CCrec Core (14/20 clusters, 347,614 ptcls)
  - `J1781`: PC4-Negative 7TM/Waist Sub-State (`C6+C11`, 50,301 ptcls)
  - `J1782`: Compact-Micelle Max-Cst14/G Sub-State (`C12+C13+C15`, 74,745 ptcls)
- **Plots:** `plots/cryodrgn_latent_and_pcs.png`, `plots/cryodrgn_kmeans20_grid.png`.

### 11. Full 2.56M Consensus NU-Refinement, Local Resolution & Orientation Diagnostics (`J1732`, `J1783`–`J1785`)
- **`J1732`** (`nonuniform_refine_new`, Track B — Full 2.56M stack `J1730.particles`, C1, 50 SerialEM optics groups [tilt, trefoil, tetrafoil, anisomag] + per-particle defocus, 3h58m):
  - **2,534,187 accepted particles → GSFSC = `2.89 Å`** (auto-tight noise-sub corrected; `2.84 Å` uncorr; `2.87 Å` resmask).
  - **B-factor sharpened `-145.8 → -129.7 Å²` (+16.1 Å²)** from 50-group CTF/anisomag correction (median anisomag `0.279%`, beam tilt `0.168 mrad`, trefoil `666 Å`, per-particle `|Δdf| = 89.6 Å`).
- **`J1783`** (`volume_tools`, `vol_flip=true`): Exact right-handed full 2.56M consensus reference (`$WORK_DIR/data/consensus_2p56m_righthanded/J1732_RH_*`); verified zero drift vs `J1733_RH` (`(-0.006, -0.009, -0.007) Å`, masked CC = `0.9855`).
- **`J1785`** (`orientation_diagnostics`): **`0.00%` empty Fourier bins**, **`SCF* = 0.803`**, **`cFAR = 0.65`** (`2.66–3.02 Å`), **`tFAR = 0.74`** (`2.53–2.96 Å`) — near-isotropic angular coverage.
- **`J1784`** (`local_resolution`, strict `FSC = 0.500`): Best `2.39 Å`; median `2.60 Å` (G-protein+scFv16), `2.79 Å` (MRGPRX2 receptor+α5+pocket), **`2.85 Å` (cortistatin-14 orthosteric pocket; masked GSFSC 0.143 = `2.87 Å`)**.
- **Diagnostic:** Clear `0.19–0.25 Å` resolution gradient between G-protein (`2.60 Å`) and MRGPRX2/pocket (`2.79–2.85 Å`), directly motivating model-guided G-protein subtraction + receptor-focused Local Refinement & focused 3D classification.
- Summary figure: `plots/consensus_full_summary.png`.

### 12. Model-Guided Receptor-Focused Local Refinement & G-Protein Subtraction (`J1786`–`J1790`, in progress)
- Imported exact native-frame (`xyz_roll1`) model-guided masks into `W27`: `J1786` (`mask_receptor_pocket_LH`), `J1787` (`mask_gprotein_subtract_LH`), `J1788` (`mask_orthosteric_pocket_LH`).
- **`J1789`** (`particle_subtract` on `J1732.particles` with `J1787`): **2,534,187 G-protein-subtracted particles** completed (half-map subtraction).
- **`J1790`** (Track 1 Unsubtracted Model-Guided Receptor-Focused Local Refinement on 2.53M): running on GPU 1 (Iter 3); Track 2 (Subtracted Focused Local Refinement on `J1789`) & Orthosteric-Pocket Focused 3D Classification (`J1789` + `J1788`) queued next once GPU 0 (RELION) / GPU 1 clear.

### 13. Phase 2 Audited 6-Chain Atomic Model & Phenix Refinement on 2.89 Å `J1732_RH` (`task-specialist-10`)
- **Primary Model:** `$WORK_DIR/modeling/phase2_consensus/phase2_consensus_refined.{cif,pdb}` — **797 residues, 5,670 heavy atoms across all 6 chains** refined strictly against half-map-optimal sharpened `J1732_RH_opt_b69_xyz.mrc` (`phenix.map_sharpening`, `B = -69.41 Å²`; corrected CryoSPARC global over-sharpening at `B = -129.7 Å²`, boosting `CC_mask` `0.554 → 0.635` [`0.676` unsharp], `EMRinger` `1.345 → 2.514`, median Q-score `0.567 → 0.621`).
- **Building Benchmark (`phenix.map_to_model` vs CCP4 `cbuccaneer`):** `cbuccaneer` suffered sequence mis-assignments on unmasked P1 cell caught by `checkmysequence`; kept strictly `phenix.map_to_model` + `phenix.fit_loops` + `findmysequence`/`checkmysequence`-verified chains.
- **Key Audit Fixes:**
  - `MRGPRX2` (`Chain R`, 191/330 aa): Full-sidechain scan fixed a 5-aa TM6 shift (`218–243`, +0.14 ΔCC, aligning `P238` on the 57.5° kink) and locked TM7 (`262–279`, `NPIIY` kink) → `CC_R = 0.6724`, median `Q = 0.604`, `checkmysequence SI = 100%, E = 1.8e-09`.
  - `Cortistatin-14` (`Chain P`, 6/14 aa `R3–K8` core `RNFFWK`): Unbiased `servalcat` Fo–Fc separated 3 receptor-continuation blobs from 3 genuine orthosteric peptide blobs (4.6–5.1σ); forward `R3–K8` separated cleanly (`CC_opt = 0.419` vs reverse `0.348`), placing `R3` by `D184` and `F5–F6` in the 5.1σ aromatic pocket (`Q(F6)=0.690`, `Q(F5)=0.451`, `Q(R3)=0.410`; peripheral `P1-C2`/`T9-K14` awaiting sharper focused map `J1790_RH`).
  - `mini-GαqiN` (`A`, 160/246 incl. α5, `CC=0.660`, `Q_med=0.634`), `Gβ1` (`B`, 243/340, `CC=0.578`, `Q_med=0.607`), `Gγ2` (`G`, 26/71, `CC=0.588`, `Q_med=0.618`), `scFv16` (`S`, 171/257 with `C159–C229 = 2.04 Å`, `CC=0.640`, `Q_med=0.653`). All 5 protein chains pass `checkmysequence` at `SI = 100%, 0 shifts`.
- **Full Validation (`phenix.validation_cryoem`):** `CC_mask = 0.6346` (`opt_b69`) / `0.6763` (`unsharp`), `d_model = 3.10 Å`, `d_FSC_model(0.143) = 2.83 Å`, `EMRinger = 2.514`, `Clashscore = 3.71`, `Rama Favored = 92.33%` (`Outliers 0.67%`), `Rotamer Outliers = 0.00%`, `Cβ dev = 0.00%`, `Bond RMSD = 0.004 Å`, `Angle RMSD = 1.11°`, `0` cis-nonPro.
- **Figures:** `plots/phase2_model_overview.png`, `plots/phase2_cortistatin14_pocket.png`, `plots/phase2_pocket_fofc_slices.png`.

### 14. Audited Phase 2 Model-Guided Focused Local Refinement, Subtraction & cryoDRGN Benchmark (`J1786`–`J1802`)
- **Track 1 (`J1790` → `J1801` RH → `J1802` LocRes, Unsubtracted Model-Guided Local Refinement on 2.534M `J1732` + `J1786`, `refine_FSC_noise_sub=true`):**
  - Identical-mask half-map FSC (`d_rand=7.0 Å` / `5.0 Å`, zero mid-res randomization leakage past 5 Å): **`mask_receptor_pocket` = `2.79 Å` (`d_rand=7 Å`) / `2.82 Å` (`5 Å`)** (vs `J1732_RH` `2.86 / 2.87 Å`); **`mask_orthosteric_pocket` = `2.64 Å` (`7 Å`) / `2.67 Å` (`5 Å`)** (vs `J1732_RH` `2.86 / 2.87 Å`; **+0.20–0.22 Å high-frequency half-map gain inside the 13 Å orthosteric cavity**!).
  - Honest Blocres (`FSC=0.500`) & real-space audit: Across the broader receptor (`mask_receptor_pocket`), `J1732_RH` stays tighter (`med 2.79 Å, p95 3.18 Å` vs `J1790_RH` `med 3.01 Å, p95 6.03 Å`), while at the very center of the orthosteric pocket `J1790_RH` matches/edges `J1732_RH` (`p25/med = 2.74/2.84 Å` vs `2.76/2.85 Å`). Pre-re-refinement `phenix.map_correlations` (`phase2_consensus_refined.pdb`) favors `J1732_RH` on MRGPRX2 (`0.7078` vs `0.6896` unsharp) and ties on unsharpened cortistatin-14 (`0.2841` vs `0.2833`). **Verdict:** `J1732_RH` remains the primary whole-complex map; `J1790_RH` is our supplementary receptor/pocket-focused map (being re-refined in Phase 3 to remove home-map bias & optimize sharpening).
- **Track 2 (`J1789` G-Protein Subtraction → `J1798` Subtracted Local Refinement, `refine_FSC_noise_sub=false`):**
  - Diagnosed subtraction-boundary overfitting past Iter 4: outer `mask_receptor_pocket` FSC artificially rose `2.97 → 2.40 Å` (B-factor `-79.2 Å²`) while internal `mask_orthosteric_pocket` peaked at **Iter 4 (`2.74 Å`)** and degraded to `2.95 Å` by Iter 11. Stopped cleanly in Iter 12; `J1790` (unsubtracted, noise-sub ON) decisively preferred.
- **cryoDRGN High-Res Curation Benchmark (`J1799` vs `J1800`, identical `refine_FSC_noise_sub=true`):**
  - Dropping 19.7% (`97,624`) low-SNR cryoDRGN PC1 particles (`J1779`, 397.9k → `J1799`) vs unfiltered scout (`J1733`, 495.5k → `J1800`): pocket FSC **`2.98 Å` corr / `2.96 Å` raw** vs **`2.99 Å` / `2.99 Å`** and sharper B-factor (`-133.9` vs `-134.4 Å²`) with 20% fewer particles, confirming cryoDRGN PC1 cleanly isolated zero-net-signal low-SNR particles.
- Summary figure: `plots/focused_receptor_comparison.png`.

### 15. RELION 5.1.1 vs CryoSPARC v5 3D Refinement Benchmark (`J1854`, 495,539 `J1733` ptcls, `288³`, 0.91 Å/px)
- **Export & Sanity Check (`task-specialist-08`):** `csparc2star.py` exported 495,539 particles (50 SerialEM optics groups, 200 kV, Cs 2.7 mm, 0.91 Å/px; native float16 `.mrcs` read verified; 5k-particle `relion_reconstruct` LP8 CC = `+0.9483` vs `J1733_LH`).
- **Gold-Standard Standalone CUDA `relion_refine` (GPU 0):** Because Open MPI 4.1.6 aborts on the underscore in hostname `pod-e2xv_rep1`, ran genuine gold-standard disjoint half-sets (`247,835` / `247,704`) independently via `run_gs_autorefine.py` (fresh global search from `15 Å` against right-handed `J1733_RH_map.mrc`, `hp2 → hp6`, `sigma_ang=1.0`, `pad=2`, Scheres 2012 Wiener FSC regularization), followed by full-box `288³` `relion_reconstruct --ctf` on converged Iter 11 poses.
- **Identical-Mask `relion_postprocess` & `--locres` Comparison (CryoSPARC `J1733_RH` vs RELION 5.1.1 Global):**
  - Auto-tight mask: **3.08 Å** (`B=-88.5`) vs **3.40 Å** (`B=-95.2`), `Δ = +0.32 Å` (CS better), `CC = 0.755`.
  - 6-chain protein tight mask: **3.12 Å** (`B=-90.5`) vs **3.45 Å** (`B=-83.0`), `Δ = +0.33 Å` (CS better), `CC = 0.728`.
  - MRGPRX2 + α5 + pocket mask: **3.24 Å** (`B=-98.3`) vs **3.69 Å** (`B=-104.3`), **`Δ = +0.46 Å` (CS better)**, `CC = 0.704`.
  - Median local resolution (`--locres`): Full protein **3.29 Å** vs **3.87 Å**; Cortistatin-14 pocket **3.52 Å** vs **4.01 Å**.
- **Conclusion:** Independent cross-software confirmation of the exact right-handed complex structure; CryoSPARC NU-Refine decisively outperforms RELION Global (by `0.32–0.46 Å` FSC and `0.50–0.60 Å` local res) due to non-uniform micelle regularization and 50-group higher-order CTF aberration correction (`tilt/trefoil/tetrafoil/anisomag`, not exported by `csparc2star.py`).
- **Imported into `W27`:** **`J1854`** (`import_volumes`). Plot: `plots/relion_vs_cryosparc_bench.png`.

### 16. Multi-Tool Post-Processing Benchmark (`task-specialist-09`, `J1855`–`J1858`)
- Benchmarked **13 methods on `J1790_RH`** (2.67 Å receptor-focused) and **10 methods on `J1732_RH`** (2.89 Å full consensus): raw unsharpened, CryoSPARC sharp, `relion_postprocess` (`B=-91.7/-124.7`), `phenix.auto_sharpen`, `phenix.map_sharpening` (half-map), `phenix.resolve_cryo_em`, **DeepEMhancer** (`highRes`, `tightTarget`, `wideTarget`), **EMReady 1.3**, and **LocScale 2.4.1** (`EMmerNet`, `Baseline`), scored against `phase2_consensus_refined.cif` (CSV: `postproc_bench/postproc_metrics.csv`).
- **Key Findings:**
  - **Analytical sharpening for Phenix refinement:** Conservative half-map sharpening (`phenix_opt_B69` `B=-69.4 Å²` on `J1732_RH`, `EMR_R=2.46`, `Q_P=0.248`; `phenix_halfmap_sharp` on `J1790_RH`, `EMR_R=2.15`, `CC_R=0.633`, `CC_P=0.268`) decisively outperforms aggressive global auto-B sharpening (`CryoSPARC`/`RELION`/`phenix.auto_sharpen` at `B=-92..-130 Å²`).
  - **EMReady 1.3 (`J1855` on `J1790_RH`, `J1858` on `J1732_RH`):** #1 receptor/complex clarity + 98–99% micelle suppression (`Q_R` median `0.657/0.666`, `J1732 EMRinger = 2.96`, `Mic/R = 0.006/0.015`).
  - **LocScale 2.4.1 EMmerNet (`J1856` on `J1790_RH`):** #1 orthosteric peptide + receptor CC without clipping (`CC_R=0.693`, `CC_P=0.350`, `Q_P=0.231` [`ARG3=0.424`, `PHE6=0.639`], `P-surv=53%`).
  - **DeepEMhancer (`J1857` `wideTarget`):** `tightTarget` and `highRes` severely clip flexible N-terminal cortistatin-14 (`ARG3 Q: 0.339 → 0.091`, `P-surv: 42% → 20%`), whereas `wideTarget` achieves 91% micelle suppression while preserving peptide (`ARG3 Q=0.341`, `CC_P=0.287`).
- **Plots:** `plots/postproc_benchmark_J1790_pocket.png`, `plots/postproc_benchmark_J1732_full.png`. Primary deliverables remain raw unsharpened half-maps + full maps + masks; `EMReady`, `LocScale EMmerNet`, `DeepEMhancer wideTarget`, and conservative half-map sharpened maps included strictly as auxiliary interpretation/sharpened companions.

### 17. Phase 3 Model-Guided Receptor-Focused Refinement & Before/After Validation (`J1790_RH`, 2.67 Å Pocket)
- **Model (`task-specialist-10`, CPU-only):** `$WORK_DIR/modeling/phase3_focused/phase3_receptor_focused_refined.{cif,pdb}` (**260 residues, 2,083 heavy atoms**: MRGPRX2 `R` 226/330 aa [`31–93, 107–243, 257–282`], cortistatin-14 `P` 6/14 aa [`R3–K8`], mini-GαqiN α5 `A` 28 aa [`218–245`]), refined strictly against primary non-ML half-map-sharpened `J1790_RH_opt_xyz.mrc` (`B_eff = -81.48 Å²`).
- **Breakthroughs Unlocked by Model-Guided Local Refinement (`J1790_RH` vs `J1732_RH`):**
  - **De novo resolution of MRGPRX2 ECL2 (`165–180`) & non-canonical TM4–TM5 disulfide `R:C168–C180`** (`SG–SG = 2.03 Å`, `Q = 0.661 / 0.597`).
  - **+35 newly resolved MRGPRX2 residues (`191 → 226` aa)** + corrected TM3/TM7 registers: `checkmysequence` E-value improved **46 orders of magnitude** (`1.80e-09 → 1.60e-55`, `SI = 100%`, `0` shifts).
  - **Unambiguous cortistatin-14 (`R3–K8`) binding pose** (`findmysequence` independent top hit; 8-pose RSR winner by `+0.05 to +0.26 ΔCC_P`):
    - **`CC(P)` doubled (`0.3360 → 0.6965` opt / `0.7245` unsharp)**; **`Q(P)` jumped 2.6× (`0.227 → 0.593`, median `0.632`; all 6 res `Q = 0.500–0.694`)**; unbiased `servalcat` omit Fo–Fc mean `+2.23σ`, peak **`+6.39σ`**.
    - **Mechanism:** `P:3 ARG` forms dual salt bridges to BOTH acidic anchors (`P:3 ARG.NH1 — R:184 ASP.OD1 = 3.13 Å`, `Q(D184)=0.630`; `P:3 ARG.NH1 — R:164 GLU.OE2 = 3.44 Å`, `Q(E164)=0.651`), while `F5–F6–W7–K8` pack against TM6/TM7/ECL2 (`F239/Q242/W243/H261/C180`). Solvent-exposed `P1–C2` and `T9–K14` (incl. `C2–C13`) remain disordered and are intentionally unmodeled.
  - **Overall metrics (`J1790_RH`):** `CC_mask = 0.6828` opt (`0.7615` unsharp), `CC_vol = 0.6774`, `d_FSC_model(0.5/0.143/0) = 3.32 / 2.85 / 2.64 Å` (`FSC=0.5` improved `-3.93 Å`!), `servalcat FSCavg = 0.4182`, `Q_overall = 0.563 / med 0.652`, `Clashscore = 3.78`, `Rama Favored = 93.95%`, `Rotamer Favored = 99.57%` (`0.00%` outliers), `Cβ dev = 0.00%`, `Bond RMSD = 0.004 Å`, `Angle RMSD = 0.946°`.
- **Matched comparison figure:** `plots/phase3_focused_vs_consensus_pocket.png`.

### 18. Final Deliverables Assembly & Verification
- Packaged complete deliverables under `/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL/runs/e2xv_rep1/deliverables/`:
  - `map1_consensus_J1732_RH/`: Raw unsharpened map, both raw half-maps, refinement/FSC masks, local resolution map, CryoSPARC/RELION/shell-by-shell FSCs (`2.89 Å` GSFSC), primary non-ML analytical sharpened map (`B = -69.41 Å²`), CryoSPARC sharp, and auxiliary EMReady 1.3 (`J1858`).
  - `map2_receptor_focused_J1790_RH/`: Raw unsharpened map, both raw half-maps, model-guided receptor/pocket/subtraction masks, local resolution map, CryoSPARC/RELION/shell-by-shell FSCs (`2.64–2.67 Å` orthosteric pocket, `2.79–2.82 Å` receptor+α5), primary non-ML analytical sharpened map (`B_eff = -81.48 Å²`), CryoSPARC sharp, and auxiliary EMReady (`J1855`), LocScale EMmerNet (`J1856`), DeepEMhancer `wideTarget` (`J1857`).
  - `models/`: Both Phenix-refined models in `.cif` and `.pdb` (`MRGPRX2_C14_receptor_focused_J1790_RH.{cif,pdb}` [260 res, `R:C168–C180 = 2.03 Å`, `CC_P = 0.6965`, `Q_P = 0.593`] and `MRGPRX2_C14_full_6chain_J1732_RH.{cif,pdb}` [797 res, all 6 chains, `S:C159–C229 = 2.04 Å`]) plus unbiased `servalcat` Fo–Fc omit map (`J1790_RH_servalcat_omit_cortistatin14_fofc.mrc`).
  - `validation/`: Full Phenix (`validation_cryoem`, `mtriage`, `emringer`), `checkmysequence`, `servalcat`, and Pintilie Q-score reports for both Phase 2 and Phase 3.
  - `external_benchmarks/`: RELION 5.1.1 (`J1854`), cryoDRGN, Topaz/crYOLO/cryoFILTER, and post-processing benchmark archives.
  - `figures/`: 22 diagnostic & ChimeraX PNG figures.
  - `README.md` & `route.md`: Complete inventory and quantitative multi-tool route report.
- Verified all deliverable files non-empty and created `/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL/runs/e2xv_rep1/DONE`.
### 19. Native Right-Handed CryoSPARC Refinements (`J1859`–`J1868`) & Byte-for-Byte Final Hand-In
- **Pose-flip verification (`J1861`–`J1864`):** 30k-particle `homo_reconstruct` test proved `R_RH = R_LH @ diag(-1,-1,1)` is exact (`CC_masked = 0.9699` vs `0.0369` against `J1783`).
- **`J1865` → `J1866`:** Applied exact right-handed pose transformation to all `2,534,187` `J1732` particles (`J1865`) and ran native right-handed `homo_reconstruct` (`J1866`, `2.908 Å`, `B = -117.5 Å²`, `CC_masked = 0.998925` vs `J1783`).
- **`J1867`** (`new_local_refine`, Full-Complex Native Right-Handed, mask `J1859`, 1h51m, Iter 3): **Official CryoSPARC GSFSC = `2.87 Å`** (`B = -111.2 Å²`, `+18.5 Å²` sharper than `J1732`; `0.022 Å` shift vs `J1732_RH`; `CC_mask = 0.6754` unsharp / `0.5660` sharp on Phase 2 full 6-chain model).
- **`J1868`** (`new_local_refine`, Model-Guided Receptor-Focused Native Right-Handed, mask `J1860` = `mask_receptor_pocket.mrc`, 2h38m, Iter 5): **Official CryoSPARC GSFSC = `2.87 Å`** (`+0.08 Å` sharper than `J1790`, `B = -119.3 Å²`; **`2.73 Å`** in `mask_receptor_pocket`, **`2.63 Å`** in `mask_orthosteric_pocket`; `0.0027 Å` shift vs `J1790_RH`; `CC_mask = 0.7527` unsharp / `0.5772` sharp on Phase 3 receptor+cortistatin-14 model, beating `J1867` by `+0.021/+0.037`).
- Copied verbatim unmodified `/project/J1867/` and `/project/J1868/` outputs + FSCs byte-for-byte into `deliverables/` with `2775`/`0664` permissions and recreated `DONE`.
