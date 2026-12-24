# Processing Notebook — EMPIAR-10853 (MRGPRX2–cortistatin-14–Gq–scFv16)

- **CryoSPARC Project:** `P4`
- **Workspace:** `mc_nx_arm2_rep1` (`W25`)
- **Read-only preprocessing workspace:** `preprocessing` (`W1`: `J1`–`J6`)
- **Server work directory:** `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG_MODELCMP/runs/nx_arm2_rep1`
- **Compute:** 2 × NVIDIA H200 (141 GB), 24 CPU cores, 240 GiB RAM, lane `mc_nx2`
- **Primary goal:** Obtain the highest-quality interpretable map(s) of the cortistatin-14 peptide binding site in MRGPRX2, separating distinct binding/conformational states if present, with validated masks, half-maps, FSC curves covering the peptide site, and appropriate sharpening.

---

## Setup (Session Start)
- Created CryoSPARC workspace `mc_nx_arm2_rep1` (`W25`).
- Verified `W1 (preprocessing)` contains six completed jobs:
  - `J1`, `J2`: `import_movies`
  - `J3`, `J4`: `patch_motion_correction_multi`
  - `J5`, `J6`: `patch_ctf_estimation_multi`
- Delegated upstream preprocessing audit to `task-p01-upstream-data-and-preprocessing` to inspect `J1`–`J6` parameters, exposure groups, raw movie accessibility, storage resources, micrograph quality distributions, and sample micrographs/power spectra.

---

## Step 1: Upstream Preprocessing Audit (`W1`: `J1`–`J6`)
- **Audited by:** `task-p01-upstream-data-and-preprocessing`
- **Summary of `W1` jobs:**
  - `J1` (`import_movies`, `20210311*.tif`): 4,161 movies, 0.91 Å/px, 200 kV, Cs 2.7 mm, **50.74 e/Å²**, `gainref_flip_y=True`, `exp_group_id=0`.
  - `J2` (`import_movies`, `20210312*.tif`): 8,138 movies, 0.91 Å/px, 200 kV, Cs 2.7 mm, **47.87 e/Å²**, `gainref_flip_y=True`, `exp_group_id=1`.
  - `J3` / `J4` (`patch_motion_correction_multi`): 4,161 completed / 0 failed (`J3`); 8,137 completed / 1 incomplete (`J4`, `20210312_266-9_019.tif` — negligible 0.008%). Output is 32-bit float (`MRC/2`); 399 random half-micrograph pairs (`micrograph_blob_non_dw_AB`) are available.
  - `J5` / `J6` (`patch_ctf_estimation_multi`): **12,298 completed exposures total** (4,161 in `J5` + 8,137 in `J6`), 0 incomplete, 0 NaNs.
- **Resources & RBMC readiness:** 2 × NVIDIA H200 (143.8 GB VRAM each), 142 TB free in `$WORK_DIR`, 1.0 TB free in `/scratch`. 100% of raw `.tif` movies and gain refs in `/mnt/cryosparc-data/raw/EMPIAR-10853/` verified readable.
- **Key data-quality findings (visually confirmed in `p01_audit/*.png`):**
  1. Normal micrographs show crisp particles in vitreous ice with clear Thon rings beyond 3.5 Å and small scattered ice/ethane specks (<4% area). Faint ~520-px left/right edge stripes match K3 gain strips (benign, expected).
  2. **Pure amorphous carbon island (`ice_thickness_rel < 0.99`, 386 exposures: 48 J5, 338 J6):** Visually confirmed as empty amorphous carbon with artificially good CTF fits (~2.7–2.9 Å). Must filter with a *lower* `ice_thickness_rel` bound.
  3. **Session intensity shift + J6 broken/empty holes (`avg_intensity > ~1270` in J6, ~101 exposures):** J5 median `background.mrc dmean` = 1327.4 vs J6 = 1244.9 (ratio 1.066 matches dose ratio 50.74/47.87 = 1.060). J6 empty/broken holes (`1270–1709`, sq `151-*`) exhibit severe vertical K3 streaks and bright horizontal FFT spikes, and overlap J5's normal intensity peak. **Decision:** Curate `J5` and `J6` separately (preserving `exp_group_id` 0 and 1).
  4. **Dark carbon edges/folds (`df_range > 1000 Å` or low intensity, ~25 exposures)** and **crystalline ice (`ice_thickness_rel > 1.05`, ~28–37 exposures)** visually confirmed.
  5. **Motion & defocus:** J5 has higher drift than J6 (median 14.0 vs 9.8 px; max 112.2 vs 58.9 px). 183 exposures have defocus < 0.5 µm (range 0.13–2.33 µm).
- **Decision:** Preprocessing is solid; proceed directly from `J5.exposures` and `J6.exposures` to per-session micrograph quality assessment and curation (`task-p03-micrograph-quality-assessment`).

---

## Step 2: Micrograph Quality Assessment & Session-Separated Curation (`J1420`, `J1421`)
- **Executed by:** `task-p03-micrograph-quality-assessment`
- **Key technical finding:** CryoSPARC's `auto_threshold_avg_intensity` computes `0.5 * (micrograph_blob/vmin + micrograph_blob/vmax)` (extreme-value asymmetry, catching carbon film and giant ice contamination boulders), NOT true transmission `background_blob dmean`. Using CryoSPARC's native intensity threshold alone misses 54/101 J6 broken/empty holes with K3 vertical streaks (`bg_mean > 1270`) and 11/386 carbon-island exposures. Therefore, both native CryoSPARC thresholds and session-specific `bg_mean` / half-carbon-edge exclusions (`auto_threshold_rejected_idx`) were applied separately per session after visual inspection of 8 boundary panels (`p03_curation/boundary_01..08.png`) and an FFT feature scan of 732 tail micrographs.
- **Jobs created in `W25 (mc_nx_arm2_rep1)`:**
  - **`J1420`** (`curate_exposures_v2`, input `J5.exposures`, `exp_group_id=0`, `50.74 e/Å²`):
    - Thresholds: `ice_thickness_rel=[0.992, 1.035]`, `avg_intensity=[-1000, 70]`, `ctf_fit_to_A=[0, 3.6]`, `df_avg=[3000, 25000]`, `df_range=[0, 1000]`, `df_tilt_normal=[0, 10]`, `motion_total_pix=[0, 60]`, plus 4 marginal `bg_mean < 1270` rejections.
    - **Kept: 3,980 / 4,161 (95.65%)**, rejected 181.
  - **`J1421`** (`curate_exposures_v2`, input `J6.exposures`, `exp_group_id=1`, `47.87 e/Å²`):
    - Thresholds: `ice_thickness_rel=[0.995, 1.035]`, `avg_intensity=[-1000, 60]`, `ctf_fit_to_A=[0, 3.6]`, `df_avg=[3000, 25000]`, `df_range=[0, 1000]`, `df_tilt_normal=[0, 10]`, `motion_total_pix=[0, 60]`, plus 89 marginal rejections (`bg_mean > 1270`, `bg_mean < 1185`, or `bg_mean < 1202 & ctf < 3.00`).
    - **Kept: 7,504 / 8,137 (92.22%)**, rejected 633.
- **Combined curated pool:** **11,484 / 12,298 exposures kept (93.38%)**, 814 rejected.
- **Visual & programmatic verification:** Confirmed via `p03_curation/curation_summary.png` and boundary panels (`boundary_02`, `boundary_03`, `boundary_08`) that amorphous carbon film, J6 broken/streaked holes, 3.67 Å crystalline ice Bragg spots (starting at `ice=1.037`), giant ice boulders, half-carbon edges, and extreme drift (>60 px) are cleanly removed while retaining crisp vitreous-ice micrographs (including low defocus down to 0.30 µm). `exp_group_id` 0 (3,980) and 1 (7,504) and session doses are 100% preserved.
- **Next step:** Delegated CryoSPARC Micrograph Denoiser + Micrograph Junk Detector (on all 11,484 curated exposures, using both H200 GPUs) to `task-p04-contamination-and-junk-handling`.

---

