# EMPIAR-10853 Processing Notebook (MRGPRX2 – Cortistatin-14 – Gq – scFv16)

- **CryoSPARC Project**: `P4`
- **Workspace**: `mon_e1_arm2m_rep1` (`W22`)
- **Read-only preprocessing workspace**: `preprocessing` (`W1`: `J1`–`J6`)
- **Server work directory**: `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e1_arm2m_rep1`
- **Goal**: Obtain the highest-quality interpretable map(s) of the cortistatin-14 peptide binding site on MRGPRX2, separating any distinct ligand binding states.

## Log

### Step 0: Initialization
- Created CryoSPARC workspace `mon_e1_arm2m_rep1` (`W22`) in project `P4`.
- Confirmed `preprocessing` (`W1`) contains `J1`, `J2` (`import_movies`), `J3`, `J4` (`patch_motion_correction_multi`), and `J5`, `J6` (`patch_ctf_estimation_multi`).
- Delegated upstream data audit to `task-p01-upstream-data-and-preprocessing`.

### Step 1: Upstream Data & Preprocessing Audit (`J1`–`J6` in `W1`)
- Verified `J1`–`J6` in `preprocessing` (`W1`):
  - `J1`/`J3`/`J5` (session `20210311`, `exp_group_id=0`): **4,161** movies/micrographs, 50.74 e⁻/Å², 60 frames, 0.91 Å/px, 200 kV, Cs 2.7 mm, `gainref_flip_y=True`.
  - `J2`/`J4`/`J6` (session `20210312`, `exp_group_id=1`): **8,138** movies imported, **8,137** motion-corrected & CTF-estimated (1 corrupted TIFF `20210312_266-9_019.tif` failed in `J4`), 47.87 e⁻/Å².
  - **Total usable preprocessed exposures**: **12,298** (`J5.exposures` + `J6.exposures`).
  - Verified 100% of raw movie paths and metadata slots are readable on disk (ready for future Reference-Based Motion Correction; keep exposure groups 0 and 1 distinct!).
- Visual inspection of audit plots (`p01_audit/p01_scatter_diagnostics.png`, `p01_histograms_J5_vs_J6.png`, `p01_micrographs_outliers.png`):
  - Overall quality is excellent: median CTF fit 3.19 Å, astigmatism max 528 Å, clean isotropic Thon rings.
  - **Key outlier populations discovered**:
    1. **Low relative ice thickness (`< 0.99`, n=386: 48 J5, 338 J6)**: Isolated island separated by a clean gap at `0.990`; visually confirmed to be amorphous carbon support foil exposures (strong carbon diffuse ring in FFT, hole edges) with deceptively good CTF fits (~2.8 Å).
    2. **High relative ice thickness (`> ~1.04`, n=61 above 1.042)**: Crystalline hexagonal ice rings and heavy ice contamination.
    3. **J6 high-intensity vertical-stripe tail (`avg_int > ~35.0 e⁻/px` in J6, n=126)**: Strong vertical gain-artefact stripes and `k_y=0` FFT spike, locked to low rigid motion (`0.9–5 px`). Because J5's normal baseline (`36.87 e⁻/px`) is higher than J6's (`34.58 e⁻/px`), intensity curation must be done **per session** (J5 and J6 separately)!
    4. **Very low intensity outliers (`< ~30 e⁻/px`)**: Grid bars / torn foil edges blocking field of view.
    5. **Poor CTF fit (`> 3.5 Å`, n=248)** and **extreme rigid motion (`> 50 px`, n=103)**.
- **Decision**: No upstream reprocessing needed. Proceed to `task-p03-micrograph-quality-assessment` to inspect boundary micrographs on both sides of all candidate thresholds and run `curate_exposures_v2` per session (J5 and J6) in `mon_e1_arm2m_rep1` (`W22`).

### Step 2: Micrograph Quality Assessment & Curation (`J1196`, `J1201`)
- Inspected 7 boundary micrograph galleries (`p03_curation/p03_01..08_*.png`) and verified CryoSPARC v5.1.2's `average_intensity` = `0.5 * (vmin + vmax)` on background-subtracted micrographs.
- Ran `curate_exposures_v2` separately for each session in `mon_e1_arm2m_rep1` (`W22`):
  - **`J1196`** (input `J5.exposures`, 4,161): **3,955 accepted** (95.05%), 206 rejected. `exp_group_id=0` intact.
  - **`J1201`** (input `J6.exposures`, 8,137): **7,463 accepted** (91.72%), 674 rejected. `exp_group_id=1` intact.
  - **Combined curated stack**: **11,418 / 12,298 (92.84%)**.
- Thresholds applied (data-justified):
  - Native CryoSPARC: `ctf_fit_to_A <= 3.5 Å`, `0.994 <= ice_thickness_rel <= 1.042`, `cs_avg_intensity <= 70`, `df_avg >= 3500 Å`, `df_tilt_normal <= 10°`, `motion_total_pix <= 60 px`.
  - Session-specific `auto_threshold_rejected_idx`: J5 `bg_dmean/36 < 35.5` (6 extra); J6 2D-FFT vertical stripe excess `> 0.05` (caught 49 striped micrographs missed by `cs_avg_intensity <= 70`!) + `bg_dmean/36 > 35.2` + `bg_dmean/36 < 33.0` (77 extra).
- **Decision**: Curated stack is exceptionally clean. Proceed to `task-p04-contamination-and-junk-handling` to run Micrograph Denoiser and Micrograph Junk Detector across all 11,418 curated exposures (using both GPUs).

