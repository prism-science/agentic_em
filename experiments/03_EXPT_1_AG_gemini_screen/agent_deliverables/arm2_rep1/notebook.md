# Cryo-EM Processing Notebook — EMPIAR-10853 (MRGPRX2–Cortistatin-14–Gq–scFv16)

- **Project**: CryoSPARC `P4`, workspace `ag_arm2_rep1` (`W20`)
- **Work directory**: `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm2_rep1`
- **Goal**: Produce the highest-quality interpretable map(s) of the cortistatin-14 binding site in MRGPRX2, separating any distinct peptide binding states.
- **Preprocessed inputs** (`W1 / preprocessing`):
  - `J1`, `J2`: `import_movies`
  - `J3`, `J4`: `patch_motion_correction_multi`
  - `J5`, `J6`: `patch_ctf_estimation_multi`

---

## Step 1: Upstream Verification & Micrograph Curation

### 1a. Upstream Audit (`J1`–`J6`, workspace `W1 / preprocessing`)
- **J1 / J3 / J5 (`20210311`, `exp_group_id=0`)**: 4,161 movies imported, 4,161 motion-corrected, 4,161 CTF-estimated. 60 frames, 4092 × 5760 px, `0.91 Å/px`, 200 kV, Cs 2.7 mm, total dose `50.74 e⁻/Å²`, gain `CountRef_20210311_109_000.mrc` (`flip_y=True`). 200 half-micrographs (`micrograph_blob_non_dw_AB`) available.
- **J2 / J4 / J6 (`20210312`, `exp_group_id=1`)**: 8,138 movies imported, 8,137 motion-corrected (1 incomplete: `20210312_266-9_019.tif`), 8,137 CTF-estimated. Same optical/detector parameters, total dose `47.87 e⁻/Å²`, gain `CountRef_20210312_96-1_000.mrc` (`flip_y=True`). 199 half-micrographs available.
- **Total input exposures**: 12,298. Raw movies and gain references confirmed 100% accessible under `/mnt/cryosparc-data/raw/EMPIAR-10853/` for downstream RBMC.
- **Visual inspection** (`diagnostics/p01/sample_mics.png`, `ctf_and_edges.png`): Crisp isotropic Thon rings past 3 Å, no fixed-pattern gain-flip artefacts, benign faint left/right edge stripes (~0.002–0.004 σ), dense GPCR particles with occasional dark ethane/ice contamination blobs.

### 1b. Micrograph Curation (`J758`, `curate_exposures_v2`, workspace `W20`)
- **Inputs**: `J5.exposures` (4,161) + `J6.exposures` (8,137) = 12,298 exposures.
- **Data-driven thresholds applied**:
  - `auto_threshold_ctf_fit_to_A = 0,3.5` (tight main peak median 3.19 Å; faded Thon rings > 3.5 Å).
  - `auto_threshold_ice_thickness_rel = 0.993,1.040`: Lower bound `>= 0.993` caught a distinct low-ice, low-intensity carbon/foil-edge population (~350 J6 + 48 J5) with misleadingly good 2.7–2.85 Å CTF fits; upper bound `<= 1.040` removed crystalline ice rings (~3.7 Å ring onset at 1.042).
  - `auto_threshold_df_range = 0,1000` (removed bubbly ice/frost/foil cracks; max `df_tilt_deg` dropped from 62.0° to 9.7°).
  - `auto_threshold_df_avg = 3000,30000` (removed ultra-low defocus 0.13–0.30 µm with poor contrast; kept clean high-defocus micrographs up to 2.33 µm).
  - Per-session intensity / stripe / CC exclusions via `auto_threshold_rejected_idx` (104 additional exclusions): `J5` baseline (`bg_dmean` median 1327.4) is ~6.6% higher than `J6` (`1244.9`), and `J6` had two acquisition bursts of vertical-stripe artefacts (`bg_dmean > 1278`, overlapping `J5` normal baseline). Excluded `J6 bg_dmean > 1278`, `J6 < 1150`, `J5 < 1220`, `stripe_ratio > 2.0`, and `ctf_cc_25_4 < 0.92`.
  - Retained high-motion `J5` micrographs (up to 112 px) after visual verification showed sharp isotropic Thon rings post-patch-motion correction.
- **Outcome**: **`J758.exposures_accepted` = 11,502 exposures (93.53% kept)** — `4,005` from `J5` (`exp_group_id=0`, 96.25%) and `7,497` from `J6` (`exp_group_id=1`, 92.13%). All 13 slots including `mscope_params/exp_group_id` and `movie_blob` verified intact.
- **Diagnostics**: `diagnostics/p03/exposure_stats.png`, `threshold_examples.png`, `threshold_examples_secondary.png`, `threshold_zoom.png`, `curation_summary.png`.
- **Next step**: Denoise all 11,502 curated micrographs (`Micrograph Denoiser`) and segment extrinsic ice/contamination/foil edges (`Micrograph Junk Detector`).

## Step 2: Micrograph Denoising & Contamination/Junk Detection

### 2a. Micrograph Denoiser (`J770`, `denoise_train`, workspace `W20`)
- **Input**: `J758.exposures_accepted` (11,502 curated exposures; 373 with half-micrographs `micrograph_blob_non_dw_AB`: 189 J5, 184 J6).
- **Parameters**: `train_from_scratch=true`, `num_train_mics=100` (80 train / 20 val), `train_num_epochs=200`, `psize_des=3.0` (actual `2.9616 Å/px`, `1257×1770`), `compute_num_cpus=16`, 1× H200 (29m 20s).
- **Result**: Clean L2 training/validation convergence (~643k → ~610k, no overfitting). Output `J770.exposures` (11,502 exposures with `micrograph_blob_denoised`, uniform contrast across 0.50–1.90 µm defocus).

