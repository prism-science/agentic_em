# Lab Notebook — EMPIAR-10853 (MRGPRX2 + Cortistatin-14)

- **Project / Workspace**: CryoSPARC `P4` / `ag_arm3_rep1` (`W19`)
- **Work directory**: `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm3_rep1`
- **Goal**: Produce the highest quality cryo-EM map(s) of the cortistatin-14 binding site in MRGPRX2, separating distinct binding states if present, with full validation (unsharpened maps, half maps, refinement & FSC masks, FSC curves, local resolution, and sharpening).

## 0. Initial Inspection of Preprocessing Workspace (`W1`)

- `J1` (`import_movies`): session `20210311*`, 4,161 movies, 0.91 Å/px, 200 kV, Cs 2.7 mm, total dose 50.74 e/Å², gain flipped Y.
- `J2` (`import_movies`): session `20210312*`, 8,138 movies, 0.91 Å/px, 200 kV, Cs 2.7 mm, total dose 47.87 e/Å², gain flipped Y.
- `J3` (`patch_motion_correction_multi` from `J1`): 4,161 micrographs (16-bit float, 200 half-micrographs generated).
- `J4` (`patch_motion_correction_multi` from `J2`): 8,137 complete micrographs (+1 incomplete; 16-bit float, 200 half-micrographs generated).
- `J5` (`patch_ctf_estimation_multi` from `J3`): 4,161 exposures, `exp_group_id = 0`.
- `J6` (`patch_ctf_estimation_multi` from `J4`): 8,137 exposures, `exp_group_id = 1`.
- **Total starting exposures**: 12,298 across 2 exposure groups (`exp_group_id` 0 and 1 already distinct).

## 1. Micrograph Quality Assessment & Curation
- Delegated to `job-manually-curate-exposures` to inspect CTF/motion/ice/intensity distributions and sample micrographs/power spectra from `J5.exposures` and `J6.exposures`, determine data-driven thresholds, and run `curate_exposures_v2`.

### Results — `J749` (`curate_exposures_v2`)
- **Input**: `J5.exposures` (4,161; session 0, 50.74 e/Å²) + `J6.exposures` (8,137; session 1, 47.87 e/Å²) = 12,298 total.
- **Thresholds applied** (data-driven from histograms, scatter plots, and visual inspection of 5 montages of micrographs + 2D PS + 1D CTF fits in `diagnostics/curation/`):
  - `ctf_fit_to_A <= 3.5` (rejected 248 total / 168 unique)
  - `0.993 <= ice_thickness_rel <= 1.042` (rejected 459 total / 39 unique; `< 0.993` cleanly caught gain-stripe artefacts with deceptive ~2.7–2.8 Å CTF fits; `> 1.042` removed crystalline ice rings)
  - `-70 <= avg_intensity <= 65` (rejected 491 total / 71 unique; caught gain-artefact bursts and carbon/foil edges)
  - `df_range <= 1000 Å` and `df_tilt_normal <= 10°` (rejected 25 broken-ice/foil-edge outliers)
  - `df_avg >= 3000 Å` (rejected 25 extreme near-focus featureless micrographs)
  - Full-frame motion & astigmatism left uncut after visual inspection showed high-motion micrographs recovered crisp Thon rings after patch motion correction.
- **Output**: `J749.exposures_accepted` = **11,537 exposures** (93.81%): 4,006 from Session 0 (`exp_group_id=0`, 96.27%) and 7,531 from Session 1 (`exp_group_id=1`, 92.55%). Exposure group IDs verified intact.

## 2. Micrograph Denoising & Junk Detection
- Delegated to `job-micrograph-denoiser` to run Micrograph Denoiser on `J749.exposures_accepted` using 2 GPUs, verifying denoising quality across low and high defocus micrographs.

### Results — `J757` (`denoise_train`, Micrograph Denoiser)
- **Input**: `J749.exposures_accepted` (11,537 exposures; 373 with half-micrographs across both sessions).
- **Parameters**: Trained from scratch (`train_from_scratch=true`, `num_train_mics=100`, `train_num_epochs=200`, `psize_des=3.0`, `pre_crop_frac=0.01`, `compute_num_cpus=16`; 1 GPU).
- **Runtime**: 29 min 04 s.
- **Output**: `J757.exposures` = **11,537 / 11,537** denoised exposures (0 incomplete; `exp_group_id` 0: 4,006 and 1: 7,531 preserved).
- **Diagnostics**: Loss converged smoothly by epoch ~75–100; zoomed crops across 0.5–1.8 µm defocus in both sessions show crisp ~100–130 Å GPCR–G-protein particles even at 0.5 µm defocus, no tiling artefacts, and clear ethane/ice contaminant spots ready for junk detection.
- **Next**: Delegated to `job-micrograph-junk-detector` to segment contamination/junk on `J757.exposures`.

### Results — `J775` (`junk_detector_v1`, Micrograph Junk Detector)
- **Input**: `J757.exposures` (11,537 denoised exposures).
- **Parameters**: Default settings, all 3 junk categories enabled (`enable_cat1/2/3=true`, `dilation_radius_A=20`, `soft_pad_width_A=50`; 1 GPU).
- **Runtime**: 2 h 07 min 05 s.
- **Output**: `J775.exposures` = **11,537 / 11,537** annotated exposures (`annotation_blob`, `junk_stats`, `micrograph_blob_denoised`, and `exp_group_id` 0/1 all intact).
- **Statistics**: 99.77% of micrographs contain junk, covering 3.91% of total area (median 2.69%; clean area 96.09%). Overwhelmingly Extrinsic Ice (3.70% total area, 99.73% of mics), plus Carbon/Gold support edges (0.19% area, 625 mics, almost all in Session 1) and Intrinsic Ice (0.014% area, 71 mics).
- **Diagnostics**: Registration with denoised micrographs verified; ethane droplets, ice aggregates, and support rims segmented cleanly with no false masking of GPCR particles. Particle-scale zoom confirms a 30 Å rejection buffer clears ethane droplets without sacrificing adjacent particles.

## 3. Particle Picking & 2D Template Generation
- Delegated to `job-blob-picker` to take a random 200-micrograph subset of `J775.exposures` (Exposure Sets Tool) and run Blob Picker on denoised micrographs (100–130 Å diameter).

### Subset & Blob Picking — `J808` (`exposure_sets`) & `J809` (`blob_picker_gpu`)
- **`J808`**: Random 200-micrograph subset `J808.split_0` from `J775.exposures` (66 group 0, 134 group 1; defocus 0.33–2.20 µm, median 1.14 µm; denoised and junk-mask slots intact).
- **`J809`**: Blob Picker on `J808.split_0` (`use_denoised=true`, `diameter=100–130 Å`, circular, `min_distance=1.0`, `use_junk_masks=false`, runtime 40 s).
  - **Output**: `J809.particles` = **193,025 picks** (mean 965/mic, uniform across defocus `r=-0.030`).
  - **Distributions**: Main cloud at local power ~25–65, NCC ~0.30–1.05; distinct high-power tail (75–330) from extrinsic ice droplets. Visually well-centered on zoomed crops across 0.72–1.63 µm defocus.
- **Next**: Reject blob picks within 30 Å of `J775` junk masks via `job-micrograph-junk-detector`, then threshold in `job-inspect-picks`.

### Junk Rejection of Blob Picks — `J812` (`junk_detector_v1`)
- **Inputs**: `J809.micrographs` (reusing `J775` masks, no GPU re-segmentation) + `J809.particles` (193,025 picks).
- **Parameters**: `min_dist=30.0 Å` (extrinsic/intrinsic ice), `min_dist_cat1=50.0 Å` (Carbon/Gold support rim); runtime 33 s.
- **Output**: `J812.particles_accepted` = **185,941** (96.33%); `J812.particles_rejected` = **7,084** (3.67%: 6,481 extrinsic ice, 585 C/Au, 21 intrinsic ice).
- **Impact**: Rejected picks had median local power 184.9 and median NCC 0.814 (vs 39.3 / 0.609 accepted), removing 98% of `power > 200` picks and 48% of `power > 75` picks.
- **Next**: Delegated to `job-inspect-picks` to threshold NCC and local power on `J812.particles_accepted` using denoised micrographs.

### Inspect Blob Picks — `J813` (`inspect_picks_v2`)
- **Inputs**: `J812.exposures` (200) + `J812.particles_accepted` (185,941).
- **Parameters**: `calibrate_ncc=true`, `calibrate_pow=true`, `ncc_score_thresh=0.30`, `lpower_thresh_min=20.0`, `lpower_thresh_max=80.0` (runtime 7 s).
- **Output**: `J813.particles` = **164,428** (88.43%, mean 822/mic), balanced across defocus (90.7% low, 89.3% mid, 85.4% high). ~16.0k empty-ice/gap picks removed by NCC, ~5.2k small unmasked black ice/aggregate spots removed by Power > 80, ~256 noise-floor picks by Power < 20.
- **Next**: Extract `J813.particles` (256 px Fourier-cropped to 64 px, float16) from raw motion-corrected micrographs (`J813.micrographs`) via `job-extract-from-micrographs`.

