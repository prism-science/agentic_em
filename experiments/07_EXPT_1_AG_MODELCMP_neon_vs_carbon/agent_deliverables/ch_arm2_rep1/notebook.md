# Cryo-EM Processing Lab Notebook — EMPIAR-10853 (MRGPRX2–Gq–cortistatin-14)

- **Project**: CryoSPARC `P4`
- **Read-only preprocessing workspace**: `W1` (`preprocessing`)
- **Active processing workspace**: `mc_ch_arm2_rep1` (lane: `mc_ch2`, 2 × NVIDIA H200 141 GB GPUs, 24 CPU cores, 240 GiB RAM)
- **Server work directory**: `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG_MODELCMP/runs/ch_arm2_rep1`
- **Primary scientific objective**: Produce the best possible cryo-EM map(s) of the cortistatin-14 peptide binding site on the human MRGPRX2 receptor (complexed with chimeric Gs–mini-Gq, Gβ1, Gγ2, and scFv16; ~140 kDa, C1 symmetry), separating multiple ligand binding states if present, with full deliverables (unsharpened maps, half-maps, refinement and FSC masks covering the peptide site, FSC curves, reported resolutions, sharpening parameters/maps, and optional atomic peptide models).

---

## Entry 0 — Initial Environment Survey & Processing Strategy (2026-12-12)

### Observations
- Checked CryoSPARC project `P4` (`cs info`, `cs list-jobs`):
  - `W1 (preprocessing)` contains 6 completed upstream jobs:
    - `J1`, `J2`: `import_movies`
    - `J3`, `J4`: `patch_motion_correction_multi`
    - `J5`, `J6`: `patch_ctf_estimation_multi`
  - Workspace `mc_ch_arm2_rep1` has not yet been created (`your_workspace_uid: null`).
- Checked pod environment (`pod info`):
  - 2 × NVIDIA H200 GPUs available; network disabled (`network: none`).
  - Raw movies are present in `/mnt/cryosparc-data/raw/EMPIAR-10853/` (`20210311_*.tif`, `20210312_*.tif`, plus `CountRef_20210311_109_000.mrc` and `CountRef_20210312_96-1_000.mrc`).
  - Checked for any local copy of deposited reference PDB `7S8L` on disk: **none exists** (and pod/environment has no internet access).
- **Key strategic implication of no external PDB `7S8L` on disk**:
  - All processing, masking (focused receptor TMD + ligand pocket mask for Local Refinement; focused ligand-pocket mask for 3D Classification; receptor + ligand FSC mask), difference-density analysis, and any atomic model building will be performed **de novo from our own reconstructed cryo-EM density** (and/or de novo model building into our high-resolution receptor TMD map once refined). This avoids any external model bias and ensures strictly data-driven masks and interpretations.

### Next Step
- Delegating upstream data verification and workspace creation (`mc_ch_arm2_rep1`) to `task-p01-upstream-data-and-preprocessing`: inspect `J1`–`J6` parameters, doses, exposure group IDs, movie path accessibility for future RBMC, and sample micrographs/CTF fits across both sessions.

---

## Entry 1 — Upstream Data & Preprocessing Verification (`W1`: `J1`–`J6`)

### Actions Run
- Created active workspace `mc_ch_arm2_rep1` (`W26`) in CryoSPARC project `P4` (`cs workspace-create`).
- Exported exposure metadata (`data/J5_exposures.cs`, `data/J6_exposures.cs`) and ran `$WORK_DIR/scripts/p01_inspect_upstream.py` to audit parameters, exposure group IDs, disk readability of micrographs/half-micrographs/raw BigTIFF movies/gain references, and generate 5 diagnostic figures under `$WORK_DIR/diagnostics/p01_upstream/`.

### Key Observations & Numbers
1. **Two parallel preprocessing chains in `W1`**:
   - **Session 1 (`20210311`)**: `J1` (`import_movies`, 4,161 movies, 0 failed) → `J3` (`patch_motion_correction_multi`, 4,161 micrographs, 200 with A/B half-micrographs) → `J5` (`patch_ctf_estimation_multi`, **4,161 exposures**). Parameters: `0.91 Å/px`, `200 kV`, `Cs = 2.7 mm`, `total_dose = 50.74 e/Å²`, 60 frames (`5760 × 4092`), `CountRef_20210311_109_000.mrc` with `gainref_flip_y = true`, **`exp_group_id = 0`**.
   - **Session 2 (`20210312`)**: `J2` (`import_movies`, 8,138 movies, 0 failed) → `J4` (`patch_motion_correction_multi`, 8,137 micrographs, 1 incomplete `20210312_266-9_019.tif`, 199 with A/B half-micrographs) → `J6` (`patch_ctf_estimation_multi`, **8,137 exposures**). Parameters: `0.91 Å/px`, `200 kV`, `Cs = 2.7 mm`, `total_dose = 47.87 e/Å²`, 60 frames (`5760 × 4092`), `CountRef_20210312_96-1_000.mrc` with `gainref_flip_y = true`, **`exp_group_id = 1`**.
   - **Total upstream exposures**: **12,298** (`4,161 + 8,137`), with **399** exposures carrying A/B half-micrographs.
2. **Exposure groups & RBMC readiness**:
   - `J5` (`exp_group_id = 0`) and `J6` (`exp_group_id = 1`) already carry distinct exposure group IDs in both `ctf/exp_group_id` and `mscope_params/exp_group_id`. Thus they can be connected directly together (`--input exposures=J5.exposures --input exposures=J6.exposures`) into curation, denoising, picking, extraction, and per-group CTF refinement while preserving session identity. Later, before `reference_motion_correction` (which requires uniform dose per job), we will split by `exp_group_id` using `exposure_groups`.
   - 100% of raw movie symlinks (`12,298 / 12,298`), gain references, motion sidecars, and motion-corrected micrographs exist and are readable on disk.
3. **Visual & statistical diagnostics (`diagnostics/p01_upstream/*.png`)**:
   - Representative micrographs across ~0.6, ~1.2, and ~2.0 µm defocus in both `J5` and `J6` display sharp, isotropic Thon rings beyond 3.0 Å (median CTF fit `3.16 Å` in `J5`, `3.20 Å` in `J6`; median astigmatism `127.8 Å` in `J5`, `191.6 Å` in `J6`), confirming `gainref_flip_y = true` is correct. Faint edge stripes are confined to the outermost ~120–160 raw pixels with negligible amplitude (`< ±0.15`) and no Fourier artefacts.
   - **Crucial curation observations**:
     - `J6` exhibits a distinct bimodal secondary population in **Average Intensity** above ~65–70 (`405` exposures total have `avg_intensity_thumb > 70`). Visual inspection of `J6 idx=2214` (`avg_int = 434.2`, `ctf_fit = 3.38 Å`, `ice = 1.002`) shows severe full-frame vertical gain-line corruption and a bright horizontal Fourier spike across `k_y = 0` to Nyquist (1.82 Å) — proving that CTF fit and ice thickness cutoffs alone miss these corrupted micrographs.
     - Most clean micrographs contain scattered globular surface-ice/ethane contamination droplets (~150–400 Å) amidst dense ~100 Å particles, motivating localized contamination segmentation (Micrograph Denoiser + Micrograph Junk Detector) rather than discarding otherwise clean exposures.
     - Noticeable minor tails exist in `ctf_fit_to_A` (`> 3.5 Å`), high `ice_thickness_rel` (`> 1.04`), a small low `ice_thickness_rel` cluster around `~0.978` in `J6`, low negative `avg_intensity` (`< -50`), and high rigid-body motion (`> 50–60 px` in `J5`).

### Decisions & Next Step
- Combine `J5.exposures` and `J6.exposures` directly into micrograph curation in workspace `W26` (`mc_ch_arm2_rep1`).
- Delegate **Micrograph Quality Assessment & Curation** to `task-p03-micrograph-quality-assessment`: inspect micrographs and power spectra across both sides of candidate thresholds for CTF fit resolution, average intensity (both the >65–70 vertical-line population and the <-50 negative tail), relative ice thickness (both the >1.04 thick-ice tail and the ~0.978 left bump in `J6`), astigmatism, defocus, and full-frame motion distance; select data-justified thresholds; run `curate_exposures_v2`; and verify accepted vs rejected populations.

---

## Entry 2 — Micrograph Quality Assessment & Exposure Curation (`J1422`)

### Actions Run
- Verified CryoSPARC v5.1.2 `curate_exposures_v2` internal formulas against `.cs` metadata (`Average Intensity = 0.5 * (vmin + vmax)`, zero-exposure discrepancy).
- Ran `$WORK_DIR/scripts/p03_inspect_boundaries.py` to visually inspect binned micrographs and 2D PSD/CTF diagnostics across both sides of every candidate threshold (`diagnostics/p03_curation/p03_boundary_*.png`), plus a 2D FFT `k_y = 0` line-spike scan across all 12,298 micrographs to catch any low-intensity K3 vertical gain-glitch frames.
- Created and completed CryoSPARC job **`J1422`** (`curate_exposures_v2`) in workspace `W26` (`mc_ch_arm2_rep1`) on `J5.exposures` + `J6.exposures` (`12,298` exposures).

### Key Observations & Visually Justified Thresholds
1. **Low `ice_thickness_rel` (`0.971–0.993`, `n = 399`) = Amorphous Carbon Support Shots**:
   - 97.0% (`387 / 399`) of exposures with `ice_thickness_rel < 0.994` belong to the high-intensity bimodal peak (`avg_int > 70`), with median `ctf_fit = 2.77 Å`. Visually (`p03_boundary_ice_thickness_low.png`), these are missed-hole shots over Quantifoil amorphous carbon film (strong carbon Thon rings, absent 3.7 Å water ring, zero vitreous particles) or broken/half-carbon holes. Setting **`ice_thickness_rel >= 0.994`** (in the zero-density gap `[0.990, 0.994]`) cleanly removes 100% of carbon-film frames.
2. **Upper `ice_thickness_rel <= 1.042` & `ctf_fit_to_A <= 3.50 Å`**:
   - Above `1.042` (`p03_boundary_ice_thickness_upper.png`), strong 3.7 Å thick/devitrified ice rings drown particle contrast even when `ctf_fit <= 3.5 Å`. Above `3.50 Å` CTF fit (`p03_boundary_ctf_fit.png`), Thon rings break/damp before ~3.6 Å.
3. **Average Intensity `[-60, 60]` + 22 Residual K3 Vertical Gain-Glitch Frames**:
   - Clean vitreous-ice Gaussian reaches baseline at `60`; `[60, 70)` already contains vertical gain-line frames (`J6 idx=2359` at `60.55`, `idx=2362` at `66.80`) and carbon edges. On the negative side, `[-60, -40]` are good particle-rich vitreous frames with a dark surface ice dot, whereas `< -60` (`n = 10`) are mostly carbon-step frames.
   - 2D FFT `k_y = 0` spike ratio (`k0_spike >= 1.80`) identified `22` residual exposures from a single `J6` K3 gain-glitch burst (`20210312_151-3_*`..`153_*`) that had `avg_intensity < 60` (`p03_boundary_gain_glitch_burst.png`) plus `1` grid-bar-occluded frame (`J6 idx=4192`); all `23` were explicitly excluded via `auto_threshold_rejected_idx`.
4. **Motion, Astigmatism & Defocus Tilt**:
   - High-drift `J5` exposures (`50–112 px`) that pass `ctf_fit <= 3.5 Å` have sharp, isotropic Thon rings past 3.0 Å after Patch Motion Correction (`p03_boundary_motion_and_astigmatism.png`), so no motion cutoff was applied (preserving ~65 high-res `J5` exposures). Max astigmatism is mild (`528 Å`, no cut needed). `df_tilt_normal <= 15°` removed `6` bent/folded grid-edge frames (`31°+` apparent tilt on an untitled collection).

### `J1422` Summary Numbers
- **Accepted (`J1422.exposures_accepted`)**: **`11,531 / 12,298` (`93.76%`)**
  - `exp_group_id = 0` (`J5`, `50.74 e/Å²`): **`4,020 / 4,161` (`96.61%`)** (`189` with A/B half-micrographs)
  - `exp_group_id = 1` (`J6`, `47.87 e/Å²`): **`7,511 / 8,137` (`92.31%`)** (`184` with A/B half-micrographs)
  - Surviving A/B half-micrographs total: **`373 / 399`**
- **Rejected (`J1422.exposures_rejected`)**: **`767` (`6.24%`)**

### Next Step
- Delegate **Contamination and Junk Handling (P04)** to `task-p04-contamination-and-junk-handling` on `J1422.exposures_accepted` (`11,531` exposures): run CryoSPARC **Micrograph Denoiser** (utilizing both H200 GPUs if supported) and **Micrograph Junk Detector** on the denoised exposures to segment surface ice/ethane droplets, crystalline ice, and support edges across all curated micrographs, and perform a visual diagnostic comparison of junk masks (including checking `cryoFILTER` on a small diagnostic sample to assess whether native Micrograph Junk Detector leaves any unmasked contamination).

---

## Entry 3 — Micrograph Denoising & Contamination/Junk Segmentation (`J1424`, `J1430`)

### Actions Run
- Ran CryoSPARC **Micrograph Denoiser** (**`J1424`**, `denoise_train`, `compute_num_cpus=16`; single-GPU job in CryoSPARC v5.1.2) on `J1422.exposures_accepted` (`11,531` exposures). Because `373` accepted exposures carry A/B half-micrographs (`189` in group 0, `184` in group 1), `J1424` trained a dataset-specific Noise2Noise model (`FCN_v5`, 200 epochs on 100 random half-micrograph pairs at `2.96 Å/px`) and denoised all `11,531` exposures in `30m 45s`.
- Ran CryoSPARC **Micrograph Junk Detector** (**`J1430`**, `junk_detector_v1`, all 3 junk categories enabled, `dilation_radius_A=20.0`, `soft_pad_width_A=50.0`) on `J1424.exposures`, completing segmentation of all `11,531` exposures in `2h 19m 47s` (`is_junk_masked=0`, keeping raw micrographs unmodified for extraction while attaching `annotation_blob`, `junk_stats`, `micrograph_blob_denoised`, and `micrograph_blob`).
- Ran a 2-GPU standalone **`cryoFILTER`** spot-check (`cryofilter infer --gpus 0,1 --pixel-size-angstrom 0.91`, Zenodo `22700873`) on 10 stratified micrographs and generated visual comparison figures (`diagnostics/p04_junk/p04_*.png`).