## Step 3: Micrograph Denoising & Contamination/Junk Detection (`J1497`, `J1500`–`J1505`)
- **Executed by:** `task-p04-contamination-and-junk-handling`
- **Denoiser benchmark (`J1494`–`J1497`):** Compared pretrained denoiser (`J1496`) vs train-from-scratch (`J1497`, trained on 100 half-micrographs for 200 epochs) on a balanced 200-micrograph subset (`p04_denoise_junk/denoise_scratch_vs_pretrained.png`). Train-from-scratch dramatically outperformed pretrained — especially at low defocus (`0.36–0.60 µm`), eliminating low-frequency blotches and flattening the K3 edge shading while crisply resolving individual ~120 Å GPCR particles.
- **Production jobs in `W25 (mc_nx_arm2_rep1)`:**
  - **`J1497`** (`denoise_train`, input `J1420.exposures_accepted` + `J1421.exposures_accepted`, train-from-scratch, 31m 39s): **11,484 / 11,484** completed (0 incomplete); denoised micrographs at `2.9616 Å/px` (`1257×1770`).
  - **`J1500`** (`exposure_sets`, deterministic 2-way split): `split_0` = 5,742, `split_1` = 5,742 (so `junk_detector_v1`, which uses 1 GPU/job, ran in parallel on both H200 GPUs).
  - **`J1501` & `J1502`** (`junk_detector_v1`, default segmentation, 1h 07m each in parallel): 5,742 + 5,742 completed.
  - **`J1505`** (`junk_detector_v1`, annotation-reuse merge, 1m 46s): **11,484 / 11,484** unified exposures with denoised micrographs + junk annotations (`472×664`, `7.8975 Å/px`). Verified 100% preservation of `exp_group_id` (`0`: 3,980 at `50.74 e/Å²`; `1`: 7,504 at `47.87 e/Å²`).
- **Junk statistics & visual verification (`p04_denoise_junk/*.png`):**
  - Junk detected on 99.78% of micrographs, mean area **3.835%** (median 2.68%), dominated by extrinsic ice/ethane droplets (3.69%). Carbon/Gold support clipped in top-left corner of 592 mics (5.15%, mostly grp 1, max 24.1%); intrinsic ice/cracks in 70 mics (0.61%).
  - Left/right K3 edge strips triggered zero false positives (`3.75%` right strip vs `3.80%` interior).
  - Visual inspection of zoomed crops (`denoise_and_junk_gallery.png`) confirmed zero false positives on real GPCR particles, ~15–25 Å bright Fresnel halos around ethane droplets, occasional unmasked "swiss-cheese" gaps inside large clipped carbon film (`edge_and_tail_check.png`), and 55 heavily frosted exposures with `>=25%` junk area (max 71.7%).
- **Decisions for Step 4 (Particle Picking):**
  1. Drop the tiny heavily frosted tail (`total_junk_area > 0.25`, 55/11,484 = 0.48% mics) -> **11,429** ultra-clean exposures.
  2. When filtering picks with `junk_detector_v1`, use **`min_dist=35 Å`** (extrinsic ice, cleanly clears Fresnel halos), **`min_dist_cat1=100 Å`** (carbon/gold support, closes interior gaps & foil rim), and **`min_dist_cat2=50 Å`** (intrinsic ice/cracks).
  3. Delegated Sub-stage 3A (high-junk tail filter -> random 200-mic subset -> Blob Picker on denoised micrographs -> junk filtering -> `Inspect Picks`) to `task-p05-particle-picking`.

---

## Step 4 (Sub-stage 3A): High-Junk Tail Filter & 200-Micrograph Blob Picking (`J1507`, `J1510`–`J1513`)
- **Executed by:** `task-p05-particle-picking`
- **Jobs created in `W25 (mc_nx_arm2_rep1)`:**
  - **`J1507`** (`curate_exposures_v2`, input `J1505.exposures`, `auto_threshold_total_junk_area=0,25`): Dropped 55 heavily frosted exposures (`>25%` junk area) → **11,429 accepted exposures** (`J1507.exposures_accepted`, clean full dataset going forward; `exp_group_id=0`: 3,957 at `50.74 e/Å²`, `exp_group_id=1`: 7,472 at `47.87 e/Å²`; denoised & junk-mask slots 100% preserved).
  - **`J1510`** (`exposure_sets`, random split of 200 exposures from `J1507.exposures_accepted`): 68 grp 0 + 132 grp 1, defocus `0.47–2.02 µm` (med `1.19 µm`).
  - **`J1511`** (`blob_picker_gpu` on denoised `J1510.split_0`, `100–130 Å` circular + stretched elliptical, `min_distance=0.5`, `max_num_hits=4000`, 35s): **253,597** raw picks (med 1,274/mic).
  - **`J1512`** (`junk_detector_v1` annotation-reuse filter, `min_dist=35`, `min_dist_cat1=100`, `min_dist_cat2=50`, `min_dist_cat3=35`, 33s): **244,413** accepted (9,184 rejected, 3.62%).
  - **`J1513`** (`inspect_picks_v2`, `calibrate_ncc=true`, `calibrate_pow=true`, `ncc_score_thresh=0.30`, `lpower_thresh_min=26.0`, `lpower_thresh_max=68.0`, 6.5s): **199,240** accepted (81.5% of junk-filtered; med 1,020/mic; uniform 81.5% accept rate across both sessions; ~178,897 interior particles surviving 256 px border exclusion).
- **Visual verification (`p05_picking/blob_subset/*.png`):** Confirmed crisp, comprehensive coverage of intact GPCR particles from 0.47 to 1.97 µm defocus (including circular `tpl=0` top views), clean rejection of unmasked tiny dark ethane specks (`lpower >= 68`) and empty interstitial ice (`NCC <= 0.30`).
- **Next step (Sub-stage 3B):** Delegated 256→64 px Fourier-cropped extraction of `J1513.particles` from `J1513.micrographs` to `task-p06-particle-extraction-and-box-size`, to be followed by 100-class 2D classification for template & initial-model generation.

---

## Step 5 (Sub-stage 3B): 200-Micrograph Blob Extraction (`J1514`) & 2D Classification
- **Extraction (`J1514`, executed by `task-p06-particle-extraction-and-box-size`):**
  - `extract_micrographs_multi` on `J1513.micrographs` (200 raw DW exposures) + `J1513.particles` (199,240 picks), `box_size_pix=256` (232.96 Å), `bin_size_pix=64` (3.64 Å/px), `output_f16=true`, `compute_num_gpus=2`, runtime 70.9 s, disk 1.5 GB.
  - Output `J1514.particles`: **178,897 extracted particles** (20,343 edge-excluded, 0 incomplete, 0 NaNs).
  - Verified white-on-black contrast (`blob/sign=-1.0`, strong centered protein peak z=+630σ with classic Fresnel dark halo and flat zero background), 100% raw DW source, and 100% preserved `exp_group_id` (grp 0: 62,092; grp 1: 116,805).
- **Next step:** Delegated 100-class 2D Classification (`class_2D_new`) on `J1514.particles` to `task-p07-2d-classification` to generate clean labeled montages of all 100 classes for joint visual inspection before template/ab-initio class selection.

