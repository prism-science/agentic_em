# Lab Notebook — MRGPRX2 + Cortistatin-14 + mini-GαqiN/Gβ1/Gγ2 + scFv16

**Project:** `X2_C14` | **Workspace:** `mon_e2_arm2m_rep1` | **Work Dir:** `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e2_arm2m_rep1`

## Goal
Obtain the highest-quality interpretable cryo-EM map(s) of the cortistatin-14 (`PCRNFFWKTFSSCK`, disulfide C2–C13) binding site in MRGPRX2. Separate and describe multiple binding states if present. Global resolution is secondary to density quality at the peptide and pocket.

## Starting Data (`W1 / preprocessing`)
- Microscope: 200 keV Talos Arctica, Gatan K3 counting, **0.91 Å/px**, Cs = 2.7 mm, SerialEM multishot array, ~50 e⁻/Å² over 60 frames.
- **Session 1 (`20210311_109_*`)**: `J1` (4,161 movies, dose 50.74 e⁻/Å²) → `J3` (Patch Motion, 4,161 mics, f16, half-mics=200) → `J5` (Patch CTF, 4,161 exposures).
- **Session 2 (`20210312_*`)**: `J2` (8,138 movies, dose 47.87 e⁻/Å²) → `J4` (Patch Motion, 8,137 mics) → `J6` (Patch CTF, 8,137 exposures).
- **Total**: 12,298 CTF-estimated micrographs.

## Team Assignments
- `task-specialist-01`: Workspace setup, exposure metadata QC, micrograph visualization, and micrograph curation.

---
## Step 1: Workspace Creation & Exposure Quality Audit
- Delegated to `task-specialist-01` to initialize workspace `mon_e2_arm2m_rep1`, inspect `J5.exposures` and `J6.exposures` distributions (CTF fit, defocus, astigmatism, ice thickness, motion, filename multishot pattern), generate diagnostic plots & micrograph montages, and recommend curation thresholds.

### Step 1 Results (`task-specialist-01`, workspace `W23` = `mon_e2_arm2m_rep1`)
- Created workspace `mon_e2_arm2m_rep1` (`W23`).
- Audited all 12,298 exposures (`J5`: 4,161 S1, `exp_group_id=0`, dose 50.74 e⁻/Å²; `J6`: 8,137 S2, `exp_group_id=1`, dose 47.87 e⁻/Å²; 1 movie in J4 failed due to corrupt LZW TIFF `20210312_266-9_019.tif`). Micrograph size `[4092, 5760]` at 0.91 Å/px.
- Overall data quality is excellent: 99.7% fit CTF ≤ 4.0 Å (median 3.19 Å), median defocus 1.19 µm (range 0.13–2.33 µm), median rigid motion 11.0 px (S1 14.0 px, S2 9.8 px).
- **Major discovery — 5×5 SerialEM Beam-Image-Shift (BIS) optics groups**: Filenames encode 5×5 serpentine multishot positions (`_000`–`_024`, plus 2 repeat passes `_025`–`_049` in S2 that map cleanly via `shot % 25`, Pearson r = 0.9593). Astigmatism and defocus form textbook 2D planar gradients across the 5×5 grid with astigmatism-angle phase coherence R = 0.921 (S1) and 0.930 (S2), with distinct coma-free alignments between S1 and S2 → **50 optics groups** (`0–24` S1, `25–49` S2) will be crucial for 200 keV Global CTF Refinement.
- **Visual inspection of diagnostic montages** (`qc/micrograph_montage_good.png`, `qc/micrograph_montage_marginal_bad.png`):
  - Particles are abundant, crisp, and well-dispersed across 0.4–1.85 µm defocus. Small dark ethane/ice blobs are common (must be excluded during picking via local power / ML pickers).
  - Low `ice_thickness_rel` (~0.97–0.985) corresponds to ultra-thin, high-contrast ice → no lower ice cutoff.
  - `df_range_span_A > 1000 Å` cleanly catches torn-ice / foil-edge micrographs that evade standard CTF cutoffs.
- **Decision (Curation Option A)**: Keep `ctf_fit <= 5.0 Å`, `df >= 0.40 µm`, `ice <= 1.10`, `df_span <= 1000 Å`, `motion <= 60 px` → **12,136 / 12,298 (98.7%)** exposures (4,038 S1 + 8,098 S2).
- Instructed `task-specialist-01` to run native `curate_exposures_v2`, create the 50-optics-group curated exposure set (External job + CSV mapping table), and create a 500-micrograph stratified pilot subset for rapid picking/template/Topaz development.

### Step 1b Completed (`task-specialist-01`)
- **`J1195`** (`curate_exposures_v2`, native on `J5.exposures` + `J6.exposures`): **12,136 accepted** (4,038 S1 + 8,098 S2), 162 rejected. 100% UID verified against Option A.
- **`J1197`** (External on `J1195.exposures_accepted`): Assigned **50 SerialEM 5×5 BIS optics groups** (`exp_group_id` `0–24` S1, `25–49` S2; 122–174 mics/group in S1, 296–338 mics/group in S2). Lookup table saved to `qc/exposure_optics_groups.csv`. All 13 exposure slots intact.
- **`J1198`** (External on `J1197.exposures`): **500-micrograph stratified pilot subset** (166 S1 + 334 S2, defocus 0.50–1.90 µm, all 50 optics groups represented).

