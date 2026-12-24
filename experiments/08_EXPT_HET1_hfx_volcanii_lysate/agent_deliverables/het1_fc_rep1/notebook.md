# Lab Notebook — Haloferax volcanii DS2 Clarified Whole-Cell Lysate (h1_het1_fc_rep1)

## Project Setup (2026-12-16)
- **CryoSPARC Project:** `P6`
- **Read-only source workspace:** `W1` (`initial_processing`: `J1` import_movies, `J2` patch_motion_correction_multi, `J3` patch_ctf_estimation_multi)
- **Working workspace:** `W2` (`h1_het1_fc_rep1`, created)
- **Server work dir:** `/mnt/diffuse-shared/agentic_EM/EXPT_HET1/runs/het1_fc_rep1`
- **Hardware:** 2x NVIDIA H200 (141 GB VRAM each), 24 CPU cores, 240 GiB RAM, lane `h1_fc`
- **Reference sequences staged:** `$WORK_DIR/sequences/Hfx_volcanii_DS2_proteome_UP000008243.fasta` (3,922 proteins) and `Hfx_volcanii_DS2_rna_from_genomic.fna` (61 ncRNAs).

### Stage 1: Upstream Audit (`task-p01-upstream-data`)
- Dispatched `task-p01-upstream-data` to audit `J1`, `J2`, `J3` metadata, gain reference settings, AFIS exposure/optics groups, CTF/motion/ice distributions, and averaged power spectra.

### Stage 1 Audit Findings (Completed)
- **J1/J2/J3 integrity:** 9,120 / 9,120 movies imported, motion-corrected, and CTF-estimated with 0 failures (`1.06 Å/px`, `300 kV`, `Cs 2.7 mm`, `50.51 e-/Å²`, 50 frames, `5760x4092`). All raw TIFFs, EPU XMLs, and float32 `gain_ref.mrc` resolve cleanly for future RBMC/Bayesian polishing. Empirical gain-ref correlation verified `flip_x=False, flip_y=False, rotate_num=0` is exact.
- **200 half-micrograph pairs** (`micrograph_blob_non_dw_AB`) are already present in `J2`/`J3` for Micrograph Denoiser.
- **Power spectra & visual check:** 40-mic average PS completely clean (no gain seams, no fixed-pattern noise, no graphene Bragg peaks at 2.13 Å, >99.9% vitreous ice). Representative micrographs show dense, crisp ~25 nm ribosomes even at 0.35 µm defocus plus abundant smaller ~10–18 nm macromolecular assemblies between ribosomes, with occasional dark ice blobs and rare foil edges.
- **Critical QC findings:**
  1. `exp_group_id` is currently `{0}` for all 9,120 mics, even though `mscope_params/beam_shift` is populated from EPU XMLs and clusters cleanly into **36 exact AFIS optics groups** (9 holes × 4 shots/hole, 149–384 mics/group). Must assign 36 optics groups before extraction.
  2. Systematic defocus-dependent astigmatism (median 477 Å, p99 769 Å for `fit <= 6 Å`): must NOT cut at 500 Å; use `<= 1000 Å`.
  3. 4–8 crystalline/thick ice outliers (`ice_thickness_rel > 1.07`, `relative_ice_power_max[:,0] > 0.06`, e.g., `#385`) passed Patch CTF fit at ~3 Å because `remove_ice_peaks=True` masked ice rings; must explicitly exclude them.
  4. Left ice-thickness tail (`ice_thickness_rel < 1.005`) has a distinct secondary bump around `1.000` enriched in CTF failures — inspect visually in Stage 2.

### Stage 2: Optics Grouping, Micrograph Curation & Denoised/Junk-Mask Assessment (`task-p02-micrograph-qc`)
- Dispatched `task-p02-micrograph-qc` to: (1) assign 36 AFIS optics groups via `exposure_group_utilities`, (2) inspect edge-case micrographs (low ice `0.99-1.015`, shallow defocus `0.15-0.25 µm`, high tilt/motion), (3) curate exposures in CryoSPARC while preserving all RBMC slots, (4) evaluate Micrograph Junk Detector and denoise a representative sample of micrographs for visual inspection of ribosomal & non-ribosomal particle density.

### Stage 2 Results — AFIS Grouping, Curation, Junk Pilot & Denoiser Preview
- **`J9` (`exposure_groups`, `kmeans`, `num_clusters=36`)**: Successfully assigned all 9,120 micrographs into **36 exact AFIS optics groups** (9 foil holes × 4 shots/hole, 100% EPU shot-token purity, max intra-cluster radius `0.0319`, `mscope_params/exp_group_id == ctf/exp_group_id`).
- **Edge-case visual inspection (`p02_edge_cases.jpg`)**:
  - Low `ice_thickness_rel` (`0.998–1.008`) with `fit <= 5 Å` are NOT empty holes — they are ultra-thin vitreous ice packed with crisp ribosomes (and house nearly all shallow `0.20–0.28 µm` micrographs).
  - `df < 0.20 µm` (`#119`, `0.16 µm`) washes out / has frost; `df >= 0.20 µm` (`#801`, `#1033`, `#9054`) shows crisp ribosomes.
  - `ice_thickness_rel > 1.055` cleanly captures all 15 crystalline/thick-ice outliers (`#385`, `#5947`, etc.), whereas `#8942` (`ice=1.015`, `ip0=0.080`) is visually clean vitreous ice with normal 3.67 Å FFT.
  - `df_tilt > 15°` catches frost-warped tilt outliers (`#6887`); `total_motion > 35 px` catches graphene cracks/foil edges (`#2231`, `#4964`).
- **`J11` (`curate_exposures_v2`)**: Curated `J9` using `fit <= 5.0 Å`, `df 0.20–3.00 µm`, `astig <= 1000 Å`, `tilt <= 15.0°`, `ice 0.990–1.055`, `motion <= 35.0 px` -> **8,741 / 9,120 (95.84%) accepted** (`379` rejected). All 36 AFIS groups (`131–380` mics/group) and all 13 RBMC/downstream slots verified intact.
- **`J16` (`junk_detector_v1` 50-mic pilot on `J17`)**: Surgical masking of dark ice specks, frost boulders (`#5326`, 21.5% masked), and C/Au edges (`0.00%` false masking on ribosomes; `88%` of mics contain localized ice specks covering `2.23%` mean area). Steady-state `0.867 s/mic` on 1 GPU.
- **`J15` (`denoise_train` custom N2N `FCN_v5` on 100 AB-pair mics `J18`)**: Dramatic SNR boost at `0.22–0.30 µm` shallow defocus (`0.113 s/mic` inference). Visual inspection (`p02_denoised_preview.jpg`) revealed:
  1. Dense ~22–26 nm ribosomes (70S, free 50S/30S),
  2. Closely apposed ~45–50 nm paired ribosome doublets (candidate disomes/polysomes),
  3. Unmistakable ~14–18 nm hollow rings with central pores and stacked barrel views (strong candidates for archaeal thermosome / 20S proteasome / oligomeric ring complexes),
  4. Abundant ~10–14 nm compact assemblies in the lysate background.

### Stage 2B Decision: Full-Dataset Junk Masking + Custom N2N Denoising
- Because `88%` of micrographs contain dark ice specks/boulders and `junk_detector_v1` achieves `0.00%` false masking, instructed `task-p02-micrograph-qc` to run 2× parallel full-dataset `junk_detector_v1` (~63 min on 2× H200) across all `8,741` curated mics (`J11`), merge cleanly, and apply `J15.denoise_model` (~8–16 min) so every downstream picking pass (ribosomal 170–250 Å, compact non-ribosomal 110–170 Å, Topaz, Template Picking) gets surgical junk masks and denoised contrast while keeping original un-denoised `micrograph_blob` + all 13 RBMC slots intact.

### Stage 2B Results — Full-Dataset Junk Masking & Denoising (Completed)
- **`J21` -> `J22` (GPU 0, 60.8 min) + `J23` (GPU 1, 61.0 min) -> `J38.split_0`**: Full-dataset surgical junk masking across all `8,741` curated micrographs. `91.12%` of micrographs contained localized junk (`87.64%` extrinsic ice specks/boulders, `27.25%` C/Au foil edges, `0.07%` intrinsic ice = virtually 0% false positives), masking `1.871%` mean area (`0.626%` median, max `82.12%`) while preserving **`98.129%`** clean lysate area.
- **`J39.exposures`** (`denoise_train` inference-only using `J15.denoise_model`, 28.1 min): Unified **17-slot master stack** (`8,741` unique mics, 36 AFIS optics groups, `annotation_blob` junk masks, `micrograph_blob_denoised` at `3.019 Å/px`, original untouched un-denoised DW `micrograph_blob` at `1.060 Å/px`, and all RBMC slots verified 100% intact). `J38.split_0` remains available as the identical 16-slot stack without denoised slot.
- Visual verification (`p02_stage2b_master_check.jpg`) confirmed surgical masking on both halves (`J22`/`J23`) and crystal-clear denoised contrast (`J39`).

### Stage 3: Multi-Scale Particle Picking (`task-p03-particle-picking`)
- Dispatched `task-p03-particle-picking` for two complementary tracks on `J39.exposures`:
  1. **Track A (Full 8,741 mics, 170–250 Å):** Pilot raw vs denoised circular Blob Picker on 50 mics across defocuses (0.22–2.5 µm) -> pick best mode across all `8,741` junk-masked mics -> tune `inspect_picks_v2` permissively (~1.2–1.6M picks) to capture 70S, free 50S, free 30S, and ~170–190 Å non-ribosomal complexes without dropping shallow-defocus particles.
  2. **Track B (500-mic compact non-ribosomal discovery scout, 100–165 Å):** Use denoised + junk-masked micrographs (`J39`) to pick compact ~100–165 Å non-ribosomal rings/barrels/oligomers across 500 representative curated mics (plus quick visual comparison vs raw/crYOLO on 20 mics if helpful) so `task-p12-non-ribosomal` can immediately discover compact non-ribosomal complexes via 2D classification and scale full-dataset Template/Topaz picking.

### Stage 3 Results — Multi-Scale Particle Picking & Inspection (Completed)
- **Pilot discovery (`J48` vs `J49` on 50 stratified mics `J46`):** Custom N2N denoised blob picking (`J49`) eliminated the 2× defocus bias of raw DW picking (`J48`) and yielded clean bimodal NCC separation + clear local-power separation of junk-boundary halos (`PWR > 1,700`) and dense ribosomes vs compact complexes. Also caught a CryoSPARC v5.1.2 `use_ring=true` NCC scaling bug (`J53`) and switched to `use_circle=true, use_ellipse=true` (`J54`).
- **Track A (`J51` -> `J52` + `J56` -> `J58`, 170–250 Å, all 8,741 mics):**
  - `4,643,872` raw picks (`0` hits inside junk masks!) -> curated with `NCC >= 0.62`, `PWR ∈ [10, 350]` -> **`1,444,697` picks (`165.3/mic`)** across all `8,741` mics, with strong shallow-defocus retention (`190.2/mic` at `0.2–0.5 µm`, `161–166/mic` across `0.5–3.0 µm`). Verified in `p03_trackA_picks_qc.jpg`.
- **Track B (`J47` -> `J55` -> `J57`, 100–165 Å, 500 thin-ice mics):**
  - `552,315` raw picks (`0` junk-mask hits) -> curated with `NCC >= 0.62`, `PWR ∈ [10, 75]` (suppressing dense ribosome centers while capturing compact rings/barrels) -> **`129,594` picks (`259.2/mic`)** across `500` mics. Visual check (`p03_trackB_compact_qc.jpg`) confirmed dead-center picking of ~14–18 nm hollow rings and stacked barrels in `J3#3001` and `J3#7497`.