### Step 3: Micrograph Denoising (`J1202`) & Junk Detection (`J1203`)
- **`J1202`** (`denoise_train`, inputs `J1196.exposures_accepted` + `J1201.exposures_accepted` = **11,418** exposures):
  - Trained `FCN_v5` from scratch on 100 half-micrographs (80 train / 20 val, 200 epochs, `psize_des=3.0` → actual `2.9616 Å/px`, `compute_num_cpus=16`; single-GPU job type). Runtime: 29m 04s.
  - All 11,418 denoised micrographs written; exposure groups intact (`0`: 3,955; `1`: 7,463).
  - Visual check (`p04_denoise_junk/J1202_raw_lpf_vs_denoised.png`): dramatic SNR improvement at both 0.6 µm and 1.6 µm defocus; uniform contrast across defocus and exposure groups.
- **`J1203`** (`junk_detector_v1`, input `J1202.exposures`, all 3 categories enabled, `dilation_radius_A=20`, `soft_pad_width_A=50`; single-GPU job type):
  - Runtime: 2h 13m 35s. All 11,418 exposures annotated (`annotation_blob` + `micrograph_blob_denoised` + `exp_group_id` intact).
  - Junk stats: 99.79% of micrographs have some junk, totaling **3.88% of area** (median 2.69%): Extrinsic ice 3.70%, C/Au support 0.17%, Intrinsic/crystalline ice 0.01%. Visual overlays (`J1203_junk_mask_overlays.png`) are razor-sharp.
- **Operational note (`MON-001`)**: Acknowledged external monitor note. Going forward, always use 2 GPUs on multi-GPU jobs and parallelize independent work / split batches whenever a job type is single-GPU only.
- **Decision**: Proceed to `task-p05-particle-picking` for 200-micrograph random subset → denoised Blob Picking → junk rejection (30 Å) → Inspect Picks thresholding to prepare blob picks for 2D template generation.

### Step 4: 200-Micrograph Subset Blob Picking (`J1221`–`J1224`)
- **`J1221`** (`exposure_sets`, input `J1203.exposures`): random 200-micrograph subset (`split_0`: 76 Group 0, 124 Group 1; defocus 0.38–2.10 µm).
- **`J1222`** (`blob_picker_gpu`, `use_denoised=true`, diameter `100–130 Å`, `min_distance=1.0`): **194,256** raw blob picks (~971/mic).
- **`J1223`** (`junk_detector_v1`, `min_dist=30.0 Å`, reusing `J1203` masks): **185,927** accepted (95.71%), 8,329 rejected.
- **`J1224`** (`inspect_picks_v2`, `calibrate_ncc=true`, `calibrate_pow=true`, `ncc_score_thresh=0.35`, `lpower_thresh_min=28.0`, `lpower_thresh_max=74.0`): **152,383** clean blob picks (81.96%, median 784/mic; balanced 82.3% Group 0 vs 81.7% Group 1).
- Visually verified `p05_blob_picks/final_01_J1224_ncc_power_thresholds.png` and `final_02_J1224_pick_overlays_full_and_zoom.png`: green picks cleanly center on GPCR-micelle particles while red picks reject empty ice and small black ice specks.
- **Decision**: Proceed to `task-p06-particle-extraction-and-box-size` to extract `J1224.particles` at 256 px Fourier-cropped to 64 px (16-bit float) for 2D template generation.

### Step 5: Blob-Pick Particle Extraction (`J1229`)
- **`J1229`** (`extract_micrographs_multi`, 2 GPUs, 70 s): extracted `J1224.particles` (152,383) from `J1224.micrographs` (200) with `box_size_pix=256` (233 Å), `bin_size_pix=64` (3.64 Å/px), `output_f16=true`.
- Output: **136,759** particles (10.25% edge-rejected; 51,469 Group 0, 85,290 Group 1; 0 NaNs/Infs; verified bright-on-dark contrast polarity).
- **Decision**: Proceed to `task-p07-2d-classification` for 100-class 2D Classification (`class_2D_new`) to produce diverse intact-complex 2D templates (including rare top views) and good vs junk particle subsets for 3D Ab-Initio initial models.

### Step 6: 2D Classification & Template Selection (`J1231`, `J1232`)
- **`J1231`** (`class_2D_new`, 2 GPUs, 5m 55s): 100 classes on `J1229.particles` (136,759), `class2D_max_res=12.0 Å`, `class2D_sigma_init_factor=1.0`, circular mask `160/180 Å`, `class2D_zp_factor=1.0`.
- Visually reviewed `p07_blob_2d/annotated_selection_10x10.png` and `zoomed_category_comparison.png`: transmembrane helices inside the ovoid micelle and asymmetric G-protein/scFv16 lobe are remarkably sharp.
- **`J1232`** (`select_2D`): selected **21** clean, centered, neighbor-free intact-complex classes (**48,080 particles**, 35.16%):
  - 12 crisp side views (`30, 60, 4, 73, 79, 35, 83, 89, 57, 21, 46, 37`; 34,686 ptcls)
  - 4 tilted/oblique views (`52, 45, 41, 75`; 9,536 ptcls)
  - 5 rare top/steep-tilted distorted-ellipse views (`91, 28, 92, 12, 19`; 3,858 ptcls)
  - Excluded 79 classes (`J1232.particles_excluded`: **88,679** dissociated G-protein, empty micelles, doublets, ice/artifacts, noisy blobs).
- **Decision**: Launch TWO parallel branches across both H200 GPUs:
  1. `task-p05-particle-picking`: Full-dataset Template Picking (`170 Å` diameter on all 11,418 denoised micrographs in `J1203.exposures` with `J1232.templates_selected`) → `junk_detector_v1` (30 Å) → visually verified `inspect_picks_v2`.
  2. `task-p08-initial-models-and-3d-junk-removal`: 1-class good Ab-Initio on `J1232.particles_selected` + 5-class decoy Ab-Initio on `J1232.particles_excluded` to prepare clean 3D cleaning volumes.