---
## Step 2: Pilot Particle Picking & Extraction (`J1198`, 500 micrographs)
- Assigned `task-specialist-02` as **Particle Picking & Extraction Specialist**.
- Strategy: Start with pilot Blob Picker (circular + elliptical, 80–150 Å) on `J1198.exposures` (500 mics) → inspect NCC & local power distributions + visual pick overlays to exclude dark ethane blobs & carbon edges → `inspect_picks_v2` → extract at 320 px box (291.2 Å) Fourier-cropped to 128 px (2.275 Å/px). These pilot particles will feed initial 2D classification to build clean templates and Topaz training data before full-dataset (12,136 mics) picking.

### Step 2a Completed (`task-specialist-02`)
- **`J1199`** (`blob_picker_gpu` on `J1198.exposures`, 80–150 Å circle+ellipse, min dist 0.55): **833,429 raw picks** (median 1,673/mic).
- **`J1200`** (`inspect_picks_v2`, `calibrate_ncc=true`, `calibrate_pow=true`, `ncc>=0.45`, `lpower in [450, 820]`): **208,831 filtered picks** (median 422.5/mic). Defocus calibration was critical: collapsed the true-particle local-power band across 0.5–1.9 µm defocus and cleanly rejected ~95%+ of discrete dark ethane blobs.
- **`J1204`** (`extract_micrographs_multi`, box 320 px → Fourier-cropped 128 px = 2.275 Å/px, f16): **180,321 extracted pilot particles** (54,696 S1 + 125,625 S2). Verified all 50 BIS optics groups (`0–49`) inherited intact.
- Visual review of `picking/pilot_blob_zooms_J1200.png`: discrete ethane blobs rejected; large uniform crystalline ice sheets still produce some picks, which 2D classification + ML picking (Topaz/crYOLO) will eliminate.

### Step 2b: Pilot 2D Classification (for Templates & Topaz Training)
- Assigned `task-specialist-03` as **2D Classification & Initial 3D Reconstruction Specialist**.
- Running `class_2D_new` (100 classes, mask 160 Å, `force_max=false`, 2 GPUs) on `J1204.particles` to inspect complex integrity, view distribution (side vs end-on views), and generate clean 2D templates + Topaz training coordinates.

### Step 2b Completed (`task-specialist-03`)
- **`J1205`** (`class_2D_new` on `J1204.particles`, 100 classes, 160/180 Å mask, `force_max=false`, 40 online + 2 full iters, batch 200, 2 GPUs): 179,953 particles (368 dupes removed).
- Visual review of `pilot_2d/pilot_2d_classes.png` and `pilot_2d/pilot_2d_zoom_candidates.png`:
  - **Outstanding particle quality**: 8 A++ side/oblique classes (`7,71,84,88,54,0,38,97`, 34,064 particles, 8.4–10.4 Å) clearly resolve parallel TM α-helices inside the oval micelle + mini-GαqiN/Gβ1/Gγ2 + protruding scFv16.
  - 6 crisp end-on / steep-oblique classes (`12,33,60,44,15,68`, ~13.6k particles, 10.5–12.4 Å) show genuine internal secondary-structure contrast (essential to keep for isotropic orientation coverage).
  - ~50% of blob picks were pure ice/noise, ~4% empty micelles (`19,9,76,21`), ~4% candidate dissociated G-protein/scFv16 (`8,11,69,20`), ~3% touching doubles.
  - Yield from just 500 mics: **51,278 clean intact complex particles (~103/mic)** → projects to **>1.25–2M clean particles** across all 12,136 curated micrographs!
- **Decisions**:
  - Run two `select_2D` jobs on `J1205`:
    - **Topaz training set (12 crisp classes, 43,349 particles)**: `7,71,84,88,54,0,38,97,12,33,60,44` (both side/oblique AND top/bottom views, zero empty-micelle/free-G-protein contamination).
    - **2D Templates & Pilot Ab-Initio set (16 diverse intact classes, 51,278 particles)**: `7,71,84,88,54,0,38,97,12,33,60,44,49,51,68,15`.
  - Run Pilot Ab-Initio 3D (`homo_abinit`, K=3 classes) on the 16-class set to obtain an initial 3D complex reference + decoy/junk volumes for downstream full-dataset heterogeneous cleanup.

### Step 2b (continued) Completed (`task-specialist-03`)
- **`J1211`** (`select_2D`, 12 crisp intact classes `7,71,84,88,54,0,38,97,12,33,60,44`): **43,349 particles** (Topaz training set, side + structured end-on views).
- **`J1212`** (`select_2D`, 16 intact classes): **51,278 particles** (2D templates & pilot ab-initio).
- **`J1213`** (`homo_abinit`, K=3, C1 on `J1212.particles_selected`):
  - `class_0`: **22,662 (44.2%)** — **Textbook intact MRGPRX2–micelle–mini-GαqiN/Gβ1/Gγ2–scFv16** complex! Visible TM helices in micelle, intracellular Gα coupling cavity, Gβ propeller, and scFv16; continuous 360° azimuth and −50° to +60° elevation coverage.
  - `class_1`: **18,497 (36.1%)** — Intact complex, opposite enantiomorphic hand of `class_0` (`r_flipY = 0.767`). Together `class_0 + class_1` = **41,159 (80.3%)** confirmed intact complex particles from 500 mics.
  - `class_2`: **10,119 (19.7%)** — Micelle-only / dissociated-G-protein decoy.