### 2b. Micrograph Junk Detector (`J776` → `J778` + `J779` → `J791`, workspace `W20`)
- Split `J770.exposures` 2-way (`J776`: 5,751 + 5,751) to run `junk_detector_v1` in parallel across **both H200 GPUs** (`J778` GPU 0: 66m 18s; `J779` GPU 1: 65m 33s), then recombined (`J791.split_0`: 11,502 exposures, all 17 slots preserved including `micrograph_blob_denoised`, `annotation_blob`, `junk_stats`, `mscope_params/exp_group_id`, `movie_blob`).
- **Junk statistics (`J791.split_0`, N = 11,502)**:
  - Any junk present: **11,478 / 11,502 (99.79%)**, mean total junk area **3.96%** (median 2.70%, P95 11.24%).
  - Extrinsic ice/ethane (Cat 3): 99.75% of mics, **3.73%** area (J5: 4.66%, J6: 3.23%).
  - Carbon/gold foil (Cat 1): 5.49% of mics (almost all J6: 630/632), **0.22%** area.
  - Intrinsic/crystalline ice (Cat 2): 0.55% of mics, **0.013%** area.
- **Visual inspection** (`diagnostics/p04/`): Denoising strongly boosts ~100–120 Å GPCR particle visibility even at 0.50 µm defocus. Junk masks tightly capture ethane droplets, ice fractures, and foil rims with zero false positives on clean particles. Comparing 30 Å vs 60 Å rejection contours confirms `min_dist = 30 Å` (optionally wider `60 Å` on Cat 1 carbon/gold & `50 Å` on Cat 2 crystalline ice) sits cleanly outside droplet halos without sacrificing adjacent particles.
- **Decision**: Keep all 11,502 exposures in `J791.split_0` and proceed to Step 3 (200-micrograph blob picking → 2D templates → full-dataset template picking).

## Step 3: Particle Picking & 2D Template Generation

### 3a. 200-Micrograph Subset Blob Picking (`J793` → `J794` → `J795` → `J797`, workspace `W20`)
- **`J793`** (`exposure_sets`): Random 200-micrograph subset from `J791.split_0`.
- **`J794`** (`blob_picker_gpu`): Denoised micrographs (`use_denoised=true`), diameter `100–130 Å` → **194,866** raw picks (~974/mic).
- **`J795`** (`junk_detector_v1`): Rejected picks near precomputed junk (`min_dist=30 Å`, `min_dist_cat1=60 Å`, `min_dist_cat2=50 Å`) → **186,401** accepted (**8,465** rejected, 4.34%).
- **`J797`** (`inspect_picks_v2`): Data-driven thresholds on uncalibrated denoised scores (`calibrate_ncc=false`, `calibrate_pow=false`, `ncc_score_thresh=0.35`, `lpower_thresh_min=30.0`, `lpower_thresh_max=75.0`) verified across 0.6–1.9 µm defocus (`diagnostics/p05/blob_pick_stats.png`, `blob_pick_overlays.png`, `blob_pick_power_check.png`) → **151,827** accepted picks (~759/mic, flat ~78–83% retention across 0.3–2.2 µm defocus).

### 3b. Blob-Pick Extraction & 2D Template Selection (`J799` → `J800` → `J801`, workspace `W20`)
- **`J799`** (`extract_micrographs_multi`, 2× H200, 72 s): Extracted `J797.particles` from original dose-weighted `micrograph_blob` (`0.91 Å/px`), box `256 px` (~233 Å), Fourier-cropped to `64 px` (`3.64 Å/px`), float16 → **136,191** particles (10.3% edge discards; 200/200 mics).
- **`J800`** (`class_2D_new`, 2× H200, 6m 11s): 100 classes, max res `12 Å`, uncertainty factor `1`, circular mask `160/180 Å`, zero-pad `1`. Produced crisp GPCR–Gq–scFv16 class averages resolving internal TM helices, Gβ propeller, and scFv16 to 7.6 Å Nyquist.
- **`J801`** (`select_2D`): Selected **26** diverse intact-complex templates (`class_idx`: `0, 9, 14, 15, 17, 24, 26, 28, 38, 39, 44, 46, 59, 62, 63, 65, 69, 70, 71, 77, 78, 83, 84, 86, 91, 93`):
  - **11 side views** (34,856 ptcls), **7 oblique views** (11,054 ptcls), **8 rare top views** (10,991 ptcls) → **`J801.particles_selected` = 56,901 (41.8%)**.
  - **74 excluded classes** (dissociated G-protein/scFv16, empty micelles, crowded neighbor pairs, junk) → **`J801.particles_excluded` = 79,290 (58.2%)** — ideal decoy pool.
- **Diagnostics**: `diagnostics/p07/blob_2d_classes.png`, `blob_2d_selection.png`, `cs_j801_selected.png`.