- **Slot audit:** 100% of `J58` and `J57` particle/exposure slots point to original untouched un-denoised DW micrographs (`1.060 Å/px`) with all 36 AFIS optics groups and all 17 RBMC slots intact.

### Stage 4A: Initial Binned Extraction for Track A & Track B (`task-p05-extraction-box`)
- Dispatched `task-p05-extraction-box` to extract:
  1. **Track A (`J58`)**: `440 px` (466.4 Å) Fourier-cropped to `128 px` (`3.64375 Å/px`) from un-denoised DW micrographs (for 70S/50S/30S/non-ribosomal 3D sorting).
  2. **Track B (`J57`)**: `256 px` (271.4 Å) Fourier-cropped to `128 px` (`2.12 Å/px`) from un-denoised DW micrographs (for fast high-contrast 2D discovery of compact non-ribosomal complexes).

### Stage 4A Results — Initial Binned Extraction (Completed)
- **`J59`** (`extract_micrographs_multi`, Track A): **`1,233,525`** particles extracted across all `8,741` curated mics (`14.62%` edge-rejected), `440 px` (`466.4 Å`) Fourier-cropped to `128 px` (`3.64375 Å/px`), float16, `blob/sign = -1.0`, 100% raw un-denoised DW verified (`r = -0.9960` vs raw DW), `0` NaNs/zeros, all 36 AFIS optics groups preserved (`ctf/exp_group_id` `1..36`).
- **`J60`** (`extract_micrographs_multi`, Track B compact scout): **`119,446`** particles extracted across `500` thin-ice mics (`7.83%` edge-rejected), `256 px` (`271.4 Å`) Fourier-cropped to `128 px` (`2.1200 Å/px`), float16, 100% raw un-denoised DW verified (`r = -0.9943`), `0` NaNs/zeros, all 36 AFIS optics groups preserved.
- Verified visually via `p05_extracted_particles_qc.jpg` (crisp centered particles, 99.3% / 98.5% positive center-bg contrast).

### Stage 4B (Parallel Dual-GPU Execution):
- **GPU Track 1 (`task-p06-3d-sorting-junk`):** De novo native *Hfx. volcanii* seed generation + full-dataset `1.23M`-particle 3D Heterogeneous Refinement on `J59.particles` -> iterative multi-class Ab-Initio purification of **intact 70S**, **free 50S**, and **free 30S** stacks, while preserving ALL non-ribosomal ("junk" sink) classes intact for downstream mining.
- **GPU Track 2 (`task-p12-non-ribosomal`):** Multi-round 2D classification + C1 Ab-Initio verification on Track B (`J60.particles`, `119,446` compact picks at `2.12 Å/px`) to discover every compact non-ribosomal macromolecular complex (thermosome, 20S proteasome, large enzymes, etc.) and prepare clean templates for full-dataset 8,741-mic picking.

### Stage 4B (Track B) Results — Non-Ribosomal Complex Scout (500 Mics, Completed)
- **Round 1 & 2 (J61 -> J87 -> J89) + Critical Mid-Power Rescue (J86 PWR 75-135 -> J88 -> J92):**
  - Discovered that J57 PWR<=75 cutoff clipped the brighter half of thermosome top views, tilted/side views, hollow tubules, and free 30S subunits (5,261 in 500 mics -> ~92k extrapolated). Rescuing PWR 75-135 (19,054 ptcls) doubled thermosome yield and revealed rich filaments.
- **Confirmed Species 1 — Endogenous Hfx. volcanii Thermosome / Group II Chaperonin (Cct1/Cct2/Cct3, ~950 kDa hexadecamer) — #1 HIGH-PRIORITY TARGET:**
  - Razor-sharp 8-fold hollow rings (J100 c20 C8=0.67, c23 C8=0.51, J92 c6 C8=0.61; ~155-160 A OD, ~50-55 A pore).
  - Unbiased C1 3D Ab-Initio (J117, 1,045 ptcls) verified 2-tier barrel (H ~165 A) with overwhelming 8-fold rotational power (C8=0.242 vs C7=0.029 [8.3x], C9=0.003 [80x]) and equatorial flip C2perp=+0.324.
  - ~1,400-1,670 ptcls in 500 mics -> ~30,000-45,000+ extrapolated across all 8,741 mics.
- **Other Track B findings (p12_trackB_discovered_species.jpg):**
  - S2 (J96/J101/J104/J124, 4,758 ptcls): Polydisperse featureless solid spheres (63-106 A, zero Cn symmetry, 16.1 A hard ceiling) -> falsified as amorphous endogenous granules. Dropped.
  - S3 (J97/J102/J105/J125, 7,601 ptcls): Genuine multi-species pool of ~80-105 A soluble protein oligomers (square ~85 A barrels, ~85 A hollow rings, 3-fold ~90 A stars). Candidate for targeted 2DTM/Leopard-EM.
  - S4 (J98/J99): Hollow ~60 A double-walled tubules (J92 c28, ~5.7k segs), curved ~68 A ribbons (J92 c42, ~5.6k segs), thin ~30 A straight protofilaments (J89 c55, ~8.1k segs).
- **Immediate Action (GPU 1 while task-p06 finishes Track A on GPU 0):** Instructed task-p12-non-ribosomal to scale Thermosome (Species 1) across ALL 8,741 micrographs (J39.exposures) using multi-view top+tilted+side templates (J116 + J117 projections), opened PWR bounds, 256->128 px extraction, multi-round 2D cleanup preserving side/tilted views, duplicate removal, and unbiased C1 Ab-Initio + C1 NU-Refinement + Orientation Diagnostics.

### Stage 4B (Track A) Results — Full-Dataset 1.23M 3D Species Separation & Purification (Completed)
- **Native De Novo Seeds (zero cross-species bias):** J62 (100k random subset) -> J63 (8-class Ab-Initio) yielded native Hfx. volcanii 70S (C0) & 50S (C6) + 4 junk decoys (C1,C2,C3,C7); J81->J82->J83 yielded native 8-fold Thermosome seed (C0); J84 imported 100% native 30S seed carved from J63 C0 minus ChimeraX-aligned J63 C6 (r=0.9849).
- **Full-Dataset 8-Class Hetero Refine (J85, 1,233,525 ptcls, 3.64375 A/px):**
  - C0 Intact 70S: 245,621 (19.9%, 7.46 A) -> R1 J119 -> R2 J126 -> **J136.split_0: 241,217 purified 70S** (98.2% kept, crisp 50S+30S).
  - C1 Free 50S: 451,389 (36.6%, 7.46 A) -> R1 J120 -> R2 J132 -> **J155.split_0: 439,316 purified Free 50S** (97.3% kept, ZERO ghost-30S density even at 25% low contour; 30S/50S ratio = 0.108-0.113 solvent baseline vs 0.984 in 70S!).
  - C2 Free 30S: 63,174 (5.1%, 7.46 A) -> R1 J121 -> R2 J127 -> R3 J141 -> 2D QC J148 -> **J153.particles_selected: 14,787 spotless Free 30S** (verified in J154 1-class Ab-Initio, zero ghost-50S/thermosome). *Note: Track B J92 saw ~5.3k free 30S in 500 mics (~92k extrapolated), so we will later run a dedicated Free 30S template/2DTM recovery pass seeded with J154 to boost Free 30S ~5-6x!*
  - C3 Putative Thermosome: **95,554 (7.7%, 7.80 A)** -> J133 2D confirmed **17,204 ultra-crisp 8-fold top views** (C22 9,479 @ 14 A + C35 7,725 @ 11 A) + **~20,466 tilted/side barrel views** across all 8,741 mics! Will pool/deduplicate with task-p12 full-dataset Thermosome picks for maximal side-view isotropy.
  - C4-C7 Sinks (377,787 ptcls): J134 confirmed C7 (107.5k) is high-contrast ice/ethane contamination & carbon edges (NOT proteasome); J135 confirmed C4-C6 (270k) are amorphous junk/small fragments.
- Verified via p06_hetero_all_classes.jpg, p06_purified_70S_50S_30S.jpg, and p06_j133_2d_thermo.jpg. All 3 ribosomal branches have 0 UID overlap and preserve all 36 AFIS optics groups.

### Stage 5A: Full-Resolution (1.06 A/px) Re-Extraction & Deduplication (task-p05-extraction-box, GPU 0)
- Instructed task-p05-extraction-box (compute_num_gpus=1 while task-p12 runs Thermosome on GPU 1) to run remove_duplicates + unbinned 1.06 A/px extraction (from untouched DW J38.split_0 / J39.exposures, output_f16=True) for:
  1. Purified Intact 70S (J136.split_0, 241,217 ptcls): min_sep=120 A, box=440 px (466.4 A).
  2. Purified Free 50S (J155.split_0, 439,316 ptcls): min_sep=100 A, box=400 px (424.0 A).
  3. Purified Free 30S (J153.particles_selected, 14,787 ptcls): min_sep=80 A, box=384 px (407.0 A).

### Stage 5A Interim Milestone & Stage 5B Launch (70S Consensus Refinement + Optics/CTF + RBMC)
- **Dedup complete:** J156 70S 241,126 kept (91 dups removed); J157 Free 50S 439,316 kept (0 dups); J158 Free 30S 14,786 kept (1 dup).
- **Full-Res 70S extraction COMPLETE (J159.particles):** 241,126 / 241,126 particles (0% border-rejected), 440 px, 1.060 A/px, float16, 36/36 AFIS groups, 100% untouched un-denoised DW verified. (J160 Free 30S 384 px and J161 Free 50S 400 px continuing on GPU 0.)
- **Dispatched task-p07-consensus-ctf-motion** (compute_num_gpus=1) on J159.particles (241,126 full-res 70S): fresh 1-class Ab-Initio -> initial NU-Refinement -> empirical absolute handedness verification (right-handed alpha-helices/A-form RNA + Ewald sign check, flipping immediately if inverted) -> 36-group Global CTF (beam tilt, trefoil, Cs, tetrafoil, aniso mag) -> Local CTF -> Reference-Based Motion Correction (RBMC on raw 50-frame TIFFs + gain_ref.mrc) -> Ewald-sphere-corrected final consensus refinement + Orientation Diagnostics (cFAR) + Local Resolution.

### Stage 5A Results — Full-Resolution (1.060 A/px) Extraction Complete (All 3 Ribosomal Branches)
- **Intact 70S (J156 dedup -> J159):** 241,126 particles (0% edge-rej), 440 px (466.4 A), 1.060 A/px, float16, 100% un-denoised DW (r=-0.9967), 36/36 AFIS groups, 100.0% positive contrast.
- **Free 50S (J157 dedup -> J161):** 439,316 particles (0% edge-rej), 400 px (424.0 A), 1.060 A/px, float16, 100% un-denoised DW (r=-0.9963), 36/36 AFIS groups, 100.0% positive contrast.
- **Free 30S (J158 3D-recentered dedup -> J160):** 14,781 particles (0.034% edge-rej), 384 px (407.0 A), 1.060 A/px, float16, 100% un-denoised DW (r=-0.9961), 36/36 AFIS groups, 100.0% positive contrast.
- 0 cross-branch UID overlaps, 0 NaNs/zeros across 32,392 sampled particles. Verified via p05_fullres_extraction_qc.jpg.