### Step 2c: Head-to-Head Picking Benchmark on Pilot 500 Micrographs (`J1198`)
- Instructed `task-specialist-02` to benchmark **3D-Projection Template Picker** (50 isotropic projections of `J1213.volume_class_0`) vs **Trained Topaz** (trained on `J1198.exposures` + `J1211.particles_selected`, `expected_num_particles=180`, scale=8) on `J1198.exposures` before scaling to all 12,136 curated micrographs (`J1197.exposures`).

### Step 2c Completed (`task-specialist-02`) — Head-to-Head Pilot Picker Benchmark (`J1198`)
- **Arm A (3D-Template Picker)**: `J1216` (50 isotropic projections of `J1213.volume_class_0`) → `J1217` (`template_picker_gpu`, 140 Å, 46 min on 500 mics → ~9.3 h projected on 12,136 mics) → `J1220` (`inspect_picks_v2`). On held-out 100 VAL mics @ 300/mic: 63.7% intact recall (**69.2% side vs only 43.5% end-on** — severe −25.7% end-on bias!), and picked 132 false positives on crystalline-ice sheet `idx=10`.
- **Arm B (Trained Topaz ResNet8, scale=8 = 7.28 Å/px)**: Trained on 400-train / 100-val split of `J1198` (`J1211` particles, `expected_num_particles=180`, `r=6`, true `GE-binomial` after patching `topaz 0.3.20` 3D-meshgrid bug in `pixels_given_radius`). Best validation checkpoint: **Epoch 4** (`picking/topaz_pilot/model_resnet8_epoch4.sav`).
  - On held-out 100 VAL mics: **84.4% intact recall @ 300/mic** and **90.0% @ 400/mic** with **perfect view isotropy** (90.0% side / 89.8% end-on!).
  - **0 picks** on crystalline-ice sheet `idx=10`, near-zero on `idx=120` ice sheet, ~100% ethane-blob exclusion.
  - **Defocus calibration fix**: Raw Topaz scores trend +2.163/µm with defocus; linear calibration (`score_cal = score - (2.163 * df_um - 3.666) - 1.0704`) recovers low-defocus micrographs (`0.5–0.8 µm`: 27.8% → 65.9% recall) at zero runtime cost.
- **Decision (Full-Dataset Picking on `J1197`, 12,136 micrographs)**:
  - Drop 3D-Template Picker (too slow and end-on-biased).
  - Run **Defocus-Calibrated Trained Topaz (`model_resnet8_epoch4.sav`) alone** across all **12,136 curated micrographs (`J1197.exposures`)** using a **2-GPU in-memory streaming pipeline** (no writing downsampled MRCs to disk; vectorized batched GPU GMM normalization matching pilot GMM) at **`score_cal >= -1.55`** (~350 picks/mic → ~4.2M raw picks → ~3.6M extracted particles).
  - Extract immediately with `extract_micrographs_multi` at **320 px box Fourier-cropped to 96 px (3.033 Å/px, float16)** so multi-reference 3D heterogeneous refinement cleanup runs fast on 2× H200s!

### Step 2d Completed (`task-specialist-02`) — Full-Dataset Topaz Picking & Extraction (`J1197`)
- Vectorized GPU-batched 12-init GMM verified `r = 1.000000` vs stock Topaz on 5 pilot micrographs (76× speedup).
- **2-GPU streaming Topaz inference** (`model_resnet8_epoch4.sav`, `scale=8`, zero intermediate MRC disk writes) completed all **12,136 curated micrographs in 19.45 min**!
  - Full raw archive (`score_cal >= -2.5`): **6,995,057** picks saved to `picking/full_topaz_picks_all.npz`.
  - Defocus-calibrated threshold `score_cal >= -1.55`: **4,342,209** filtered picks (median 366/mic).
- **`J1241`** (External job, Topaz picks linked to `J1197.exposures`): **4,342,209** picks.
- **`J1242`** (`extract_micrographs_multi`, `box=320 px` [291.2 Å] → `bin=96 px` [**3.0333 Å/px**], `output_f16=true`, 2 GPUs, 70.7 min): **4,304,134 extracted particles** across 12,131 micrographs (1,366,819 S1 + 2,937,315 S2; median 363/mic).
  - Verified all **50 SerialEM BIS optics groups (`0–49`)** populated (`40,326–126,438` particles/group).
  - Visual check (`picking/full_topaz_summary.png`): zero picks on dark ethane blobs or crystalline ice sheets across unseen S1/S2 micrographs.

---
## Step 3: Full-Dataset Multi-Reference 3D Heterogeneous Cleanup
- Instructed `task-specialist-03` to:
  1. Generate **4 realistic junk/micelle/noise decoy volumes** via `homo_abinit` (K=4 on a 40k random subset of `J1212.particles_excluded`).
  2. Run **Round 1 Multi-Reference 3D Heterogeneous Refinement (`hetero_refine`, 6 classes)** on all **4,304,134 particles (`J1242.particles`)** using **1 good intact reference** (`J1213.volume_class_0`, single consistent hand!) + **5 decoys** (`J1213.volume_class_2` micelle-only + the 4 junk decoys) on 2× H200 GPUs.
  3. Inspect all 6 output maps, FSCs, particle counts, and orientation distribution before Round 2 cleanup.

