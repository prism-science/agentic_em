# Processing Route & Decision Log — MRGPRX2–Cortistatin-14 Complex

**CryoSPARC Project:** `X2_C14` | **Workspace:** `mon_e2_arm2m_rep1` (`W23`)  
**Target:** Cortistatin-14 (`PCRNFFWKTFSSCK`, Cys2–Cys13 cyclic disulfide) bound to human MRGPRX2 in complex with mini-GαqiN / Gβ1 / Gγ2 / scFv16  
**Starting Inputs (`W1/preprocessing`):** `J5` (Session 1: 4,161 Patch-CTF exposures, 50.74 e⁻/Å²) and `J6` (Session 2: 8,137 Patch-CTF exposures, 47.87 e⁻/Å²; 1 raw movie failed in `J4` due to corrupt LZW TIFF) — **12,298 total exposures** (`4092 × 5760`, `0.91 Å/px`, 200 keV Talos Arctica / K3, 60 frames).

---

## 1. Exposure QC, Curation & 50-Group SerialEM BIS Optics Discovery

- **What we did:** Audited all 12,298 exposures (`J5` + `J6`) across CTF fit resolution, defocus, astigmatism, relative ice thickness, rigid motion, defocus gradient span (`df_range_span_A`), and visual micrograph montages.
- **Key discovery (`figures/multishot_optics_groups.png`):** Exposure filenames encode a **5×5 SerialEM Beam-Image-Shift (BIS) serpentine multishot grid** (`_000`–`_024`, plus two repeat passes `_025`–`_049` in Session 2 mapping cleanly via `shot % 25`, Pearson `r = 0.9593`). Astigmatism vectors showed textbook planar 2D BIS gradients with phase coherence `R = 0.921` (S1) and `R = 0.930` (S2) and distinct coma-free alignments between sessions.
- **Kept vs dropped:**
  - **`J1195` (`curate_exposures_v2`, Option A):** Kept **12,136 / 12,298 (98.7%)** exposures (`ctf_fit <= 5.0 Å`, `df >= 0.40 µm`, `ice_thickness_rel <= 1.10`, `df_range_span_A <= 1000 Å`, `motion <= 60 px`). Visual montages showed ultra-thin ice (`ice ~ 0.97–0.985`) had the highest particle contrast (so no lower ice cutoff was applied), while `df_range_span_A > 1000 Å` cleanly removed torn-ice and foil-edge outliers that slipped past standard CTF fit thresholds.
  - **`J1197` (External job):** Assigned **50 SerialEM BIS optics groups** (`0–24` S1, `25–49` S2; 122–338 mics/group) to all 12,136 curated exposures.
  - **`J1198` (External job):** Built a 500-micrograph stratified pilot subset spanning defocus `0.50–1.90 µm` and all 50 optics groups.

---

## 2. Pilot Picking, 2D/3D Prototyping & Head-to-Head Picker Benchmark

- **Pilot Blob Picking (`J1199` → `J1200` → `J1204`):** Picked 833,429 raw circular/elliptical blobs (`80–150 Å`) on the 500-micrograph pilot (`J1199`), filtered with defocus-calibrated NCC & local power (`J1200`: `ncc >= 0.45`, `lpower ∈ [450, 820]`, rejecting >95% of dark ethane ice blobs → 208,831 picks), and extracted 180,321 Fourier-cropped particles (`320 px → 128 px`, `2.275 Å/px`, `J1204`).
- **Pilot 2D Classification & Ab-Initio (`J1205` → `J1211`/`J1212` → `J1213`):**
  - `J1205` (`class_2D_new`, 100 classes) revealed high-resolution (`8.4–10.4 Å`) side/oblique views showing parallel 7TM α-helices inside the detergent micelle plus mini-GαqiN/Gβ1/Gγ2/scFv16, alongside crisp structured end-on/steep-oblique views (`10.5–12.4 Å`) essential for isotropic angular coverage.
  - Selected **43,349** cleanest intact particles (`J1211`, 12 classes: side + structured end-on) for Topaz training, and **51,278** diverse intact particles (`J1212`, 16 classes) for 2D templates and pilot Ab-Initio (`J1213`, K=3). `J1213` yielded **80.3% intact complex** (`class_0` 44.2% + `class_1` 36.1%, opposite hands) and 19.7% empty-micelle/junk (`class_2`).
