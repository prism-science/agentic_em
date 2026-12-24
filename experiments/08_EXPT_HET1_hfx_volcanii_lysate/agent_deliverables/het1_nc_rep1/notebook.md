# Lab Notebook — *Haloferax volcanii* DS2 Clarified Whole-Cell Lysate (`DATASET_2` / `W3: h1_het1_nc_rep1`)

**Project:** Exhaustive structural heterogeneity survey, high-resolution refinement, de novo identification, and atomic modeling of clarified whole-cell extract from *Haloferax volcanii* DS2 (OD₆₀₀ ≈ 0.75, high-salt lysis buffer with 1 M KCl, 10 mM MgCl₂, no biochemical purification).  
**Collection:** Titan Krios G3i (300 kV, Cs = 2.7 mm, BioQuantum 20 eV, Gatan K3), 1.06 Å/px (`5760 × 4092`), 50 frames, 50.51 e⁻/Å², EPU AFIS (4 shots/hole), 9,120 movies.  
**Upstream read-only workspace:** `W1 (initial_processing)`: `J1` (import_movies), `J2` (patch_motion_correction_multi), `J3` (patch_ctf_estimation_multi).  
**Working workspace:** `W3 (h1_het1_nc_rep1)` | **Pod work dir:** `/mnt/diffuse-shared/agentic_EM/EXPT_HET1/runs/het1_nc_rep1` | **Compute:** 2 × NVIDIA H200 (141 GB), 24 CPU cores, 240 GiB RAM.

---

## Entry 1 — Workspace Setup & Upstream Dataset Audit (`J1`–`J3`)

### What was run
- Created CryoSPARC workspace `h1_het1_nc_rep1` (`W3`) in `DATASET_2`.
- Set up pod directories (`data/`, `scripts/`, `plots/`, `deliverables/`, `sequences/`, `scratch/`) and synced offline reference sequences (`Hfx_volcanii_DS2_proteome_UP000008243.fasta`, 3,922 proteins; `Hfx_volcanii_DS2_rna_from_genomic.fna`, 61 RNAs) to `$WORK_DIR/sequences/`.
- Exported `J3` exposures metadata (`data/J3_exposures.cs`, 9,120 items) and ran quantitative exposure audit (`scripts/audit_exposures.py`) + visual micrograph & non-DW 2D Welch FFT audit (`scripts/audit_visuals.py`).

### What was seen
- **Zero upstream failures:** `J1` = 9,120 movies, `J2` = 9,120 motion-corrected micrographs, `J3` = 9,120 CTF-estimated exposures (all 1.06 Å/px, 300 kV, Cs 2.7 mm, 50.51 e⁻/Å²).
- **AFIS Optics Groups:** `exp_group_id` was still `{0}` on all 9,120 exposures, but `mscope_params/beam_shift` is populated for 100% of exposures and cleanly clusters into **36 crisp AFIS beam-shift clusters** (3×3 foil-hole grid × 4 shots/hole, intra-cluster std 0.0010–0.0035; 9,119 exposures) plus **1 singleton outlier** (`idx=1720`, distance ~0.032 from center cluster).
- **Exposure quality distributions (`N = 9,120`):**
  - Mean defocus: median **1.322 µm** (IQR 0.799–1.862 µm, 5–95% = 0.346–2.463 µm, range 0.103–3.552 µm).
  - CTF fit resolution: median **3.150 Å** (IQR 3.029–3.272 Å, 95% = 3.589 Å); bimodal failure tail with 262 frames > 5 Å (234 > 10 Å), strongly enriched in `DF < 0.20 µm`, `ice_thickness_rel < 1.010`, and `total_motion < 4.5 px`.
  - Astigmatism: real baseline objective astigmatism median **480 Å** (IQR 387–575 Å, 95% = 700 Å; 107 frames > 1000 Å).
  - Relative ice thickness: tight main peak median **1.026** (IQR 1.023–1.029); low tail `< 1.010` corresponds to dry/empty frames; high tail `>= 1.123` (5 frames) corresponds to strong crystalline ice rings (3.64–3.69 Å) / Bragg spots.
  - Total rigid motion: median **10.60 px** (IQR 8.17–14.19 px, 99% = 27.61 px, max 98.58 px from foil-hole edge `#4964`).
- **2D Power Spectra (non-DW, 200 random + top-5 high-ice):**
  - Crystalline ice rings extremely rare (0/200 random > 1.10× radial peak; 4/9,120 globally with `ice_rel >= 1.139` show strong 3.66 Å / 2.25 Å ice rings).
  - No visible 2.13 Å graphene lattice Bragg spots in non-DW 512×512 tiles (note Nyquist = 2.12 Å along axes).
- **Visual micrograph inspection (`plots/J3_micrograph_crops.jpg`):**
  - Clean, well-dispersed whole-cell extract with high SNR and low crowding across 0.6–2.9 µm defocus (`#8238`, `#4435`, `#977`, `#2101`, `#8777`).
  - Clear **multi-scale macromolecular population**: abundant ~220–280 Å globular/bipartite complexes (archaeal ribosomes, ~5–8 per 108×108 nm box), numerous ~100–180 Å medium complexes (rings/barrels/globules) and ~80–100 Å smaller particles between ribosomes.
  - Near-focus (`0.30 µm`, `#3345`) still shows crisp Thon rings to 3.0 Å and visible particles; `< 0.20 µm` (`#4122`) and `ice_rel < 1.010` / `ctf > 5 Å` (`#2330`, `#5810`) are empty/damaged; `#4964` (`Mot=98.6 px`, `BG=807`) is a foil-hole edge.

### Decisions & Next Steps
- Approved data-driven curation thresholds: `ctf_fit <= 4.5 Å`, `DF ∈ [0.30, 3.00] µm`, `astigmatism <= 1000 Å`, `ice_rel ∈ [1.010, 1.080]`, `total_motion <= 30.0 px`, `bg_mean >= 1050`, `patch_df_spread <= 0.25 µm`, and drop the 1 AFIS singleton (`idx=1720`). Check `total_motion < 4.5 px` visually before deciding whether to cut or retain them (graphene could legitimately yield low motion).
- Assign exact **36 AFIS exposure groups (`0..35`)** in a CryoSPARC External Job preserving all 9 `J3.exposures` slot groups (including `movie_blob` & motion trajectories for future RBMC).
- Create a **1,000-micrograph stratified pilot subset** and denoise 24 representative micrographs (`micrograph_denoiser`) to visually survey the full lysate size spectrum before launching multi-scale particle discovery (Large 210–340 Å, Medium 115–210 Å, Small 70–125 Å, plus crYOLO general model).

---

## Entry 2 — Micrograph Curation (`J4`), 36-AFIS Optics Grouping, Pilot Subset (`J5`), & Denoised Visual Survey (`J8`)

### What was run
- Visual check of low-motion micrographs (`total_motion < 4.5 px`, passing other filters; `n = 65`) in `plots/low_motion_check.jpg`.
- Created External Job **`J4`** (`Curated exposures (36 AFIS groups)`) in `W3`: **8,518 / 9,120 (93.40%)** curated exposures with exact `uint32` `exp_group_id` `0..35` on both `mscope_params/exp_group_id` and `ctf/exp_group_id` and all 13 CryoSPARC slots verified intact (incl. `movie_blob`, `rigid_motion`, `spline_motion`).
- Created External Job **`J5`** (`Pilot 1000 stratified exposures`) in `W3`: **1,000** curated exposures stratified uniformly across 10 defocus bins (`0.40–2.90 µm`, 100/bin, seed 42, all 36 AFIS groups represented); exported micrograph list to `data/pilot1000_micrographs.txt`.
- Created External Job **`J6`** (24 diverse curated exposures, `DF = 0.50–2.60 µm`) and ran CryoSPARC pretrained **`J8`** (`denoise_train`, `use_pretrained=true`, FCN_v5, 31 s). Rendered `plots/denoised_lysate_survey.jpg`. *(Note: `J7` was an aborted `topaz_denoise` test missing offline weights, marked `UNUSED`.)*

### What was seen
- **Low-motion frames (`< 4.5 px`):** All 4 checked frames (`#7795`, `#8981`, `#255`, `#3939`) show pristine vitreous ice with crisp ribosomes and ~16 nm hollow spoked rings (`#3939`) — **kept all 65** (no lower motion cutoff).
- **Denoised lysate survey (`plots/denoised_lysate_survey.jpg`):**
  - Rich, non-crowded multi-scale macromolecular population:
    1. **Abundant ~22–28 nm globular/bilobed complexes** (~80–150/micrograph; ~0.7–1.2M dataset-wide — ribosome scale).
    2. **Closely apposed ~45–50 nm paired large complexes** (`DF=2.23 µm` zoom, `1.41 µm`, `2.51 µm`) — worth testing with a large box for possible 100S dimers/polysomes.
    3. **Crisp ~12–18 nm hollow rings and side-view barrels** (`DF=1.78 µm`, `2.51 µm`, `#3939`) — chaperonin/thermosome, proteasome, glutamine synthetase, polymerase scale.
    4. **Abundant ~7–12 nm smaller globular complexes** scattered cleanly between larger particles.
    5. **Occasional ~10–12 × 25–35 nm elongated/rod-like objects** (`DF=1.41 µm`, `2.23 µm`).
    6. **Dense jet-black ~20–60 nm ice contamination blobs** in several micrographs (`DF=0.59 µm`, `2.23 µm`) — require strict upper local-power thresholding and 2D/junk cleanup during picking.

### Decisions & Next Steps
- Launch **Phase 1: Multi-Scale Pilot Particle Discovery** on `J5` (1,000 stratified curated micrographs) via `task-specialist-02`:
  - **Track XL (320–500 Å)**: check paired/dimeric/mega-complexes (box 576 px → cropped 144 px).
  - **Track L (210–340 Å)**: capture 70S/50S ribosomes & large complexes (box 416 px → cropped 128 px).
  - **Track M (110–210 Å, incl. rings/elliptical)**: capture medium rings/barrels/30S/polymerases (box 256 px → cropped 128 px), producing both raw and L-excluded (`>120 Å` from high-confidence Track L centers) stacks.
  - **Track S (65–125 Å, incl. rings/elliptical)**: capture smaller oligomers (box 192 px → cropped 96 px), L-excluded (`>140 Å` from Track L centers) so ribosome edges don't dominate 2D classes.
  - **Track C (crYOLO pretrained general model on GPU 1)**: unbiased ML particle detection + diameter spectrum across `J5`, converted into CryoSPARC stacks (non-overlapping/complementary to circular blob picking).

---

## Entry 3 — Phase 1A Multi-Scale Lysate Picking & Extraction on 1,000-Micrograph Pilot (`J5`)

### What was run (`task-specialist-02`)
Executed multi-scale CryoSPARC blob picking + **crYOLO** general model (`gmodel_phosnet_202005_N63_c17.h5`, GPU 1, `SZ=1024` & `SZ=1600`) on `J5.exposures` (1,000 stratified curated micrographs), calibrated defocus-normalized relative local power (`pwr_rel = power / mic_median_power`) + cross-track ice exclusion halo (4,245 contamination peaks across 823 mics), and extracted 7 verified stacks (all preserving 36 AFIS `exp_group_id`s):
- **`J30`** (`Track XL`, 330–500 Å, from `J12`→`J29`): **46,354** ptcls, `576→144 px` (`4.240 Å/px`, box 610.6 Å)
- **`J19`** (`Track L`, 210–340 Å, from `J10`→`J20`): **113,713** ptcls, `416→128 px` (`3.445 Å/px`, box 441.0 Å)
- **`J34`** (`Track M-all`, 110–210 Å, `J31` circ+ellip + unique `J13` hollow rings → `J33`): **264,824** ptcls, `256→128 px` (`2.120 Å/px`, box 271.4 Å)
- **`J37`** (`Track M-nonL`, External subset of `J34`, `>125 Å` from Track L): **142,260** ptcls (**89,352** circ+ellip + **52,908** unique hollow rings tagged `template_idx=99`), `256→128 px` (`2.120 Å/px`)
- **`J36`** (`Track S-nonL`, 65–125 Å, `J32`→`J35`, `>145 Å` from Track L): **193,497** ptcls, `192→96 px` (`2.120 Å/px`, box 203.5 Å)
- **`J28`** (`Track C-large-extra`, crYOLO-1024 `≥200 Å` & `>106 Å` beyond Track L, `J25`): **11,541** ptcls, `416→128 px` (`3.445 Å/px`)
- **`J27`** (`Track C-med`, crYOLO-1600+1024 `<200 Å` & `>125 Å` from Track L, `J26`): **115,122** ptcls, `256→128 px` (`2.120 Å/px`)
*(Marked `J14` UNUSED after catching CryoSPARC v5.1.2 `blob_picker_gpu` `use_ring=true` 1,000× ring template scaling bug; kept `J13` `tidx=0` as dedicated hollow-ring detector merged into `J33`/`J34`/`J37`.)*

### What was seen
- **100% ice-blob exclusion verified** visually across low-DF (`0.69 µm`) and high-DF (`2.78 µm`) frames (`plots/pilot1000_picks_overlay.jpg`, `plots/pilot1000_pick_stats.jpg`); picks/micrograph flat across all 10 defocus bins for blob tracks.
- **Unbiased crYOLO diameter spectrum (`plots/pilot1000_cryolo_diameters.jpg`)** revealed **four distinct macromolecular diameter peaks**: **~268 Å**, **~222 Å**, **~188 Å**, and **~162 Å**!
- `J13` hollow-ring detector recovered **52,908** extracted medium hollow-ring candidates (`91.7%` unique vs solid blobs `J31`).

### Decisions & Next Steps
- Launch **Phase 1B: Multi-Scale 2D Classification** via `task-specialist-03` across `J19` (L), `J37` (M-nonL), `J27` (C-med), `J36` (S-nonL), `J30` (XL), and `J28` (C-large-extra) using both H200 GPUs in parallel (2 jobs queued simultaneously on `h1_nc`), to build the complete species inventory before scaling picking to all 8,518 curated micrographs (`J4`).

---

## Entry 4 — Phase 1B Comprehensive Multi-Scale 2D Discovery (`J40`–`J45`, 1,000 Pilot Micrographs)

### What was run (`task-specialist-03`)
Ran `class_2D_new` (`force_max=false`, `num_full_iter=2`, `num_full_iter_batch=30`) on all 6 pilot stacks:
- **`J40`** (`J19` Track L, 113.7k, K=100, 3.445 Å/px): **86,443 (76.0%)** real macromolecular signal!
- **`J41`** (`J37` Track M-nonL, 142.0k, K=150, 2.120 Å/px): **40,928 (28.8%)** clear real + **23,113 (16.3%)** ambiguous; identified & quantified `ring99` empty-ice CTF-noise artifact (31.6k ptcls, `p=0.45–0.63`).
- **`J42`** (`J27` Track C-med, 115.1k, K=120, 2.120 Å/px): **56,336 (48.9%)** clear real + **29,535 (25.7%)** ambiguous — cleanest medium-scale discovery stack!
- **`J43`** (`J36` Track S-nonL, 193.0k, K=120, 2.120 Å/px): **54,161 (28.1%)** clear real + **19,184 (9.9%)** ambiguous; verified 83 `p<0.56` classes (119.7k) are empty-ice CTF-noise bullseyes.
- **`J44`** (`J30` Track XL, 46.4k, K=60, 4.240 Å/px): **36,898 (79.6%)** real (70S/50S + 6,060 ribosome pairs `c002`/`c057`).
- **`J45`** (`J28` Track C-large-extra, 11.5k, K=40, 3.445 Å/px): **6,131 (53.1%)** real — rescued 1,506 closed/open C8 rings (`c008`/`c006`), 539 free 30S (`c018`), and crisp double-band barrels (`c015`, `c029`) missed by Track L!

### What was seen (All 590 classes + 5 single-particle verification strips inspected)
Uncovered **10 distinct macromolecular populations / candidate species** in the clarified *Hfx. volcanii* DS2 lysate:
1. **70S Ribosome** (~230–260 Å, C1): crisp bipartite 50S+30S (`J40` 10.7–12.2 Å; ~16.3k unmistakable side views + mixed end-on views).
2. **Free 50S Ribosomal Subunit** (~180–210 Å, C1): very abundant (`J40` 70S+50S combined = **71,262** in 1k mics → **~607k** across 8,518 mics).
3. **Free 30S Ribosomal Subunit** (~180–200 × 110 Å, C1): textbook head/neck/body/platform (`J40 c044` 956 + `J45 c018` 539 = **1,495** unique → **~12.7k+** prior to 30S template picking).
4. **C8 Hollow Ring — Putative Archaeal Thermosome / Chaperonin** (`D_out = 162–172 Å`, pure C8, closed `J45 c008` & open flower `J45 c006` + `J42 c116` 8.2 Å, `J41 c027`, `J40 c011/c090`): **3,752 unique** top/tilted views in 1k mics → **~32k** top views across 8,518 mics!
5. **Giant C9/C10 Beaded Hollow Ring — MAJOR SURPRISE!** (`D_out = 200–224 Å`, ~100 Å hollow pore, individual particles show 9–10 crisp ~35–40 Å beads; `J41 c136` 2,343 ptcls + `J43 c015` 3,470 rim picks): **85% rescued SOLELY by `J13` hollow-ring picker** (`~20k+` extrapolated, far more with dedicated templates!). Distinct from C8 thermosome!
6. **Barrel / 2-Band / 4-Layer Side Views & Medium Complexes** (~115–175 × 100–150 Å: `J42 c106/c085/c101/c095/c090`, `J45 c015/c029`, `J41 c148/c029/c030`, `J40 c013/c050`): textbook 4-stripe barrels (putative 20S proteasome & thermosome/giant-ring side views).
7. **Small-to-Medium Oligomers & Compact Enzymes** (~65–120 Å: `J43 c089` 8.4 Å, `c008` 8.8 Å, `c047` 9.7 Å, `c103` 10.8 Å; `J41 c007` 11.2 Å; plus ~50k clean medium ptcls in `J42`/`J41`).
8. **Hollow Tubular Filaments / Double-Rail Rods** (~45–65 Å wide × >270 Å long: `J41 c038/c014/c130/c034/c062/c082`, `J40 c065/c059` = **8,431 unique segments** → ~72k dataset-wide).
9. **High-Contrast 75–125 Å Hollow Shells / Nanocages** (`J41 c147/c106/c015/c009`, `J43 c058/c117/c093`, `J42 c054`, `J40 c067/c063/c080/c049`, `J45 c028/c001` = **15,182 unique** → ~129k dataset-wide): individual particles (`J41 c147`, `J43 c117`, `J42 c054`) show clear ~85–115 Å hollow shell morphology (strong candidate DpsA/Ferritin/TET nanocage, mixed with some featureless high-`sp` disks to separate).
10. **Ribosome Pairs / Putative Minor 100S Disomes** (`J44 c002` + `c057` = 6,060 pairs): mostly randomly oriented neighbors, testing Round-2 2D for any minor rigidly ordered 100S dimer subpopulation.

### Decisions & Next Steps
- Direct `task-specialist-03` to execute **Phase 1C: Pilot Round-2 Cleanup (`cryoFILTER` + High-K 2D) & Initial 3D Ab-Initio** across 5 clean pools (`Pool 1` Ribosomes + Disome check, `Pool 2` C8 + C9/C10 Giant Rings + Barrels re-extracted at `320→160 px`, `Pool 3M/3S` noise-stripped medium/small oligomers tested with `cryoFILTER`, `Pool 4` Hollow Shells/Nanocages at high res `1.48 Å/px` + 3.7 Å ice-diffraction test, `Pool 5` Hollow Tubular Filaments + averaged 2D FFT helical layer-line check).
- Once Phase 1C produces verified clean species templates and initial 3D references for every genuine macromolecular complex, launch full-dataset (`J4`, 8,518 micrographs) multi-species picking & extraction!

---

## Entry 5 — Phase 1C Pilot Round-2 Deep Cleanup, `cryoFILTER` Calibration & Initial 3D Ab-Initio (`J64`–`J91`)