### Step 3a Completed (`task-specialist-03`) — Round 1 Multi-Reference 3D Heterogeneous Cleanup
- **`J1251`** (`homo_abinit`, K=4, 40k particles from `J1212.particles_excluded`, 15 Å): generated 4 distinct junk/micelle/blob decoys (10.6 min).
- **`J1253`** (`hetero_refine`, 6 classes: `J1213.volume_class_0` intact + `J1213.volume_class_2` micelle + 4 `J1251` junk decoys on all 4,304,134 `J1242.particles` @ 96 px, 3.0333 Å/px, 3h 42m on 1 GPU):
  - **`class_0` (Intact MRGPRX2–micelle–miniG–scFv16)**: **2,011,987 particles (46.75%)**, reached **6.26 Å Nyquist**! Central slices (`cleanup_3d/het_r1_classes.png`) are extraordinarily clean with zero background noise, clear 7TM helices in micelle, and crisp G-protein/scFv16.
  - **`class_1..5` (Decoys)**: **2,292,147 particles (53.25%)** rejected cleanly with zero intact complex leakage.
  - **Diagnostics of `class_0`**: Balanced across sessions (33.6% S1 / 66.4% S2), all **50 BIS optics groups** intact (min 19,201 particles/group), median defocus 1.29 µm, **near-isotropic orientation coverage** (`|elev| > 45° = 24.1%`, `|elev| > 60° = 12.0%`, min 348 particles in every 10°×10° angular bin!).

### Step 3b: Parallel 2-GPU Round 2 Cleanup (`task-specialist-03`)
- To use BOTH H200 GPUs simultaneously (since CryoSPARC `hetero_refine` is single-GPU), instructed `task-specialist-03` to:
  1. Remove duplicates (`remove_duplicates`, 25 Å min separation) on `J1253.particles_class_0`.
  2. Split deduplicated particles 50/50 (`particle_sets`).
  3. Queue TWO parallel 5-class `hetero_refine` jobs concurrently across GPU 0 and GPU 1 (`2× J1253.volume_class_0` + 3 decoys `J1253.volume_class_1, 2, 4`, `multirefine_res_init=15 Å`) to strip residual borderline/micelle/flexible particles in ~40 min wall time before unbinned 320 px (`0.91 Å/px`) re-extraction.

### Step 3b Completed (`task-specialist-03`) — Deduplication & Parallel 2-GPU Round 2 Cleanup
- **`J1264`** (`remove_duplicate_particles`, 25 Å separation on `J1253.particles_class_0`): **1,985,565 kept** (26,422 duplicates removed, 1.31%).
- **`J1265`** (`particle_sets`, random 50/50 split): `split_0` = 992,782, `split_1` = 992,782.
- **`J1266`** (Half A, GPU 0, 68m) & **`J1267`** (Half B, GPU 1, 71m) — concurrent 5-class `hetero_refine` (`2× J1253.c0` + `J1253.c1,c2,c4`, 96 px, `res_init=15 Å`):
  - **Extraordinary reproducibility**: Half A intact (`c0+c1`) = **864,869 (87.12%)**; Half B intact (`c0+c1`) = **863,724 (87.00%)**.
  - All four intact volumes hit **6.26 Å Nyquist** with identical receptor TM sharpness (`max_rec = 1.81–1.84`, cross-job `r = 0.96–0.98`, clean background `bg_std = 0.011`).
  - Residual 12.94% (**256,971 particles**) cleanly stripped into micelle, touching-neighbor, and noise decoys.
- **Decision**: Merge all four intact classes (`J1266 c0+c1` + `J1267 c0+c1` = **1,728,593 clean, deduplicated intact particles**, 40.2% of original 4.30M Topaz picks) for recentered unbinned `320 px @ 0.91 Å/px` re-extraction!

---
## Step 4: Unbinned Re-Extraction, Consensus Refinement, Optics/CTF & Motion Polishing
- Instructed `task-specialist-02` to re-extract all **1,728,593** cleaned intact particles (`J1266.particles_class_0/1` + `J1267.particles_class_0/1`) from `J1197.exposures` at **full unbinned 320 px (`0.91 Å/px`, 291.2 Å box, `recenter=true`, `output_f16=true`, 2 GPUs)**.

### Step 4a Completed (`task-specialist-02`) — Full-Resolution Unbinned Re-Extraction
- **`J1272`** (`extract_micrographs_multi` on `J1197.exposures` + `J1266 c0/c1` + `J1267 c0/c1`, `box=320 px` unbinned @ **0.91 Å/px**, `recenter=true`, `output_f16=true`, `force_reextract_CTF=true`, 2 GPUs, 79.3 min):
  - **1,717,399 extracted particles** (0.65% recentered border drop; 582,437 S1 [33.9%] + 1,134,962 S2 [66.1%] across 12,126 micrographs).
  - Verified `blob/shape = [320, 320]`, `psize_A = 0.91`, sub-pixel recentering (`shift std = 0.287 px`), and all **50 SerialEM BIS optics groups (`0–49`)** populated (`16,412–52,478` particles/group).