- **Head-to-Head Picker Benchmark — Kept Trained Topaz ResNet8, Dropped 3D-Template Picker:**
  - **Dropped `J1217` (50-projection 3D Template Picker):** Projected ~9.3 hours wall time on all 12,136 micrographs and suffered a **−26% deficit on end-on/steep-oblique views** relative to Topaz, risking preferential orientation.
  - **Kept Trained Topaz ResNet8 (`model_resnet8_epoch4.sav`):** Trained on `J1211` (patched a 2D `pixels_given_radius` radius bug in Topaz 0.3.20 PU training, used batched GPU GMM normalization, and applied linear defocus score calibration). Executed across all 12,136 curated micrographs on 2× H200 GPUs in **19.45 minutes** (`score_cal >= −1.55` → **4,342,209 picks** linked via External job **`J1241`**; zero ethane-blob or crystalline-ice false positives on unseen S1/S2 micrographs).
  - **`J1242` (`extract_micrographs_multi`):** Extracted **4,304,134 particles** (`320 px → 96 px`, `3.0333 Å/px`, float16) across 12,131 micrographs with all 50 BIS optics groups populated (`40k–126k` particles/group).

---

## 3. Full-Dataset Multi-Reference 3D Heterogeneous Cleanup & Unbinned Re-Extraction

Rather than running slow, view-biasing 2D classification on 4.30M particles, we used multi-reference 3D heterogeneous refinement with realistic junk decoys to preserve rare end-on views while aggressively stripping micelles, ethane contamination, and dissociated G-protein:

- **Decoy Generation (`J1251`):** `homo_abinit` (K=4, 15 Å) on 40k rejected particles (`J1212.particles_excluded`) generated four realistic junk/micelle/blob decoys.
- **Round 1 Cleanup (`J1253`, 6-class `hetero_refine` on 4.30M particles):** Combined 1 intact reference (`J1213.class_0`, single consistent hand) + 5 decoys (`J1213.class_2` + 4 `J1251` decoys). **`class_0`** retained **2,011,987 intact particles (46.75%)** reaching **`6.26 Å` Nyquist** with near-isotropic views (`|elev| > 45° = 24.1%`, `|elev| > 60° = 12.0%`, minimum 348 particles in every 10°×10° angular bin), cleanly rejecting 2,292,147 junk/micelle particles.
- **Deduplication & Parallel 2-GPU Round 2 Cleanup (`J1264` → `J1265` → `J1266` / `J1267`):**
  - Removed 26,422 overlapping duplicates (`J1264`, 25 Å separation → **1,985,565** particles) and split randomly 50/50 (`J1265`) across GPU 0 (`J1266`) and GPU 1 (`J1267`) for concurrent 5-class `hetero_refine` (`2× intact + 3 decoys`).
  - Independent half-to-half reproducibility was extraordinary: **87.12%** intact (`864,869`) in `J1266` vs **87.00%** intact (`863,724`) in `J1267` (all 4 intact classes hit `6.26 Å` Nyquist, cross-job `r = 0.96–0.98`), stripping the remaining 256,971 borderline/micelle particles.
- **Unbinned Re-Extraction (`J1272`):** Merged all four intact classes (**1,728,593** particles) and re-extracted recentered full-resolution **`320 × 320 px` (`0.91 Å/px`, 291.2 Å box, float16)** particles → **1,717,399 extracted particles** (edge particles excluded; **1,714,174** retained after final alignment bounds).

---

## 4. Full-Complex Consensus Refinement, Controlled 50-Group BIS Ablation & Handedness Proof