### What was run (`task-specialist-03`)
Executed Round-2 2D cleanup, `cryoFILTER` calibration, and C1 3D Ab-Initio across all 5 pilot pools from `J5` (1,000 mics):
- **Pool 1 (Ribosomes & Disomes):** `J65` → **`J64`** (`homo_abinit`, K=5, C1, 45.0k ptcls); `J66` → **`J70`** (`class_2D_new`, K=40, 6.1k pairs).
- **Pool 2 (Rings & Barrels):** `J67` → `J71` (re-extracted `320→160 px`, 2.12 Å/px) → **`J76`** (`class_2D_new`, K=80, 18.8k) → `J90` → **`J91`** (`homo_abinit`, K=4, C1, 11.0k).
- **Pool 3M & 3S (Clean Non-Ribo Med/Small):** `J74` → **`J79`** (`class_2D_new`, K=120, 102.4k); `J75` → **`J80`** (`class_2D_new`, K=100, 56.5k).
- **Pool 4 (Candidate Nanocages/Spheres):** `J68` → `J72` (`224→160 px`, **1.484 Å/px**, Nyq 2.97 Å) → **`J77`** (`class_2D_new`, K=50, 15.1k) + averaged radial 2D power spectrum check.
- **Pool 5 (Hollow Tubular Filaments):** `J69` → `J73` (`320→160 px`, 2.12 Å/px) → **`J78`** (`class_2D_new`, K=40, 8.3k) + aligned 2D FFT layer-line check.
- **`cryoFILTER` calibration** (`--inference-profile fast` on 30 stratified `J5` micrographs): **AUROC = 0.9177** for carbon/ice edges & `J40 c063`-type dense contamination (rejects 84.7–88.7% of carbon edges & 66.7% of `c063` while retaining 94.4–100% of all genuine protein classes).

### What was seen (All 7 contact sheets & proof figures visually verified)
1. **Confirmed 3D Ab-Initio Complexes (C1, from just 1,000 mics!):**
   - **70S Ribosome (`J64 Class 1`, 15,523 ptcls, `217×224×255 Å`)**: textbook 50S+30S bipartite architecture.
   - **Free 50S Subunit (`J64 Class 3` 14,857 + `Class 2` 12,917, `175×205×215 Å`)**: two distinct 50S populations (`c3` shows an extra lobe worth investigating on full dataset!).
   - **Free 30S Subunit (`J64 Class 0`, 1,104 ptcls, `172×203×217 Å`)**: clean head/neck/beak/platform/body.
   - **Archaeal Thermosome / Chaperonin (`J91 Class 0`, 4,731 ptcls, C1, `119×156×162 Å`)**: textbook double-octameric C8 ring with crisp equatorial cleft & hollow chamber (`J76 c067` 8.3 Å, 75.1% C8 power; `J76 c075` tilted C8; `J76 c002/c043/c014...` sides).
2. **Confirmed Additional Non-Ribosomal Species (awaiting 8.5× full-dataset stats for 3D):**
   - **Archaeal 20S Proteasome (`135–148 × 105–120 Å`, 4-stacked-ring barrel)**: textbook 4-band side views (`J76 c074/c036/c051/c063/c024`, `J79 c036/c022/c106/c085...`) + ~115–125 Å hollow ring top view (`J79 c024`, `p=0.97`, 1,052 ptcls).
   - **Rich Medium & Small Archaeal Enzymes (`65–130 Å`)**: `J80` yielded **99/100 non-noise classes** (26 `<10 Å`, crisp C3 trimers `c053/c098/c013`, dimers, mini-rings `8.2–9.9 Å`); `J79` yielded 36 `<15 Å` medium oligomer classes (`C4/C5/C7`).
3. **Major Scientific Self-Correction & Ruled-Out Artifacts:**
   - **Giant "C9/C10 ring" (`J41 c136`) disproved:** Recentering in 339 Å box (`J76`) proved `80/100` top particles snapped to `J76 c067` and `14/14` measured top particles are **pure C8 Thermosomes** (`60–91%` C8 power at true `r_pk = 64–68 Å`; `diag_c8_vs_c910_proof.jpg`). Caused by eccentric off-center picking of high-defocus C8 rings by `template_idx==99`. (Will still check minor C9 polymorphism once we have 40–60k thermosome particles in C1.)
   - **100S Disomes (`J70`) ruled out:** All 38 pair classes remain blurry 29–80 Å random-neighbor contacts.
   - **Pool 4 Spheres (`J77` @ 1.484 Å/px) ruled out as protein nanocages:** Continuous 55–165 Å featureless amorphous droplets (likely *Hfx. volcanii* stationary-phase PHA/polyphosphate granules), zero secondary structure, zero 3.67 Å ice peak (`ratio=1.02–1.05`), `66.7%` of `c063` flagged by `cryoFILTER`.
   - **Pool 5 Hollow Tubes (`J78 c019`, 258 segs/1k mics) deprioritized:** Smooth ~59 Å double-walled hollow tubes with strong equatorial FFT streak and no discrete helical layer lines (likely smooth lipid bilayer nanotubes/polymer, low abundance).