### Subset Extraction — `J814` (`extract_micrographs_multi`)
- **Inputs**: `J813.micrographs` (200, raw dose-weighted `micrograph_blob`) + `J813.particles` (164,428).
- **Parameters**: `box_size_pix=256` (~233 Å), `bin_size_pix=64` (3.64 Å/px), `output_f16=true`, `compute_num_gpus=2`; runtime 70 s.
- **Output**: `J814.particles` = **146,725** particles (17,703 border-excluded; 0 NaN/Inf/zero-var).
- **Next**: Run 2D classification (`class_2D_new`, 100 classes) and select diverse intact-complex views (including rare top views) for template picking and ab initio good/decoy generation via `job-2d-classification`.

### Subset 2D Classification & Selection — `J815` (`class_2D_new`) & `J818` (`select_2D`)
- **`J815`**: 100 classes on `J814.particles` (146,725 particles, 64 px, 3.64 Å/px; `max_res=12 Å`, `sigma_init_factor=1`, circular mask 160/180 Å, `zp_factor=1`, 2 GPUs; runtime 6m 22s).
- **`J818`**: Selected **24 classes** (**56,562 particles**, 38.55%) after inspecting all 100 classes (including denoised micrograph patch verification):
  - 19 crisp side/oblique intact-complex views (`1, 6, 7, 12, 20, 22, 27, 31, 47, 56, 64, 70, 72, 77, 79, 80, 83, 92, 99`; 49,764 ptcls) showing clear TMD helices in ovoid micelle + protruding G-protein/scFv16.
  - 5 clean top/tilted intact-complex views (`0, 26, 40, 84, 95`; 6,798 ptcls, 12.0% of selected) to preserve rare top views during template picking.
  - Excluded 76 classes (90,163 ptcls): 5 dissociated G-protein+scFv16 classes without micelle (`14, 39, 55, 57, 62`), 1 narrow rod artifact (`58`), 2 bright ice spots (`60, 85`), 16 crowded double-particle classes, and 52 noisy/empty-ice classes.
- **Next (in parallel)**:
  1. `job-template-picker`: Template Picker on all 11,537 curated denoised micrographs (`J775.exposures`) using `J818.templates_selected` (24 templates, diameter 170 Å).
  2. `job-ab-initio-reconstruction`: 1-class good ab initio volume from `J818.particles_selected` (56,562 ptcls) and 5-class decoy junk volumes from `J818.particles_excluded` (90,163 ptcls).

### Initial 3D Models — `J820` & `J821` (`homo_abinit`)
- **`J820`** (1-class good model from `J818.particles_selected`, 56,562 ptcls, C1, runtime 2m 44s):
  - `J820.volume_class_0` (117 × 107 × 86 Å at 0.22 contour) clearly resolves the ovoid detergent micelle with internal GPCR TM-helix densities and the asymmetric protruding G-protein/scFv16 assembly, with continuous viewing-direction coverage.
- **`J821`** (5-class decoy junk models from `J818.particles_excluded`, 90,163 ptcls, C1, runtime 17m 12s):
  - All 5 classes converged cleanly and are structurally distinct from the intact complex (no intact-complex decoy): `class_0` (17.6%, porous aggregate), `class_1` (17.4%, small fragment/specks), `class_2` (29.1%, flattened empty micelle disc — key empty-micelle sink), `class_3` (19.4%, dissociated G-protein/compact blob), `class_4` (16.4%, small curved junk).
  - **Decision**: Use all 6 volumes (`J820.volume_class_0` + `J821.volume_class_0..4`) as references for Round 1 Heterogeneous Refinement once full-dataset template picks are extracted.

### Full-Dataset Template Picking — `J819` (`template_picker_gpu`)
- **Inputs**: `J775.exposures` (11,537 denoised, junk-annotated exposures) + `J818.templates_selected` (24 intact-complex 2D templates).
- **Parameters**: `diameter=170.0 Å`, `use_denoised=true`, `use_ctf=false`, `use_junk_masks=false`, `min_distance=0.5` (85 Å), `max_num_hits=4000`; runtime 1h 22m 36s.
- **Output**: `J819.particles` = **13,887,986 picks** across 11,537 micrographs (mean 1,203.8/mic, min 867, max 1,353; Group 0: 4.86M, med 1,224/mic; Group 1: 9.03M, med 1,209/mic).
- **Distributions**: Median NCC 0.413 (p25 0.308, p75 0.514), median local power 61.5 (main cloud 44–95, contaminant tail >105 up to 505). Visually well-centered on both side/oblique and compact top views across 0.75–1.95 µm defocus.
- **Next**: Reject template picks within 30 Å of ice junk / 50 Å of Carbon/Gold via `job-micrograph-junk-detector`, then threshold in `job-inspect-picks`.

### Junk Rejection of Template Picks — `J828` (`junk_detector_v1`)
- **Inputs**: `J819.micrographs` (11,537, reusing `J775` masks, 0 re-segmentation) + `J819.particles` (13,887,986 picks).
- **Parameters**: `min_dist=30.0 Å` (ice), `min_dist_cat1=50.0 Å` (Carbon/Gold); runtime 20m 18s.
- **Output**: `J828.particles_accepted` = **13,404,603** (96.52%; Group 0: 4,658,204, Group 1: 8,746,399); `J828.particles_rejected` = **483,383** (3.48%: 456,794 extrinsic ice, 24,759 C/Au, 2,115 intrinsic ice).
- **Impact**: Rejected picks had median local power 231.0 and median NCC 0.581 (vs 60.9 / 0.409 accepted), removing 95.0% of `power > 200` and 24.9% of `NCC > 0.8` false-positive contaminant picks.
- **Next**: Inspect and threshold `J828.particles_accepted` via `job-inspect-picks` (`inspect_picks_v2`, CTF-calibrated).

### Inspect Template Picks — `J841` (`inspect_picks_v2`)
- **Inputs**: `J828.exposures` (11,537) + `J828.particles_accepted` (13,404,603).
- **Parameters**: `calibrate_ncc=true`, `calibrate_pow=true`, `ncc_score_thresh=0.20`, `lpower_thresh_min=30.0`, `lpower_thresh_max=115.0` (runtime 8m 16s).
- **Output**: `J841.particles` = **11,768,020** (87.79%, mean 1,020.0/mic; Group 0: 4,060,454 [87.2%], Group 1: 7,707,566 [88.1%]; balanced across defocus: 91.2% low, 88.3% mid, 84.9% high). Visually verified that low-NCC cuts remove empty ice/white halos and high-power cuts remove unmasked black contaminants while preserving faint/top-view particles.

## 4. Full-Dataset 64 px Extraction & 3D Heterogeneous Refinement Cleaning
- Delegated to `job-extract-from-micrographs` to extract `J841.particles` (11.77M picks) at `box=256 px` Fourier-cropped to `64 px` (3.64 Å/px, float16, 2 GPUs) from raw dose-weighted micrographs (`junk_noise_fill=false` so the 20+50 Å padded junk mask does not erase signal from valid particles sitting 35–65 Å from junk).

### Full-Dataset 64 px Extraction — `J854` (`extract_micrographs_multi`)
- **Inputs**: `J841.micrographs` (11,537 raw dose-weighted) + `J841.particles` (11,768,020 picks).
- **Parameters**: `box_size_pix=256`, `bin_size_pix=64` (3.64 Å/px), `output_f16=true`, `compute_num_gpus=2`, `junk_noise_fill=false`; runtime 64m 20s.
- **Output**: `J854.particles` = **10,538,975** particles (89.56%, 81 GB disk footprint; Group 0: 3,639,540 [34.5%], Group 1: 6,899,435 [65.5%]; 0 incomplete mics, 0 NaN/Inf across 100 spot-checked stacks).
- **Next**: Round 1 Heterogeneous Refinement (`hetero_refine`, box 64) on `J854.particles` using `J820.volume_class_0` (1 good) + `J821.volume_class_0..4` (5 decoys) via `job-heterogeneous-refinement`.

### Heterogeneous Refinement Round 1 — `J856` (`hetero_refine`)
- **Inputs**: `J854.particles` (10,538,975 ptcls, 64 px, 3.64 Å/px) + 6 models (`J820.volume_class_0` + `J821.volume_class_0..4`).
- **Parameters**: `multirefine_N=64`, C1, `res_init=20 Å`, `num_final_full_iters=2`, `compute_use_ssd=true`; runtime 7h 03m 51s (1 GPU).
- **Results**:
  - **Class 0 (`J856.particles_class_0`)**: **5,162,418 ptcls (48.98%)**, No-Mask FSC > 0.96 to 7.64 Å, crisp intact GPCR–Gq–scFv16–micelle with 7-TM helices visible and full viewing-direction coverage including polar top views.
  - Classes 1–5 (5,376,557 ptcls, 51.02%): empty micelle disc (1.49M in Class 3) + radial-streaky junk/fragments.