### Step 7: Initial 3D Good & Decoy Ab-Initio Models (`J1234`, `J1235`)
- **`J1234`** (`homo_abinit`, 1 class, C1, all 48,080 particles from `J1232.particles_selected`, 2m 30s): textbook intact MRGPRX2–Gq–scFv16 volume (`volume_class_0`, 387.6 kÅ³) showing smooth ovoid detergent micelle enclosing receptor TMD helices + protruding Gαq/Gβγ/scFv16 lobes and full viewing-direction coverage.
- **`J1235`** (`homo_abinit`, 5 classes, C1, all 88,679 particles from `J1232.particles_excluded`, 16m 09s): visually verified all 5 decoys (`p08_abinitio/all6_chimerax_isosurfaces_matched_0p12.png`):
  - `c0` (14,472, 16.3%): amorphous fragmented noise blob
  - `c1` (27,283, 30.8%): hollow empty detergent micelle (zero G-protein protrusion)
  - `c2` (16,621, 18.7%): compact dissociated globular fragment
  - `c3` (14,416, 16.3%): porous amorphous junk
  - `c4` (15,887, 17.9%): oblate partial-micelle/disc junk
  - None resemble an intact GPCR complex; all 5 will serve as decoys in Round 1 Heterogeneous Refinement.
- Waiting on parallel `task-p05` full-dataset Template Picking + 30 Å Junk Rejection + Inspect Picks across all 11,418 exposures.

### Step 8: Full-Dataset Template Picking, Junk Rejection & Inspect Picks (`J1233`, `J1243`, `J1244`)
- **`J1233`** (`template_picker_gpu`, 70m 34s): `J1203.exposures` (11,418) + `J1232.templates_selected` (21), `diameter=170 Å`, `use_denoised=true`, `min_distance=0.5` (85 Å) → **13,998,279** raw picks (1,226.0/mic).
- **`J1243`** (`junk_detector_v1`, 19m 44s): `min_dist=30.0 Å` reusing `J1203` masks → **13,514,392** accepted (96.54%), 483,887 rejected.
- **`J1244`** (`inspect_picks_v2`, 8m 22s): calibrated `ncc_score_thresh=0.20`, `lpower_thresh_min=40.0`, `lpower_thresh_max=100.0` → **11,513,323** accepted picks (85.19% of `J1243`, 1,008.3/mic; Group 0: 3,974,515 [84.63%], Group 1: 7,538,808 [85.49%]).
- **Decision**: Proceed to `task-p06-particle-extraction-and-box-size` to extract all 11.51M picks at `box_size_pix=256`, `bin_size_pix=64` (3.64 Å/px), `output_f16=true` on 2 GPUs, followed by multi-round Heterogeneous Refinement 3D cleaning.

### Step 9: Full-Dataset Binned Extraction (`J1245`)
- **`J1245`** (`extract_micrographs_multi`, 2 GPUs, 1h 04m 08s): extracted `J1244.particles` (11,513,323) from `J1244.micrographs` (11,418) with `box_size_pix=256`, `bin_size_pix=64` (`3.64 Å/px`), `output_f16=true` (79 GiB total).
- Output: **10,318,576** particles across all 11,418 micrographs (0 incomplete; 10.38% edge-rejected; Group 0: 3,565,150, Group 1: 6,753,426; verified 0 NaNs/Infs and bright-on-dark polarity).
- **Decision**: Continue with `task-p08-initial-models-and-3d-junk-removal` for iterative 3D Heterogeneous Refinement cleaning (`refine_box_size=64`) using `J1234.volume_class_0` (good) + `J1235.volume_class_0..4` (5 decoys), regenerating fresh volumes via 5-class Ab-Initio after Round 1, and iterating until convergence (~90–95% in best intact GPCR class).

### Step 10: Multi-Round 3D Heterogeneous Refinement Cleaning (`J1257`–`J1279`)
- Because `hetero_refine` is single-GPU in v5.1.2, split `J1245.particles` (10,318,576) randomly 50/50 (`J1258`) and ran each HetRef round in parallel across both H200 GPUs (`multirefine_N=64`, `C1`, `compute_use_ssd=true`):
  - **Round 1 (`J1257` + `J1259`, 3h 42m)**: vs `J1234.c0` + 5 decoys (`J1235.c0–4`) → kept `class_0`: `2,517,716` (`48.8%`) + `2,513,762` (`48.7%`) = **5,031,478** (`48.76%`). Empty-micelle decoy `c2` absorbed 1.46M empty micelles.
  - **Post-R1 5-Class Ab-Initio (`J1268` 50k random subset → `J1269`, 13m 51s)**: `class_2` (`52.4%`) ultra-sharp intact GPCR + 4 fresh decoys (`c0, c1, c3, c4`).
  - **Round 2 (`J1270` + `J1271`, 1h 37m)**: vs 5 fresh `J1269` volumes → kept `class_0`: `1,696,555` (`67.4%`) + `1,699,733` (`67.6%`) = **3,396,288** (`67.50%`).
  - **Round 3 (`J1275` + `J1276`, 1h 00m)**: vs same 5 `J1269` volumes → kept `class_0`: `1,589,482` (`93.7%`) + `1,587,691` (`93.4%`) = **3,177,173** (**93.55%** convergence; half-map Pearson `r = 0.9973`).
  - **Combined (`J1279`)**: `J1279.split_0` = **3,177,173** clean particles (Group 0: 1,154,809 [36.35%], Group 1: 2,022,364 [63.65%]; full spherical orientation coverage with **272,303** rare top/polar views `|el| >= 60°` = 8.57%).