### 3c. Full-Dataset Template Picking, Junk Rejection & Inspection (`J804`/`J805` → `J816`/`J817` → `J822`, workspace `W20`)
- **`J804` + `J805`** (`template_picker_gpu`, 2-way parallel on both H200 GPUs, ~44.5 min): 26 templates (`J801.templates_selected`) on all 11,502 denoised micrographs (`J778` + `J779`), `diameter=170 Å`, `use_denoised=true`, `use_ctf=false`, `min_distance=0.5` (85 Å) → **14,500,812** raw picks (~1,261/mic).
- **`J816` + `J817`** (`junk_detector_v1`, 2-way parallel, ~7.3 min): Reused precomputed `annotation_blob` (`min_dist=30 Å`, `cat1=60 Å`, `cat2=50 Å`) → **13,913,240** accepted (**587,572** rejected, 4.05%).
- **`J822`** (`inspect_picks_v2`, 4m 12s): Combined all 11,502 exposures and applied data-driven thresholds (`calibrate_ncc=false`, `calibrate_pow=false`, `ncc_score_thresh=0.25`, `lpower_thresh_min=45.0`, `lpower_thresh_max=110.0`) verified visually (`diagnostics/p05_template/`) → **11,140,019** picks across 11,502 micrographs (~968.5/mic, flat 76.4–82.9% retention across 0.3–2.2 µm defocus, inclusive on NCC to preserve rare top views).

## Step 4: Initial 3D Models, 3D Junk Removal & Full-Resolution Re-extraction

### 4a. Initial Good + Decoy 3D Models (`J802`, `J803`, workspace `W20`)
- **`J802`** (`homo_abinit`, K=1, C1, 2m 46s): All 56,901 selected particles (`J801.particles_selected`, 64 px, `3.64 Å/px`). Visually verified (`diagnostics/p08_init/good_abinit_views.png`) textbook intact MRGPRX2–Gq–scFv16 architecture (~128 Å diameter; ovoid micelle enclosing 7-TM bundle + Gα/Gβγ + scFv16).
- **`J803`** (`homo_abinit`, K=5, C1, 15m 31s): All 79,290 excluded particles (`J801.particles_excluded`). All 5 volumes (`volume_class_0`–`4`) visually verified (`decoy_abinit_views.png`) as genuine decoys (small fragments, spiky noise, empty micelles; zero intact GPCR complexes). All 5 approved as decoys for Round 1 Heterogeneous Refinement.

### 4b. Full-Dataset Fourier-Cropped Extraction (`J823`, `extract_micrographs_multi`, workspace `W20`)
- **Inputs**: `J822.micrographs` (11,502 exposures, original dose-weighted `micrograph_blob` at `0.91 Å/px`) + `J822.particles` (11,140,019 picks).
- **Parameters**: `box_size_pix=256` (~233 Å), `bin_size_pix=64` (`3.64 Å/px`), `output_f16=true`, `compute_num_gpus=2`, 66.0 min runtime, 81 GB disk.
- **Outcome**: **`J823.particles` = 10,032,820** particles across 11,502/11,502 micrographs (0 incomplete; 1,107,199 edge discards). Exposure groups verified intact: `exp_group_id=0`: 3,493,066 (34.82%); `exp_group_id=1`: 6,539,754 (65.18%).
### 4c. Iterative 3D Junk Removal via Heterogeneous Refinement (`J827` → `J865` → `J866` → `J887` → `J892`, workspace `W20`)
- All `hetero_refine` jobs ran with `multirefine_N=64` (matching 64 px Fourier crop), `multirefine_symmetry=C1`, `compute_use_ssd=true`.
- **Round 1 (`J827`, 6 classes, 6h 32m)**: `J823.particles` (10,032,820) vs `J802.vol_0` + `J803.vol_0..4` → Class 0 crisp intact MRGPRX2–Gq–scFv16: **4,980,930 (49.65%)**, `7.64 Å` Nyquist (`FSC@7.64Å=0.965`). Classes 1–5 confirmed pure junk/empty-micelle.
- **R1 Volume Regeneration (`J865`, `homo_abinit` K=5 on 50,000 random particles from `J827.particles_class_0`, 15m 28s)**: Class 2 = crisp intact complex (51.8%); Classes 0, 1, 3, 4 = empty micelles / noisy fragments / broken complex.
- **Round 2 (`J866`, 5 classes, 2h 46m)**: `J827.particles_class_0` (4,980,930) vs `J865.vol_2` (c0) + `J865.vol_0,1,3,4` (c1..4) → Class 0 intact complex: **3,428,770 (68.84%)**, `7.64 Å` (`FSC@7.64Å=0.964`). Classes 1–4 confirmed junk/streaked/dissociated.
- **Round 3 (`J887`, 5 classes, 1h 56m)**: `J866.particles_class_0` (3,428,770) vs `J866.vol_0..4` → Class 0 intact complex: **2,759,722 (80.49%)**, `7.64 Å` (`FSC@7.64Å=0.960`). Class 3 (8.65%) began acquiring faint GPCR-like helix smudges so was excluded from Round 4 decoys.
- **Round 4 (`J892`, 5 classes, 1h 26m)**: `J887.particles_class_0` (2,759,722) vs `J887.vol_0` + 4 clean sinks (`J887.vol_1,2`, `J803.vol_0`, `J865.vol_4`) → Class 0 converged to **2,667,761 (96.67%)**, `7.64 Å` (`FSC@7.64Å=0.958`), while all 4 decoys collapsed to <1% pure ~11 Å noise (`FSC@Nyq ≈ 0`). Stopped at diminishing returns.
- **Verification (`diagnostics/p08_clean/final_cleaned_summary.png`)**: Complete 3D orientation coverage across all azimuths and elevations (including polar/top views at `|elev| ≈ π/2`), high posterior precision across the sphere, and exposure groups intact (`exp_group_id=0`: 994,932 [37.29%]; `exp_group_id=1`: 1,672,829 [62.71%]).
- **Note**: `pod run` encountered a `kubectl` OIDC token expiration at ~14:53 UTC (`cs` unaffected); appending notebook entries locally to `notebook_pending.md` until `pod` access resumes.