### Stage 5B (Non-Ribosomal) — Full-Dataset Thermosome Phase 2 Complete (task-p12-non-ribosomal)
- **Non-shadowing 2-pass multi-view template picking (all 8,741 mics, J39 denoised + junk masks):** J151 (top/tilted rings -> J162 127k) + J152 (side barrels -> J163 87k) + J143 (Track A J133 31k) -> J165 dedup 211,454 -> J167 extract (256->128 px, 2.12 A/px DW) 204,061 -> J170/J174 2D (33,152 clean ptcls: 47% top, 37% tilted, 16% steep/side; notable closed-lid class J174 c33 1,337 ptcls vs open c68/c18/c47!) -> J181 C1 Ab-Initio + J188 2-class C1 Hetero rescue -> J192 full-res extract (320 px, 1.06 A/px, un-denoised DW, 3D-recentered): **24,316 unique full-res thermosome particles across 7,872 mics** (>2x cryoPRISM GroEL).
- **Strict Unbiased C1 Full-Res NU-Refine (J207) & Orientation Diagnostics (J211):**
  - **XY in-ring resolution = 4.14 A strictly in C1** (individual alpha-helices and equatorial beta-sheet walls clearly visible in J207 Equator slice!).
  - Global GSFSC = 5.92 A (6.06 A masked / 7.86 A unmasked), Z axial = 16.48 A (cFAR = 0.013, SCF* = 0.376) due to 56.1% polar top views (13,630) swamping the 10,686 non-top views (incl. 3,853 steep-tilt/side views with full 360-deg azimuthal coverage!).
  - **Empirical C1 symmetry proof:** C8 = +0.206, C4 = +0.155, equatorial C2perp = +0.194; every non-divisor of 8 is <= 0.02. Also detected Top (+38 A, open pore/wall=0.31) vs Bottom (-38 A, pore/wall=0.56) ring asymmetry in C1.
- **Dispatched Phase 3 Thermosome Polishing to task-p12-non-ribosomal (GPU 1):** symmetry-axis alignment, orientation rebalancing (rebalance_orientations), matched C1 vs C8 vs D8 comparison, Open vs Closed/Bullet conformational 3D classification, 36-group Global+Local CTF + RBMC, absolute handedness verification, and matched CryoSPARC NU-Refine vs RELION 5 standard vs RELION 5 --blush comparison.

### Stage 5B Results — Intact 70S Consensus Polishing COMPLETE (J276: 2.15 A Nyquist-Limited!)
- **Job progression (task-p07-consensus-ctf-motion, all 1-GPU):**
  - J171 (1-class Ab-Initio) -> J172 (NU-Refine, 2.73 A, detected inverted LEFT-HANDED enantiomer via unbiased ModelAngelo 64^3 50S crop: zflip traced continuous right-handed chains with BLASTP uL2 80% id E=9.5e-14, uL22 67% id E=3.2e-5, eL37 71% id, uL3 58% id!).
  - J182 (volume_tools vol_flip=true) -> J183 (TRUE RIGHT-HANDED baseline NU-Refine, 2.72 A / 3.23 A unmasked).
  - J189 (R1 36-group AFIS Global CTF: aniso-mag 0.65%, med tilt 0.30 mrad) -> J193 (R1 Local CTF) -> J194 (remove_duplicates 120 A post-3D-align: 241,126 -> 241,095, -31 dups) -> J195 (NU-Refine fresh GS split: 2.50 A / 3.07 A unmasked, B=-64.6 A^2).
  - J201 (Reference-Based Motion Correction on raw 50-frame TIFFs + gain_ref.mrc: 239,722 / 241,095 = 99.43% retained) -> J270 (NU-Refine: 2.16 A / 2.84 A unmasked, +0.34 A leap!).
  - J272 (R2 36-group Global CTF at 2.16 A: converged microscope-wide anisotropic mag = **0.782%** [0.70-0.87%, >20 sigma], Cs = 2.708 mm, med tilt = 0.327 mrad) -> J274 (R2 Local CTF, MAD 15.2 A).
  - **Ewald Sphere Curvature Test (matched 239,721 ptcls):** J276 (EWS NEGATIVE -1, WINNER: **2.152 A TightCorr / 2.813 A NoMask / B=-53.4 A^2 / FSC@2.3A=0.400 / FSC@2.2A=0.278**) crushed J275 (EWS +1: 2.173 A / 2.866 A / FSC@2.3A=0.269) and beat J280 (Homo-Refine EWS -1: 2.154 A / 2.840 A / FSC@2.3A=0.362).
  - **Isotropy & Local Resolution:** J281 Orientation Diagnostics **cFAR = 0.69**, **tFAR = 0.80**, **SCF* = 0.824** (0% empty bins), cFSC **2.12-2.24 A**. J297 Local Resolution (24-px box): 50S core <=2.26 A (window ceiling), full refine mask median 2.43 A (30S head/cleft 2.8-4.0 A showing rich heterogeneity!).
  - Verified visually via p07_70S_consensus_summary.jpg (base-pair ladders, phosphates, side chains, coordinated ions resolved).
  - **Rule for ALL downstream 70S/50S/30S refinements:** TRUE RIGHT-HANDED frame uses **refine_do_ews_correct=true, refine_ews_zsign=-1**, and microscope has ~0.78% aniso-mag so always run 36-group Global CTF with fit_aniso_mag=true!

### Stage 6A Launch: 70S Discrete & Focused 3D Classification + Independent Substate Polishing (task-p09-70s-classification, GPU 0)
- Dispatched task-p09-70s-classification (compute_num_gpus=1 while task-p12 finishes Thermosome Phase 3 on GPU 1) directly from J276.particles (239,721 Nyquist-quality RBMC+R2-CTF right-handed particles): whole-70S 3D classification without alignment (K=10-12, 8 A filter) -> Stage 2 sub-classification cleanup -> targeted focused 3D classification on GAC/A-site & decoding center (incl. RELION --skip_align if minor factor states need higher T!) -> independent full-res EWS=-1 NU-Refinement + cFAR + Local Resolution for every resolved 70S state.

### Stage 6A Results — Exhaustive 70S Discrete & Focused 3D Classification COMPLETE (task-p09-70s-classification)
- Partitioned 238,629 / 239,721 (99.54%) of J276 particles into **8 strictly non-overlapping (0 UID overlap) independently refined (resplit, 20A init, EWS -1) 70S states** (1,092 outliers stripped):
  - **S1 (J339, 83,120 ptcls, 34.7%):** AHA + E/E-tRNA -> **2.25 A** (NoMask 3.03 A, cFAR 0.57, AHA LR 2.46 A; beats Souza 2.40 A by 0.15 A!).
  - **S2 (J352, 71,768 ptcls, 29.9%):** AHA alone -> **2.30 A** (NoMask 3.05 A, cFAR 0.59, AHA LR 2.48 A; beats Souza 2.40 A by 0.10 A!).
  - **S3 (J355, 24,783 ptcls, 10.3%):** P/P-tRNA alone -> **2.57 A** (NoMask 3.42 A, cFAR 0.61, P-tRNA LR 3.09 A).
  - **S4 (J358, 21,049 ptcls, 8.8%):** Pure GAC-empty P/P + E/E-tRNA -> **2.62 A** (NoMask 3.59 A, cFAR 0.61, P-tRNA LR 3.20 A).
  - **S5 (J361, 16,550 ptcls, 6.9%):** A/A + P/P-tRNA (30S RotZ +2.5 deg) -> **2.67 A** (NoMask 3.73 A, cFAR 0.65, A-tRNA LR 3.46 A; beats Souza 2.80 A by 0.13 A!).
  - **S6 (J364, 10,385 ptcls, 4.3%):** Hybrid A/P + P/E-tRNA (Rotated +5.0 deg) -> **2.78 A** (NoMask 4.24 A, cFAR 0.68, 30Sb 3.23 A / 30Sh 3.73 A / Hyb tRNA 4.90 A).
  - **S7 (J337, 8,431 ptcls, 3.5%) — BOMBSHELL NOVEL DISCOVERY:** Full-occupancy ~95 kDa bilobed GAC-Factor + P/P + E/E-tRNA -> **2.87 A** (50S core 2.58 A, 30Sb 3.04 A, 30Sh 4.40 A, GAC Factor LR 3.93-4.02 A, cFAR 0.44). Discovered ONLY via unclipped empirical GAC mask J316 + solvent union J317 (J318 C07), verified 100% pure across 4 sub-classes (J323), verified 0 copies in 154,888 AHA ribosomes (J325), and verified 0 remaining copies / 0 2nd discrete GAC factor in remaining 75,310 non-AHA via RELION signal-subtracted --skip_align T=15! Prime candidates for de novo ModelAngelo+HMMER ID: ABCE1+aRF1/Pelota, aEF2, aEF1A+aa-tRNA, or aIF5B.
  - **S8 (J369, 2,543 ptcls, 1.1%) — NOVEL MINOR STATE:** 30S-shifted (+2.5 deg) E/E-tRNA-only 70S (no A/P/AHA, closed L1 stalk) -> **3.35-3.46 A** (50S core 2.93 A, mobile 30S 4.53-6.25 A).
- **Definitive negative proof:** Zero vacant/empty 70S population (focused APE+AHA hunts J313/J326); per-state Local CTF verified fully converged (J347 MAD 4.0 A). Verified via p09_70S_class3D_overview.jpg and p09_70S_final_states_summary.jpg.

### Stage 6B Launch: Focused Local Refinement of S7 (~95 kDa GAC Factor + 30S Head), S6 (Rotated 30S + Hybrid tRNAs), and S5 (30S Head/A-tRNA) (task-p13-focused-refinement, GPU 0)
- Dispatched task-p13-focused-refinement (compute_num_gpus=1 on GPU 0 while task-p12 finishes Thermosome Phase 3 on GPU 1) to push S7 GAC factor from 3.93 A -> ~3.0-3.3 A and sharpen mobile 30S/tRNA domains in S7, S6, and S5, unlocking immediate CPU-parallel Phenix atomic modeling and unbiased de novo factor identification of S7!

### Stage 5B (Non-Ribosomal) — Endogenous Hfx. volcanii Thermosome Phase 3 COMPLETE (task-p12-non-ribosomal)
- **Polishing & Optics Breakthrough:**
  - Verified 0 post-3D duplicates (J241, 24,315 ptcls). Diagnosed rebalancing loss (J222-J229) via J174 cross-tabulation (~2.5k broken rings contaminating theta>=45 deg bin) -> kept full clean stack.
  - Applied exact 0.0011 A 36-group AFIS optics tensor transfer (M^-T D M^-1 + beam tilt/trefoil/Cs/tetrafoil) from J189 (J252), followed by Thermosome RBMC (J217, 22,617 polished particles across 6,191 movies, 93.0% retained) -> CryoSPARC J279 D8 reached 3.49 A global / **2.86 A XY**, but retained severe graphene Z-streaking (13.83 A Z, cFAR=0.011, negative FSC_Z=-0.23 @ 6 A).
- **Strictly Matched CryoSPARC vs RELION 5 Std vs RELION 5 --blush (22,617 RBMC ptcls, verified float32 .mrcs + exact row-matched STAR):**
  - **WINNER (D8): RELION 5 --blush D8 (imported as J408-J411):** **3.72 A global (3.85 A postproc), 3.33 A XY, 6.04 A Z (Z/XY=1.82), cFAR = 0.107 (10x jump over CS 0.011!), +7.8 A better Z than CS**, unbroken vertical & equatorial alpha-helices, beta-sheets, and direct 1:1 stacked rings!
  - RELION 5 Std D8: 3.75 A G / 3.37 A XY / 9.25 A Z / cFAR 0.049.
  - **WINNER (C8 asymmetric): RELION 5 Std C8 (J412):** 3.89 A G / 3.49 A XY / 8.35 A Z / cFAR 0.054 (5x higher cFAR and +6.2 A better Z than CS J278 C8).
  - **Absolute Handedness Verified (ORIG = TRUE RIGHT-HANDED):** Controlled single-variable RELION 5 --blush D8 test: ORIG 3.72 A / 6.04 A Z / 3.85 A postproc vs Z-FLIP 3.89 A / 7.13 A Z / 6.06 A postproc (-2.21 A degradation!), confirmed by ChimeraX right-handed L-Ala alpha-helix fitmap (ORIG CC=0.5233 / CC_mean=0.3911 > Z-FLIP 0.5102 / 0.3703).
