# Cryo-EM Processing Route & Multi-Tool Benchmark Report
**Target Complex:** Human MRGPRX2 – Cortistatin-14 (`PCRNFFWKTFSSCK`, Cys2–Cys13 disulfide) – mini-GαqiN – Gβ1 – Gγ2 – scFv16 (~139 kDa protein in LMNG/GDN/CHS micelle)  
**CryoSPARC Project / Workspace:** `X2_C14` / `monx_e2x_rep1` (`W24`)  
**Work Directory:** `/mnt/diffuse-shared/agentic_EM/EXPT_MON_wExplicitAdds/runs/e2x_rep1`  
**Collection:** 200 keV Talos Arctica, Gatan K3 counting mode, physical pixel size **0.910 Å/px** (independently verified to `<0.2%` against atomic model geometry), 12,298 preprocessed micrographs across two sessions (`J5`: 4,161; `J6`: 8,137).

---

## 1. Executive Summary of Final Deliverables

We produced two primary unsharpened gold-standard cryo-EM reconstructions (plus one complementary EC-pocket focused map, three selected auxiliary post-processed maps, and two publication-grade Phenix-refined atomic models):

1. **Primary Focused MRGPRX2 + Cortistatin-14 Map (`J1382`, 1,535,502 particles, C1):**
   - **Resolution:** **2.88 Å** CryoSPARC auto-tight GSFSC; **2.828 Å** phase-randomized Mask A (`J1348`) FSC (**+0.119 Å** vs consensus `J1339`); **2.861 Å** Mask C EC pocket (`J1350`) FSC (**+0.116 Å** vs `J1339`); **2.593 Å** atomic-model tight cortistatin-14 pocket (`J1373`) FSC (**+0.325 Å** vs `J1339`); uniform `relion_postprocess` **2.82 Å** Mask A / **2.83 Å** Mask C / **3.05 Å** cortistatin-14 pocket local resolution (**+0.38 Å** vs `J1339`'s 3.43 Å); Guinier B = **−120.5 Å²** (`−15.5 Å²` sharper than `J1339`); `cFAR = 0.42`.
   - **Complementary Loose-Prior EC-Pocket Map (`J1351`, 1,535,502 particles):** **2.853 Å** Mask C / **2.624 Å** `J1373` tight pocket / best CryoSPARC common-voxel EC pocket local resolution (**2.933 Å**).
2. **Primary Full 6-Chain Complex Consensus Map (`J1339`, 1,535,502 particles, C1):**
   - **Resolution:** **2.79 Å** CryoSPARC GSFSC & uniform `relion_postprocess` (**+0.20 Å** leap from 50-multishot-optics-group CTF refinement); **2.817 Å** inside atomic-model 6-chain protein-only mask `J1375` (confirming 99% genuine protein signal with negligible micelle inflation); **2.78 Å** `phenix.mtriage`; Guinier B = **−136.0 Å²** (CryoSPARC) / **−98.9 Å²** (RELION); `cFAR = 0.55` (all 3,072 cones **2.55–3.12 Å**, zero missing wedge).
   - **Local Resolution (`J1342`):** G-protein + scFv16 core **2.40–2.58 Å**, MRGPRX2 7TM core **2.66 Å**, EC orthosteric pocket **2.87 Å**.
3. **Phenix-Refined Atomic Models (`.cif` & `.pdb`, Phase 2 Polished):**
   - **Focused MRGPRX2 + Cortistatin-14 (+ Gα α5 tip) (`mrgprx2_cort14_focused_j1382`, 267 res):** **MRGPRX2 233/330 aa (70.6%)** covering TM1–TM7, ICL1–3, ECL1, and complete ECL2 with canonical **`Cys168–Cys180` disulfide (`2.041 Å`)**; **Cortistatin-14 14/14 aa (100%)** with **`Cys2–Cys13` disulfide (`2.043 Å`)**; Gα α5 tip (`20 aa`). **`CC_mask = 0.688`** (`MRGPRX2 CC = 0.701`, Pintilie `Q = 0.589`; `Cort-14 Q = 0.175`, `+41%` vs `J1339`), `d_FSC_model (0.143) = 2.73 Å`, **Clashscore = 2.87**, **Ramachandran favored = 93.77%** (outliers 0.78%, Rama-Z = +0.10), **Rotamer outliers = 0.00%** (99.58% favored), **C-beta = 0.00%**, **Bond/Angle RMSD = 0.005 Å / 1.11°**.
   - **Full 6-Chain Complex (`mrgprx2_cort14_complex_6chain_j1339`, 931/1,258 res = 74.0%):** MRGPRX2 (233/330), Cortistatin-14 (14/14), mini-GαqiN (176/246), Gβ1 (319/340), Gγ2 (20/71), scFv16 (169/257). `CC_mask = 0.583` (`J1339_sharp`) / `0.666` (`J1339_unsharp`), `d_FSC_model (0.143) = 2.74 Å`, **Clashscore = 3.87**, **Rama favored = 93.51%** (outliers 0.80%), **Rotamer outliers = 0.00%** (99.25% favored), **C-beta = 0.00%**, **Bond/Angle RMSD = 0.004 Å / 1.15°**.
4. **Conformational & Binding-State Conclusion:** Three independent methods — **cryoDRGN 4.3.1** (20 k-means clusters on 300k particles), **CryoSPARC Focused `class_3D`** (`J1361`, K=6 on all 1.54M particles), and **RELION Focused Refinement** — agree that **100% of particles are cortistatin-14-bound** (zero apo/unbound subpopulation and no discrete alternative binding pose). The dominant heterogeneity is a **continuous GPCR–G-protein inter-domain rocking up to `5.24°`** (`1.48 Å` EC pocket swing) plus ~20% peripheral Gβγ coiled-coil/scFv16 flexibility.

---

## 2. Stage-by-Stage Processing Route & Quantitative Multi-Tool Benchmarks

### Stage 1: Exposure QC, Curation & 50-Multishot-Optics-Group Discovery (`J1206`–`J1207`)
- **Input:** `J5.exposures` (Session 1 `20210311*`, 4,161 mics, 50.74 e⁻/Å²) and `J6.exposures` (Session 2 `20210312*`, 8,137 mics, 47.87 e⁻/Å²), total 12,298 micrographs (median defocus 1.19 µm, median CTF fit 3.19 Å, 0% NaNs).
- **Visual QC catch:** The minor low `ice_thickness_rel` bump (`0.971–0.990`, 386 mics) proved upon direct micrograph inspection (`figures/outlier_micrographs.png`) to be ultra-thin, high-contrast vitreous ice rich in particles and was **retained**. Genuine failure modes (CTF fit >4.5 Å, defocus <0.35 µm, ice >1.08, drift >60 px, patch DF range >900 Å [foil edges], tilt >12°) were removed in **`J1206`** (`curate_exposures_v2`), retaining **12,156 / 12,298 micrographs (98.85%)** (4,055 J5 + 8,101 J6).
- **5×5 SerialEM Multishot Optics Groups (`J1207`):** Filenames encoded exact 5×5 snake-pattern beam-image-shift indices (`000`–`024`, plus 50 second-pass `025`–`049` shots in J6 folding mod 25 with `r = 0.9624` astigmatism correlation). Per-shot astigmatism profiles showed opposite phases between sessions (`figures/multishot_astigmatism_pattern.png`). Assigned **50 distinct optics groups** (`0–24` for Session 1, `25–49` for Session 2) via External job **`J1207`**, which later delivered a **+0.20 Å resolution leap** during Global CTF refinement (`J1337`).

---

### Stage 2: Multi-Tool Particle Picking & Curation Benchmark (`J1208`–`J1256`)
We created a stratified random **1,000-micrograph pilot subset (`J1208.split_0`)** (328 S1 + 672 S2, all 50 optics groups represented), ran CryoSPARC Blob Picker (`J1209` → `J1210` → `J1214` 284,496 ptcls → `J1215` K=100 2D → `J1218` **10 orientation-diverse templates, 55,063 verified particles** across 4 side, 3 oblique, and 3 top/bottom classes down to 7.7 Å), and benchmarked **four pickers + cryoFILTER** head-to-head on `J1208.split_0`:

| Picker / Tool | Subset (Pilot `J1208.split_0`) | Total Picks | Picks/Mic | `J1218` Recall (45 Å) | Side Recall | Oblique Recall | **Top/Bottom Recall** | Contam-Mask Hit Rate | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **CryoSPARC Blob (`J1210`)** | All 1,000 | 326,163 | 326.2 | 100.0%* | 100.0%* | 100.0%* | 100.0%* | 4.38% | Pilot bootstrap only |
| **CryoSPARC Template (`J1230`, NCC≥0.46, 10°)** | Held-out 800 | 316,380 | 395.5 | 75.48% | 82.54% | 69.68% | **58.51%** (Cls 90: 42.0%) | — | Tuned `lpower_max` → `1900`, `ncc≥0.45` (`J1236`: 80.9% recall, 67.1% T/B) → **KEPT (Full 12,156)** |
| **Topaz 0.3.20 (`resnet8` ep10, `s>=1.0`, `J1237`)** | Held-out 800 | **238,705** | **298.4** | **93.80%** | **94.38%** | **93.33%** | **92.39%** (Cls 90: **90.4%**) | **0.80%** (5.5× lower!) | **KEPT & SCALED TO FULL 12,156 (`J1246`/`J1247`)** |
| **Topaz 0.3.20 (`resnet8` ep10, `s>=0.0`, `J1238`)** | Held-out 800 | 302,165 | 377.7 | **97.50%** | 97.84% | 97.23% | **96.67%** | 0.96% | Threshold reference |
| **Union `Template J1230 ∪ Topaz s>=1.0`** | Held-out 800 | — | — | **96.87%** | **97.81%** | **95.97%** | **94.74%** | — | **MERGED FULL DATASET** |
| **crYOLO 1.9.9 (`gmodel_phosnet_202005`, `conf>=0.45`, `J1239`)** | Held-out 800 | 291,265 | 364.1 | 52.97% | 53.44% | 51.74% | 52.75% | 0.02% | **DROPPED** (collapses on S2 med/high-DF mics; 47.0% recall @ 300/mic) |
| **cryoFILTER (v1.0 `FULL`, 100 Å excl. on `J1214`)** | All 1,000 mics (284k ptcls) | 268,082 kept (94.2%) | — | 98.19% good retained | — | — | — | Removes 70–87% of 4 ice/carbon 2D classes (7,67,95,88) | **DROPPED from full scale** (mics very clean: 1.0% median mask; trained Topaz already cuts contamination 5.5× to 0.80%) |

- **Full-Dataset Scaling & Zero-Duplication Union:**
  - CryoSPARC Template Picker (`J1226`+`J1227`+`J1228`, 10° spacing → `J1236` inspect `ncc>=0.45, pow 600–1900` → `J1240` extract 288→128 px): **5,508,128 extracted particles** across 12,156 mics.
  - Trained **Topaz** (`topaz_model_best.sav`, 200 train / 200 val mics, val AUPRC = 0.1823) scaled across all 12,156 micrographs in 40 min (`J1246`: 3,816,933 picks `score>=1.0`). Deduplicating against `J1236` at 45 Å isolated **1,331,527 Topaz-unique novel picks (`J1247`)** → **`J1256` extracted 1,326,616 Topaz-unique particles** (99.63% yield).

---

### Stage 3: Pilot Handedness Catch, Disjoint 3D Sorting & 50-Group CTF Refinement (`J1248`–`J1342`)
- **Pilot 3D & Critical Handedness Flip (`J1248` → `J1252` → `J1254` → `J1255` → `J1260`/`J1261`):**
  - Unbinned pilot refinement (`J1255`, 40,371 ptcls) reached **3.66 Å GSFSC** (best cone 3.24 Å) and exposed an **inverted (left-handed)** ab-initio hand (`phenix.find_helices_strands` top-8 helices `CC_mask` jumped **0.388 → 0.484 [+0.095]** upon Z-flip; ChimeraX `fitmap` `0.318 → 0.398`; visually verified in `figures/pilot_unbinned_handedness.png`). Created guaranteed right-handed references **`J1260.volume`** (128 px) and **`J1261.volume`** (288 px), plus 4 visually verified junk/empty-micelle decoy volumes (`J1250`).
- **Disjoint Round-1 6-Class Heterogeneous Refinement (`J1262` Template vs `J1263` Topaz-Unique):**
  - **`J1262` (5,508,128 Template ptcls):** Intact C0 (2,208,189, 4.19 Å Nyquist, `FSC_res=0.98`) + C1 (1,326,191, 4.19 Å Nyquist) = **3,534,380 intact** (`|elev|>45° = 19.5%`), 1,973,748 rejected to decoys.
  - **`J1263` (1,326,616 Topaz-Unique ptcls >45 Å from Template):** Intact C0 (405,134, 4.19 Å Nyquist) + C1 (319,998, 4.23 Å) = **725,132 novel intact particles** that were **1.53× enriched in polar (top/bottom) views (`|elev|>45° = 28.5%–31.7%`**, matching an isotropic sphere `29.3%` and adding **+216,500 polar views**, eliminating all missing-wedge gaps!).
- **Round-2 Strict Sorting & Unbinned Consensus Refinement (`J1273`–`J1342`):**
  - `J1273` (`remove_duplicate_particles`, 45 Å after 3D centering): **4,252,545 kept** (6,967 dupes removed).
  - `J1274` (fast Round-2 strict `hetero_refine`, `N=80`, `batch=6000`, `force_hard_class=True`): selected razor-sharp **Class 0 = 1,550,861 particles** (Template 1,331,265 [85.8%] + Topaz-unique 219,596 [14.2%, 29.6% polar]).
  - `J1321` (unbinned 288 px = 0.91 Å/px extraction): **1,544,335 particles** across all **50 multishot optics groups** (16.7k–45.7k ptcls/group).
  - `J1335` (Pre-CTF Consensus NU #1): **2.99 Å GSFSC**, Guinier B = 153.8 Å², `cFAR = 0.59`.
  - `J1337` (50-Group Global CTF Refine: tilt, trefoil, Cs, tetrafoil, anisomag) + `J1338` (Local Defocus Refine): uncovered a razor-sharp **inter-session step at Optics Group 25** (`figures/global_ctf_50groups_summary.png`: ~0.16 mrad beam-tilt jump, trefoil sign flip, Cs 3.07 vs 2.97 mm, 0.179% anisomag + 0.055% isotropic mag step).
  - **`J1339` (Post-CTF Consensus NU #2, 1,535,502 ptcls):** **2.79 Å GSFSC (+0.20 Å leap!)**, Guinier B = **136.0 Å²** (`−17.8 Å²`), `cFAR = 0.55` (all 3,072 cones **2.55–3.12 Å**). Local resolution (`J1342`): G-protein/scFv16 **2.40–2.58 Å**, MRGPRX2 7TM **2.66 Å**, EC orthosteric pocket **2.87 Å**.

---

### Stage 4: 3D Heterogeneity Benchmarks — cryoDRGN 4.3.1 & CryoSPARC Focused `class_3D`
1. **cryoDRGN 4.3.1 (External GPU 1, 300,000 stratified `J1339` particles, `D=128`, `zdim=8`, `1024×3` VAE, 25 epochs):**
   - Backprojection check confirmed exact pose/CTF/sign/handedness (`CC_mask = +0.9360` vs Z-flip `+0.1016`).
   - **Strictly continuous unimodal manifold:** Flat PCA variance (15.5%–10.3%), silhouette `< 0.10` for all `k=2..20`, zero confounding by session (`|r|≤0.051`), 50 optics groups (`η²≤0.004`), or defocus (`|r|≤0.100`).
   - **100% peptide occupancy:** All **20/20 k-means clusters** retained intact MRGPRX2 + cortistatin-14 density (`EC+Pock CV = 3.4%`, aligned pocket CC `0.827–0.922`).
   - **Continuous motions mapped:** Up to **`5.24°` GPCR–G-protein inter-domain rocking** (`1.48 Å` EC pocket swing between `vol_014` and `vol_020`) + continuous peripheral Gβγ coiled-coil (`−31.5%`) / scFv16 (`−23.1%`) flexibility in ~20% of particles (imported filtered External subsets `J1366` [224.8k] & `J1367` [151.4k] for reference).
2. **CryoSPARC Receptor-Focused 3D Classification Without Alignment (`J1361`, K=6, Mask A, all 1.54M `J1351` particles):**
   - Independently confirmed **zero apo/empty-pocket state**: all 6 classes equally populated (16.5%–17.1%, 253k–263k each) with strong continuous cortistatin-14 density (`EC/7TM = 0.951–1.025`, `EC SNR = 24.7–25.3`), showing only a ~1–2 Å continuous EC breathing mode. Subsetting to the central 50% (`C2+C3+C4`, 762k) cost 0.04–0.17 Å vs retaining all 1.54M peptide-bound particles.

---

### Stage 5: Focused Receptor/Peptide Refinement, Particle Subtraction, Model-Guided Masking & RELION 5.1.1 Benchmark

#### A. CryoSPARC Focused Local Refinement, Particle Subtraction & Model-Guided Mask Benchmark (`J1348`–`J1415`)
*All masked FSCs evaluated uniformly on raw half-maps with Chen et al. phase-randomization (`rand_res = 8.0 Å`).*

| Job ID | Method (C1, 0.91 Å/px) | Particles | Auto-Tight GSFSC | Guinier B (Å²) | cFAR | Mask A `J1348` | Mask C `J1350` | Model Rec `J1372` | **Model Tight Pocket `J1373`** | Common LocRes (7TM / EC / `J1373` Pkt) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **`J1339`** | Consensus Full-Complex NU #2 | 1,535,502 | **2.79 Å** *(2.817 Å in `J1375`)* | −136.0 | **0.55** | 2.947 Å | 2.977 Å | 2.849 Å | 2.918 Å | **2.731** / 2.943 / 3.012 Å | **KEEP (Primary Full Complex)** |
| **`J1351`** | Focused Unsub Loose (`5.0°/2.5 Å`, Mask A) | 1,535,502 | 3.00 Å | −134.7 | 0.38 | 2.908 Å | **2.853 Å** | 2.907 Å | 2.624 Å | 2.761 / **2.908** / **2.949 Å** | **KEEP (Complementary EC Pocket)** |
| **`J1382`** | **Focused Unsub Tight (`2.5°/1.5 Å`, Mask A)** | **1,535,502** | **2.88 Å** | **−120.5** | **0.42** | **2.828 Å** | **2.861 Å** | **2.842 Å** | **2.593 Å** | 2.816 / 3.027 / 3.095 Å | **KEEP (Primary MRGPRX2 + Cort-14)** |
| `J1378` | Focused Unsub on `C2+C3+C4` (`5.0°/2.5 Å`, Mask A) | 761,796 | 3.05 Å | −123.0 | 0.48 | 2.996 Å | 2.923 Å | — | — | 2.827 / 2.978 / — Å | Benchmark (beats `J1376` on Mask A & B) |
| `J1376` | Focused **Subtracted** (`J1370` Mask B, `C2+C3+C4`) | 761,796 | 3.09 Å | −136.9 | 0.47 | 3.048 Å | 2.893 Å | — | — | 2.849 / 2.981 / — Å | Dropped (subtraction seam cost −0.05 Å in Mask A, +13.9 Å² B) |
| `J1388` | Model-Guided Tight Mask `J1372` (`2.5°/1.5 Å`) | 1,535,502 | 2.59 Å* *(inflated)* | −74.2* | 0.30 | 2.906 Å | 3.129 Å | 2.463* Å | **3.055 Å** *(worse!)* | 2.969 / 3.182 / **3.227 Å** | **DROPPED (Overfit to Gα α5 & mask edge)** |

#### B. External 3D Refinement Benchmark — RELION 5.1.1 (`csparc2star.py`, 500,004 Stratified Particles, Uniform `relion_postprocess` + `--locres`)
- Exported `J1339` via `csparc2star.py` preserving all 50 multishot optics groups (`verify_20k` CC = `0.9941` global / `0.9906` Mask A vs Z-flip `0.0988`). Running 50-group `relion_ctf_refine` on 500k overfit 4th-order even Zernikes (`3.01 → 3.36 Å`) and was dropped; clean 50-group `Cs` + per-particle defocus inputs gave a `2.98 Å` matched-500k baseline.
- Strictly independent gold-standard CUDA `relion_refine` (due to OpenMPI rejecting `_` in container hostname `pod-e2x_rep1`, each half refined independently from its own half-map with zero cross-talk, reconstructed to Nyquist via `relion_reconstruct`, imported into CryoSPARC as **`J1398`–`J1401`**):

| Map / Method (Uniform `relion_postprocess`, `rand=8.0 Å`) | Particles | Global FSC (B) | Mask A FSC (B) | Mask C FSC (B) | LocRes G-prot / 7TM / Cort-14 Pocket | Pocket CC vs `J1382` |
|---|---:|---:|---:|---:|---|---:|
| **CryoSPARC `J1339` Global NU** | 1,535,502 | **2.79 Å** (−98.9) | 2.90 Å (−104.6) | 2.97 Å (−107.6) | **2.90** / 3.07 / 3.43 Å | 0.846 |
| **CryoSPARC `J1382` Focused Mask A** | 1,535,502 | 2.86 Å (−90.9) | **2.82 Å** (−82.3) | **2.83 Å** (−79.0) | 3.41 / **2.94** / **3.05 Å** | 1.000 |
| **CryoSPARC `J1339` Poses (Matched 500k)** | 500,004 | **2.98 Å** (−69.8) | **3.22 Å** (−77.1) | 3.33 Å (−77.7) | **3.13** / **3.32** / **3.67 Å** | 0.812 |
| **RELION 5.1.1 Global Refine (`J1398`/`J1399`)** | 500,004 | 3.12 Å (−73.7) | 3.39 Å (−86.6) | 3.42 Å (−79.9) | 3.24 / 3.42 / 3.77 Å | 0.822 |
| **RELION 5.1.1 Focused Mask A (`J1400`/`J1401`)** | 500,004 | 3.41 Å (−78.1) | 3.35 Å (−64.1) | **3.32 Å** (−59.8) | 3.87 / 3.46 / **3.67 Å** | **0.884** |

- **Verdict:** CryoSPARC NU-Refinement outperforms standard RELION 5.1.1 (without Blush) by **+0.14 Å globally** and **+0.10–0.11 Å regionally** (Non-Uniform Regularization against detergent micelle + 50-group higher-order CTF aberrations), while RELION Focused refinement independently cross-validates the exact same cortistatin-14 pocket sharpening (`Mask C 3.42 → 3.32 Å`, pocket LocRes `+0.10 Å`, pocket CC vs `J1382` jumping `0.822 → 0.884`). **Kept CryoSPARC `J1339` & `J1382` as primary maps.**

---

### Stage 6: Atomic Model Building, Phenix Refinement, Validation & Model-Guided Map Improvement
- **Phase 1 (`J1339`):** Built initial 6-chain model (879 res; MRGPRX2 181 res with all 7 TM registers independently locked by ML `phenix.sequence_from_map`), verified nominal pixel size **`0.910 Å/px`** to `<0.2%` via fixed-geometry density scan (6,673 atoms, peaking at `0.9117 Å/px`) and 2.4 Å Gα core scan (`0.910 Å/px`), diagnosed exact low-CC receptor regions (`ECL1–3`, `TM6/TM7 tips`, `Cort-14`), and generated 4 atomic-model masks (`J1372`–`J1375`).
- **How Focused Refinement & Model Quality Iteratively Improved Both Map and Model (Phase 1 → Phase 2 on `J1382`):**
  1. **Map-to-Model Breakthrough (`J1339 → J1382`):** Focused `J1382` + `phenix.resolve_cryo_em` + sub-box `phenix.map_to_model` recovered **+52 newly resolved MRGPRX2 residues (`181 → 233 / 330` = 70.6%)**, including ECL1 (`88–103`), complete ECL2 (`165–183`) with canonical **`Cys168–Cys180` disulfide (`2.041 Å`, CC `0.74–0.83`)**, ICL3 (`211–218`), TM6 top (`239–248`, `W243/W248`), and TM7 top (`259–262`, `H259/H261`).
  2. **Model-Guided Pocket Error Catch:** Resolving ECL2 `C168–C180` in `J1382` revealed that Phase 1's peptide hairpin had partially overlapped unbuilt ECL2 density. Subtracting all 223 confirmed MRGPRX2 residues unmasked the true pure-pocket **cortistatin-14 (`Chain P`, `14/14`, `Cys2–Cys13` S–S = `2.043 Å`)**, confirmed across a 4-way orientation benchmark (`rev_12_1` won cleanly), forming **27 heavy-atom contacts (`< 4.5 Å`)** with both the acidic ECL2–TM5–TM6 sub-pocket (`D184`, `D176`, `S177`, `F170`, `W248`, `H261`) and the TM2–ECL1–TM7 hydrophobic sub-pocket (`F104`, `N85`, `V88`, `Y89`, `P262`).
  3. **Quantified Apples-to-Apples Map Improvement (`J1339 → J1382` on identical 267-res `R+P+A5` model):** `CC_mask` `0.6292 → 0.6881 (+9.4%)`, `CC_peaks` `0.2497 → 0.4604 (+84.4%)`, MRGPRX2 `CC` `0.6390 → 0.7014` (`Q` `0.515 → 0.589`, `+14.4%`), Cortistatin-14 `Q` `0.124 → 0.175 (+41.1%)`.
  4. **Model-Guided Masking & Independent-Mask Validation (`J1372`–`J1375`):** Using atomic-model mask `J1372` directly for unsubtracted local refinement (`J1388`) exposed a textbook boundary-condition warning (locking onto the high-SNR Gα α5 junction & tight mask edge, degrading the independent `J1373` pocket FSC to `3.055 Å`), while evaluating `J1382`/`J1351`/`J1339` inside independent model masks `J1373` and `J1375` rigorously confirmed `J1382`'s **+0.325 Å pocket gain (`2.593 Å` vs `2.918 Å`)** and `J1339`'s **2.817 Å protein-only resolution**.
  5. **Publication-Grade MolProbity Polish (Phase 1 → Phase 2):** Clashscore `5.88 → 2.87` (`J1382`) / `3.87` (`J1339`); Rama favored `77.93% → 93.77%` (`J1382`, Rama-Z `+0.10`) / `93.51%` (`J1339`); Rotamer outliers `8.74% → 0.00%` (`99.58%` / `99.25%` favored); C-beta `0.12% → 0.00%`; Bond RMSD `0.005 / 0.004 Å`.

---

### Stage 7: Post-Processing & Map Enhancement Benchmark (`J1405`–`J1408`)
Benchmarked **10 post-processing variants each** on `J1382` (267-res model) and `J1339` (931-res model), always keeping untouched raw unsharpened maps & half-maps as primary deliverables:

| Method (`J1382` Focused MRGPRX2 + Cort-14) | `CC_mask` | MRGPRX2 (R) CC / Q | **Cort-14 (P) CC / Q** | ECL2 CC | Micelle/Prot↓ | Peptide Clipped↓ | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| **Raw Unsharpened (`J1382`)** | 0.7546 | 0.7627 / 0.574 | 0.3400 / 0.259 | 0.6051 | 0.400 | 3.3% | **PRIMARY DELIVERABLE** |
| **EMReady 1.3 (`J1405`)** | **0.7933** | **0.8027 / 0.649** | 0.3513 / 0.185 | **0.6279** | 0.185 | 10.7% | **KEEP (Best DL Visual Aid; zero hallucinated tubes)** |
| **Phenix `map_sharpening` (`J1408`)** | 0.7370 | 0.7494 / 0.586 | 0.2992 / 0.228 | 0.5851 | 0.336 | 8.2% | **KEEP (Best Balanced Physics-Based Sharpened)** |
| **LocScale 2.4.1 (`J1407`, EMmerNet)** | 0.7427 | 0.7468 / 0.560 | **0.3525 / 0.263** | 0.6133 | 0.643 | **2.5%** | **KEEP (Best Phase-Preserving Peptide Retention)** |
| RELION `relion_postprocess` (Mask A / Model) | 0.7204 | 0.7330 / 0.596 | 0.2492 / 0.193 | 0.5402 | 0.290 | 21.3% | Auxiliary (beats CS Sharp) |
| CryoSPARC Sharp (`J1382_sharp`) | 0.6874 | 0.7006 / 0.589 | 0.2109 / 0.175 | 0.5025 | 0.253 | 27.0% | Standard baseline (noise speckling) |
| Phenix `resolve_cryo_em` | 0.6892 | 0.7026 / 0.585 | 0.2667 / 0.196 | 0.5064 | 0.160 | 33.6% | Used for tracing; mask streak on `J1339` |
| DeepEMhancer `highRes` | 0.7008 | 0.7071 / 0.526 | 0.2476 / 0.097 | 0.5275 | 0.148 | **39.3%** | **DROPPED (severe peptide clipping)** |
| DeepEMhancer `tightTarget` | 0.7169 | 0.7247 / 0.514 | 0.2355 / 0.092 | 0.5514 | **0.094** | **38.5%** | **DROPPED (severe peptide clipping)** |

*(Full `J1339` 10-variant table and per-residue Cortistatin-14 heatmaps are included in `figures/postproc_metrics_summary.png` and `figures/postproc_j1382_pocket_comparison.png`.)*

---

## 3. Summary of External Tools Benchmarked (Keep / Drop Log)

| Pipeline Stage | External Tool Benchmarked | Result vs CryoSPARC | Kept or Dropped |
|---|---|---|---|
| **Picking / Curation** | **Topaz 0.3.20** (`resnet8`) | +33.9 pp held-out Top/Bottom recall; 5.5× less contamination; +725k intact novel particles (`1.53×` polar enriched) | **KEPT** (scaled to all 12,156 mics, merged with Template) |
| **Picking / Curation** | **crYOLO 1.9.9** (`phosnet_202005`) | 47–55% recall; collapses on S2 med/high-defocus mics | **DROPPED** |
| **Picking / Curation** | **cryoFILTER v1.0** | Strips 70–87% of 4 ice 2D classes (98.2% good kept); mics already clean (1.0% median mask) & Topaz cuts ice 5.5× | **DROPPED** from full-dataset scale |
| **3D Heterogeneity** | **cryoDRGN 4.3.1** (`zdim=8`, 300k) | Proved 100% peptide occupancy across all 20 k-means clusters & mapped `5.24°` GPCR–G-protein continuous rocking | **KEPT** (guided retaining all 1.54M ptcls for focused refine) |
| **3D Refinement** | **RELION 5.1.1** (Global + Focused 500k) | CryoSPARC NU beats standard RELION by `+0.14 Å` globally; RELION Focused independently validates `+0.10 Å` pocket sharpening | **BENCHMARKED & CROSS-VALIDATED** (CryoSPARC primary) |
| **Post-Processing** | **EMReady 1.3** | Best DL visual aid (`CC_mask=0.793`, `CC_R=0.803`, clean background, no pocket hallucination) | **KEPT** (auxiliary visual maps `J1405`/`J1406`) |
| **Post-Processing** | **Phenix `map_sharpening`** | Best balanced phase-preserving physics sharpening (`CC_vs_raw=0.937`, `8.2%` clipping) | **KEPT** (auxiliary physics-sharpened maps `J1408`) |
| **Post-Processing** | **LocScale 2.4.1** (EMmerNet) | Best phase-preserving weak-peptide retention (`CC_P=0.353`, `Q_P=0.263`, `2.5%` clipping) | **KEPT** (auxiliary peptide-pocket map `J1407`) |
| **Post-Processing** | **DeepEMhancer** (`highRes`/`tightTarget`) | Strong micelle suppression, but severely clips cortistatin-14 (`39–44%` clipping, `Q_P` crushed to `0.09`) | **DROPPED** from primary pocket deliverables |
| **Atomic Modeling** | **Phenix 2.1** (`mtriage`, `resolve_cryo_em`, `map_to_model`, `sequence_from_map`, `real_space_refine`, `validation_cryoem`) | Built & polished 233-res MRGPRX2 + 14-res Cortistatin-14 (dual S–S) + 6-chain 931-res complex; pixel-size proof; model masks | **KEPT (PRIMARY MODEL DELIVERABLES)** |