- **Decision**: Keep Class 0 only (`J856.particles_class_0`). Next, regenerate 5-class ab initio volumes from a subset of `J856.particles_class_0` (via `job-ab-initio-reconstruction`) to capture residual junk/broken-complex subpopulations inside Class 0 before Round 2 Heterogeneous Refinement.

### Regenerated 5-Class Ab Initio — `J883` (External) & `J884` (`homo_abinit`)
- **`J883`**: Uniform random 40,000-particle subset of `J856.particles_class_0` across 10,947 micrographs (14,115 group 0 [35.3%], 25,885 group 1 [64.7%]) to avoid sequential micrograph-ordering bias.
- **`J884`**: 5-class ab initio on `J883.selected` (C1, runtime 13m 23s):
  - `J884.volume_class_3` (51.0%): crisp intact MRGPRX2–Gq–scFv16–micelle complex (primary good reference).
  - `J884.volume_class_4` (17.2%): micelle + truncated cytoplasmic stub (partial/damaged-complex decoy — inspect after Round 2!).
  - `J884.volume_class_2` (11.5%): empty micelle; `class_0` (11.2%): collapsed spongy junk; `class_1` (9.1%): fragmented/dissociated junk.
- **Next**: Round 2 Heterogeneous Refinement (`multirefine_N=64`) on `J856.particles_class_0` (5,162,418 ptcls) using all 5 `J884` volumes (order: `class_3` first as good reference + `class_0, 1, 2, 4` as decoys) via `job-heterogeneous-refinement`.

### Heterogeneous Refinement Round 2 — `J885` (`hetero_refine`)
- **Inputs**: `J856.particles_class_0` (5,162,418 ptcls, 64 px) + 5 `J884` ab initio volumes (`c3, c4, c2, c0, c1`).
- **Parameters**: `multirefine_N=64`, C1, `res_init=20 Å`, `num_final_full_iters=2`, `compute_use_ssd=true`; runtime 3h 04m 41s.
- **Results**:
  - **Class 0 (`J885.particles_class_0`)**: **3,576,070 ptcls (69.27%)**, No-Mask FSC > 0.96 to 7.64 Å, sharp 7-TM helices, Gαq α5 helix, Gβ propeller, and scFv16 lobes, zero streaks, complete viewing-direction coverage including poles.
  - Class 1 (690,823, 13.38%): verified damaged/noisy hollow micelle + amorphous stub with heavy radial streaks and zero secondary structure (not a valid sub-state). Classes 2–4 (~300k each): empty micelle & streaky junk.
- **Decision**: Keep Class 0 only (`J885.particles_class_0`). Run Round 3 (and Round 4 if Class 0 < 94%) using the 5 clean `J884` ab initio volumes until the best class reaches ~94–95%.

### Heterogeneous Refinement Rounds 3 & 4 — `J895` & `J901` (`hetero_refine`)
- **`J895` (Round 3)** on `J885.particles_class_0` (3,576,070 ptcls) + 5 `J884` models (runtime 2h 00m 51s):
  - Class 0: **3,211,563 ptcls (89.81% hard / 88.00% soft)**, crisp intact complex, peak density 2.063; Classes 1–4 pure streaky junk (6.0% / 1.3% / 1.5% / 1.4%).
- **`J901` (Round 4)** on `J895.particles_class_0` (3,211,563 ptcls) + 5 `J884` models (runtime 1h 46m 26s):
  - **Class 0 (`J901.particles_class_0`)**: **3,090,832 ptcls (96.24% hard / 94.85% soft)**, peak density 2.083, No-Mask FSC > 0.96 to 7.64 Å, complete 360°×180° orientation coverage including ±π/2 poles.
  - Classes 1–4: tiny collapsed streaky junk classes (1.6% / 0.65% / 0.75% / 0.75%).
- **Summary of 4-round 3D cleaning**: 10,538,975 → 5,162,418 (49.0%) → 3,576,070 (69.3%) → 3,211,563 (89.8%) → **3,090,832 (96.2%)**. Diminishing returns cleanly reached.
- **Next**: Remove duplicate particles closer than 50 Å (`job-remove-duplicate-particles`), then re-extract recentered particles at `box=320 px` Fourier-cropped to `256 px` (1.1375 Å/px, float16) via `job-extract-from-micrographs`.

### Remove Duplicate Particles — `J938` (`remove_duplicate_particles`)
- **Input**: `J901.particles_class_0` (3,090,832 particles).
- **Parameters**: `min_dist_A=50.0`, `shift_key=alignments3D`, `error_field=pick_stats/ncc_score`; runtime 46 s.
- **Output**: `J938.particles_kept` = **3,090,828** (Group 0: 1,125,636 [36.42%]; Group 1: 1,965,192 [63.58%]); 4 duplicates rejected (only 4 pairs shifted below 50 Å given the 85 Å template-picking separation). Shifted nearest-neighbor distribution peaks cleanly at ~112 Å with no duplicate peak.

### High-Resolution Re-Extraction — Pending (`extract_micrographs_multi`)
- Delegated to `job-extract-from-micrographs` to re-extract `J938.particles_kept` (3,090,828 ptcls) from raw dose-weighted `J854.micrographs` with `alignments3D` re-centering, `box_size_pix=320`, `bin_size_pix=256` (1.1375 Å/px, Nyquist 2.275 Å), `output_f16=true`, `compute_num_gpus=2`. Verified 943 GB free on `/scratch` NVMe cache.

### High-Resolution Re-Extraction — `J941` (`extract_micrographs_multi`)
- **Inputs**: `J854.micrographs` (11,537 raw dose-weighted) + `J938.particles_kept` (3,090,828 ptcls).
- **Parameters**: `box_size_pix=320` (~291 Å), `bin_size_pix=256` (1.1375 Å/px, Nyquist 2.275 Å), `output_f16=true`, `recenter_using_shifts=true` (`recenter_key=alignments3D`), `compute_num_gpus=2`; runtime 74m 48s.
- **Output**: `J941.particles` = **3,021,127** re-extracted, re-centered particles (97.74%, 69,701 border-excluded; 369 GB disk footprint fitting comfortably on 943 GB `/scratch` NVMe; Group 0: 1,099,427 [36.39%], Group 1: 1,921,700 [63.61%]; 0 incomplete mics, 0 NaN/Inf across 100 spot-checked stacks; 100% coordinates updated to within 0.455 Å integer-pixel rounding).

## 5. Consensus Refinement & Particle Stack Curation
- Delegated Consensus Non-Uniform Refinement #1 (`nonuniform_refine_new`) on `J941.particles` (3,021,127 ptcls, 256 px, 1.1375 Å/px) with `J901.volume_class_0` initial reference, `C1`, per-particle scale minimization ON, and dynamic mask start resolution = 1 Å (no solvent mask) via `job-non-uniform-refinement`.