### Key Observations & Numbers
1. **Denoised particle visibility (`p04_raw_vs_denoised.png`)**:
   - Even at very low defocus (`0.49–0.62 µm`), where ~100–120 Å GPCR–Gq particles are nearly invisible on raw or 8 Å low-pass-filtered micrographs, `J1424` denoised micrographs clearly resolve individual ovoid detergent micelles + protruding Gq/scFv16 domains with uniform contrast across the entire `0.49–1.95 µm` defocus range, while suppressing high-defocus Fresnel fringes around surface droplets.
2. **Dataset-wide junk statistics (`J1430`, `p04_junk_area_stats.png`)**:
   - Junk is present on **`11,505 / 11,531` (`99.77%`)** of micrographs, but covers only **`3.91%`** mean (**`2.69%`** median; `P95 = 11.13%`) of total imaged area (`4.63%` in group 0, `3.52%` in group 1), completely flat across defocus.
   - Category breakdown: **Extrinsic ice defects** (ethane/surface droplets) = `99.73%` of micrographs (`3.712%` area); **Carbon/Gold support** = `5.35%` of micrographs (`0.182%` area); **Intrinsic crystalline/cracked ice** = `0.57%` of micrographs (`0.014%` area).
3. **`Micrograph Junk Detector` (`J1430`) vs `cryoFILTER` (`p04_junk_masks_comparison.png`)**:
   - `J1430` (+30 Å) is a strict superset of pretrained `cryoFILTER` (`99.6–100%` of `cryoFILTER` pixels on ice/droplet frames fall inside `J1430`). Pretrained `cryoFILTER` under-segments outer droplet menisci (~30–50 Å), misses small ~150–250 Å surface droplets, and missed an intrinsic cracked/crystalline ice seam (`0.17%` vs `J1430` `3.05%`). Thus **native `J1430.exposures` is superior and selected** for all downstream picking and pick-rejection steps.
   - Tiny sub-particle dark puncta (`~60–100 Å`) occasionally left unmasked have extreme high power and will be targeted via the **upper local-power threshold** in `Inspect Particle Picks`.
4. **Buffer distance geometry**:
   - Raw `J1430` label edges already extend ~25–35 Å outside dark droplet cores. Using `min_dist = 30–35 Å` in post-picking `junk_detector_v1` excludes only `~5.4–5.8%` mean area (versus `10.9%` at the 100 Å default) while keeping particle centers ~60–70 Å (~1 full particle radius) clear of dark droplet cores.

### Decisions & Next Step
- Advance to **Particle Picking, Template Generation & Extraction (Steps P05 → P04 filter → P06 → P07 → P05 → P04 filter → P06)**:
  1. First, delegate **P05 Phase 1** (`task-p05-particle-picking`) on **`J1430.exposures`** (`11,531` exposures): create a randomized 200-micrograph subset (`exposure_sets`), run **Blob Picker** (`100–130 Å` diameter on denoised micrographs, utilizing both GPUs if supported), visually calibrate NCC and local-power bounds across low/medium/high defocus in `Inspect Particle Picks` (`inspect_picks_v2`), and inspect whether `blob_picker_gpu` already respects `J1430`'s junk mask or needs post-pick `junk_detector_v1` filtering before extraction for 2D templates.

---

## Entry 4a — Seed Subset Split & Denoised Blob Picking (`J1483`, `J1484`, `J1485`)