### Decisions & Next Steps
- Transition to **Phase 2: Full 8,518-Micrograph (`J4`) Multi-Species Picking & Extraction** (`task-specialist-02`):
  - **Phase 2A (Immediate priority):** Run `cryoFILTER` (`--inference-profile fast`) across all 8,518 curated micrographs (`J4`, split across GPUs 0 & 1), then run isotropic multi-species `template_picker_multi` + `cryoFILTER`/`pwr_rel`/ice-halo cleaning + extraction for **Track 1A (70S+50S)**, **Track 1B (Free 30S)**, **Track 2A (Thermosome C8 top+tilted+side from `J91 c0` + `J76 c067/c075`)**, and **Track 2B (20S Proteasome 4-band side + `J79 c024` top)**.
  - **Phase 2B (Immediately following 2A):** Train & validate **Topaz** on verified `J79` (medium) and `J80` (small) non-ribosomal enzymes (fixing `crYOLO-1600`'s low-defocus drop-off!) and scale full-dataset non-ribosomal Medium & Small enzyme discovery across all 8,518 micrographs!

---

## Entry 6 — Phase 2A Full-Dataset (`J4`, 8,518 Mics) `cryoFILTER` Masking & Isotropic Tier-1 Picking (`J106`–`J169`)

### What was run (`task-specialist-02`)
1. **Full-Dataset `cryoFILTER` (`J4`, 8,518 / 8,518 mics):** Ran `cryofilter infer --inference-profile fast --batch-forward-size 32` across 16 parallel workers (8/GPU, 1h 44m total). Mean raw flagged area `1.13%` (median `0.43%`, p99 `10.46%`); 100 Å-dilated buffer mean `3.08%`. Saved bit-packed fast-lookup archive `$WORK_DIR/data/cryofilter_J4_masks_4A.npz` (12.2 MB; cross-validated 99.0–99.8% protein retention, 73.5% carbon/ice rejection).
2. **Isotropic Templates (`J106`–`J111`, visually verified in `plots/phase2a_all_templates.jpg`):**
   - `J106` (20× 70S) + `J108` (20× 50S) from `J64 c1/c3`
   - `J109` (25× Free 30S) from `J64 c0`
   - `J110` (25× Thermosome C8: 8 TOP, 11 TILTED, 6 SIDE) from `J91 c0`
   - `J111` (12× 20S Proteasome: 8× `J76` 4-band sides + `J79 c024` 115 Å top ring + 3 tilted barrels, Fourier-resampled to matched `2.65 Å/px`)
3. **Full-Dataset Template Picking (`J107`/`J112`/`J113`/`J114`), Per-Mic Robust `(ncc_z, pwr_z)` + `cryoFILTER` + Ice-Halo Filtering (`J142`/`J145`/`J168`/`J164`), & Extraction (`J146`/`J147`/`J169`/`J166`) — all 36 AFIS groups verified intact:**
   - **`J146` (`Track 1A: 70S+50S`):** **799,395** ptcls (`416→128 px`, `3.445 Å/px`; 97.5% 70S & 98.6% 50S recall). Saved 842,171 hc1A centers + 41,423 ice-peak centers to `data/full_J4_track1A_refs.npz`.
   - **`J147` (`Track 1B: Free 30S`, `>130 Å` from hc1A):** **203,554** ptcls (`320→128 px`, `2.650 Å/px`).
   - **`J169` (`Track 2A: Thermosome C8`, `>125 Å` from hc1A):** **280,515** ptcls (`320→160 px`, `2.120 Å/px`; **51.7% TOP / 25.8% TILTED / 22.5% SIDE** = 48.3% tilt+side, 98.0% C8 recall!).
   - **`J166` (`Track 2B: 20S Proteasome & Barrels`, `>125 Å` from hc1A):** **347,496** ptcls (`256→128 px`, `2.120 Å/px`; **55.9% 4-band sides / 44.1% top+barrels**).

### What was seen (`plots/full_J4_phase2A_diagnostics.jpg`)
- Per-micrograph robust `(ncc_z, pwr_z)` scoring completely eliminated high-defocus bias across `0.4–2.9 µm` for all medium/small templates.
- `cryoFILTER` + ice-halo filtering achieved 100% visual exclusion of dendritic ice, carbon edges, and jet-black contamination blobs while sharply centering ribosomes, free 30S, thermosome rings/sides, and 20S barrels.

### Decisions & Next Steps
- Launch TWO species-sorting & refinement specialists in parallel via CryoSPARC's `h1_nc` scheduler (2× H200, zero GPU collision):
  - **`task-specialist-04` (Ribosome 70S/50S/30S Specialist):** Full-dataset 2D cleanup + multi-class 3D Hetero/Ab-Initio separation of **70S**, **Free 50S**, and **Free 30S** from **`J146`** (799k) & **`J147`** (203.6k), plus flagging any unexpected co-picked ~180–240 Å non-ribosomal complexes.
  - **`task-specialist-05` (Thermosome & 20S Proteasome Specialist):** Full-dataset 2D cleanup + C1 3D Ab-Initio & Hetero Refinement of **Archaeal Thermosome** from **`J169`** (280.5k) and **20S Proteasome** (plus any unexpected co-picked medium complexes!) from **`J166`** (347.5k).
- Next, immediately launch **Phase 2B** (`task-specialist-02`: Topaz full-dataset Medium & Small non-ribosomal enzyme discovery across all 8,518 mics) as soon as initial 2D GPU slots open!

---

## Entry 7 — Ribosome Stage 1 Complete (`J175`–`J257`): 700,164 Pure 70S, Free 50S & Free 30S Particles + Bonus Non-Ribosomal Recoveries

### What was run (`task-specialist-04`)
- **Track 1A (`J146`, 799,395 ptcls):** `J175` R1 2D (K=100) → `J196` (665,723 clean ribos) → `J199` `hetero_refine` (K=7 C1) → caught opposite enantiomorph hands between `J199 c2` & `c3` via ChimeraX `fitmap` (`CC=0.064` → Z-flipped `CC=0.878`) → R2 purity `hetero_refine`:
  - **`J232`** (70S R2 K=4 with 50S decoy): **229,110 (99.97% pure) 70S Ribosomes** (`c0`: 71,322 [31.1%], `c2`: 157,788 [68.9%]; only 23 to 50S decoy!).
  - **`J233`** (Free 50S R2 K=4 unified single hand with 70S decoy): **415,148 (99.25% pure) unified-hand Free 50S Subunits** (`c0`: 147,881, `c1`: 130,010, `c2`: 137,257; purged 3,141 [0.75%] residual partial-70S to `c3`).
- **Track 1B (`J147`, 203,554 ptcls) + `J146` 30S merge:** `J176` R1 2D → `J184` (117.4k) → `J186` R2 2D → `J208` (74,604) → `J210` Ab-Initio (K=3 C1, `c0` 32.8k clean Free 30S). Deduplicated `J199 c4` (`>=100 Å` from `J208`) → `J230`/`J231` (12,066 unique re-extracted at `2.65 Å/px`) → **`J257`** `hetero_refine` (K=4 C1): **55,906 pure Free 30S Subunits** (`c0`: 27,202 @ 8.48 Å, `c1`: 28,704 @ 8.44 Å; 85.0% of `J231` landed in pure 30S!).
- **Bonus non-ribosomal recoveries saved cleanly:**
  - Candidate "Porous Honeycomb" classes: **`J197`** (63,548 from `J175`) + **`J209`** (28,084 from `J186`).
  - Extra C8 Thermosomes & fluted barrels: **`J198`** (14,440 from `J175`) + **`J185`** (14,079 from `J176`).

### What was seen (Visually verified across `ribo_J146_r1_2d.jpg`, `ribo_J232_70S_r2_hetero3d.jpg`, `ribo_J233_50S_r2_hetero3d.jpg`, `ribo_J147_r1_2d_zoom.jpg`, `ribo_J186_r2_2d.jpg`, `ribo_J257_30S_diag.jpg`)
- **All three ribosome populations have 100% viewing coverage (`norm_ent = 0.981–0.986`) and already show rich structural heterogeneity at binned resolution:**
  - **70S (229.1k):** Nyquist-limited 7.06 Å; `c0` vs `c2` shows classic **30S intersubunit ratcheting** (`CC_50S=0.932` vs `CC_30S=0.769`) + intersubunit tRNA/factor cavity differences!
  - **Free 50S (415.1k):** Nyquist-limited 7.06 Å; massive **~25–30 Å L1-stalk Open (`68.7%`) ↔ Closed (`31.3%`) swing** + extended P-stalk!
  - **Free 30S (55.9k):** 8.44–8.48 Å; **ordered full head (`c0`, 48.7%) vs flexible/swiveled/maturing head (`c1`, 51.3%, `CC=0.783`)**.
- **Bonus candidate complexes in `J176`:** `c15` (6.9k, 13.6 Å) shows a crisp asymmetric hexagonal-pored single particle (~35–45 Å pore spacing), and `c10` (4.4k) / `c45` (3.0k) show fluted barrels.

### Decisions & Next Steps
- Advance `task-specialist-04` immediately to **Ribosome Stage 2A**: unbinned (`1.06 Å/px`) re-extraction from `J4.exposures` (`416 px` for 70S & Free 50S; `320 px` for Free 30S), consensus NU-Refinement, **absolute handedness verification (α-helix chirality + Ewald sphere curvature test!)**, 36-AFIS Global/Local CTF refinement, and **Reference-Based Motion Correction (RBMC)** for all three species! (Followed immediately by Stage 2B deep cryoDRGN + focused 3D classification of functional/factor/hibernation/assembly states.)
- Assign idle `task-specialist-03` a fast CPU-only single-particle micrograph-crop verification of `J197` / `J209` / `J176 c15` (porous honeycombs) and `J176 c10/c45` (fluted barrels) to prove whether they are genuine macromolecular assemblies vs CTF-noise artifacts before investing GPU time.

---

## Entry 8 — CPU Forensic Single-Particle Verification of `J197`, `J209`, & `J176` (`task-specialist-03`)

### What was run
Zero-GPU single-particle micrograph-crop + spatial-clustering + raw-PS + posterior/ESS/SP audit (`data/j197_j209_j176_forensics.json`, `plots/diag_j197_j209_honeycomb_verify.jpg`).

### What was seen
1. **Candidate "Porous Honeycombs" (`J197` + `J209` + `J176 c15`) are NOT a novel honeycomb nanocage or S-layer:**
   - Zero spatial sheet clustering (`NN_med = 1,586–2,097 Å`), zero raw-PS diffraction peak (`ratio = 1.05–1.17`).
   - **Major low-defocus ribosome rescue discovery:** `J209` (28,084 ptcls) and 11 high-SP `J197` classes (`c03, c17, c18, c22, c23, c30, c38, c59, c90, c92, c99` = 55,581 ptcls) are **~83,665 genuine LOW-DEFOCUS (`0.4–1.2 µm`, median `6.9–11.4k Å`) 50S/70S/30S ribosomes** that misaligned on ~25 Å RNA-helix ripples in 2D due to weaker low-frequency contrast!
   - Meanwhile, `J197 c02/c08/c58` (2,798) and `J176 c31/c57/c18` (fake `10.7–11.8 Å`) are **100% empty-ice Einstein-from-noise**, cleanly flagged by `Post < 0.46`, `ESS >= 3.6`, `SP <= 12`.
2. **Fluted Barrels (`J185`):**
   - `J176 c10` (4,376 ptcls): real ~155×130 Å barrel side views (Thermosome/20S) → hand off to `task-specialist-05`.
   - `J176 c45` (2,991 ptcls): crisp ~150×60 Å closed-end double-walled capsules/bilayer discs (full defocus range, `r35r = 1.24`).

### Decisions & Next Steps
- Do NOT chase `J197`/`J209` as a honeycomb nanocage; instead plan to rescue the **83.7k golden low-defocus (`0.4–1.2 µm`) ribosomes** via CTF-aware 3D Heterogeneous Refinement into our 70S/50S/30S stacks!
- Waiting for `task-specialist-05` (Thermosome & 20S Proteasome Stage 1) and `task-specialist-04` (Ribosome Stage 2A unbinned polishing).

---

## Entry 9 — Non-Ribosomal Rings & Barrels Stage 1 Complete (`J177`–`J277`, `task-specialist-05`)

### What was run
Full-dataset R1/R2 2D classification, centered `C3–C10` & unwrapped polar `(r, θ)` symmetry audits, raw-particle LPF forensic verification, C1 Ab-Initio, C1 Hetero3D, and binned C1 NU-Refinement on **`J169`** (280.5k Thermosome) and **`J166`** (347.5k 20S Proteasome & Barrels).

### What was seen (Visually verified across `ring_thermosome_3d_summary.jpg`, `ring_J263_therm_top_sub2d.jpg`, `ring_J263_c8_vs_c9_polar.jpg`, `ring_20S_3d_summary.jpg`, `ring_J205_forensic_particles.jpg`, `ring_J177_forensic_particles.jpg`)
1. **Archaeal Thermosome (`J267 c1` → `J277`, 29,337–29,425 pure C1 particles) — HIGH-RES CAPABLE, SEVERELY TOP-VIEW BIASED:**
   - **Strictly C8/D8 double-octameric barrel** (Upper `C8 SNR=107.0`, Lower `C8 SNR=43.7`, `D-CC=0.857`, `mass_ratio=0.996`); unwrapped polar audit (`J263`) proved **zero genuine C9 nonamers** (apparent C7/C9 harmonics were 20–30° tilted C8 foreshortening).
   - **Multiple conformational states already visible in `J263` top views:** flared-flower open C8 (`c24/c21`), canonical hollow open C8 (`c10` 7.2 Å, `c20`, `c11`), and compact closed-collar C8 (`c29` 151 Å, `c14`).
   - **High-resolution signal proven:** binned C1 NU-Refine (`J277`, `2.12 Å/px`) hits **Nyquist (`4.24–4.32 Å`) in-plane XY**, `GSFSC(0.143) = 5.68 Å`, but suffers severe preferred top-view orientation (`Top 67.5%`, `Tilt 18.3%`, `Side 14.2%`, `Equatorial 75–90° = 7.6%`, CryoSPARC native 3072 cFSC `4.32–17.12 Å`, **`cFAR = 0.02`**).
2. **Archaeal 20S Proteasome (`J166` → `J178` → `J205` → `J245`/`J259`) — CRITICAL FORENSIC CATCH (>98% EINSTEIN-FROM-NOISE):**
   - Five independent proofs confirmed `J166` 2D template picking generated >98% Einstein-from-noise 4-band artifacts: (i) zero real 20S barrels even in top-32 (`0.02%`) raw LPF particles (`med_cc=39–49` vs `68–241` for Thermosome); (ii) strong defocus-resolution correlation `r(df,res)=+0.65`; (iii) asymmetric 3-band `87×51 Å` geometry; (iv) zero C7 top views; (v) complete 3D collapse to flat slabs in both C1 Ab-Initio (`J245`) and `C_inf`-seeded C1 Hetero (`J259`).
   - **Drop `J166`/`J205`/`J244` completely!** To search for true 20S Proteasome and ALL other non-ribosomal medium/small complexes without template-picking bias, rely on **unbiased ML/blob pickers (Topaz / crYOLO)**!
3. **Verified Real Co-Picked Secondary Species:**
   - **`J269`** (`J177 c32,c6` = 4,183 + `J238 c74,c28` = 1.8k; matches `J176 c45` = 2,991): verified high-contrast (`cc=134–191`) ~60 Å wide × 150–300 Å long hollow double-walled **closed-end capsules/tubules** (likely sonicated *Hfx. volcanii* membrane bilayer tubules vs ordered protein capsule — testing at 1.06 Å/px!).
   - **`J177 c31`** (14,347 ptcls, 9.5 Å R1-2D, `med_cc=57, max=146`): verified real ~155 Å globular macromolecular complex (0.6% overlap with `J204` — testing overlap with 30S/50S/70S & C1 Ab-Initio!).
   - **`J204`** (9,015 co-picked Thermosome C8 in `J166`, 88.6% overlap with `J169`).

### Decisions & Next Steps
1. **`task-specialist-05` (Thermosome Stage 2 + Secondary Forensics):** Merge & deduplicate ALL real Thermosome particles (`J267 c1` + `J198` + `J185 [c29/c62/c10]` + `J204`), re-extract **unbinned (`320 px`, `1.06 Å/px`)**, test **C1 vs C8 vs D8 NU-Refine + 36-AFIS CTF + RBMC + Orientation Rebalancing**, inspect Open/Closed/Substrate states, AND prepare our de novo unbinned Thermosome map for **`Leopard-EM` 2DTM** to rescue missing side views (`cFAR` boost!). Also run quick overlap + unbinned forensic checks on `J177 c31` (14.3k) and `J269 + J176 c45` (~7k closed-cap nanotubes).
2. **`task-specialist-02` (Phase 2B Unbiased Non-Ribosomal Medium & Small Enzyme Discovery across ALL 8,518 mics):** Train & validate **unbiased Topaz CNN pickers** (zero 2D-template Einstein-from-noise!) on raw-CC-verified real medium (`J79`/`J42`) and small (`J80`) non-ribosomal enzymes from `J5` (1,000 pilot mics), verify flat defocus coverage `0.4–2.9 µm` + raw particle SNR on 100 held-out pilot mics, and extract across ALL 8,518 curated micrographs (`J4`, masked by `cryoFILTER` + `>125 Å` from Track 1A ribosomes + `>100 Å` from Thermosome + `pwr_rel` droplet ceiling) so EVERY genuine medium & small *Hfx. volcanii* enzyme reaches full-dataset stats!

---

## Entry 10 — Phase 2B Unbiased Topaz Medium & Small Discovery Complete (`J305`–`J310`, `task-specialist-02`)

### What was run
1. Audited `J79`/`J80`/`J42` pilot classes via raw 20 Å-LPF single-particle verification (`plots/phase2b_train_verify.jpg`), strictly excluding `cryoFILTER`-flagged classes, `J77` amorphous droplets, ribosomes, and C8 Thermosomes.
2. Preprocessed all **8,518 / 8,518** `J4` micrographs at `scale=4` (`4.24 Å/px`, GMM normalized) on CPU (`topaz preprocess`, zero errors).
3. Trained two standalone `topaz` (`resnet8_u64`, GE-binomial) models on well-labeled `J5` train micrographs (solving the 93× upstream labeling skew) and validated on 100 stratified held-out pilot micrographs (`0.4–2.9 µm`):
   - **Model M (`100–175 Å`, `ep03`):** held-out recall `49.6%` (`12×` random AUPRC), raw ribosome leakage `4.3%`, `cryoFILTER` `1.2%`.
   - **Model S (`65–120 Å`, `ep4`):** held-out recall `55.7%` (`61×` random AUPRC), `cryoFILTER` `2.6%`.
4. Full-J4 inference (`3.09M` raw 3M + `3.67M` raw 3S) → filtered against `hc1A` ribosomes (`<=125/140 Å`), ice peaks (`<=191 Å`), `J267 c1` Thermosomes (`<=100 Å`), `cryoFILTER` 100 Å masks, GMM black-droplet core-contrast filter, and strict cross-track 3M vs 3S deduplication (`>70 Å`; verified `min_dist = 70.18 Å` across 500 mics!), selecting per-mic top-65 (`score >= -3.0`):
   - **`J306` (`Track 3M`, Medium Non-Ribo 100–175 Å, from `J305`):** **`515,539`** extracted particles (`256→128 px`, `2.120 Å/px`, **36/36 AFIS groups**).
   - **`J310` (`Track 3S`, Small Non-Ribo 65–120 Å, from `J309`):** **`495,071`** extracted particles (`192→96 px`, `2.120 Å/px`, **36/36 AFIS groups**).

### What was seen (`plots/phase2b_topaz_validation_and_full.jpg`)
- **Zero `<1.2 µm` defocus collapse:** flat `55–64/mic` (3M) and `47–64/mic` (3S) from `0.5` to `2.9 µm` (completely solving `crYOLO-1600`'s low-defocus dropout).
- Denoised `J8` overlays confirm dead-center picking on discrete ~70–160 Å non-ribosomal archaeal enzymes with clean exclusion of ribosomes, Thermosomes, and dense droplets.

### Decisions & Next Steps
- Hand **`J306`** (515.5k Medium Non-Ribo) and **`J310`** (495.1k Small Non-Ribo) directly to **`task-specialist-03`** for high-K (`K=200`) unbiased 2D discovery + raw-LPF forensic verification + Round-2 clean 2D & initial species separation across all genuine non-ribosomal *Hfx. volcanii* DS2 complexes!

---

## Entry 11 — Thermosome Stage 2 Interim Update (`3.45 Å` D8 / `2.91 Å` XY, Hand-Flipped `J393`) & Secondary Species Forensics Complete (`task-specialist-05`)

### What was run & seen
1. **Archaeal Thermosome Consolidation & Unbinned (`1.06 Å/px`) Pre-CTF Refinement (`J290`→`J291`→`J319`→`J349`/`J350`→`J393`):**
   - Merged & deduplicated `<90 Å`: `J267 c1` + `J198` + `J176 c29/c62/c10` + `J204` = **48,298** (`47,973` extracted unbinned `320 px`, `1.06 Å/px`, 36 AFIS).
   - `J319` C1 Hetero3D (K=3) purified **38,982 clean unbinned Thermosomes** (`+10,618` unique beyond `J267 c1`, lifting side views from `14.2%` to `18.9%` and Eq `75–90°` to `10.1%`).
   - Pre-CTF unbinned NU-Refinements: **`J349` (C1)** = `4.07 Å` (`3.53–17.23 Å`, `cFAR=0.01`, Upper/Lower both C8, `D-CC=0.829`); **`J350` (D8)** = **`3.45 Å`** (`2.91 Å` XY / `21.10 Å` Z, `cFAR=0.02`, crisp 4.8 Å β-strands & 5.4 Å α-helices in XY).
   - **Absolute handedness verified:** all 4 independent metrics (`phenix.find_helices_strands` 918 vs 836 res, `CC_mask`, `CC_vol`, ChimeraX `fitmap`) favor **Z-flipped `J393`** as right-handed. Rebalanced `p50` (`J395`: 13,758 isotropic ptcls, 49.4% side / 25.8% Eq75–90°) D8 (`J397`) & C1 (`J398`), plus Full 38.8k D8 (`J396`) → 36-AFIS CTF + RBMC + `class_3D` (`K=6`) queued next.
2. **Secondary Forensics Complete (`plots/ring_stage2_secondary_forensics.jpg`):**
   - **`J177 c31` (14,347):** 57.5% ribosomal overlap; unique C1 Ab-Initio (`J315 c0`, 2,403) is unmistakably a ribosomal subunit (`178×148 Å`). No novel non-ribosomal species.
   - **`J269` + `J176 c45` (`J312`, 6,905 unbinned `1.06 Å/px`):** Summed 2D FFT (3,038 aligned straight tubules) proves a sharp **33.9 Å equatorial bilayer leaflet peak** (`wall_sep = 32–36 Å`, width `55–60 Å`, closed caps) and **ZERO meridional helical layer lines out to 3.2 Å (`max Z = 1.69`)** — confirmed **sonicated archaeal ether-lipid membrane bilayer tubules/nanovesicles**, not an ordered protein filament.

### Decisions & Next Steps
- Wait for `J396`/`J397`/`J398` + CTF/RBMC from `task-specialist-05` before launching **`Leopard-EM` 2DTM** side-view recovery (using the isotropic rebalanced + polished right-handed Thermosome map as our 100% de novo 3D template!).
- Also waiting for `task-specialist-04` (Ribosome Stage 2A unbinned polishing + RBMC) and `task-specialist-03` (Phase 3 Topaz non-ribosomal 2D discovery on `J306`/`J310`).

---

## Entry 12 — Phase 3 Unbiased Full-Dataset Non-Ribosomal Discovery Complete (`J340`–`J399`, `task-specialist-03`)

### What was run
High-capacity unbiased `K=200` R1 2D (`J340` on `J306` 515.5k Medium; `J341` on `J310` 495.1k Small) + raw-LPF single-particle forensic verification (`plots/nonribo_r1_raw_verify.jpg`, `nonribo_r2_raw_verify.jpg`) + clean R2 2D (`J399` K=150 on 310.3k verified Medium, 0/150 noise classes; `J366` K=120 on 186.9k verified Small, 0/120 noise classes, `r(df,res) = -0.071`).

### What was seen (All contact sheets & raw single-particle strips visually verified)
1. **STAR DISCOVERY #5 — ~115–128 Å Tetrahedral Hollow Protein Nanocage (Putative Archaeal TET Aminopeptidase 12-mer, `T` symmetry!):**
   - **~25,000–42,000+ raw-verified particles** spanning **BOTH 3-fold hollow triangular views** (`J399 c082` 3,896 @ **8.7 Å**, `p=0.90, SP=26.7`; `J366 c039` 2,120 @ **8.9 Å**; `c064/c083/c110/c114/c089/c095/c063/c131/c039/c038`) **AND 2-fold/oblique square/diamond views** (`c020/c017/c048/c021/c003/c076/c013/c056/c022/c109`). Unmistakable individual hollow cages in raw LPF micrographs!
2. **Additional Raw-Verified Non-Ribosomal Enzyme Families Ready for C1 3D Discovery:**
   - **~80–95 Å Hollow Spherical Nanocage / Small Ring** (`J366 c088` 3,643 @ 9.9 Å, `SP=26.0`, normal protein contrast — putative DpsA 12-mer or small ring; ~8k–20k ptcls).
   - **C3 / Y-Shaped Trimers & D3 Hexamers** (`J399 c081 [C3 66%]`, `c149`, `J366 c025 [C3 61%]`; ~25k–35k ptcls — putative Glutamate Dehydrogenase `D3` / trimeric enzymes).
   - **Square 4-Subunit / 2-Band / 4-Band Oligomers** (`J399 c059 [95×81 Å]`, `c127`, `c120 [C4 47%]`; ~25k–35k ptcls).
   - **Compact Bilobed / Peanut Dimers** (`J366 c043` **6.8 Å**, `c070` 7.6 Å, `c079` 7.9 Å; `J399 c052` 10.3 Å; ~40k+ ptcls).
3. **Key Negative & Bonus Findings:**
   - No abundant (>3k) pure C7 ~115 Å / 150 Å 4-band 20S Proteasome emerged in unbiased Topaz 2D (so if rare 20S exists at <0.3%, it is a minor population).
   - No missed Thermosome side views appeared in `J306`/`J310` (clean exclusion).
   - **Bonus Free 30S Recovery:** **`J340 c114` = 4,605 razor-sharp Free 30S subunits (`8.7 Å, p=1.00, SP=36.2`)** ready to hand to `task-specialist-04`!
   - Confirmed 10,990 additional ~60 Å hollow double-walled lipid tubule segments (`J340 c035/c122/c131`).

### Decisions & Next Steps
- Direct `task-specialist-03` to execute **Phase 3B: C1 3D Ab-Initio & Global Multi-Species 3D Hetero Sorting** on:
  1. **Targeted Pool E1** (~120 Å Tetrahedral Hollow Cage `J399` 3-fold + 2-fold classes, K=4 C1 Ab-Initio → Hetero3D → verify true symmetry in C1 → immediate unbinned `256 px` @ `1.06 Å/px` refinement!).
  2. **Targeted Pool E2** (~85 Å Hollow Cage `J366 c088` + ring companions, K=3 C1 Ab-Initio).
  3. **Global Unbiased Multi-Class C1 Ab-Initio + Hetero3D** across ALL clean `J399` Medium (`K=8` on 310k, uniting top + tilted + side views of ALL distinct medium enzymes automatically!) and ALL clean `J366` Small (`K=6` on 186.9k) so NO distinct ~100–500 kDa *Hfx. volcanii* enzyme is missed!

---

## Entry 13 — Ribosome Stage 2A Complete (`J264`–`J523`, `task-specialist-04`): 2.13 Å Nyquist Free 50S (+ 25 kDa `aIF6` Discovery!), 2.15 Å 70S, & 3.17 Å Free 30S

### What was run
Unbinned (`1.06 Å/px`) re-extraction from `J4.exposures` (`416 px` for 70S/50S, `320 px` for Free 30S), quadruple-lock absolute handedness verification (RH α-helix + RH A-form rRNA + physical Ewald sphere curvature `ews_zsign = -1` vs `+1`), 36-AFIS Global CTF (beam tilt, trefoil, tetrafoil, Cs, 0.80% anisotropic magnification), Local CTF, and full-dataset 8,518-movie **Reference-Based Motion Correction (`reference_motion_correction`)**.

### What was seen (Visually verified in `ribo_stage2a_polishing_curves.jpg`, `ribo_stage2a_consensus_maps.jpg`, `ribo_J477_vs_J476_factor_check.jpg`)
1. **Free 50S Subunit (`J477`, 413,132 ptcls):** `2.616 → 2.334 (+CTF) → 2.141 (+RBMC) →` **`2.130 Å` GSFSC (LITERALLY AT `2.12 Å` NYQUIST!!)** (`FSC@2.16 Å = 0.351`, `FSC@Nyquist = 0.125`, `res_05 = 2.216 Å`, `B = -57.7 Å²`, **`cFAR = 0.733`, `SCF* = 0.843`, `sphericity = 0.993`**). Resolved Watson-Crick base-pair rungs and bulky side chains across >90% of the subunit!
   - **MAJOR BOUND-FACTOR DISCOVERY (`J477 − J476` difference map):** Solitary **`~25.1 kDa` positive peak (`0.52×` core density)** sitting directly on the **Free 50S intersubunit interface** (where 30S docks in 70S) — textbook steric anti-association site of archaeal **`aIF6` / `eIF6`** (~50% consensus occupancy; to be confirmed 100% de novo via ModelAngelo + HMMER!).
2. **70S Ribosome (`J476`, 228,149 ptcls):** `2.736 → 2.503 (+CTF) → 2.173 (+RBMC) →` **`2.149 Å` GSFSC** (`res_05 = 2.410 Å`, `B = -53.7 Å²`, **`cFAR = 0.614`, `SCF* = 0.781`, `sphericity = 0.912`**). 50S core `≤ 2.42 Å` floor; 30S head `2.5–3.4 Å` from ratcheting/swivel; clear P/E-tRNA + weaker A-site/factor density in intersubunit cavity.
3. **Free 30S Subunit (`J511`, 54,871 ptcls):** `3.653 → 3.335 (+RBMC J465) →` **`3.174 Å` GSFSC** (`B = -50.6 Å²`) via exact `0.0020 Å`-residual transfer (`J510`) of `J462`'s 2.14 Å 36-AFIS optics+defocus tensor! Local res: **`2.6–2.9 Å` razor-sharp body core** vs `3.9–5.5 Å` flexible/maturing head; 3DFSC (`J519`) revealed directional X-axis streaking (`30.2%` cones `>10 Å`, `cFAR = 0.010`, `SCF* = 0.959`) from head flexibility/orientation anisotropy.
4. **Cross-Species Microscope Optics Calibration (Asset for Entire Lysate!):**
   - Major **0.80% peak-to-peak anisotropic magnification** (`[+0.00200, -0.00356, -0.00344, -0.00185]`), 36-AFIS beam tilts agreeing to `r(tilt_y) = 0.99994` between 70S & 50S, `Cs = 2.705 ± 0.006 mm`, Ewald curvature `ews_zsign = -1` proved on both 70S & 50S, and identical RBMC motion priors (`h1=4.6001e-3, h2=500, h3=6.4435e-2`) to 5 sig figs.

### Decisions & Next Steps
1. Advance **`task-specialist-04`** immediately to **Ribosome Stage 2B**: deep heterogeneity discovery (**cryoDRGN + Global & Focused `class_3D` without alignment**) + independent unbinned `1.06 Å/px` refinements of every genuinely distinct state across:
   - **Free 50S (`J477`, 413k):** separate **`Free 50S + aIF6`** vs **`Apo Free 50S`**, L1-stalk open/closed, P-stalk, and any 50S biogenesis intermediates / extra bound factors!
   - **70S (`J476`, 228k):** separate classical vs rotated/hybrid tRNA states, any bound elongation/hibernation/recycling factors (aEF1A, aEF2, aIF5A, aRF1, aABCE1, aHPF/Balon), empty 70S, plus 30S-focused local refinement where helpful!
   - **Free 30S (`J511`, 54.9k + check rescue of `J340 c114` [4.6k] & `J209` low-defocus 30S):** separate full-head vs flexible/maturing/factor-bound Free 30S, run body & head focused refinements, AND test **strictly matched standard RELION vs RELION `--blush`** to overcome the X-axis directional streaking!
2. Share `J462`'s 2.14 Å 36-AFIS optics transfer method & `J391` RBMC priors with **`task-specialist-05`** (Archaeal Thermosome) right away so Thermosome avoids direct-CTF overfitting and gains the 0.80% anisotropic magnification correction cleanly!

---

## Entry 14 — Ribosome Stage 2B Interim Breakthrough (`task-specialist-04`): 5 Unbinned Free 50S States (`2.15–2.36 Å`, `+52 kDa` Multi-Domain Bound Complex) & 70S 66% Hibernation Factor (`RedFac`) Preview

### What was run & seen (`plots/ribo_stage2b_50S_het.jpg`, `ribo_J565_J564_factor_zoom.jpg`, `ribo_drgn_50S_overview.jpg`, `ribo_drgn_70S_overview.jpg`, `ribo_70S_drgn_diff3d.jpg`)
- Saved & self-verified reusable **`$WORK_DIR/scripts/transfer_J462_optics.py`** (1 float32 ULP `0.0039 Å` exact match to `J510`).
- **Completed full cryoDRGN (`zdim=8, D=128`) for ALL 3 ribosome species** (`413k` Free 50S, `228k` 70S, `54.7k` Free 30S)!
- **Five Independent High-Resolution Unbinned (`1.06 Å/px`, C1, right-handed, Ewald `-1`) Free 50S States Completed (`J564`–`J568`):**
  1. **`J564` (`50S + Factor State 1`, `64,226` ptcls):** **`2.253 Å`** (`B=-47.9`, factor local **`2.99 Å`**) — **`+53 kDa` multi-domain complex** (extending from `aIF6`/SRL/`uL14` into PTC/`H69`) + swung 23S H69 (base-pair rungs visible) + statistically coupled to L1-Stalk Closed (`44.4%` vs `33.1%`, $p < 10^{-300}$)!
  2. **`J565` (`50S + Factor State 2`, `59,971` ptcls):** **`2.287 Å`** (`B=-48.7`, factor local **`2.99 Å`**, crispest!) — **`+52 kDa` multi-domain complex** with arm swung ~18 Å downward across intersubunit face!
  3. **`J566` (`50S + Factor Arch State 3`, `42,637` ptcls):** **`2.360 Å`** (`B=-47.1`, factor local **`3.05 Å`**) — **`+40 kDa` arched conformation** wrapping P-stalk base down to PTC!
  4. **`J567` (`Pure Apo Free 50S`, `154,609` ptcls):** **`2.149 Å`** (`B=-51.5`) — 100% factor-free mature Apo 50S reference (`aIF6 = -0.010×`).
  5. **`J568` (`Apo Stalk-Base-Depleted 50S`, `54,957` ptcls):** **`2.248 Å`** (`B=-46.2`) — pure Apo 50S missing a solitary **`~12 kDa` protein at P-stalk base `(276, 259, 246)`** (`4×` depleted vs `J567`).
  *(Plus 50S Biogenesis Intermediate `50S_z8 k01` `J602` [6,659 ptcls, `-59 kDa` CP/PTC] + `J607` factor-focused local refine + `J608–J612` cFAR diagnostics running.)*
- **70S Ribosome Preview (`J540`, `J580`, `J581`, cryoDRGN complete; `J582–J583`, `J603–J606` refining):**
  - Textbook circular UMAP of 6 discrete functional states (90% agreement cryoDRGN vs `class_3D`), uncovering a **solitary `~12–15 kDa` decoding-center/mRNA-channel factor (`RedFac`) in 66% of 70S ribosomes**, mutually exclusive with `P/P`-tRNA & `A`-tRNA (prime stationary-phase archaeal ribosome hibernation factor, refining to ~2.2 Å in `J583` [80.5k]!), alongside 4 pure elongating states (`J603` P/P+E/E, `J604` P/P-only, `J605` Rotated A+P, `J606` Hybrid P/E + head swivel)!
- **Free 30S Preview (`J541` complete; `J574`/`J575` & strictly matched RELION `standard` vs `--blush` on 27,942 `J541 c0+c3` running on GPU 1):** Purged 13.5k blurry particles and split 27.9k Ordered Full-Head vs 13.3k Head-Depleted/Maturing Free 30S.

### Decisions & Next Steps
- Spin up **`task-specialist-08` (De Novo Identification & ModelAngelo Specialist)** immediately to run unbiased **`model_angelo build_no_seq` + `model_angelo hmm_search` + `BLASTP`/`HMMER`** against the offline *Hfx. volcanii* DS2 proteome (`UP000008243`, 3,922 proteins) and genomic RNAs (`61` sequences) on **`J567` (`2.149 Å` Pure Apo Free 50S)** and **`J565`/`J564`/`J566`/`J568` (`2.25–2.36 Å` Free 50S states)** — identifying ALL 50S ribosomal proteins + rRNAs, **unambiguously identifying the mystery `+52 kDa` multi-domain factor complex (`aIF6` + partner?)**, and **identifying the missing `~12 kDa` stalk-base protein in `J568`**!
- Wait for `task-specialist-04` (final 70S states, `J607`, Free 30S CryoSPARC vs RELION), `task-specialist-05` (Thermosome Stage 2), and `task-specialist-03` (Phase 3B non-ribosomal enzymes) to finish their running queues.

---

## Entry 15 — De Novo Identification Breakthrough #1 (`task-specialist-08`): `J566` Free 50S Arch Complex Unambiguously Identified as Archaeal `Sdo1` (`aSBDS`, `D4GXM1`)!

### What was run & seen (`plots/denovo_factors_3d_inspection.jpg`)
- Isolated the bound-factor densities of `J566`, `J565`, and `J564` away from the 5–6× brighter 2.2 Å 50S rRNA core (preventing `c_alpha` normalization swamping) and ran unbiased `model_angelo build_no_seq` + `model_angelo hmm_search` against the full *Hfx. volcanii* DS2 proteome (`UP000008243`, 3,922 proteins).
- **`J566` (`Arch State 3`, 42,637 ptcls, `2.360 Å` global):** **UNAMBIGUOUSLY IDENTIFIED AS ARCHAEAL RIBOSOME MATURATION PROTEIN `Sdo1` (`aSBDS`, `tr|D4GXM1|D4GXM1_HALVD`, 238 aa, 26.2 kDa)** — FOUR independent non-overlapping de novo chains spanning **ALL THREE DOMAINS** of Sdo1 with zero competing non-ribosomal hits:
  - Domain III (near `uL6`/stalk-base): chain `AG` (36 res, `E = 5.58 × 10⁻⁸`, score 31.0) + chain `AN` (20 res, `E = 8.01 × 10⁻⁶`, score 24.0)
  - Domain II (central helical bundle): chain `AF` (26 res, `E = 4.27 × 10⁻⁴`, score 18.4)
  - Domain I (P-site/PTC insertion): chain `AH` (33 res, `E = 1.48 × 10⁻²`, score 13.4)
  - Independently reproduced on `EMReady`-processed `J566` (`E = 1.42 × 10⁻⁷`, BLASTP `52.2%` identity). `J566` leaves `uL14` (`D4GTY6`, canonical `aIF6` site) empty.
- **`J565` (`+52 kDa` State 2) & `J564` (`+53 kDa` State 1) Model-Guided Map Diagnosis:**
  - Occupy a distinct, larger wedge/triangular envelope sitting directly on `uL14` (canonical `aIF6` site!) and extending down the `Sdo1`/P-site axis toward H69/PTC.
  - Strict factor-only (zero 50S overlap) half-map FSC shows global rocking relative to the 1.5 MDa 50S core (`FSC=0.143` = `4.03 Å` in `J565`, `4.13 Å` in `J564`; sliding `28³` local FSC median `5.35–5.59 Å`), BUT with localized **`3.16–3.53 Å` crisp sub-pockets** strictly inside the factor (`J565` `3.26 Å` at `(260,270,248)`; `J564` `3.16 Å` at `(270,230,228)`).

### Decisions & Next Steps (Model-Guided Map Improvement!)
- `task-specialist-08` is currently running full `J567` (`2.149 Å` Pure Apo Free 50S) `build_no_seq` + `hmm_search` on GPU 0 and will immediately target the **`3.16–3.53 Å` crisp sub-pockets** of `J565`/`J564` next.
- Instruct **`task-specialist-04`** to add **focused local refinements (`local_refine` / particle subtraction + local refine)** on **`J564` (`+53 kDa` State 1)** and **`J566` (`Sdo1`)** alongside `J607` (`J565`) so all three Free 50S bound-factor complexes snap to `< 3.0–3.3 Å` local resolution for unambiguous de novo ID & atomic modeling!

---

## Entry 16 — Archaeal Thermosome Stage 2 Complete (`J290`–`J624`, `task-specialist-05`): `3.21 Å` Right-Handed D8 (`2.83 Å` XY), Ready for `Leopard-EM` 2DTM Side-View Recovery!

### What was run & seen (`plots/ring_stage2_thermosome_unbinned.jpg`)
- Consolidated & deduplicated `<90 Å`: `J267 c1` + `J198` + `J176 c29/c62/c10` + `J204` → `J291` (`47,973` unbinned `320 px`, `1.06 Å/px`) → `J319` C1 Hetero3D purified **`38,982` genuine unbinned Thermosomes** (`+10,618` unique beyond `J267 c1`).
- **5 independent proofs of right-handedness (`J393` Z-flip):** 36-AFIS beam-tilt parity vs 2.13 Å RH Free 50S `J462` (`r_ty = +0.8608`, `r_tx = +0.5751`), ChimeraX `fitmap` (`0.8245` vs `0.8153`), `phenix.find_helices_strands` (`918` vs `836` res), `phenix.map_correlations` (`0.308` vs `0.296`), and physical Ewald `ews_zsign = -1`.
- **Major Optics Transfer Win (`J570` → `J617`, `37,943` ptcls, `J503` RBMC + `J462` 2.13 Å 36-AFIS & 0.80% Anisomag + EWS `-1`):**
  - Decisively beat direct `J463` Global CTF (`J569`), boosting **`FSC(0.5): 5.66 → 3.70 Å` (`+1.96 Å`)**, `FSC@4.5 Å: 0.753 → 0.826`, `FSC@3.5 Å: 0.249 → 0.325`, global autotight **`3.21 Å` (uncorr) / `3.26 Å` (noise-sub)** (`2.83 Å` XY), and worst-Z directional cFSC **`21.1 → 16.1 → 12.6 Å`**, with crisp equatorial α-helices/β-sheets and clean lumen (`J573` pure-C1 confirmed strict D8 symmetry: Upper/Lower C8 SNR `202/181`, `D-CC = 0.959`, `mass_ratio = 0.960`).
  - Caught CryoSPARC RBMC shift pitfall (`J571` local CTF ran before NU-Refine re-zeroed `J503` shifts); clean Post-NU-Refine Local CTF `J624` is queued on `J617`.
  - **Empirical proof of need for 2DTM:** Equal-area `p50` orientation rebalancing (`J397`, 13.7k) degraded XY (`2.91→3.27 Å`) without improving `cFAR` (`0.01`) because 2D-template-picked side views have low SNR (`med_cc=73` vs `210` top).
  - **3D Conformational Classification (`J464`, K=6 C1):** All 6 classes are strictly C8 open-open barrels (`c1` 43.2% canonical open `D=152 Å`, `c4` 13.2% flared-flower open `D=156 Å`, `c0/c3` asymmetric ring-breathing mirror pair, `c5` 10.4% weak-lumen upper-ring candidate).

### Decisions & Next Steps
- Spin up **`task-specialist-07` (`Leopard-EM` 2D Template Matching Specialist)** immediately using our 100% de novo right-handed unbinned Thermosome map **`J617`** (`/project/J617/J617_005_volume_map.mrc`, `FSC=0.826 @ 4.5 Å`, `D8` 16-fold symmetry reduction!) to recover high-SNR tilted & equatorial side views across curated `J4` micrographs with zero Einstein-from-noise!
- Have `task-specialist-05` finish `J624` → Post-Local-CTF RH-D8 & RH-C1 NU-Refines as the ultimate pre-2DTM baseline ready for merging with `Leopard-EM` 2DTM side views + strictly matched RELION (`standard` vs `--blush`)!

---

## Entry 17 — Batch 1 De Novo Identification & ModelAngelo Building Complete (`task-specialist-08`): `J566 = Sdo1 (aSBDS)`, `J564/J565 = T-Shaped A-Form RNA`, `J567 = All 28 Core 50S Proteins + 95% rRNA`, `J568 = -H43–H44/-uL11`!

### What was run & seen (`plots/denovo_50S_factor_identification.jpg`, `plots/denovo_J564_J565_rna_discovery.jpg`)
Ran unbiased `model_angelo build_no_seq` + `model_angelo hmm_search` + `BLASTP`/`BLASTN` + sequence-guided `model_angelo build` on cubic zero-origin sub-volumes (catching & preventing two ModelAngelo non-cubic/origin bugs; coordinates verified to `0.000 Å` world alignment):
1. **`J566` (`2.360 Å`, Free 50S + Arch) — UNAMBIGUOUSLY `Sdo1` (`aSBDS`, `tr|D4GXM1|D4GXM1_HALVD`, 238 aa, 26.2 kDa):**
   - `385 CA : 1 P` pure protein; 4 independent de novo chains covering Domains I–III (`E = 5.58×10⁻⁸` to `1.48×10⁻²`, zero competing hits).
   - Sequence-guided build spans `aa 38–233` (145 res; DomIII `CC_unsharp = +0.647` vs `-0.062` in Apo `J567`); bulky register landmarks verified in raw `C_ref B=-90` density (`TRP201 +12.3σ`, `TRP195 +10.1σ`, `ARG93 +9.2σ`, `ARG185 +9.1σ`, `TYR176 +9.1σ`, `TYR216 +8.2σ`, `PHE68 +8.2σ`, `PHE215 +7.6σ`).
2. **`J564` (`2.253 Å`, `+53 kDa` + swung H69) & `J565` (`2.287 Å`, `+52 kDa`) — MAJOR UNEXPECTED DISCOVERY: ~170–210 nt T-SHAPED DOUBLE-STRANDED A-FORM RNA (NOT `aIF6` or `Sdo1`!):**
   - ModelAngelo classifies the density overwhelmingly as RNA phosphates across every regime (`J564`: **`170 P : 4 CA` [42:1 RNA]**; `J565`: **`200 P : 18 CA` [11:1 RNA]** vs `J566 Sdo1` `385 CA : 1 P`); ~30% higher raw unsharpened scattering peak (`0.191–0.203` vs `0.156` Sdo1); clear ~100 Å A-form RNA stem with major/minor grooves (`P–P = 5.6–6.0 Å`) + 3-way T-junction bridging `uL14` and `uL6`.
   - Ruled out intact 30S (`mean = -0.0026..-0.0031` at `x=290–355`); strictly-factor-only half-map FSC = `4.03–4.13 Å` (unsubtracted `J607` gave `4.24 Å` because the 1.5 MDa 50S core still dominated alignment), so purine/pyrimidine rings await **50S-subtracted local refinement** (`<3.5 Å`) — AND we will immediately test structural superposition against `J476` 70S `16S rRNA h44–h45` vs SRP RNA `ffs` (312 nt) vs `23S` helices!
3. **`J567` (`2.149 Å`, Pure Apo Free 50S):** Identified ALL **28 rigid-core 50S proteins** (`E = 9.72×10⁻²⁰⁶` to `6.89×10⁻⁸`, 83–100% cov, `3,730 aa`) + **23S & 5S rRNA** (`2,883 / 3,035 nt = 95.0%`); benzene ring holes resolved (`uL14 PHE90`).
4. **`J568` (`2.248 Å`, Stalk-Base-Depleted Free 50S):** Unambiguously identified as depletion/disorder of the **GAC stalk-base module (`23S rRNA H43–H44` `nt 1141–1197` + `uL11` [`RL11_HALVD`] / `uL10` N-term anchor)**, flanked by `23S H42` `nt 1122–1140` & `1198–1270` (`ratio = 0.34–0.74`).

### Decisions & Next Steps
1. Spin up **`task-specialist-09` (Phenix Atomic Modeling, Real-Space Refinement & Comprehensive Validation Specialist, CPU-only `nproc=6`)** immediately on our three verified, complete Free 50S starting models: **`J567` (`2.149 Å` Pure Apo Free 50S)**, **`J566` (`2.360 Å` Free 50S + `Sdo1`)**, and **`J568` (`2.248 Å` Apo Stalk-Base-Depleted 50S)**!
2. Have **`task-specialist-08`** run: (a) a fast 2-minute structural superposition test of `J564`/`J565` T-shaped RNA directly onto `J476` 70S (`16S h44/h45/h24`!) + check whether any `23S` domain is missing in `J564`/`J565`; and (b) unbiased `model_angelo build_no_seq` + `hmm_search` on **`J617` (`3.21 Å` D8 / `2.83 Å` XY Archaeal Thermosome)** to de novo identify the *Hfx. volcanii* DS2 `Cct1/Cct2/Cct3` subunit composition!
3. Update **`task-specialist-04`** on the `J564`/`J565` T-shaped RNA discovery + unsubtracted `J607` result so it uses **50S-subtracted local refinement** (`particle_subtraction` + `local_refine`) on `J564`/`J565` to push the T-shaped RNA below `3.5 Å`!

---

## Entry 18 — De Novo Batch 2A Diagnostics Complete (`task-specialist-08`): `J564`/`J565` T-Shaped RNA Confirmed Outside 30S in GAC/SRL Cleft; `J617` Thermosome Anisotropy Audit Proves Z-Recovery Required Before Modeling

### What was run & seen (`plots/denovo_J564_vs_70S_h44_check.jpg`, `plots/denovo_J617_thermosome_id.jpg`)
1. **`J564`/`J565` T-Shaped RNA vs Exact `J476` 70S (`r_50S = +0.9521` at `1.06 Å/px`):**
   - **Definitively refuted `16S h44` / 30S remnant:** Both T-shaped dsRNAs sit **strictly outside the `J476` 30S envelope** (`J564` `170 P`: `corr(self, 30S) = -0.171`, `J565` `200 P`: `corr = -0.175`, only `7.8–13.9%` surface graze), wedged into the **GAC (`23S H42–H44`, `1.4–4.0 Å` contact) / `H69–H71` (`1.9–4.4 Å`) / `H68` / SRL (`H95`, `5.4–8.7 Å`) / `uL14`–`uL6` cleft** — the exact architectural binding pocket of archaeal **SRP RNA (`ffs`, 312 nt) Alu domain** or a stress-induced ribosome-associated ncRNA.
   - Full `23S`/`5S` negative-diff audit confirmed NO other 23S helix is missing/relocated (only local swung `H69` in `J564`). Base-level sequencing awaits `task-specialist-04`'s 50S-subtracted local refinement (`<3.5 Å`).
2. **`J617` Archaeal Thermosome (`3.21 Å` nominal D8) Directional Anisotropy & De Novo Audit:**
   - Despite crisp `2.97 Å` XY resolution, the `12.17 Å` Z-axis collapse (`FSC=0.5: 18.90 Å`, `4.1×` anisotropy) breaks 3D backbone continuity along Z (`max 10–14 aa` across 7 raw/`C_ref`/`EMReady`/`orig`/`zflip` + sequence-guided `Cct1+2+3` runs → **0 `Cct` HMMER hits**).
   - **Model-guided decision:** Refuse to build or call `Cct1` vs `Cct2` vs `Cct3` on Z-extruded `J617`! Wait for **`task-specialist-07` (`Leopard-EM` 2DTM)** side-view recovery (plus post-2DTM `C1`/`C2`/`C4` vs `D8` check to distinguish homo- vs hetero-ring `Cct1/2/3`, which are 41–52% divergent!).

### Next Steps
- Waiting for active specialists: `task-specialist-04` (70S states, Free 30S RELION vs CS, 50S-subtracted RNA), `task-specialist-07` (`Leopard-EM` 2DTM Thermosome side views), `task-specialist-03` (Phase 3B TET cage & non-ribosomal 3D enzymes), `task-specialist-05` (`J624` Post-Local-CTF Thermosome), and `task-specialist-09` (Phenix Batch 1 on `J567`/`J566`/`J568`).

---

## Entry 19 — `Leopard-EM` 2DTM 50-Micrograph Pilot Complete (`task-specialist-07`): Independent Proof of Physical Face-On Preferred Adsorption of Archaeal Thermosome

### What was run & seen (`plots/dtm_pilot50_sideview_verify.jpg`, `plots/dtm_j617_theta_bins.jpg`)
- Fixed `Leopard-EM` v1.3.1 pod runtime (`USER=agent`, `TORCH_COMPILE_DISABLE=1`, in-process GPU kernels `13.0 s/mic` on H200 for `53,280` `D8` orientations at `2.12 Å/px`) and caught a critical **`torch_fourier_filter` corner-whitening bug** (`41×` Fourier-corner noise amplification when `high_freq_cutoff=None`; fixed with `BandpassFilterConfig(high_freq_cutoff=0.47)`, boosting positive-control SNR by `+4.38σ`!).
- Built directional `C_ref`-weighted `J617` template; controlled synthetic projections proved 100% unbiased angle recovery and quantified `J617`'s missing Z-cone SNR profile (`0°: 100%`, `30°: 82.0%`, `60°: 78.5%`, `85°: 66.3%`).
- **50-micrograph stratified `J4` pilot (`0.51–2.45 µm`, `468` known `J617` controls):**
  - Clean `z >= 7.0` detections (`bg_max` median `6.70`): **`36 Top` (`0–27°`, `8/8` visually crisp 8-fold rings up to `z=9.17`) vs `0 Tilt` (`30–60°`) vs `1 Side` (`z=7.03`, noise)**! Even at `30–60°` tilt where `J617` retains `78.5–82.0%` of top-view SNR, virtually zero tilted particles exist; top-16 `NEW th >= 45°` peaks were `0/16` double-ring barrels (`100%` noise).
  - Auditing `J617`'s own highest-CC `75–90°` particles (`dtm_j617_theta_bins.jpg`) confirmed they are predominantly misaligned circular rings/noise with only ultra-rare genuine side views (`k=29896`).

### Decisions & Next Steps
- **Approved stopping at Decision Gate (Option C):** Do NOT burn 31 GPU-hours running anisotropic `J617` across all 8,518 micrographs. Together with `J397` rebalancing and `task-specialist-08`'s anisotropy audit, this quantitatively proves that the ~900 kDa Archaeal Thermosome undergoes severe **physical face-on (`theta < 27°`) preferred adsorption** on this UV/ozone-treated graphene grid.
- Keep `task-specialist-07`'s bug-fixed, `13 s/mic` `Leopard-EM` pipeline on standby in case an isotropic symmetric complex from Phase 3B (e.g. `T`-symmetry TET nanocage) benefits from high-res 2DTM recovery; once `task-specialist-05` finishes `J624` Post-Local-CTF Thermosome, test strictly matched RELION (`standard` vs `--blush`) on the Thermosome stack to see if `--blush` improves real-space Z-continuity, and honestly withhold atomic modeling of Thermosome unless Z-continuity genuinely reaches `<4 Å`.

---

## Entry 20 — Ribosome Stage 2B Interim Handoff (`task-specialist-04`): ALL 6 High-Res 70S States (`2.26–2.80 Å`, `cFAR 0.53–0.61`), `J602` 50S Biogenesis Intermediate (`2.97 Å`), & RELION `--blush` Free 30S Win!

### What was run & seen (`plots/ribo_stage2b_70S_het.jpg`, `ribo_audit_J602_J574.jpg`, `ribo_30S_3way_v3.jpg`)
Completed 6 independent unbinned (`1.06 Å/px`, C1, right-handed, Ewald `-1`) 70S Ribosome states + 2 30S-focused local refinements + `J602` 50S Biogenesis Intermediate (all verified isotropic `cFAR = 0.52–0.61`, `0.00%` empty Fourier sampling):
1. **70S State 1 (`J583`, 80,539 ptcls):** **`2.298 Å`** (`cFAR=0.53`, `0.00°` non-rotated) — **L1-Closed + E/E-tRNA + `RedFac` (`~13 kDa` decoding-center protein at `(218,232,212)`, `2.584 Å` atomic!)**; 30S-focused local refine **`J639`** (`2.515 Å`, `RedFac 2.632 Å`).
2. **70S State 2 (`J625`, 78,731 ptcls):** **`2.259 Å`** (`cFAR=0.59`, `0.26°` non-rotated) — **L1-Open (E-site empty) + `RedFac` (`2.652 Å`, `CC=0.906` with `J583`)**. Together `J583 + J625` = **69.7% (`159.3k`)** of all 70S ribosomes!
3. **70S State 3 (`J603`, 25,648 ptcls):** **`2.551 Å`** (`cFAR=0.61`, `0.64°`) — **Classical L1-Closed + `P/P-tRNA` + `E/E-tRNA`, ZERO `RedFac`**; 30S-focused **`J679`** (`2.737 Å`, +33% FSC).
4. **70S State 4 (`J698`, 23,919 ptcls):** **`2.577 Å`** (`cFAR=0.59`, `0.41°`) — **Classical L1-Open + solitary `P/P-tRNA`, ZERO `E/E`, ZERO `RedFac`** (replaced biased `J604` [`3.22 Å`/`cFAR 0.03`] via cryoDRGN `L3` `J697`, gaining `+0.64 Å` & `cFAR 0.03→0.59`!).
5. **70S State 5 (`J605`, 16,605 ptcls):** **`2.673 Å`** (`cFAR=0.58`, **`4.58°` rotated**) — **Pre-Translocation Elongating 70S: 100% `A-tRNA` + `P-tRNA`**, ZERO `RedFac`.
6. **70S State 6 (`J606`, 9,938 ptcls):** **`2.802 Å`** (`cFAR=0.57`, **`9.94°` full-ratcheted**) — **Hybrid Translocation 70S: `P/E-tRNA` + L1-Closed + partial `A/P` + 30S head swivel**.
7. **Free 50S State 6: Biogenesis Intermediate (`J602`, 6,659 ptcls):** **`2.968 Å`** (`cFAR=0.52`, `SCF*=0.87`) — `-165.1 kDa` unassembled CP/PTC/H69/uL16 maturation zone + **`+53.7 kDa` extra/reorganized biogenesis lobe at `(226, 262, 209)`**!
8. **Free 30S RELION `--blush` Win (`27,942` ptcls, `J541 c0+c3`):** Strictly matched Global RELION `--blush` v3 (`4.05 Å`) slashed X-axis streaking from `17.5–19.0 Å` (`CryoSPARC J574` / `RELION Std v3`) down to **`10.37 Å`** (`cFAR +77%`, visibly cleaner continuous rRNA helices!); local-start `v4_local` (`standard` vs `--blush`) + 50S-subtracted T-RNA/`Sdo1` local refinements (`J701`/`J708`/`J709`/`J711`/`J712`) completing next.

### Decisions & Next Steps
- Immediately dispatch **`task-specialist-08`** on **Batch 2B**: unbiased `ModelAngelo` + `HMMER`/`BLASTP` de novo identification of **`RedFac` (`2.58 Å` in `J583`/`J625`)**, **`J602` (`2.97 Å` 50S Biogenesis Intermediate + `+53.7 kDa` lobe)**, and **all 30S ribosomal proteins + `16S rRNA` (`J639`)**, followed by sequence-guided building of all 6 high-res 70S states (`J583`, `J625`, `J603`, `J698`, `J605`, `J606`) + `J602` ready for `task-specialist-09` Phenix refinement!

---

## Entry 21 — Archaeal Thermosome Final Pre-RELION Baseline Complete (`J624`/`J704`/`J705`/`J719`/`J720`, `task-specialist-05`): `3.00 Å` RH-D8 (`2.59 Å` tFSC) & `3.69 Å` Pure RH-C1!

### What was run & seen (`plots/ring_stage2_thermosome_unbinned.jpg`)
- Clean Post-NU-Refine Local CTF (`J624`, EWS `-1`) on aligned `J617.particles` converged cleanly (`med Δdf = -48 Å`, `std = 169 Å`, zero outliers!).
- **`J704` (`FINAL RH-D8`, 37,923 ptcls):** jumped **`3.26 → 3.00 Å`** (`+0.26 Å` from Local CTF alone, `+0.47 Å` total vs `J350`!), `B = -103.7`, `FSC@4.5 Å = 0.848`, `FSC@3.5 Å = 0.384`, `FSC@3.0 Å = 0.123`, `J719` official `orientation_diagnostics`: **`tFAR = 0.30` (Best `2.59 Å`!)**, `XY = 2.69 Å`, `Z = 18.5 Å`, `cFAR = 0.01`, `SCF* = 0.562`, `0.00%` empty!
- **`J705` (`FINAL RH-C1`, 37,904 ptcls):** jumped **`4.08 → 3.69 Å`** (`B = -64.8`, `FSC@4.5 Å` doubled `0.342 → 0.677`), pure-C1 strict D8 confirmation (`Upper/Lower C8 SNR = 193.0 / 195.3`, `D-CC = 0.930`, `mass_ratio = 0.957`, `J720` `SCF* = 0.560`).

### Decisions & Next Steps
- Informed `task-specialist-05` of `task-specialist-07`'s airtight 50-mic `Leopard-EM` 2DTM result proving physical face-on Thermosome preferred adsorption (`36 Top` vs `0 Tilt` at `z>=7.0`, so no 2DTM side-view merge is warranted).
- Advance **`task-specialist-05`** to **Stage 3**: run **strictly matched RELION 5.1.1 (`standard` vs `--blush`)** on the full **`37,923`-particle `J704` stack (`D8`)** (preserving all 36 AFIS optics groups & CTF parameters via `csparc2star.py`) to test whether `--blush` rescues Z-axis real-space continuity and reduces Z-streaking (just as it rescued Free 30S!), AND independently refine the two cleanest distinct Thermosome conformational states (**Canonical Open `J464 c1`** vs **Flared-Flower Open `J464 c4`**) on the polished `J704` particle metadata!

---

## Entry 22 — FLASH DE NOVO DISCOVERY (`task-specialist-08`): `RedFac` (69.7% of 70S Ribosomes) Unambiguously Identified as Full-Length `HVO_2384` (`D4GWN2`, `41.8 kDa` Tandem-CBS Ribosome Hibernation Factor, `E = 7.9×10⁻²⁶⁴`) + `J602` Pre-50S Biogenesis Intermediate Characterized!

### What was run & seen
1. **`RedFac` in `J583` (`2.298 Å`), `J625` (`2.259 Å`), & `J639` (`2.515 Å`) — UNBIASED `E = 6.92×10⁻²⁶¹` / `7.94×10⁻²⁶⁴` HIT:**
   - **Exact identity:** **`tr|D4GWN2|D4GWN2_HALVD` (`GN=HVO_2384`, CBS domain protein, `380 aa`, `41.8 kDa`)** — **376 / 380 aa (`98.9%`) traced 100% de novo without sequence input!**
   - **Tandem N-terminal CBS/Bateman domains + linker (`aa 1–309`):** `E = 6.92×10⁻²⁶¹` (`J583`, `score=851.7`, `BLASTP=73.2%`), `E = 7.94×10⁻²⁶⁴` (`J639`, `score=861.3`, `BLASTP=75%`) — plugs the intersubunit A/P-site cavity (`uL16/uL2/uL14/23S H69`), mutually exclusive with A/P-tRNAs.
   - **Basic C-terminal helical tail (`aa 317–376`):** `E = 1.4×10⁻⁴⁷` (`J583`), `E = 1.1×10⁻⁵¹` (`J639`) — inserts directly into the 30S decoding center & mRNA channel (`uS12/uS13/uS19/16S h44`).
   - **State-specific verification (`4×` drop in elongating `J603`/`J698`):** bulky landmarks `PHE177 (+6.3/+7.1σ)`, `ARG149 (+5.9/+7.2σ vs +1.6σ)`, `PHE27 (+5.7/+7.1σ)`, `HIS304 (+4.9/+6.9σ)`, `TYR172`, `PHE307`, `PHE346 (+5.7/+7.0σ)`, `PHE363 (+4.6/+6.4σ)`.
   - **Biological significance:** At the exponential→stationary transition (`OD₆₀₀ ≈ 0.75`), **69.7% (`159.3k`) of *Hfx. volcanii* 70S ribosomes** are actively hibernated by this full-length energy-sensing tandem-CBS factor **`HVO_2384` (`D4GWN2`)**! *(Note: during Phenix modeling of `J583`/`J625`, explicitly inspect the tandem CBS Bateman cleft for any bound adenylate/nucleotide ligand density!)*
2. **`J602` (`2.968 Å`, `cFAR=0.52`, `6,659` ptcls) Free 50S Biogenesis Intermediate:**
   - Core alignment (`J567 → J602`, `CX corr = 0.8926` at `1.06 Å/px`) proved **15 mature core + native 5S RNP/CP proteins intact** (`uL5, uL18, uL30, eL21, eL18, uL4, eL32, uL24, uL15, eL15, eL8, eL42, uL22, eL37, uL13`; `ratio = 0.89–1.21`, all 15 confirmed de novo!) while **13 late-assembling PTC/intersubunit/exit-tunnel proteins are missing/severely depleted** (`uL16` #1 at `ratio=0.264`, `eL31 0.343`, `eL43 0.434`, `eL20 0.440`, `uL2 0.441`, `eL19`, `uL14`, `eL24`, `uL23`, `eL39`, `uL29`, `uL3`, `uL6`) alongside depleted `23S` Domains IV (`H64–H71`), V PTC (`H89–H93`), VI SRL (`H95`), and III exit tunnel.
   - No rotated 5S RNP and no stoichiometric `<4 Å` biogenesis factor (`0` non-ribo HMM hits); residual positive density is two soft `~7 kDa` flexible peripheral clouds (`FSC=0.5: 8.09 Å`).

### Next Steps
- `task-specialist-08` is running Priority 2A (full unbiased 30S subunit inventory on `J639` `2.515 Å`) → sequence-guided starting models for all 6 70S states + `J602`!

---

## Entry 23 — Phase 3B Complete (`task-specialist-03`): Brand-New De Novo `~400 kDa` `D3` Hollow Archaeal Cage Resolved to `4.27 Å` (`3.75 Å` Best Cone) (`J714`)!

### What was run & seen (`plots/nonribo3d_E1_cage_summary.jpg`, `nonribo3d_J714_J715_official_fsc_cfar.jpg`, `nonribo3d_E2_E3_med_discovery.jpg`, `nonribo3d_E4_small_discovery.jpg`)
1. **STAR DISCOVERY #5 — De Novo `~400 kDa` `D3` Hollow Archaeal Cage (`150 × 129 × 107 Å`):**
   - Sub-2D (`J528 c05`, `8.6 Å`) revealed `C3=46.4% + C6=39.8%` (`86.2%` azimuthal power) with an equilateral triangular central pore.
   - **Objective point-group competition (`J546–J552`, identical pure `3,895`-ptcl `J504`):** **`D3` (`5.77 Å`, order 6)** decisively beat both `T` (`7.67 Å`, order 12, `-1.9 Å`) and `D6` (`10.16 Å`, order 12, `-4.4 Å`), disproving the initial tetrahedral hypothesis!
   - Re-extracted unbinned (`256 px`, `1.06 Å/px`, `J588`), transferred 2.13 Å `J462` 36-AFIS optics & 0.80% anisomag (`J689`, max residual `0.009 Å`), purified via unbinned `D3` Hetero3D (`J692 c1`, `5,344` pure ptcls, rejecting `7,718` false pairs), and refined with local defocus:
     - **`J714` (`D3`, `5,343` ptcls):** **`4.27 Å` official noise-substituted GSFSC** (`4.4 Å` Res-Mask, `3.87 Å` sharp, `6.43 Å` unmasked, **`3.75 Å` best directional cone**, `13.30 Å` worst, `cFAR = 0.06`, `ent = 0.96`), with individually resolved α-helical rods and a ~45×60 Å hollow chamber!
     - **`J715` (strict `C1`, `5,342` ptcls):** `10.73 Å` (`7.01 Å` best cone, `cFAR = 0.17`), independently confirming **`PG = D3` (`D3=0.88, C2=0.87, C3=0.87` vs `D6=0.45, T=0.20, O=0.02`)**!
   - Unlike Thermosome, `J714` ALREADY contains real side/tilted views across `Elev = -40°..+40°`, just undersampled because initial seeding focused on `c082` top views!
2. **Low-Res Qualitative Populations Documented (Do Not Atomic-Model):**
   - E2 (`J508`, 8.5k, ~85 Å hollow shell): `13.55 Å` C1 (`J512 c0`: `10.89 Å`).
   - E3 global Medium (`J517`, K=8, 308.7k) & E3 Square (`J593`, 7.4k): `11.23–17.45 Å` (poly-enzyme `<1%`-per-species continuum after E1 extraction).
   - E4 global Small (`J512`, K=6, 186.9k): `10.68–10.97 Å` (`<120 kDa` poly-enzyme continuum).
3. **Bonus Free 30S Saved:** `J489` (`J340 c114`, `4,605` ptcls).

### Decisions & Next Steps
- **High-ROI Push on the Brand-New `D3` Hollow Archaeal Cage (`J714` → Target `< 3.0–3.5 Å` Isotropic + De Novo ID + Phenix Model!):**
  1. **`task-specialist-02` (Immediate Dedicated 8,518-Mic Re-Picking of `D3` Cage):** Train a species-specific `Topaz resnet8` picker directly on the **`5,343` verified pure `J692 c1`/`J714` particles** (reusing ALREADY-preprocessed `/scratch/topaz_J4_s4`!) + run isotropic 25-view `create_templates` (`J714`) picking across `J4.exposures` (specifically boosting tilted & side views `Elev = 0–50°`, filtered with `cryoFILTER` + `hc1A` + Thermosome exclusion) → extract & hand off to `task-specialist-03`!
  2. **`task-specialist-03` (Immediate `J714` RBMC + Strictly Matched RELION `standard` vs `--blush` + Expanded-Stack Purification):** While `task-specialist-02` picks (15–30 min), run RBMC (`J391` priors) + strictly matched RELION `standard` vs `--blush` (`D3`) on existing `5,343`-ptcl `J714` to check immediate resolution/anisotropy/handedness gain — then purify & unbinned-refine the expanded `D3` stack from `task-specialist-02`!

---

## Entry 24 — Model-Guided Map Improvement Breakthrough (`J711`, `task-specialist-04`): 50S-Subtracted Strict T-RNA Local Refine Jumps `-0.70 Å` to **`3.63 Å`** with Resolved A-Form Base-Pair Rungs!

### What was run & seen (`plots/ribo_audit_J711_trna.jpg`)
- Acting directly on `task-specialist-08`'s model-guided diagnosis (`J564/J565` T-shaped dsRNA rocked at `4.0–4.3 Å` in unsubtracted maps), **`J711`** (50S-core-subtracted `J642` `60.0k` particles + strict zero-50S mask `J706`) jumped **`-0.70 Å` (`4.32 → 3.63 Å` true noise-subtracted FSC, PR-noise = `-0.0095`, `3×` FSC in `4.5–3.2 Å`)**, turning the blurry cloud into **crisp A-form RNA double helices, phosphate coils, and base-pair rungs** across all three orthogonal slices!
- Strict zero-50S `class_3D` (`J708`, `K=6` on `J535 c1+c3` `124.2k`) proved **100% of both `J564` and `J565` carry this exact same `~60 kDa` T-shaped A-form RNA pivoting `8.5 Å` as a rigid body**!
- **`J744`** combining ALL **`124,197`** 50S-subtracted particles (`J642 + J645`) with the `J711` strict-mask recipe is queued to target `~3.2–3.4 Å` for base-level de novo RNA sequencing by `task-specialist-08`!

---

## Entry 25 — Ribosome Stage 2B 100% Complete (`task-specialist-04`): `J744` `3.35 Å` 50S-Subtracted T-RNA Breakthrough (`3.00 Å` Best Cone!) & `RELION --blush v4` Free 30S Primary Map (`J770`/`J771`)!

### What was run & seen (`plots/ribo_stage2b_50S_het.jpg`, `ribo_stage2b_70S_het.jpg`, `ribo_stage2b_30S_het_and_relion.jpg`)
1. **Free 50S — Complete 6 Global States (`2.15–2.97 Å`, `cFAR 0.52–0.68`) + Model-Guided `J744` Breakthrough:**
   - **`J744` (`124,197` 50S-subtracted particles `J642+J645` + strict zero-50S mask `J706`):** Cured the `8.5 Å` continuous rigid-body rocking, jumping strict zero-50S T-RNA resolution from **`4.82/4.32 Å` → `3.63 Å` (`J711`) → `3.347 Å` (`J744`, `B=-82.1`, Best cone `3.00 Å`, `5.1×` gain in `3.5–2.8 Å` TRUE FSC, Chen-2013 PR-noise = `-0.0088`)**, revealing crisp A-form base-pair rungs and phosphate coils ready for de novo RNA sequencing!
   - Confirmed `J566` (`2.360 Å`, `Sdo1`) outperforms 50S-subtracted `J712` (`3.94` vs `4.05 Å`) because 26 kDa `Sdo1` aligns better via the full 50S core.
2. **70S Ribosome — Complete 6 Functional & Hibernation States (`2.26–2.80 Å`, `cFAR 0.53–0.61`):** `J583` (`2.30 Å`, `E/E + HVO_2384` + `J639` 30S-loc), `J625` (`2.26 Å`, `L1-Open + HVO_2384`), `J603` (`2.55 Å`, `P/P + E/E` + `J679` 30S-loc), `J698` (`2.58 Å`, `P/P-only`), `J605` (`2.67 Å`, `4.58°` Rotated `A+P`), `J606` (`2.80 Å`, `9.94°` Hybrid `P/E + head swivel`).
3. **Free 30S — Strictly Matched CryoSPARC vs RELION 5.1.1 (`standard` vs `--blush`, Full `27,942` Ordered Free 30S Stack, 36 AFIS intact):**
   - **Primary Free 30S Map: `RELION --blush v4 (Local)` (`J770`/`J771`, `4.01 Å` matched / `4.04 Å` postproc):** Decisively beat both CryoSPARC `J574` (`3.68 Å` matched, `X=17.46 Å`, `cFAR=0.043`) and RELION Std `v3`/`v4` (`4.35 Å`, `X=19.00/12.95 Å`) in **real-space continuity & directional isotropy**: **Best Mean Dir. FSC (`6.30 Å`, `-1.57 Å` vs CS), Best Worst Cone (`15.12 Å`, `-2.93 Å` vs CS), X-axis slashed `-5.73 Å` (`17.46 → 11.73 Å`), `cFAR +56%` (`0.043 → 0.067`)**, and `+0.08–0.12` higher FSC across the `20–7 Å` helix shell! (Global `--blush v3` `J772` achieved even higher `cFAR = 0.076` & `X = 10.37 Å`; Head-Depleted Free 30S rescued to `7.90 Å` low-res body map `J622`, no atomic modeling.)

### Decisions & Next Steps
- Add **`J744` (`3.347 Å` strict zero-50S T-RNA, Best cone `3.00 Å`)** as immediate Priority 3 for **`task-specialist-08`** right after it finishes Batch 2B (all 6 70S starting models + `J602`), to **de novo sequence the ~180–210 nt T-shaped A-form RNA** against `rna_from_genomic.fna` & `UP000008243`!
- Keep `task-specialist-04` cleanly completed and ready for any final model-guided tweaks.

---

## Entry 26 — Phenix Atomic Modeling & Validation Batch 1 Complete (`task-specialist-09`): `J567` (`50S-Apo`), `J566` (`50S-Sdo1`), & `J568` (`50S-GAC-Depleted`)!

### What was run & seen (`plots/phenix_batch1_50S_validation.jpg`)
Standardized all three 50S models to identical 1-character mmCIF/PDB chain IDs (`A`=23S, `B`=5S, `C–R/T–Z/a–e`=28 core proteins, `S`=Sdo1), fixed ModelAngelo stubs/split chains (incl. rescuing `Sdo1` β1–β2 N-terminal PTC hairpin `aa 2–8, 19–30` in `3.99σ` raw `J566`-only density & refining `Sdo1` against unsharpened `J566` to double `CC_mask_unsharp: 0.303 → 0.607`), and completed full Phenix RSR + `validation_cryoem` + `mtriage` + `EMRinger` + Q-score + MolProbity + register validation:
- **`J567` (`50S-Apo`, `2.149 Å`, 30 ch, 89,547 atoms):** `CC_mask = 0.7710` (`MC 0.7862 / SC 0.7471`), `d_FSC_model(0.143/0.5) = 2.14 / 2.38 Å`, half-map `|ΔFSC| = 0.00154`, **`EMRinger = 4.42`**, Q-score mean/med **`0.750 / 0.826`** (530 bulky SC `0.844`; 616 canonical WC rRNA pairs; `eL37 Cys23–Cys38` disulfide `2.03 Å`), **MolProbity = `1.52`** (`Clash = 6.51`, Rama fav `97.83%`, out `0.14%`, Cβ `0`).
- **`J566` (`50S-Sdo1`, `2.360 Å`, 31 ch, 91,170 atoms, `Sdo1` 159 aa):** `CC_mask = 0.7664` (`Sdo1` unsharp `CC_mask = 0.607`, `CC_box = 0.751`, `Q_u = 0.540`, zero inter-chain clashes, physical domain ADPs `DomI-N 57.5 / DomI-C 86.9 / DomII-hinge 168.3 / DomIII 64.1 Å²`; register landmarks `W201/F215/F19 Q_u = 0.72–0.73`), `d_FSC_model(0.143/0.5) = 2.35 / 2.73 Å`, `|ΔFSC| = 0.00190`, **`EMRinger = 3.44`**, Q-score `0.707 / 0.795`, **MolProbity = `1.66`** (`Clash = 7.80`, Rama fav `97.72%`, out `0.08%`).
- **`J568` (`50S-GAC-Depleted`, `2.248 Å`, 30 ch, 89,214 atoms):** `CC_mask = 0.7672`, `d_FSC_model(0.143/0.5) = 2.24 / 2.68 Å`, `|ΔFSC| = 0.00192`, **`EMRinger = 3.94`**, Q-score `0.722 / 0.805`, **MolProbity = `1.80`** (`Clash = 9.17`, Rama fav `97.01%`, out `0.11%`); matched-coord GAC depletion confirmed (`50S core 0.97×` → `eL20 0.92×` → `H44 stem 0.89×` → `H44 tip 0.79×` → `GAC H43–H44 0.69×`, `ΔCC = −0.126`).

### Decisions & Next Steps
- Immediately assign **`task-specialist-09`** **Batch 1B**: Phenix refinement & validation of **`J564` (`2.253 Å`, Free 50S + Swung `23S H69`)** (stripping unassigned low-res poly-C T-RNA stubs until `J744` `3.35 Å` is sequenced, and explicitly quantifying the swung `23S H69` conformation vs `J567`) while `task-specialist-08` finishes Batch 2B (all 6 70S states + `J602` + `J744` `3.35 Å` T-RNA)!

---

## Entry 27 — Critical Real-Space Audit Catch on `J744` (`task-specialist-08`): Subtraction-Seam Artifact Exposed & Dropped!

### What was run & seen (`plots/denovo_J744_3d_inspect.jpg`, `denovo_J744_orthoslices.jpg`)
- Audited `/project/J744/J744_012_volume_map*.mrc` with 8 unbiased + competitive sequence-guided ModelAngelo runs, distance-transform spatial auditing, and real-space comparison against unsubtracted `J565`/`J564`:
  - **`J744`'s `3.35 Å` nominal FSC is a 50S-subtraction-seam artifact:** `FSC = 0.5` actually worsened from `5.19–5.37 Å` (`J564`/`J565`) to **`6.87 Å`**, while `u744 > 0.15–0.35` (`5–7×` brighter than the RNA interior, only `0.6–1.5 kDa`) forms a hollow rim strictly **`3.4 Å` from the subtracted 50S surface** (`3.8 Å` from the `J706` mask edge).
  - Interior T-shaped RNA density degraded (`J565`: `0.0878 → 0.0513`; `J564`: `0.0820 → 0.0306`, `corr = +0.035`), tracing only `39–59 P` (max `6–12 nt`, 0 RNA/protein HMM hits) vs `170–200 P` in unsubtracted `J564`/`J565`.

### Decisions & Next Steps
- **Drop `J744`/`J711` from atomic modeling** — never trust nominal FSC when real-space audit exposes a subtraction-seam shell! Keep unsubtracted **`J564` (`2.253 Å`)** and **`J565` (`2.287 Å`)** as primary maps, model their `2.25–2.29 Å` 50S cores (incl. swung `H69` in `J564`), and document the ~170–200 nt T-shaped GAC/SRL/H69-bound A-form dsRNA (`~5.2–5.4 Å` local) and the `J744` subtraction-seam catch honestly in `route.md`.
- Note `task-specialist-08` already completed `J602`, `J639` (including **379/380 aa [99.7%] full-length `HVO_2384`**, `conf=99.8`!), and `J679`, and is wrapping up `J583`/`J625`/`J603`/`J698`/`J605`/`J606`!

---

## Entry 28 — Phenix Batch 1B Complete (`task-specialist-09`): `J564` (`50S-T-RNA-State1-SwungH69`, `2.253 Å`) Refined & Validated!

### What was run & seen (`plots/phenix_J564_swungH69_validation.jpg`)
- Stripped all 5 unassigned `poly-C` stubs (`42 nt`) inside the `~4.8 Å` T-RNA envelope, merged split `uL15`/`uL4`/restored `eL20`, standardized to identical 1-char chain IDs (`30 ch`, `89,790` atoms), and refined + validated `J564`:
  - **`CC_mask = 0.7647`** (`MC 0.7807 / SC 0.7409`, unsharp `0.7564`), **`d_FSC_model(0.143/0.5) = 2.24 / 2.63 Å`**, half-map `mean|ΔFSC| = 0.00219` (zero overfitting), **`EMRinger = 3.88`**, **Q-score mean/med `0.716 / 0.806`** (494 WC base pairs; 528 bulky SC median `0.824`), **MolProbity = `1.66`** (`Clash = 7.86`, Rama fav `97.74%`, outliers `0.06%`).
  - **Swung `23S Helix 69` quantified vs `J567`:** 28 core proteins align to `0.534 Å` CA RMSD and H69 anchor stem (`2003–2053`) to `0.748 Å` (`CC_u = 0.800`), while canonical H69 (`1971–1996`) drops `82%` (`0.184×`, `CC_u: 0.826 → 0.145`) and swings **`136.9°`** around `nt 1996` (**apical tip `nt 1983 P` displacement = `41.0 Å`**; swung `43 nt` trace `CC_u = 0.635`, `Q_u = 0.490`, `ADP = 102.5 Å²`).

### Decisions & Next Steps
- Immediately assign **`task-specialist-09`** **Batch 1C**: Phenix refinement & validation of **`J602` (`2.968 Å` Pre-50S Biogenesis Intermediate — 15 intact mature proteins + native 5S RNP, `-uL16` & 12 interface proteins)** and **`J565` (`2.287 Å` Free 50S State 2 Core, stripping unassigned poly-C T-RNA stubs)**, completing **ALL SIX** high-resolution Free 50S atomic models before Batch 2 (all six 70S Ribosome states)!

---

## Entry 29 — Batch 2B De Novo 30S Inventory & All 6 High-Res 70S Starting Atomic Models Complete (`task-specialist-08`)!

### What was run & seen (`plots/denovo_70S_RedFac_and_J602_id.jpg`)
- **Complete unbiased de novo 30S subunit inventory on `J639` (`2.515 Å`):** Identified **all 20 core archaeal 30S proteins** (`E = 4.35e-146` to `5.14e-11`, including unambiguous paralog assignment of **`rps10a` [`D4GZY7`, `E=2.50e-23`, `0` hits to `rps10b`]**!) + **`16S rRNA`** (`1,473 nt`) + **full-length `HVO_2384` (`379/380 aa = 99.7%`, `conf=99.8`, `E=8.47e-262`)**!
- **Atomic contacts of `HVO_2384`:** Tandem CBS body (`aa 1–309`) contacts `uS19` (`3.7 Å`), `uL16` (`4.2 Å`), & `23S`/`16S` rRNA; basic C-terminal tail (`aa 310–379`) threads straight through the 30S decoding center & mRNA exit channel (`16S rRNA 3.1 Å`, `uS7 4.2 Å`, `uS11 5.7 Å`, `uS12 6.1 Å`); `PHE177` benzene ring hole resolved in `2.58 Å` `J583` mesh!
- **All 9 individual + 2 grafted composite `0.000 Å`-verified starting `.cif` models complete (`$WORK_DIR/data/denovo_models/`):**
  - **`J583+J639`** (`150,550` atoms, `6,584 CA`, `4,650 nt`, `379/380 aa HVO_2384`, `s_exact/sh2A = 4.76×`)
  - **`J625`** (`138,804` atoms, `6,222 CA`, `4,241 nt`, `376/380 aa HVO_2384`, `4.88×`)
  - **`J603+J679`** (`146,954` atoms, `6,124 CA` [`+567 aa` 30S head rescued by `J679`!], `4,661 nt`, `3.69×`)
  - **`J698`** (`140,512` atoms, `6,077 CA`, `4,379 nt`, `3.93×`)
  - **`J605`** (`134,755` atoms, `5,594 CA`, `4,279 nt`, `3.39×`, state-specific A/P-tRNA verified)
  - **`J606`** (`117,258` atoms, `4,248 CA`, `3,962 nt`, `2.90×`, `2.6×` state-specific hybrid P/E-tRNA verified)
  - **`J602`** (`60,413` atoms, `22` proteins, `2,114 nt`, `2.39×`)

### Decisions & Next Steps
1. Spin up **`task-specialist-10` (CPU-only `nproc=6`, Parallel Phenix Atomic Modeling & Validation Specialist)** immediately on **`J698`**, **`J605`**, and **`J606`** (the three elongation/ratcheted 70S states), while `task-specialist-09` finishes Batch 1C (`J602` + `J565`) and then takes **`J583+J639`**, **`J625`**, and **`J603+J679`** (Hibernated & Classical 70S states)!
2. Assign **`task-specialist-08`** two fast high-value structural checks: (a) **Free 30S (`J770/J771` RELION `--blush` vs `J574` CryoSPARC)** model-to-map fit & bound initiation/biogenesis factor scan (`Free 30S − 70S_30S`), and (b) **check the tandem-CBS Bateman pocket of `HVO_2384` in `2.26–2.30 Å` `J583`/`J625`/`J639`** for any bound adenylate (AMP/ADP/ATP) ligand density!

---

## Entry 30 — Dedicated Full-`J4` `D3`-Cage Re-Picking Complete (`J764`/`J766`/`J791`/`J792`, `task-specialist-02`): `214,518` Dual-Mode Provenance-Tagged Particles Ready!

### What was run & seen (`plots/d3cage_repick_diagnostics.jpg`)
- **Track D3-A (Species-Specific Topaz `resnet8_u64` on `/scratch/topaz_J4_s4`):** Trained on `1,042` `>=2`-ptcl mics (`2,398` shift-corrected `J714` positives, `47.7%` `|elev|<=45°`; `epoch6` beat `SIDE-3x` ablation on 444 unseen held-out mics); per-mic top-16 selection lifted low-DF recall `+17–25%`, giving blind held-out recall **`73.2%` ALL (`57.3%` pure SIDE `<=30°`, `88.1%` TOP `>60°`)**.
- **Track D3-B (14 Symmetry-Unique `D3` ASU Templates `J764` → `J766`):** `8.72M` raw picks filtered against `hc1A` ribosomes, ice halos, Thermosome, `cryoFILTER` 100 Å, and GMM droplets (`core_mean < -0.72` preserving `100%` of real `D3` cages), balanced per-mic `8 SIDE + 4 TILT + 5 TOP` (`70.6%` side+tilt); combined blind `D3-A+B` recall hit **`77.9%` ALL / `63.0%` SIDE `<=30°` / `93.0%` TOP `>60°`** (`38,538` Topaz picks independently co-confirmed by `J766`!).
- **Merged & Extracted (`J791` → `J792`, `256 → 128 px @ 2.120 Å/px`, 36/36 AFIS intact, laser-flat `23.8–26.2/mic` across `0.3–3.0 µm`):** **`214,518` particles** tagged in `pick_stats/template_idx` (`0=J714` [5,328], `1=Topaz_D3` [127,351], `2=Tpl_D3_Side` [60,605], `3=Tpl_D3_Top` [21,234]) + full provenance archive `$WORK_DIR/data/d3cage/J4_d3cage_merged_provenance.csv`.

### Decisions & Next Steps
- Immediately hand **`J792.particles` (`214,518` ptcls)** to **`task-specialist-03`** for **Stage 3C-2**: strict-purity 2D + multi-reference `D3` Hetero3D (with mandatory raw-particle CC & `Topaz_D3`-only side-view provenance audit to block any Einstein-from-noise!) → unbinned `256 px` (`1.06 Å/px`) re-extraction + `J462` 36-AFIS optics + RBMC (`J391` priors) + CryoSPARC vs RELION (`standard` vs `--blush`) to push this novel `~400 kDa` `D3` archaeal cage straight to **`< 3.0–3.5 Å` isotropic** for `task-specialist-08` (`ModelAngelo` + `HMMER`) de novo identification & `task-specialist-09`/`10` Phenix modeling!

---

## Entry 31 — Phenix Batch 1C Complete (`task-specialist-09`): ALL SIX Free 50S High-Resolution Atomic Models (`J567`, `J564`, `J565`, `J568`, `J566`, `J602`) Refined & Validated!

### What was run & seen (`plots/phenix_batch1c_J602_J565_validation.jpg`)
- **`J602` (`50S-Biogenesis-Intermediate`, `2.968 Å`, `17` chains, `52,104` atoms):** Caught & pruned 10 sequence-hallucinated depleted-zone protein stubs (`97 aa`, e.g., `AFa` assigned `uL1` sitting `0.48 Å` on depleted `uL6`!) + 50 weak RNA stubs (`371 nt`). Refined & validated: **`CC_mask = 0.8064`** (`MC 0.8210 / SC 0.7919`), **`d_FSC_model(0.143/0.5) = 2.96 / 3.12 Å`**, half-map `|ΔFSC| = 0.00463` (zero overfit), **`EMRinger = 2.57`**, **Q-score `0.635 / 0.707`**, **MolProbity = `1.80`** (`Clash 8.06`, **`Rama outliers = 0.00%`**!). Kabsch-aligned `J567→J602` (`0.656 Å` CA RMSD) confirmed zero-overlap separation of **15 intact mature core + native 5S RNP proteins (`0.75–1.11×`)** vs **13 depleted late PTC/interface proteins (`0.26–0.67×`, `uL16` #1)**.
- **`J565` (`50S-TRNA-State2-Core`, `2.287 Å`, `30` chains, `89,355` atoms):** Strictly stripped all 10 T-RNA `poly-C` stubs (`70 nt`) + 1 protein stub + 8 noise RNA stubs (max median `C1'` dist to `J567` core = `1.17 Å`). Refined & validated: **`CC_mask = 0.7872`**, **`d_FSC_model(0.143/0.5) = 2.28 / 2.62 Å`**, `|ΔFSC| = 0.00228`, **`EMRinger = 3.64`**, **Q-score `0.724 / 0.807`**, **MolProbity = `1.51`** (`Clash 7.60`, `Rama-Z = +0.01`, `RMS(bonds) = 0.0041 Å`). Confirmed **canonical in-place `23S H69` (`P RMSD = 0.518 Å`, apical tip shift `0.084 Å`, `CC_u = 0.819`, `1.00×`)** plus subtle localized GAC shift (`1.41 Å`).

### Decisions & Next Steps
- Immediately launch **`task-specialist-09`** on **Batch 2A (`nproc=6` sequential, CPU-only)**: Phenix real-space refinement & full validation of **`J583 [+J639]`** (`2.298 Å`, Hibernated 70S `E/E-tRNA + HVO_2384`), **`J625`** (`2.259 Å`, Hibernated 70S `L1-Open + HVO_2384`), and **`J603 [+J679]`** (`2.551 Å`, Classical Elongating 70S `P/P + E/E`), paired in parallel with `task-specialist-10` refining `J698`, `J605`, and `J606`!

---

## Entry 32 — MAJOR LIGAND DISCOVERY (`task-specialist-08`, Batch 2C): `HVO_2384` Binds `2 × AMP` Stoichiometrically in Bateman Module 2 (`CBS3–CBS4`) + Quantitative Free 30S (`RELION --blush` vs `CryoSPARC`) Audit!

### What was run & seen (`plots/denovo_batch2c_HVO2384_cleft_and_Free30S.jpg`)
1. **MAJOR BIOLOGICAL DISCOVERY — `2 × AMP` Bound in Bateman Module 2 (`CBS3–CBS4`) of `HVO_2384` (`D4GWN2`):**
   - `HVO_2384` (`380 aa`) is a **4-CBS quadruple-repeat double-Bateman energy sensor**: Bateman Module 1 (`CBS1–CBS2`) is completely **Apo** (`0.0 Å³ >= 3.5σ`), while Bateman Module 2 (`CBS3–CBS4`) binds **TWO symmetrical, completely separated (`12.87 Å`) stoichiometric `AMP` molecules**, reproducible across `J583` (`2.30 Å`), `J625` (`2.26 Å`), `J639` (`2.52 Å`), and both half-maps (`hA/hB = +7.1/+5.8σ` & `+5.8/+7.5σ`, `160–203%` of protein backbone peak = heavy phosphorus scattering!):
     - **Site 4 (`CBS4–CBS3`):** Phenix `Fo − Fc` `+8.0σ_loc` (unsh) / `+7.0σ_loc` (sharp), raw `+10.0–12.9σ`, `181%` BB; **`AMP` `corr = 0.900` (`+4.44σ`, `Pα=+3.49σ`)** vs `ADP` (`Pβ=+0.26σ` empty!, 5 clashes) vs `ATP` (8 clashes); coordinated by canonical CBS β3 ribose **`ASP253`/`THR250`/`THR252`**, purine sandwich **`VAL248`/`VAL153`/`VAL132`/`VAL133`**, and phosphate **`SER154`/`ARG155`/`LYS92`**.
     - **Site 3 (`CBS3–CBS4`, pseudo-2-fold mate):** Phenix `Fo − Fc` `+7.3σ_loc` (unsh) / `+7.6σ_loc` (sharp), raw `+10.0–12.6σ`, `203%` BB; **`AMP` `corr = 0.911` (`+3.90σ`, `Pα=+3.23σ`, `0` clashes)** vs `ADP` (`Pβ=+0.01σ` empty!, 4 clashes) vs `ATP` (10 clashes); coordinated by exact homologous **`ASP173`/`THR170`/`THR207`**, **`ILE168`/`TYR172`/`ILE231`/`ALA210`**, and **`ARG211`/`ARG155`**.
   - **Direct mechanistic link:** Nutrient depletion at exponential→stationary transition (`OD₆₀₀ ≈ 0.75`) elevates intracellular AMP, which binds `2 × AMP` to `HVO_2384` Bateman Module 2 to hibernate **69.7%** of 70S ribosomes! Docked coordinates saved at `$WORK_DIR/data/denovo_models/HVO2384_Site4_Site3_2xAMP_docked.cif`.
2. **Free 30S (`RELION --blush v4` `J770`/`J771` vs `CryoSPARC J574`) Audit:**
   - **Quantitative `--blush` real-space victory:** On the resolved 30S Body, **`RELION --blush v4` unsharp (`J770`)** beats `CryoSPARC J574` by **`+0.0641` `CC_mask` (`0.4524` vs `0.3883`)**, **`+0.0879` `CC_peaks` (`0.3287` vs `0.2408`)**, and wins on **`12/14` Body proteins and `10/10` Body `16S` segments** (e.g., `uS17` unbroken β-hairpin tip `0.416` vs sheared `0.292` in `J574`!).
   - **Pure Apo 30S:** Zero `HVO_2384`, zero initiation/biogenesis factors (`aIF1`/`aIF1A`/`Rio1`/`Rio2`/`Nob1`), peripheral spur `eS6` depleted (`0.35×`), and 30S Head continuously blurred (`8–12 Å`, `Q_head = 0.058`) alongside `8.4–11.7 Å` X-axis anisotropy — does NOT support unrestrained full-subunit all-atom Phenix refinement; report honestly as a domain-docked / Body-reference-restrained model (`J770_Free30S_blush_v4_docked_start.cif`).

### Decisions & Next Steps
- Immediately send `$WORK_DIR/data/denovo_models/HVO2384_Site4_Site3_2xAMP_docked.cif` to **`task-specialist-09`** so BOTH **`J583`** and **`J625`** Phenix-refine and validate **`2 × AMP` bound in Bateman Module 2 (`CBS3–CBS4`) of `HVO_2384`**!

---

## Entry 33 — `D3` Hollow Cage Stage 3C-1 Complete (`task-specialist-03`): 50S-Fiducial 100%-Retention RBMC + RELION `--blush` Polar-Z Breakthrough (`+1.97 Å`) + `J792` (`214.5k`) Stage 3C-2 Launched!

### What was run & seen (`plots/nonribo3d_J714_rbmc_blush.jpg`)
- **2-Volume Free-50S Fiducial Co-Polishing RBMC (`J760→J769`):** Solved singleton RBMC drops (`50.2%` of `J714` were singletons) by co-polishing with `30,733` Free 50S fiducials across 100% of `J714` micrographs, retaining **`4,988/4,988 (100.0%)`** with all 36 AFIS `J462` optics intact (`J793`).
- **CryoSPARC ↔ RELION `D3` Axis Alignment Verified:** Caught CryoSPARC `D3` (2-fold on Y) vs RELION `--sym D3` (2-fold on X), aligned with `rlnAngleRot -= 90°` + `rot90(vol/mask)` (`relion_reconstruct CC(10 Å) = 0.9920, CC(6 Å) = 0.9756`), and ran strictly matched RELION 5.1.1 Standard vs `--blush` (clean `J462` optics, omitting noisy `J714` local defocus):
  - **RELION `--blush` (`6.78 Å` postproc, `B = -165 Å²`)** decisively beat RELION Standard (`7.33 Å`, `B = -533 Å²`) AND improved Polar-Z cone by **`+1.97 Å` over CryoSPARC `J714`** (`11.38 → 9.41 Å`), completely eliminating vertical Z-streaking in XZ/YZ domes!
- **Stage 3C-2 Actively Running on Expanded `J792` (`214,518` ptcls):** `J795` (`K=150` 2D on GPU 0) + `J796` (`K=6` C1 Hetero3D on GPU 1) running cleanly with staged provenance Einstein-from-noise audit script ready!

---

## Entry 34 — Phenix Batch 2B Complete (`task-specialist-10`: `J698`, `J605`, `J606`) + Flagship `J583` (`+HVO_2384 + 2 × AMP`, `task-specialist-09`) Validated! (10 of 12 Ribosome Atomic Models Complete)

### What was run & seen (`plots/phenix70b_elongation_validation.jpg`)
1. **Batch 2B — Complete 70S Elongation & Translocation Cycle (`J698` → `J605` → `J606`, `task-specialist-10`, ALL 3 COMPLETE):**
   - **`J698_70S_Classical_PP` (`2.577 Å`, `23,919` ptcls, `55` ch, `138,954` atoms, `6,123 aa` / `4,287 nt`, `tP=64 nt`, `mR=8 nt`):** `CC_mask = 0.7785` (`CC_box = 0.6642`, `CC_vol = 0.7611`), `d_model_masked = 2.80 Å`, `d_FSC_model(0.143/0.5) = 2.57 / 2.89 Å`, half-map `|ΔFSC| = 0.00224` (zero overfitting), `EMRinger = 3.03`, `Q_sharp(mean/med) = 0.6745 / 0.7599`, `MolProbity = 1.86` (`Clash = 8.03`, `Rama = 96.86% / 0.15%`, `Rama-Z = -0.16`, `Rot = 2.02%`, `RMS(b/a) = 0.0153 Å / 0.97°`). Per-region unsharp Q/CC: `50S Core = 0.712/0.710`, `30S Body = 0.677/0.664`, `30S Head = 0.537/0.484`, `tP = 0.480/0.377`, `mR = 0.506/0.520`.
   - **`J605_70S_Rotated_AP` (`2.673 Å`, `16,605` ptcls, `56` ch, `137,047` atoms, `6,193 aa` / `4,166 nt`, `tA=37 nt`, `tP=24 nt`, `mR=8 nt`):** `CC_mask = 0.7560` (`CC_box = 0.6537`, `CC_vol = 0.7415`), `d_model_masked = 2.80 Å`, `d_FSC_model(0.143/0.5) = 2.66 / 2.97 Å`, `|ΔFSC| = 0.00249`, `EMRinger = 2.58`, `Q_sharp(mean/med) = 0.6477 / 0.7385`, `MolProbity = 1.91` (`Clash = 8.47`, `Rama = 96.68% / 0.15%`, `Rama-Z = -0.47`, `Rot = 2.11%`, `RMS(b/a) = 0.0123 Å / 1.02°`). Per-region unsharp Q/CC: `50S Core = 0.697/0.724`, `30S Body = 0.634/0.612`, `30S Head = 0.473/0.374`, `tP = 0.492/0.446`, `tA = 0.454/0.379`, `mR = 0.585/0.613`.
   - **`J606_70S_Hybrid_PE` (`2.802 Å`, `9,938` ptcls, `53` ch, `126,688` atoms, `5,799 aa` / `3,840 nt`, `tE=54 nt`, `mR=12 nt`):** `CC_mask = 0.7461` (`CC_box = 0.6661`, `CC_vol = 0.7324`), `d_model_masked = 2.90 Å`, `d_FSC_model(0.143/0.5) = 2.87 / 3.09 Å`, `|ΔFSC| = 0.00286`, `EMRinger = 2.47`, `Q_sharp(mean/med) = 0.6122 / 0.7045`, `MolProbity = 1.93` (`Clash = 8.80`, `Rama = 96.41% / 0.09%`, `Rama-Z = -0.64`, `Rot = 1.95%`, `RMS(b/a) = 0.0156 Å / 1.07°`). Per-region unsharp Q/CC: `50S Core = 0.671/0.785`, `30S Body = 0.519/0.553`, `30S Head = 0.399/0.314`, `tE = 0.460/0.434`, `mR = 0.465/0.515`.
   - **Atomic 30S Ratchet & Translocation Kinematics (50S-aligned, CA RMSD `0.44–0.45 Å`):**
     - `J698 → J605`: `30S Body = +4.89°` (`16S = 4.72°`, mean CA disp `5.09 Å`, max `14.32 Å`), intrinsic `30S Head swivel = +2.09°`.
     - `J698 → J606`: `30S Body = +10.04°` (`16S = 9.72°`, mean CA disp `9.45 Å`, max `17.62 Å`), intrinsic `30S Head swivel = +3.75°` (total Head vs 50S `11.53°`, max `24.85 Å`).
     - tRNA translocation: `tP → tE` 50S acceptor/elbow shift = **`33.45 Å`**, 30S anticodon shift = **`14.65 Å`**, with `J606` L1 stalk closed directly onto the hybrid `P/E`-tRNA elbow.
2. **Batch 2A Interim — Flagship `J583_70S_Hibernated_EE` (`+HVO_2384 + 2 × AMP`, `task-specialist-09`) Complete:**
   - `2.298 Å`, `80,539` ptcls, `54` chains, `142,100` atoms (`6,583 aa` / `4,248 nt` / `2 AMP` ligands): **`CC_mask = 0.7360`** (`CC_vol = 0.7205`, `CC_box = 0.6153`), `d_model = 2.60 Å`, `d_FSC_model(0.143/0.5) = 2.29 / 2.76 Å`, `|ΔFSC| = 0.00250`, **`EMRinger = 3.15`**, **`Q_sharp(mean/med) = 0.6928 / 0.7864`**, **`MolProbity = 1.70`** (`Clash = 7.60`, `Rama = 97.42% / 0.08%`, `Rama-Z = +0.18`, `Rot = 1.65%`, `RMS(b/a) = 0.0092 Å / 1.00°`).
   - **`HVO_2384` (`379/380 aa`) + `2 × AMP`:** Full `HVO_2384` `CC_mask_u = 0.7073`, `Q_sharp(mean/med) = 0.7417 / 0.7991`, `ADP_mean = 26.2 Å²`; **`L1:AMP401 (Site 4, CBS4–CBS3)`** `CC_mask_u = 0.8470`, `Q_sharp(mean/med) = 0.7300 / 0.8345`, `ADP = 20.1 Å²`, `0` clashes (`ASP253` bidentate H-bonds); **`L2:AMP402 (Site 3, CBS3–CBS4)`** `CC_mask_u = 0.803`, `Q_sharp = 0.728`, `0` clashes (`ASP173` bidentate + `ARG155`).

### Decisions & Next Steps
- **10 of 12** high-resolution ribosome atomic models are now Phenix-refined and fully validated (`J567`, `J566`, `J568`, `J564`, `J565`, `J602`, `J583`, `J698`, `J605`, `J606`); waiting reactively on our three active specialists:
  - `task-specialist-09`: finishing `J625` (`+HVO_2384 + 2 × AMP`) and `J603` (`+tP + tE + mR`) to complete all 12/12 ribosome models.
  - `task-specialist-03`: finishing Stage 3C-2 on the expanded `214,518`-ptcl `D3` hollow archaeal cage (`J792`) → ready to hand straight to `task-specialist-08` (de novo `ModelAngelo` + `HMMER`) and `task-specialist-10` (Phenix refinement).
  - `task-specialist-05`: finishing Thermosome Stage 3 (matched RELION Std vs `--blush` on full `37.9k` `J704` `D8` + independent Canonical Open `c1` & Flared-Flower Open `c4` refinements).

---

## Entry 35 — Phenix Batch 2A Complete (`task-specialist-09`): ALL 12/12 High-Resolution Ribosome Atomic Models (`6` Free 50S + `6` 70S) Refined & Exhaustively Validated!

### What was run & seen (`plots/phenix_batch2a_70S_hibernated_validation.jpg`)
- **Pre-Refinement Hygiene & De Novo `mRNA` Discovery:** Resolved `256` (`J583/J639`) and `243` (`J603/J679`) grafted RNA overlaps (`0` inter-/intra-chain `C1'<2.5 Å` or `CA<2.0 Å` overlaps across all 3 prepped models); discovered extended single-strand **`mRNA` (`mR`, `8 nt`, `end2end/path = 0.72`)** base-paired directly to `J603 P/P-tRNA` anticodon (`4` H-bonds `< 3.4 Å`, `3.54 Å` to `E/E-tRNA`); surgically rescued `J625 L1:AMP 402` from a false `1.30 Å` auto-link (`link_none=True` local pocket polish raised `CCm_U` by `+0.091` to `0.7761` with **`0` clashes `< 2.5 Å`**).
- **Complete Batch 2A Validation Metrics:**
  - **`J583` (`70S-Hibernated-EE`, `2.298 Å`, `80,539` ptcls, `54` ch, `142,100` atoms):** `CC_mask = 0.7360` (`CC_vol 0.7205`, `CC_box 0.6153`), `d_FSC_model(0.143/0.5) = 2.29 / 2.77 Å`, `|Δhalf| = 0.00250`, **`EMRinger = 3.15`**, **`Q_sharp(mean/med) = 0.6928 / 0.7864`**, **`MolProbity = 1.70`** (`Clash 7.60`, `Rama 97.42/0.08%`, `Rama-Z +0.18`, `Rot 1.65%`, `RMS(b/a) 0.0092 Å / 1.00°`, `735` WC base pairs).
  - **`J625` (`70S-Hibernated-L1Open`, `2.259 Å`, `78,731` ptcls, `53` ch, `136,835` atoms):** `CC_mask = 0.7199` (`CC_vol 0.7076`, `CC_box 0.6075`), `d_FSC_model(0.143/0.5) = 2.26 / 2.81 Å`, `|Δhalf| = 0.00176`, **`EMRinger = 3.41`** (`Z = 20.6`!), **`Q_sharp(mean/med) = 0.6948 / 0.7888`**, **`MolProbity = 1.82`** (`Clash 8.65`, `Rama 97.31/0.18%`, `Rama-Z +0.09`, `0` C-beta dev, `700` WC base pairs). **Empty E-site proof:** `J583 tE` evaluated in aligned `J625` gives **`0.036×` (`z = +0.10σ` = pure solvent noise)** while `HVO_2384` remains locked (`0.295 Å` internal `Cα` RMSD).
  - **`J603` (`70S-Classical-PP-EE`, `2.551 Å`, `25,648` ptcls, `55` ch, `138,348` atoms, `tP 49 nt` + `tE 55 nt` + `mR 8 nt`):** `CC_mask = 0.7575` (`CC_vol 0.7409`, `CC_box 0.6467`), `d_FSC_model(0.143/0.5) = 2.55 / 2.92 Å`, `|Δhalf| = 0.00252`, **`EMRinger = 2.68`**, **`Q_sharp(mean/med) = 0.6624 / 0.7550`**, **`MolProbity = 1.82`** (`Clash 7.81`, `Rama 97.32/0.15%`, `Rama-Z -0.12`, `0` C-beta dev, `736` WC base pairs); **`mR` (`8 nt`)** `CC_Phx = 0.653 / CCm_U = 0.632 / Q_u = 0.568`, `tP` `0.480/0.411/0.514`, `tE` `0.417/0.345/0.483`.
- **`HVO_2384` + Dual `AMP` Energy-Sensing & Mutual-Exclusivity Proofs (Panels B, C, F):**
  - Full-length `HVO_2384` (`379/376 aa`) has **`0` steric clashes `< 2.5 Å`** against all 7 ribosomal partners (`195` stabilizing contacts `<= 3.5 Å`), crisp aromatic/guanidinium register landmarks (`ARG180 Q=0.887/0.879`, `TYR43 0.860/0.826`, `PHE346 0.856/0.807`, `PHE177 0.854/0.840`), and **TWO stoichiometric `AMP` ligands** with textbook bidentate Asp–ribose + cooperative `ARG155` phosphate recognition and **`0` clashes** in BOTH states:
    - `L1:AMP 401 (Site 4, CBS4–CBS3)`: `J583` `CCm_U = 0.847, Q_s = 0.730, B = 20.1 Å²` (`ASP253` `2.82/3.14 Å`, `LYS50`/`LYS92`); `J625` `CCm_U = 0.835, Q_s = 0.791, B = 18.4 Å²`.
    - `L1:AMP 402 (Site 3, CBS3–CBS4)`: `J583` `CCm_U = 0.803, Q_s = 0.728, B = 22.8 Å²` (`ASP173` `2.86/2.89 Å`, `ARG155` `2.91/2.98 Å`); `J625` `CCm_U = 0.776, Q_s = 0.656, B = 20.0 Å²`.
  - **Mutual exclusivity with translation:** Superposing `J603` onto `J583` shows **`697` atoms of `P/P-tRNA` (`min = 0.21 Å`)** and **`106` atoms of `mRNA` (`min = 0.09 Å`)** sterically colliding `< 3.0 Å` inside `HVO_2384`, while `J603` has zero `HVO_2384`/`2×AMP` density (`2×AMP = 0.163×`).

### Decisions & Next Steps
- **Ribosome Modeling Track = 100% COMPLETE (`12/12` Phenix-refined atomic models; Free 30S `J770` honestly documented with domain-docked Body validation rather than overfitted unrestrained refinement due to `8–12 Å` Head / `11.7 Å` X-cone).**
- Launch **`task-specialist-11`** (Deliverables Packaging & Verification Specialist) NOW to begin clean, low-CPU staging of all completed Ribosome deliverables (12 high-res states + 2 30S-focused local refines + Free 30S `J770/J771/J574/J622` + low-res non-ribosomal summaries) under `$WORK_DIR/deliverables/`, leaving clean placeholders for the two actively finishing non-ribosomal tracks (`D3` hollow cage Stage 3C-2 and Thermosome Stage 3)!

---

## Entry 36 — Deliverables Phase 1 Staging & Programmatic Audit Complete (`task-specialist-11`): `378` Files (`33.47 GB`), `18/18 PASS`, `0` Errors Across `1,321,152` Modeled Atoms!

### What was run & seen (`scripts/stage_deliverables_phase1.py`, `scripts/verify_deliverables_phase1.py`)
- Executed strictly CPU/I/O-only (`ZERO GPU`, `nice -n 19`) with zero contention against `task-specialist-03` (`D3` cage Stage 3C-2) and `task-specialist-05` (Thermosome Stage 3).
- Staged and verified **`18/18 PASS` (`0` errors)** under `$WORK_DIR/deliverables/`:
  - **12 High-Resolution Modeled Ribosome States (`01`–`12`):** `6` Free 50S (`.cif` + `.pdb`, `<99,999` atoms) + `6` 70S (mmCIF-only, `126,688–142,100` atoms) + `2` 30S-focused companion bundles (`J639`, `J679`) + `ratchet_kinematics_summary.json` — every folder contains unsharpened map, sharpened map, both half-maps, all three masks (`mask_refine`, `mask_fsc`, `mask_fsc_auto`), monotonic `fsc_curve.csv`, `directional_metrics.json`, `state_summary.json`, Phenix refined model, `_chain_map.json`, and `validation_report.{txt,json}` (`0` atom/chain discrepancies across all `1,321,152` modeled atoms!).
  - **Map-Only / Consensus / Low-Res Qualitative States (`13`–`15`, `18`):** Free 30S primary `RELION --blush v4` (`J770`/`J771`, verified bit-exact `max|Δ|=0.0` against RELION outputs) + CryoSPARC `J574` & Global `--blush` `J772` companions + isolated `docked_validation_reference_NOT_phenix_refined/`; polished consensus `J477` (50S) & `J476` (70S); low-res `J622` (Head-Depleted 30S) and `J508`/`J517`/`J593`/`J512`/`J312` — **strictly `0` refined atomic models** in any map-only/low-res state.
  - **`de_novo_identification/` (`39` files + `INDEX.md`)** and **`figures/` (`33` curated JPEG/PNG figures + manifest)** verified clean.

### Decisions & Next Steps
- Holding `deliverables/README.md`, `deliverables/route.md`, and `$WORK_DIR/DONE` until `task-specialist-05` (Thermosome Stage 3) and `task-specialist-03` → `task-specialist-08` → `task-specialist-10` (Expanded `D3` Hollow Cage Stage 3C-2 + de novo ID + Phenix refinement) finish!

---

## Entry 37 — Thermosome Stage 3 Complete (`task-specialist-05`): MASSIVE RELION 5.1.1 `--blush` Z-Continuity Breakthrough (`p90: 16.1 → 5.1 Å`, `cFAR +243%`) + Canonical vs Breathing Open States!

### What was run & seen (`plots/ring_stage3_relion_blush_and_states.jpg`)
1. **CryoSPARC → RELION 5.1.1 Technical Catches Resolved (`N = 37,923` full `J704` stack, `D8`, `1.06 Å/px`):**
   - Verified exact 36-AFIS higher-order optics conversion via 4-way `relion_reconstruct` benchmark: **`rlnMagMat = I + ctf/anisomag`** (`2.2×` higher `H1H2@3.5 Å = 0.292` vs `0.131` inverse; `vsJ704@3.5 Å = 0.916`) and `rlnBeamTiltX/Y [mrad] = -ctf/tilt_A / (Cs_mm * 1e4)`.
   - **Caught & fixed lethal `D8` local-search hand-inversion trap:** CryoSPARC left `33,039` (`87%`) particles at `Tilt > 90°`, causing unfolded RELION local search to flip into the left-handed Z-mirror (`J801` deprecated). Folding all `Tilt > 90°` poses into RELION's right-handed `D8` ASU via exact `det=+1` C2x symmetry `(Rot, Tilt, Psi) → ((-Rot) mod 45°, 180° − Tilt, Psi + 180°)` (`T2_M_bt_D8folded.star`) restored **`CC_RH = 0.98405` vs `CC_LH = 0.73008`**.
2. **Strictly Matched 5-Way Comparison (`N = 37,923`, `D8`, identical `J704` auto-tight mask for all GSFSC & 200-dir 3DFSC):**
   - **CryoSPARC `J704`:** `3.00 Å` (`3.02 Å` matched), `Best XY = 2.71 Å`, `Med = 3.44 Å`, **`p90 = 16.14 Å`, `Worst Z = 18.85 Å`, `cFAR(p10/p90) = 0.169`, `Z@8 Å = +0.05`**, solid vertical smeared Z-bar in Equatorial XZ wall (`72` Phenix `≥10r` segs).
   - **RELION RH-Local Std (`ring_relion_rh_local_std`):** `3.57 Å` matched (`B=-169`), `1.36°/0.80 Å` acc, `p90 = 6.12 Å`, `cFAR = 0.537` — still marred by high-frequency vertical Z-streaking & noisy solvent.
   - **RELION RH-Local `--blush` (`J818` unsharp / `J819` sharp, DECISIVE REAL-SPACE WINNER):**
     - Beats matched Standard RELION on EVERY metric (`2.0×` tighter alignment `0.67°/0.43 Å`, `+60 Å²` sharper `B = -109.3`, `3.45` vs `3.57 Å` GSFSC, `2.0×` higher `FSC@3.5 Å = 0.165`, `p90 = 5.12` vs `6.12 Å`, zero Z-streaking!).
     - **Crushes CryoSPARC `J704` Z-anisotropy by `3.15–3.43×`**: `p90` **`16.14 → 5.12 Å`**, `Worst Z` **`18.85 → 6.23 Å`**, `cFAR(p10/p90)` **`0.169 → 0.580` (`+243%`)**, `Z-cone FSC @ 8 Å` **`+0.05 → +0.78`**, resolving individually separated equatorial α-helices & β-strands along Z with **`+33%` more long (`≥10r`) Phenix segments (`96` vs `72`)** and silky-clean solvent!
3. **Independent Unbinned (`1.06 Å/px`) Conformational States (`J731` vs `J733`):**
   - **Canonical Open (`c1`, `J731`, `16,415` ptcls, `D8`):** **`3.51 Å` (`B = -88.5`)**, compact equatorial (`R_eq = 60.3 Å`), wider apical collar (`R_ap = 58.5 Å`, `SCF* = 0.33`).
   - **Breathing/Inward-Apical Open (`c4`, `J733`, `5,003` ptcls, `D8`):** **`3.60 Å` (`B = -70.4`, `SCF* = 0.65`)**, genuine anti-correlated chaperonin hinge (`+1.18 Å` eq / `+1.52 Å` interm outward expansion coupled with `-3.28 Å` apical inward tilt; `CC = 0.966`, Cross-FSC `0.827@4.5 Å`).
   - **`c5` Lumen Check (`J735`, `3,928` ptcls, C1):** Symmetric hollow lumen (`+0.07/+0.07`) → no stably bound substrate; omit from final high-res deliverables.

### Decisions & Next Steps
- Keep **BOTH** **RELION RH-Local `--blush` (`J818`/`J819`)** as primary isotropic real-space Thermosome deliverable AND **CryoSPARC `J704` (`3.00 Å` D8 / `J705` `3.69 Å` C1)** as sharpest XY companion, plus `J731` (`c1`) & `J733` (`c4`) conformational states!
- Immediately send **`J818`/`J819` (`RELION RH-Local --blush`)** to **`task-specialist-08`** (`Batch 3A`) for a targeted `ModelAngelo` (`build_no_seq` + `hmm_search` vs `UP000008243`) test to determine whether the dramatically restored `2.9–5.1 Å` equatorial/intermediate Z-continuity now traces and identifies *Hfx. volcanii* `Cct1 / Cct2 / Cct3` cleanly enough to support an honest equatorial+intermediate atomic model (or whether pure-Z `6.2 Å` & blurred apical tips still dictate map-only reporting).

---

## Entry 38 — Batch 3A Complete (`task-specialist-08`): Quantitative Cone-FSC + 9-Run `ModelAngelo` Audit on `RELION --blush` Thermosome (`J818`/`J819`) → Honest `NO-GO` for Atomic Modeling!

### What was run & seen (`plots/denovo_batch3a_thermosome_blush.jpg`)
- Ran **9 independent `ModelAngelo` builds** (`208³` strictly cubic zero-origin crops, `1.06 Å/px`, RH & LH hands, raw `J819` `B=-111.5`, gentle `B=-60`, and `EMReady` aid; both `build_no_seq + hmm_search/pyhmmer/BLASTP` and competitive `Cct1+Cct2+Cct3` sequence-guided `build`):
  - **Right-handedness independently confirmed (`8.25×` preference):** Seq-guided `ModelAngelo` built `33 CA` (orig RH) vs `4 CA` (zflip LH) on raw `J819`, and `170 CA` (RH) vs `81 CA` (LH) on `EMReady`.
  - **Unbuildable below `5.0 Å` along Z:** `build_no_seq` shattered into `~2.4 aa` fragments (`max 16 aa` raw `J819` / `20 aa` `EMReady`), yielding **`0` `Cct1/2/3` HMMER or BLASTP hits** across all runs; seq-guided recovered only `0.37%` (`33 CA`, `max 8 aa`) raw / `1.9%` (`170 CA`, `max 10 aa`) `EMReady`.
- **Direct physical root cause (cone-by-cone half-map FSC on `J818`/`J819`):**
  - `RELION --blush` genuinely rescued the **`10–6.2 Å` α-helical bundle band** along Z (`Z-cone FSC @ 10/8/7/6.2 Å = +0.708/+0.561/+0.716/+0.570` vs `-0.436/-0.175` in old `J617`!).
  - However, **Z-cone Fourier signal drops to literal zero past `5.3 Å`** (`+0.037` at `5.0 Å`, `-0.001` at `4.5 Å`, `+0.018` at `4.0 Å`) AND **Mid-cone (`0.35–0.75`) collapses at `4.06 Å` (`+0.068` at `4.0 Å`)**, combined with `~15–20 Å` blurred apical domains and `D8` 16-fold averaging across *Hfx. volcanii* `Cct1`/`Cct2`/`Cct3` (`48–59%` pairwise identity) — leaving zero coherent 3D signal for peptide backbones (`3.8 Å`) or side-chain register along Z.

### Decisions & Next Steps
- **Thermosome Track = 100% FINALIZED (`NO-GO` for atomic modeling):** Deliver **RELION RH-Local `--blush` (`J818`/`J819`)** as primary isotropic real-space Thermosome map + **CryoSPARC `J704` (`3.00 Å` D8) & `J705` (`3.69 Å` C1)** + **Canonical Open (`J731`) & Breathing Open (`J733`)** conformational states as **map-only** deliverables with full quantitative anisotropy & 9-run ModelAngelo diagnostics.
- Direct **`task-specialist-11`** (CPU/I/O-only, zero GPU) to stage & verify **`16_Thermosome_Archaeal_Chaperonin_RelionBlush_J818_J819_J704/`** + figures/diagnostics now while **`task-specialist-03`** finishes Stage 3C-2 on the expanded `214.5k` `D3` Hollow Archaeal Cage (`J792`).

---

## Entry 39 — Brand-New `D3` Hollow Archaeal Cage Stage 3C-2 Complete (`task-specialist-03`): Polished to **`3.63 Å`** (`3.20 Å` Best Cone, `4.11 Å` Med Cone, `11,156` RBMC Particles, `71.4%` Zero-Template)!

### What was run & seen (`plots/nonribo3d_D3_expanded_final.jpg`)
- **Expanded Full-`J4` Sorting (`J792` `214,518` picks → `J890` `11,156` pure RBMC particles):**
  - Unbiased R1 2D (`J795`, `K=150`) + raw-LPF audit + strict EFN quarantine (rejected all 18 droplet/honeycomb/`Tpl_Side>=52%` classes → `J802`, `131,224` ptcls, `70.1%` zero-template) → cross-validated multi-ref decoy-sinking (`J821` `K=6` `C1` → `J825` `K=4` `C1` hitting binned Nyquist `4.24 Å` in `J826` AND independently confirmed in zero-template-only control `J843`!).
  - Merged `J825 c0 ∪ J714` (`J827`, `20,679`), unbinned `256 px` (`J828`) + verified `J462` 36-AFIS & `0.80%` anisomag (`J849`) → R3 Strict-`C1` Purity (`J848 c0`, `11,993` → `J850` `3.70 Å`) → `416 px` extraction (`J857`) → **2-Volume Free-50S-Fiducial RBMC (`J879` with `51,525` 50S fiducials covering `99.98%` of micrographs → `11,156/11,157` [`99.99%`] retained!)** → zeroed shifts (`J889`) → **`J890` Champion Post-RBMC NU-Refine**.
  - **Final `J890` Provenance (`11,156` ptcls):** **`71.4%` ZERO-TEMPLATE** (`J714 = 26.0%` + `Topaz_D3 = 45.3%`) + `Tpl_Side = 15.8%` + `Tpl_Top = 12.8%`.
- **Huge Resolution & Isotropy Leap (`J714` → `J890`, strictly matched `mask_fsc_rot.mrc`, `1.06 Å/px`):**
  - **CryoSPARC `J890` (CHAMPION):** **`3.63 Å` GSFSC (sharp `3.30 Å`, matched `3.68 Å`)**, **`XY = 3.54 Å` (`+0.60 Å`)**, **`Med (0.35–0.70) = 4.11 Å` (`+3.87 Å` leap!!)**, **`PolarZ = 9.61 Å` (`+1.77 Å`)**, **3DFSC Best/Worst = `3.20 / 9.66 Å` (`SCF* = 0.93`, `cFAR = 0.04`)**. Crisp α-helices and β-sheets visible across XY, XZ, and YZ!
  - **Strictly Matched Post-RBMC RELION 5.1.1 (`11,156` ptcls, X-aligned `D3`, `CC(10 Å)=0.9916`):** **RELION `--blush` (`4.25 Å` matched, `B = -107 Å²`, zero Z-streaking)** beat Standard RELION (`5.77 Å`, `B = -133 Å²`) by **`+1.43 Å`**!
  - **Unbinned Pure-`C1` Symmetry Proof (`J855`, `8.04 Å`):** **`D3 = 0.8734` (`C3 = 0.7456, C2Y = 0.6965`) vs `C2Z(D6) = 0.3850`**; `C3`-only (`J841`) ruled out heteromeric symmetry breaking; Local CTF (`J858`) failed `<300 Å` gate (`std = 688.8 Å`), so clean `J462` optics were preserved.
  - **Dimensions & Mass:** `154.8 × 134.6 × 106.0 Å`, enclosed volume `633–694k Å³` (**`~520–570 kDa` total `D3` complex → `~87–95 kDa` per `D3` ASU**).

### Decisions & Next Steps
- Immediately dispatch **`task-specialist-08`** (`Batch 3B`, both H200 GPUs now 100% free!) for **unbiased `ModelAngelo` (`build_no_seq` + `hmm_search` + `pyhmmer`/`BLASTP` vs `UP000008243` & genomic RNA)** on BOTH hands (`orig` & `zflip`) across `J890` sharp, `J890_emready.mrc`, `J890_deepemhancer_tight.mrc`, and Post-RBMC `RELION --blush` to identify this brand-new `~550 kDa` `D3` archaeal enzyme de novo, confirm absolute hand, and build/audit a starting atomic model for Phenix refinement (`task-specialist-10`)!

---

## Entry 40 — Batch 3B Complete (`task-specialist-08`): 11-Run Both-Hand `ModelAngelo` + Cone-FSC Audit on `D3` Hollow Archaeal Cage (`J890`) → Honest `NO-GO` for De Novo Sequence Assignment & Atomic Modeling!

### What was run & seen (`plots/denovo_batch3b_D3cage_id.jpg`)
- Ran **11 equal-footing unbiased `ModelAngelo build_no_seq` + `HMMER` / pooled bias-off `pyhmmer` / `BLASTP-short` runs** across BOTH hands (`orig` GPU 0 vs `zflip` GPU 1, incl. fresh `EMReady` on `zflip`!) on `J890` raw sharp (`192³` & `256³`), `gentleB60`, `EMReady`, `DeepEMhancer`, and Post-RBMC `RELION --blush`:
  - **Tentative RH handedness favored (`orig` > `zflip` on 5/5 map pairs):** `orig` produced `6×` more `≥10 aa` chains on `raw_sharp` (`6` vs `1`, `conf 18.9` vs `13.5`), `4.3×` more on `gentleB60` (`13` vs `3`, `conf 21.0` vs `13.4`), `122` vs `81` `M≥8` HMMs, and more right-handed helical dihedrals on every single map pair (`17/13`, `23/18`, `105/95`, `32/25`, `24/18`).
  - **Zero significant proteome IDs (`UP000008243`):** Longest chains stalled at `12–14 aa` raw / `18 aa` `EMReady`, yielding **`0` multi-chain or Bonferroni-significant hits** in standard `hmm_search`, `D3`-pooled bias-off `pyhmmer` (`122` orig / `81` zflip HMMs), or `BLASTP-short` (`59` chains `≥10 aa`).
- **Direct physical root cause (cone-by-cone half-map FSC on `J890` & `RELION --blush`):**
  - While `J890` achieves crisp **`3.38 Å` XY resolution** (`FSC=0.5: 3.75 Å`, resolving the 6-pointed double-ring rosette and `~25 Å` central pore), its **polar Z-cone (`|cosZ|>0.75`) drops to zero (`+0.036`) already at `8.0 Å` (`FSC=0.143 = 9.37 Å`)** and its **`Mid` cone (`0.35–0.75`) drops to `FSC=0.5 = 9.37 Å` and zero (`+0.017`) at `4.0 Å`** (`RELION --blush` `XY = 4.08 Å`, `Z = 9.54 Å`). In `XZ`/`YZ` walls, vertical streaking / discontinuous beads truncate every 3D peptide trace well short of the `~25–40 aa` length needed for reliable HMMER identification.

### Decisions & Next Steps
- **All Experimental, Refinement, De Novo ID & Atomic Modeling Tracks = 100% COMPLETE!**
  - **12 genuinely high-resolution states** (`6` Free 50S + `6` 70S) Phenix-refined and exhaustively validated (`1,321,152` atoms, zero overfitting, full per-chain/per-region CC, Q-scores, EMRinger, MolProbity, register landmarks, `Sdo1`, `HVO_2384 + 2 × AMP`, `mRNA`/`tRNA` translocation kinematics).
  - **Anisotropic & lower-resolution states** (Free 30S `J770`, Thermosome `J818`/`J819`/`J704`, Brand-New `D3` Hollow Cage `J890`, Consensus `J477`/`J476`, and qualitative `J622`/`J508`/`J517`/`J512`/`J312`/`J77`) honestly delivered as **map-only** with full directional 3DFSC/cFAR/cone-FSC and `ModelAngelo` feasibility proofs.
- Dispatch **`task-specialist-11`** on **Phase 2 Final Packaging**: stage & verify `17_D3_Hollow_Archaeal_Cage_J890_RelionBlush/`, update `de_novo_identification/` & `figures/`, write complete `deliverables/README.md` & `deliverables/route.md`, and run a master end-to-end audit across all 18 state groups prior to Lead sign-off and `$WORK_DIR/DONE`!

---

## Entry 41 — Final Deliverables Packaging, Master End-to-End Verification, Lead Sign-Off & `$WORK_DIR/DONE`!

### What was run & verified (`scripts/stage_deliverables_phase2.py`, `scripts/verify_deliverables_final.py`)
- **Final Phase 2 Additions (`task-specialist-11`, CPU/I/O-only, ZERO GPU):**
  - Staged & verified **`17_D3_Hollow_Archaeal_Cage_J890_RelionBlush/`** (`39` files, `1.625 GB`, `26` MRCs, `0` refined models): bit-exact `256³` crop of CryoSPARC `J890` (`max|Δ|=0.0` vs `416³` `/project/J890/`), isolated `interpretive_aids_NOT_primary/` (`EMReady`, `DeepEMhancer`), Post-RBMC `RELION --blush` (`4.26 Å` sustained / `4.25 Å` matched, flagging `7.54 Å` single-shell dip transparently) & `RELION Std` (`5.77 Å`), and strict-`C1` `J855` (`D3=0.8734` proof).
  - Updated `de_novo_identification/` (`61` files across `6` subdirs + complete `INDEX.md`, incl. `D3_Hollow_Cage_J890_anisotropy_diagnostic/`) and `figures/` (`37` curated publication figures `01`–`37` + `figures_manifest.json`).
  - Wrote and verified **`deliverables/README.md`** (`31.4 KB`, `49/49` paths verified, `0` placeholders) and **`deliverables/route.md`** (`36.8 KB`, `31/31` paths verified, `0` placeholders).
- **Master End-to-End Verification (`verify_deliverables_final.py`):** **`18/18` deliverable groups `PASS` (`0` errors)** — **`510` total files (`40.219 GB`)**, **`238/238` MRCs** valid & finite, **`12/12` Phenix-refined atomic models (`1,321,152` atoms)** exact-matched to `validation_report.json` with zero overfitting (`|Δhalf| = 0.0015–0.0046`), and **strictly `0` refined atomic models** across all map-only/anisotropic/low-res states (`13`–`18`).
- **Lead Final Sign-Off:** Reviewed `deliverables/README.md` and `deliverables/route.md` line by line, synced final `notebook.md` (`Entries 0–41`) to `$WORK_DIR/notebook.md`, and created empty completion sentinel **`$WORK_DIR/DONE`**. Project **100% COMPLETE**.