### Step 4b: Consensus NU-Refinement, 50-Group BIS Optics Ablation, Handedness & Local Resolution
- Assigned `task-specialist-04` as **Consensus 3D Refinement, Optics/CTF Refinement & Motion Polishing Specialist**.
- Launching unbinned `nonuniform_refine_new` on `J1272.particles` (`J1266.volume_class_0` initial ref, C1) with full 50-group Global CTF refinement + per-particle defocus refinement (and concurrent baseline NU-refinement on GPU 1 if SSD/RAM permits for controlled optics ablation), followed by quantitative + visual α-helix handedness check and local resolution mapping across G-protein vs MRGPRX2 TM/peptide pocket.

### Step 4b Completed (`task-specialist-04`) — Consensus NU-Refinement, 50-Group BIS Ablation, Handedness & Local Res
- **`J1277`** (Primary `nonuniform_refine_new` on `J1272.particles`, C1, 1,714,174 retained particles, full 50-group BIS Global CTF [tilt, trefoil, spherical, tetrafoil, aniso mag] + per-particle defocus + scale min, 3h 45m):
  - **GSFSC = 2.78 Å** (Auto-tight uncorr 2.74 Å; Unmasked 3.03 Å; **Guinier B = −116.9 Å²**; cFAR = 0.65, directional 2.53–2.97 Å).
  - **Refined 50-group BIS optics**: Beam tilt `|t|` med 0.143 mrad (max 0.263 mrad, clean S1 vs S2 separation), Cs shifted `2.70 → 3.078 mm` (+0.38 mm!), aniso mag `0.40%`, per-particle `Δdf` med `+92.6 Å` (std 202.5 Å).
- **`J1278`** (Controlled Baseline `nonuniform_refine_new`, identical except optics & defocus OFF, concurrent on GPU 1, 53.5m):
  - **GSFSC = 2.94 Å** (Unmasked 3.23 Å; **Guinier B = −142.7 Å²**).
  - **Controlled ablation gain from 50-group BIS optics + defocus**: **+0.16 Å GSFSC**, **+0.20 Å unmasked FSC**, **+25.8 Å² B-factor**!
- **Handedness Verification (`consensus/consensus_handedness_check.png`)**: Unanimous **7 / 7 independent α-helices** (3 G-protein + 4 MRGPRX2 7TM) confirm **`J1277` is TRUE BIOLOGICAL RIGHT-HANDED** (Python mean ΔCC = +0.251; ChimeraX `fitmap` 0.72–0.75 vs Z-flip 0.34–0.51). **No Z-flip needed.**
- **`J1301`** (`local_resolution` on `J1277`, FSC=0.143):
  - G-protein/scFv16 core (`Z ≥ 165`): med **2.29 Å** (IQR 2.25–2.36 Å).
  - MRGPRX2 7TM bundle (`118 ≤ Z < 155`): med **2.48 Å** (IQR 2.37–2.58 Å).
  - MRGPRX2 EC / cortistatin-14 pocket (`105 ≤ Z < 130`): protein core med **2.56 Å** (all masked voxels med **2.70 Å**, rim 2.9–3.3 Å).
  - Visual inspection (`consensus/consensus_map_and_localres.png`): Distinct connected peptide-like density is ALREADY clearly visible inside the wide, shallow MRGPRX2 extracellular orthosteric pocket, slightly softer than the G-protein core due to receptor–G-protein hinge motion and potential conformational/occupancy heterogeneity.

---
## Step 5: Receptor-Focused Local Refinement (± Subtraction) & Cortistatin-14 Binding-State Classification
- **Strategy (2-GPU Parallel, optics/defocus flags OFF since converged on `J1277.particles`)**:
  - Assigned `task-specialist-05` as **Focused Refinement, Signal Subtraction & Mask Design Specialist** to:
    1. Design, visually verify, and import 4 clean soft masks from `J1277.volume`: `receptor_refinement_mask`, `gprotein_subtraction_mask`, `receptor_tight_fsc_mask` (protein+peptide, excluding bulk micelle), and `pocket_focus_mask` (EC half of MRGPRX2 + full cortistatin-14 pocket + ECLs).
    2. Run **Run 5A (Unsubtracted Receptor-Focused Local Refinement)** on GPU 0 concurrently with **Run 5B (G-protein Signal Subtraction + Subtracted Receptor-Focused Local Refinement)** on GPU 1 (`nonuniform=true`, `recenter=true`, optics/defocus OFF).
    3. Compare local resolution & cortistatin-14 pocket density (`J1277` vs Run 5A vs Run 5B) so the sharpest receptor-aligned particles immediately feed `task-specialist-06` for focused 3D classification & 3DVA of cortistatin-14 binding states.

### Step 5a Completed (`task-specialist-05`) — Zero-Bleed Masks & Tight-Prior Receptor-Focused Local Refinement
- **Final Verified 3D Masks (`320³ @ 0.91 Å/px`)**:
  - **`J1362`** (`mask_receptor_refine_v2.mrc`, 505.4 kÅ³): curved cleft + Euclidean G-prot exclusion (0 bleed voxels into G-prot/scFv16).
  - **`J1363`** (`mask_gprotein_subtract_v2.mrc`, 416.3 kÅ³): covers 99.76% of Gα/Gβ/Gγ/scFv16, 0 receptor voxels.
  - **`J1317`** (`mask_receptor_tight_fsc.mrc`, 130.0 kÅ³): micelle-free MRGPRX2 7TM + ECLs + full C14 pocket (for honest receptor FSC).
  - **`J1318`** (`mask_pocket_focus.mrc`, 78.3 kÅ³): upper 7TM rim + ECL1/2/3 + generous cortistatin-14 orthosteric cavity.
  - *(Superseded v1 masks `J1313`/`J1316` had 2,812 scFv16 bleed voxels causing a `+2.29` spike in `J1315`; fixed completely in v2.)*