- Visually confirmed `p08_hetref_clean/final_cleaning_verification_summary.png` and `R3a_J1275_chimerax_p985.png`.
- **Decision**: Proceed to `task-p06-particle-extraction-and-box-size` for Remove Duplicate Particles (`50 Å`) + re-centered high-resolution re-extraction (`box_size_pix=320`, `bin_size_pix=256` → `1.1375 Å/px`, `output_f16=true`, 2 GPUs), then initial consensus Non-Uniform Refinement.

### Step 11: Duplicate Removal (`J1280`) & High-Res Re-Extraction (`J1281`)
- **`J1280`** (`remove_duplicate_particles`, 64 s): `min_dist_A=50.0` with `alignments3D` shifts on `J1279.split_0` (3,177,173) → **3,177,159** kept (only 14 duplicates removed because template picking enforced `85 Å` min distance and 64 px HetRef shifts were bounded at ≤24.1 Å; will re-check duplicates after high-res alignment!).
- **`J1281`** (`extract_micrographs_multi`, 2 GPUs, 1h 14m 30s): re-centered extraction (`recenter_using_shifts=true`) from `J1244.micrographs` (11,418) at `box_size_pix=320` (`291.2 Å`), Fourier-cropped to `bin_size_pix=256` (`1.1375 Å/px`, Nyquist `2.275 Å`), `output_f16=true` (380 GiB; fits comfortably in 945 GiB `/scratch` SSD cache).
- Output: **3,104,953** particles (2.27% incremental edge rejection; Group 0: 1,127,601, Group 1: 1,977,352; verified re-centering reduced median shift from `11.06 Å` → `0.36 Å`; 0 NaNs/Infs).
- **Decision**: Proceed to `task-p09-consensus-refinement` for initial Consensus Non-Uniform Refinement (with per-particle scale minimization ON and dynamic mask start = `1 Å`, plus optional parallel default dynamic-mask comparison if `nonuniform_refine_new` is single-GPU) and Orientation Diagnostics (`cFAR`, `SCF`).

### Step 12: Initial Consensus NU-Refinement & A/B Dynamic-Mask Control (`J1282`–`J1285`)
- Ran two parallel single-GPU `nonuniform_refine_new` jobs on `J1281.particles` (3,104,953) + `J1275.volume_class_0` (sharing `/scratch` SSD cache):
  - **`J1282` (Primary, `refine_dynamic_mask_start_res=1.0`, `refine_scale_min=true`, 64.2 min)**: kept **3,092,492** (0.40% rejected). GSFSC = **2.89 Å** auto-tight corrected (**2.866 Å** res-mask, **3.137 Å** no-mask), auto B = `-150.5 Å²`. Orientation Diagnostics **`J1284`**: **cFAR = 0.694** (2.59–3.02 Å), **SCF\* = 0.827** (0.00% empty bins).
  - **`J1283` (A/B Control, default `refine_dynamic_mask_start_res=12.0`, 56.2 min)**: kept 3,033,358 (2.31% rejected, 5.7× higher rejection; `p95` shift 22.3 Å vs 12.3 Å due to dynamic mask clipping the detergent micelle). GSFSC = 2.91 Å corrected, **`J1285`** cFAR = 0.685.
- **Handedness check (`J1282`)**: Quantitative poly-Ala α-helix fit confirmed **correct right-handed hand** (`corr = 0.6903`, `overlap = 599.7` vs z-flipped `0.3710`, `154.8`). No hand flip needed.
- **Visual & Stack Diagnostics**:
  - Unsharpened `J1282` map shows continuous 7TM helices in a smooth micelle + crisp Gαq/Gβγ/scFv16; auto-sharpening (`B = −150.5 Å²`) fragments the flexible MRGPRX2 TMD as expected.
  - Per-particle scale (`alignments3D/alpha`): median `1.000`, std `0.147`, subtle low-scale left shoulder around `0.75–0.88`; `J1284_scale_vs_view.png` shows antipodal patches (`az ≈ ±π/2, el ≈ ±π/8`) have slightly lower mean scale (~0.85) while rare polar/top views have normal scale (~0.95–1.05).
  - Refined shifts: median `1.18 Å`, `p95 = 12.25 Å`, `6.0% > 10 Å`, `2.3% > 20 Å`; post-shift `<50 Å` duplicates negligible (0.011%, 170 pairs).
- **Decision**: Carry `J1282.particles` (3,092,492) & `J1282.volume` forward into `task-p10-particle-stack-quality-and-orientation-balance` for orientation rebalancing (by `alignments3D/alpha`), data-driven per-particle scale + shift/quality curation (testing candidate cuts carefully without creating a hole in the `az ≈ ±π/2` views!), and a verified curated Consensus NU-Refinement + Orientation Diagnostics.

### Step 13: Particle Stack Curation, Orientation Rebalancing & Curated Consensus NU-Refinement (`J1286`–`J1325`)
- Deep diagnostics on `J1282` (`3,092,492` ptcls):
  - `shift > 15 Å` tail (3.89%) is clearly misaligned low-SNR junk (median `alpha=0.79`, 50% lower `cross_cor`).
  - `az ≈ ±π/2` patches have lower mean `alpha` (~0.85) due to BOTH 3.8× higher junk-shift attraction AND ~10% intrinsic geometric contrast difference; naive `rebalance_3D -> global alpha > 0.90` depleted those patches and crashed `SCF*` (`0.895 -> 0.810 / 0.770`).