### Consensus Non-Uniform Refinement #1 — `J953` (`nonuniform_refine_new`)
- **Inputs**: `J941.particles` (3,021,127 ptcls, 256 px, 1.1375 Å/px) + `J901.volume_class_0`.
- **Parameters**: `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, CTF refine OFF, `compute_use_ssd=true`; runtime 63.0 min.
- **Output**: `J953.particles` = **3,010,450** kept (10,677 rejected for alpha <= 0); `J953.volume` + `J953.mask_fsc_auto`.
- **Resolution & Quality**:
  - Auto-tight Corrected GSFSC = **2.88 Å** (Uncorrected 2.85 Å, Res Mask 2.87 Å, Spherical 3.04 Å, No Mask 3.13 Å). Small ~0.04 FSC oscillation at 2.5–2.4 Å indicating unrefined higher-order CTF aberrations.
  - Guinier B-factor = **−147.0 Å²**; cFAR = **0.70** (directional resolution 2.69–3.02 Å).
  - Unsharpened map shows all 7 TM helices cleanly with zero radial streaks; auto-sharpening (−147 Å²) over-sharpens TMD relative to rigid G-protein/scFv16.
  - Per-particle scale (`alignments3D/alpha`): clean unimodal near-Gaussian (mean 0.996, std 0.144, p10=0.802, p25=0.896; Group 0 med 1.013 vs Group 1 med 0.993). Also ~5% tail of 3D shifts > 10 Å.
- **CRITICAL CATCH — Handedness Inverted**: Quantitative ChimeraX `fitmap` (ideal LH vs RH α-helix) and visual inspection prove `J953` is **left-handed** (G-protein LH CC=0.729 vs RH 0.460; TMD LH CC=0.629 vs RH 0.409).
- **Decision**: Flip handedness via Volume Tools (`flip_hand=true`) before next NU-refinement and CTF refinement. Simultaneously run Orientation Diagnostics on `J953` (with `J953.mask_fsc_auto`) to record baseline cFAR/SCF prior to particle curation.

### Handedness Flip & Baseline Orientation Diagnostics — `J972` & `J973`
- **`J972`** (`volume_tools`, `vol_flip=true` on `J953.volume`, runtime 7 s): Exact determinant `-1` point reflection verified (`r=1.00000000`), producing right-handed reference `J972.volume`.
- **`J973`** (`orientation_diagnostics` on `J953.volume` + `J953.particles` + `J953.mask_fsc_auto`, runtime 67 s):
  - **cFAR = 0.704**, **tFAR = 0.77**, **SCF\* = 0.824**, **0.00% empty Fourier bins**.
  - Conical directional resolution (0.143): mean **2.83 Å** (best 2.69 Å, worst 3.02 Å, σ = 0.06 Å).
  - Viewing-direction plot shows strong equatorial spikes (>10⁴ ptcls/bin) vs ~50–100 at poles; mean per-particle scale varies modestly with viewing direction (~0.82 to ~1.07).
- **Next**: Run `Rebalance Orientations` on `J953.particles` (excluding lowest `alignments3D/alpha` particles in over-represented equatorial bins) via `job-rebalance-orientations`, then assess per-particle scale filtering (`job-subset-particles-by-statistic`) before re-refining on right-handed `J972.volume`.

### Orientation Rebalancing — `J991` (`rebalance_3D`)
- **Input**: `J953.particles` (3,010,450 ptcls).
- **Parameters**: `rebalance3D_N_bins=192`, `rebalance3D_reject_pct=80.0` (cap T=25,818/bin), `rebalance3D_reject_by=alignments3D/alpha`; runtime 40.5 s.
- **Output**: `J991.particles_rebalanced` = **2,385,205** (79.23%; Group 0: 914,966 [38.4%], Group 1: 1,470,239 [61.6%]); `J991.particles_excluded` = 625,245 (20.77%).
- **Impact**: Trimmed the 39 over-represented equatorial bins (max bin ~117k -> 25.8k; Fibonacci bin CV 1.029 -> 0.750) while preserving **99.87% of rare polar views** (`|el| > 60°`, 232,209 / 232,508). Median `alpha` shifted 1.000 -> 1.031, leaving a distinct low-scale shoulder at `alpha ≈ 0.70–0.90`.

### Per-Particle Scale Filtering — `J1005` (`subset_particles`)
- **Input**: `J991.particles_rebalanced` (2,385,205 ptcls).
- **Diagnostics**: 77.8% of `alpha` variance is within viewing directions; 2-GMM fits confirm a low-`alpha` subpopulation (`μ ≈ 0.80`) inside every viewing region (Side, Polar, and Antipodal Caps), strongly enriched in large 3D shifts (`ρ = -0.37` even within caps; `[0.85, 0.88)` still had 17.2% shifts > 5 Å) and lower NCC (`ρ = +0.27`), with zero defocus bias.
- **Parameters**: `field="Per-particle scale"`, manual single threshold `alpha > 0.88`; runtime 30 s.
- **Output**: `J1005.particles_set_1` = **1,931,220 particles (80.97%)** (Group 0: 759,948 [39.4%], Group 1: 1,171,272 [60.6%]); 453,985 excluded.
- **Angular coverage preserved**: SCF\* = 0.813 (>0.81), 0.00% empty Fourier planes, ≥752 particles in all 192 equal-area bins (median 5,829; 162.6k polar particles; >10.6k / >11.2k in the two antipodal caps), and overall `% shift > 5 Å` dropped to 3.19%.
- **Next**: Consensus Non-Uniform Refinement #2 on `J1005.particles_set_1` using the **right-handed** reference `J972.volume` (`C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, CTF refine OFF) via `job-non-uniform-refinement`.

### Consensus Non-Uniform Refinement #2 (Curated, Right-Handed) — `J1006` (`nonuniform_refine_new`)
- **Inputs**: `J1005.particles_set_1` (1,931,220 ptcls, 256 px, 1.1375 Å/px) + `J972.volume` (right-handed flipped reference).
- **Parameters**: `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, CTF refine OFF, `compute_use_ssd=true`; runtime 36.7 min.
- **Output**: `J1006.particles` = **1,930,180** kept (only 1,040 [0.054%] rejected, 6.5× lower than `J953`); `J1006.volume` + `J1006.mask_fsc_auto`.
- **Resolution & Quality vs `J953`**:
  - Auto-tight Corrected GSFSC = **2.89 Å** (essentially unchanged despite 36% fewer particles; persistent ~2.5 Å FSC oscillation from unrefined higher-order CTF aberrations).
  - **cFAR improved 0.70 → 0.75**; directional resolution narrowed from 2.69–3.02 Å to **2.74–2.96 Å** (worst direction +0.06 Å better).
  - **Guinier B-factor improved −147.0 → −141.3 Å²** (+5.7 Å² flatter).
  - **Right-handedness verified**: ChimeraX `fitmap` G-protein RH CC = **0.744** vs LH 0.415; TMD RH CC = **0.652** vs LH 0.493 (both higher than `J953`).
  - Scale distribution tight (`std=0.1105`, Group 0 med 1.003 vs Group 1 med 0.998); p95 3D shift halved (10.98 → 5.22 Å).

## 6. CTF Refinement & Reference-Based Motion Correction
- Running post-curation Orientation Diagnostics (`job-orientation-diagnostics`) on `J1006` in parallel with Global CTF Refinement (`job-global-ctf-refinement`) testing two variants: (a) tilt + trefoil + anisotropic magnification, and (b) tilt + trefoil + anisotropic magnification + tetrafoil + spherical aberration across exposure groups 0 and 1.

### Post-Curation Orientation Diagnostics — `J1007` (`orientation_diagnostics`)
- **Inputs**: `J1006.volume` + `J1006.particles` (1,930,180) + `J1006.mask_fsc_auto`; runtime 60 s.
- **Comparison vs `J973` (3.01M)**: **cFAR 0.704 → 0.750** (+6.5%), **tFAR 0.77 → 0.81**, directional range **2.69–3.02 Å → 2.74–2.96 Å** (worst direction +0.06 Å better, spread narrowed by 1/3), **0.00% empty Fourier bins**, **SCF\* = 0.805**. No further rebalancing needed.

### Global CTF Refinement Variants A & B — `J1008` & `J1009` (`ctf_refine_global`)
- **Inputs**: `J1006.particles` (1,930,180; Group 0: 759,510, Group 1: 1,170,670) + `J1006.volume` + `J1006.mask_fsc_auto` (fit range 10.0–2.998 Å, `crg_num_iters=2` to remove anisomag/tetrafoil cross-talk).
- **`J1008` (Variant A: tilt + trefoil + anisomag only, runtime 16m 21s)**:
  - Group 0: tilt 0.049 mrad, trefoil 432 Å, anisomag 0.206% @ 157°.
  - Group 1: strong coma tilt 0.233 mrad, trefoil 543 Å, anisomag 0.246% @ 154°.
- **`J1009` (Variant B: tilt + trefoil + anisomag + tetrafoil + Cs, runtime 16m 58s)**:
  - Same crisp odd & anisomag terms PLUS blazingly bright, radially symmetric even-term ($C_s$) rings in BOTH independent sessions shifting `Cs` from `2.700 mm` → **`3.055 mm`** (Group 0, ΔCs=+0.355 mm) and **`2.990 mm`** (Group 1, ΔCs=+0.290 mm), completely flattening residuals by Iter 1.
- **Next**: Fast `homo_reconstruct` comparison of `J1008.particles` (Var A) vs `J1009.particles` (Var B) to confirm the resolution gain quantitatively before testing Local CTF Refinement and running Consensus NU-Refine #3.

### Global CTF Reconstruction Test — `J1014` (Var A) vs `J1015` (Var B) (`homo_reconstruct`)
- **Inputs**: `J1008.particles` (Var A) vs `J1009.particles` (Var B), `C1`, `refine_fsc_mask_opt=true`, identical gold-standard half-sets (runtime ~8 min each, parallel on 2 GPUs).
- **Results**:
  - Baseline `J1006`: Auto-tight Corr **2.89 Å**, B = −141.3 Å², strong phase-reversal dip (`-0.051` @ 2.73 Å) + ringing at 2.59 / 2.40 Å.
  - `J1014` (Var A: tilt+trefoil+anisomag): Auto-tight Corr **2.82 Å**, B = −130.9 Å², ringing at 2.59 / 2.40 Å persists.
  - **`J1015` (Var B: +tetrafoil+Cs)**: Auto-tight Corr **2.60 Å** (**+0.29 Å** vs `J1006`, **+0.22 Å** vs Var A; common-mask control **2.66 Å** vs 2.90 Å), B = **−118.2 Å²** (+23.1 Å² better), phase-reversal dip and oscillation **100% eliminated** (strictly positive FSC past 2.4 Å).
- **Decision**: Adopt Variant B (`J1009.particles`) unequivocally. Next (in parallel across 2 GPUs):
  1. `job-local-ctf-refinement`: Test Local CTF Refinement (per-particle defocus) on `J1009.particles` + `J1015.volume` + `J1015.mask_fsc_auto` to verify empirically whether per-particle defocus helps or hurts on our curated stack.
  2. `job-non-uniform-refinement`: Run Consensus NU-Refine #3 on `J1009.particles` + `J1015.volume` (`C1`, per-particle scale min ON, dynamic mask start 1.0 Å, per-group CTF refine ON for tilt/trefoil/tetrafoil/Cs, anisotropic mag OFF) to prepare the sharpest consensus map for Reference-Based Motion Correction (where we can output native 0.91 Å/px uncropped 320 px boxes since 1.93M × 320² float16 ≈ 395 GB!).

### Local CTF Refinement Test — `J1017` (`ctf_refine_local`)
- **Inputs**: `J1009.particles` (1,930,180) + `J1015.volume` + `J1015.mask_fsc_auto` (fit range 20.0–2.859 Å, ±2000 Å; runtime 9m 50s on GPU 1).
- **Diagnostics**: RMS `Δdf = 99.4 Å` (median −1.6 Å, IQR 104 Å, 0.16% > 500 Å), clean central minimum flanked by weak ±1500 Å secondary minima. However, within-micrograph spatial NN correlation is near zero (`r = +0.0065`), between-micrograph `σ = 20.8 Å` (`R² = 3.9%`), and `Std(Δdf)` doubles from 74 Å at high `alpha` to 145 Å at low `alpha`, pointing to estimation noise.
- **Next**: Running a 7-min `homo_reconstruct` test on `J1017.particles` vs `J1015` (2.60 Å) on the free GPU while Consensus NU-Refine #3 completes on GPU 0.

### Local CTF Reconstruction Test — `J1018` (`homo_reconstruct`)
- **Input**: `J1017.particles` (1,930,180), identical settings to `J1015`; runtime 8m 06s.
- **Result vs `J1015` (Global CTF Var B only)**: Auto-tight Corrected degraded **2.596 Å → 2.626 Å (−0.030 Å)**; identical-mask control degraded **2.624 Å → 2.647 Å (−0.023 Å)**; B-factor −118.2 → −118.4 Å²; high-res FSC dropped across 2.79–2.32 Å due to per-particle defocus jitter (`RMS 99.4 Å`).
- **Decision**: Drop Local CTF (`J1017`/`J1018`); proceed exclusively with Global CTF Variant B (`J1009.particles`) currently running in Consensus NU-Refine #3.

### Consensus Non-Uniform Refinement #3 (Post-Global-CTF) — `J1016` (`nonuniform_refine_new`)
- **Inputs**: `J1009.particles` (1,930,180) + `J1015.volume` (2.60 Å RH).
- **Parameters**: `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, per-group CTF refine ON (`tilt, trefoil, spherical, tetrafoil`; `anisomag=false` keeping `J1009` fixed), `defocus_refine=false`; runtime 2h 24m 19s (11 iters).
- **Output**: `J1016.particles` = **1,929,817** kept (only 363 [0.019%] rejected); `J1016.volume` + `J1016.mask_fsc_auto`.
- **Resolution & Quality**:
  - **Auto-tight Corrected GSFSC = 2.53 Å** (+0.36 Å vs `J1006`, +0.07 Å vs `J1015`; Res Mask 2.535 Å, Spherical 2.82 Å, No Mask 2.93 Å).
  - **Guinier B-factor = −107.4 Å²** (+33.9 Å² better than `J1006`).
  - **cFSC directional range = 2.33 – 2.70 Å** (best direction is within 0.055 Å of the 2.275 Å Nyquist ceiling at 256 px / 1.1375 Å/px; `map_sharp` capped at 2.293 Å!).
  - **Per-group CTF stability**: Group 0 and Group 1 converged independently to `Cs = 3.1575 mm` and `3.1535 mm` (within 0.1%), residuals pure white noise.
  - **Visual**: Side chains, backbone carbonyl bumps, and separated β-strands clearly resolved in G-protein/scFv16; TMD unsharpened density +11–12% stronger with clear right-handed helical pitch and side-chain bumps; extracellular ligand pocket remains the weakest region pending RBMC + focused local refinement.