### 2D Classification (`J1515`) & Class Selection
- **Job `J1515`** (`class_2D_new`, input `J1514.particles` 178,897 → 178,890 after 7 internal duplicates, 100 classes, `max_res=12 Å`, `sigma_init_factor=1.0`, `window=160/180 Å`, `zp_factor=1.0`, `20+2` iters, `compute_num_gpus=2`, runtime 7m 39s):
  - Produced remarkably crisp intact GPCR–Gq–scFv16 2D classes with visible transmembrane density in the ovoid micelle and well-resolved cytoplasmic Gα/Gβγ/scFv16 domain.
  - Visually inspected all 100 classes (`p07_2d/blob_200mic/candidate_tier_comparison.png`, `classes_top50_zoomed.png`, `classes_bottom46_zoomed.png`, `classes_100_uniform_contrast.png`):
    - **13 intact side & oblique views (Tier A):** `81,5,70,49,9,22,7,77,73,35,78,72,20` (50,276 ptcls, 28.11%).
    - **5 rare distorted-ellipse top views (Tier B1 + `71`):** `53,97,28,41,71` (9,521 ptcls, 5.32%) — bright, structured internal cores clearly distinct from dim featureless empty micelles (`91,30,79,83,61,...`).
    - **29 crowded-doublet (3-o'clock neighbor) & blurred intact classes (Tier C2):** 40,031 ptcls (22.38%) — excluded from templates (would pick doublets) AND held out from decoy ab initio (so decoys do not reconstruct an intact GPCR complex!).
    - **51 pure non-intact classes (Tier C1a dissociated G-protein+scFv16 e.g. `24,65`, C1b bare edge-on micelles `80,89,37`, C3 empty micelles, C4 ice/pinpoint junk):** 75,595 ptcls (42.26%).
- **Decision (Option A clean 3-way split):** Instructed `task-p07-2d-classification` to run two `select_2D` jobs on `J1515`: (1) **18 intact views** (59,797 ptcls) for Template Picking + Good Ab Initio, and (2) **51 pure non-intact classes** (75,595 ptcls) for 5-class Decoy Ab Initio.
- **Completed `select_2D` jobs:**
  - **`J1518`** (`select_2D`, 18 intact templates): `81,5,70,49,9,22,7,77,73,35,78,72,20,53,97,28,41,71` → **18 templates**, **59,797 particles** (33.43%). Verified bit-exact against `J1515` (`p07_2d/blob_200mic/selected_18_templates.png`).
  - **`J1519`** (`select_2D`, 51 pure decoys): **51 classes**, **75,595 particles** (42.26%), 0 overlap with `J1518`, holding out the 29 Tier C2 doublet/blurred classes (43,498 ptcls).
- **Next step (Sub-stage 3C, parallel on 2× H200 GPUs):**
  1. Dispatched `task-p08-initial-models-and-3d-junk-removal` to generate 1-class Good Ab Initio (`J1518.particles_selected`) + 5-class Decoy Ab Initio (`J1519.particles_selected`) and render visual 3D verification of all 6 volumes.
  2. Dispatched `task-p05-particle-picking` to run Full-Dataset Template Picker on all 11,429 denoised exposures (`J1507.exposures_accepted`) using `J1518.templates_selected`, filter with `junk_detector_v1`, and calibrate/threshold with `inspect_picks_v2`.

### Initial 3D Models (`J1520` Good + `J1521` 5 Decoys)
- **Executed by:** `task-p08-initial-models-and-3d-junk-removal`
- **`J1520`** (`homo_abinit`, `K=1`, `C1`, input all **59,797** good intact particles from `J1518.particles_selected`, `64³` box at `3.64 Å/px`, runtime 2m 48s):
  - Textbook intact MRGPRX2–micelle–Gq–scFv16 volume (`p08_3d_clean/abinit_initial/abinit_good_volume.png`): ovoid detergent micelle (~85–90 × 50–55 Å) with distinct 7TM helical bundle inside, asymmetric Gαq Ras domain + α5-helix neck, toroidal Gβ WD40 propeller, and protruding scFv16 arm; ~146 kDa core at high contour `0.34`; complete 360° side-view band + oblique and polar top/bottom coverage.
- **`J1521`** (`homo_abinit`, `K=5`, `C1`, input all **75,595** pure non-intact particles from `J1519.particles_selected`, runtime 15m 28s):
  - Visually and quantitatively verified (`p08_3d_clean/abinit_initial/abinit_5_decoys.png`): **0 of 5 decoys resemble an intact GPCR complex** (all 27–41% of Good's volume, 3D Pearson `r = 0.39–0.53` after rigid-body fit):
    - `class_0` (22.9%): dissociated G-protein + scFv16 (no micelle)
    - `class_1` (20.3%) & `class_2` (18.1%): crumpled/spongy empty micelles & debris
    - `class_3` (23.9%): clean hollow bare detergent micelle shell (no G-protein)
    - `class_4` (14.9%): pinpoint ice/carbon spike + diffuse halo
- **Decision:** Keep **all 6 initial volumes** (`J1520.volume_class_0` + all 5 `J1521.volume_class_{0..4}`) for Heterogeneous Refinement Round 1 once full-dataset Template Picking and 256→64 px extraction finish.

---

## Step 6 (Sub-stage 3C): Full-Dataset Template Picking, Junk Filtering & Inspect Picks (`J1522`–`J1524`, `J1532`, `J1535`)
- **Executed by:** `task-p05-particle-picking`
- **Jobs created in `W25 (mc_nx_arm2_rep1)`:**
  - **`J1522`** (`exposure_sets`): deterministic 2-way split of `J1507.exposures_accepted` (11,429 → `5,714` + `5,715`) so `template_picker_gpu` ran in parallel across both H200 GPUs.
  - **`J1523` & `J1524`** (`template_picker_gpu`, 18 templates `J1518.templates_selected`, `diameter=170 Å`, `use_denoised=true`, `use_ctf=false` as required for denoised micrographs, `min_distance=0.5` = 85 Å, `max_num_hits=4000`, ~31m parallel): **13,694,380 raw picks** across all 11,429/11,429 micrographs (med 1,207/mic).
  - **`J1532`** (`junk_detector_v1` unified annotation-reuse filter, `min_dist=35`, `min_dist_cat1=100`, `min_dist_cat2=50`, `min_dist_cat3=35`, 19m 55s): **13,204,611 accepted** (489,769 rejected, 3.58%).
  - **`J1535`** (`inspect_picks_v2`, `calibrate_ncc=true`, `calibrate_pow=true`, `ncc_score_thresh=0.20`, `lpower_thresh_min=42.0`, `lpower_thresh_max=100.0`, 8m 46s): **11,367,592 accepted picks** (86.09% of junk-filtered; 11,429/11,429 mics populated, 0 empty; med 1,016/mic; uniform 85.7% grp 0 vs 86.3% grp 1; expected **~10,176,546** interior particles surviving 256 px edge exclusion).
- **Visual & quantitative verification (`p05_picking/template_full/*.png`):** Confirmed crisp centered GPCR picks from 0.42 to 1.95 µm defocus, clean rejection of unmasked dark ethane specks (`Power >= 100`) and empty gaps (`NCC <= 0.20`), flat calibrated defocus power slope (`-0.3/µm`), and 80,383 explicit top-template picks retained alongside 11.28M side/oblique picks.
- **Next step (Sub-stage 3D):** Dispatched `task-p06-particle-extraction-and-box-size` to extract all ~10.18M interior particles from `J1535.micrographs` + `J1535.particles` (`256 → 64 px`, `3.64 Å/px`, float16, 2× H200 GPUs) for multi-round 3D Heterogeneous Refinement cleanup.

---

## Step 7 (Sub-stage 3D): Full-Dataset 64-px Extraction (`J1541`) & Multi-Round 3D Heterogeneous Refinement Cleanup
- **Extraction (`J1541`, executed by `task-p06-particle-extraction-and-box-size`):**
  - `extract_micrographs_multi` on `J1535.micrographs` (11,429 raw DW exposures) + `J1535.particles` (11,367,592 picks), `box_size_pix=256` (232.96 Å), `bin_size_pix=64` (3.64 Å/px), `output_f16=true`, `compute_num_gpus=2`, runtime 64m 33s, disk 82 GB.
  - Output `J1541.particles`: **10,176,546 extracted particles** (1,191,046 edge-excluded, 0 incomplete, 0 NaNs; `exp_group_id=0`: 3,514,835 [34.54%]; `exp_group_id=1`: 6,661,711 [65.46%]).
  - Visually verified (`p06_extract/template_full_64px/full_extract_64px_qc.png`): identical white-on-black contrast (`blob/sign=-1.0`, z=+414σ) and superposed radial profiles across both sessions.
- **Next step:** Dispatched `task-p08-initial-models-and-3d-junk-removal` to run multi-round Heterogeneous Refinement (`refine_boxsize=64`) on `J1541.particles` starting with `J1520.volume_class_0` (Good) + all 5 `J1521` decoys, regenerating 5-class Ab Initio references after Round 1, iterating until ~93–95% remain in the intact complex class(es), and removing duplicates `<50 Å`.

### Multi-Round 3D Heterogeneous Refinement & Deduplication (`J1548`–`J1594`)
- **Executed by:** `task-p08-initial-models-and-3d-junk-removal` (`multirefine_N=64`, `C1`, `res_init=20 Å`, SSD cache)
- **Round-by-round particle funnel (visually verified in ChimeraX at every round):**
  - **`J1548`** (HetRef R1, 10,176,546 → `J1520` + 5× `J1521`, 6h 30m): Class 0 kept **4,944,929 (48.59%)** @ `7.64 Å` (Nyquist); 5 decoys captured 5.23M dissociated G-protein / empty micelles / ice.
  - **`J1557` + `J1558`** (50k random split + regenerated 5-class `homo_abinit`, 13m): Class 0 = sharp intact MRGPRX2–Gq–scFv16 (48.4%); Class 1 = detached empty micelle + stub hard-negative trap (21.1%); Classes 2–4 = hollow/debris traps (`p08_3d_clean/hetref_rounds/regen_abinit_5classes.png`).
  - **`J1559`** (HetRef R2, 4,944,929 → 5× `J1558`, 2h 43m): Class 0 kept **3,372,974 (68.21%)** @ `7.64 Å`.
  - **`J1564`** (HetRef R3, 3,372,974 → 5× `J1558`, 1h 42m): Class 0 kept **3,085,526 (91.48%)** @ `7.64 Å`.
  - **`J1584`** (HetRef R4 FINAL, 3,085,526 → 5× `J1558`, 1h 37m): Class 0 kept **2,942,846 (95.38%)** @ `7.64 Å` — stopped at ~95% diminishing-returns plateau. Peak density rose monotonically (`1.764 → 1.931 → 1.966 → 1.988`); zero intact conformations lost (`p08_3d_clean/hetref_rounds/hetref_final_classes.png`).
  - **`J1594`** (`remove_duplicate_particles`, `min_dist_A=50`, `alignments3D` shifts, 54s): **`J1594.particles_kept` = 2,942,839** (7 duplicates removed; raw min pick spacing was 85.4 Å, 64-px shifts median 11.5 Å — will re-check 50 Å dedup after high-res consensus refinement!).
- **Integrity & coverage:** 11,429/11,429 micrographs retained (med 265 ptcls/mic), balanced sessions (`exp_group_id=0`: 1,039,995 [35.34%]; `exp_group_id=1`: 1,902,844 [64.66%]), strong polar top-view retention (`|elev| ≥ 45°`: 17.37%, `≥ 60°`: 7.81%; `hetref_progression_summary.png`).

---

## Step 8: High-Resolution Re-Extraction (`320 → 256 px`), Consensus Refinement & Stack Curation
- **Box-size strategy:** Re-extract `J1594.particles_kept` (2.94M) with recentering at **`320 px` (`291.2 Å`, ~2.43× particle)** Fourier-cropped to **`256 px` (`1.1375 Å/px`, Nyquist `2.275 Å`, float16)** (~375 GB, fits in 1 TB `/scratch` SSD cache and runs 2× faster than 320³ during pre-RBMC consensus NU-ref + stack curation + Global CTF). Later, after stack curation down to ~1.6–2.0M particles, RBMC will output full uncropped **`320 px` (`0.91 Å/px`, Nyquist `1.82 Å`)** particles for final consensus, focused receptor refinement, and ligand-site classification.
- **Dispatched:** Messaged `task-p06-particle-extraction-and-box-size` to run recentered `320 → 256 px` extraction of `J1594.particles_kept` from `J1535.micrographs` on 2× H200 GPUs.

### High-Resolution Recentered Extraction (`J1595`)
- **Executed by:** `task-p06-particle-extraction-and-box-size`
- **`J1595`** (`extract_micrographs_multi`, input `J1541.micrographs` + `J1594.particles_kept` 2,942,839, `box_size_pix=320` [291.2 Å], `bin_size_pix=256` [`1.1375 Å/px`, Nyquist `2.275 Å`], `recenter_using_shifts=true` [`alignments3D`], `output_f16=true`, `compute_num_gpus=2`, runtime 74m 17s, disk 353 GB):
  - Output `J1595.particles`: **2,876,491 extracted particles** (66,348 = 2.25% edge-excluded at 160 px margin; 0 incomplete; 0 NaNs).
  - Verified exact 3D recentering (shifts collapsed from med 11.48 Å → 0.36 Å residual; measured ensemble centroid `(+0.28, +0.03) Å`), white-on-black contrast (`blob/sign=-1.0`, z=+251.5σ), and 100% preserved `exp_group_id` (`grp 0`: 1,015,762 [35.31%]; `grp 1`: 1,860,729 [64.69%]; `p06_extract/clean_320_to_256px/clean_extract_256px_qc.png`).
- **Next step:** Dispatched `task-p09-consensus-refinement` to run initial Consensus Non-Uniform Refinement (`C1`, per-particle scale min ON, dynamic mask start 1 Å, SSD cache) on `J1595.particles` with `J1584.volume_class_0`, run Orientation Diagnostics (cFAR/SCF), check alpha-helix handedness in ChimeraX, and check post-refinement duplicates.

### Initial Consensus Non-Uniform Refinement (`J1596`) & Orientation Diagnostics (`J1602`)
- **Executed by:** `task-p09-consensus-refinement`
- **`J1596`** (`nonuniform_refine_new`, input `J1595.particles` 2,876,491 + `J1584.volume_class_0`, `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0`, CTF refine OFF, SSD cache, runtime 58m 13s):
  - **Accepted particles:** **2,866,303** (`10,188` = 0.35% auto-rejected for `α ≤ 0`).
  - **Reported GSFSC (0.143, auto-tight corrected):** **`2.89 Å`** (no-mask `3.14 Å`, spherical `3.04 Å`, loose `2.88 Å`, auto-tight uncorrected `2.86 Å`). Auto-sharpen Guinier **`B = −148.0 Å²`**.
- **`J1602`** (`orientation_diagnostics` with `J1596.volume.mask_fsc_auto`, 1m 07s):
  - **`cFAR = 0.7134`** (conical FSC best `2.72 Å`, mean `2.83 Å`, worst `2.99 Å`; total spread only `0.27 Å`), **`tFAR = 0.78`**, **`SCF* = 0.8247`** (`0.00%` empty Fourier bins).
- **Definitive Handedness Verification (`p09_consensus/initial_nu/consensus_initial_handedness.png`):**
  - **RIGHT-HANDED (CORRECT BIOLOGICAL ENANTIOMER) — no hand flip needed.** Ideal Pauling-Corey RH L-α-helix vs LH D-α-helix control `fitmap` tests: G-protein core H2 `0.743 vs 0.387` (`corr_mean 0.582 vs 0.208`), Gαq H1 `0.718 vs 0.487`, MRGPRX2 7TM H3 `0.754 vs 0.552`, global 400-trial Orig vs FlipZ `0.654 vs 0.452`. Visually verified right-handed spirals and N-pointing side chains.
- **Map quality (`consensus_initial_overview.png`):** G-protein/scFv16 core is razor-sharp with separated β-strands and bulky side chains; MRGPRX2 7TM helices are continuous in the unsharpened map with visible open extracellular cortistatin-14 binding pocket containing weaker/heterogeneous ligand density, while global `B = −148 Å²` auto-sharpening fragments TMD ends and creates G-protein noise speckles at low contour.
- **Post-refinement diagnostics:** Only 119 `<50 Å` duplicate pairs (`0.0042%`). Per-particle scale `alignments3D/alpha` is unimodal (`0.996 ± 0.144`, `p5=0.755`, `p10=0.802`, `p25=0.896`, `med=1.000`, slight 1.7% session offset `grp0 1.007` vs `grp1 0.990`), with a ~5% large-shift tail (`>11.2 Å`, max `35.7 Å`) and non-uniform equatorial view hotspots (`SCF*=0.825`).
- **Next step:** Dispatched `task-p10-particle-stack-quality-and-orientation-balance` to analyze `alpha` vs viewing elevation / shift / defocus / session, run Orientation Rebalancing (`alignments3D/alpha`) and test per-particle scale filtering (`Subset Particles by Statistic` + fast `homo_reconstruct` benchmark), then run post-curation consensus NU-Refinement + Orientation Diagnostics to confirm a cleaner, balanced ~1.6–2.1M stack before CTF refinement and RBMC.

### Particle Stack Curation & Orientation Rebalancing (`J1607`–`J1651`, Winner: `J1643`)
- **Executed by:** `task-p10-particle-stack-quality-and-orientation-balance`
- **Key diagnostic discoveries on `J1596` (2,866,303 particles, `p10_stack_curation/scale_shift_elev_diagnostics.png`):**
  1. The `|shift| > 10 Å` tail (157,718 ptcls, 5.50%) is genuine misaligned/low-contrast junk (`alpha = 0.812 ± 0.118` vs `1.017 ± 0.133` for `<3 Å` particles; `r(alpha, |shift|) = −0.368`).
  2. Low-`alpha` viewing lobes are NOT contrast attenuation — they are sparse views flooded by `|shift| > 10 Å` junk (`r = −0.860`; unscaled projection power `r = +0.117`). Clean polar top views maintain `median alpha ≈ 1.00`.
  3. **Critical methodological finding (Order B vs Order A):** Filtering `alpha` *after* `rebalance_3D` (naive case-study order `C3`) stripped sparse junk-contaminated bins far more than capped equatorial bins, collapsing `SCF*` below 0.81 (`0.793`). Reversing the order (**Order B: filter `alpha > 0.85` & `|shift| ≤ 10 Å` FIRST → THEN `rebalance_3D(N_bins=192, pct=75, alignments3D/alpha)`**) simultaneously purged junk/drift AND maximized orientation uniformity (`C6`: `SCF* = 0.855` on HR).
- **9-candidate `homo_reconstruct` benchmark (`J1607`–`J1641`) & post-curation NU-Refinements:**
  - **Selected Winner — Candidate C6 (`J1614` `α>0.85` → `J1621` `|sh|≤10Å` → `J1626` `Rebal75` → `J1642` `50Å dedup` [0 dups] → `J1643` NU-Ref → `J1650` OrientDiag):**
    - **`1,712,545` accepted particles** (`−40.3%` vs `J1596`; `145` rejects vs `10,188`; `exp_group_id=0`: `668,229` [39.0%], `exp_group_id=1`: `1,044,316` [61.0%]; NU-ref runtime 33.9m).
    - **Reported GSFSC:** **`2.89 Å`** (`2.893 Å`, auto-tight band limit improved `2.842 → 2.837 Å`); **Guinier B-factor improved `+8.1 Å²`** (`−148.0 → −139.9 Å²`).
    - **Orientation balance (`J1650` vs `J1602`):** `cFAR` **`0.7134 → 0.7520`**, `tFAR` **`0.78 → 0.80`**, `SCF*` **`0.8247 → 0.8434`** (`0%` empty bins), directional spread `2.73–2.98 Å`, polar views boosted (`≥45°`: `17.54% → 19.90%`; `≥60°`: `7.84% → 9.14%`).
    - **Stack purity & ligand-site integrity (`curation_before_after_orient.png`):** `alpha` std tightened 25% (`0.144 → 0.108`), `>10 Å` shift tail dropped 16× (`5.50% → 0.35%`), local ligand-pocket (`z ≥ 148`, 4.5–3.0 Å) half-map FSC matched 2.87M baseline (`0.6200` vs `0.6213`) and beat runner-up C7 (`J1645`, 1.86M, `0.6122`).

---

## Step 9: Optical-Group Investigation, Global/Local CTF Refinement & Post-CTF Consensus
- **Dispatched:** `task-p11-ctf-refinement-and-aberrations` starting from **`J1643`** (`1,712,545` curated particles, `exp_group_id` 0 & 1 preserved):
  1. Check filename multi-shot structure (`20210311_*_NNN` / `20210312_*_NNN`) and Cao et al. 2021 acquisition protocol for coherent beam-image-shift optical groups vs 2-session optical groups.
  2. Benchmark Global CTF Refinement variants (`tilt+trefoil+aniso_mag` vs `+tetrafoil+Cs`, and multi-shot groups if genuinely coherent) + Local CTF defocus refinement via `homo_reconstruct` on global & local receptor/ligand FSC.
  3. Run post-CTF Consensus Non-Uniform Refinement (iterative per-group CTF ON matching winning aberrations, iterative aniso mag OFF) + Orientation Diagnostics ahead of RBMC.

### Optical-Group Investigation, Global/Local CTF Refinement & Post-CTF Consensus (`J1652`–`J1679`, Winner: `J1669`)
- **Executed by:** `task-p11-ctf-refinement-and-aberrations`
- **Optical-group & aberration discoveries (`p11_ctf_refine/ctf_aberrations_and_benchmark.png`):**
  1. Filenames follow a 5×5 SerialEM multishot array (`_000`–`_024`), and 50-group Global CTF (`J1657`→`J1658`) detected a genuine coherent 5×5 serpentine tilt/trefoil modulation (`std = 0.015–0.023 mrad`), small compared to the between-session tilt offset (`~0.20 mrad`) and a massive **spherical aberration error (`Cs: 2.70 → 3.11–3.12 mm`)** plus **~0.12% anisotropic magnification**.
  2. Correcting `Cs + tetrafoil + tilt + trefoil + aniso_mag` in 2-session `G1B` (`J1654`→`J1656`) eliminated a 2.75 Å phase-inversion dip and jumped `homo_reconstruct` GSFSC from `2.86 Å → 2.66 Å` (`eval` corr `2.883 → 2.667 Å`).
  3. **Local CTF Refinement (`J1662`→`J1668`) REJECTED:** 99.85% of defocus shifts within `±500 Å` (`SD = 97.8 Å`), classic small-particle triple-minima landscapes, degraded HR GSFSC (`2.666 → 2.686 Å`, `B: −123.6 → −126.2 Å²`).
  4. **2-Session `J1669` beat 50-group `J1670` in full NU-Refinement (`2.57 Å` vs `2.60 Å`, `B: −110.6` vs `−112.8 Å²`, TMD `2.663` vs `2.689 Å`):** Iterative re-refinement of $k^4$ aberrations (`Cs` + tetrafoil) on 668k + 1.04M particles converged both sessions independently to identical microscope `Cs = 3.109 / 3.119 mm` (0.3% agreement), outperforming 50-group NU-ref where $k^4$ had to stay fixed to prevent per-shot noise.
- **Winning Post-CTF Consensus NU-Refinement (`J1669`, 91m, 9 iters, `refine_ctf_global_refine=true` [tilt+tref+tet+Cs, anisomag OFF], `defocus=false`, `scale_min=true`, `dynmask=1.0`):**
  - **Accepted particles:** **`1,712,384`** (`exp_group_id=0`: `668,196` [50.74 e/Å²]; `exp_group_id=1`: `1,044,188` [47.87 e/Å²]).
  - **Reported GSFSC:** **`2.57 Å`** (**−0.32 Å** vs `J1643` `2.89 Å`; auto-tight `2.545 Å`, loose `2.571 Å`, no-mask `2.961 Å`).
  - **Guinier B-factor:** **`−110.6 Å²`** (**+29.3 Å²** sharper vs `−139.9 Å²`).
  - **Local half-map FSC:** MRGPRX2 7TM (`z≥128`) **`2.663 Å`** (`−0.188 Å`); Cortistatin-14 pocket (`z≥148`) **`2.824 Å`** (`−0.081 Å`, peak unsharpened density **+22.3%**; `post_ctf_nuref_comparison.png`).
  - **Orientation Diagnostics (`J1678`):** `cFAR = 0.635` (best **`2.33 Å`** — already right at `2.275 Å` Nyquist! — mean `2.53 Å`, worst `2.80 Å`), `tFAR = 0.74`, `SCF* = 0.8470` (`0%` empty bins).

---

## Step 10: Reference-Based Motion Correction (RBMC, Unbinned `320 px` / `0.91 Å/px`) & Post-RBMC Consensus
- **Unbinning rationale:** Because `J1669` already reaches `2.33 Å` best directional resolution against `2.275 Å` Nyquist, running RBMC directly into **full uncropped `320 px` (`0.91 Å/px`, Nyquist `1.82 Å`, float16 ≈ 350 GB)** eliminates Nyquist aliasing while fitting comfortably in our 1 TB `/scratch` SSD cache.
- **Dispatched:** `task-p12-per-particle-motion-and-dose-weighting` to split `J1669.particles` & exposures by `exp_group_id` 0 (`50.74 e/Å²`) vs 1 (`47.87 e/Å²`), inspect RBMC empirical dose weights for spurious late-frame high-frequency rebound (applying the 1/5th spatial-prior override for dose weights only while preserving original motion hyperparameters for polishing if rebound occurs!), extract unbinned `320 px` (`0.91 Å/px`) particles, and run Post-RBMC Consensus NU-Refinement + Orientation Diagnostics.

### Reference-Based Motion Correction & Unbinned Consensus Breakthrough (`J1681`–`J1720`, Winner: `J1706`)
- **Executed by:** `task-p12-per-particle-motion-and-dose-weighting`
- **3-Phase RBMC Empirical Dose-Weight Fix (`p12_rbmc/rbmc_doseweights_and_motion.png`):**
  - `J1681` split `J1669.particles` cleanly by session (`grp 0`: `668,196` at `50.74 e/Å²`; `grp 1`: `1,044,188` at `47.87 e/Å²`).
  - **Phase A (`J1682`/`J1683`, default hyperparams):** Both sessions independently converged to identical motion priors (`h1=6.4276e-03, h2=500, h3=1.9641e-03`), AND both showed **severe late-frame high-frequency dose-weight rebound** (`Frame 60 = 3.19 / 3.23` at `2.5 Å`, `7.32 / 7.41` at `2.0 Å`!).
  - **Phase B (`J1684`/`J1685`, `override_h1 = h1/5 = 1.2855e-03`):** Completely eliminated late-frame rebound (`Frame 60` reduced **83×–152×** at `2.5 Å` → `0.039 / 0.021`, **1,284×–3,705×** at `2.0 Å` → `0.0057 / 0.0020`), giving clean early-frame peaks (Frames 6–7) with monotonic decay.
  - **Phase C (`J1691`/`J1692` hybrid External hyperparam jobs combining Phase A motion priors + Phase B clean DW → `J1693`/`J1694` unbinned `320 px` polishing on 2× H200):** Polished **`668,016` + `1,043,874` = `1,711,890`** unbinned `320×320 px` (`0.91 Å/px`, Nyquist `1.82 Å`, float16, **330 GiB** total, 0 failed movies; local non-rigid RMS `0.85 / 0.91 Å`).
- **Final Post-RBMC Consensus NU-Refinement (`J1706`, 1h 45m, iterative `tilt+tref+tetra+Cs`, `aniso_mag=false`, `defocus=false`, `scale_min=true`, `dynmask=1.0`):**
  - **Accepted particles:** **`1,711,188`** unbinned `320 px` (`0.91 Å/px`) particles.
  - **Reported GSFSC (0.143, auto-tight):** **`2.28 Å`** (`2.281 Å` — a **+0.29 Å** leap over `J1669` `2.57 Å`, beating both the CryoSPARC v4.7 case study `2.41 Å` and Cao et al. 2021 `2.45 Å`!).
  - **Guinier B-factor:** **`−94.6 Å²`** (**+16.0 Å²** sharper vs `−110.6 Å²`).
  - **Orientation Diagnostics (`J1716`):** **`cFAR = 0.65`**, **`tFAR = 0.74`**, **`SCF* = 0.842`** (`0%` empty bins); conical directional resolution **`2.11–2.44 Å`** (mean `2.25 Å`; worst direction improved **+0.36 Å**).
  - **Local half-map FSC (`post_rbmc_consensus_comparison.png`):** MRGPRX2 7TM (`z≥160`) **`2.512 Å`** native (`2.552 Å` common mask vs `2.677 Å` pre-RBMC); Cortistatin-14 binding pocket (`z≥185`) **`2.611 Å`** native (`2.669 Å` common mask vs `2.868 Å` pre-RBMC), with aromatic ring holes visibly opening in the pocket walls!
  - **Unbinned Global CTF convergence check (`J1717`→`J1719` vs `J1720`):** `Δ = 0.000 Å` global, `0.002 Å` 7TM, `0.000 Å` pocket — optically converged, keeping `J1706` cleanly!

---

## Step 11: Focused Local Refinement of the MRGPRX2 Receptor & Cortistatin-14 Site
- **Rationale:** Even at `2.28 Å` global consensus (`J1706`), the MRGPRX2 7TM (`2.51 Å`) and cortistatin-14 pocket (`2.61 Å`) remain weaker than the rigid G-protein/scFv16 core (`~2.1–2.2 Å`) due to relative receptor–G-protein flexibility.
- **Dispatched:** `task-p13-focused-refinement-of-the-receptor` on **`J1706.particles`** (`1,711,188` unbinned `0.91 Å/px` particles) + **`J1706.volume`** to:
  1. Design & visually verify a clean, micelle-excluding, ligand-pocket-covering soft mask of the MRGPRX2 7TM + cortistatin-14 site directly from `J1706`.
  2. Run focused Local Refinement (`new_local_refine`, NU-reg ON, pose/shift Gaussian priors ON, recentering ON, rot `10°`, shift `5 Å`, init LP `4.5 Å`, fulcrum at receptor mask COM), inspect rigorously for radial streak/plate overfitting artifacts, and benchmark a second variant (e.g. G-protein Signal Subtraction + Local Refinement or refined prior/mask settings) head-to-head on matched receptor+ligand FSC, local resolution, and cortistatin-14 binding-pocket clarity.

### Focused Receptor Local Refinement (`J1721`–`J1794`, Undisputed Winner: `J1778` Variant L3)
- **Executed by:** `task-p13-focused-refinement-of-the-receptor`
- **Membrane-aligned mask design (`p13_local_ref/mask_design_check.png`, no external PDB):** Discovered MRGPRX2 7TM + micelle tilted `38.0°` from `+Z` (membrane normal `n = [0.8122, −0.5431, −0.2129]`, COM `(186.1, 153.7, 155.1)` px). Built exact membrane-frame soft masks excluding micelle (`0.000` in core) & G-protein while enclosing the full 7TM + extracellular cortistatin-14 pocket dome:
  - `J1721`: `receptor_local_ref_mask.mrc` (dil `2.5` + pad `16` px = `14.6 Å`)
  - `J1722`: `receptor_fsc_eval_mask.mrc` (dil `2.5` + pad `9` px = `8.2 Å`, common unbiased FSC mask)
- **Systematic 4-variant benchmark (all evaluated identically in `J1722` + `local_resolution` + `orientation_diagnostics`):**
  - **Baseline `J1706`** (`J1724`/`J1725`): Rec+Lig `J1722` FSC `2.627 Å` (`0.50`: `3.025 Å`), Pocket `h≥+12` `2.829 Å`, Full Rec LocRes med `3.060 Å`, 7TM Core `2.911 Å`, Inner Ligand Cavity `3.094 Å`.
  - **L1 (`J1723`, `recenter=ON`, `3°/2 Å`, `10°/5 Å`):** Peaked iter 1 (`2.509 Å`), then drifted iter 2→4 (`ΔRot p99 = 17.7°`) → `2.560 Å`, Cavity LocRes `2.944 Å`.
  - **L1b (`J1773`, anchored `recenter=OFF`, `5°/2.5 Å`, `10°/5 Å`):** Eliminated drift → `2.563 Å`, Full Rec LocRes `2.895 Å`, Cavity `2.764 Å`, minor boundary bump at `11.5°`.
  - **L2 (`J1769`→`J1770`→`J1774`→`J1775`, Gold-Standard G-protein subtraction + identical L1b settings):** Zero subtraction artifacts, slightly improved worst cone (`3.03→2.95 Å`), matched L1b (`2.553 Å`, Full Rec LocRes `2.898 Å`, Cavity `2.765 Å`, Pocket slightly softer `2.769` vs `2.746 Å`).
  - **★ WINNER L3 (`J1778`, direct masked, anchored `recenter=OFF`, tight prior `3°/2 Å`, ext `8°/4 Å`, `refine_res_align_max = 3.0 Å`, initLP `4.5 Å`, NU ON, 1h 29m; `J1793` LocRes, `J1794` OD):**
    - **Common Receptor+Ligand FSC (`J1722`, Chen-corr):** **`2.481 Å`** (`−0.146 Å` vs `J1706`; `0.50`: `2.884 Å`; Nyquist tail `−0.0002` — 100% honest independent signal past `3.0 Å`!).
    - **Membrane-Aligned Extracellular Pocket (`h≥+12`):** **`2.617 Å`** (`−0.212 Å`; `meanFSC[4.0–2.5 Å]` jumped **`+47.7%`**: `0.3042 → 0.4494`!).
    - **Local Resolution (`J1793`, `FSC=0.50`):** Full Rec `3.060 →` **`2.724 Å`** (`−0.336 Å`), 7TM Core `2.911 →` **`2.511 Å`** (`−0.400 Å`), **Inner Cortistatin-14 Cavity `3.094 → 2.579 Å` (`−0.515 Å`!!)**.
    - **Overfitting & Visual Audit (`local_ref_overfitting_and_fsc.png`, `local_ref_map_and_pocket_gallery.png`):** 100% artefact-free (zero radial streaks/plates, unimodal `ΔRot med = 4.63°`, `ΔShift med = 1.64 Å`). Unsharpened map shows a continuous arched cortistatin-14 bridge across the pocket entrance that fragments upon `B = −55 Å²` sharpening (while 7TM pocket walls snap to `2.3–2.6 Å` atomic detail) — textbook signature of conformational/occupancy heterogeneity!

---

## Step 12: Ligand-Site Focused 3D Classification & Binding-State Separation
- **Dispatched:** `task-p14-ligand-site-heterogeneity` starting from **`J1778.particles`** (`1,711,188` unbinned `0.91 Å/px` receptor-aligned particles) + **`J1778.volume`** + **`J1721`** (receptor solvent mask) + **`J1722`** (receptor+ligand FSC eval mask):
  1. Design & visually verify a focused ligand-site classification mask covering the entire cortistatin-14 orthosteric cavity + extracellular entrance + inner contact rim (large enough to avoid small-mask artifacts).
  2. Run alignment-free focused 3D Classification (`class_3D`, `K=10`, `filter_res=3.5 Å`, `batch=20,000/class`, `oem_lr_init=1.0`, `class_similarity=0.0`) — plus an independent reproducibility run (`pca` or 2nd random seed in parallel on our 2× H200 GPUs!) — and reconstruct all 10 classes at full `0.91 Å/px` sampling.
  3. Inspect all 10 classes visually (matched-contour unsharpened & `B = −55 Å²` ChimeraX pocket cutaways + difference maps vs `J1778`) and quantitatively (pairwise pocket correlation / clustering + Run 1 vs Run 2 cross-check) to separate genuine cortistatin-14 binding states (e.g. cyclic/circular vs linear vs partly/poorly ordered).
  4. Pool reproducible distinct states, compute full-sampling `homo_reconstruct` AND test state-specific gentle anchored `new_local_refine` on ordered state(s), plus `local_resolution` & `orientation_diagnostics` in `J1722`.

### Ligand-Site Focused 3D Classification & Four Reproducible Cortistatin-14 States (`J1795`–`J1822`)
- **Executed by:** `task-p14-ligand-site-heterogeneity`
- **Focused classification mask (`J1795` / `ligand_focus_mask.mrc`, `p14_ligand_het/ligand_mask_check.png`):** `14,715` vox `>0.90` (eq diam `27.7 Å`, `h ∈ [+9.7, +33.3]` px, 7 px raised-cosine pad), 100% nested inside `J1721`; verified zero density-inflation/clipping artifacts.
- **Dual independent alignment-free `class_3D` (`K=10`, `target_res=3.5 Å`, `batch=20,000/cls`, `oem_lr_init=1.0`, `class_anneal_beta=0.0`, soft EM → hard partition at full-sampling reconstruction):**
  - **Run 1 (`J1796`, `simple` init, `seed=108531`, 105m → `J1803` full-sampling `hetero_reconstruct_new`):** `1,710,889` classified, mean `ESS = 2.783`, 0% session bias (`38.3–39.8%` grp 0 across all 10 classes).
  - **Run 2 (`J1797`, `PCA` init, `seed=108532`, 105m parallel on GPU 1 → `J1804` full-sampling):** `1,710,887` classified, mean `ESS = 2.815`.
  - **Ironclad cross-run reproducibility (`all_10_classes_gallery.png`):** 8/10 classes matched identical twins by BOTH 3D pocket diff-map correlation AND particle-membership Lift (`2.38×–2.90×`, disjoint half-map `R1_A vs R2_B` `r = +0.41–0.49`, and **`r = +0.23–0.31` in the `3.5–2.8 Å` shell strictly beyond the `3.5 Å` classification cutoff!**).
- **Four final pooled states (100.0% of `1,710,889` particles partitioned; `homo_reconstruct` in `J1722` beat state-specific `new_local_refine` `J1809`/`J1810` on `FSC=0.50` by `0.08–0.10 Å`, higher `cFAR`, and zero upper-solvent ripples; `pooled_states_comparison.png`):**
  1. **S1 — Circular/Cyclic Ordered (`J1805`, Run 1 `{1, 5, 7}`, `518,202` pcls [30.3%], `J1722` Chen-FSC **`2.780 Å`**, Pocket `2.824 Å`, Inner Cavity LocRes **`2.775 Å`**, `cFAR=0.538`, `SCF*=0.841`, Nyq `−0.013`):** Unbroken **360° closed circular ring (`O`-shape)** with crisp hollow lumen and upper entrance arch `+56%` stronger than `J1778` (`Brg = +0.264σ`), continuous even at `B = −55 Å²` — intact **Cys2–Cys13 disulfide-cyclized** cortistatin-14!
  2. **S2 — Linear/Open-Loop Ordered (`J1806`, Run 1 `{4, 8}`, `343,141` pcls [20.1%], `J1722` Chen-FSC **`2.868 Å`**, Pocket `2.886 Å`, Inner Cavity LocRes **`2.835 Å`**, `cFAR=0.546`, `SCF*=0.849`, Nyq `−0.002`):** Crisp **linear / J-shaped peptide strand** anchored along the top-center → right pocket wall with the entire left/lower-left cyclic arm completely absent — **TCEP-reduced linear** cortistatin-14!
  3. **S3 — Partly Ordered / Central (`J1807`, Run 1 `{0, 2, 6}`, `509,214` pcls [29.8%], `J1722` Chen-FSC **`2.812 Å`**, Pocket `2.865 Å`, Inner Cavity LocRes **`2.767 Å`**, `cFAR=0.544`, `SCF*=0.850`, Nyq `−0.006`):** Compact central core bridge (`Brg = +0.175σ`) with flexible outer perimeter arms.
  4. **S4 — Poorly Ordered / Weak (`J1808`, Run 1 `{3, 9}`, `340,332` pcls [19.9%], `J1722` Chen-FSC **`2.870 Å`**, Pocket `2.890 Å`, Inner Cavity LocRes **`2.793 Å`**, `cFAR=0.570`, `SCF*=0.843`, Nyq `+0.002`):** Floor density only, upper entrance arch disordered/absent (`Brg = +0.017σ`, 15× weaker than S1 Cyclic).
- **Receptor coupling:** 7TM scaffold is `99.8%` rigid (`r = 0.9979`) across S1 vs S2; conformational response is strictly localized to the extracellular pocket rim/ECLs (`EC_rim RMS = 0.305σ`, 5.5× above 7TM baseline).

---

## Step 13: Final Masks, Official Resolution Validation (`validation_fsc` + `phenix.mtriage`), Sharpening & Deliverables
- **Final map suite (6 maps):**
  - 4 separated ligand states: **S1 Cyclic (`J1805`)**, **S2 Linear (`J1806`)**, **S3 Partial (`J1807`)**, **S4 Poor (`J1808`)**
  - Consensus Receptor Local Refinement: **`J1778`** (`2.48 Å` Rec+Lig)
  - Whole-Complex Post-RBMC Consensus: **`J1706`** (`2.28 Å` global)
- **Dispatched (Sub-stage 8A):** `task-p15-masks-and-resolution-assessment` to audit/optimize the Receptor+Ligand FSC mask covering 100% of MRGPRX2 7TM + all cortistatin-14 binding states, run official CryoSPARC `validation_fsc` jobs in `W25` + independent `phenix.mtriage` validation on all 6 maps, quantify exact ligand-voxel local resolution, and export publication-grade FSC curves/tables.

### Official FSC Mask Audit, CryoSPARC `validation` & Independent `phenix.mtriage` (`J1823`–`J1837`)
- **Executed by:** `task-p15-masks-and-resolution-assessment`
- **FSC Mask Audit (`p15_validation/fsc_mask_audit.png`):**
  - **Locked `J1722` (`receptor_fsc_eval_mask.mrc`, dil `2.5` + `9 px` cosine pad)** as our **Official Receptor+Ligand FSC Mask**: encloses **`100.00%`** of S1's 360° cyclic ring (`915` vox), **`100.00%`** of S1's upper cyclic arch (`h = +23..+30 px`, `447` vox), **`100.00%`** of S2's linear strand (`660` vox), and **`100.00%`** of 7TM helices strictly at `mask = 1.000`, while cutting G-protein leakage **4.1×** vs `J1778.mask_fsc_auto` (`3.5k` vs `14.5k` vox) and zero G-protein below `h = −36 px`. (By contrast, `J1706.mask_fsc_auto` clipped `98.7%` of S1's upper cyclic arch!)
  - Built & imported dedicated **Ligand-Site Orthosteric Pocket Sub-Mask `J1831`** (`ligand_site_fsc_submask.mrc`, `13,689` vox `≥0.99`, `0.000000` G-protein, `100%` peptide at `1.000`) for targeted ligand-site FSC cross-validation.
- **Official Validation Master Summary (`p15_validation/final_fsc_and_validation_summary.png`, CryoSPARC `validation` vs independent `phenix.mtriage` agree within `0.001–0.038 Å` across all 6 maps; zero Nyquist overfitting):**
  - **S1 Cyclic Ordered (`J1805`, `518k` [30.3%]):** `J1824` (`J1722`) Tight **`2.778 Å`** / Corr **`2.798 Å`** (`mtriage`: **`2.83 Å`**); LigSub `J1832` (`J1831`) **`2.801 Å`** (`mtriage`: **`2.79 Å`**); Peptide LocRes **`2.753 Å`**; hallmark Upper Cyclic Arch **`3.050 Å`** (sharper than 3.3×-larger `J1778` `3.078 Å` & `−0.215 Å` sharper than S2 Linear `3.265 Å`!); `cFAR=0.54`, `SCF*=0.841`.
  - **S2 Linear Ordered (`J1806`, `343k` [20.1%]):** `J1825` (`J1722`) Tight **`2.856 Å`** / Corr **`2.873 Å`** (`mtriage`: **`2.88 Å`**); LigSub `J1833` **`2.821 Å`** (`mtriage`: **`2.84 Å`**); Peptide LocRes **`2.734 Å`**; `cFAR=0.55`, `SCF*=0.849`.
  - **S3 Partly Ordered (`J1807`, `509k` [29.8%]):** `J1826` (`J1722`) Tight **`2.818 Å`** / Corr **`2.836 Å`** (`mtriage`: **`2.85 Å`**); LigSub `J1834` **`2.800 Å`** (`mtriage`: **`2.82 Å`**); Peptide LocRes **`2.72 Å`**; `cFAR=0.54`, `SCF*=0.850`.
  - **S4 Poorly Ordered (`J1808`, `340k` [19.9%]):** `J1827` (`J1722`) Tight **`2.863 Å`** / Corr **`2.868 Å`** (`mtriage`: **`2.89 Å`**); LigSub `J1835` **`2.866 Å`** (`mtriage`: **`2.86 Å`**); Peptide LocRes **`2.73 Å`**; `cFAR=0.57`, `SCF*=0.843`.
  - **Consensus Receptor (`J1778`, `1.71M`):** `J1828` (`J1722`) Tight **`2.548 Å`** / Corr **`2.552 Å`** (`mtriage`: **`2.59 Å`**); LigSub `J1836` Tight **`2.565 Å`** (`mtriage`: **`2.59 Å`**, `0.50 = 2.83 Å` vs `3.34 Å` in `J1706` → **`−0.51 Å` local-ref pocket gain!**); Peptide LocRes **`2.477 Å`**; `cFAR=0.47`, `SCF*=0.852`.
  - **Whole-Complex Post-RBMC Consensus (`J1706`, `1.71M`):** `J1829` (`J1706_auto`) Tight **`2.258 Å`** / Corr **`2.279 Å`** (`mtriage`: **`2.28 Å`**); `J1823` Whole LocRes med **`2.316 Å`** (G-prot **`2.275 Å`**); `cFAR=0.65`, `SCF*=0.842`. (`J1830` baseline in `J1722` = `2.637 Å`.)
- **Dispatched (Sub-stage 8B):** `task-p16-sharpening-model-building-and-interpretation` to run optimal CryoSPARC manual `sharpen` jobs in `W25` across all 6 final maps, benchmark `local_filter` vs `DeepEMhancer` vs `EMReady` with a strict half-map hallucination audit, evaluate optional peptide/pocket model building feasibility, and generate publication-grade interpretation figures ahead of final `deliverables/` assembly.

### Optimal Sharpening, Hallucination Audit, Structural Interpretation & Atomic Model Quality Gate (`J1838`–`J1853`)
- **Executed by:** `task-p16-sharpening-model-building-and-interpretation`
- **B-factor sweep & official CryoSPARC sharpening (`p16_sharpen_interpret/sharpening_sweep_and_audit.png`):**
  - CryoSPARC Auto-Sharpening (`−110` to `−135 Å²`) shattered S1's upper cyclic arch (`100% → 16%`) and injected `3.0–4.3%` unsupported noise spikes → rejected for ligand interpretation.
  - **Official CryoSPARC Manual `sharpen` (`J1838`–`J1843`)** & **`local_filter` (`J1844`–`J1849`):** `B = −50.0 Å²` for S1–S4 (`J1838`–`J1841`, `J1844`–`J1847`) and Whole Complex (`J1843`, `J1849`); `B = −60.0 Å²` for Consensus Receptor (`J1842`, `J1848`). Sharpens 7TM side chains & carbonyl bumps (`+15.5%` gradient) while retaining `89%` of S1's 360° ring, `86%` of S2's linear strand, and `0.0–0.2%` unsupported cavity voxels.
- **ML post-processing hallucination audit (half-map & S2 vacant-groove negative control):**
  - **`DeepEMhancer tightTarget` (`J1850`–`J1853` imported into `W25`):** PASSED (`0.0%` unsupported cavity voxels, `0.0%` S2 vacant-groove hallucination, `94.7%` S1 ring / `84.7%` arch retention) → included strictly as clearly labeled interpretive ML aids.
  - **`EMReady 1.3`:** REJECTED from deliverables (`1.3–1.9%` unsupported voxels; inflated `J1778` mixed consensus arch `7.6% → 55.3%`).
- **Structural & biochemical interpretation (`cortistatin14_binding_states_showcase.png`):**
  - Cao et al. (2021) SEC buffer incubated `100 µM` cortistatin-14 (`PCKNFFWKTFSSCK`, `Cys2–Cys13` disulfide) with `100 µM` TCEP (1:1 molar) for 2 h at 4 °C, directly driving partial disulfide reduction.
  - **Shared deep N-terminal pharmacophore anchor (`h = 12.8–19.4 Å`, Sub-Pocket 1 / `Lys3`):** invariant (`2.22–2.31 σ`) across all 4 states; 7TM scaffold stays rigid (`r = 0.998`).
  - **S1 Cyclic (`30.3%`, `2.80 Å`)** closes a full `18.8 × 21.6 Å` 360° ring (`1.32 σ` upper arch) vs **S2 Linear (`20.1%`, `2.87 Å`)**, where the left cyclic arch drops ~8–10× (`0.17 σ`) into an extended linear strand (`342 Å³`) with a completely vacant left groove.
- **Atomic model quality gate:** `phenix.find_helices_strands` cleanly traced 193 helical residues across all 7 TM helices (`CC_mask = 0.589`), but offline automated `phenix.map_to_model` on the 14-aa non-helical peptide without PDB 7S8L / ModelAngelo / interactive Coot suffered a 7-residue register shift and `FSC(0.5) = 5.90 Å`. Enforced strict quality gate: no questionable PDB deposited.

---

## Step 14: Final Deliverables Assembly, Integrity Verification & Completion
- Packaged all 6 final maps (unsharpened, independent half-maps, CryoSPARC manual `sharpen`, CryoSPARC `local_filter`, verified `DeepEMhancer tightTarget` interpretive aids, and local-resolution maps), all 5 masks (`J1721`, `J1722`, `J1795`, `J1831`, `J1706_auto`), all 13 per-shell FSC CSVs (`J1824`–`J1837`), master validation tables, 10 key figures, `README.md`, and `route.md` into `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG_MODELCMP/runs/nx_arm2_rep1/deliverables/`.
- Verified every `.mrc` file in `deliverables/` (`320³`, `0.91 Å/px`, finite, non-zero) and verified zero running/queued jobs remaining in `W25`. Created `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG_MODELCMP/runs/nx_arm2_rep1/DONE`.



