- **Controlled Optics Ablation (`J1277` vs `J1278`, `figures/consensus_fsc_and_views.png`):**
  - **`J1277` (Primary Consensus `nonuniform_refine_new`, C1, 1,714,174 particles, 50-group BIS Global CTF [beam tilt, trefoil, spherical aberration, tetrafoil, anisotropic magnification] + per-particle defocus + scale min):** Achieved **`2.78 Å`** CryoSPARC GSFSC (`2.76 Å` phase-randomized auto-tight, `2.75–2.79 Å` `phenix.mtriage`, unmasked `3.03 Å`, **Guinier `B = −116.9 Å²`**, `cFAR = 0.65`, directional `2.53–2.97 Å`). Optics refinement revealed substantial 200 keV aberrations: beam tilt `|t|` median `0.143 mrad` (max `0.263 mrad`), `Cs` shifted `2.70 → 3.078 mm` (`+0.38 mm`), anisotropic magnification `0.40%`, and per-particle `Δdf` median `+92.6 Å`.
  - **`J1278` (Controlled Baseline, identical except optics & defocus OFF):** Reached `2.94 Å` GSFSC (unmasked `3.23 Å`, `B = −142.7 Å²`). The 50-group BIS optics + per-particle defocus refinement thus delivered a verified **`+0.16 Å` GSFSC**, **`+0.20 Å` unmasked FSC**, and **`+25.8 Å²` B-factor** gain.
- **Handedness Verification (`figures/consensus_handedness_check.png`):** Unanimous **7/7 independent α-helices** (3 G-protein + 4 MRGPRX2 7TM) proved `J1277` is **TRUE BIOLOGICAL RIGHT-HANDED** (Python mean `ΔCC = +0.251`; ChimeraX `fitmap` `0.72–0.75` vs Z-flip `0.34–0.51`). No Z-flip was needed.
- **Local Resolution (`J1301` & `J1360`, `figures/consensus_map_and_localres.png`):** Whole-complex median `2.45 Å` (`2.29 Å` in G-protein/scFv16 core), softening slightly in the MRGPRX2 7TM (`2.48 Å`) and EC cortistatin-14 pocket (`J1318` FSC `2.97 Å`, C14 cleft median `2.68 Å`) due to receptor–G-protein hinge flexibility — motivating receptor-focused local refinement.
- **Why full-dataset Reference-Based Motion Correction (RBMC) was skipped:** With 12,136 60-frame raw movies (multiple terabytes of I/O), RBMC carries a very high wall-time cost, whereas our 50-group BIS consensus and receptor-focused local refinements already reached `2.29 Å` in the G-protein core and `2.43–2.59 Å` local resolution inside the cortistatin-14 cleft (and Nyquist is `1.82 Å`).

---

## 5. Receptor-Focused Mask Engineering & Tight-Prior Local Refinement Breakthrough

- **Mask Engineering (`figures/mask_design_check.png`):**
  - **Dropped v1 masks (`J1313`/`J1316`):** Planar Z-cutoff caused 2,812 voxels of scFv16 density to bleed into the receptor mask, producing a `+2.29` edge spike in v1 local refinement (`J1315`).
  - **Kept zero-bleed curved v2 masks:** Constructed curved-cleft Euclidean-excluded **`J1362`** (`mask_receptor_refine_v2.mrc`, `505.4 kÅ³`, 0 G-protein/scFv16 bleed voxels) and **`J1363`** (`mask_gprotein_subtract_v2.mrc`, `416.3 kÅ³`, 99.76% G-protein/scFv16 coverage, 0 receptor voxels), plus micelle-free evaluation masks **`J1317`** (`130.0 kÅ³`, tight 7TM+ECLs+C14) and **`J1318`** (`78.3 kÅ³`, upper 7TM + EC cortistatin-14 pocket).