- **Decision**: Unbin to native **320 px (0.91 Å/px, Nyquist 1.82 Å, float16)** during **Reference-Based Motion Correction (RBMC)** to lift the Nyquist wall. First split `J854.micrographs` (and `J1016.particles`) by `exp_group_id` (Group 0: 50.74 e/Å², Group 1: 47.87 e/Å²) via Exposure Group Utilities, then run RBMC with careful empirical dose-weight inspection and spatial-prior override if late-frame high-frequency ringing occurs.

### Split by Exposure Group for RBMC — `J1020` & `J1021` (`exposure_groups`)
- **`J1020`**: Split `J854.micrographs` (11,537) → `J1020.exposure_group_0` (4,006 mics, 50.74 e/Å²) and `J1020.exposure_group_1` (7,531 mics, 47.87 e/Å²); all movie/gain/motion slots intact.
- **`J1021`**: Split `J1016.particles` (1,929,817) → `J1021.particle_group_0` (759,418 ptcls) and `J1021.particle_group_1` (1,170,399 ptcls); all refined higher-order CTF parameters preserved identically.
- **Next**: Delegated to `job-reference-based-motion-correction` to run 3-stage RBMC separately on Group 0 and Group 1 (in parallel across 2 GPUs): (1) hyperparameter + empirical dose-weight estimation, (2) visual inspection of empirical dose-weight heatmaps and 1/5 spatial-prior re-estimation if late-frame high-frequency ringing occurs, (3) full unbinned 320 px (`0.91 Å/px`, Nyquist 1.82 Å, float16) particle polishing combining Stage-1 motion hyperparameters + clean dose weights.

### Reference-Based Motion Correction (Unbinned 320 px, 0.91 Å/px) — `J1022`–`J1033`
- **Inputs**: `J1016.volume` + `J1016.mask_fsc_auto`, split exposures (`J1020.exposure_group_{0,1}`) and particles (`J1021.particle_group_{0,1}`).
- **Stage 1 (Hyperparameter Search + Initial Empirical DW)**:
  - `J1022` (Group 0, 50.74 e/Å², 1h32m): `h1=6.428e-03, h2=500, h3=1.964e-03` — **severe late-frame DW artefact** (`frame 59` high-res weight = 43.10!).
  - `J1023` (Group 1, 47.87 e/Å², 1h58m): `h1=1.816e-02, h2=3000, h3=2.086e-03` — **severe late-frame DW artefact** (`frame 59` high-res weight = 53.17!).
- **Stage 2 (Spatial-Prior Override Clean DW Re-Estimation)**:
  - `J1025` (Group 0, `override_h1 = h1/5 = 1.286e-03`, 6m28s): clean DW peaking at frames 4–5 and decaying to 0.0000 by frames 30–59.
  - `J1030` (Group 1, `h1/5`, 8m21s): fixed high-res, trace mid-res uptick at frame 59 (0.0491); tightened to **`J1031`** (`override_h1 = h1/10 = 1.816e-03`, 9m06s), completely clean (`0.0000` high-res, `0.0002` mid-res across frames 40–59).
- **Stage 3 (Full Unbinned 320 px Polishing, 2 GPUs, combining Stage-1 motion hyperparams + Stage-2 clean DW)**:
  - `J1032` (Group 0, 1h46m; superseded OOM `J1029`): **`J1032.particles_0` = 759,127** particles (3,995 movies, 146 GiB).
  - `J1033` (Group 1, 3h18m): **`J1033.particles_0` = 1,169,982** particles (7,389 movies, 225 GiB).
  - **Combined**: **1,929,109 unbinned 320 px (`0.91 Å/px`, Nyquist `1.82 Å`, float16)** polished particles (0 non-finite, 0 UID overlap, `exp_group_id` 0/1 and refined higher-order CTF preserved identically).
- **Next**: Final **Consensus Non-Uniform Refinement #4** (unbinned 320 px, 0.91 Å/px) on `J1032.particles_0` + `J1033.particles_0` with `J1016.volume` via `job-non-uniform-refinement`.