### 4d. De-duplication & High-Resolution Re-extraction (`J896` → `J897`, workspace `W20`)
- **`J896`** (`remove_duplicate_particles`, 44 s): `J892.particles_class_0` (2,667,761), `min_dist_A=50.0`, `shift_key=alignments3D` → **2,667,757** kept (4 duplicates rejected, as template picker enforced 85 Å minimum separation).
- **`J897`** (`extract_micrographs_multi`, 2× H200 GPUs, 1h 14m): Re-extracted `J896.particles_kept` from original dose-weighted `J822.micrographs` (`0.91 Å/px`), `box_size_pix=320` (`291.2 Å`, ~2.43× particle diameter), `bin_size_pix=256` (`1.1375 Å/px`, Nyquist `2.275 Å`), `recenter_using_shifts=true`, `force_reextract_CTF=true`, `output_f16=true` → **2,607,812** extracted particles across 11,502/11,502 micrographs (59,945 edge discards, 0 incomplete).
- **Verified**: `blob/shape=(256,256)`, `psize=1.1375 Å/px`, residual shift mean `0.34 Å`, exposure groups preserved (`exp_group_id=0`: 971,789 [37.26%]; `exp_group_id=1`: 1,636,023 [62.74%]).

## Step 5: Consensus Refinement & Particle Stack Curation