- **Key Physics Discovery (Pose Diffusion at `5°/3 Å` → Tight-Prior `2°/1.5 Å` Breakthrough)**:
  - Standard-prior (`5°/3 Å`, `init_res=8 Å`) local refinements — both unsubtracted (`J1364`) and G-protein-subtracted (`J1368`, from gold-standard half-map subtraction `J1365`) — suffered Maxwell-Boltzmann (`χ_3`) pose diffusion (`~7.3° ≈ √2 × 5°`), degrading C14 pocket FSC (`2.97 → 3.11–3.22 Å`).
  - Switching to a **tight physiological rocking prior (`sigma_r=2.0°`, `sigma_s=1.5 Å`, `init_r=6°`, `init_s=3 Å`, `init_res=6.0 Å`, `NU=on`, `FSC_noise_sub=on`)** completely eliminated pose diffusion and delivered a decisive improvement over `J1277` consensus across BOTH subtracted (**`J1380`**, Arm 5C) and unsubtracted (**`J1386`**, Arm 5D):
    - **Same-Mask C14 Pocket FSC (0.143, corr, `J1318`)**: `2.966 Å (J1277)` → **`2.888 Å (J1380)`** / **`2.881 Å (J1386)`** (**+0.08–0.09 Å**).
    - **Identical-Mask (`J1317`) LocalRes in C14 Pocket Protein**: `2.733 Å (J1277)` → **`2.623 Å (J1380)`** / **`2.621 Å (J1386)`** (**+0.11 Å**; best 10% P10 = **`2.40 Å`**!).
    - **Identical-Mask (`J1317`) LocalRes in 7TM+ECL Protein**: `2.673 Å (J1277)` → **`2.560 Å (J1380)`** / **`2.558 Å (J1386)`** (**+0.11 Å**).
    - **Isotropy & Cleanliness**: `J1380` cFAR = `0.42` (`2.74–3.39 Å`), raw peak `0.716` (spotless); `J1386` cFAR = `0.39`, Guinier B = `−101.8 Å²`.
    - Visual inspection (`focused/receptor_local_comparison.png`): cortistatin-14 pocket backbone and aromatic side-chain density at `Z=114–126` dramatically sharper and better connected in `J1380`/`J1386` than `J1277`.

### Step 5b: Concurrent 2-GPU Cortistatin-14 Binding-Pocket Heterogeneity Analysis
- Assigned `task-specialist-06` as **Conformational & Binding-State Heterogeneity Specialist**.
- Launching TWO complementary, independent alignment-free heterogeneity analyses concurrently across BOTH H200 GPUs (with zero SSD cache thrashing):
  - **GPU 0**: Focused alignment-free 3D Classification (`class_3D`, `K=8`, PCA init, `target_res=4.0 Å`) on G-protein-subtracted tight-prior `J1380.particles` (`compute_use_ssd=false`), solvent mask `J1362`, focus mask `J1318` (`mask_pocket_focus`).
  - **GPU 1**: 3D Variability Analysis (`var_3D`, 3 modes, `filter_res=4.0 Å`) + `var_3D_display` (simple + 6 clusters) on unsubtracted tight-prior `J1386.particles` (reuses already-cached 328 GiB `J1272` SSD blobs!) focused inside `J1318` (`mask_pocket_focus`).
- Goal: Determine decisively whether multiple cortistatin-14 binding states (or apo vs bound, or distinct peptide/ECL conformations) exist, and identify the cleanest/distinct bound particle population(s) for final tight-prior local refinement.

### Step 5b Completed (`task-specialist-06`) — Cortistatin-14 Binding-Pocket Heterogeneity Proof
Four independent alignment-free heterogeneity analyses across subtracted (`J1380`) and unsubtracted (`J1386`) tight-prior particles, two resolutions (`4.0 Å` and `6.0 Å`), and two mask scales (`J1318` 78.3 kÅ³ full EC pocket and `J1427` 9.6 kÅ³ surgical C14 cleft), rigorously verified by **held-out 2.8–5.4 Å gold-standard cross-class FSC**:
- **`J1403`** (`class_3D`, K=8, PCA, 4.0 Å on `J1380` + `J1318`): Uniform ~12.5% splits, ALL 8 classes strongly peptide-occupied (`Pep/TM = 1.033–1.130`), flat 7D noise PCA (`16.7%..12.2%`), and **held-out cross-class FSC (`J1423/J1425/J1426`)** collapsed immediately past 3.81 Å (`ΔFSC ≈ 0.000` at 3.64 & 3.43 Å) — proving apparent low-res differences were noise overfitting.
- **`J1428`** (`class_3D`, K=4, PCA, 6.0 Å on unsubtracted `J1386` + surgical `9.6 kÅ³` C14 cleft mask `J1427`): Balanced half-sets (`49.93–50.05%`), flat posteriors (`median ESS = 3.936 / 4.000`), ALL 4 classes peptide-occupied; **held-out cross-class FSC (`J1442` C0 vs `J1443` C2)** collapsed past 6.0 Å (`ΔFSC = −0.0004` to `−0.0025`; `C0 = 2.762 Å`, `C2 = 2.769 Å`).
- **`J1404`** (`var_3D`, 3 modes, 4.0 Å on `J1386` + `J1318`, + `J1525`/`J1526` display) & **`J1429`** (`var_3D`, 3 modes, 6.0 Å + `J1508`/`J1509` display):
  - Strictly **unimodal Gaussian** latent space (`Sarle's BC = 0.287–0.315` vs `0.333` Normal, bimodal threshold `> 0.555`), zero discrete clusters, all 6 `J1526` clusters fully peptide-occupied (`Pep/TM = 1.038–1.122`).
  - Mode 0 (`+12–16%` eigenvalue lift) captures only tiny continuous sub-Ångström micro-flexibility (`J1516`/`J1517` 3σ Mode 0 poles: `ΔFSC = −0.003` to `−0.012` at 3.5–5.4 Å, rigid-body 3D shift `|Δr| = 0.020 Å`).
  - Cross-method contingency overlap (`J1403 × J1526`: `Cramér's V = 0.063`; `J1428 × J1526`: `V = 0.076`) confirms zero reproducible discrete sub-states.