- **Pose-Diffusion Discovery & Tight-Prior Breakthrough (`figures/receptor_local_comparison.png`):**
  - **Dropped standard-prior (`5.0° / 3.0 Å`, `init_res = 8 Å`) local refinements (`J1364` unsubtracted; `J1368` from gold-standard half-map subtraction `J1365`):** Because the ~35 kDa receptor inside a micelle has low per-particle SNR, a `5°` rotational prior allowed Maxwell-Boltzmann (`χ_3`) pose diffusion (`~7.3° ≈ √2 × 5°`), **degrading** EC pocket `J1318` FSC from `2.97 Å` (`J1277`) to `3.11–3.22 Å`.
  - **Kept tight-prior (`2.0° / 1.5 Å`, `init_res = 6 Å`, `fulcrum = mask_center`) local refinements:**
    - **`J1380` (Primary — G-protein subtracted via `J1365`):** Improved EC pocket `J1318` FSC to **`2.89 Å`** (`phenix.mtriage 2.86 Å`), surgical C14 cleft `J1427` FSC to **`2.48 Å`**, C14 cleft local resolution (`J1389`) to **`2.59 Å` median (`P10 = 2.43 Å`)**, tight receptor `J1317` FSC `3.05 Å` (`mtriage 3.02 Å`), CryoSPARC auto-tight `3.04 Å` (`cFAR = 0.42`, spotless raw peak `0.716`).
    - **`J1386` (Companion — Unsubtracted):** Nearly identical (`J1318` **`2.87 Å`**, `mtriage 2.88 Å`, `J1427` **`2.48 Å`**, locres `J1402` C14 cleft median **`2.59 Å`**, `CC = 0.994` vs `J1380` inside C14 cleft). `J1380` was chosen as Primary due to **1.5× higher background-normalized SNR** (`125.3σ` vs `84.0σ` at `B = −80`), higher C14 backbone continuity (`0.485` vs `0.426`), and higher `cFAR` (`0.42` vs `0.39`).

---

## 6. Four-Way Cortistatin-14 Binding-Pocket Heterogeneity Proof

To test rigorously whether the dataset contains an apo subpopulation or multiple cortistatin-14 binding poses, we executed four complementary alignment-free analyses across both particle stacks (`J1380` subtracted & `J1386` unsubtracted), two filter resolutions (`4.0 Å` & `6.0 Å`), and two mask scales (`J1318` 78.3 kÅ³ EC pocket & **`J1427`** 9.61 kÅ³ surgical C14 cleft), each validated by **held-out gold-standard cross-class FSC** (`figures/class3d_pocket_states.png`, `figures/3dva_pocket_modes.png`):

1. **`J1403` (`class_3D`, K=8, PCA, 4.0 Å, `J1380` + `J1318`):** Uniform ~12.5% splits, all 8 classes strongly peptide-occupied (`Pep/TM = 1.033–1.130`), flat noise PCA spectrum (`16.7%..12.2%`), and held-out cross-class FSC (`J1423/J1425/J1426`) collapsed immediately past 3.81 Å (`ΔFSC ≈ 0.000` at 3.64 & 3.43 Å).
2. **`J1428` (`class_3D`, K=4, PCA, 6.0 Å, `J1386` + surgical `J1427` cleft):** Flat posteriors (`median ESS = 3.936 / 4.000`), all 4 classes strongly peptide-occupied; held-out cross-class FSC (`J1442` C0 vs `J1443` C2) collapsed past 6.0 Å (`ΔFSC = −0.0004` to `−0.0025`).
3. **`J1404` (`var_3D`, 3 modes, 4.0 Å, `J1386` + `J1318`, display `J1525`/`J1526`) & `J1429` (`var_3D`, 6.0 Å, display `J1508`/`J1509`):** Strictly unimodal Gaussian latent space (`Sarle's BC = 0.287–0.315` vs `0.333` Normal; bimodal threshold `> 0.555`), all 6 clusters peptide-occupied (`Pep/TM = 1.038–1.122`); Mode 0 3σ poles (`J1516`/`J1517`) showed only continuous sub-Ångström breathing (`|Δr| = 0.020 Å`, `ΔFSC = −0.003` to `−0.012`). Cross-method overlap was null (`Cramér's V = 0.063–0.076`).

- **Decision:** **ONE single, dominant, high-occupancy cortistatin-14 binding state.** We kept all **1,714,174** clean particles rather than artificially splitting noise-driven subsets.

---

## 7. Post-Processing, Anti-Hallucination Audit & Omission of Optional De Novo Modeling