### 5a. Baseline Consensus Non-Uniform Refinement & Orientation Diagnostics (`J898`, `J913`, workspace `W20`)
- **`J898`** (`nonuniform_refine_new`, 54m 11s): `J897.particles` (2,607,812) + `J892.volume_class_0`, C1, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0` (verified no solvent mask), `compute_use_ssd=true`.
  - **Kept**: **2,600,168** particles (`7,644` rejected for nonpositive per-particle scale).
  - **Resolution**: **2.88 Å** GSFSC tight (`2.90 Å` auto-tight corrected, `3.0 Å` spherical, `3.1 Å` unmasked), auto-sharpening B = `-144.3 Å²`.
  - **Visual assessment** (`diagnostics/p09/`): Crisp Gq/scFv16 and continuous 7-TM helices in unsharpened map; global B=-144.3 Å² sharpens Gq strongly while making MRGPRX2 TMD comparatively weaker/fragmented.
- **`J913`** (`orientation_diagnostics`, 65 s, using `J898.mask_fsc_auto`):
  - **cFAR = 0.74 (0.736)**, **tFAR = 0.78**, **SCF\* = 0.84 (0.839)**, **0.00% empty bins**.
  - Conical FSC: Best `2.69 Å`, Worst `3.03 Å`, Mean `2.84 Å`.
  - **Key finding (`J913_scale_vs_view.png`)**: Per-particle scale (`alignments3D/alpha`, median 1.000, std 0.142) correlates with viewing direction — the two antipodal under-populated top/bottom view patches have lower mean `alpha` (~0.85–0.90) vs preferred equatorial side views (~1.05–1.10). Therefore, we must rebalance orientations **first** (dropping lowest-`alpha` particles in crowded views) and inspect rare-view retention carefully when choosing the per-particle scale cutoff!

### 5b. Particle Stack Curation & Curated Consensus Verification (`J914` → `J915` → `J917` → `J932` → `J935` + `J937`, workspace `W20`)
- **`J914`** (`remove_duplicate_particles`, 50 Å, `shift_key=alignments3D`, 42 s): 2,600,108 kept (60 duplicates removed).
- **`J915`** (`rebalance_3D`, `pct=80`, `alignments3D/alpha`, 40 s): Trimmed 354,283 lowest-`alpha` particles strictly from the 39 most crowded bins → 2,245,825 kept (0 rare views touched; `J919`/`J920` eval: 2.877 Å, cFAR 0.735, SCF* 0.879).
- **2-GMM & Threshold Comparison** (`diagnostics/p10/alpha_vs_view_analysis.png`): Post-rebalance `alpha` revealed a 10.7% low-`alpha` shoulder (`μ=0.787, σ=0.073`) below the main peak (`μ=1.040, σ=0.121`). Testing `alpha >= 0.80` (`J916`/`J921`/`J929`: 2.06M, 2.878 Å, cFAR 0.742, SCF* 0.845), `alpha >= 0.85` (`J917`/`J922`/`J930`: 1.93M, 2.879 Å, cFAR 0.747, SCF* 0.813), and `alpha >= 0.90` (`J918`/`J923`/`J931`: 1.77M, 2.878 Å, cFAR 0.750, **SCF* 0.795 < 0.81** — over-cut rare views to 40%).
- **Optimal Route (`J917` `alpha >= 0.85` → `J932` light Rebalance 2)**: Removing the low-`alpha` shoulder at `0.85` then applying a 2nd `rebalance_3D` (`pct=80`, `alignments3D/alpha`, 24 s) trimmed 145,184 redundant crowded-view particles while leaving every rare view untouched (`J932`: **1,788,698** particles; `J933`/`J934`: 2.880 Å, cFAR 0.747, SCF* restored to **0.848**).
- **Curated Consensus NU-Refine (`J935`, 34m 32s) + Orientation Diagnostics (`J937`, 59 s)**:
  - **`J935.particles`**: **1,788,574** accepted (only 124 rejected for nonpositive scale — 62× fewer than `J898`!; clean unimodal `alpha` mean 1.002). Exposure groups intact: Group 0 = `714,853` (39.97%), Group 1 = `1,073,721` (60.03%).
  - **Resolution**: **2.88 Å** GSFSC tight / **2.90 Å** auto-tight corrected (`2.849 Å` uncorrected), B = `-138.0 Å²`.
  - **Orientation isotropy (`J937`)**: **cFAR = 0.761** (+0.025 over `J913`; directional cFSC `2.68–3.00 Å`), **SCF\* = 0.840**, **0.00% empty bins**.

## Step 6: CTF Refinement & Per-Particle Motion Correction (RBMC)

### 6a. Global & Local CTF Refinement + CTF-Refined Consensus NU-Refinement (`J939`–`J971`, workspace `W20`)
- **Baseline (`J947`, `homo_reconstruct` on `J935.particles` + `J935.mask_fsc_auto`)**: `2.874 Å` corr (`B = -134.6 Å²`).
- **Global CTF Variant A (`J939`, tilt+trefoil+anisomag) → `J942` eval**: `2.836 Å` corr (`B = -135.5 Å²`, +0.038 Å).
- **Global CTF Variant B (`J940`, +tetrafoil + Cs) → `J943` eval**: **`2.663 Å` corr** (`B = -124.8 Å²`, **+0.211 Å** over baseline, **+0.173 Å** over Var A). Massive concentric Cs ring SNR in both exposure groups (`2.70 → ~3.06/2.99 mm`), crisp diagonal ~0.11% anisotropic magnification, and session-specific beam tilt/trefoil all flattened to white residuals. **Kept Variant B (`J940`).**
- **Local CTF Test (`J946` on `J940.particles`) → `J948` eval**: Per-particle defocus landscapes showed classic small-particle side-lobe minima (`±1500 Å`) with tiny shifts (`<±300–500 Å`); degraded FSC=0.5 (`2.902 → 2.915 Å`), high-res tail (every shell `2.64–2.34 Å`), and B-factor (`-124.8 → -126.2 Å²`). **Dropped Local CTF.**
- **CTF-Refined Consensus NU-Refinement (`J949`, 1h 51m) + Orientation Diagnostics (`J971`, 57 s)**:
  - Input: `J940.particles` + `J935.volume`; `C1`, `refine_scale_min=true`, `dyn_mask_start=1.0 Å`, on-the-fly Global CTF ON (tilt+trefoil+tetrafoil+Cs; aniso mag frozen from `J940`), per-particle defocus OFF.
  - **Outcome**: **`J949.particles` = 1,788,357** accepted (Group 0: `714,807` [39.97%], Group 1: `1,073,550` [60.03%]); both independent groups converged to identical **`Cs = 3.139 / 3.143 mm`**.
  - **Resolution**: **`2.57 Å`** auto-tight corrected (**`2.53 Å`** uncorrected, **`2.56 Å`** tight res mask, **`2.93 Å`** unmasked), **`B = -109.6 Å²`** (+0.33 Å and +28.4 Å² B-factor jump over `J935`!).
  - **Orientation isotropy (`J971`)**: `cFAR = 0.648` (conical FSC **`2.33–2.75 Å`**, mean `2.52 ± 0.09 Å`), `tFAR = 0.75`, **`SCF* = 0.831`**, `0.0%` empty bins.
  - **Nyquist note**: Best directions (`2.33 Å`) are already at **97.6% of Nyquist (`2.275 Å`)** at `1.1375 Å/px` — unbinning during RBMC will remove Nyquist truncation!

### 6b. Reference-Based Motion Correction (RBMC) & Post-RBMC Consensus NU-Refinement (`J992`–`J1035`, workspace `W20`)
- **Session splitting (`J992`, `J993`)**: Split `J822.micrographs` (`4,005` Group 0 [`50.74 e⁻/Å²`] / `7,497` Group 1 [`47.87 e⁻/Å²`]) and `J949.particles` (`714,807` Group 0 / `1,073,550` Group 1) by `ctf/exp_group_id`.
- **Stage 1 Hyperparameter & Dose-Weight Estimation (`J994`, `J995`)**:
  - Session 0 (`J994`): `h1 = 6.4276e-03`, `h2 = 500`, `h3 = 1.9641e-03`.
  - Session 1 (`J995`): `h1 = 6.3103e-03`, `h2 = 500`, `h3 = 3.7268e-02`.
  - Both sessions exhibited the known EMPIAR-10853 60-frame pitfall: spurious high-frequency (`3.9–2.55 Å`) dose-weight resurgence in frames 52–59 (`diagnostics/p12/J994_s0_orig_empirical_dw.png`, `J995_s1_orig_empirical_dw.png`).
- **Stage 1b Empirical Dose-Weight Fix (`J1010`, `J1011`)**: Overrode `h1` to `0.2×` (`1.2855e-03` / `1.2621e-03`) while keeping `h2, h3` — completely eliminated late-frame high-frequency rebound; clean monotonic decay across all 60 frames (`J1010_s0_fixed_empirical_dw.png`, `J1011_s1_fixed_empirical_dw.png`).
- **Stage 2 Per-Particle Motion Correction & Unbinned `320 px` (`0.91 Å/px`) Extraction (`J1019`, `J1024`, `J1026`–`J1028`)**:
  - Applied each session's **original** motion hyperparameters (`J994`/`J995`) combined with its **fixed** empirical dose weights (`J1010`/`J1011`), `output_f16=true`, `320×320 px` (`0.91 Å/px`, Nyquist `1.82 Å`). Split Session 1 into 3 exact batches (`J1024`: 2,499 mics each, 2 GPUs/batch) to avoid pod 240 GiB RSS OOM seen in parallel full-session `J1012`/`J1013`.
  - Output: `714,559` (Session 0, `J1019`) + `1,073,166` (Session 1, `J1026`–`J1028`) = **`1,787,725`** unique particles (0 duplicates; 100% `320×320`, `0.91 Å/px`, `anisomag` preserved).
- **Post-RBMC Consensus NU-Refinement (`J1034`, 1h 45m) + Orientation Diagnostics (`J1035`, 1m 21s)**:
  - Inputs: `J1019+J1026-J1028` (`1,787,725`) + `J949.volume`; `C1`, `refine_scale_min=true`, `dyn_mask_start=1.0 Å`, on-the-fly Global CTF ON (tilt+trefoil+tetra+Cs; aniso mag frozen from `J940`), Local CTF OFF.
  - **Outcome**: **`J1034.particles` = 1,786,909** accepted (`714,248` Group 0 / `1,072,661` Group 1).
  - **Resolution**: **`2.27 Å`** auto-tight corrected (`2.28 Å` res mask, `2.6 Å` spherical, `2.8 Å` unmasked), **`B = -94.4 Å²`** (+0.30 Å and +15.2 Å² B-factor gain over `J949`!).
  - **Orientation isotropy (`J1035`)**: **`cFAR = 0.66`** (conical FSC: **best `2.15 Å`**, mean `2.26 Å`, worst **`2.39 Å`** — decisively breaking past the prior `2.275 Å` Nyquist ceiling!), `tFAR = 0.74`, **`SCF* = 0.834`**, `0.00%` empty bins.
  - **Visual inspection (`post_rbmc_map_views.png`)**: Atomic-detail Gq/scFv16; all 7 MRGPRX2 TM helices visible inside micelle, but TMD and extracellular cortistatin-14 binding pocket are weaker due to receptor–G-protein flexibility → ready for Step 7 Focused Local Refinement of MRGPRX2 TMD + Cortistatin-14.

## Step 7: Focused Local Refinement of MRGPRX2 Receptor TMD + Cortistatin-14 (`J1036`–`J1041`, workspace `W20`)
- **Mask Construction (`J1036` `import_volumes` → `J1037` `volume_tools`)**: Built directly from `J1034_008_volume_map.mrc` (`320³`, `0.91 Å/px`) excluding the outer detergent micelle and rigid G-protein/scFv16 core (`threshold=0.36`, `fill_holes=true`, `dilator=3 px` [`2.7 Å`], `pad=18 px` [`16.4 Å`]; fulcrum `(162.0, 150.3, 188.5) px`). Visually verified (`diagnostics/p13/receptor_mask_check.png`) 100% coverage of all 7 TM helices, ECLs, and the extracellular cortistatin-14 binding pocket.
- **Focused Local Refinement (`J1038`, `new_local_refine`, 2h 18m)**:
  - Inputs: `J1034.particles` (`1,786,909` unbinned `320 px` particles) + `J1034.volume` + `J1037.mask`.
  - Parameters: `C1`, `use_alignment_prior=true`, `sigma_prior_r=5.0°`, `sigma_prior_s=2.5 Å`, `init_r_extent=10.0°`, `init_s_extent=5.0 Å`, `reinitialize_rs/ss=true`, `refine_res_init=4.5 Å`, `refine_nu_enable=true`, `half_map_init=true`, `refine_mask=static`.
  - **Resolution**: **GSFSC = `2.61 Å`** (input mask) / **`2.64 Å`** (auto-tight corrected; `J1038.mask_fsc_auto` stays strictly on the receptor with zero G-protein bleed), **`B = -94.7 Å²`**.
  - **Overfitting Check**: Completely clean (`j1038_overfit_slices.png`, `local_refine_comparison.png`) — zero radial spikes, plates, or streaks at low contour; smooth convergence (`<1.2°` / `<0.25 px` in final iteration).
- **Local Resolution (`J1040`, 1m 36s) & Orientation Diagnostics (`J1041`, 1m 29s)**:
  - **7-TM core**: median **`2.17 Å`** (IQR **`2.11–2.28 Å`**).
  - **EC pocket rim**: median **`2.38 Å`** (IQR `2.23–2.69 Å`).
  - **Cortistatin-14 binding site (`Z=204–216`)**: median **`2.71 Å`** (IQR **`2.35–3.02 Å`**); unsharpened peak pocket density **>2× stronger** than consensus `J1034` (`0.119 → 0.240`).
  - **Isotropy (`J1041`)**: **`SCF* = 0.853`** (`0.00%` empty bins), `cFAR = 0.48` (`2.47–3.08 Å`, mean `2.65 Å`), `tFAR = 0.61`.
- **Pocket Observation & Next Step**: Unsharpened and gentle-sharpened (`B = -55 Å²`) `J1038` maps show continuous arched peptide density across the shallow extracellular pocket (`centroid (166.1, 144.4, 207.1) px`, `X=[145,188], Y=[128,160], Z=[203,217]`), while auto-sharpening (`B = -94.7 Å²`) fragments the upper solvent-exposed region — classic signature of mixed binding poses (e.g., cyclic vs linear cortistatin-14 / partial order) → proceeding to Step 8 Focused 3D Classification without alignment.

## Step 8: Ligand-Site Heterogeneity Analysis (`J1042`–`J1058`, workspace `W20`)
- **Focused Ligand Mask (`J1042` → `J1043`)**: Smooth tilted ellipsoid centered on the cortistatin-14 pocket + extracellular ceiling at `(165.5, 144.5, 209.5) px` (`threshold=0.5`, `pad=7 px` [`6.4 Å`]; `0.5` box `34.6×29.1×21.8 Å`), 100% inside `J1037` solvent mask, excluding detergent micelle and lower 7-TM core (`diagnostics/p14/ligand_focus_mask_check.png`).
- **Dual Independent Focused 3D Classifications (no alignment, parallel across 2× H200 GPUs)**:
  - **Run 1 (`J1044`, primary, 1h 45m)**: `J1038.particles` (`1,786,756`), `mask=J1038.mask`, `mask_focus=J1043.mask`, `K=10`, **3.5 Å**, `batch=20k/cls`, `lr_init=1.0`, `sim=0.0`, `seed=4242` → ESS mean `2.851` (median `2.616`), classes `170k–186k`.
  - **Run 2 (`J1045`, reproducibility + sensitivity, 1h 47m)**: Identical setup at **3.2 Å**, `seed=8888` → ESS mean `2.847` (median `2.613`).
  - Full-resolution (`320³`, `0.91 Å/px`) 10-class reconstructions: **`J1050`** (Run 1, 15m) and **`J1051`** (Run 2, 15m).
  - **Cross-run particle-level reproducibility (`cross_run_particle_overlap.png`)**: Across `1,786,743` shared particles between Run 1 (`3.5 Å`) and Run 2 (`3.2 Å`), hard-assignment enrichments reach **`1.82×–2.25×`** (>150σ above random `1.00×`), confirming genuine single-particle conformational states.
- **Four Reproducible Cortistatin-14 Binding States (`homo_reconstruct` at `320³`, `0.91 Å/px` with `J1038.mask`)**:
  1. **State 1 — Circular / Cyclic Ordered (`J1052`, Core `C3+C8`, `353,146` ptcls, 19.8%; also broad `J1053` `C3+C8+C7`, `531,852` ptcls, 29.8%)**: Unmistakable closed cyclic macrocycle arch bridging continuously across the upper extracellular pocket entrance (native disulfide-bonded cortistatin-14). `J1052`: CS GSFSC **`2.75 Å`** (`B = -90.5 Å²`), ligand-pocket `J1043` FSC **`2.76 Å`**.
  2. **State 2 — Linear / Extended Ordered (`J1054`, `C4+C5`, `364,247` ptcls, 20.4%)**: Continuous horizontal linear ribbon spanning straight across the middle of the pocket bowl without the elevated cyclic arch (TCEP-reduced linear cortistatin-14); highest isolated peptide volume. CS GSFSC **`2.70 Å`** (`B = -89.6 Å²`), ligand-pocket `J1043` FSC **`2.85 Å`**.
  3. **State 3 — Partly Ordered / Split-Anchor (`J1055`, `C0+C1+C6`, `537,868` ptcls, 30.1%)**: Strong lateral anchoring lobes separated by an open disordered central gap. CS GSFSC **`2.72 Å`** (`B = -91.2 Å²`), ligand-pocket `J1043` FSC **`2.70 Å`**.
  4. **State 4 — Poorly Ordered / Weak (`J1056`, `C2+C9`, `352,789` ptcls, 19.7%)**: Equally sharp 7-TM core (CS GSFSC **`2.68 Å`**, `B = -89.8 Å²`) proving equal particle quality, but hollowed-out/weak central & upper pocket (`J1043` FSC **`2.94 Å`**).
- **Local Refinement Boost Test (`J1057` on `J1052`, `J1058` on `J1054`)**: Gentle `new_local_refine` (`3°/1.5 Å` prior, `6°/3 Å` search) degraded both receptor GSFSC (`2.75 → 2.84 Å`, `2.70 → 2.80 Å`) and ligand FSC (`2.76 → 2.87 Å`, `2.85 → 3.07 Å`) and added slight HF noise correlation → **dropped**; retained superior `homo_reconstruct` reconstructions (`J1052`–`J1056`) using `J1038`'s 1.787M-particle alignments.

## Step 9: Final Mask Optimization, Validation (FSC), Local Resolution, Sharpening & Deliverable Packaging (`J1064`–`J1089`, workspace `W20`)

### 9a. Optimized FSC Mask, Official Validation (FSC) & Local Resolution (`J1064`–`J1081`)
- **Mask Audit (`diagnostics/p15/audit_existing_masks.png`)**: `J1038.mask_fsc_auto` overlapped 568 voxels of G-protein density below `Z=156` (producing a ~3.5 Å corrected-FSC dip) and covered only 87.5% of `J1043 >= 0.50` at flat `1.0` plateau.
- **Optimized Receptor + Cortistatin-14 FSC Mask (`J1064` → `J1065`, `$WORK_DIR/masks/mrgprx2_rec_lig_fsc_mask.mrc`)**: Smooth union of receptor 7-TM core + full cortistatin-14 pocket (`J1043 >= 0.85`), `dil=5 px` (`4.55 Å`), `pad=8 px` (`7.28 Å`). Verified (`fsc_mask_verification.png`): **100.0% flat `1.0` plateau coverage** of both the circular arch (`J1052`) and linear ribbon (`J1054`), **0 voxels G-protein bleed** (`>=0.50`), and zero corrected-FSC artefacts (`|FSC_noise| <= 0.027`).
- **Official CryoSPARC `Validation (FSC)` (`J1066`, `J1067`, `J1069`–`J1077`) — Phase-Randomization Corrected FSC = 0.143 (Tight 0.143 / Corrected 0.5)**:
  - `J1034` Whole-Complex Consensus (`J1066`, `J1034.mask_fsc_auto`): **`2.27 Å`** (`2.27 Å` / `2.55 Å`)
  - `J1038` Focused Consensus (`J1067` Rec+Lig / `J1073` Lig-Site): **`2.61 Å`** (`2.60` / `3.05 Å`) / **`2.54 Å`** (`2.56` / `3.42 Å`)
  - `J1052` State 1 Circular Ordered (`J1069` / `J1074`): **`2.74 Å`** (`2.74` / `3.13 Å`) / **`2.76 Å`** (`2.76` / `3.44 Å`)
  - `J1054` State 2 Linear Ordered (`J1070` / `J1075`): **`2.67 Å`** (`2.67` / `3.13 Å`) / **`2.83 Å`** (`2.83` / `3.40 Å`)
  - `J1055` State 3 Partly Ordered (`J1071` / `J1076`): **`2.71 Å`** (`2.69` / `3.11 Å`) / **`2.79 Å`** (`2.69` / `3.43 Å`)
  - `J1056` State 4 Poorly Ordered (`J1072` / `J1077`): **`2.70 Å`** (`2.70` / `3.13 Å`) / **`2.97 Å`** (`2.94` / `3.46 Å`)
- **Local Resolution (`J1040`, `J1078`–`J1081`, `FSC = 0.143`, `states_local_resolution.png`)**: Despite 5× fewer particles than consensus `J1038`, State 1 Circular (`J1052`) and State 2 Linear (`J1054`) achieve better and far more uniform local resolution across the Cortistatin-14 site (`2.77 Å` median vs `2.80 Å`, IQR halved `0.99 → 0.52–0.53 Å`, `p95` improved by **`+1.60–1.65 Å`**: `5.10 → 3.45–3.50 Å`) with **+74% to +81% more ordered ligand density**.

### 9b. Manual B-Factor Sharpening, Post-Processing Anti-Hallucination Audit & Structural Interpretation (`J1082`–`J1089`)
- **Manual B-Factor Sweep & Official CryoSPARC `Sharpening Tools` (`J1082`–`J1087`)**:
  - `J1052` showed a sharp transition between `B = -50 Å²` (intact cyclic arch crest, `LCC = 34.3%`, 99.8% dual half-map support) and `B = -60 Å²` (`LCC = 22.9%`, arch pinching/splitting). Applied **`B = -50.0 Å²`** identically across all 5 receptor-focused maps (`J1083`–`J1087`, filtered with `J1037.mask`) to balance 2.2 Å 7-TM helix side chains/carbonyls with continuous 2.7–2.8 Å peptide density.
  - Applied **`B = -60.0 Å²`** (`J1082`) to whole-complex consensus `J1034` (`2.27 Å`), resolving aromatic ring holes, β-strands, and carbonyls in Gq/scFv16 without noise eruption around the TMD (`B = -75` / auto `-94.4 Å²`).
- **Anti-Hallucination Audit (`postproc_comparison.png`, `deepemhancer_modes_check.png`)**:
  - Benchmarked `DeepEMhancer` (`highRes`, `tightTarget`, `wideTarget`), `EMReady 1.3`, and `LocScale feature_enhance` against unsharpened maps, independent Half-Map A & B, and `J1083`–`J1085` (`B = -50 Å²`).
  - `DeepEMhancer` (`tightTarget`/`highRes`) eroded the cyclic arch (`LCC 22.7%`, `CC_u = 0.75`); `wideTarget` was blobby; `LocScale` produced floating solvent blobs at the mask edge.
  - **`EMReady 1.3`** achieved `98.4%` (`J1052`, `J1088`) and `99.2%` (`J1054`, `J1089`) dual half-map support while simultaneously sharpening 7-TM helices and peptide loops → included ONLY as clearly labeled supplementary ML visualization companions (`deliverables/supplementary/`) alongside the primary unbiased linear B-factor maps (`J1082`–`J1087`).
- **Structural Interpretation (`structural_interpretation.png`)**: Independent Half-Map A and Half-Map B confirm both the **closed macrocycle arch** in State 1 (`J1052`/`J1084`, consistent with native disulfide-bonded cyclic cortistatin-14) and the **extended horizontal linear ribbon** in State 2 (`J1054`/`J1085`, consistent with TCEP-reduced linear cortistatin-14), sharing conserved base/wall anchoring contacts while differing in the solvent-exposed upper region. No atomic model was built de novo (optional per brief; no external PDB template on disk).

### 9c. Final Deliverables Packaging
- Packaged all 6 final maps (unsharpened, sharpened, half-maps A & B, local resolution maps), 4 canonical masks, 11 FSC curves (CSV), 2 verified supplementary EMReady companion maps, 8 summary figures, `README.md`, and `route.md` into `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm2_rep1/deliverables/`.
- Verified every file and created `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm2_rep1/DONE`.