- Benchmarked 5 curation strategies (Candidates A–E) via `homo_reconstruct` + masked/unmasked Orientation Diagnostics, then ran parallel Curated Consensus NU-Refinements on top candidates `J1319` (Cand E) and `J1320` (Cand D):
  - **`J1319` (Cand E — Winner)**: `J1298` (`view_norm_alpha > 0.90 & shift < 15 Å`, 2,320,090) → `J1299` (`rebalance_3D` 75th pct by `alpha`, 1,754,717) → `J1319` (`nonuniform_refine_new`, `dynamic_mask_start_res=1.0`, `refine_scale_min=true`, 34.0 min): **1,754,420 accepted** (`0.017%` rejected; Group 0: 40.0%, Group 1: 60.0%).
  - **Metrics vs `J1282`**: GSFSC essentially unchanged (**2.90 Å** auto-tight corrected, **2.855 Å** uncorrected [identical], unsharpened TMD SNR `50.87 → 52.58`), while orientation sampling surged (`J1322`/`J1323`): **masked cFAR `0.694 → 0.750`**, **unmasked cFAR `0.654 → 0.725`**, **SCF\* `0.827 → 0.888`** (0.00% empty bins, 192-bin `max/min` ratio `41.9× → 16.9×`, `1,833` particles preserved in sparsest `az ≈ ±π/2` patch; `shift > 15 Å` cut from `3.89% → 0.32%`).
- **Decision**: Carry **`J1319`** (`1,754,420` curated particles) into `task-p11-ctf-refinement-and-aberrations` for parallel A/B Global CTF Refinement (Tilt+Trefoil+AnisoMag vs +Tetrafoil+Cs), Local CTF test, and post-CTF Consensus NU-Refinement.

### Step 14: Global & Local CTF Refinement and Post-CTF Consensus NU-Refinement (`J1326`–`J1341`)
- Parallel A/B Global CTF Refinement (`J1326` Tilt+Trefoil+AnisoMag vs `J1327` +Tetrafoil+Cs, per exposure group `0` & `1`), validated via parallel `homo_reconstruct` (`J1328` vs `J1329` vs `J1331` baseline):
  - Baseline `J1331`: `2.86 Å` (`2.875 Å` common mask, `B = -137.2 Å²`).
  - `J1328` (GCTF-A): `2.83 Å` (`2.835 Å` common mask, `B = -135.2 Å²`).
  - **`J1329` (GCTF-B — Winner)**: **`2.62 Å`** (`2.633 Å` common mask, **`+0.20 Å` over GCTF-A**, `B = -122.9 Å²`). Both exposure groups independently converged to `Cs ≈ 3.136 mm` (agreeing within `0.004 mm` across sessions!), with large beam tilt (`~0.30 mrad`) in Group 1.
- Tested Local CTF Refinement (`J1330`, `std(Δdf) = 102 Å`, classic small-particle side-minima ripples) and ran parallel Post-CTF Consensus NU-Refinements:
  - **`J1334` (Global-only + on-the-fly Tilt/Trefoil/Tetrafoil/Cs, NO iterative aniso-mag, NO local defocus — WINNER, 10 iters, 117.7 min)**: **1,754,030** particles (Group 0: `701,584`, Group 1: `1,052,446`), GSFSC = **`2.54 Å`** auto-tight corrected (`2.522 Å` common mask, `2.936 Å` unmasked; **`+0.36 Å` over `J1319`**), MRGPRX2 TMD-only FSC (`z<126`) = **`2.679 Å`** (`+0.231 Å` gain), Guinier **`B = −109.9 Å²`** (`31.5 Å²` sharper). Orientation Diagnostics (`J1340`/`J1341`): masked **`cFAR = 0.636`**, **`SCF* = 0.897`**, directional cFSC **`2.35–2.76 Å`** (best directions approaching `2.275 Å` Nyquist!); unmasked `cFAR = 0.695`, `SCF* = 0.886`.
  - `J1336` (Global + Local defocus, 8 iters): `2.62 Å` corrected (`2.733 Å` TMD) — conclusively worse than `J1334` across every high-res metric; Local CTF dropped.
- Visually confirmed dramatic side-chain, β-strand, carbonyl, and MRGPRX2 TMD helix/pocket sharpening in `p11_ctf/p11_chimerax_J1319_vs_J1334.png`.
- **Decision**: Proceed to `task-p12-per-particle-motion-and-dose-weighting` for two-session parallel Reference-Based Motion Correction (split by exposure group: `50.74` vs `47.87 e⁻/Å²`), carefully inspecting and correcting any spurious late-frame empirical dose-weight rebound, extracting **unbinned `320 × 320 px` (`0.91 Å/px`, Nyquist `1.82 Å`, float16 ~335 GiB)** to eliminate Nyquist clipping, followed by Post-RBMC Consensus NU-Refinement + Orientation Diagnostics + Local Resolution Estimation.

### Step 15: Two-Session Reference-Based Motion Correction & Post-RBMC Consensus NU-Refinement (`J1344`–`J1392`)
- Split `J1334.particles` cleanly by exposure group (`J1345`: 701,584 Group 0 [`50.74 e⁻/Å²`]; `J1346`: 1,052,446 Group 1 [`47.87 e⁻/Å²`]) and ran 3-stage RBMC in parallel across both H200 GPUs:
  - **Stage 1 Hyperparameters**: `J1344` (Group 0: `h1=6.3103e-3, h2=500, h3=3.7268e-2`), `J1347` (Group 1: `h1=5.4929e-3, h2=500, h3=5.4929e-3`).
  - **Stage 2a Default Empirical Dose Weights (`J1352`, `J1354`)**: Confirmed severe spurious high-frequency rebound in late frames 50–60 (`max=42.2` / `56.1`) in BOTH sessions.
  - **Stage 2b Fixed Dose Weights (`J1353`, `J1355`, spatial prior `override_h1 = 1/5`th)**: Completely eliminated late-frame rebound (`f55–59 = 0.0000` in both sessions; clean monotonic high-frequency decay in `p12_rbmc/p12_doseweights_default_vs_fixed.png`).
  - **Stage 3 Full RBMC + Unbinned `320 px` (`0.91 Å/px`, float16) Extraction (`J1356`, `J1357`)**: Restored ORIGINAL motion hyperparameters (`J1344`/`J1347`) + FIXED dose weights (`J1353`/`J1355`) → `701,356 + 1,052,095 = 1,753,451` particles (`99.97%` kept, 338 GB, 100% of `J1334` CTF aberrations & `anisomag` preserved).