- **B-Factor Sweep (`figures/bfactor_sweep_check.png`):** Tested `B = −60, −80, −95, −110 Å²` (FSC-weighted + smooth Butterworth falloff) on `J1380` & `J1386`. **`B = −80 Å²`** maximized C14 backbone continuity (`0.485`, dropping to `0.437` at `−95 Å²` due to fragmentation and negative ringing). Executed native CryoSPARC `sharpen` at optimal B-factor: **`J1528`** (`J1380`, `−80 Å²`), **`J1533`** (`J1386`, `−80 Å²`), **`J1534`** (`J1277`, `−90 Å²`).
- **Local Resolution Filtering (Primary Experimental Maps):** Executed CryoSPARC `local_filter`: **`J1527`** (`J1380`, `J1389` locres, `B = −85 Å²`), **`J1530`** (`J1386`, `J1402` locres, `B = −85 Å²`), **`J1531`** (`J1277`, `J1301` locres, `B = −90 Å²`). `J1527` preserves `2.4–2.6 Å` atomic-scale clarity in the cortistatin-14 cleft while smoothing peripheral `3.5–3.8 Å` flexible loops (`CC = 0.981` vs `J1528` inside `J1427`).
- **ML Post-Processing & Anti-Hallucination Audit (`figures/sharpening_comparison_pocket.png`, `figures/cortistatin14_pocket_hero.png`):**
  - **Kept `DeepEMhancer` (half-maps, `J1536`/`J1539`/`J1540`) strictly as auxiliary visual aids:** `J1536` (`J1380 highRes`) achieved `CC = 0.809` vs `B = −80` inside `J1427`, `FSC@4.0 Å = 0.900`, and **`99.8%`** of its top-10% C14 voxels lay `> +1.0σ` in `J1527` (`min = +0.89σ`; **`100.0%` `> +1.0σ`** in `B = −80`, `min = +1.19σ`) — demonstrating 1:1 feature fidelity with zero hallucinated peptide density.
  - **Dropped `EMReady` (`J1538`):** Exhibited lower pocket fidelity (`CC(J1318) = 0.688` vs `J1527`) and weak trough-bridging inside `J1427` (`7.5%` of top-10% ML voxels fell `< +1.0σ` in `J1527`, `min = −1.76σ`), so `EMReady` was excluded from deliverables.
- **Native CryoSPARC Validation (FSC) & Independent `phenix.mtriage` Cross-Validation:** Ran native CryoSPARC `validation` (`validate_do_noisesub=true`) across all three final maps covering the MRGPRX2 + cortistatin-14 receptor site (`J1317` micelle-free receptor+C14 mask: **`J1543`** on `J1380` = `3.04 Å` / `3.06 Å` corr, **`J1547`** on `J1277`, **`J1546`** on `J1386`; and `J1318` EC pocket mask: `J1542`, `J1544`, `J1545`, where CryoSPARC's automatic `FSC=0.8` randomization frequency intersects the internal-helix boundary of `J1318`, confirming why fixed lower-`k_rand` Chen-2013 curves and `phenix.mtriage` provide cleaner localized pocket estimates). Independent `phenix.mtriage` verification (`d99(half1) == d99(half2)` within `0.01 Å` by passing half-maps directly to avoid Phenix's full/half heuristic swap) confirmed `J1380` `J1318 = 2.86 Å`, `J1317 = 3.02 Å`, `J1277` global `2.75–2.79 Å`, and `J1386` `J1318 = 2.88 Å`. Standalone FSC plots (`fsc_J1380_curves.png`, `fsc_J1277_curves.png`, `fsc_J1386_curves.png`, `figures/fsc_curves_all_final_maps.png`), native CryoSPARC `.png`/`.txt`/`.xml` curves, phase-randomized `.csv`/EMDB `.xml` files, and auto-tight masks (`J1380_mask_fsc_auto.mrc`, `J1386_mask_fsc_auto.mrc`, `J1277_mask_fsc_auto.mrc`) are staged alongside every map.
- **Why Optional De Novo Atomic Modeling Was Omitted:** In this offline environment without PDB templates, AlphaFold/ModelAngelo weights, or interactive Coot GUI, de novo sequence-register assignment for a 7TM GPCR + cyclic 14-mer peptide carries an unacceptable risk of register errors. The delivered experimental (`J1527`, `J1528`, `J1531`, `J1530`) and validated companion (`J1536`) maps unambiguously resolve the cyclic cortistatin-14 peptide arch and bulky side-chain contacts in the MRGPRX2 orthosteric cleft at `2.43–2.59 Å` local resolution and fully satisfy the project objective.