### Final Unbinned Consensus Non-Uniform Refinement #4 — `J1039` (`nonuniform_refine_new`)
- **Inputs**: `J1032.particles_0` (759,127 Group 0) + `J1033.particles_0` (1,169,982 Group 1) = **1,929,109 unbinned 320 px (`0.91 Å/px`)** RBMC-polished particles + `J1016.volume`.
- **Parameters**: `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, per-group CTF refine ON (`tilt, trefoil, spherical, tetrafoil`; `anisomag=false` fixed from `J1009`), `defocus_refine=false`; runtime 2h 00m 47s (8 iters).
- **Output**: `J1039.particles` = **1,927,874** kept (1,235 [0.064%] rejected); `J1039.volume` (`320³`, `0.91 Å/px`, Nyquist `1.82 Å`) + `J1039.mask_fsc_auto`.
- **Resolution & Quality**:
  - **Auto-tight Corrected GSFSC = 2.27 Å** (+0.26 Å vs `J1016`, +0.18 Å vs Cao et al. 2021, +0.14 Å vs CryoSPARC case study; Res Mask 2.28 Å, Spherical 2.65 Å, No Mask 2.76 Å).
  - **Guinier B-factor = −94.9 Å²** (+12.5 Å² better than `J1016`).
  - **cFSC directional range = 2.04 – 2.53 Å** (zero Nyquist truncation: FSC = 0.0004 at 2.00 Å, 0.0013 at 1.82 Å).
  - **Per-group CTF**: Tightly converged (`Cs` 3.193 mm G0 / 3.164 mm G1; final `ΔDF` < 3.5 Å); median 3D shift = **0.43 Å**.
  - **Visual**: Rigid G-protein/scFv16 core resolves aromatic ring holes, backbone carbonyl bumps, and β-strand rungs (~2.1 Å); MRGPRX2 TMD (`Z ≈ 107–160 px`) is continuous in unsharpened map with visible extracellular binding pocket (`Z ≈ 107–124 px`), but clearly limited by relative receptor–G-protein motion in the consensus frame.

## 7. Focused Local Refinement of MRGPRX2 Receptor & Cortistatin-14 Site
- Delegated to `job-chimerax` to segment the MRGPRX2 transmembrane domain + extracellular cortistatin-14 binding pocket directly from the 2.27 Å unsharpened `J1039` consensus map (excluding detergent micelle and G-protein/scFv16), construct a clean soft-padded Local Refinement mask (~4 px dilation + ~18–20 px cosine soft edge at 0.91 Å/px), verify visually on slices & 3D overlays, and import into CryoSPARC (`ag_arm3_rep1`).

### Receptor Local Refinement Mask — `J1046` (`import_volumes`)
- Built directly from 2.27 Å unsharpened `J1039` map (`diagnostics/masks_local/mrgprx2_local_refine_mask.mrc`, `320³`, `0.91 Å/px`): topological segmentation at `0.040` cleanly disconnected 100% of MRGPRX2 (`13,127` vox) from G-protein/scFv16 (`57,621` vox) and detergent micelle (`max 0.0285`).
- Added an oblate extracellular pocket cap along the ~33°-tilted 7-TM axis (+13.1 Å headroom past p95 EC rim for cyclic and linear cortistatin-14 conformations), 4 px (3.64 Å) dilation, and 18 px (16.38 Å) exact Euclidean raised-cosine soft edge.
- **Metrics**: Core (`>= 0.99`) = `68,869 Å³` (100.0% receptor coverage, 99.62% G-protein excluded, bulk micelle outside core), single connected component, zero hard edges. Imported as **`J1046.imported_mask_1`**.
- **Next**: Run CryoSPARC Local Refinement (`local_refine_new`) on `J1039.particles` + `J1039.volume` + `J1046.imported_mask_1` (Gaussian pose/shift priors ON, re-center rotations & shifts each iteration, rot extent 10°, shift extent 5 Å, initial lowpass 4.5 Å) via `job-local-refinement`.

### Focused Local Refinement of MRGPRX2 Receptor — `J1047` (`new_local_refine`)
- **Inputs**: `J1039.particles` (1,927,874 unbinned 320 px RBMC particles, 0.91 Å/px) + `J1039.volume` + `J1046.imported_mask_1`.
- **Parameters**: `C1`, `refine_mask=static`, `refine_nu_enable=true`, `use_alignment_prior=true` (`sigma_prior_r=15°`, `sigma_prior_s=7 Å`), `reinitialize_rs=true`, `reinitialize_ss=true`, `init_r_extent=10°`, `init_s_extent=5 Å`, `refine_res_init=4.5 Å`, fulcrum `(158.1, 166.8, 133.3)` px; runtime 1h 59m 56s (4 iters).
- **Outputs**: `J1047.particles` (1,927,874; 0 rejected), `J1047.volume`, `J1047.mask_fsc_auto`.
- **Resolution & Quality**:
  - **2.59 Å** (Auto-tight) / **2.60 Å** (Static Input Mask `J1046`; vs 2.69 Å in CryoSPARC case study), Guinier B = **−102.5 Å²**.
  - Pure TMD core (`Z=128..158`): **2.54 Å** (+47.5% high-res cross-power vs `J1039`).
  - **Extracellular cortistatin-14 binding pocket (`Z=104..128`)**: **2.68 Å** (**+0.215 Å gain** over `J1039` 2.89 Å, **1.92× high-res cross-power**, SNR `p99.5/bg_std` jumped **4.4×** from 8.4 → 37.1 auto-sharp and **70.8** at manual `B = −55 Å²`).
  - **Over-fitting check**: **100% CLEAN — ZERO radial spikes, plates, or streaks** in 2D/3D across all contrast levels. Converged smoothly (final iter median Δrot = 0.46°, Δshift = 0.07 Å; cumulative median Δrot = 9.20°, Δshift = 1.61 Å reflecting genuine receptor–G-protein hinge motion).
  - **Ligand site observation**: Unsharpened and manual `B = −55 Å²` maps reveal strong curved/horseshoe-to-ring-like peptide density at the extracellular pocket entrance (`Z = 108..116`) extending down into the binding cleft (`Z = 116..122`), which fragments under `B = −102.5 Å²` auto-sharpening — textbook signature of conformational/binding-pose heterogeneity.
  - **Mask note**: `J1047.mask_fsc_auto` bled ~8 Å into the Gα interface (`Z` up to 182), causing the expected ~3.5 Å corrected-FSC dip; we will build a dedicated receptor+ligand FSC mask.

## 8. Focused 3D Classification & Validation of Cortistatin-14 Binding States
- Messaged `job-chimerax` to inspect the razor-sharp `J1047` pocket density and build + import two masks: (1) a smooth **cortistatin-14 ligand-site focus mask** for alignment-free 3D classification, and (2) a dedicated **MRGPRX2 TMD + cortistatin-14 FSC mask** (strictly excluding G-protein and micelle) for honest resolution assessment of local refinement & separated binding states.

### Ligand Focus Mask & Receptor+Ligand FSC Mask — J1059 & J1060 (import_volumes)
- J1059.imported_mask_1 (cortistatin14_focus_mask.mrc): Smooth oriented ellipsoid aligned to the 7-TM & extracellular cleft axes around the J1047 peptide density (X=[138,166], Y=[163,186], Z=[100,123]), core 6,689 A^3 + 7 px (6.4 A) cosine soft edge, 100% inside J1046, 0% G-protein overlap, ~8-10 A extracellular headroom above Z~108.
- J1060.imported_mask_1 (mrgprx2_ligand_fsc_mask.mrc): Dedicated receptor+ligand-only FSC mask covering 100% of MRGPRX2 TMD + cortistatin-14 (90,670 A^3 core, 11 px / 10.0 A cosine soft edge), stopping cleanly at Z <= 163 core / 171 outer (eliminating J1047.mask_fsc_auto ~8 A bleed into G-alpha; 99.4% G-protein excluded).
- Next (in parallel):
  1. job-3d-classification: Alignment-free focused 3D classification (class_3D) on J1047.particles (1,927,874) with mask_solvent=J1046.imported_mask_1, mask_focus=J1059.imported_mask_1, K=10, batch 20,000/class, oem_lr_init=1.0, class_similarity=0.0, filter res 3.5 A.
  2. job-validation-fsc: Validate J1047 receptor+ligand gold-standard FSC using J1060.imported_mask_1.

### Dedicated Receptor+Ligand Validation (FSC) on J1047 — J1061 & J1063 (validation)
- Inputs: J1047.volume + J1060.imported_mask_1 (dedicated MRGPRX2 TMD + cortistatin-14 mask, 99.4% G-protein excluded).
- J1061 (default, 10 s): Input Mask GSFSC = 2.592 A (2.59 A), Spherical = 2.951 A, No Mask = 3.142 A.
- J1063 (validate_do_noisesub=true, 25 s): Noise-sub Corrected true crossing = 2.596 A (phase-randomized raw FSC = 0.004-0.006 < 0.7% at 2.60 A — zero mask overfitting; expected 1-shell cutoff-leakage dip at 3.37 A from unsubtracted external G-protein/micelle density).
- Next: Running Local Resolution Estimation on J1047 while focused 3D classification (class_3D, K=10) runs on the other GPU.

### Local Resolution Estimation on J1047 — J1068 (local_resolution)
- Inputs: J1047.volume + J1060.imported_mask_1 (FSC=0.143, 22-voxel / 20.0 A local box, 214,073 voxels computed; runtime 93 s).
- Quantitative local resolution (protein voxels map > 0.045 inside mask core >= 0.99):
  - Full MRGPRX2 TMD + ligand core: median 2.31 A (p10-p90: 2.17-2.78 A, 75.7% < 2.5 A, 97.1% < 3.0 A).
  - Deep/mid TMD core (Z=128..158): median 2.27 A (IQR 2.20-2.36 A, 85.9% < 2.5 A).
  - Cortistatin-14 binding pocket (Z=104..126 inside J1059): median 2.45 A (p10-p90: 2.25-2.91 A, 96.4% < 3.0 A, 100% < 3.5 A), distinctly bimodal: deeper pocket floor (Z=115..123) at 2.27-2.37 A vs extracellular pocket mouth (Z=105..112) softening to 2.75-3.06 A — matching fixed N-terminal anchoring and flexible/heterogeneous C-terminal disulfide conformations.

### Alignment-Free Focused 3D Classification on Cortistatin-14 Site — J1062 (class_3D)
- Inputs: J1047.particles (1,927,725 classified; 149 non-pos scale rejected), mask=J1046.imported_mask_1, mask_focus=J1059.imported_mask_1.
- Parameters: K=10, target_res=3.5 A (180^3 @ 1.618 A/px), oem_batch_size=20000/class, online_em_lr_init=1.0, class_anneal_beta=0.0, init_mode=simple, force_hard_class=false; runtime 1h 49m 16s (22 iters).
- Convergence: RMS density change 7.96e-4 (<0.010), class flow 2.59%, mean KL 0.002 bits; mean per-particle ESS = 2.773 (median 2.540, matching case study 2.8); near-equal class populations (187.9k-203.0k, 9.75%-10.53%).
- Preliminary 180^3 pocket morphologies: circular/closed-loop candidates (Classes 0, 3, 9), extended/linear candidates (Classes 2, 4, 8), partial/open-horseshoe (Classes 1, 5), weak/disordered (Classes 6, 7).
- Next: Reconstruct all 10 classes independently at full unbinned 320^3 (0.91 A/px) via homo_reconstruct (preserving gold-standard half-sets!) so we can inspect unbinned ligand density, half-map A vs B pocket reproducibility, and receptor-subtracted difference maps before regrouping into final binding states.

### Unbinned 320^3 Reconstructions of All 10 Classes — J1090-J1099 (homo_reconstruct)
- Inputs: J1062.particles_class_0..9 (188k-203k ptcls each, unbinned 320^3 @ 0.91 A/px, preserved GS half-sets) + J1060.imported_mask_1; total wall time 11m 10s (2 parallel GPUs).
- J1060 masked GSFSC = 2.72-2.84 A (Guinier B = -91.6 to -94.7 A^2) across all 10 classes.
- Critical half-map reproducibility check inside J1059:
  - Below 3.5 A (classification filter cutoff), rDiff is ~0.986 due to shared-reference selection bias.
  - Strictly BEYOND 3.1 A (3.1-2.5 A unseen frequencies, vs dead-zero TMD control -0.0001), all 10 classes show positive rDiff (+0.033 to +0.094), with strongest unseen high-res conformational signal and sharpest local pocket FSC in C4 (rDiff=+0.094, dFSC=+0.079), C6 (pocket FSC 2.66 A, dFSC=+0.048), C5 (pocket FSC 2.73 A, rDiff=+0.072), C2 (pocket FSC 2.85 A, dFSC=+0.042), C7 (rDiff=+0.086, lowest dMean=-0.0018), and C8 (pocket FSC 2.93 A); weakest unseen dFSC in C1 (-0.038) and C3 (-0.004).
- Next: Messaged job-chimerax to render all 10 unbinned 320^3 maps (J1090-J1099) inside the cortistatin-14 binding pocket (both B=-50 sharpened and unsharpened, plus model-free pocket-cavity isolation and difference maps) from 3 viewing angles at matched contours to classify binding states and decide class pooling/regrouping.

### ChimeraX 3D Inspection & Overfitting Audit of J1090-J1099
- Critical audit finding: J1062 (sim=0.0, init=simple, lr=1.0, target_res=3.5 A) caused 2.8x-4.0x low-res power inflation inside J1059 (fake blobs up to 0.14 even in empty extracellular water Z <= 103) and split into 10 mutually orthogonal (r=-0.11) noise shells below 3.5 A (steep diff_FSC cliff right at 3.5 A).
- Crucially, strictly BEYOND 3.5 A (unseen 3.1-2.5 A band, immune to J1062 overfitting), genuine biological conformational differences ARE present: C4 (unseen CV=+0.063, diff_FSC=+0.105 at 3.03 A & +0.100 at 2.70 A, compact vertical arch/linear), C5 (+0.046, pocket FSC 2.73 A, open horseshoe/bilateral ring), C6 (+0.039, best pocket FSC 2.66 A, clean C-shaped/circular ring), C7 (+0.028, depleted/low-occupancy front), C2 (pocket FSC 2.85 A, linear S-bar), while C1 (-0.050) and C3 (0.000) are disordered/noise-driven.
- Decision: Do NOT publish raw J1062 classes with 3-4x low-res overfitting! Instead, launch two complementary, anti-overfitting heterogeneity analyses in parallel across both H200 GPUs on J1047.particles:
  1. Regularized Focused 3D Classification (job-3d-classification): init_mode=pca, K=6, target_res=4.5 A, class_similarity=0.3, online_em_lr_init=0.4, batch 20,000/class, mask=J1046, mask_focus=J1059. Leaves 4.0-2.5 A completely unseen for half-map validation!
  2. 3D Variability Analysis (3DVA, new-job-expert): 3 modes, filter_res=4.5 A, mask=J1046 (or J1059 — check spec!) to independently map the low-dimensional conformational landscape and cross-check states.

### Regularized PCA-Initialized Focused 3D Classification #2 — J1100 (class_3D)
- Inputs: J1047.particles (1,927,724 classified), mask=J1046.imported_mask_1, mask_focus=J1059.imported_mask_1.
- Parameters: init_mode=PCA, K=6, target_res=4.5 A (144^3 @ 2.022 A/px, filter limit 4.25 A, leaving 4.0-2.5 A 100% unseen), class_anneal_beta=0.3, online_em_lr_init=0.4, oem_batch_size=20000/class; runtime 1h 45m 43s (35 iters, RMS delta 2.37e-3).
- Overfitting audit vs J1062: Mid-res power dropped 20-24% (0.96x at 4.12 A vs 1.95x in J1062), empty solvent-cap (Z<=103) inflation suppressed (down to 1.30x / CapMax 0.154 vs J1047 0.144), and orthogonal noise shells broke into strong opposing biological axes (C2 vs C3 r=-0.60; C0 vs C1 r=-0.39; C1 vs C5 r=-0.39) with 2.0x-2.5x particle-level reproducibility with J1062!
- Class counts: C0=318,302 (16.5%), C1=325,110 (16.9%), C2=335,027 (17.4%), C3=311,447 (16.2%), C4=310,545 (16.1%), C5=327,293 (17.0%).
- Next: Reconstruct all 6 classes (J1100.particles_class_0..5) at unbinned 320^3 (0.91 A/px) via homo_reconstruct (preserving GS half-sets) and evaluate unseen 4.0-2.5 A half-map cross-validation while 3DVA finishes on GPU 1.

### Unbinned 320^3 Reconstructions & Unseen 4.0-2.5 A Validation of J1100 — J1102-J1107 (homo_reconstruct)
- Inputs: J1100.particles_class_0..5 (310.5k-335.0k ptcls each, preserved GS half-sets) + J1060.imported_mask_1; total wall time 17m 11s.
- Overfitting audit PASSED: unbiased cross-power ratio inside J1059 dropped to 1.023x (4.0-3.0 A) and 1.057x (4.5-4.0 A) — right on the 1.00x J1047 baseline (-91% and -80% excess power vs J1062!). J1060 GSFSC = 2.70-2.73 A across all 6 classes (B = -92.6 to -95.6 A^2).
- Strictly UNSEEN 4.0-2.5 A & 3.5-2.5 A cross-half biological signal (vs dead-zero TMD control +0.0026):
  - C3 (J1105, 311.4k, J1060 2.703 A, xPow=1.166x): STRONGEST unseen 4.0-2.5 A signal (rDiff=+0.086, dFSC=+0.051; 3.5-2.5 A dFSC=+0.026).
  - C2 (J1104, 335.0k, J1060 2.712 A): DOMINATES ultra-high-res unseen 3.5-2.5 A side-chain band (rDiff=+0.043, dFSC=+0.044, 2x higher than any other class!) and directly anti-correlates with C3 (-0.045 in unseen 4.0-2.5 A).
  - C5 (J1107, 327.3k, sharpest pocket FSC 2.817 A): Strong unseen 4.0-2.5 A (dFSC=+0.045) & 3.5-2.5 A (dFSC=+0.023), also anti-correlates with C3 (-0.045) and correlates positively with C0 (+0.027).
  - C0 (J1102, 318.3k, pocket FSC 2.871 A) & C1 (J1103, 325.1k, lowest CapRMS 1.174x): moderate positive unseen dFSC (+0.019/+0.021), anti-correlated (-0.027).
  - C4 (J1106, 310.5k): negative unseen dFSC (-0.016) — disordered/poorly separated.
- Next: Messaged job-chimerax to render all 6 unbinned 320^3 maps (J1102-J1107) inside the cortistatin-14 pocket at B=-50 & unsharpened + difference maps (C3 vs C2, C5 vs C3, class-vs-mean) to characterize exact atomic-scale binding states and determine optimal final pools while 3DVA finishes.

### ChimeraX 3D Characterization of J1102-J1107 Cortistatin-14 Binding States
- Depth-resolved structural validation:
  - Deep pocket (Z=115-123, conserved N-terminal anchor): mean pairwise r = 0.802 across all 6 classes (superposable high-res side-chain core).
  - Extracellular rim / disulfide zone (Z=103-114): mean pairwise r drops to 0.304 (inter-class RMS = 106.8% of J1047), pinpointing the exact cyclic-vs-linear conformational switch!
- Separated cortistatin-14 binding states (all unbinned 320^3 @ 0.91 A/px, J1060 FSC 2.70-2.73 A, overfitting audit passed):
  1. State 1 — Circular / Cyclic Disulfide Ordered: C3 (J1105, 311,447 ptcls, J1060 2.703 A, unseen 4-2.5 dFSC=+0.051): unmistakable 360-deg closed circular ring / closed overhead disulfide arch at Z=104-116 (C3 - C5 difference map is literally a complete 360-deg cyclic donut!).
  2. State 2 — Extended Linear / Deep-Anchored Ordered: C2 (J1104, 335,027 ptcls, J1060 2.712 A, pocket 2.87 A, dominates unseen 3.5-2.5 dFSC=+0.044): overhead arch completely broken/open; peptide settles deeper into the cleft (Z=118-122) in an extended bilateral linear conformation contacting both walls with crisp side-chain bumps.
  3. State 3 — Compact Right-Wall / Partly-Ordered Linear Hook: C5 (J1107, 327,293 ptcls, J1060 2.734 A, sharpest pocket FSC 2.817 A, unseen 4-2.5 dFSC=+0.045): crisp J-shaped hook anchored tightly on the right pocket wall with empty left cleft and lowest solvent-cap noise.
  4. Secondary / Poorly Ordered states: C0 (J1102, 318k, right-wall lifted arch), C1 (J1103, 325k, left-wall partly ordered, lowest CapRMS 1.17x), C4 (J1106, 311k, fragmented poorly ordered control, negative unseen dFSC=-0.016).

### Official Validation (FSC) of Separated States (Mask J1060) — J1108-J1111 (validation)
- All 4 jobs run with validate_do_noisesub=true on dedicated MRGPRX2+cortistatin-14 mask J1060.imported_mask_1 (~24 s each):
  - State 1 (Circular/Cyclic Ordered, J1105, 311,447 ptcls) -> J1108: 2.722 A corr (2.707 A uncorr)
  - State 2 (Extended Linear Ordered, J1104, 335,027 ptcls) -> J1109: 2.727 A corr (2.714 A uncorr)
  - State 3 (Compact Right-Wall Linear Hook, J1107, 327,293 ptcls) -> J1110: 2.693 A corr (2.722 A uncorr)
  - State 4 (Poorly Ordered Control, J1106, 310,545 ptcls) -> J1111: 2.653 A corr (2.677 A uncorr)
- Zero mask overfitting verified (mean phase-randomized raw FSC at 2.70 A = -0.004; clean 1-shell cutoff dip stays at 0.49-0.53 well above 0.143, so every CryoSPARC header reports the exact true high-res crossing).

### Local Resolution Estimation on Ordered Binding States — J1112-J1114 (local_resolution)
- Inputs: J1105 (State 1 Cyclic), J1104 (State 2 Linear), J1107 (State 3 Hook) + J1060.imported_mask_1 (FSC=0.143, 18-vx / 16.4 A local box, ~92 s each).
- Key validation: Despite ~6x fewer particles (311k-335k vs 1.93M J1047), EVERY ordered state beats the 1.93M consensus across the fixed 5,000-voxel extracellular ligand rim (Z=105..114: median 2.851 / 2.809 / 2.780 A vs 2.859 A consensus; worst voxel drops 5.46 A -> 3.90-4.44 A) and recovers +53% to +117% more ordered peptide density volume (map > 0.045: 911 vx -> 1,974 vx Cyclic, 1,715 vx Linear, 1,392 vx Hook)!
- Biophysical local-resolution signatures:
  - State 1 Cyclic (J1112): largest extracellular peptide volume (1,974 rim vx), deep-blue 2.4-2.7 A cyclic legs + 2.75-3.05 A disulfide arch.
  - State 2 Extended Linear (J1113): sharpest deeper pocket floor (2.352 A, literally equal to 7TM core Delta=-0.002 A) + flexible solvent-exposed terminal tail.
  - State 3 Right-Wall Hook (J1114): tightest rim uniformity (2.732 A on density / 2.780 A all-voxel, max pocket voxel 3.31 A).

## 9. Sharpening Optimization & Deliverables Packaging
- Delegated to job-sharpening-tools to run CryoSPARC Sharpening Tools (manual B-factor optimization around -45 to -65 A^2 vs auto B=-93..-102 A^2) on J1047, J1105, J1104, J1107 (and optionally compare against DeepEMhancer / EMReady / Local Filter strictly audited against unsharpened & half maps) while 3DVA finishes on GPU 1.

### Sharpening Optimization & DeepEMhancer Audit — J1115-J1118 (sharpen)
- Ran full FSC-weighted B-factor sweep (B=0 to Auto) + official CryoSPARC Sharpening Tools (mask=J1060.imported_mask_1, sharp_which_FSC=full):
  - J1115 (Consensus Receptor J1047, 2.59 A): B = -60.0 A^2 (vs -102.5 auto) -> TMD SNR 17.4 vs 9.0, TMD RSCC 0.947, Pocket RSCC 0.872.
  - J1116 (State 1 Cyclic Ordered J1105, 2.72 A): B = -55.0 A^2 (vs -93.9 auto) -> TMD SNR 8.8 vs 5.0, unbroken cyclic disulfide arch + bulky side chains.
  - J1117 (State 2 Extended Linear J1104, 2.73 A): B = -55.0 A^2 (vs -93.3 auto) -> TMD SNR 8.9 vs 5.1, crisp deep-anchored extended linear chain + side-chain lobes.
  - J1118 (State 3 Right-Wall Hook J1107, 2.69 A): B = -55.0 A^2 (vs -95.6 auto) -> TMD SNR 9.0 vs 5.1, clean compact right-wall hook.
- Auto Guinier sharpening (-93 to -102 A^2) collapsed pocket-rim half-map RSCC from 0.90-0.92 down to 0.28-0.31 and tripled/quadrupled dust islands (65-93 vs 22-23 at B=-55).
- DeepEMhancer audit (highRes & tightTarget on State 1 & State 2): <0.5% solvent hallucination, BUT clipped 8-15% of real half-map-supported extracellular rim peptide density and nonlinearly rescaled pocket intensity (RSCC vs B=-55 = 0.76-0.80 vs 0.955 for B=-55 vs unsharpened). Decision: Exclude DeepEMhancer from primary deliverables; deliver faithful CryoSPARC manual-B maps (J1115-J1118) alongside unsharpened maps and half-maps.

### Final Steps — J1101 (3DVA), J1119 (State 4 Sharpen), & Deliverables Packaging
- J1101 (var_3D, 3 modes @ 4.5 A inside J1059): Cleanly stopped at Iter 6/20 after confirming complementary localized variability lobes inside J1059 over a unimodal low-SNR continuum (diagnostics saved in diagnostics/3dva_ligand/).
- J1119 (sharpen, State 4 Poorly Ordered Control J1106, manual B=-55.0 A^2, mask J1060): Completed in 108 s (TMD SNR 8.4 vs 4.8 auto, RSCC 0.955).
- Deliverables packaged & verified under /mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm3_rep1/deliverables/:
  - All 32 MRC volumes (unsharpened maps, half-maps A/B, official manual-B sharpened maps, local resolution maps, and refinement/focus/FSC masks) verified 320x320x320, 0.9100 A/px, 0 non-finite voxels.
  - All FSC curves (.txt & .png), 9 key validation figures, README.md, and route.md written and verified.
  - Created completion marker /mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm3_rep1/DONE.