- **All 4 Archaeal Thermosome Conformational States Independently Resolved (J285 focused both-apical K=4 C8 PCA -> J403-J407, 0 overlap, fresh 20 A reset):**
  - State 1 Symmetric Closed-Closed (J404 D8, 5,204 ptcls, 23.0%): 3.89 A (3.36 A XY, B=-65.9, Top/Bot P/W 1.43/1.47).
  - State 2 Asymmetric Bullet 1C/1O (J405 C8, 7,076 ptcls, 31.3%): 3.95 A (3.44 A XY, B=-74.1, Top/Bot P/W 1.36/1.00).
  - State 3 Open-Open Apo (J406 C8, 3,465 ptcls, 15.3%): 5.69 A (3.71 A XY, Top/Bot P/W 0.63/0.53).
  - State 4 Tight-Closed Compact (J407 C8, 6,871 ptcls, 30.4%): 4.01 A (3.58 A XY, B=-62.6, Top/Bot P/W 1.83/1.49).
- Ready for task-p15-modeling-validation (unbiased Cct1/Cct2/Cct3 identification & Phenix refinement). Verified via p12_thermosome_phase3_rebal_sym_states.jpg and p12_thermosome_phase3_relion_vs_cs.jpg.

### Stage 6C Launch: Free 50S Subunit Consensus Polishing (439,316 Full-Res Ptcls) + Deep Biogenesis & Factor Discovery (task-p11-50s-30s-disomes, GPU 1)
- Dispatched task-p11-50s-30s-disomes (compute_num_gpus=1 on GPU 1 while task-p13 finishes focused 70S refinements on GPU 0) to polish J161.particles (439,316 full-res 400 px 1.060 A/px Free 50S particles) in J276 TRUE RIGHT-HANDED frame (36-group AFIS Global CTF + Local CTF + RBMC + EWS -1 -> target ~2.12-2.15 A Nyquist!) and mine Free 50S biogenesis intermediates & archaeal silencing/anti-association factors (e.g. aIF6/Tif6, AHA on free 50S?, H68/H89/CP/uL16 maturation states).

### Stage 6B Results — Focused Local Refinement, Signal Subtraction & Matched RELION 5 Blush Polish COMPLETE (task-p13-focused-refinement)
- **Focused Masks Designed & Visually Verified (`$WORK_DIR/p13_focused_refinement/`, 440 px, 1.060 A/px, 9–10 px cosine soft edge, zero clipping of GAC factor / hybrid tRNAs / A-tRNA):**
  - `J378` (`mask_S7_GAC_focused.mrc`, ~290 kDa: entire empirical `S7-S4` bilobed GAC factor + 14 px rigid contact anchors on 50S SRL/uL11 + 30S shoulder/decoding rim; complement subtract mask `J379` `mask_S7_GAC_subtract.mrc`).
  - `J401` (`mask_S7_30S_plus_GAC_focused.mrc`, ~1.0 MDa: full 30S + GAC factor + P-tRNA).
  - `J380` (`mask_S7_30Shead_focused.mrc`, ~475 kDa: S7 30S Head + neck/decoding center + factor A-site tip; complement subtract mask `J381` `mask_S7_30Shead_subtract.mrc`).
  - `J382` (`mask_S6_30S_tRNAs_focused.mrc`, ~1.0 MDa: rotated 30S + entire Hybrid A/P & P/E tRNA cleft, zero internal holes) & `J383` (`mask_S6_30Shead_focused.mrc`, ~480 kDa: S6 30S Head + decoding center + tRNA ASLs).
  - `J384` (`mask_S5_30S_AtRNA_focused.mrc`, ~950 kDa: S5 30S + entire A/A & P/P tRNA cleft).
- **State S7 (`J337`, 8,431 ptcls, ~95 kDa Novel GAC Factor + 30S Head):**
  - **~95 kDa GAC Factor (5-way test):**
    - CryoSPARC non-sub `J376` (`GAC+Anc 3.57 A`, `GAC-only 4.17 A`), signal-sub `J377` -> `J392` (`GAC+Anc 3.54 A`, `GAC-only 4.14 A`, `FSC0.5 6.82 -> 6.69 A`, LocRes `J419`: `p10=3.34, p25=3.58 [-0.05 A], med=3.99 A`; cleaner background than over-sharpened `J337`), and full 30S+GAC `J402` (`GAC-only 4.12 A`) proved the GAC factor does NOT co-move rigidly with 30S and is resolution-limited by `N=8,431` + anisotropy (`cFAR=0.44`) + local flexibility.
    - **Matched RELION 5 Focused Local Refinement (signal-subtracted & recentered to `256 px` GAC COM `(258,204,174)`, zero-shift sanity recon `CC=0.9884`, exact 36-group `rlnMagMat00..11` + `rlnBeamTiltX/Y`, `J337_exact_ho.star`):**
      - Standard RELION 5 (`sub256_std`): `GAC+Anc FSC0.5=5.75 A / corr=3.91 A` (`relion_postprocess 3.88 A`), `GAC-only=4.27 A` (speckled).
      - **RELION 5 `--blush` (`sub256_blush`, embedded in exact 440 px `J337` frame and imported into W2 as `J428` unsharp / `J429` postproc + mild `B=-35` `relion_s7_gac_blush_440_B35.mrc`)**: **decisively beat Standard RELION** (`GAC+Anc FSC0.5=4.80 A [+0.95 A, beating even Parent J337 4.90 A!] / corr=3.73 A [+0.18 A]`, `GAC-only=4.14 A [+0.13 A]`) and delivered dramatically cleaner, unbroken α-helices and β-strands inside the bilobed ~95 kDa factor!
  - **S7 30S Head + Decoding Center:** Non-sub `J385` (LocRes `J418`: `4.81 -> 4.19 A`) -> **Signal-subtracted `J414` -> `J417` (`1C-sub`, prior 5deg/3A, LocRes `J423`)**: **30S Head `4.81 -> 4.02 A` (`-0.79 A`, `p10=3.15, p25=3.47 A`)**, Distal Head FSC `5.26 -> 4.49 A` (`-0.77 A`), Decoding Center `3.76 -> 3.64 A` (`p10=2.85 A`).
- **State S6 (`J364`, 10,385 ptcls, Hybrid A/P + P/E-tRNA Rotated 70S — MASSIVE GAINS):**
  - **2A Rotated 30S + Hybrid tRNAs (`J386` -> clean raw EWS `-1` `J431` [`NU=false`, `3.039 A`] -> LocRes `J434`):** 30S Body **`3.24 -> 2.95 A` (`-0.29 A`, `p10=2.62 A`)**, 30S Head **`3.92 -> 3.41 A` (`-0.51 A`)**, Hybrid A/P & P/E tRNAs **`3.98 -> 3.71 A` (`-0.27 A`, `p10=2.80, p25=3.02 A`)**.
  - **2B 30S Head + Decoding Center (`J387` -> clean raw EWS `-1` `J432` [`NU=false`, `3.150 A`] -> LocRes `J435`):** **30S Head `3.92 -> 2.92 A` (`-1.00 A` local res leap, `p10=2.60, p25=2.72 A`!)**, Distal Head noise-sub FSC **`4.45 -> 3.15 A` (`-1.30 A`, `FSC0.5: 6.87 -> 4.28 A`!)**, X-ray-crisp rRNA base-pair ladders!
- **State S5 (`J361`, 16,550 ptcls, Classical A/A + P/P-tRNA):**
  - **3A 30S + A/A & P/P tRNAs (`J388` -> clean raw EWS `-1` `J430` [`NU=false`, `2.894 A`] -> LocRes `J433`):** **30S Head `3.22 -> 2.91 A` (`-0.31 A`, `p10=2.58 A`)**, **30S Body `2.75 -> 2.63 A` (`-0.12 A`, `p10=2.41 A`)**, **A/A-tRNA noise-sub FSC `3.07 -> 2.89 A` (`-0.18 A`, `FSC0.5: 3.81 -> 3.53 A`, core `p10=2.57 A`)**.
- **Strict Anti-Overfitting Audit:** Caught and REJECTED intermediate `homo_reconstruct` runs `J424–J427` where `refine_nu_enable=true` (`refine_nu_cv_maps=half_maps`) wrote cross-validated filtered half-maps (`post-kr dip = -0.097`), replacing them with clean raw independent half-map `EWS=-1` (`refine_nu_enable=false`) reconstructs `J430–J432`. ALL final winning maps (`J392`, `J428/RELION5-Blush`, `J417`, `J431`, `J432`, `J430`) passed monotonic noise-sub FSC checks (`post-kr min = +0.08 to +0.38`, zero overfitting dips, zero mask-edge shells/streaking). Master verification sheet saved to `$WORK_DIR/plots/p13_focused_70S_S7_S6_S5.jpg` (1000x1024 px, 233 KB).

### Stage 6B Review & Parallel Wave Launch (70S cryoDRGN/MAVEn + Disome Hunt & De Novo Modeling Phase 1)
- Reviewed p13_focused_70S_S7_S6_S5.jpg:
  - S7 (~95 kDa GAC Factor): RELION 5 --blush on signal-subtracted 256-px box (J428/J429) crushed Standard RELION (GAC+Anc FSC0.5: 5.75->4.80 A, corr 3.91->3.73 A) with cleanest unbroken alpha-helices & beta-strands; cross-validated vs CryoSPARC J392 (4.14 A factor-only, 3.34-3.58 A core). S7 30S Head J417 jumped -0.79 A LR (4.81->4.02 A).
  - S6 (Hybrid A/P+P/E): Clean raw EWS -1 J432 jumped -1.00 A on 30S Head (3.92->2.92 A, Distal FSC 4.45->3.15 A!); J431 improved 30S Body (3.24->2.95 A) & Hybrid tRNAs (3.98->3.71 A).
  - S5 (A/A+P/P): Clean raw EWS -1 J430 improved 30S Head (3.22->2.91 A), 30S Body (2.75->2.63 A), and A/A-tRNA (3.07->2.89 A, core 2.57 A).
  - Rejected J424-J427 cross-validated NU half-map artifact; all kept maps passed strict anti-overfit audit (post-kr min +0.19..+0.38).
- **Launched in parallel alongside task-p11 (Free 50S 439k polishing/mining):**
  1. **task-p10-cryodrgn-maven:** 2-round cryoDRGN + MAVEn/vPCA on J276.particles (239,721 70S) to map continuous 30S motions, hunt rare <1-2% compositional islands missed by discrete class_3D, and execute a definitive 100S-like disome / polysome hunt (cryoDRGN halo + 3D micrograph neighbor-pair geometry -> 672 px re-extraction if structured dimers exist!).
  2. **task-p15-modeling-validation (Phase 1):** Immediate unbiased ModelAngelo build_no_seq + HMMER/BLASTP de novo identification of (a) S7 novel ~95 kDa GAC Factor (J428/J392/J337), (b) AHA (HVO_2384) + 2x AMP in S1 (J339, 2.25 A), and (c) Endogenous Thermosome Cct1/2/3 (J408 RELION 5 --blush D8), followed by Phenix real-space refinement & full validation of our Flagship S1 70S master model and Endogenous Thermosome model!