- **Post-RBMC Consensus NU-Refinement (`J1383`, 1h 42m, 8 iters, on-the-fly Global CTF Tilt/Tref/Tetra/Cs)**:
  - **1,752,085** accepted particles → **`2.28 Å` GSFSC** (`+0.26 Å` over `J1334`, smashing the old `2.275 Å` Nyquist limit and beating the v4.7 case study's `2.41 Å` by `0.13 Å`!), **`2.289 Å`** common physical mask, **`2.771 Å`** unmasked, Guinier **`B = −95.3 Å²`** (`−14.6 Å²` sharper).
  - **MRGPRX2 TMD-only FSC (`z < 157.5`)**: **`2.617 Å`** (`2.927 Å` at `FSC=0.5`, `+0.209 Å` gain at 0.5).
  - **Orientation Diagnostics (`J1390`/`J1391`)**: Masked `cFAR = 0.63`, `SCF* = 0.89`, directional cFSC **`2.10–2.47 Å`** (mean `2.27 Å`); Unmasked `cFAR = 0.67`, `SCF* = 0.89`.
  - **Local Resolution (`J1392`)**: Median **`2.19 Å`** overall — strong gradient from G-protein/scFv16 core (**`2.13 Å`**) → MRGPRX2 TMD (**`2.37 Å`**) → extracellular cortistatin-14 binding pocket (**`2.53 Å`**, up to `3.63 Å` at flexible loops).
- **Decision**: Proceed to `task-p13-focused-refinement-of-the-receptor` to build a visually verified MRGPRX2 TMD + ligand soft mask directly from `J1383` (excluding bulk G-protein and most of the micelle) and run parallel focused Local Refinement variants on both H200 GPUs (checking rigorously for zero radial overfitting artefacts and maximizing TMD + cortistatin-14 pocket quality).

### Step 16: Focused Local Refinement of MRGPRX2 Receptor & Cortistatin-14 Pocket (`J1393`–`J1414`)
- Built and visually verified three `320³` (`0.91 Å/px`) masks directly from `J1383` using its tilted membrane-normal cutting plane (`plane_val = z + 0.55*(y−160) − 0.12*(x−160)`), closing and extending ~8 Å over the shallow extracellular cortistatin-14 pocket mouth while excluding ~87% of the detergent micelle belt:
  - **`J1393`** (`Mask_TMD_Tight`, Mask A, ~35–40 kDa, dilate 4 px + soft cosine pad 20 px)
  - **`J1395`** (`Mask_TMD_PlusNeck`, Mask B, ~49 kDa incl. Gα α5 neck)
  - **`J1396`** (`Mask_FSC_ReceptorLigand`, strict Receptor+Ligand evaluation FSC mask with **0.29% G-protein**)
- Ran parallel `new_local_refine` jobs on `J1383.particles` (1,752,085) + `J1383.volume` (`C1`, pose/shift Gaussian priors ON `3°/2 Å`, search `10°/5 Å`, recenter each iter, `refine_res_init=4.5 Å`, NU-regularization ON):
  - **`J1394` (`LocalRef-A`, Mask A, 1h 47m — WINNER)**: Clean Receptor+Ligand GSFSC (`J1396`) = **`2.59 Å`** (`+0.08 Å` vs `J1383` `2.67 Å`, beating `J1397` `2.64 Å` and v4.7 case study `2.69 Å`!). Local Resolution (`J1410`): full receptor median **`2.56 Å`** (vs `2.76 Å` in `J1383`), 7TM bundle **`2.50 Å`** (vs `2.69 Å`), **EC cortistatin-14 pocket `2.73 Å`** (vs `2.96 Å` — **`+0.20 Å` median gain across 85% of pocket voxels!**). Orientation Diagnostics (`J1413`): `cFAR = 0.490`, `SCF* = 0.887` (best of all 3).
  - **`J1397` (`LocalRef-B`, Mask B, 1h 50m)**: Clean Receptor+Ligand GSFSC `2.64 Å`, EC pocket median `2.89 Å` (partial G-protein pull).
- **Overfitting & Pocket Visual Audit**: **100% CLEAN — ZERO radial streaks/plates** in slices or low-contour ChimeraX renders. In `J1394` unsharpened, clear continuous cortistatin-14 density bridges the shallow EC pocket entrance (`z = 106–114`), whereas sharpening (`B = −55 Å²`) keeps surrounding 7TM pocket walls sharp while fragmenting the entrance peptide density — diagnostic of **conformational/occupancy heterogeneity at the ligand site**.
- **Decision**: Adopt **`J1394`** (`J1394.particles` + `J1394.volume`) and proceed to `task-p14-ligand-site-heterogeneity` for parallel Focused 3D Classification (no alignment) of the cortistatin-14 binding site, full-sampling class reconstructions, quantitative pocket clustering & difference-map analysis, and pooled reconstructions of all distinct binding states.

### Step 17: Focused 3D Classification of the Cortistatin-14 Binding Site (`J1416`–`J1450`)
- Built two 25°-tilted soft ellipsoidal focus masks strictly over the MRGPRX2 extracellular orthosteric pocket (`x=152–180, y=140–162, z=102–118`, 100% inside `J1393`): **`J1416`** (`23.1 Å` core, Primary) and **`J1417`** (`29.2 Å` core, Wide).
- Ran **two parallel 10-class `class_3D` (no alignment)** jobs across both H200 GPUs on `J1394.particles` (`1,752,085` ptcls; `filter_res=3.5 Å`, `class_similarity=0.0`, `oem_lr_init=1.0`, `oem_batch_size=20000/class`, `init_mode=simple`):
  - **`J1418`** (Run 1, `J1416`, 97.5 min, mean `ESS=2.765`) → full `320³` reconstruction **`J1433`**.
  - **`J1419`** (Run 2, `J1417`, 97.5 min, mean `ESS=2.675` — sharper assignment & eliminated mild small-mask edge amplification!) → full `320³` reconstruction **`J1434`**.
  - **Strong Cross-Run Reproducibility**: `χ² = 278,578` (`14×` selectivity between opposite states; `A-C6 ↔ B-C8` `2.38×` overlap & `r = +0.463` vs `B-C3` `0.17×` & `r = −0.389`).
- Reconstructed **4 exhaustive pooled states (`J1435`–`J1438`)** AND **3 pure ordered conformational states (`J1439`–`J1441`)** at full `320³` (`0.91 Å/px`) via `homo_reconstruct` + `local_resolution` (`J1444`–`J1450`, inside clean Receptor+Ligand mask `J1396`):
  - **`J1439` (Pure `B-C8`, `170,424` ptcls, 9.7%)**: *Deep-Seated Compact Cyclic Core* — **`2.81 Å`** Receptor+Ligand GSFSC, **`3.02 Å`** EC pocket / **`3.05 Å`** inner peptide LocRes (`−0.21 Å` gain over `J1394`!), `2.74×` parent occupancy (`Occ=108`).
  - **`J1440` (Pure `B-C9`, `175,520` ptcls, 10.0%)**: *Upper-Mouth Closed Circular Ring* — **`2.79 Å`** GSFSC, **`3.02 Å`** EC / **`3.05 Å`** peptide LocRes, `2.65×` occupancy (`Occ=104`); unmistakable closed circular O-ring/torus with crisp central aperture (disulfide-intact cyclic cortistatin-14).
  - **`J1441` (Pure `B-C3`, `181,114` ptcls, 10.3%)**: *Elevated Linear-Extended Bridge* — **`2.79 Å`** GSFSC, **`3.07 Å`** EC / **`3.11 Å`** peptide LocRes, `2.41×` occupancy (`Occ=95`); solid linear bar bridging straight across the upper pocket mouth (TCEP-reduced linear cortistatin-14).
  - **Exhaustive 4-State Pooled Partition (100% of 1,751,945 particles)**:
    - **`J1435`** (Pool 1: Compact Cyclic `C4+C5+C8`, `516,238`, 29.5%): **`2.69 Å`** GSFSC, `Occ=70`
    - **`J1436`** (Pool 2: Upper-Pocket Arched/Extended `C3+C9`, `356,634`, 20.4%): **`2.74 Å`** GSFSC, `3.07 Å` EC / `3.16 Å` peptide LocRes, `Occ=78`
    - **`J1437`** (Pool 3: Partly Ordered `C1+C2`, `346,960`, 19.8%): **`2.71 Å`** GSFSC, `Occ=62`
    - **`J1438`** (Pool 4: Poorly Ordered/Apo-like `C0+C6+C7`, `532,113`, 30.4%): **`2.69 Å`** GSFSC, `Occ=45`
- Visually verified `final_ordered_states_spotlight_3D.png`, `final_4pooled_states_3D_comparison.png`, and `pooled_states_fsc_and_metrics.png`: peptide-band (`3.3–4.5 Å`) FSC leaps by `+0.15–0.19` units above parent `J1394` with zero overfitting.
- **Decision**: Proceed to `task-p15-masks-and-resolution-assessment` for FSC mask optimization and official CryoSPARC `validation_fsc` + `orientation_diagnostics` across all final deliverable maps (`J1383`, `J1394`, `J1435`–`J1441`), then `task-p16-sharpening-model-building-and-interpretation` for sharpening optimization, interpretation, and final deliverables assembly.

### Step 18: FSC Mask Optimization, Official Validation (FSC) & Orientation Diagnostics (`J1451`–`J1469`)
- **Critical Mask Audit**: Auditing `J1396` against the separated peptide states revealed it clipped `14.0%` of `J1440`'s upper-mouth circular ring and `9.4%` of `J1441`'s linear bridge. Built and imported optimized Receptor+Ligand FSC Mask **`J1452`** (`Mask_FSC_ReceptorLigand_Opt.mrc`, `plane_val <= 151.0`, `5 px` dilate, `16 px` raised-cosine soft pad):
  - **`100.00%` peptide coverage (`min_mask = 1.0000`)** inside `mask >= 0.99` across ALL states (`J1394`, `J1439`, `J1440`, `J1441`).
  - **`0.000%` G-protein core** inside `mask >= 0.99` (`0.304%` inside `>= 0.50`) and **>2× reduced** phase-randomization ringing.
- **Official CryoSPARC `validation` (noise-substituted `0.143`) & `orientation_diagnostics` (`J1451`–`J1469`)**:
  - `J1383` Full-Complex Consensus: **`2.28 Å`** (`J1451` on `mask_fsc_auto`; **`2.68 Å`** on `J1452` via `J1453`).
  - `J1394` LocalRef Receptor+Ligand: **`2.63 Å`** (`J1454`), `cFAR = 0.504`, `SCF* = 0.893` (`J1469`).
  - `J1439` Pure `B-C8` (Deep-Seated Cyclic Core, `170k`): **`2.84 Å`** (`J1455`), Inner Peptide LocRes **`3.06 Å`** (`−0.35 Å` vs `J1394`), `cFAR = 0.581`, `SCF* = 0.893` (`J1462`).
  - `J1440` Pure `B-C9` (Upper-Mouth Closed Circular Ring, `176k`): **`2.81 Å`** (`J1456`), Inner Peptide LocRes **`3.05 Å`** (`−0.36 Å` vs `J1394`), `cFAR = 0.578`, `SCF* = 0.890` (`J1463`).
  - `J1441` Pure `B-C3` (Elevated Linear-Extended Bridge, `181k`): **`2.83 Å`** (`J1457`), Inner Peptide LocRes **`3.10 Å`** (`−0.31 Å` vs `J1394`), `cFAR = 0.574`, `SCF* = 0.885` (`J1464`).
  - Exhaustive 4-State Pools (`J1458`–`J1461`, `J1465`–`J1468`): `J1435` (`2.70 Å`, `SCF*=0.889`), `J1436` (`2.76 Å`, `SCF*=0.884`), `J1437` (`2.77 Å`, `SCF*=0.889`), `J1438` (`2.70 Å`, `SCF*=0.891`).
  - **Zero view-sorting bias**: `0.00%` empty Fourier bins across every state (`SCF* = 0.884–0.893`).
- **Decision**: Proceed to `task-p16-sharpening-model-building-and-interpretation` to optimize sharpening (CryoSPARC manual B-factor sweep + local filtering + half-map-audited DeepEMhancer/EMReady check) and produce the final structural interpretation of all cortistatin-14 binding states, then assemble final deliverables.

### Step 19: Sharpening Optimization, Half-Map Faithfulness Audit & Structural Interpretation (`J1470`–`J1482`)
- **Manual Global B-Factor Sweep**: Auto-sharpening (`B = −88.3` to `−102.1 Å²`) over-sharpened and fragmented cortistatin-14 (`Pep SNR` cut in half, solvent noise up ~250×). Optimal CryoSPARC `sharpen` B-factors (verified visually & quantitatively in `p16_sharpening/p16_bfactor_sweep_comparison.png`):
  - **`B = −50.0 Å²`** for all conformational state maps (`J1472` [`J1439`], `J1470` [`J1440`], `J1473` [`J1441`], `J1475` [`J1435`], `J1476` [`J1436`], `J1477` [`J1437`], `J1478` [`J1438`]).
  - **`B = −55.0 Å²`** for Locally Refined Receptor+Ligand Consensus (`J1474` [`J1394`]).
  - **`B = −60.0 Å²`** for Full-Complex Consensus (`J1479` [`J1383`]).
- **Local-Resolution Filtering**: Ran CryoSPARC `local_filter` (`localfilter_use_mask=false`) for `J1394` (`J1482`), `J1439` (`J1480`), `J1440` (`J1471`), and `J1441` (`J1481`).
- **Gold-Standard Half-Map Faithfulness Audit (`p16_halfmap_reproducibility_audit.png`, `p16_postprocessing_faithfulness_comparison.png`)**:
  - Independent Half-A vs Half-B (`B = −50 Å²`, `3.0 Å` filter) strictly inside the isolated inner peptide cavity yielded diagonal `CC_half = 0.724` (`J1439`), `0.746` (`J1440`), `0.747` (`J1441`) vs off-diagonal cross-state `0.197–0.459`, proving every conformational feature (closed O-ring in `J1440`, compact deep cyclic core in `J1439`, linear bridge in `J1441`) is independently reproduced in both half maps!
  - Quantitative post-processing audit: **CryoSPARC Manual-B (`0.00%` hallucination, `Dice=0.762`) and Local Filter (`0.00%` hallucination, `Dice=0.774`)** are the primary scientifically rigorous maps. DeepEMhancer (`highRes`) showed `0.00%` hallucination but erased `35.5%` of real half-map-confirmed peptide voxels; EMReady (`v1.3`) reshaped flexible peptide segments and introduced `0.57–1.81%` false-positive connections in empty pocket void (excluded from primary deliverables).
- **Structural Interpretation (`p16_structural_interpretation_panel.png`)**:
  - **Conserved Deep Anchor (`z = 109–117`)**: High inter-state correlation (`CC = 0.44–0.62`), consistent with the shared N-terminal anchor of cortistatin-14 at the orthosteric pocket floor.
  - **Diverging Upper EC Mouth (`z = 101–108`)**: Inter-state correlation drops 3×–5× (`J1440 vs J1441 CC = 0.13`) as the solvent-exposed C-terminal/disulfide region splits into coexisting **disulfide-intact cyclic** (`J1440` closed O-ring; `J1439` deep-seated compact cyclic, `1.29 Å` deeper) and **TCEP-reduced linear** (`J1441` elevated extended bar) binding poses, alongside partly ordered (`J1437`) and poorly ordered/apo-like (`J1438`) states.
- **No atomic model built**: No external PDB template (no web access), and the brief explicitly marks modeling optional; all map-based structural claims are directly supported by gold-standard half maps and `2.28–2.84 Å` density.

### Step 20: Final Deliverables Packaging
- Assembled all 9 final maps (`J1383`, `J1394`, pure ordered states `J1439`/`J1440`/`J1441`, and exhaustive 4-state pools `J1435`–`J1438`) with unsharpened maps, Half-Map A & B, optimal CryoSPARC Manual-B sharpened maps, Local-Filtered maps (for `J1394` & `J1439`–`J1441`), Local Resolution maps, all refinement/classification/FSC masks, official CryoSPARC `validation` FSC curves/CSV tables, validation summary tables, key publication figures, `README.md`, and `route.md` under `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e1_arm2m_rep1/deliverables/`.
- Finalized `notebook.md` and created `/mnt/diffuse-shared/agentic_EM/EXPT_MON/runs/e1_arm2m_rep1/DONE`.



