- **Conclusion**: **ONE single, dominant, high-occupancy cortistatin-14 binding state** (zero apo/empty subpopulation, zero second discrete binding pose). Retaining all **1,714,174** clean particles in our tight-prior receptor-focused local refinements (`J1380` / `J1386`) is scientifically optimal.

---
## Step 6: Map Post-Processing, Sharpening Comparison, Validation & Deliverables
- Assigned `task-specialist-07` as **Map Post-Processing, Visualization & Quality Assessment Specialist**.
- Tasks:
  1. Run CryoSPARC native B-factor sharpening sweep & Local Resolution Filtering (`local_filter`) on `J1380` (Primary subtracted receptor-focused), `J1386` (unsubtracted receptor-focused), and `J1277` (full-complex consensus).
  2. Run GPU post-processing benchmarks (`DeepEMhancer` half-map `tightTarget`/`highRes`, `EMReady`, and `LocScale` model-free) on `J1380` & `J1386`, comparing rigorously against conservative experimental B-factor & local-filtered maps right inside the cortistatin-14 binding site (`J1427`) to select the clearest, artifact-free visualizations and import key post-processed volumes back into workspace `W23`.
  3. Compute complete validation metrics (`phenix.mtriage`, phase-randomized gold-standard FSC curves across `J1317` tight receptor, `J1318` EC pocket, `J1427` surgical C14 cleft, and `J1277` global auto-tight mask), generate publication-grade cortistatin-14 pocket inspection figures, and stage all deliverables cleanly under `$WORK_DIR/deliverables/`.

### Step 6a Completed (`task-specialist-07`) — Post-Processing, Sharpening Benchmark & Quantitative Validation
- **CryoSPARC Native Post-Processing & Imported ML Volumes (`W23`)**:
  - `local_filter`: **`J1527`** (`J1380`, `B=-85 Å²`), **`J1530`** (`J1386`, `B=-85 Å²`), **`J1531`** (`J1277`, `B=-90 Å²`).
  - `sharpen` (optimal global B-factor from sweep `-60/-80/-95/-110 Å²`, peaking C14 backbone continuity at `-80 Å²`): **`J1528`** (`J1380`, `B=-80 Å²`), **`J1533`** (`J1386`, `B=-80 Å²`), **`J1534`** (`J1277`, `B=-90 Å²`).
  - Imported ML visual aids (`DeepEMhancer` half-maps & `EMReady`): **`J1536`** (`J1380` DeepEMhancer `highRes`), **`J1537`** (`J1380` `tightTarget`), **`J1538`** (`J1380` EMReady — rejected as primary/aid after audit), **`J1539`** (`J1386` `highRes`), **`J1540`** (`J1277` `tightTarget`).
- **Final Validated Resolutions (`320³ @ 0.91 Å/px`, verified RIGHT-HANDED, 1,714,174 particles)**:
  - **Primary Map — `J1380` (Receptor-Focused Tight-Prior `2°/1.5 Å`, G-Protein Subtracted)**:
    - Refinement mask `J1362` (505.4 kÅ³): **3.06 Å** (CryoSPARC native auto-tight **3.04 Å**, `cFAR = 0.42`, `phenix.mtriage 3.02 Å`)
    - Micelle-free Tight Receptor + C14 FSC mask `J1317` (130.0 kÅ³): **3.05 Å** (`phenix.mtriage 3.02 Å`)
    - EC Cortistatin-14 Pocket FSC mask `J1318` (78.3 kÅ³): **2.89 Å** (`phenix.mtriage 2.86 Å`)
    - Local resolution in C14 cleft (`J1389` over `J1427`): median **2.59 Å** (`P10 = 2.43 Å`, `P90 = 2.92 Å`); supplemental surgical cleft `J1427` (9.61 kÅ³) phase-rand FSC = **2.48 Å**.
  - **Companion Map — `J1386` (Receptor-Focused Tight-Prior `2°/1.5 Å`, Unsubtracted)**:
    - `J1362`: **3.07 Å** (`phenix.mtriage 2.95 Å` auto); `J1317`: **3.06 Å** (`mtriage 3.05 Å`); `J1318` EC Pocket: **2.87 Å** (`mtriage 2.88 Å`); C14 cleft locres med **2.59 Å** (`P10 = 2.43 Å`); `CC = 0.994` vs `J1380` inside C14 cleft.
  - **Full-Complex Consensus — `J1277` (50-Group BIS Global CTF + Defocus NU-Refinement)**:
    - Global Auto-Tight GSFSC: **2.78 Å** CryoSPARC (**2.76 Å** phase-rand script, **2.75–2.79 Å** `phenix.mtriage`, `cFAR = 0.65`, directional `2.53–2.97 Å`); whole-complex locres med **2.45 Å** (G-prot core `2.29 Å`); `J1317` Tight Receptor **2.96 Å**; `J1318` EC Pocket **2.97 Å**.