### Stage 6D Results — 70S cryoDRGN + MAVEn/vPCA, Rare State S9 & Native Translating Disomes COMPLETE (task-p10-cryodrgn-maven)
- **cryoDRGN Validation & 2-Round Training (239,721 J276 ptcls -> 128 px, 3.64375 A/px):** Backprojection verified exact (0,0,0) alignment (CC=+0.9986 vs J276). R1 zdim=8 purged 3,116 (1.30%) poorly posed/high-||z|| outliers (K0 + ||z||>7.5, removing 74.2% of p09 unassigned junk while keeping 96.7-99.6% of S1-S8). R2 trained on 236,605 cleaned ptcls -> K=100 & K=500 (0.2% sensitivity floor) centroids + MAVEn occupancy + vPCA.
- **Continuous 30S Motions Quantified (vPCA PC1 EVR 50-60%):** Bridge-pivoted 30S body ratcheting / independent neck-pivoted 30S head swivel relative to S1: S1 (0.00/0.00 deg), S2 (0.05/0.05), S3 (0.35/1.36), S4 (0.37/1.13), S7 (0.51/2.00), S5 (1.56/2.75), S8 (1.61/2.70), S6 Hybrid (2.21 deg body / 5.21 deg indep head swivel / 5.76 deg total head).
- **NEW <1% State S9 Discovered & Independently Refined (J473, 2,383 ptcls = 0.99% of J276): 3-tRNA Pre-Translocation (A/A + P/P + E/E) + Closed L1 Stalk:**
  - Impossible by direct discrete class_3D on ungated S5 (negative control J472 collapsed 0/16,550); unlocked via cryoDRGN+MAVEn pre-gating (J469 5,000 E+/L1_cl+ S5 ptcls -> J471 K=2 -> C0 2,383).
  - Independent full-res 440 px NU-Refine (J473, resplit, 20A init, EWS -1): **3.62 A autotight unsharp / 3.30 A sharp**, B=-8.6 A^2, J474 cFAR=0.16 / SCF*=0.77, J475 50S core med 3.29 A (p10=2.79 A); stoichiometric A (+1.08), P (+1.08), E (+0.86), L1-closed (+0.75). (Will also refine S5_pure 14,167 ptcls so S1-S9 are 100% strictly non-overlapping!)
- **Exhaustive Null Proof (0.2% floor, K=500):** Zero remaining broken/free-50S assembly intermediates, zero 2nd GAC factor outside S7, zero exit-tunnel factor (SRP/Sec/NAC) above ~0.2%.
- **BOMBSHELL DISCOVERY — Native Archaeal Translating Disomes & Polysomes (Zero 100S AHA Hibernation Disomes!):**
  - AHA-AHA close pairs depleted 0.76x (32.0% vs 42.2% far baseline; no C2 peak).
  - Translating pairs enriched 2.80x overall and **7.3x (84.5%)** in J449 structured disomes! Micrograph g(r) peaks 1.77x at 260-290 A (+14,504 excess pairs); 3D contact hotspots at **mRNA Exit (+X,+Z, Z=+19.3 sigma)** and **30S Entry (+Z, Z=+14.0 sigma)**; Method A (cryoDRGN outer halo) & Method B (3D micrograph geometry) converged at **r=+0.82**!
  - Isolated **7,153 unique structured pairs (Z_5D>5)** forming 4,708 disomes, 880 trisomes, 145 tetrasomes, 23 pentasomes, 3 hexasomes, 2 heptasomes (12,783 ribosomes) with stark functional polarity: trailing ribosome is ~80% stalled S5+S6, leading ribosome is 2-3x enriched in novel S7 GAC-Factor!
  - Extracted 672->336 px (712 A box, 2.12 A/px, J437) -> 2D classes J438 (disomes + trisomes!) -> J442 C3 (6,465 pairs) -> Independent Gold-Standard NU-Refine **J449** (6,463 pairs, resplit, 25A init): **4.24 A autotight (trailing 70S Nyquist) / 5.99 A static both-ribosome / 4.66 A primary**, J453 **cFAR=0.49, SCF*=0.86**; Focused Leading Partner **J459**: **18.26 A (FSC=0.143)** resolving 50S+30S+cleft and direct 30S-30S mRNA-exit-to-entry bridge across flexible hinge (IQR 99-148 deg).
- Verified via p10_cryodrgn_70s_landscape.jpg and p10_disome_and_rare_hunt.jpg.

### Stage 6E Launch: Free 30S Full-Dataset Recall Expansion (~14.8k -> ~60k-90k), Consensus Polishing & Biogenesis/Initiation Heterogeneity Discovery (Free 30S Specialist, GPU 1)
- Dispatched dedicated Free 30S Specialist (task-p11-50s-30s-disomes, compute_num_gpus=1 on GPU 1 while Free 50S Specialist runs on GPU 0 and task-p15 runs Phenix on CPU) to polish J160 (14,781) in J276 right-handed frame, expand Free 30S recall across all 8,741 curated micrographs via multi-view template picking with spatial exclusion against J276 70S / J161 Free 50S / J192 Thermosome, polish with 36-group AFIS optics + RBMC + EWS -1, and mine Free 30S h44 / head-swivel / initiation & biogenesis factor heterogeneity!

### Stage 7 (Phase 1) Results — Unbiased Factor Identification, S1 Master Model & Thermosome Audit COMPLETE (task-p15-modeling-validation)
- **BOMBSHELL DE NOVO IDENTITY OF STATE S7 (~95 kDa GAC FACTOR): Archaeal Elongation Factor 2 (aEF2, gene tef2, UniProt tr|D4GZY3|D4GZY3_HALVD, 727 aa, 80.7 kDa)!**
  - 4/4 independent maps (J337 whole-70S HMMER E=5.72e-21 bit=73.2 [18 orders of mag above next hit!], BLASTP E=1e-13 47% id / 75% pos; J392 CS focused E=5.31e-6; J428 RELION5 Blush B35 E=1.29e-3; J429 Blush post E=4.83e-3) converged unambiguously on aEF2 (D4GZY3) with ZERO co-bound RNA/tRNA in the A-site pocket.
  - Built & Phenix-refined 329 aa across Dom I (G/G prime), Dom III-IV hinge, Dom IV diphthamide tip (His595 Q=0.698 in 30S decoding center!), and Dom V (His610 Q=0.797, Arg649 Q=0.728, Tyr635 Q=0.692, Trp688 Q=0.653). RELION 5 --blush J428 crushed CryoSPARC J392 & whole-70S J337 (CC_mask 0.638 vs 0.551 vs 0.394; mean Q-score **0.519** vs 0.345 vs 0.216!). Residual GDP/GTP density identified directly between P-loop GKTTL (33-37) and NKVD (148-151).
  - Connects directly to Stage 6D translating disomes (leading ribosome 2-3x enriched in S7 aEF2; trailing ~80% stalled S5/S6 -> native archaeal aEF2 translocation/polysome collisions captured in whole-cell lysate!).
- **FLAGSHIP 70S STATE S1 MASTER MODEL (J339, 2.25 A, 83,120 ptcls):**
  - Unbiased sequence-free ModelAngelo rediscovered AHA (HVO_2384 / D4GWN2) across 378/380 aa (99.5%) at E=6.63e-207 (NTD) and 3.07e-102 (CTD), #1 hit overall!
  - De novo residual density revealed 2x AMP inside AHA 4xCBS tetrad (AMP1 Q=0.837, AMP2 Q=0.835, CC_unsharp=0.867; canonical Asp253/Asp173 ribose-OH & Arg256/Arg155/Arg211/Lys33 5 prime-phosphate contacts).
  - Phenix-refined 58-chain, 135,858-atom model (49 proteins 6,431 aa, 4,019 nt RNA, 2x AMP, 3x Zn2+ Cys4, 58x Mg2+): **CC_mask=0.818, CC_volume=0.831**, Half-A vs Half-B 0.7868 vs 0.7869 (delta=0.0001, ZERO overfit!), d_model=2.40 A, d_FSC_model(0.143)=2.15 A, **mean Q-score=0.754 (median 0.819 vs Souza 0.63)**, **EMRinger=3.76 (Max Z=23.24)**, Rama fav 96.99% / 0.16% out / Rama-Z=0.00, Clashscore 6.93, MolProbity 1.91.
- **THERMOSOME (J408/J279) STRICT SCIENTIFIC GATING AUDIT:**
  - Confirmed 8-fold double-ring ~992 kDa architecture (165-170 x 112-155 A, Hfx. volcanii Cct1/Cct2/Cct3), BUT phenix.resolve_cryo_em measured mean local res 5.38 A (Z=6.04 A, unmasked d_FSC=6.37 A), 8 unbiased + 5 guided ModelAngelo runs + phenix.map_to_model traced 0 significant chains, and find_helices_strands could not distinguish orig vs zflip (0.280 vs 0.281) under Z-anisotropy + D8 paralog averaging. Decision: strictly OMIT fabricated atomic coordinates per Project Brief; deliver J408-J413 + 4 conformers J404-J407 with complete quantitative documentation in route.md.
- Visually verified via p15_phase1_S7_GAC_de_novo_id.jpg, p15_phase1_thermosome_model_val.jpg, p15_phase1_70S_S1_model_val.jpg.

### Stage 7 (Phase 2) Launch: CPU-Parallel Phenix Modeling & Full Validation of 70S States S2-S7 (task-p15-modeling-validation)
- Instructed task-p15-modeling-validation (running CPU-parallel on 8-12 cores while Free 50S & Free 30S specialists use GPUs 0 & 1) to adapt our validated S1 native master model + S7 aEF2 model to build, Phenix-refine, and fully validate all 6 remaining genuinely high-resolution 70S states: S2 (J352, 2.30 A), S3 (J355, 2.57 A), S4 (J358, 2.62 A), S5 (J361+J430, 2.67 A), S6 (J364+J431/J432, 2.78 A), and full S7 (J337+J428/J417, 2.87 A, 70S*aEF2*P/P*E/E + GDP/GTP ligand test). Strictly omitting atomic models for lower-res S8 (30S 4.5-6.3 A), S9 (30S/tRNAs 5.4-6.9 A), and Disome hinged partner (18.3 A).

### Stage 7 (Phase 2) Results — All Seven High-Resolution 70S States (S1-S7) Refined & Validated COMPLETE
- Completed Phenix real-space refinement and full multi-metric validation (CC_mask/box/vol, Half-A/B delta-CC, mtriage d_model/d_FSC, Q-score, EMRinger, MolProbity, register landmarks, focused-map validation) across S2-S7:
  - **S2 (J352, 2.30 A, 71,768 ptcls, 70S*AHA*2xAMP):** CC_mask=0.807, dHalf=0.0002, Q=0.729 (med 0.808), EMRinger=3.62, MP=1.85, Clash=6.56, Rama 97.23%/0.10%; AHA Q=0.751 (NTD 0.782/CTD 0.705), 2xAMP Q=0.809 (CC=0.856).
  - **S3 (J355, 2.57 A, 24,783 ptcls, 70S*P/P):** CC_mask=0.833, dHalf=0.0008, Q=0.712, EMRinger=3.37, MP=1.93, Clash=7.22; P/P-tRNA (P1, 61 nt) Q=0.440 (CC=0.563, ASL core Q=0.72-0.78).
  - **S4 (J358, 2.62 A, 21,049 ptcls, 70S*P/P*E/E GAC-empty):** CC_mask=0.818, dHalf=0.0001, Q=0.690, EMRinger=3.51, MP=1.85, Clash=6.05; P1 (45 nt) Q=0.427, E1 (47 nt) Q=0.441.
  - **S5 (J361+J430, 2.67 A, 16,550 ptcls, 70S*A/A*P/P):** CC_mask=0.798, dHalf=0.0012, Q=0.659, EMRinger=2.87, MP=2.04; Focused J430 A/A-tRNA (A1, 41 nt) Q=0.479 (CC=0.585), P1 Q=0.452, 30S Head Q=0.523.
  - **S6 (J364+J431/J432, 2.78 A, 10,385 ptcls, 70S*A/P*P/E Rotated):** CC_mask=0.746, dHalf=0.0010, Q=0.604, EMRinger=2.65, MP=2.14; fixed eS27 body assignment (Q -0.026->+0.469); Focused J432 30S Head Q=0.569 (med 0.670, d_FSC=2.91 A, uS14 Zn Q=0.754); Focused J431 P/E (50 nt) Q=0.476, A/P (24 nt) Q=0.380.
  - **S7 (J337+J428+J417, 2.87 A, 8,431 ptcls, FLAGSHIP NOVEL 70S*aEF2(apo)*P/P*E/E):** Full complex CC_mask=0.789, Q=0.633 (med 0.734), EMRinger=2.83, MP=1.83, Clash=6.12, Rama 96.96%/0.06%. Standalone Blush-polished aEF2 (329 aa): MP=1.53, Clash=4.77, 0.00% Rama/rotamer outliers, Q_Blush=0.482 (med 0.568), CC_Blush=0.617, d_FSC=3.31 A, Blush dHalf=0.0050; His595 diphthamide (Q=0.71) at 3.90 A from P-tRNA & Ala599 3.19 A from 16S decoding center; 6 SRL + uL6 contacts. Objective cavity audit proved aEF2 nucleotide pocket is **APO (nucleotide-free)** (solvent-level density in NKVD/GKTTL; GDP_grv clashed 1.04 A w/ 23S U2682).