### Actions Run
- **`J1483`** (`exposure_sets`): Randomized 200-micrograph split from `J1430.exposures` (`11,531` exposures) → **`J1483.split_0`** (`200` exposures: `67` in `exp_group_id=0` [`33.5%`], `133` in `exp_group_id=1` [`66.5%`], defocus `0.330–1.963 µm`, median `1.191 µm`, matching the full dataset).
- **`J1484`** (`blob_picker_gpu`): Blob picking on `J1483.split_0` with **`use_denoised=true`**, `diameter=100 Å`, `diameter_max=130 Å`, `use_circle=true`, `min_distance=1.0` (`100 Å`), `use_junk_masks=false` (kept off during picking so soft mask falloff wouldn't distort local power near droplets) → **`193,246` raw picks** (`966.2/mic`) in `31.4 s`.
- **`J1485`** (`inspect_picks_v2`): Calibrated CTF-detrended picking scores (`calibrate_ncc=true`, `calibrate_pow=true`) after visual inspection across `0.53 µm`, `1.20 µm`, and `1.89 µm` defocus (`diagnostics/p05_picking/p05_*.png`), applying **`ncc_score_thresh=0.30`**, **`lpower_thresh_min=28.0`**, **`lpower_thresh_max=85.0`** → **`160,528` accepted picks** (`802.6/mic`, `83.07%`).

### Key Observations & Numbers
- `ncc_score_thresh=0.30` and `lpower_thresh_min=28.0` removed `20,108` (`10.41%`) empty-ice gap and bright-halo picks across all defocus ranges.
- Fine-grained upper-power crop scan (`p05_upper_power_fine_scan.png`) showed compact end-on / elliptical GPCR **top views** reach `Local Power = 80–84`, whereas overlapping particle clumps start at `86–92` and unmasked sub-particle dark puncta (`~60–100 Å`) sit at `95–140`. Setting **`lpower_thresh_max=85.0`** removed `12,610` (`6.53%`) dark puncta, clumps, and `95.2%` of droplet-interior picks while preserving rare top views.
- **`J1430` junk overlap**: `348` (`≤ 30 Å`) to `387` (`≤ 35 Å`) accepted picks (`0.22–0.24%`) remain on lower-contrast droplet menisci or carbon edges (`p05_blob_picks_low_med_high_defocus.png`).
- **Important forward note for Phase 2 (`template_picker_gpu`)**: In `template_picker_gpu` with `diameter=170 Å`, default `min_distance=1.0` (`170 Å`) would under-pick this densely packed grid (`~100 Å` spacing); we must explicitly lower `min_distance` to `~0.55–0.60` (`93.5–102 Å`) during Phase 2 full-dataset picking!

### Next Step
- Message existing Contamination & Junk Specialist (`P04`) to run `junk_detector_v1` particle rejection (`35 Å` rejection distance, reusing `J1485.micrographs`'s precomputed `J1430` `annotation_blob`) on `J1485.particles`, followed immediately by `P06` extraction (`256 px` box Fourier-cropped to `64 px`, `float16`) and `P07` 2D Classification (`100` classes) for template generation.

---

## Entry 4b — Seed Subset Junk-Mask Pick Filtering (`J1486`)

### Actions Run & Results
- **`J1486`** (`junk_detector_v1`, `min_dist=35.0 Å`, inputs `exposures=J1485.micrographs` [`200`] + `particles=J1485.particles` [`160,528`]): Automatically reused `J1430`'s precomputed `annotation_blob` masks (`34.2 s` total runtime), rejecting **`387` picks (`0.241%`)** (`287` near extrinsic ice droplets, `100` near carbon/gold edges; effective clearance `~60–70 Å` from dark droplet cores) → **`J1486.particles_accepted`** (**`160,141` picks**) and **`J1486.exposures`** (`200` exposures).

### Next Step
- Delegate **P06 Phase 1 (Seed Stack Extraction)** to `task-p06-particle-extraction-and-box-size`: extract `J1486.particles_accepted` from `J1486.exposures` (`micrograph_blob` raw dose-weighted `0.91 Å/px` micrographs) with a `256 px` (`233 Å`) box Fourier-cropped to `64 px` (`3.64 Å/px`, Nyquist `7.28 Å`), `float16`, using both H200 GPUs.

---

## Entry 4c — Seed Subset Particle Extraction (`J1487`)

### Actions Run & Results
- **`J1487`** (`extract_micrographs_multi`, `box_size_pix=256` [`232.96 Å`], `bin_size_pix=64` [`3.64 Å/px`, Nyquist `7.28 Å`], `output_f16=true`, `compute_num_gpus=2`, inputs `micrographs=J1486.exposures` + `particles=J1486.particles_accepted` [`160,141`]): Completed in `69.2 s` across both H200 GPUs, extracting directly from unmodified raw dose-weighted micrographs (`micrograph_blob`).
- **Extracted stack (`J1487.particles`)**: **`143,049` particles** (`89.33%` retained; `17,092` [`10.67%`] edge picks whose `256 px` box crossed the `[4092, 5760]` micrograph border were discarded).
  - `exp_group_id = 0`: **`48,417` particles** (`67` mics)
  - `exp_group_id = 1`: **`94,632` particles** (`133` mics)
- Verified `float16` (`MRC mode 12`), zero NaN/Inf across all 200 `.mrc` stacks, and correct bright-protein-on-dark-background sign (`blob/sign = -1.0`, ensemble central peak `+0.098`, solvent annulus `-0.0007`; `p06_seed_particles_sample.png`).

### Next Step
- Delegate **P07 (2D Classification & Template Selection)** to `task-p07-2d-classification` on `J1487.particles` (`143,049` particles): run 100-class 2D Classification (`max_res=12 Å`, uncertainty factor `1`, circular mask `160 Å` / outer `180 Å`, zero-pad factor `1`, 2 GPUs), visually inspect all 100 classes, and select diverse centered intact MRGPRX2–Gq–scFv16 templates (explicitly preserving rare elliptical top/end-on views while excluding dissociated Gq–scFv16 subcomplexes, doublets, and junk).

---

## Entry 4d — 2D Classification & Template Selection on Seed Stack (`J1488`, `J1489`, `J1490`)

### Actions Run
- **`J1488`** (`class_2D_new` on `J1487.particles` [`143,049` particles], `K=100`, `max_res=12.0 Å`, `sigma_init_factor=1.0`, circular mask `160/180 Å`, `zp_factor=1.0`, `compute_num_gpus=2`): Completed in `6.15 min` (median `class_ess = 1.76`, median max posterior `0.73`).
- Visually inspected all 100 classes with `80/120/160 Å` physical ruler overlays (`diagnostics/p07_2d/p07_selected_vs_excluded.png`, `p07_ruler_verification.png`) and created two `select_2D` outputs tailored to P08 and P05:
  - **`J1489`** (`select_2D` — All clean isolated intact GPCR–Gq classes for P08 Ab-Initio good vs decoy split): **`29` selected classes** (**`57,010` particles**, `39.85%`: `21` side/tilted classes [`45,409` ptcls] + `8` rare elliptical top/end-on classes [`11,601` ptcls, **`20.35%`** of selected!]) vs **`71` excluded classes** (**`86,039` particles**, `60.15%`).
  - **`J1490`** (`select_2D` — Sharpest non-redundant diverse intact views for P05 `template_picker_gpu`): **`22` selected templates** (`15` sharpest side/tilted/oblique views + `7` sharpest rare top/end-on views = **`31.8%` top-view templates**, `48,108` ptcls).

### Key Morphological Findings Across the 100 Classes
1. **Clean isolated intact complexes (`29` classes, `57,010` ptcls, `39.85%`)**: High-SNR side/tilted averages (`c85, c73, c84, c49, c25, c41, c58, c18, c47, c53...`, `7.6–12.0 Å`) clearly resolve transmembrane helices inside the ~85–95 Å ovoid micelle plus the multi-lobed Gs–mini-Gq / Gβ1γ2 / scFv16 protrusion (~115–125 Å full complex length), alongside `8` crisp elliptical top/end-on views (`c93, c26, c24, c65, c16, c12, c91, c23`, ~90–105 × 80–95 Å with structured internal core).
2. **Dissociated subcomplexes (`14` classes, `17,848` ptcls, `12.48%`, excluded)**: `11` classes (`14,729` ptcls, e.g. `c69, c34, c57, c44`, `~60–82 Å`) are sharp cloverleaf/tri-lobed soluble Gq–scFv16 subcomplexes lacking any receptor/micelle; `3` classes (`3,119` ptcls: `c37, c22, c21`) are bare/receptor-only micelles lacking Gq–scFv16. Excluding these prevents template-picking dissociated Gq–scFv16 and places them into `J1489.particles_excluded` so P08 decoy 3D volumes can absorb dissociated species!
3. **Crowded neighbors & colliding doublets/junk (`57` classes, `68,191` ptcls, `47.67%`, excluded)**: `8` classes (`15,546` ptcls, e.g. `c15, c43, c19, c42`) contain a centered intact complex plus a peripheral neighbor blob at `120–160 Å` (excluded so templates don't target inter-particle midpoints; P08 will inspect all 5 decoy volumes to omit any decoy that converges to an intact GPCR), while `49` classes (`52,645` ptcls) are colliding doublets, aggregates, and ice/noise specks.

### Parallel Execution Plan (Maximizing Both H200 GPUs)
- Because `template_picker_gpu` and `homo_abinit` are both 1-GPU jobs in CryoSPARC v5.1.2, we now run two independent workstreams **simultaneously** across our 2 × H200 GPUs on lane `mc_ch2`:
  1. **P05 Phase 2 (`d9544eda-487f-4a2f-b058-d9c5aa2a351d`)**: Full-dataset denoised `template_picker_gpu` across all `11,531` exposures (`J1430.exposures`) using `J1490.templates_selected` (`22` templates, `31.8%` top views), `diameter=170 Å` (checking `min_distance` so physical center-to-center spacing is `~85–95 Å`), followed by visual verification of top/side view coverage and `inspect_picks_v2` calibration.
  2. **P08 Phase 1 (`task-p08-initial-models-and-3d-junk-removal`)**: 1-class *Ab-Initio Reconstruction* ("good" initial 3D volume) from `J1489.particles_selected` (`57,010` clean intact particles) and 5-class *Ab-Initio Reconstruction* ("decoy" 3D volumes) from `J1489.particles_excluded` (`86,039` excluded particles), visually inspecting all 6 volumes (`slices + ChimeraX 3D renders`) to confirm the good GPCR–Gq volume and drop any decoy that looks like an intact GPCR.

---

## Entry 5a — Initial 3D Models: Good & Decoy Ab-Initio Reconstructions (`J1492`, `J1493`)

### Actions Run
- **`J1492`** (`homo_abinit`, `abinit_K=1`, `max_res=12.0 Å`, `init_res=35.0 Å`, `C1` on all `57,010` particles of `J1489.particles_selected`, `20.35%` rare top views): Completed in `2m 46s` on the second H200 GPU concurrently with full-dataset template picking.
- **`J1493`** (`homo_abinit`, `abinit_K=5`, `max_res=12.0 Å`, `init_res=35.0 Å`, `C1` on all `86,039` particles of `J1489.particles_excluded`): Completed in `16m 29s`.
- Audited all 6 `64³` (`3.64 Å/px`) volumes via orthogonal slices, projections, principal-axis-aligned upright views, ChimeraX 3D two-level isosurfaces (`diagnostics/p08_abinit/p08_chimerax_3d_closeup.png`, `p08_good_and_decoy_volumes.png`), and 2D→3D origin cross-tabulation (`p08_abinit_summary.json`).

### Key Visual Findings & Decoy Selection Decision
1. **Good initial volume (`J1492.volume_class_0`) — PASS**:
   - Crisp, well-centered (`COM offset = 5.5 Å`), zero-flattening intact MRGPRX2–Gq–scFv16 reconstruction (`Span98 = 98 × 79 × 62 Å`, `161.5k Å³` at `35%` peak) clearly resolving the internal 7-TM helical bundle core inside the `~96 × 69 Å` ovoid detergent micelle plus the multi-lobed Gq/Gβ1γ2/scFv16 protrusion below (`core_to_shell_ratio = 10.91`).
2. **Audit of the 5 decoy volumes (`J1493`) — CRITICAL CATCH on `volume_class_3`**:
   - **`J1493.volume_class_0`** (`12,903` ptcls, `15.0%`): Small (`69 × 60 × 43 Å`) porous fragmented blob (mixed dissociated Gq + colliding junk) → **KEEP as Decoy 1**.
   - **`J1493.volume_class_1`** (`13,142` ptcls, `15.3%`): Compact (`65 × 49 × 48 Å`, high contrast) asymmetric crescent/Y-shaped **dissociated Gq–scFv16 subcomplex** lacking micelle/TMD → **KEEP as Decoy 2**.
   - **`J1493.volume_class_2`** (`16,818` ptcls, `19.6%`): Hollow clumpy `~79 Å` ovoid cage (**bare micelles + amorphous aggregates**) → **KEEP as Decoy 3**.
   - **`J1493.volume_class_3`** (`30,800` ptcls, `35.8%`): **CONVERGED TO INTACT GPCR–Gq–scFv16 COMPLEX!** Absorbed `9,977 / 15,546` (`64.2%`) of `[NB]` centered-GPCR-with-edge-neighbor particles, locking onto the centered intact complex (`Span98 = 97 × 86 × 80 Å`, ovoid micelle + TMD core + lower Gq–scFv16 lobes) with the neighbor smeared into an outer `r≈90–110 Å` shell → **OMIT / EXCLUDE from Heterogeneous Refinement!**
   - **`J1493.volume_class_4`** (`12,376` ptcls, `14.4%`): Small (`65 × 60 × 48 Å`) spiky noise / ice-speck junk ball → **KEEP as Decoy 4**.
3. **Round 1 Heterogeneous Refinement initial references locked in**: `1` Good (`J1492.volume_class_0`) + `4` True Non-GPCR Decoys (`J1493.volume_class_0, _1, _2, _4`), omitting `J1493.volume_class_3`. Waiting on P05 Phase 2 full-dataset template picking → P04 `35 Å` junk filter → P06 full `256 -> 64 px` extraction.

---

## Entry 5b — Full-Dataset Denoised Template Picking & Pick Calibration (`J1491`, `J1503`)

### Actions Run
- **`J1491`** (`template_picker_gpu` on all `11,531` exposures of `J1430.exposures` with `J1490.templates_selected` [`22` sharp non-redundant views, `31.8%` rare top views], **`diameter=170 Å`**, **`use_denoised=true`**, **`use_ctf=false`** [explicitly disabled as required when picking on denoised micrographs], `min_distance=0.5` [`85.0 Å` minimum center-to-center separation], `angular_spacing_deg=5`, `use_junk_masks=false`): Completed across all `11,531` exposures, producing **`13,994,129` raw picks** (`1,213.61/mic`).
- **`J1503`** (`inspect_picks_v2` on `J1491.particles` + `J1491.micrographs`, `calibrate_ncc=true`, `calibrate_pow=true`, **`ncc_score_thresh=0.27`**, **`lpower_thresh_min=46.0`**, **`lpower_thresh_max=120.0`**): Visually calibrated for the `170 Å` power disk (`~1.54×` upward scale shift relative to Phase 1's `100–130 Å` disk: median `Local Power = 64.68` vs `41.78`), producing **`10,641,985` accepted picks** (`922.90/mic`, `76.05%`).

### Key Observations & Numbers
- **Exposure group balance**:
  - `exp_group_id = 0` (`4,020` mics, `50.74 e/Å²`): `4,929,689` raw → **`3,746,881` accepted** (`932.1/mic`, `76.01%`)
  - `exp_group_id = 1` (`7,511` mics, `47.87 e/Å²`): `9,064,440` raw → **`6,895,104` accepted** (`918.0/mic`, `76.07%`)
- **Rejection breakdown**: `2,607,294` (`18.63%`) low-NCC / low-power empty-ice gap picks + `744,850` (`5.32%`) high-power unmasked sub-particle dark puncta, clumps, and `97.5%` of droplet-interior picks (`p05_template_ncc_vs_lpower.png`, `p05_template_power_ncc_fine_scan.png`).
- **Top-view capture & visual recall (`p05_template_picks_low_med_high_defocus.png`, `p05_templates_22_counts.png`)**:
  - Pure top/end-on templates (`570k`) + compact steeply tilted near-top view `T5` (`922k`) directly account for **`~1.49 million` (`14.0%`) accepted picks** alongside `~9.15 million` (`86.0%`) diverse side/tilted/oblique picks.
  - Visual overlays across `0.53 µm`, `1.20 µm`, and `1.89 µm` defocus confirm `>97%` of all visible intact particles (both elongated side views and compact elliptical top views) are picked, making Topaz/crYOLO unnecessary.
- **Residual `J1430` junk overlap**: **`16,529` accepted picks (`0.155%`)** sit within `≤ 35.0 Å` of `J1430` junk mask edges (lower-contrast droplet menisci, carbon edges, intrinsic ice seams).

### Next Step
- Message existing Contamination & Junk Specialist (`P04`) to run `junk_detector_v1` (`min_dist = 35.0 Å`, reusing `J1503.micrographs`'s precomputed `annotation_blob`) on `J1503.particles` (`10,641,985` picks), followed immediately by `P06` full-dataset extraction (`256 px -> 64 px`, `float16` across both H200 GPUs).

---

## Entry 5c — Full-Dataset Junk-Mask Pick Filtering (`J1504`)

### Actions Run & Results
- **`J1504`** (`junk_detector_v1`, `min_dist=35.0 Å`, inputs `exposures=J1503.micrographs` [`11,531`] + `particles=J1503.particles` [`10,641,985`]): Completed in `16m 31s` by reusing `J1430`'s precomputed `annotation_blob` masks, rejecting **`16,529` picks (`0.155%`)** (`9,082` near extrinsic ice droplets, `6,125` near carbon/gold support edges, `1,328` near intrinsic crystalline/cracked ice defects; `6` picks near two categories) and retaining **`10,625,456` accepted picks (`99.845%`)** in **`J1504.particles_accepted`** (`3,743,874` in `exp_group_id=0`, `6,881,582` in `exp_group_id=1`) alongside **`J1504.exposures`** (`11,531` exposures, raw `micrograph_blob` unmodified).

### Next Step
- Message existing Particle Extraction Specialist (`P06`, `9dce212a-16bb-457f-b6e6-6f474b733213`) to run **Phase 2 Full-Dataset Extraction** (`extract_micrographs_multi`, `box_size_pix=256` [`232.96 Å`] Fourier-cropped to `bin_size_pix=64` [`3.64 Å/px`, Nyquist `7.28 Å`], `output_f16=true`, `compute_num_gpus=2`) on `J1504.exposures` + `J1504.particles_accepted`.

---

## Entry 5d — Full-Dataset Downsampled Particle Extraction (`J1506`)

### Actions Run & Results
- **`J1506`** (`extract_micrographs_multi` on `J1504.exposures` [`11,531` exposures] + `J1504.particles_accepted` [`10,625,456` picks], `box_size_pix=256` [`232.96 Å`], `bin_size_pix=64` [`3.64 Å/px`, Nyquist `7.28 Å`], `output_f16=true`, `compute_num_gpus=2`): Completed in `65.20 min` across both H200 GPUs with `micrographs_incomplete = 0`.
- **Extracted full stack (`J1506.particles`)**: **`9,598,562` particles** (`90.34%` retained; `1,026,894` [`9.66%`] border-crossing `256 px` boxes discarded; median `854` particles/micrograph).
  - `exp_group_id = 0` (`4,020` mics, `50.74 e/Å²`): **`3,389,384` particles** (`90.53%`)
  - `exp_group_id = 1` (`7,511` mics, `47.87 e/Å²`): **`6,209,178` particles** (`90.23%`)
- Spot-checked `250` `.mrc` stacks (`208,792` particles): verified `float16` (`MRC mode 12`), `[64, 64]` box, `3.64 Å/px`, `0` NaN/Inf, and bright-on-dark sign (`blob/sign = -1.0`, core peak `+0.088`, solvent annulus `+0.0009`).

### Next Step
- Message existing Initial Models & 3D Cleaning Specialist (`P08`, `4d5c843f-2bb9-41b8-9cbd-39babcd9c7ee`) to run **P08 Phase 2: Iterative 64-voxel Heterogeneous Refinement 3D Cleaning** on `J1506.particles` (`9,598,562` particles) across both H200 GPUs (`compute_num_gpus=2`), starting Round 1 with our vetted `1` Good (`J1492.volume_class_0`) + `4` True Non-GPCR Decoys (`J1493.volume_class_0, _1, _2, _4`), refreshing subtle decoys via 5-class `homo_abinit` after Round 1 (auditing every volume so no good GPCR class is used as a decoy), and iterating until the intact GPCR–Gq–scFv16 class reaches ~94–96% convergence.

---

## Entry 6a — 4-Round 64-Voxel Heterogeneous Refinement 3D Cleaning (`J1529`–`J1556`)

### Actions Run & Progression Summary
*(Because `hetero_refine` [`multirefine_N=64`] is a 1-GPU job in CryoSPARC v5.1.2, Rounds 2 and 3 were parallelized across two random 50/50 splits on both H200 GPUs simultaneously before merging into a single unified Round 4 job `J1556` so all final particles share a single 3D reference coordinate frame and `alignments3D` origin.)*

1. **Round 1 (`J1529`, `hetero_refine`, `multirefine_N=64`, `C1`)**:
   - Inputs: `J1506.particles` (`9,598,562` ptcls) vs `J1492.volume_class_0` (Good) + `J1493.volume_class_{0,1,2,4}` (4 vetted decoys).
   - Output: **`J1529.particles_class_0` = `5,194,048` ptcls (`54.11%`)**, unmasked half-map `FSC = 0.9531` at Nyquist (`7.64 Å`); all 4 decoy classes remained pure non-GPCR junk (`10.2–13.9%` each, `FSC_0.5 = 9.0–9.6 Å`).
2. **Post-Round-1 Subtle Decoy Refresh (`J1549` 30k random subset → `J1550` 5-class `homo_abinit`)**:
   - Visual audit (`diagnostics/p08_hetero/p08_audit_abinit_refresh_J1550.png`) confirmed **only 1 class (`J1550.volume_class_1`, `48.57%`)** reconstructed the complete intact MRGPRX2–Gq–scFv16 complex, while `J1550.volume_class_0` (`16.72%`) captured a partially denatured/damaged micelle lacking >70% of Gq–scFv16 and `J1550.volume_class_{2,3,4}` captured smaller partial/bare-micelle/amorphous decoys. Using `J1550.volume_class_1` (slot 0) + `J1550.volume_class_{0,2,3,4}` (slots 1..4) avoided duplicate good classes while targeting residual damaged complexes.
3. **Round 2 (`J1551` 2-way split → `J1552` + `J1553` dual-H200 `hetero_refine`, `multirefine_N=64`)**:
   - Retained **`3,355,985` ptcls (`64.61%` of R1; `64.61%` vs `64.61%` across halves)**, stripping ~1.84M damaged/partial micelle contaminants.
4. **Round 3 (`J1554` + `J1555` dual-H200 `hetero_refine`, `multirefine_N=64`)**:
   - Retained **`3,058,665` ptcls (`91.14%` of R2; `91.18%` vs `91.10%` across halves)**.
5. **Round 4 Final Unified (`J1556`, single unified `hetero_refine`, `multirefine_N=64`)**:
   - Input: `3,058,665` concatenated R3 intact particles.
   - Output: **`J1556.particles_class_0` = `2,919,563` intact particles (`95.45%` of R3 = diminishing-returns plateau; `30.42%` of initial `9.60M`)** and **`J1556.volume_class_0`**, with unmasked half-map **`FSC = 0.9567` at Nyquist (`7.64 Å`)**, mean winner posterior `0.9734`, ESS `1.067` (`p08_hetero_progression.png`, `p08_hetero_final_round_volumes.png`). All 4 rejected classes (`4.55%` total) have `FSC ≈ 0.00–0.01` at Nyquist.

### Cleaned Stack Composition & Rare Top-View Audit (`J1556.particles_class_0`)
- **Session balance**: `exp_group_id = 0`: **`1,047,556` ptcls** (`35.88%`, `30.91%` yield from initial `3.39M`); `exp_group_id = 1`: **`1,872,007` ptcls** (`64.12%`, `30.15%` yield from initial `6.21M`).
- **3D viewing-direction preservation**: **`16.59%` (`~484,355` ptcls)** lie in the polar top/end-on cone (`|cos θ_long| ≥ 0.707`; `10.78%` [`~314,729` ptcls] within `|cos θ_long| ≥ 0.80`), `30.88%` tilted/oblique, `52.53%` equatorial side views, with full 360° azimuthal coverage.

### Next Step
- Message existing Particle Extraction Specialist (`P06`, `9dce212a-16bb-457f-b6e6-6f474b733213`) to run **P06 Phase 3**:
  1. **`remove_duplicates`** (`50 Å` minimum separation distance, using `J1556.particles_class_0`'s unified `alignments3D` shifts), and
  2. **High-resolution re-centered extraction (`extract_micrographs_multi`)** from `J1504.exposures` (`11,531` raw dose-weighted micrographs @ `0.91 Å/px`) with **`box_size_pix = 320` (`291.2 Å`) Fourier-cropped to `bin_size_pix = 256` (`1.1375 Å/px`, Nyquist `2.275 Å`)**, `recenter_using_shifts = true`, `output_f16 = true`, `compute_num_gpus = 2`.

---

## Entry 6b — 3D-Shifted Deduplication & Re-Centered High-Resolution Extraction (`J1560`, `J1561`)

### Actions Run & Results
- **`J1560`** (`remove_duplicate_particles` on `J1556.particles_class_0` [`2,919,563` ptcls] + `J1504.exposures` [`11,531` mics], `min_dist_A=50.0 Å`, **`shift_key=alignments3D`** explicitly overridden from `alignments2D` default): Completed in `68.9 s`, retaining **`2,919,559` kept particles** (`J1560.particles_kept`: `1,047,554` in `exp_group_id=0`, `1,872,005` in `exp_group_id=1`) and removing `4` duplicates (`2` per group; minimal duplicates because `J1491` picked at `85 Å` spacing, 4 rounds of 3D cleaning eliminated off-center neighbor picks, and `99.9%` of 3D-shifted nearest neighbors are `≥ 87.8 Å` apart).
- **`J1561`** (`extract_micrographs_multi` on `J1504.exposures` + `J1560.particles_kept`, **`box_size_pix=320`** [`291.20 Å`], **`bin_size_pix=256`** [**`1.1375 Å/px`**, Nyquist **`2.275 Å`**], **`recenter_using_shifts=true`** [`recenter_key=alignments3D`], `output_f16=true`, `compute_num_gpus=2`): Completed in `74.70 min` across all `11,531` raw dose-weighted micrographs (`micrographs_incomplete = 0`).
- **Final 3D-cleaned high-res stack (`J1561.particles`)**: **`2,853,235` particles** (`97.73%` retained; `66,324` [`2.27%`] `320 px` border-crossing picks discarded after 3D shift recentering; median `257` particles/micrograph):
  - `exp_group_id = 0` (`4,020` mics, `50.74 e/Å²`): **`1,023,050` particles**
  - `exp_group_id = 1` (`7,511` mics, `47.87 e/Å²`): **`1,830,185` particles**
- **Verification (`p06_reextract_320to256_diagnostic.png`)**: Spot-checked `150` `.mrc` stacks (`36,501` `256×256` boxes): `MRC mode 12` (`float16`), `0` NaN/Inf, `blob/sign = -1.0`, sharp concentric protein/micelle shells (`r ~ 17 Å` and `39 Å`), and verified 3D shift recentering across `200,000` UID-matched particles (`Corr = 0.99874` between pre-reextraction `|alignments3D/shift|` [median `10.73 Å`] and applied `|Δlocation|`, leaving sub-pixel remainder median `0.36 Å`).

### Next Step
- Delegate **Consensus Refinement (P09 Phase 1)** to `task-p09-consensus-refinement`: run CryoSPARC **Non-Uniform Refinement** (`nonuniform_refine_new`) on `J1561.particles` (`2,853,235` particles @ `1.1375 Å/px`) initialized from `J1556.volume_class_0` with **`minimize over per-particle scale = true`** and **`dynamic mask start resolution = 1.0 Å`** (unmasked Non-Uniform regularisation, plus optional parallel comparison against default dynamic mask on the second H200 GPU if single-GPU RAM/I/O headroom permits safely), followed by **Orientation Diagnostics** (`cFAR`, `SCF`, directional FSC) and visual inspection of unsharpened vs sharpened G protein, receptor TMD, and extracellular cortistatin-14 pocket density.

---

## Entry 7a — First Consensus Non-Uniform Refinement, Dynamic-Mask A/B Test & Orientation Diagnostics (`J1562`, `J1563`, `J1565`)

### Actions Run
- **`J1562`** (`nonuniform_refine_new` on `J1561.particles` [`2,853,235` ptcls @ `1.1375 Å/px`] + `J1556.volume_class_0`, `C1`, **`refine_scale_min=true`**, **`refine_dynamic_mask_start_res=1.0 Å`** [unmasked Non-Uniform regularisation], `compute_use_ssd=true`): Completed in `63.6 min` on GPU 0 (peak RSS `11.02 GiB`, converged Iteration 006), retaining **`2,846,794` accepted particles** (`99.77%`; `6,441` rejected for `α ≤ 0`).
- **`J1563`** (`nonuniform_refine_new` parallel A/B control on GPU 1 with `0 B` SSD cache misses, identical parameters except default **`refine_dynamic_mask_start_res=12.0 Å`**): Completed in `55.0 min` (Iteration 007).
- **`J1565`** (`orientation_diagnostics` on `J1562.volume` + `J1562.particles` + `mask=J1562.mask_fsc_auto`, `3,072` directions): Completed in `78.1 s`.

### Key Quantitative & Visual Findings (`diagnostics/p09_consensus/*.png`)
1. **Empirical validation of `dynamic_mask_start_res = 1.0 Å` (`J1562` vs `J1563`)**:
   - Both reached **`~2.88–2.89 Å`** phase-randomized corrected GSFSC (`2.835 Å` uncorrected auto-tight in `J1562` vs `2.846 Å` in `J1563`), **but** `J1563`'s `12.0 Å` dynamic refinement mask encroached onto peripheral receptor TM helices and the extracellular pocket rim, drove **8.1× more particles to `α ≤ 0` rejection** (`52,377` vs `6,441`), and lowered half-map correlation across every domain — most markedly inside the **extracellular cortistatin-14 pocket** (**`CC_pocket = 0.9550` in `J1562` vs `0.9400` in `J1563`**, 25% lower half-map variance in `J1562`). **`J1562` (`dynamic_mask_start_res = 1.0 Å`) is decisively superior and selected.**
2. **`J1562` Resolution, Sharpening & Orientation Metrics (`J1565`)**:
   - **GSFSC (`0.143`)**: **`2.89 Å` corrected auto-tight** (`2.835 Å` uncorrected auto-tight, `2.859 Å` loose res-mask, `3.0 Å` spherical, `3.1 Å` unmasked); Guinier **`B = -146.8 Å²`**.
   - **Orientation Diagnostics (`J1565`)**: **`cFAR = 0.69`** (`0.689`), **`tFAR = 0.77`**, **`SCF* = 0.791`** (`0.00%` empty Fourier bins), directional `0.143` resolution **`2.68–3.02 Å`** (mean `2.83 ± 0.04 Å`, tight `0.34 Å` anisotropy span).
3. **Domain & Ligand-Site Visual Assessment (`p09_consensus1_overview.png`, `p09_consensus1_tmd_ligand_zoom.png`)**:
   - **Unsharpened map**: Continuous, clean 7-TM MRGPRX2 helical tubes inside a smooth ovoid detergent micelle + high-detail Gαq/Gβ1γ2/scFv16 heterotrimer, **with initial positive cortistatin-14 peptide density already clearly visible bridging inside the shallow extracellular pocket entrance (`Z = +34..+46 Å`, `20–90× σ_solv`)**.
   - **Auto-sharpened map (`B = -146.8 Å²`)**: Crisp ~2.8 Å side chains on rigid Gαq/Gβ1γ2/scFv16, whereas intracellular (`Z = +2..+12 Å`) and extracellular (`Z = +36..+48 Å`) ends of the flexible ~40 kDa MRGPRX2 TMD and the cortistatin-14 pocket density fragment into beads (confirming G-protein alignment dominance).
4. **Per-particle scale (`alignments3D/alpha`) distribution**:
   - `median = 1.0000` (`IQR = 0.9018–1.0919`), subtle left-skewed low-scale shoulder (`α ≥ 0.90` keeps `75.37%` = `2,145,673`; `α ≥ 0.85` keeps `84.42%` = `2,403,257`). Overcrowded equatorial side-view bins reach `~10⁴` ptcls/bin (`median α = 1.003`), while sparse polar top-view bins (`|cos θ_Z| ≥ 0.707`: `477,852` ptcls [`16.78%`], `~30–150` ptcls/bin) have slightly lower `median α = 0.979` due to axial projection through the micelle.

### Next Step
- Delegate **Particle Stack Quality & Orientation Balance (P10)** to `task-p10-particle-stack-quality-and-orientation-balance` on `J1562.particles` (`2,846,794` ptcls) + `J1562.volume`:
  1. Run **`Rebalance Orientations`** first using **`alignments3D/alpha`** as the intra-bin exclusion criterion (trimming low-scale redundant particles from `10⁴`-particle equatorial hotspots while preserving 100% of sparse polar top-view bins),
  2. Analyze the post-rebalance `alignments3D/alpha` histogram/Gaussian mixture and run **`Subset Particles by Statistic`** to filter the low-scale shoulder (testing candidate thresholds e.g. `0.88–0.92` via fast `Homogeneous Reconstruction Only` + `Orientation Diagnostics` + TMD/pocket half-map correlation and top-view retention checks) to produce an ultra-clean, orientation-balanced ~`1.7–2.0M` particle stack that prevents overfitting streaks later in receptor Local Refinement!

---

## Entry 7b — Orientation Rebalancing & Per-Particle Scale Curation (`J1566`–`J1582`)

### Actions Run
- **Orientation Rebalancing (`rebalance_3D`, `192` Fibonacci bins, `rebalance3D_reject_by=alignments3D/alpha`)**:
  - Tested `rebalance3D_reject_pct = 80.0` (`J1566`, kept `2,270,365`, excluded `576,429`, clipped `1,337` `+Z` extracellular top views) vs **`85.0` (`J1567`, SELECTED)**: capped the `29` overcrowded equatorial/low-oblique hotspot bins at `29,812` ptcls/bin, removing **`441,998` lowest-scale redundant equatorial/oblique particles** (`mean α = 0.903`) while keeping **`100.00%` (`190,577 / 190,577`) of `+Z` extracellular pocket top views untouched** (`J1567.particles_rebalanced` = **`2,404,796` ptcls**). Rebalancing alone boosted `SCF*` from `0.782` → **`0.854`** (`> 0.81` adequacy benchmark).
- **Per-Particle Scale Shoulder Curation (`subset_particles` on `J1567.particles_rebalanced`) + Controlled `homo_reconstruct` / `orientation_diagnostics` A/B Matrix (`J1568`–`J1582`)**:
  - 2-component Gaussian mixture fit on `J1567` (`p10_rebalance_and_scale_curation.png` Panel F) resolved a distinct noisy low-scale shoulder (`comp0`: `12.0%`, `μ₀ = 0.794, σ₀ = 0.073`) below the main well-aligned population (`comp1`: `88.0%`, `μ₁ = 1.044, σ₁ = 0.119`). Notably, `+Z` extracellular receptor top views have normal high scale (`median α = 1.004`).
  - Evaluated `α ≥ 0.85` (`J1572`, `2,070,363` ptcls), **`α > 0.90` (`J1573`, `1,895,798` ptcls — SELECTED)**, and `α > 0.92` (`J1574`, `1,809,115` ptcls) under identical unregularized `homo_reconstruct` + `J1562.mask_fsc_auto` + `orientation_diagnostics` (`p10_threshold_ab_comparison.png`).

### Why `J1573.particles_set_1` (`Reb85 + α > 0.90`, `1,895,798` Particles) Is Optimal
- Excises **`92.5%`** of the noisy `comp0` shoulder (`950,996` total redundant/low-scale particles removed from `J1562`), driving a sharp step-increase in **high-resolution (`6.5–2.6 Å`) half-map reproducibility inside the cortistatin-14 orthosteric pocket (`0.8599 → 0.8696`) and MRGPRX2 7-TM ring (`0.9145 → 0.9225`)**, improving actual 3D half-map `cFAR` (`0.689/0.693 → 0.718`) and `tFAR` (`0.77 → 0.80`), reducing Guinier `|B|` (`-142.8 → -136.3 Å²`), and preserving **`321,939` polar top/bottom views (`16.98%`, higher fraction than `16.79%` pre-curation; `209,091` strict `|cos θ_Z| ≥ 0.80` views)** across `723,967` Session-1 (`exp_group_id=0`) and `1,171,831` Session-2 (`exp_group_id=1`) particles. Past `0.90` (`α > 0.92`), full-band pocket and G-protein CCs turn slightly downward while costing `86.7k` good particles.

### Next Step
- Message existing Consensus Refinement Specialist (`P09`, `70916005-baf7-41d3-969f-9275fb2f2310`) to run **Post-Curation Consensus Non-Uniform Refinement (P09 Phase 2)** on **`J1573.particles_set_1`** (`1,895,798` curated particles) + `J1562.volume` (`refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`) + `Orientation Diagnostics` (`orientation_diagnostics`) so the curated stack has freshly converged 3D poses and half-maps ahead of P11 Global/Local CTF Refinement and P12 Reference-Based Motion Correction.

---

## Entry 7c — Post-Curation Consensus Non-Uniform Refinement & Orientation Diagnostics (`J1583`, `J1585`)

### Actions Run & Results
- **`J1583`** (`nonuniform_refine_new` on `J1573.particles_set_1` [`1,895,798` curated ptcls] + `J1562.volume` [`refine_res_init=30.0 Å`], `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`): Completed in `35.60 min` (Iteration 006), retaining **`1,895,711` accepted particles (`99.995%`)** with only `87` (`0.005%`) nonpositive-scale rejections (down **74×** from `6,441` in `J1562`).
- **`J1585`** (`orientation_diagnostics` on `J1583.volume` + `J1583.particles` + `mask=J1583.mask_fsc_auto`): Completed in `57.8 s`.

### Before vs After Curation Gains (`J1562` `2.85M` → `J1583` `1.90M`, `p09_consensus2_curated_vs_j1562.png`)
- **GSFSC (`0.143`)**: Improved from `2.89 Å` → **`2.87 Å`** (phase-randomized corrected auto-tight; `2.834 Å` raw auto-tight), with Guinier B-factor improving `+7.1 Å²` (`-146.8 Å²` → **`-139.7 Å²`**).
- **3D Directional Isotropy (`J1585`)**: **`cFAR` jumped from `0.69` → `0.74`** (`tFAR = 0.77 → 0.79`, `SCF* = 0.758`, `0.00%` empty Fourier bins), achieving **sub-`3.0 Å` conical FSC across ALL 3,072 directions (`2.68 – 2.98 Å`, mean `2.82 Å`; toroidal `2.62 – 2.95 Å`)**.
- **Receptor TMD & Cortistatin-14 Pocket Reproducibility**: High-resolution (`6.5–2.6 Å`) half-map Pearson correlation increased from `0.9382 → 0.9550` (**`27.3%` noise drop**) across the MRGPRX2 7-TM bundle and from `0.8900 → 0.9141` (**`21.9%` noise drop**) inside the extracellular cortistatin-14 pocket (`full-band CC = 0.9544 → 0.9615`), while the re-optimized `alignments3D/alpha` distribution tightened into a clean symmetric unimodal peak (`σ = 0.139 → 0.097`) with the low-scale shoulder permanently eliminated.

### Next Step
- Advance to **Step 6: CTF Refinement & Per-Particle Motion Correction (`P11` → `P09` → `P12` → `P09`)**.
- First, delegate **CTF Refinement and Aberrations (`P11`)** to `task-p11-ctf-refinement-and-aberrations` on **`J1583.particles`** (`1,895,711` ptcls across `exp_group_id=0` & `1`), **`J1583.volume`**, and **`mask = J1583.mask_fsc_auto`**:
  1. Test Global CTF Refinement Variant A (`tilt + trefoil + aniso_mag`) vs Variant B (`tilt + trefoil + aniso_mag + tetrafoil + Cs`) in parallel across both H200 GPUs and compare both against a pre-CTF baseline via controlled `Homogeneous Reconstruction Only` (`homo_reconstruct` with `J1583.mask_fsc_auto`), inspecting 2D aberration fit patterns for both exposure groups (`0` and `1`) and GSFSC + domain half-map correlations;
  2. Test Local CTF Refinement (`per-particle defocus`) on the winning Global CTF output, inspecting 1D defocus landscapes (`Δdf` distribution & multi-minima check) and controlled `homo_reconstruct`, keeping Local CTF **only** if GSFSC and receptor/pocket half-map correlation genuinely improve.

---

## Entry 8a — Global & Local CTF Refinement Benchmark (`J1586`–`J1592`)

### Actions Run (`mask = J1583.mask_fsc_auto` Connected Across All Jobs, Fit Range `10.0–2.987 Å`)
- **`J1586`** (`ctf_refine_global` Variant A: `2` iters, `tilt + trefoil + anisomag`, GPU 0) vs **`J1587`** (`ctf_refine_global` **Variant B [WINNER]**: `2` iters, `tilt + trefoil + anisomag + tetrafoil + Cs`, GPU 1) run in parallel on `J1583.particles` (`1,895,711` ptcls) + `J1583.volume`.
- **`J1588` / `J1589` / `J1590`**: Controlled apples-to-apples `homo_reconstruct` (`refine_gs_resplit=false`, `refine_fsc_mask_opt=false`, `refine_nu_enable=false`, `mask=J1583.mask_fsc_auto`) comparing Pre-CTF (`J1583`), Variant A (`J1586`), and Variant B (`J1587`).
- **`J1591` → `J1592`**: Tested `ctf_refine_local` (per-particle defocus, `±2000 Å` search) on `J1587.particles` + controlled `homo_reconstruct` (`J1592`).

### Fitted Optical Aberrations (`J1587`, `p11_ctf_aberration_comparison.png`)
- **Group 0 (`20210311`, `723,918` ptcls)**: Beam tilt `[+0.0269, +0.0350] mrad` (`0.044 mrad @ 52.5°`), trefoil `381.4 Å`, tetrafoil `27,885 Å`, **`Cs = 3.0581 mm` (`ΔCs = +0.3581 mm`)**, anisotropic magnification **`0.2052% @ 157.27°`**.
- **Group 1 (`20210312`, `1,171,793` ptcls)**: Beam tilt `[-0.0872, +0.1963] mrad` (**`0.2148 mrad @ 114.0°`**, `4.9×` stronger coma than Group 0), trefoil `563.4 Å`, tetrafoil `45,454 Å`, **`Cs = 2.9945 mm` (`ΔCs = +0.2945 mm`)**, anisotropic magnification **`0.2469% @ 153.73°`**.
- **Physical significance**: Both independent sessions show high-SNR outer $k^4$ blue rings converging independently to $C_s \approx 3.00–3.06\text{ mm}$ ($\Delta C_s \approx +0.33\text{ mm}$ above nominal `2.70 mm`, removing an `~88°` CTF phase error at `2.70 Å`!) and identical projector-lens magnification anisotropy (`~0.21–0.25% @ ~155°`), reducing 2D phase residuals to pure white noise.

### Controlled `homo_reconstruct` Results & Local CTF Rejection
- **Pre-CTF (`J1588`)**: Official GSFSC **`2.85 Å`** (`2.848 Å` tight / `2.875 Å` corr, `B = -135.7 Å²`, mean `3.0–2.5 Å` corr FSC `0.0567`).
- **Global Variant A (`J1589`)**: Official GSFSC **`2.83 Å`** (`2.813 Å` tight / `2.840 Å` corr, `B = -133.3 Å²`, mean `3.0–2.5 Å` corr FSC `0.0921`).
- **Global Variant B (`J1590`, WINNER)**: Official GSFSC **`2.62 Å`** (**`-0.23 Å` jump before pose re-refinement!** `2.606 Å` tight / `2.620 Å` corr, **`B = -123.0 Å²`**, mean `3.0–2.5 Å` corr FSC **`0.2657` [`4.7×` Pre-CTF]**), improving high-res half-map CC across G-protein, 7-TM bundle, and cortistatin-14 pocket.
- **Local CTF (`J1591` → `J1592`, REJECTED)**: `99.87%` of particles shifted `< 500 Å` (`median |Δdf| = 51.2 Å`, `p95 = 159.2 Å`) with shallow multi-minima 1D defocus wells typical of ~140 kDa micelle complexes; degraded GSFSC (`2.606 → 2.615 Å` tight / `2.62 → 2.63 Å` headline), Guinier B (`-123.0 → -124.8 Å²`), and G-protein & 7-TM half-map CCs. **Rejected `J1591`; selected `J1587.particles`.**

### Next Step
- Message existing Consensus Refinement Specialist (`P09`, `70916005-baf7-41d3-969f-9275fb2f2310`) to run **Post-CTF Consensus Non-Uniform Refinement (P09 Phase 3)** on **`J1587.particles`** (`1,895,711` ptcls) + `J1583.volume`, enabling iterative per-group Global CTF refinement (`refine_ctf_global_refine=true` with `tilt + trefoil + tetrafoil + spherical` ON and `crg_do_anisomag=false` so fixed anisomag from `J1587` is applied stably without iterative re-fitting, `refine_defocus_refine=false`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`), ahead of P12 Reference-Based Motion Correction.

---

## Entry 8b — Post-CTF Consensus Non-Uniform Refinement & Nyquist Proximity Audit (`J1593`, `J1597`)

### Actions Run & Results
- **`J1593`** (`nonuniform_refine_new` on `J1587.particles` [`1,895,711` ptcls] + `J1583.volume` [`refine_res_init=30.0 Å`], `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, **`refine_ctf_global_refine=true`** with `tilt + trefoil + tetrafoil + spherical` ON, `crg_do_anisomag=false`, `refine_ignore_anisomag=false`, `refine_defocus_refine=false`): Completed in `122.3 min` across 11 passes (Iteration 010), retaining **`1,895,607` accepted particles (`99.995%`)** (`723,892` in `exp_group_id=0`, `1,171,715` in `exp_group_id=1`).
- **`J1597`** (`orientation_diagnostics` on `J1593.volume` + `J1593.particles` + `mask=J1593.mask_fsc_auto`): Completed in `59.3 s`.

### Resolution Leap, Cross-Session Optical Agreement & Nyquist Ceiling Discovery (`p09_consensus3_postctf_vs_j1583.png`)
- **GSFSC (`0.143`)**: Leaped by **`+0.31 Å`** from `2.87 Å` (`J1583`) → **`2.56 Å` phase-randomized corrected auto-tight** (**`2.519 Å` raw auto-tight = `90.3%` of `2.275 Å` Nyquist!**, `2.550 Å` loose res-mask, `2.9 Å` unmasked), outperforming the case study's `~2.64 Å` post-CTF benchmark!
- **Guinier B-factor**: Improved by **`+31.2 Å²`** (`-139.7 Å²` → **`-108.5 Å²`**), with `map_sharp` band-limit hitting **`2.293 Å` (clipped at Fourier radius `127.0 / 128`!)**.
- **Independent Session $C_s$ Convergence**: Session 1 (`20210311`) converged to **`Cs = 3.1412 mm`** and Session 2 (`20210312`) converged to **`Cs = 3.1426 mm`** (`0.04%` agreement across completely independent sessions!).
- **Directional Resolution & Nyquist Clipping (`J1597`)**: 3D conical FSC reached **`2.28 / 2.51 / 2.75 Å` (`best / mean / worst`)** (`SCF* = 0.764`, `0%` empty bins) — meaning our best viewing directions are already slamming against the `2.275 Å` Nyquist boundary of the `256 px` (`1.1375 Å/px`) Fourier crop!
- **Near-Nyquist (`3.6–2.4 Å` & `3.2–2.4 Å`) Domain Half-Map Correlation Surge**: `3.2–2.4 Å` half-map CC jumped `+58%` in G-protein (`0.483 → 0.765`), **`5.9×` in the MRGPRX2 7-TM bundle (`0.036 → 0.216`)**, and **`9.4×` inside the cortistatin-14 extracellular pocket (`0.004 → 0.041`)**, resolving distinct core 7-TM side-chain protrusions and a sharp unsharpened cortistatin-14 bridge across the pocket.

### Strategic Decision for P12 (Reference-Based Motion Correction)
- Because `J1593` (`2.52 Å` tight, `2.28 Å` best directional cFSC) is already saturating the `2.275 Å` Nyquist ceiling of the `320 → 256 px` crop, **RBMC (`P12`) will output polished particles at unbinned native pixel size `0.91 Å/px` (`320 × 320 px` box, Nyquist `1.820 Å`, `float16`, `~361.5 GiB` total across `1.90M` particles — fitting cleanly in our `950 GB` NVMe `/scratch`!)** so post-RBMC Consensus Refinement, Receptor Local Refinement (`P13`), and Ligand-Site 3D Classification (`P14`) suffer zero Fourier-crop Nyquist roll-off!
- Delegate **Per-Particle Motion and Dose Weighting (`P12`)** to `task-p12-per-particle-motion-and-dose-weighting`: split `J1504.exposures` and `J1593.particles` by `exp_group_id` (`0`: `50.74 e/Å²`, `1`: `47.87 e/Å²`), run RBMC hyperparameter & empirical dose-weight estimation (connecting `mask = J1593.mask_fsc_auto`), inspect the 60-frame empirical dose-weight plots for spurious late-frame high-frequency resurgence and apply the `1/5 ×` spatial-prior override for dose weights while keeping original motion hyperparameters for particle trajectory polishing across both H200 GPUs!

---

## Entry 8c — Two-Session Reference-Based Motion Correction & Unbinned `0.91 Å/px` Polishing (`J1598`–`J1690`)

### Actions Run
1. **Session Split (`J1598`, `J1599` `exposure_groups`)**: Split `J1504.exposures` (`11,531` → `4,020` in Group 0 [`50.74 e/Å²`] + `7,511` in Group 1 [`47.87 e/Å²`]) and `J1593.particles` (`1,895,607` → `723,892` in Group 0 + `1,171,715` in Group 1).
2. **Hyperparameter Search & `1/5 ×` Spatial-Prior Dose-Weight Fix (`mask_0 = J1593.mask_fsc_auto`, `compute_num_gpus = 2`)**:
   - Default Stage 1+2 (`J1600` Session 0, `J1601` Session 1) found optimal motion hyperparameters `h1 = 6.4276e-03, h2 = 500, h3 = 1.9641e-03` (S0) and `h1 = 6.3103e-03, h2 = 500, h3 = 3.7268e-02` (S1), **but** suffered severe spurious late-frame (`frames 50–60`) high-frequency resurgence in empirical dose weights (`Frame 60` weight at `2.00 Å` reached `7.37` [`2.56×` early peak] in S0 and `7.00` [`2.25×` early peak] in S1; `p12_rbmc_hyperparams_and_doseweights.png`).
   - Re-estimating empirical dose weights with **`1/5 ×` spatial-prior override** (`J1603` `h1 = 1.2855e-03` for S0; `J1623` `h1 = 1.2621e-03` for S1) suppressed Frame-60 high-frequency weights **109-fold at `2.55 Å` and 2,712-fold at `2.00 Å`** (S0) and **47-fold at `2.55 Å` and 725-fold at `2.00 Å`** (S1), concentrating high-frequency weight strictly in frames `2–12`.
3. **Combined Stage 3 Polishing & Unbinned `320 × 320 px` (`0.91 Å/px`, Nyquist `1.820 Å`, `float16`) Extraction**:
   - Paired original motion hyperparameters (`J1600`/`J1601`) with clean `1/5 ×` dose weights (`J1603`/`J1623`) via External hyperparameter jobs `J1632` & `J1633`, and ran Stage 3 polishing (`J1634` S0: **`723,656` polished ptcls**, median 60-frame path `14.8 Å`; `J1635` S1: **`1,171,347` polished ptcls**, median path `13.4 Å`; combined **`1,895,003` polished particles [`99.968%` retention]**).
   - Synced `alignments3D/shift = [0, 0]` and `psize_A = 0.91` (`J1688` + `J1689`) after verifying via image cross-correlation (`+0.612` vs `+0.011`) that RBMC (`recenter_particles=true`) physically centered the extracted `320 px` boxes while leaving pre-RBMC `alignments3D/shift` in passthrough metadata.
4. **Fixed-Pose Post-RBMC `homo_reconstruct` Check (`J1690` with `320³` resampled mask `J1686.mask`)**:
   - Even **before** pose/scale re-refinement or Non-Uniform regularisation, `J1690` reached **`2.43 Å` phase-randomized corrected GSFSC (`2.413 Å` tight, `B = -107.4 Å²`)** — `-0.19 Å` better than pre-RBMC fixed-pose `J1590` (`2.62 Å`), doubling mean `3.0–2.4 Å` corrected FSC (`0.216 → 0.430`), and pushing best directional cFSC past the old `2.275 Å` Fourier-crop ceiling to **`2.23 Å`**!

### Next Step
- Message existing Consensus Refinement Specialist (`P09`, `70916005-baf7-41d3-969f-9275fb2f2310`) to run **Final Post-RBMC Consensus Non-Uniform Refinement (`P09 Phase 4`)** on **`J1690.particles`** (`1,895,003` unbinned `320 × 320 px` @ `0.91 Å/px` polished particles) + **`J1690.volume`** (`refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, `refine_ctf_global_refine=true` with `tilt + trefoil + tetrafoil + spherical` ON and `crg_do_anisomag=false`), followed by `orientation_diagnostics` and spatial mapping of the MRGPRX2 7-TM bundle, micelle belt, G-protein interface, and cortistatin-14 extracellular pocket on the `320³ @ 0.91 Å/px` grid for P13 Focused Receptor Local Refinement!

---

## Entry 8d — Final Post-RBMC Unbinned `0.91 Å/px` Consensus Non-Uniform Refinement (`J1695`, `J1699`)

### Actions Run & Results
- **`J1695`** (`nonuniform_refine_new` on `J1690.particles` [`1,895,003` unbinned `320 × 320 px` @ `0.91 Å/px` polished ptcls, Nyquist `1.820 Å`, `361.45 GiB` cached on `/scratch` NVMe] + `J1690.volume` [`refine_res_init=30.0 Å`], `C1`, `refine_scale_min=true`, `refine_dynamic_mask_start_res=1.0 Å`, `refine_ctf_global_refine=true` with `tilt + trefoil + tetrafoil + spherical` ON, `crg_do_anisomag=false`, `refine_ignore_anisomag=false`): Completed in `117.8 min` (Iteration 008), retaining **`1,894,488` accepted particles (`99.973%`)** (`Cs = 3.1827 mm` in Group 0, `3.1562 mm` in Group 1).
- **`J1699`** (`orientation_diagnostics` on `J1695.volume` + `J1695.particles` + `mask=J1695.mask_fsc_auto`): Completed in `81.9 s`.

### Headline Consensus Achievement (`p09_consensus4_postrbmc_vs_j1593.png`)
- **GSFSC (`0.143`)**: Reached **`2.27 Å` phase-randomized corrected auto-tight** (**`2.255 Å` raw auto-tight**, `2.274 Å` loose res-mask, `2.6 Å` spherical, `2.8 Å` unmasked) — a **`+0.29 Å` leap** over post-CTF `J1593` (`2.56 Å`) and surpassing both the published Nature structure (`2.45 Å`) and the CryoSPARC case study (`2.41 Å`)!
- **Guinier B-factor & Band-Limit**: Improved to **`B = -94.6 Å²`** (`+52.2 Å²` shallower than initial consensus `J1562` `-146.8 Å²`), with `map_sharp` extending cleanly to `2.050 Å` (`radius 142/160`, smooth decay inside `1.820 Å` Nyquist).
- **3D Directional Isotropy (`J1699`)**: Conical `0.143` FSC **`2.11 / 2.24 / 2.44 Å` (`best / mean / worst`)** (`cFAR = 0.622`, `tFAR = 0.72`, `SCF* = 0.763`, `0.00%` empty bins) — **every single viewing direction across the entire sphere is sharper than `2.45 Å`!**
- **Domain Reproducibility & Motivation for `P13`**: `3.6–2.4 Å` half-map CC jumped to `0.9594` in G-protein (with `+0.275` half-map CC even in the sub-`2.4 Å` `[2.5–1.95 Å]` shell, resolving holes in aromatic rings!), **`0.5692` (`+40.2%` gain) in the MRGPRX2 7-TM bundle**, and **`0.3587` (`+57.4%` gain) inside the cortistatin-14 extracellular pocket**. Lowering the auto-sharpened map contour (`lvl = 0.083`) to view distal TMD ends produces expected sharpening-artefact blobs around the ultra-rigid G protein while distal receptor/ligand density remains partially blurred by receptor–G-protein inter-domain flexibility.
- **`320³ @ 0.91 Å/px` Domain Geometry Mapped (`p09_J1695_receptor_geometry_for_p13.json`)**: 7-TM axis at `(x, y) = [162.70, 169.45]` vox (`[148.06, 154.20] Å`), sharp protein-to-micelle radial density trough at **`r = 22.5 Å` (`24.7 vox`)** separating 7-TM helices (`r ≤ 22.0 Å`) from the `23.5–47.0 Å` detergent micelle belt, Gα5/receptor intracellular waist at `z_vox = 158`, 7-TM helices `z_vox ∈ [163, 212]`, and cortistatin-14 extracellular pocket at `z_vox ∈ [196, 212]` (`center z_vox = 203.4`).

### Next Step
- Advance to **Step 7: Focused Refinement of the Receptor (`P13`)** via `task-p13-focused-refinement-of-the-receptor` on **`J1695.particles`** (`1,894,488` ptcls, already 100% cached on `/scratch` NVMe) + **`J1695.volume`**:
  1. Build a surgical, de novo density-derived **receptor TMD + cortistatin-14 pocket soft mask** on `320³ @ 0.91 Å/px` (`r ≤ 22.5 Å` micelle-trough cut, `z_vox ∈ [158, 218]`, explicitly enclosing the full orthosteric pocket + extracellular peptide entrance, dilated `~3.5 Å` [`4 px`] with `~18 Å` [`20 px`] soft cosine padding), import into `W26`, and visually audit `0.99 / 0.50 / 0.02` mask contours on `J1695` slices before refinement;
  2. Run CryoSPARC **Local Refinement** (`new_local_refine`) with fulcrum centered on the receptor mask centroid, Gaussian pose/shift priors ON, per-iteration rotation/shift recentering ON, `10°` rotation / `5 Å` shift extents, `init_res = 4.5 Å`, and Non-Uniform regularisation ON (plus a parallel second variant on GPU 1 testing tighter overfitting-guarded priors/mask so both H200 GPUs work simultaneously), rigorously checking for zero radial spike/plate overfitting artefacts and evaluating TMD helix & cortistatin-14 pocket density!

---

## Entry 9 — Focused Local Refinement of the MRGPRX2 Receptor & Cortistatin-14 Site (`J1700`–`J1703`)

### Anatomical Discovery & De Novo Mask Construction (`27.12°` Membrane Tilt)
- Fitting the oblate LMNG/GDN/CHS micelle torus in `J1695_008_volume_map.mrc` (`320³ @ 0.9100 Å/px`) revealed that the true bilayer normal is tilted **`27.12°` from `+Z`** (`n_mem = [0.13074, 0.43671, 0.89005]`, 7-TM center `[159.94, 165.17, 184.38]` vox). In this membrane-aligned `(u, v, w)` frame, `100%` of mid-bilayer 7-TM protein voxels lie inside `r_perp ≤ 21.5 Å` surrounded by a **zero-protein trough (`r_perp = 22.0–26.0 Å`)**.
- Built and verified (`p13_mask_verification.png`) two topological-hole-free `20 Å`-smoothed de novo receptor+pocket soft masks (`masks/p13_receptor_ligand_mask_vA.mrc` → **`J1700`**, `4 px` [`3.64 Å`] dilation + `18 px` [`16.38 Å`] cosine pad, `w ≥ -25.0 Å` retaining Gα5 cavity hook; and tighter G-protein-free `masks/p13_receptor_ligand_mask_vB_tight.mrc` → **`J1701`**, `3 px` [`2.73 Å`] dilation + `13 px` [`11.83 Å`] pad, `1.27%` G-protein `≥ 0.50`), both enclosing `100%` of all 7 TM helices, ICLs, ECLs, and the orthosteric pocket + entrance dome at `mask ≥ 0.99`.

### Parallel `new_local_refine` Benchmark (`J1702` Winner vs `J1703`)
- **`J1702` (Variant A — WINNER, GPU 0)**: `J1695.particles` (`1,894,488` ptcls, `0` rejected) + `J1695.volume` + static `J1700.imported_mask_1`, fulcrum at mask COM `(161.2, 167.2, 187.0)` vox, Gaussian priors ON (`sigma_prior_r=15°, sigma_prior_s=7 Å`), per-iter rotation/shift recentering ON, `10.0° / 5.0 Å` search extents, `refine_res_init = 4.5 Å`, Non-Uniform ON; converged Iteration 003 (`114.9 min`).
- **`J1703` (Variant B, GPU 1)**: Tighter `Mask vB` (`J1701`) + tighter `7° / 3.5 Å` priors & extents, `init_res = 4.0 Å`; converged Iteration 004 (`153.4 min`).
- **Why `J1702` Won (`p13_local_vs_consensus_comparison.png`, `p13_overfitting_and_cortistatin14_audit.png`)**:
  - Real receptor–G-protein hinge motion has `median Δrot = 8.47°` (`p90 = 18.17°`) and `median Δshift = 1.66 Å`; `J1702` tracked the full hinge distribution cleanly, achieving **`2.59 Å` (`2.587 Å`) clean G-protein-free receptor+ligand corrected GSFSC** (`2.62 Å` CryoSPARC auto-tight corrected / `2.598 Å` raw auto-tight, `B = -100.6 Å²`, surpassing the case study's `2.69 Å`).
  - **`3.6–2.4 Å` half-map correlation surged `+23.0%` in the 7-TM bundle (`0.5692 → 0.7001`) and `+67.3%` inside the cortistatin-14 pocket (`0.3587 → 0.6002` vs `0.4771` in `J1703`)**, while outer solvent/micelle noise dropped `2.5×` (`0.1959 → 0.0780`) with **zero radial plates, spikes, or streaks** (sub-`2.4 Å` outer annulus half-map `CC = -0.0053`).
  - **`P15` preview confirmed**: `J1702`'s auto-tightened `mask_fsc_auto` retained a `15.0%` intracellular G-protein coupling nub causing an expected `0.113` dip at `3.4 Å` in CryoSPARC's corrected FSC; evaluating with G-protein-free `Mask vB` (`J1701`) eliminates G-protein bleed (`2.587 Å` corrected FSC).
  - **Cortistatin-14 density & heterogeneity diagnosis**: Unsharpened `J1702` resolves a strong, continuous `2,545 Å³` ligand mass centered at **`[162.76, 173.84, 202.81]` vox** (`[148.11, 158.19, 184.56] Å`, bounding box `x ∈ [152, 174], y ∈ [162, 187], z ∈ [192, 218]`), with a dense horseshoe/arc core at the pocket floor (`z = 195–204`) extending into an upper entrance lobe (`z = 205–216`) that **partially fragments upon `-100.6 Å²` sharpening** (`52.6%` retention), indicating coexisting binding conformations.

### Next Step
- Advance to **Step 8: Ligand-Site Heterogeneity (`P14`)** via `task-p14-ligand-site-heterogeneity` on **`J1702.particles`** (`1,894,488` receptor-aligned unbinned `0.91 Å/px` particles) + **`J1702.volume`**:
  1. Construct & visually verify a de novo **cortistatin-14 orthosteric pocket focus mask** around `[162.76, 173.84, 202.81]` vox (sized to enclose 100% of deep + entrance peptide conformations without swallowing rigid 7-TM helix backbones or triggering tiny-mask missing/hyper-dense artefacts);
  2. Run CryoSPARC **3D Classification (no alignment)** (`10 classes`, `O-EM batch size = 20,000` per class, `O-EM learning rate init = 1.0`, `class similarity = 0.0`, `filter resolution = 3.5 Å`; plus a parallel reproducibility/mask-size verification run on GPU 1!);
  3. Reconstruct all 10 classes at full `320³ @ 0.91 Å/px` sampling (**`Heterogeneous Reconstruction Only`**), compute **de novo receptor-subtracted ligand difference maps** in ChimeraX + 27°-tilted pocket tomographic slices to classify all 10 classes by cortistatin-14 conformation (e.g., circular/cyclic disulfide-bonded ordered, linear TCEP-reduced ordered, partly ordered, poorly ordered), and pool & reconstruct each distinct binding state via **`Homogeneous Reconstruction Only`** (preserving `J1702`'s gold-standard split)!






















---

## Entry 10a — De Novo Cortistatin-14 Ligand-Pocket Focus Masks & Parallel Focused 3D Classification (`J1710`–`J1713`)

### De Novo Shallow Vestibule Pocket Tomography & Focus Mask Calibration (`p14_ligand_mask_verification.png`)
- **Direct 3D membrane-frame tomography of `J1702` (`320³ @ 0.9100 Å/px`)**:
  - Along the `27.12°`-tilted membrane normal `n_mem = [0.13074, 0.43671, 0.89005]` centered at `ctr0 = [159.94, 165.17, 184.38]` vox, MRGPRX2 exhibits its characteristic shallow, wide-open extracellular vestibule (`w ∈ [+10.2, +30.5] Å`) sitting above the rigid `TM6–TM3` / `W243^6.55` pocket floor (`w ≈ +6..+10 Å`, `vsh ≈ 0.50`), with the `2,545 Å³` unsharpened cortistatin-14 blob centered dead on the pocket axis (`u1 = +0.12 Å, u2 = -0.30 Å, w = +18.71 Å`, `[162.76, 173.84, 202.81]` vox) and extending into an upper solvent-exposed loop dome (`w = +23..+30 Å`) where `-100.6 Å²` auto-sharpened density fragments.
- **Two calibrated, tiny-mask-artefact-free focus masks built de novo in `$WORK_DIR/scripts/p14_build_ligand_masks.py` (no external PDB)**:
  - **`J1710` (`p14_cortistatin14_focus_mask_v1.mrc` — Primary Pocket + Solvent-Entrance Focus Mask)**: Carves the de novo cortistatin-14 cavity seed (`r_pkt ≤ 9.8 Å`, `w ∈ [+10.2, +30.5] Å`, `vu_lp ≥ 0.022`) unified with an unobstructed pocket-mouth dome up to `w = +30.8 Å` (`+6–7 Å` solvent headroom for flexible linear C-termini and cyclic loops), dilated `2.0 px` (`1.82 Å`) + `8.0 px` (`7.28 Å`) raised-cosine soft edge (`core ≥ 0.99 = 8,513.1 Å³`, `w ∈ [+8.07, +32.74] Å`, `z_vox ∈ [191, 220]`, `98.93%` `≥0.99` coverage of `P13` peptide blob, weighted integral `17,815.8 Å³`, `100.0%` bounded inside `J1700` & `J1701` receptor masks with `0.000` micelle/G-protein bleed).
  - **`J1711` (`p14_cortistatin14_focus_mask_v2.mrc` — Broader `molmap`-`0.0063`-Style Vestibule Control)**: Expands dilation to `4.0 px` (`3.64 Å`) + `9.0 px` (`8.19 Å`) soft edge (`core ≥ 0.99 = 13,051.9 Å³`, `w ∈ [+6.17, +34.64] Å`, weighted integral `27,044.0 Å³`, `100.0%` coverage of `P13` peptide blob, `100.0%` inside `J1700`/`J1701`).
  - Also saved **`$WORK_DIR/masks/p14_non_ligand_receptor_sub_mask.mrc`** (`0.0` inside the `7,529 Å³` inner cortistatin-14 cavity, `2.73 Å` cosine taper to `1.0` across the surrounding 7-TM helices, pocket floor, micelle, and G-protein) for de novo `3.0 Å` receptor-subtracted ligand difference maps.

### Parallel 10-Class Focused 3D Classification Without Alignment (`J1712` & `J1713`)
- **`J1712` (Primary Run 1, GPU 0)**: `class_3D` on `J1702.particles` (`1,894,488` ptcls) + `mask = J1700.imported_mask_1` (solvent mask `S`) + `mask_focus = J1710.imported_mask_1` (focus mask `F`, verified log formula `S * (F * V_k + (1 - F) * V_consensus)`), `K = 10` classes, `target_res = 3.5 Å` (`180³ @ 1.6178 Å/px` comparison grid), `oem_batch_size = 20,000` per class, `online_em_lr_init = 1.0`, `class_anneal_beta = 0.0` (`class similarity = 0`), `mixing = false`, `force_resplit = false` (preserves `J1702` gold-standard split), `use_anisomag = true`, random seed `1456740508`.
- **`J1713` (Sensitivity / Reproducibility Run 2, GPU 1)**: Identical settings on `J1702.particles` + `mask = J1700.imported_mask_1` with broader `mask_focus = J1711.imported_mask_1`, independent random seed `820033020`, running concurrently on GPU 1.

---

## Entry 10b — Full-Sampling 10-Class Reconstructions (`J1728`, `J1729`), De Novo Ligand Difference Maps & 4-State Cortistatin-14 Audit

### `class_3D` Convergence & Full-Sampling `hetero_reconstruct_new` (`320³ @ 0.9100 Å/px`)
- **`J1712` (Primary Run 1, `Focus Mask v1` `J1710`, GPU 0)**: Converged cleanly in `19 O-EM + 3 F-EM` iterations (`111.8 min` compute, `112.6 min` total), retaining **`1,894,346` particles (`99.9925%`)** (`142` nonpositive-scale rejections) with **`Mean Per-Particle Class ESS = 2.697`** (`median = 2.463`, `p10–p90 = [1.227, 4.493]`, Shannon perplexity `3.496`), uniform `9.84% – 10.23%` class populations (`186,427 – 193,774` ptcls/class), `2.77%` final iteration assignment swap (`Mean KL = 0.002 bits`), exact bit-for-bit preservation of `J1702` poses, physical shifts, and gold-standard half-set splits (`49.4% – 50.4%` Half-Set A across all 10 classes), and **zero tiny-mask artefacts** (`focus-mask / 7-TM core RMS ratio = 0.584 – 0.628` uniformly across all 10 classes; zero hollow or hyper-dense plug classes).
- **`J1713` (Control Run 2, `Broad Focus Mask v2` `J1711`, GPU 1)**: Converged in `19 O-EM + 3 F-EM` iterations (`113.9 min`), retaining **`1,894,345` particles** with **`Mean Class ESS = 2.654`** (`median = 2.415`, Shannon perplexity `3.436`), uniform `9.62% – 10.28%` populations, and zero tiny-mask artefacts (`RMS ratio = 0.557 – 0.582`).
- **`J1728` & `J1729` (`hetero_reconstruct_new`, `320³ @ 0.9100 Å/px`, `refine_gs_resplit = false`, `mask = J1701.imported_mask_1`)**: Reconstructed all `10 + 10 = 20` full-sampling unsharpened maps, half-maps, and sharpened maps in `16.0 min` concurrently across GPU 0 and GPU 1. *(Note: unqueued legacy `J1726`/`J1727` `hetero_reconstruct` placeholders were superseded immediately by v5.1.2 `hetero_reconstruct_new` `J1728`/`J1729`, which natively consume `alignments3D_multi`.)*

### Model-Free `3.0 Å` Receptor-Subtracted Difference Maps, Multi-Angle Backbone Audit & Cross-Run Reproducibility (`p14_all10_classes_difference_maps.png`, `p14_all10_pure_ligand_4angles.png`, `p14_all10_classes_raw_slices.png`, `p14_reproducibility_run2_check.png`)
- Subtracting the `3.0 Å` Butterworth-filtered, mid-TMD gain-matched non-ligand receptor density `M_non_lig_receptor * ρ_J1702^(3Å)` (funnel-tapered shallow vestibule cavity `4,443.8 Å³`, zero external PDB!) and rendering all 10 classes in UCSF ChimeraX at a **single common contour level `0.0720`** (`surface dust size 5`, plus multi-angle pure-ligand views at `0.076` and high-contour `0.088` backbone core) alongside direct unsubtracted `27.12°` membrane-plane raw slices (`w = +15.5, +20.5, +25.5 Å` + longitudinal) separates the 10 classes of `J1712 → J1728` into **four physically and topologically distinct cortistatin-14 binding states**, all independently reproduced in GPU-1 Run 2 (`J1713 → J1729`, mean best-match pocket `CC = 0.749`, up to `0.810`):
  1. **Pool 1 — Circular / Cyclic Disulfide-Intact Ordered (`Classes 1 + 2`: `375,691` ptcls, `19.83%`; plus standout pure `Class 1`: `189,264` ptcls, `9.99%`)**:
     - `Class 1` (`189,264` ptcls, `Vol = 1,076.1 Å³`, `Mass = 155.1` [#1 highest], `b1 = 6`, `RC = 3.10`) and `Class 2` (`186,427` ptcls, `Vol = 951.0 Å³`, `b1 = 6`, `RC = 3.10`) both resolve a **continuous, unbroken `360°` closed macrocyclic O-ring** even at high backbone contour `0.088`, corresponding to disulfide-intact cyclic cortistatin-14 (`Cys2–Cys13` disulfide closed over the upper vestibule `w = +18..+27 Å` around a clear central ring hole, anchored at the base by `Lys3` in acidic sub-pocket 1 and bulky `Phe5/Phe6/Trp7` in hydrophobic sub-pocket 2). Independently reproduced in Run 2 (`R2_C7` [`CC = 0.764`] and `R2_C5` [`CC = 0.766, RC = 3.10`]).
  2. **Pool 2 — Linear Ordered (TCEP-Reduced Extended / Arched Open Chain, `Classes 0 + 3 + 5`: `576,773` ptcls, `30.45%`)**:
     - `Class 3` (`193,774` ptcls, `Vol = 1,030.1 Å³`, `Mass = 152.6` [#2 highest], `b1 = 0` [zero ring closure!], `Elong = 1.47`), `Class 5` (`192,928` ptcls, `Vol = 906.5 Å³`), and `Class 0` (`190,071` ptcls, `Vol = 876.4 Å³`) form the tightest mutually correlated cluster in the `10 × 10` matrix (`CC(C3,C5) = 0.628`, `CC(C0,C5) = 0.606`) and resolve a **single continuous, unbranched open C-/U-shaped linear peptide arch** from the buried N-terminal anchor across the upper vestibule wall with an **unambiguous open gap where TCEP cleaved the `Cys2–Cys13` disulfide bond**. Independently reproduced in Run 2 (`R2_C6` [`CC = 0.810`] and `R2_C3` [`CC = 0.760`]).
  3. **Pool 3 — Partly Ordered (Ordered Buried N-Terminal `Pro1–Trp7` Anchor, Disordered Solvent-Exposed C-Terminal Tail, `Classes 7 + 8`: `376,838` ptcls, `19.89%`)**:
     - `Class 7` (`190,169` ptcls, `Buried/Mid/Upper = 279 / 410 / 93 Å³`, `Peak = 0.283`) and `Class 8` (`186,669` ptcls, `Buried/Mid/Upper = 274 / 483 / 155 Å³`, `Peak = 0.254`) retain crisp, continuous V-shaped buried + mid-pocket N-terminal/aromatic core density (`w = +13..+22 Å`) at `0.088` while the upper solvent entrance (`w ≥ +24.5 Å`) is devoid of C-terminal density (`93–155 Å³`). Independently reproduced in Run 2 (`R2_C0` [`CC = 0.751`] and `R2_C2/C4`).
  4. **Pool 4 — Poorly Ordered / Diffuse Pose-Mixed (`Classes 4 + 6 + 9`: `565,044` ptcls, `29.83%`)**:
     - `Class 4` (`187,146` ptcls, lowest peak `0.215` & weakest buried anchor `203.5 Å³`), `Class 6` (`190,465` ptcls, breaks into 3 detached islands at `0.088` with a smeared upper cap), and `Class 9` (`187,433` ptcls, lowest total volume `767.9 Å³` & fragmented upper specks) all fragment into disconnected blobs at `0.088`, reflecting residual pose heterogeneity / low-occupancy disorder.

###Queued Gold-Standard Pooled `homo_reconstruct` Jobs (`J1734`–`J1738`)
- Queued `J1734` (`Pool 1 Circular C1+C2`, `375,691` ptcls), `J1735` (`Pool 2 Linear C0+C3+C5`, `576,773` ptcls), `J1736` (`Pool 3 Partly Ordered C7+C8`, `376,838` ptcls), `J1737` (`Pool 4 Poorly Ordered C4+C6+C9`, `565,044` ptcls), and `J1738` (`Pool 1-Pure Standout Single Circular Class C1`, `189,264` ptcls), all with `refine_gs_resplit = false`, `refine_nu_enable = false`, `refine_fsc_mask_opt = false`, and `mask = J1701.imported_mask_1`.

---

## Entry 10c — Gold-Standard Reconstructions of All Separated Cortistatin-14 Binding States (`J1734`–`J1738`)

### Actions Run & Gold-Standard Integrity Verification (`p14_pooled_states_comparison.png`, `p14_pooled_states_summary.json`)
- All five `Homogeneous Reconstruction Only` (`homo_reconstruct`) jobs completed in `1.9 – 4.2 min` each (`7.5 min` wall-clock across GPU 0 & GPU 1) at full `320³ @ 0.9100 Å/px` sampling with `refine_gs_resplit = false`, `refine_nu_enable = false`, `refine_fsc_mask_opt = false`, and G-protein-free receptor+ligand static mask `J1701.imported_mask_1`:
  - **100.0000% UID-by-UID match** to `J1702` gold-standard half-set split (`A`/`B`) verified offline across all 5 reconstructions (`disjoint 4-pool overlap = 0` particles; `375,691 + 576,773 + 376,838 + 565,044 = 1,894,346` particles = `99.9925%` of `J1702`).

### Quantitative & Structural Summary of Separated Cortistatin-14 Binding States (Evaluated with Clean G-Protein-Free Mask `J1701`)
1. **`J1734` — Pool 1: Circular / Cyclic Disulfide-Intact Ordered (`J1712` `C1 + C2`, `375,691` ptcls [`19.83%`], Split A/B = `187,049 / 188,642` [`49.79% A`])**:
   - **Clean Receptor+Ligand GSFSC (`0.143` corr / tight, `0.50` corr)**: **`2.74 Å` (`2.741 Å` / `2.716 Å`, `3.122 Å`)**; auto Guinier `B = -94.0 Å²`.
   - **Half-Map Pearson CC**: 7-TM `0.9202` (`6.5–2.6 Å`) / `0.5310` (`3.6–2.4 Å`); Cortistatin-14 Pocket **`0.8808` (full)** / **`0.8599` (`6.5–2.6 Å`)** / **`0.3155` (`3.6–2.4 Å`)**.
   - **Structure**: Resolves an unbroken `360°` closed macrocyclic peptide ring (`Cys2–Cys13` disulfide intact) around an open central ring cavity that remains completely continuous and closed upon gentle `-55 Å²` sharpening with resolved aromatic/basic side-chain protrusions.
2. **`J1738` — Pool 1-Pure: Standout Pure Circular-Ordered Single Class (`J1712` `C1` alone, `189,264` ptcls [`9.99%`], Split A/B = `94,973 / 94,291` [`50.18% A`])**:
   - **Clean Receptor+Ligand GSFSC (`0.143` corr / tight, `0.50` corr)**: **`2.79 Å` (`2.794 Å` / `2.769 Å`, `3.197 Å`)**; auto Guinier `B = -92.1 Å²`.
   - **Half-Map Pearson CC**: 7-TM `0.9015` (`6.5–2.6 Å`) / `0.4076` (`3.6–2.4 Å`); Cortistatin-14 Pocket **`0.8851` (full)** / **`0.8663` (`6.5–2.6 Å`, `+0.0064` higher than pooled `C1+C2`!)** / `0.2618` (`3.6–2.4 Å`).
   - **Structure**: Avoids the ~`25°` solvent-ring tilt variation between `C1` and `C2`, yielding even crisper individual side-chain knobs around the upper disulfide macrocycle at `B = -55 Å²` (ideal to compare alongside `J1734` during `P16` cyclic peptide model building!).
3. **`J1735` — Pool 2: Linear Ordered (TCEP-Reduced Extended / Arched Strand, `J1712` `C0 + C3 + C5`, `576,773` ptcls [`30.44%`], Split A/B = `288,169 / 288,604` [`49.96% A`])**:
   - **Clean Receptor+Ligand GSFSC (`0.143` corr / tight, `0.50` corr)**: **`2.71 Å` (`2.711 Å` / `2.684 Å`, `3.091 Å`)**; auto Guinier `B = -94.8 Å²`.
   - **Half-Map Pearson CC**: 7-TM `0.9287` (`6.5–2.6 Å`) / `0.5975` (`3.6–2.4 Å`); Cortistatin-14 Pocket **`0.8980` (full)** / **`0.8742` (`6.5–2.6 Å`)** / **`0.3496` (`3.6–2.4 Å`)**.
   - **Structure**: Shares the exact buried N-terminal anchor (`Lys3` in acidic sub-pocket 1 + `Phe5/Phe6/Trp7` across `W243^6.55` in sub-pocket 2), while the TCEP-reduced C-terminal segment sweeps as a continuous, unbranched open horseshoe arch across the upper vestibule with a ~`5–6 Å` break where the `Cys2–Cys13` disulfide is reduced; stays 100% continuous at `B = -55 Å²`.
4. **`J1736` — Pool 3: Partly Ordered (Ordered Buried N-Terminal `Pro1–Trp7` Anchor, Disordered C-Terminus, `J1712` `C7 + C8`, `376,838` ptcls [`19.89%`], Split A/B = `189,396 / 187,442` [`50.26% A`])**:
   - **Clean Receptor+Ligand GSFSC (`0.143` corr / tight, `0.50` corr)**: **`2.75 Å` (`2.750 Å` / `2.726 Å`, `3.126 Å`)**; auto Guinier `B = -93.7 Å²`.
   - **Half-Map Pearson CC**: 7-TM `0.9195` (`6.5–2.6 Å`) / `0.5148` (`3.6–2.4 Å`); Cortistatin-14 Pocket **`0.8993` (full)** / **`0.8671` (`6.5–2.6 Å`)** / **`0.2974` (`3.6–2.4 Å`)**.
   - **Structure**: Strong, well-resolved V-shaped N-terminal + `Trp7` core in the buried lower pocket (`w = +13..+22 Å`) at `B = -55 Å²`, with the solvent-exposed C-terminal half (`Lys8–Lys14`) disordered above `w = +23 Å`.
5. **`J1737` — Pool 4: Poorly Ordered / Diffuse Pose-Mixed (`J1712` `C4 + C6 + C9`, `565,044` ptcls [`29.83%`], Split A/B = `282,549 / 282,495` [`50.01% A`])**:
   - **Clean Receptor+Ligand GSFSC (`0.143` corr / tight, `0.50` corr)**: **`2.70 Å` (`2.701 Å` / `2.696 Å`, `3.078 Å`)**; auto Guinier `B = -95.6 Å²`.
   - **Half-Map Pearson CC**: 7-TM `0.9284` (`6.5–2.6 Å`) / `0.5930` (`3.6–2.4 Å`); Cortistatin-14 Pocket `0.8617` (full — lowest despite `565k` ptcls!) / `0.8639` (`6.5–2.6 Å`) / `0.3485` (`3.6–2.4 Å`).
   - **Structure**: Crisp `2.70 Å` 7-TM receptor helices surrounding weak, disconnected ligand blobs that fragment upon `-55 Å²` sharpening due to residual C-terminal/loop conformational heterogeneity.

### Handoff to `P15` & `P16`
- All 5 gold-standard state reconstructions (`J1734`, `J1738`, `J1735`, `J1736`, `J1737`) are complete with independent half-maps (`map_half_A`, `map_half_B`), unsharpened maps (`map`), and masks ready for `P15` (formal receptor+ligand FSC mask validation & local resolution estimation) and `P16` (manual `-50 to -60 Å²` / local sharpening and atomic peptide model building for the Circular-Ordered, Linear-Ordered, and Partly-Ordered states).

---

## Entry 11 — Dedicated Receptor+Cortistatin-14 FSC Mask, Official `Validation (FSC)` & 3D Local Resolution (`J1739`–`J1751`)

### Dedicated `15 Å` Receptor+Cortistatin-14 FSC Mask (`J1739`)
- Built `$WORK_DIR/masks/p15_receptor_cortistatin14_fsc_mask.mrc` (`320³ @ 0.9100 Å/px` → imported as **`J1739.imported_mask_1`**) from `15.0 Å`-smoothed connected MRGPRX2 7-TM+ICL+ECL density unioned with all 5 separated cortistatin-14 peptide envelopes (`6.0 px` [`5.46 Å`] Euclidean dilation + `10.0 px` [`9.10 Å`] raised-cosine soft edge).
- **Mask audit (`p15_fsc_mask_audit.png`)**: Eliminated both flaws of CryoSPARC's `J1702.mask_fsc_auto` (`14.97%` G-protein bleed AND clipping of `18.4%` of the upper peptide loop!), achieving **`0.000%` G-protein `≥ 0.50`**, **`0.000%` outer micelle `≥ 0.50`**, **`99.17%` 7-TM+ICL+ECL `≥ 0.99`**, and **`100.00%` (`min = 1.0000`) coverage across all 5 cortistatin-14 states** (`core ≥ 0.99 = 87,197 Å³`, integral `139,293 Å³`).

### Official CryoSPARC `Validation (FSC)` (`J1740`–`J1745`, `validate_do_noisesub=true`) & `Local Resolution` (`J1746`–`J1751`, `FSC=0.5, AWF=6, step=1`)
- **`J1702` Parent Focused Receptor (`1,894,488` ptcls, `J1745`/`J1751`)**: Official `FSC=0.143` **`2.60 Å` corr** (`2.58 Å` tight); local resolution `2.39 Å` (`7-TM core`), `2.49 Å` (`buried peptide anchor`), `3.01 Å [IQR 0.63 Å, p90 4.24 Å]` (`upper peptide loop` — wide spread from conformational mixing).
- **`J1734` State 1 — Circular/Cyclic Pooled (`C1+C2`, `375,691` ptcls [`19.8%`], `J1740`/`J1746`)**: Official `FSC=0.143` **`2.72 Å` corr** (`2.71 Å` tight, `FSC=0.50` `3.18 Å`); local resolution **`2.61 Å` (`7-TM`)**, **`2.69 Å` (`buried anchor`)**, **`3.00 Å [IQR 0.26 Å]` (`upper cyclic loop`, `2.96 Å` across `1,516` occupied ring voxels)**.
- **`J1738` State 1b — Pure Circular (`C1`, `189,264` ptcls [`10.0%`], `J1741`/`J1747`)**: Official `FSC=0.143` **`2.77 Å` corr** (`2.77 Å` tight, `FSC=0.50` `3.24 Å`); local resolution `2.69 Å` (`7-TM`), `2.73 Å` (`buried anchor`), **`3.02 Å [tightest IQR 0.22 Å, best p90 3.26 Å]` (`upper cyclic loop`, `3.00 Å` across `1,774` occupied ring voxels — zero `>3.3 Å` patches around `Cys2–Cys13`)**.
- **`J1735` State 2 — Linear Ordered (`C0+C3+C5`, `576,773` ptcls [`30.4%`], `J1742`/`J1748`)**: Official `FSC=0.143` **`2.69 Å` corr** (`2.68 Å` tight, `FSC=0.50` `3.19 Å`); local resolution **`2.58 Å` (`7-TM`)**, **`2.65 Å` (`buried anchor`)**, **`3.03 Å [IQR 0.28 Å]` (`upper open C-arch`, `1,200` occupied voxels)**.
- **`J1736` State 3 — Partly Ordered (`C7+C8`, `376,838` ptcls [`19.9%`], `J1743`/`J1749`)**: Official `FSC=0.143` **`2.72 Å` corr** (`2.72 Å` tight, `FSC=0.50` `3.17 Å`); local resolution `2.62 Å` (`7-TM`), `2.69 Å` (`buried anchor`), `3.07 Å [IQR 0.33 Å]` (`upper mouth`, C-terminus disordered).
- **`J1737` State 4 — Poorly Ordered (`C4+C6+C9`, `565,044` ptcls [`29.8%`], `J1744`/`J1750`)**: Official `FSC=0.143` **`2.71 Å` corr** (`2.69 Å` tight, `FSC=0.50` `3.12 Å`); local resolution `2.58 Å` (`7-TM`), `2.65 Å` (`buried anchor`), `3.09 Å [IQR 0.42 Å, p90 3.49 Å]` (fragmented pose-mixed ligand).
- **Decision**: Carry **both `J1734` (Pooled Cyclic State 1) and `J1738` (Conformationally Pure Cyclic State 1b)** alongside `J1735` (Linear State 2), `J1736` (Partly-Ordered State 3), `J1737` (Poorly-Ordered State 4), `J1702` (Parent Receptor Consensus), and `J1695` (`2.27 Å` Whole-Complex Consensus) into `P16` and final deliverables!

### Next Step
- Delegate **Sharpening, Atomic Peptide Model Building & Structural Interpretation (`P16`)** to `task-p16-sharpening-model-building-and-interpretation`:
  1. Optimize sharpening across all final maps via CryoSPARC `Sharpening Tools` (`B = -50, -55, -60 Å²` vs auto `-92..-101 Å²`) and `Local Filtering` (`local_filter` using `J1746`–`J1751` `map_locres`, plus optional `LocScale`/`DeepEMhancer` cross-check strictly audited against unsharpened & half-maps);
  2. Build, verify sequence register (`Trp7` + `Phe5/Phe6/Phe10` + `Lys3/Lys8` + intact vs TCEP-reduced `Cys2–Cys13` disulfide!), refine in **`phenix.real_space_refine`** (with surrounding MRGPRX2 pocket framework so peptide interactions & pocket geometry are physically restrained), and validate (`MolProbity`, `half-map / full-map FSC`, per-residue `CC_mask` & atom resolvability) atomic models of **cortistatin-14** for **State 1: Cyclic Ordered (`J1734`/`J1738`)**, **State 2: Linear Ordered (`J1735`)**, and **State 3: Partly Ordered N-terminal Core (`J1736`)**!

---

## Entry 12 — Sharpening Optimization, De Novo Cortistatin-14 Atomic Model Building, Validation & Final Packaging (`J1753`–`J1768`)

### 1. Systematic Sharpening Optimization (`J1753`–`J1768`) & `DeepEMhancer` Audit (`p16_sharpening_optimization.png`)
- Scanned manual global B-factors (`B = -50, -55, -60 Å²` via CryoSPARC `sharpen` with `J1739.imported_mask_1`) against Unsharpened (`B = 0 Å²`) and Auto-Guinier (`B = -92.1` to `-100.6 Å²`) on `J1734` (`J1753`–`J1755`) and `J1735` (`J1756`–`J1758`):
  - **`B = -55.0 Å²` achieved the global maximum in connected peptide-loop backbone continuity (`MainFrac@750vox`)** for both **State 1 Cyclic (`J1734` → `J1754`: `0.5933` vs `0.5480` Auto)** and **State 2 Linear (`J1735` → `J1757`: `0.6227` in `4` islands vs `0.5213` in `8` islands Auto)** while sharpening 7-TM side-chain contrast by `+11.0%` and retaining `100.0%` `≥ 2.0σ` dual raw half-map support.
  - Completed official `B = -55.0 Å²` CryoSPARC `sharpen` (`J1754`, `J1759`, `J1757`, `J1760`, `J1761`, `J1762`) AND CryoSPARC `local_filter` (`J1763`–`J1768`, pairing `B = -55.0 Å²` with `J1746`–`J1751` `map_locres`; `CC_ligand_vs_B55 = 0.988–0.994`, boosting upper-loop SNR to `47.7–55.4`) across all 6 receptor/ligand maps.
  - Audited standalone `DeepEMhancer` (`tightTarget` on `half_A` & `half_B`) on `J1734` & `J1735`: zero hallucinated noise (`100%` `≥ 2σ` half-map support), but neural post-processing attenuated the `~3.0 Å` upper macrocycle (`CC_vs_Unsharp = 0.789` vs `0.949` at `B = -55 Å²`), so linear `B = -55.0 Å²` maps were selected for atomic refinement and both `sharpen (B = -55 Å²)` and `local_filter (B = -55 Å²)` are delivered.

### 2. De Novo Atomic Model Building, Quantitative Register Proof & Phenix Refinement (`p16_cortistatin14_models_in_density.png`, `p16_conformational_comparison_and_validation.png`)
- **MRGPRX2 Orthosteric Pocket Framework (`Chain R`, `180` res)**: Built de novo via `phenix.map_to_model` (`2.60 Å`) on `J1762` (`mean atomic Q = 0.749–0.757`, poly-Ala/Gly 7-TM helical pocket framework) to physically restrain pocket boundaries during `phenix.real_space_refine` alongside **exact all-atom human cortistatin-14 (`Chain A: P1-C2-K3-N4-F5-F6-W7-K8-T9-F10-S11-S12-C13-K14`)**.
- **Quantitative De Novo Sequence-Register Proof on Pure Cyclic `J1738` (`J1759`)**:
  - Assigned register achieved highest `CC_mask` (`0.552` full / `0.548` pure ligand), highest mean atomic `Q-score` (`0.516`), highest `Trp7` bicyclic indole side-chain `Q` (`0.597` vs `0.323` `+1 shift` / `0.420` `-1 shift`) and `Phe6` phenyl `Q` (`0.758` vs `0.475` `+1 shift` / `0.453` `Reversed N↔C`), **`0.00` clashes** (vs `8.47–12.71` in all shifted/reversed decoys), and unstrained **`2.032 Å` `Cys2–Cys13` `Sγ–Sγ` disulfide closure**!
- **Four Validated Production Models (`0.00%` Ramachandran outliers, `0.00%` Rotamer outliers, zero half-map overfitting `|ΔFSC_0.143(HalfA, HalfB)| ≤ 0.017 Å`)**:
  1. **`Model 1` (`State 1 Pooled Cyclic`, `J1734` / `J1754`, `2.72 Å`)**: `Pro1–Lys14` (`14` res) + `Chain R`, intact **`Cys2–Cys13` `Sγ–Sγ = 2.037 Å`**, `Clashscore = 0.52`, `MolProbity = 1.14`, `Map–Model FSC=0.143 = 2.59 Å` (`Half-A 2.57 Å / Half-B 2.59 Å`), `Q(Trp7) = 0.629`, `Q(Phe6) = 0.754`.
  2. **`Model 1b` (`State 1b Pure Cyclic C1`, `J1738` / `J1759`, `2.77 Å`)**: `Pro1–Lys14` (`14` res) + `Chain R`, intact **`Cys2–Cys13` `Sγ–Sγ = 2.032 Å`**, **`Clashscore = 0.00`**, **`MolProbity = 0.96`**, `CC_mask(C14) = 0.552`, `Mean Q(C14) = 0.516`, `Map–Model FSC=0.143 = 2.62 Å` (`Half-A 2.63 Å / Half-B 2.63 Å`).
  3. **`Model 2` (`State 2 Linear TCEP-Reduced`, `J1735` / `J1757`, `2.69 Å`)**: `Pro1–Lys14` (`14` res) + `Chain R`, reduced free thiols **`Cys2–Cys13` `Sγ–Sγ = 9.990 Å`**, `Clashscore = 1.04` (`0.00` on `Chain A`), `MolProbity = 1.26`, `Mean Q(C14) = 0.516` (`Q = 0.65–0.68` on reduced `Cys13–Lys14` hook!), `Map–Model FSC=0.143 = 2.58 Å` (`Half-A 2.56 Å / Half-B 2.56 Å`).
  4. **`Model 3` (`State 3 Partly-Ordered Core`, `J1736` / `J1760`, `2.72 Å`)**: Buried `Pro1–Thr9` (`9` res, `Phe10–Lys14` disordered in bulk solvent & omitted) + `Chain R`, **`Clashscore = 0.00`**, **`MolProbity = 0.88`**, `CC_mask(C14) = 0.575`, `Mean Q(C14) = 0.530`, `Map–Model FSC=0.143 = 2.60 Å` (`Half-A 2.58 Å / Half-B 2.60 Å`).
  - **State 4 (`J1737`, `2.71 Å`)**: Explicitly left unmodelled (pocket breaks into `13` disconnected pose-mixed islands at `B = -55 Å²`).
- **Biological & Chemical Synthesis**: `100 µM TCEP` during sample preparation partially cleaved the `Cys2–Cys13` disulfide bond; all ordered states share an **invariant buried `Pro1–Thr9` agonist core** (`Cα RMSD = 1.35–1.84 Å`, anchored by `Trp7` + `Phe5–Phe6` in hydrophobic sub-pocket 2 and `Lys8` in acidic sub-pocket 1) sufficient to stabilize active Gq-coupled MRGPRX2, while the solvent-exposed `Phe10–Lys14` C-terminus diverges by `Cα RMSD = 5.58 Å` between the disulfide-closed macrocycle (`State 1/1b`), ordered TCEP-reduced linear arch (`State 2`), and C-terminally flexible state (`State 3`).

### 3. Final Deliverables Packaging (`$WORK_DIR/deliverables/` & `$WORK_DIR/DONE`)
- Packaged all 7 final reconstructions (`State 1 Cyclic J1734`, `State 1b Pure Cyclic J1738`, `State 2 Linear J1735`, `State 3 Partly-Ordered J1736`, `State 4 Poorly-Ordered J1737`, `Parent Focused Receptor Consensus J1702`, and `Whole-Complex Consensus J1695` — each with unsharpened map, independent half-maps A & B, local-resolution map, refinement/focus & FSC masks, FSC curves/XMLs/plots, and `B = -55.0 Å²` sharpened & local-filtered maps), all 4 refined atomic models (`.pdb`/`.cif` + validation report), summary diagnostic figures, `deliverables/README.md`, and `deliverables/route.md`, verified 100% file integrity, and created `$WORK_DIR/DONE`.