- **Anti-Hallucination Audit (`postproc/ml_antihallucination_report.json`)**:
  - **`J1536` (`DeepEMhancer highRes`)**: `CC = 0.809` vs `J1528 B=-80`, **100.0%** of top-10% voxels `> +1.0σ` in `J1528` (`99.8%` in `J1527`, min `+0.89σ`) — **zero hallucination**, 1:1 visual match with `J1527` (`cortistatin14_pocket_hero.png` Panel E).
  - **`J1538` (`EMReady`)**: `7.5%` of top-10% voxels `< +1.0σ` in `J1527` (min `−1.76σ`), bridging weak troughs — **excluded** from recommended visual aids.
- **Decision on Optional Atomic Modeling**: With no internet/PDB templates, no ModelAngelo/AlphaFold, and no interactive Coot GUI available, building a de novo GPCR+peptide model risks sequence-register artifacts. Our experimental & validated maps (`J1527`/`J1528`/`J1536` + `J1277` + `J1386`) clearly resolve the cyclic cortistatin-14 arch and side-chain pockets at `2.43–2.59 Å` local resolution and fulfill the project goal completely. Proceeding directly to Step 6b deliverables assembly and verification.

### Step 6b Completed (`task-specialist-07`) & Final Project Lead Sign-Off
- Staged **60 verified files (3.56 GiB)** under `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e2_arm2m_rep1/deliverables/`:
  - `map1_primary_receptor_focused_J1380/` (18 files): unsharpened, half-maps, primary experimental `J1527` (`local_filter`, B=-85), optimal global `J1528` (`B=-80`), validated ML visual aid `J1536` (`DeepEMhancer highRes`), `J1389` locres, all 5 zero-bleed masks (`J1362`, `J1363`, `J1317`, `J1318`, `J1427`), all 5 FSC CSVs, and `phenix_mtriage_J1380_summary.txt`.
  - `map2_full_complex_consensus_J1277/` (16 files): unsharpened, half-maps, `J1531` (`local_filter`, B=-90), `J1534` (`B=-90`), `J1540` (`DeepEMhancer tightTarget`), `J1301`/`J1360` locres, `J1277` refine & auto-tight FSC masks, 5 FSC CSVs, and `phenix_mtriage_J1277_summary.txt`.
  - `map3_companion_receptor_unsubtracted_J1386/` (13 files): unsharpened, half-maps, `J1530` (`local_filter`, B=-85), `J1533` (`B=-80`), `J1539` (`DeepEMhancer highRes`), `J1402` locres, 5 FSC CSVs, and `phenix_mtriage_J1386_summary.txt`.
  - `figures/` (11 publication/validation PNGs).
  - `README.md` and `route.md` (audited directly by Project Lead).
- Automated audit passed **100% (0 errors)**: 29/29 MRC headers verified `(320, 320, 320) @ 0.91 Å/px`, `origin=(0,0,0)`, finite values; 15/15 FSC CSVs valid; 11/11 PNGs valid; 60/60 1:1 manifest match; `EMReady` (`J1538`) cleanly excluded.
- Created final completion marker `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e2_arm2m_rep1/DONE`. Project complete.

### Final FSC Deliverables Completion & Sign-Off (Post-Audit Verification)
- Added native CryoSPARC `validation` (FSC) jobs in `W23` for all three final maps covering the peptide site: **`J1543`** (`J1380` + `J1317` tight receptor+C14, `3.04 Å`), **`J1547`** (`J1277` + `J1317`), **`J1546`** (`J1386` + `J1317`), plus `J1542`/`J1544`/`J1545` (`J1318` EC pocket).
- Staged missing CryoSPARC auto-tight masks (`J1380_mask_fsc_auto.mrc`, `J1386_mask_fsc_auto.mrc`), native CryoSPARC FSC `.png`/`.txt`/`.xml` outputs, EMDB-standard `<fsc>` `.xml` curves, phase-randomized `.csv` curves, and dedicated standalone publication FSC curve PNGs (`fsc_J1380_curves.png`, `fsc_J1277_curves.png`, `fsc_J1386_curves.png`, `figures/fsc_curves_all_final_maps.png`).
- Set world-readable permissions (`chmod -R a+rX`) across `$WORK_DIR/deliverables/` and verified **95/95 files (3.80 GiB)** pass 100% automated MRC/CSV/XML/PNG/TXT/manifest audit (0 errors, 0 missing, 0 unlisted).
- Recreated empty completion marker `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e2_arm2m_rep1/DONE`.