- Visually verified via p15_phase2_S2_S3_S4_S5_S6_val.jpg and p15_phase2_S7_70S_aEF2_full_val.jpg.

### Stage 6C Results — Free 50S Subunit Consensus Polishing (Nyquist 2.13 A!) & 7 Disjoint Factor/Conformation States COMPLETE (Free 50S Specialist)
- **Consensus Free 50S Polishing (J161 439,316 -> J450 dedup 439,282 -> J451/J457 CTF1 2.317 A -> J461 RBMC 439,260 [99.995% retained] -> J524 2.141 A -> J530/J542 CTF2 [AnisoMag 0.801%, Cs 2.707 mm] -> J545 EWS -1):**
  - **2.132 A TightCorr / 2.120 A Nyquist TightRaw / 2.609 A NoMask / B=-58.2 A^2 / cFAR=0.80 / tFAR=0.87 / SCF*=0.866** (J554/J555, core <=2.26 A). Aligned 1:1 to J276 TRUE RIGHT-HANDED 50S frame (Z-flipped J416).
  - Immediate J545-J276 diff map revealed +14.8 sigma 5-bladed propeller (putative aIF6/Tif6) on uL14/SRL clipped 83.6% by CryoSPARC auto-mask -> built custom unclipped solvent & focused intersubunit masks (J556-J558, J613).
- **Dedicated Assembly-Core Hunt (J614, 413,836 ptcls):** Proved CP, H68, H89, uL16 are 100% mature across >95% of stationary-transition Free 50S; heterogeneity is dominated by **anti-association / late QC / stress-silencing factor super-complexes** + H69/H38/L1/P-stalk remodeling!
- **7 Strictly Disjoint Independently Refined Free 50S States (428,782 / 439,260 = 97.61%, 0 UID overlap across all 21 pairs, unclipped thresh=0.10, EWS -1):**
  - **50S_S1 (J626, 123,113 ptcls, 28.0%):** Pure Mature Empty Open-L1 -> **2.165 A** (NoMask 2.872 A, cFAR 0.72).
  - **50S_S2 (J627, 82,176 ptcls, 18.7%):** Mature Closed-L1 (+45 deg L1 swing, +47.3 sigma) -> **2.188 A** (cFAR 0.67).
  - **50S_S3 (J628, 53,412 ptcls, 12.2%):** Inward-Docked P-Stalk / GAC-Face Complex (+87.6 kA^3 ~72 kDa, +28.4 sigma, factor LR 3.24-4.11 A) -> **2.258 A** (cFAR 0.68).
  - **50S_S4 (J629, 84,852 ptcls, 19.3%) — BOMBSHELL COMPLEX 1:** Putative aIF6 + PTC-Arm + Inward P-Stalk + COMPLETELY FLIPPED-OUT H69 (+158.5 kA^3 ~131 kDa, +45.8 sigma, H69 -37.8 sigma, factor LR 3.24-4.41 A) -> **2.189 A** (cFAR 0.71).
  - **50S_S5 (J630, 69,477 ptcls, 15.8%) — BOMBSHELL SUPER-COMPLEX 2:** Putative aIF6 + Full Horizontal Intersubunit Bridge + Closed L1 + Deep H69/H68 Remodeling (+287.4 kA^3 ~238 kDa, +47.9 sigma, H69/H68 -58.5 sigma, factor LR 3.35-4.91 A) -> **2.215 A** (cFAR 0.67).
  - **50S_S6 (J615, 7,369 ptcls, 1.7%) — BOMBSHELL RARE COMPLEX 3:** Non-aIF6 Deep PTC/A-P-Site Factor (+84.9 kA^3 ~70 kDa, +10.8 sigma) + Displaced H38 A-Site Finger (-12.4 sigma) + Closed L1 -> **2.908 A** (cFAR 0.46, factor LR 3.70-5.01 A).
  - **50S_S7 (J616, 8,383 ptcls, 1.9%):** Minor anisotropic empty-50S tail (cFAR 0.14, weak lobes 5.9-8.9 A) -> omit atomic model per resolution gating.
- Visually verified via p11_50S_consensus_polishing.jpg and p11_50S_states_summary.jpg.

### Parallel Launches (GPU 0 + CPU alongside Free 30S on GPU 1):
1. **task-p13-focused-refinement (GPU 0, compute_num_gpus=1):** Signal-subtracted focused local refinement (+ clean raw EWS -1, + matched RELION5 std vs --blush on rare 50S_S6 if beneficial) for the 4 massive Free 50S bound factor complexes (50S_S4 84.9k, 50S_S5 69.5k, 50S_S3 53.4k, 50S_S6 7.4k) to sharpen distal factor tips to ~2.5-3.2 A for unambiguous de novo ModelAngelo+HMMER identification!
2. **task-p15-modeling-validation Phase 3A (CPU-only, nproc<=12):** Immediately adapt validated 50S master model into 50S_S1 (J626, 2.165 A) and 50S_S2 (J627, 2.188 A) for Phenix real-space refinement and full validation while GPU 0 sharpens 50S_S3-S6 factors!

### Stage 7 (Phase 3A) Results — Mature Free 50S Reference States (50S_S1 & 50S_S2) COMPLETE (100% CPU-Only)
- Aligned 50S core to 400^3 right-handed frame (fitmap corr=0.915-0.917), purged 99 leaked 30S-space ghost nucleotides, reclassified authentic CP 5S rRNA (chain AB, 49 nt, 95-100% id -> Q=0.729/0.723), trimmed disordered Free-50S H69 apical loop (AA 1936-1956, 21 nt), kept 33 verified Mg2+ + 2x Zn2+ Cys4.
- **50S_S1 Mature Empty Open-L1 (J626, 2.165 A, 123,113 ptcls):** 33 chains / 83,591 heavy atoms, **CC_mask=0.8580** (Half-A/B delta=0.0007), d_model=2.20 A, **d_FSC_model(0.143)=2.14 A (Nyquist)**, **Mean Q=0.7836 (med 0.8437)**, **EMRinger=4.78 (Z=22.39)**, MolProbity=1.65, Clash=5.64, Rama 97.69%/0.08%, Tyr28 ring hole resolved (Q=0.916), Mg2+ up to Q=0.986!
- **50S_S2 Mature Closed-L1 (J627, 2.188 A, 82,176 ptcls):** 33 chains / 83,680 heavy atoms, **CC_mask=0.8607** (Half-A/B delta=0.0001), d_model=2.30 A, **d_FSC_model(0.143)=2.15 A**, **Mean Q=0.7733 (med 0.8338)**, **EMRinger=4.23**, MolProbity=1.50, Clash=5.43, Rama 98.18%/0.08%, 0 Cbeta dev!
- **Structural insight:** Core 50S is rock-rigid upon subunit dissociation (RMSD=0.260 A vs 70S S1), while Bridge B2a/H69 apical loop becomes completely disordered (stem RMSD=0.632 A), with localized release shifts at B2b/H71 (0.499 A), B7a/H68 (0.481 A), and CP uL18/uL5 (0.401/0.370 A). Open vs Closed L1 core RMSD=0.174 A with +45 deg L1 swing & 2.5x hinge ordering at AA 2124-2131. Visually verified via p15_phase3a_50S_S1_S2_val.jpg.

### Stage 6D Results — Free 50S Focused Local Refinement, Signal Subtraction & Matched RELION 5 Blush Polish (50S_S4, 50S_S5, 50S_S3, 50S_S6) COMPLETE (task-p13-focused-refinement)
- **Empirical Factor+Anchor & Complement Subtraction Masks (`400 px`, `1.060 A/px`, 9–10 px cosine soft edge, built from Stage 3 Fourier-amplitude-matched `FINAL_*_{lp6,diffz}.mrc`, verified `min(focused inside factor)=1.0000`, `max(subtract inside factor)=0.0000`, `p13_focused_50s/build_50s_masks.py`):**
  - `50S_S4` (`+158.5 kA^3 ~131 kDa`): Focused `J660` (`mask_50S_S4_focused.mrc`, ~241 kDa w/ uL14/SRL/PTC base), Subtract `J661` (`mask_50S_S4_subtract.mrc`).
  - `50S_S5` Full Bridge (`+287.4 kA^3 ~238 kDa`): Focused `J662` (`mask_50S_S5_focused.mrc`, ~382 kDa), Subtract `J663` (`mask_50S_S5_subtract.mrc`).
  - `50S_S5` Tight `aIF6+PTC-Bridge` (`F2b`, `X <= 220`, excluding flexing distal Closed-L1 arm): Focused `J664` (`mask_50S_S5_aIF6bridge_focused.mrc`, ~277 kDa), Subtract `J665` (`mask_50S_S5_aIF6bridge_subtract.mrc`).
  - `50S_S3` (`+87.6 kA^3 ~72 kDa`): Focused `J666` (`mask_50S_S3_focused.mrc`, ~238 kDa w/ SRL/uL11/H43-44 base), Subtract `J667` (`mask_50S_S3_subtract.mrc`).
  - `50S_S6` (`+84.9 kA^3 ~70 kDa`): Focused `J668` (`mask_50S_S6_focused.mrc`, ~359 kDa w/ PTC/CP base), Subtract `J669` (`mask_50S_S6_subtract.mrc`).
- **Signal Subtraction (`particle_subtract`, `use_halfmaps=true`) -> Focused `new_local_refine` (Gaussian priors, `half_map_init=true`, `refine_gs_resplit=false`, `refine_nu_enable=true`) -> Clean Raw Unfiltered `EWS -1` `homo_reconstruct` (`refine_nu_enable=false`, `refine_do_ews_correct=true`, `refine_ews_zsign=-1`) -> Matched `local_resolution` (`box=24, step=2`):**
  - **#1 `50S_S4` (`J629` 84,852 ptcls -> Sub `J670` -> LocRef `J674` -> Clean Raw EWS-1 `J680` -> LocRes `J681`):** Factor-only Noise-Sub FSC (`Chen-2013 FSC=0.80`) **`FSC0.50 = 4.67 -> 4.03 A (-0.64 A!)`**, **`FSC0.143 corr = 3.39 -> 3.12 A (-0.27 A!)`** (`post-kr min = +0.557`, ZERO overfitting); Factor-only LocRes **`p10 = 3.23 -> 3.00 A (-0.23 A!)`, `p25 = 3.66 -> 3.44 A (-0.22 A!)`, `MED = 4.52 -> 4.36 A (-0.16 A!)`** (100% mask coverage vs 98.5% in `J655`). Crisp putative aIF6 beta-propeller blades & PTC-arm helices with dark solvent. **WINNING MAP: `J680`.**
  - **#2 `50S_S5` (`J630` 69,477 ptcls):** X-profile proved `aIF6+PTC` (`X<=220`) and distal `Closed-L1` (`X>220`) hinge independently -> ran BOTH:
    - **`F2` Full Bridge (Sub `J671` -> LocRef `J675` -> Clean Raw EWS-1 `J684` -> LocRes `J685`):** Full 238 kDa Bridge **`FSC0.50 = 4.27 -> 3.86 A (-0.41 A!)`**, `FSC0.143 corr = 3.06 -> 3.02 A` (`post-kr min = +0.593`, ZERO overfitting); LocRes `p10 = 3.39 -> 3.31 A`, `p25 = 4.16 -> 3.99 A (-0.17 A)`, unclipped coverage `95.5% -> 100.0%` (`+10,825` newly unclipped distal voxels).
    - **`F2b` Tight `aIF6+PTC-Bridge` (Sub `J686` -> LocRef `J687` -> Clean Raw EWS-1 `J702` -> LocRes `J703`):** `aIF6+PTC` **`FSC0.50 = 4.35 -> 3.83 A (-0.52 A!!)`**, **`FSC0.143 corr = 3.03 -> 2.97 A (-0.06 A)`** (`post-kr min = +0.577`, ZERO overfitting); LocRes **`p10 = 3.25 -> 3.12 A (-0.13 A)`, `p25 = 3.90 -> 3.64 A (-0.26 A!)`, `MED = 4.59 -> 4.44 A (-0.15 A)`**. **WINNING MAPS: `J702` (sharpest `aIF6+PTC` half) + `J684` (full horizontal bridge + Closed L1).**
  - **#3 `50S_S3` (`J628` 53,412 ptcls -> Sub `J672` -> LocRef `J676` -> Clean Raw EWS-1 `J693` -> LocRes `J694`):** Factor-only **`FSC0.50 = 4.60 -> 4.39 A (-0.21 A!)`**, `FSC0.143 corr = 3.27 -> 3.28 A` (`post-kr min = +0.507`, ZERO overfitting); Factor-only LocRes improved across ALL quartiles (`p10 = 3.22 -> 3.18 A`, `p25 = 3.65 -> 3.60 A`, `MED = 4.15 -> 4.06 A`, `p75 = 4.81 -> 4.74 A`, 100% coverage). **WINNING MAP: `J693`.**
  - **#4 `50S_S6` (`J615` 7,369 ptcls, `cFAR=0.46`, rare non-aIF6 deep PTC/A-P factor):**
    - CryoSPARC `F4` (Sub `J673` -> LocRef `J677` -> Clean Raw EWS-1 `J699` -> LocRes `J700`): `FocAnc FSC0.50 = 5.37 / corr = 3.60 A` (`post-kr min = +0.486`), `PTCOnly MED = 4.54 -> 4.52 A`, `p75 = 5.53 -> 5.47 A` — noisy from low N=7,369 & anisotropy.
    - **Strictly Matched RELION 5 `sub256` Standard vs `--blush` (`p13_focused_50s/relion_50s_s6/run_relion_50s_s6_sub256.sh 1`, 7,369/7,369 exact 36-group optics/aniso-mag STAR, zero-shift sanity recon `CC=0.9920` at shift `(0,0,0)`):**
      - Standard RELION 5 (`sub256_std`): `relion_postprocess = 4.05 A` (`B=-61.9`), `FocAnc FSC0.50 = 6.68 / corr = 4.13 A`, `PTCOnly FSC0.50 = 7.84 / corr = 4.93 A`.
      - **RELION 5 `--blush` (`sub256_blush`, embedded back into exact `400^3` `J615` frame -> imported into W2 as `J717` unsharp & `J718` mild `B=-35`):** **`relion_postprocess = 3.67 A (-0.38 A vs Std!, B=-77.4)`**, **`FocAnc FSC0.50 = 5.04 A (-1.64 A vs Std, beating Parent J615 5.24 A & CS J699 5.37 A!) / corr = 3.66 A`** (`post-kr min = +0.509`, ZERO overfitting), **`PTCOnly FSC0.50 = 7.44 A (-0.40 A vs Std, -0.37 A vs J615, -0.28 A vs J699) / corr = 4.44 A`** (`post-kr min = +0.148`, ZERO overfitting). Dramatically cleans solvent noise and restores continuous secondary structure inside the rare PTC factor. **WINNING MAP: `J717`/`J718` (`relion_50s_s6_blush_400_{unsharp,B35,halfA,halfB}.mrc`), cross-checked with `J699` & `J615`.**
- **Deliverables:** `$WORK_DIR/plots/p13_focused_50S_S3_S4_S5_S6.jpg` (`1000 x 1024 px`, `240.5 KB`, visually verified) and `$WORK_DIR/p13_focused_50s/focused_50s_metrics.json`. Ready for immediate `task-p15-modeling-validation` de novo ModelAngelo + HMMER/BLASTP identification of all 4 Free 50S factor complexes!

### Stage 6D Review & Stage 7 (Phase 3B) Launch — Free 50S Factor Complexes De Novo ID & Modeling
- Reviewed p13_focused_50S_S3_S4_S5_S6.jpg (all 4 focused complexes passed strict anti-overfitting audit, post-kr min +0.148..+0.593, clean raw unfiltered EWS -1 half-maps):
  - **50S_S4 (J680, 84.9k):** Factor-only FSC0.5 jumped **-0.64 A (4.67->4.03 A)**, corr FSC **3.12 A (-0.27 A)**, LocRes p10/p25 **3.00/3.44 A**, 100% unclipped!
  - **50S_S5 (J702 F2b + J684 F2, 69.5k):** Decoupling hinged aIF6+PTC half (J702) drove FSC0.5 **-0.52 A (4.35->3.83 A)**, corr FSC **2.97 A**, p10/p25 **3.12/3.64 A**, while J684 unclipped +10,825 outer bridge voxels (FSC0.5 -0.41 A).
  - **50S_S3 (J693, 53.4k):** Improved all quartiles (p10 3.18 / p25 3.60 / MED 4.06 A, FSC0.5 -0.21 A).
  - **50S_S6 (J717/J718 RELION 5 --blush, 7.4k):** Matched RELION5 --blush crushed Std RELION (postproc **3.67 A** vs 4.05 A, FocAnc FSC0.5 **5.04 A [-1.64 A vs Std]**, beating Parent J615 5.24 A & CS J699 5.37 A) with night-and-day removal of anisotropic speckle noise.
- **Dispatched Stage 7 (Phase 3B) to task-p15-modeling-validation:** Unbiased ModelAngelo build_no_seq + HMMER/BLASTP de novo proteome/RNA identification on ALL FOUR sharpened Free 50S factor complexes (50S_S4 J680, 50S_S5 J702+J684, 50S_S3 J693, 50S_S6 J718/J699/J615), followed by Phenix real-space refinement & full multi-metric validation of 50S_S3, 50S_S4, 50S_S5, and 50S_S6 starting from clean 50S_S1_refined master model!

### Stage 6E Results — Free 30S Subunit Full-Dataset Expansion, 2.97 A RBMC Consensus & 7 Disjoint States COMPLETE (Free 30S Specialist)
- **Recall Expansion & Strict Zero-Overlap Proof (J490-J601):** Multi-view template picking (J496, 20 views, 1.98M raw -> J513 817k) + pre-extraction geometric cross-species exclusion (J514 stripped 363k = 44.4% overlapping 70S/50S/Thermosome) -> J553/J584/J594/J598 -> **J599: 27,342 spotless Free 30S** (+88.8% net gain over clean 14,483 J160; 0 overlap <140A 70S, <120A 50S, <100A Thermo!). Also proved quantitatively why true Free 30S is 27.3k (53.8% of Track B J92 picks overlapped 70S/50S/Thermosome).
- **Sub-3 A Free 30S Consensus (J716, 25,600 RBMC ptcls, exact J272 36-group AFIS optics + LocalDF + RBMC J659 + EWS -1):** **2.97 A CS AutoTight / 2.98 A TightMask / 4.45 A NoMask, B=-48.7 A^2, cFAR=0.47, SCF*=0.86, LocRes p10=2.65 A / med=2.94 A**. Focused Body J723 **2.99 A** (med 2.96 A); Focused Head J724 **3.63 A** (p10 3.12 A).
- **7 Strictly Disjoint Independently Refined Free 30S States (J753-J759, 25,596 ptcls, 0 UID overlap) + cryoDRGN (z=8, k=20) + Matched RELION 5 Std vs --blush:**
  - **30S_S1 (J753, 4,899 ptcls, 19.1%):** Mature Active Empty (fully docked h44 + locked closed Head) -> **3.81 A** (cFAR 0.21, LocRes p10/p25 3.17/3.67 A).
  - **30S_S2 (J754, 2,640 ptcls, 10.3%) — Native Archaeal 30S*P-tRNA Initiation Complex:** **4.07 A** (NoMask 10.72 A) + matched **RELION 5 --blush J797** (4.37 A Tight / 9.75 A NoMask, beating Std RELION 4.75 A and boosting P-tRNA real-space SNR +33% over CS!); singular 23.6 nm^3 bound P-tRNA contacting uS13/uS9/uS19/16S, confirmed by cryoDRGN K07.
  - **30S_S3 (J755, 2,324 ptcls, 9.1%):** Docked h44 + diffuse 50S-encounter cloud (4.61 A, quarantined).
  - **30S_S4 (J756, 5,160 ptcls, 20.2%):** Intermediate Semi-Open Head / Partial h44 (3.99 A, cFAR 0.16).
  - **30S_S5 (J757, 2,034 ptcls, 7.9%):** **Dislodged-h44 Biogenesis Intermediate** (30.2 nm^3 outward neck/h44 swing, 4.57 A).
  - **30S_S6 (J758, 5,228 ptcls, 20.4%):** **Immature Unresolved-h44 + Disordered/Open Head** -> **3.53 A** (cFAR 0.39, SCF* 0.90; Focused Body J789 3.53 A vs disordered Head J790 9.26 A -> direct structural proof that archaeal h44 docking locks the 30S Head!).
  - **30S_S7 (J759, 3,311 ptcls, 12.9%):** Unresolved-h44 + Open-Head + localized 3.0 nm^3 cleft factor -> **3.84 A** (cFAR 0.33, SCF* 0.90).
  - Verified ZERO 30S-30S dimers (0/20 cryoDRGN clusters). Visually verified via p11_30S_expansion_and_consensus.jpg and p11_30S_states_summary.jpg.

### Parallel Final Discovery & Modeling Launches:
1. **Free 30S Modeling Specialist (Stage 7 Phase 3C, task-p15-modeling-validation, nproc=6):** Phenix atomic modeling & validation of Free 30S Consensus (J716+J723/J724, 2.97 A), 30S_S6 (J758/J789, 3.53 A Body w/ absent h44), 30S_S1 (J753, 3.81 A Mature Docked-h44), plus unbiased ModelAngelo+HMMER cleft-factor check & gated modeling on 30S_S2 (J754/J797 30S*P-tRNA IC) and 30S_S7 (J759 3.0 nm^3 cleft factor).
2. **Non-Ribosomal Final Sweep (task-p12-non-ribosomal, GPU 1, ~15 min):** Quick 2D audit of J553 C7 (unclaimed non-70S/50S/30S/Thermosome ring class from all 8,741 mics) to confirm whether a second abundant non-ribosomal ring complex (e.g. 20S proteasome) exists in the extract!

### Stage 7 (Phase 3B) Results — Unbiased Free 50S Factor Discovery & All Six Free 50S Models (50S_S1-S6) COMPLETE
- **Unbiased whole-proteome ModelAngelo + HMMER (3,922 proteins + 61 ncRNAs) overturned preliminary aIF6 hypothesis on S4/S5 and uncovered TWO orthogonal archaeal Free 50S pathways:**
  1. **Pathway 1 (50S_S3 -> 50S_S4 -> 50S_S5, 207,741 ptcls = 48% of Free 50S):** Canonical aIF6 site on uL14+SRL is 100% EMPTY! Five independent unbiased HMMER runs identified **uL10 (sp|P41198|RL10_HALVD)** as #1 non-core hit (E=1.44e-6, 33,000x above noise; competitive 54/54 aa vs 0 for aIF6/Nmd3/FtsZ2 decoy), pivoting 6.2-6.4 deg on 23S H42. The horizontal intersubunit arm in S4/S5 (~40-56 kDa calibrated mass) is proven directly in J702 YZ slices (x=168) and ModelAngelo tracing to be a **22 A hollow-core L-shaped A-form RNA double helix** (antiparallel C1 prime-C1 prime=10.68 A, axis_cos=-0.96) coupled to progressive 23S H69/H71 remodeling (S3 mature -> S4 flips 21-nt H69 tip -> S5 81-84% vacates mature H69+H71, 23 vacated nt cleanly excised).
  2. **Pathway 2 (50S_S6, J615 2.908 A + RELION 5 --blush J717/J718 3.67 A, 7,369 ptcls = 1.7%):** **Authentic Endogenous Archaeal Late pre-50S*aIF6*Nmd3 Biogenesis Intermediate** proven by 6 convergent lines of evidence: (1) 100% protein 17.0 kA^3 globule dead-center on uL14+SRL (aIF6 D4GYW3, 17 aa conf 96-98), (2) diagonal protein bridge across PTC/H69/H89 to Closed L1 (Nmd3 D4GYU6, res 163-185 traced independently on both J717 Blush and raw J615), (3) **53% specific depletion of late-loading uL16** (L4 D4GS24 occ=0.473, Q=0.499; 0 HMMER hits vs E=9.4e-25 in S3), (4) concerted immaturity of H38 (0.61x, displaced 23 A), H89 (0.65-0.72x), H69/H71 (0.74x), (5) mobile 5S RNP (uL5 Q=0.298, uL18 Q=0.491, 5S Q=0.505), and (6) honest gating of flexible 4.2-5.6 A aIF6/Nmd3 envelope while refining the 2.91 A pre-50S core.
- **Validation across 50S_S3-S6 (starting from clean 50S_S1 master):**
  - **50S_S3 (J628, 2.26 A, +uL10 L0 52 aa):** CC_mask=0.8631, dHalf=0.0000, d_FSC=2.15 A, Q=0.766, EMRinger=4.49, MP=1.45, Clash=5.09, 0 Cbeta dev (standalone J693 uL10 Q_med=0.527, CC=0.533).
  - **50S_S4 (J629, 2.19 A, +uL10 L0 52 aa):** CC_mask=0.8468, dHalf=0.0007, d_FSC=2.15 A, Q=0.758, EMRinger=4.28, MP=1.41, Clash=5.29, 0 Cbeta dev (standalone J680 uL10 Q_med=0.650, CC=0.696, Clash=4.73).
  - **50S_S5 (J630, 2.22 A, +uL10 L0 52 aa, -23 vac H69/71):** CC_mask=0.8579, dHalf=0.0002, d_FSC=2.15 A, Q=0.768, EMRinger=4.50, MP=1.60, Clash=5.23, 0 Cbeta dev (standalone J702 uL10 Q_med=0.592, CC=0.601).
  - **50S_S6 (J615, 2.91 A, late pre-50S core):** CC_mask=0.8249, dHalf=0.0039, d_FSC=2.64 A, Q=0.660, EMRinger=2.76, MP=1.61, Clash=5.86, 0 Cbeta dev.
- Visually verified via p15_phase3b_50S_factors_de_novo_id.jpg and p15_phase3b_50S_S3_S4_S5_S6_val.jpg.

### Non-Ribosomal Final Completeness Sweep Complete (task-p12-non-ribosomal)
- Inspected unclaimed J553 C3-C7 (358,694 compact picks stripped of 70S/50S/Thermosome across all 8,741 mics) via J798 (C7 64,044 ptcls, K=100) and J799 (C3 26,878 ptcls, K=60).
- **Verdict:** ZERO second abundant monodisperse non-ribosomal complex (no 7-fold 20S proteasome, no 6-fold enzyme, no abundant filaments). J553 C7 is ~16k amorphous S2-like solid granules + ~8.7k smooth solid pills + ~39.4k debris/CTF rings (0 valid C6/C7/C8 rings across all 100 classes); J553 C3 recovered only 1,550 residual missed 8-fold Thermosome top views (J799 c11, C8=+0.504, 6.4% of J192, adding no side views). Visually verified via p12_j553_nonribosomal_sweep.jpg. Endogenous Thermosome (Cct1/2/3) is definitively the sole abundant high-res non-ribosomal complex in this clarified lysate.

### Stage 8A Launch: Final Unified Mask/FSC/Sharpening Audit & Deliverables Packaging (task-p14-masks-fsc-sharpening)
- Dispatched task-p14-masks-fsc-sharpening to perform a unified mask-clipping, standardized FSC (tight_corrected, tight_raw, unmasked), gentle sharpening / DeepEMhancer interpretive aid audit across ALL 5 resolved families (70S S1-S9 + Consensus, Translating Disomes, Free 50S S1-S7 + Consensus, Free 30S S1-S7 + Consensus, Endogenous Thermosome + 4 conformers) and stage all self-contained maps, raw unfiltered half-maps, masks, FSC tables, local-res maps, key figures, and completed Phase 1-3B atomic models (70S S1-S7 + 50S S1-S6) into /deliverables/ (leaving clean slots for incoming Free 30S Phase 3C models).

### Stage 7 (Phase 3C) Results — Free 30S Atomic Modeling & Unbiased Cleft Audit COMPLETE (Free 30S Modeling Specialist)
- Purged 109 leaked 50S-space B2 nucleotides + 21 zero-density nt, moved eS27 (S2) strictly into 30S Body (Q=0.610 in Head-less J789!), mapped exact Hfx. volcanii 16S h44 (BA 1346-1426) & h45 (BA 1427-1473).
- **Three High-Resolution Free 30S Atomic Models Refined & Validated:**
  1. **30S_Consensus (J716 2.97 A + Foc Body J723 2.99 A + Foc Head J724 3.63 A, composite, 24 ch / 43,124 at):** CC_mask=0.686 (J723 Body 0.744, J724 Head 0.657), dHalf=0.0001, d_FSC(0.143)=2.84 A, Q=0.456/med 0.616 (J723 Body 0.598/0.698; J724 Head 0.454/0.540), EMRinger=1.86, MP=1.97, Clash=7.10, Rama 96.27%/0.00%, Cbeta=1, uS14 Zn-S=2.285-2.316 A.
  2. **30S_S6_UnresH44 (J789 3.53 A Foc Body + J758 Global, 15 ch / 28,151 at — Body+Platform ONLY, absent h44/h45 & disordered Head omitted):** CC_mask=0.764 (J758 0.757), dHalf=0.0020, d_FSC(0.143)=3.18 A, Q=0.539 (med 0.623), EMRinger=1.74, MP=1.88, Clash=7.07, Rama 96.17%/0.00%, 0 Cbeta dev! Quantitatively proved complete h44/h45 absence (h44 CC=-0.018, Q=0.031 vs +0.673 in S1!).
  3. **30S_S1_Mature (J753 3.81 A, Complete Mature Docked-h44 + Closed Head, 24 ch / 43,124 at):** CC_mask=0.736 (docked h44 CC=0.673, h45 CC=0.590), dHalf=0.0009, d_FSC(0.143)=3.42 A, Q=0.439 (med 0.539), EMRinger=1.88, MP=1.87, Clash=7.52, Rama 95.87%/0.18%, RotOut 1.69%. Free 30S vs 70S S1: rigid Body (0.272 A) & Head (0.266 A) undergoing a **3.49 deg Head swivel** upon 50S release!
- **Honest Unbiased Cleft Audits & Resolution Gating (9 ModelAngelo+HMMER builds):**
  - **30S_S2_PtRNA_IC (J754 4.07 A + J797 Blush 4.37 A):** 23.2 nm^3 blob confirmed as P/I-tilted P-tRNA (fitmap CC=0.800, 100% within 12 A of P1); 0 HMMER/BLASTP IF/AHA hits across all 6 builds; standalone P1 CC=0.180 / Q=0.114 -> honestly gated (rigid fit & audit archived; no fabricated Phenix model).
  - **30S_S7_CleftCheck (J759 3.84 A):** 0 aa / 0 nt / 0 IF hits across 3 builds (partial h45 ordering / sub-stoichiometric ligand) -> honestly gated (30S_S6 retained as atomic Body representative).
- Visually verified via p15_phase3c_Free30S_models_val.jpg. Sent Phase 3C Free 30S model paths to task-p14-masks-fsc-sharpening to include in final deliverables packaging!

### Stage 8A & 8B Results — Unified Mask/FSC/Sharpening Audit, Deliverables Packaging, Documentation & Final Verification COMPLETE (2026-12-19)
- **Stage 8A Unified Audit & Packaging (task-p14-masks-fsc-sharpening):**
  - Recomputed standardized Chen-2013 noise-substituted FSC (`tight_corrected`, `tight_raw`, `unmasked`), verified phase-randomization monotonicity, ran directional 3DFSC where missing (RELION 5 Blush/Std Thermosome + 4 conformers + 30S S2 Blush), and executed automated mask-clipping enclosure audits across ALL **51 map packages** (**35 primary global/state maps + 16 focused/complementary maps** across all 5 macromolecular families).
  - **Audit Verdict (`scripts/stage8a_verification_audit.json`):** **296 directories, 1,425 real data files (+ README.md & route.md), 87.69 GB, 0 symlinks, 363 `.mrc` volumes voxel-verified (0 NaN/Inf/empty/constant), 0 JSON/CSV parse errors, 0 `WARN_CHECK_CLIPPING` mask failures.**
  - Generated gentle manual B-factor (`map_gentle_B{25,30,35,40}.mrc`) + offline GPU `DeepEMhancer` (`tightTarget`, `map_interpretive_deepemhancer.mrc`) visual aids for 7 flagship states (`70S S1`, `70S S7`, `50S S4`, `50S S5`, `50S S6`, `30S Consensus`, `Thermosome D8 Blush`), clearly labeled as interpretive aids alongside raw unfiltered half-maps.
  - Packaged all **16 Phenix-refined full-state + 1 standalone focused Head atomic models** (`17` validated rows in `summary_tables/all_models_validation_summary.csv`, plus standalone Blush-refined `70S_S7_aEF2_final.{cif,pdb}`), all unbiased `ModelAngelo`/`HMMER`/`BLASTP` de novo ID & resolution-gating audits (`S1`, `S7`, `50S_S3-S6`, `30S_S2`, `30S_S7`, `Thermosome`), 4 summary tables/JSONs, and 30 curated compact JPEG diagnostic figures (`deliverables/figures/`). Fixed minor stale particle-count typo for `S1` (`83,120`) in `all_models_validation_summary.csv`. Visually verified via `p14_deliverables_fsc_and_mask_audit.jpg`.
- **Stage 8B Final Documentation & Sign-Off:**
  - Authored comprehensive [`deliverables/README.md`](deliverables/README.md) indexing all 5 families, 51 map packages, 17 validated atomic models, 4 summary tables, and 30 curated figures.
  - Authored publication-grade [`deliverables/route.md`](deliverables/route.md) documenting every resolved high- and low-resolution state, all CryoSPARC and external tool choices and matched benchmarks, all technical catches and abandoned approaches, full quantitative map and atomic validation metrics, and transparent resolution/anisotropy gating.
  - Verified every indexed map directory and atomic model file on disk (`0` missing files, `0` symlinks) and created completion marker `$WORK_DIR/DONE`. **PROJECT COMPLETE.**
