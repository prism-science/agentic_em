# Processing Notebook: MRGPRX2–cortistatin-14–mini-GαqiN–Gβ1γ2–scFv16

**Project:** CryoSPARC `X2_C14`  
**Workspace:** `monx_e2x_rep1` (W24)  
**Server Work Dir:** `/mnt/diffuse-shared/agentic_EM/EXPT_MON_wExplicitAdds/runs/e2x_rep1`  
**Hardware:** 2 × NVIDIA H200 (141 GB), 24 CPU cores, 240 GiB RAM  

## 1. Sample & Dataset Overview
- **Complex (6 chains, ~139 kDa protein + LMNG/GDN/CHS micelle):**
  1. `MRGPRX2` (330 aa, ~37 kDa; N-terminal BRIL cleaved by PreScission, deglycosylated with PNGase F)
  2. `cortistatin-14` (`PCRNFFWKTFSSCK`, 14 aa, ~1.7 kDa; disulfide bond Cys2–Cys13)
  3. `mini-GαqiN` chimera (245 aa, ~28 kDa, nucleotide-free)
  4. `Gβ1` (340 aa, ~37 kDa)
  5. `Gγ2` (71 aa, ~8 kDa)
  6. `scFv16` (249 aa, ~27 kDa)
- **Primary Objective:** Maximize map quality and interpretability at the cortistatin-14 peptide and MRGPRX2 orthosteric binding pocket, separate any distinct conformational/binding states, build and Phenix-refine an atomic model (at least MRGPRX2 + cortistatin-14, ideally full 6-chain complex), use model quality to guide map improvement, and benchmark external tools across picking/curation, 3D heterogeneity, 3D refinement, post-processing, and atomic modeling.
- **Collection parameters:** 200 keV Talos Arctica, Gatan K3 counting mode, physical pixel size **0.91 Å**, Cs 2.7 mm, 60 subframes, total dose ~48–51 e⁻/Å².
- **Preprocessing (`W1` — read-only):**
  - Session 1 (`20210311*`, gain `CountRef_20210311_109_000.mrc`, dose 50.74 e⁻/Å²): `J1` (import, 4,161 movies) → `J3` (patch motion, 4,161 mics) → `J5` (patch CTF, 4,161 exposures).
  - Session 2 (`20210312*`, gain `CountRef_20210312_96-1_000.mrc`, dose 47.87 e⁻/Å²): `J2` (import, 8,138 movies) → `J4` (patch motion, 8,137 mics; 1 failed) → `J6` (patch CTF, 8,137 exposures).
  - Combined total: **12,298** CTF-estimated micrographs.

## 2. Specialist Roster & Plan
- `task-specialist-01`: Exposure QC, CTF/motion diagnostics, micrograph inspection, and exposure curation.
- (Additional specialists will be assigned per stage as work progresses.)

## 3. Chronological Log

### Stage 1: Exposure QC & Curation (`task-specialist-01`)
- Created workspace `monx_e2x_rep1` (`W24`).
- Inspected `J5.exposures` (4,161; `exp_group_id=0`) and `J6.exposures` (8,137; `exp_group_id=1`), total 12,298 micrographs, 0% NaNs.
  - Combined medians: defocus 1.19 µm (IQR 0.95–1.44 µm), astigmatism 171 Å, CTF fit 3.19 Å (99% < 3.65 Å), ice thickness rel 1.001, total rigid motion 11.0 px (J5 med 14.0 px vs J6 med 9.8 px), patch DF range 264 Å, tilt 2.83°.
  - Visual inspection (`qc/sample_micrographs.png`, `qc/outlier_micrographs.png`) confirmed that the minor low `ice_thickness_rel` bump (`0.971–0.990`, 386 mics) consists of super-clean, thin-ice micrographs rich in high-contrast particles — kept!
  - Confirmed genuine outliers: poor CTF fit (>4.5 Å), very low defocus (<0.35 µm), high ice (>1.08), extreme drift (>60 px), high patch DF range (>900 Å = foil/carbon edges), and high tilt (>12° = failed plane fits).
- **`J1206` (`curate_exposures_v2`)**: Curated `J5+J6` with thresholds CTF fit ≤4.5 Å, defocus 0.35–2.50 µm, astigmatism ≤800 Å, ice rel 0.90–1.08, total motion ≤60 px, DF range ≤900 Å, tilt ≤12° → **12,156 accepted** (4,055 J5 + 8,101 J6; 98.85%), 142 rejected.
- **Multishot Optics Group Discovery (`qc/multishot_astigmatism_pattern.png`)**: Filenames encode exact 5×5 SerialEM snake-pattern multishot positions (`000`–`024`, plus 50 second-pass `025`–`049` in J6 folding mod 25 with `r = 0.9624` astigmatism correlation). Session 1 and Session 2 show distinct, opposite-phase per-shot astigmatism profiles.
- **`J1207` (External job)**: Assigned **50 multishot optics groups** (`0–24` for Session 1, `25–49` for Session 2) to all 12,156 curated exposures (`J1207.exposures`). Verified visually via all 4 diagnostic plots.

### Stage 2: Multi-Tool Particle Picking & Initial Curation (In Progress)
- **Pilot 1,000-micrograph CryoSPARC Blob Picking & 2D (`task-specialist-02`):**
  - `J1208` (`exposure_sets`): random 1,000-micrograph pilot subset of `J1207.exposures` (328 J5 + 672 J6, all 50/50 optics groups represented, defocus 0.38–2.33 µm, med 1.18 µm).
  - `J1209` (`blob_picker_gpu`, 90–150 Å circular+elliptical, min_dist 0.5): 1,498,741 raw picks (no enrichment on K3 horizontal seam: 3.99% vs 4.00% uniform).
  - `J1210` (`inspect_picks_v2`, calibrated NCC ≥ 0.41, calibrated Power 450–1200): 326,163 picks (326.2/mic across 1,000/1,000 mics; verified via `picking/blob_picks_overlay.png`).
  - `J1214` (`extract_micrographs_multi`, box 288 px → bin 128 px = 2.0475 Å/px, f16): 284,496 particles.
  - `J1215` (`class_2D_new`, K=100, mask 160/180 Å): 284,125 particles (371 duplicates removed). Visual inspection (`picking/pilot_blob_2d_classes.png`) shows crisp GPCR–G-protein–scFv16 complexes with resolved TM helices inside the micelle, Gβ propeller, Gα, and scFv16 down to 7.7 Å!
  - `J1218` (`select_2D`): selected **10 diverse classes** (`6,26,47,51,54,56,65,73,84,90`) = **55,063 verified particles** (~55.1/mic on 999/1,000 mics): 4 crisp side views (61.2%), 3 oblique/tilted views (20.2%), and 3 top/bottom views (18.7%).
- **Parallel Multi-Tool Scaling & Benchmark Results:**
  - **CryoSPARC Template Picker (`task-specialist-02`):**
    - Killed `J1219` (5° sampling was ~6.5 hr on 1 GPU) and switched to `angular_spacing_deg=10` (11.3 Å arc at 65 Å radius < 20 Å lowpass Nyquist; **6× faster**, 0.31 s/mic).
    - `J1226` (`template_picker_gpu` on `J1208.split_0`, 1,000 pilot mics): 5m 13s, 1,072,605 raw picks.
    - `J1230` (`inspect_picks_v2`, cal NCC ≥ 0.46, cal Pow 650–1550): 405,354 picks (405.4/mic); **75.59%** recall of `J1218` @50 Å (82.7% side, 69.7% oblique, 58.7% top/bottom). Visual inspection of `picking/template_picks_overlay.png` caught `lpower_max=1550` clipping clean S2 high-defocus particles → raised to `1900` (with `ncc≥0.45`) for full dataset!
    - `J1225` (split remainder 11,156 mics → 2×5,578), `J1227` + `J1228` (`template_picker_gpu` on all remaining 11,156 mics), `J1236` (`inspect_picks_v2` on all 12,156 mics, cal NCC ≥ 0.45, Pow 600–1900), `J1240` (`extract_micrographs_multi`, 288→128 px, f16 — running on GPU 0).
  - **External Picking & Curation Pilot Benchmark on `J1208.split_0` + `J1214` (`task-specialist-03`, GPU 1):**
    - **Topaz (`resnet8`, Epoch 10, val AUPRC = 0.1823; trained on 200 stratified mics, evaluated on 800 held-out mics):** Clear winner!
      - `score >= 1.0` (`J1237`, 315.4 picks/mic): **94.38% `J1218` recall** (**93.80%** on 800 held-out mics), cuts cryoFILTER contamination picks **5.5×** vs Blob (0.80% vs 4.38%), adds 89,543 novel picks outside Blob `J1210`.
      - `score >= 0.0` (`J1238`, 395.1 picks/mic): **97.77% recall** (**97.50%** held-out), 0.96% contamination, 144,271 novel picks. Visually verified (`ext_picking/topaz_picks_overlay.png`) to pick uniformly across low/med/high defocus in both S1 and S2 while avoiding dark ice.
    - **crYOLO General Model (`gmodel_phosnet_202005_N63_c17.h5`, `J1239`):** Poor calibration across variable ice/defocus — only **47.0% recall** at matched ~300 picks/mic (`conf >= 0.50`) and **55.4%** at 400 picks/mic (`conf >= 0.45`). Visually collapses on S2 med/high-defocus mics (`ext_picking/cryolo_picks_overlay.png`). **Dropped from full-dataset scaling.**
    - **cryoFILTER (v1.0 `cryoFILTER_FULL.pt`, on all 1,000 pilot mics & 284,496 `J1214` particles):** Micrograph-level contamination segmenter. Official 100 Å exclusion retains **98.19%** of `J1218` good particles while removing 70–87% of the 4 heavy-contamination 2D classes (Classes 7, 67, 95, 88; global ROC-AUC 0.47–0.50 because >91% of particles are on clean ice where empty micelles dominate junk). Because micrographs are very clean (median 1.0% masked) and trained Topaz already reduces contamination picks 5.5× (0.80%), full-dataset cryoFILTER (~7 h) is unnecessary.
  - **Full-Dataset Topaz Scaling (`task-specialist-03`, GPU 1):**
    - Preprocessed remaining 11,156 micrographs (`topaz preprocess -s 8 -t 0 -d -1`, 8 CPU workers, 33m41s) and ran `topaz extract` (`topaz_model_best.sav`, `-r 7 -x 8 -t 0.0`, 6m52s on GPU 1) across all 12,156 curated micrographs.
    - **Pilot-1000 per-view recall breakthrough (800 held-out mics, 45 Å match):** CryoSPARC Template `J1230` lost **41.5% of Top/Bottom views** (58.5% recall; only 42.0% on Class 90), whereas Topaz `score >= 1.0` used 24.6% fewer picks and boosted held-out **Top/Bottom recall by +33.9 pp** (to **92.4%**, Class 90: **90.4%**). Union `Template ∪ Topaz (s>=1.0)` reached **96.9% overall / 94.7% Top/Bottom**.
    - Full-dataset Topaz (`score >= 1.0`, 12,151/12,156 mics): **3,816,933 picks** (314.0/mic; S1 295.4, S2 323.3). Overlap vs `J1236` Template (6,066,325 picks) @45 Å: 2,485,406 overlapping + **1,331,527 Topaz-unique novel picks** (union = 7,397,852 picks).
    - Imported External jobs preserving all 50 multishot optics groups: **`J1246`** (Full Topaz `score>=1.0`, 3,816,933 picks) and **`J1247`** (Topaz-unique novel picks >45 Å from `J1236`, 1,331,527 picks).

### Stage 3: Initial 3D Reconstruction, Full-Dataset Curation, & 3D Heterogeneity (In Progress)
- **Pilot 3D Reference & Decoy Volumes (`task-specialist-04`, GPU 1):**
  - `J1248` (`homo_abinit`, K=2 on `J1218.particles_selected`, 55,063 ptcls, 128 px = 2.0475 Å/px): Class 0 = **40,653 ptcls (73.8%)** crisp intact MRGPRX2–G-protein–scFv16 complex; Class 1 = 14,410 ptcls (26.2%) empty micelle/junk.
  - `J1252` (`nonuniform_refine_new`, C1 on `J1248` Class 0, 40,652 ptcls): **GSFSC = 4.26 Å — strictly Nyquist-limited (4.095 Å)** with FSC_corr = 0.36 at 4.26 Å and Guinier B = 122.4 Å²! Visual inspection (`recon3d/pilot_nu_views.png`) confirms all 6 chains: MRGPRX2 7TM bundle in LMNG/GDN/CHS micelle, mini-GαqiN (Ras domain + α5 inserting into 7TM + αN), Gβ1 7-bladed WD40 propeller, Gγ2 coiled-coil, and scFv16 Ig-fold. Viewing distribution (`recon3d/pilot_nu_orientations.png`) shows moderate side-view preference and sparser poles (`cFAR = 0.18`, 4.19–6.49 Å), underscoring the high value of merging Topaz-unique polar-enriched picks (`J1247`).
  - `J1249` (`particle_sets`, 60,000 random excluded particles from `J1218.particles_excluded`) → `J1250` (`homo_abinit`, K=4): visually verified (`recon3d/decoy_volumes.png`) **4 clean junk/empty-micelle decoy volumes** (zero intact-complex contamination).
- **Pilot Unbinned Re-Extraction & Definitive Handedness Verification (`task-specialist-04`, GPU 1):**
  - `J1254` (`extract_micrographs_multi`, `J1252` on `J1208.split_0`, full unbinned 288 px = 0.91 Å/px, recentered): 40,387 particles.
  - `J1255` (`nonuniform_refine_new`, C1, unbinned): **3.66 Å GSFSC** (Guinier B = 105.0 Å², cFAR = 0.21, best directional cone **3.24 Å** to worst polar cone 5.79 Å) from just 40k particles!
  - **CRITICAL HANDEDNESS CATCH (`recon3d/pilot_unbinned_handedness.png`):** `J1255` (and `J1248`/`J1252`) reconstructed in the **inverted (left-handed)** hand! Proven quantitatively by `phenix.find_helices_strands` + `phenix.map_correlations` (all helices ≥10 res: Z-flipped `CC_mask = 0.4611` vs original `0.3652`, `+0.0959`; top-8 helices: `0.4837` vs `0.3884`, `+0.0953`), ChimeraX `fitmap` (`cam = 0.3979` vs `0.3180`), and visual inspection of α-helix pitch and canonical GPCR–Gαβγ–scFv16 chirality.
  - Created guaranteed right-handed CryoSPARC references via `volume_tools` (`vol_flip=True`): **`J1260.volume`** (binned 128 px, 2.0475 Å/px) and **`J1261.volume`** (unbinned 288 px, 0.91 Å/px).
- **`J1240` (Full-Dataset Template Extraction — COMPLETE, `task-specialist-02`):**
  - `J1236` (`inspect_picks_v2`, cal NCC ≥ 0.45, cal Pow 600–1900 across `J1226+J1227+J1228`): **6,066,325** picks (499.0/mic across 12,156/12,156 mics; S1 515.0/mic, S2 491.0/mic). Pilot-1000 recall vs `J1218` rose to **81.22% @50 Å** (87.0% side, 76.3% oblique, 67.6% top/bottom — +8.9 pp over `J1230`).
  - `J1240` (`extract_micrographs_multi`, 288→128 px = 2.0475 Å/px, f16, 1 GPU, 2h19m): **`5,508,128` extracted particles** (453.1/mic, 558,197 edge-rejected, 0 incomplete mics).
- **Full-Dataset Multi-Reference 3D Heterogeneous Refinement (Dispatched to `task-specialist-04`):**
  - Running parallel 6-class `hetero_refine` (`2× J1260.volume` [right-handed intact complex] + `4× J1250.volume_class_0..3` [verified decoys]) **separately** on `J1240.particles` (5.51M Template picks, GPU 0) and `J1256.particles` (~1.2M Topaz-unique novel picks, GPU 1 once `J1256` finishes) to quantify exact clean 3D particle yield and polar-orientation gain contributed by Topaz over Template picking before merging.




- **Topaz-Unique Extraction & Round 1 Parallel 3D Heterogeneous Refinement (`task-specialist-04`):**
  - `J1256` (`extract_micrographs_multi` on `J1247`, 1,331,527 Topaz-unique novel picks >45 Å from `J1236`, 288→128 px, f16): **1,326,616** extracted particles (99.63% yield across 12,145 mics).
  - `J1262` (`hetero_refine`, 6 classes: `2× J1260` RH + `4× J1250` decoys, on `J1240` 5,508,128 Template particles): Class 0 = **2,208,189** (40.1%, 4.19 Å Nyquist, `FSC_res=0.98`, `|elev|>45°=18.5%`), Class 1 = **1,326,191** (24.1%, 4.19 Å Nyquist, `|elev|>45°=21.3%`); total Template intact = **3,534,380** (64.2%), 1,973,748 cleanly rejected to decoys.
  - `J1263` (`hetero_refine`, identical 6 refs on `J1256` 1,326,616 Topaz-unique particles): Class 0 = **405,134** (30.5%, 4.19 Å Nyquist, `|elev|>45°=28.5%`), Class 1 = **319,998** (24.1%, 4.23 Å, `|elev|>45°=31.7%`); total Topaz-unique intact = **725,132** (54.7%) — **1.53× enriched in polar views** (matching isotropic sphere `29.3%`, adding +216.5k polar views and eliminating missing-wedge gaps).
- **Round 2 Strict Sorting, Unbinned Extraction, Consensus NU-Refinement, & 50-Group CTF Refinement (`task-specialist-04`):**
  - `J1273` (`remove_duplicate_particles`, 45 Å, `alignments3D` shifts on `J1262` C0+C1 + `J1263` C0+C1 = 4,259,512 ptcls): **4,252,545 kept** (6,967 dupes removed; Template 3,527,434 [82.95%] + Topaz-unique 725,111 [17.05%]).
  - `J1274` (`hetero_refine`, `2× J1262.C0 + 4× J1250` decoys, `N=80`, `batch=6000`, `force_hard_class=True`): Selected **Class 0 = 1,550,861** particles (Template 1,331,265 [85.8%] + Topaz-unique 219,596 [14.2%, 29.6% polar]; overall 17.7% polar) — denser, cleaner MRGPRX2 7TM bundle vs Class 1 (1,815,556); 886,128 rejected to decoys.
  - `J1321` (`extract_micrographs_multi`, unbinned `288 px = 0.91 Å/px`, recentered `alignments3D`, f16, 2 GPUs): **1,544,335** particles across all **50 multishot optics groups** (16.7k–45.7k ptcls/group, median 28.0k/group).
  - `J1335` (`nonuniform_refine_new`, C1, baseline pre-CTF): **2.99 Å GSFSC** (1,537,757 ptcls, Guinier B = 153.8 Å², cFAR = 0.59, cones 2.79–3.24 Å).
  - `J1337` (`ctf_refine_global`, all 50 multishot optics groups: tilt, trefoil, Cs, tetrafoil, anisomag): revealed sharp inter-session step change at Group 25 (`recon3d/global_ctf_50groups_summary.png`: beam tilt ~0.16 mrad jump, trefoil sign flip, Cs 3.07 vs 2.97 mm, anisomag 0.179% + 0.055% iso-mag step).
  - `J1338` (`ctf_refine_local`): per-particle defocus refinement on all 1,537,757 particles.
  - **`J1339` (`nonuniform_refine_new`, C1, post-CTF Consensus #2):** **2.79 Å GSFSC (+0.20 Å leap!)** (1,535,502 ptcls, Guinier B = **136.0 Å²** [−17.8 Å²], cFAR = **0.55**, all 3,072 cones **2.55–3.12 Å**!).
  - **`J1342` (`local_resolution` on `J1339`):** G-protein + scFv16 med **2.58 Å** (best **2.40 Å**), MRGPRX2 7TM core med **2.66 Å**, extracellular orthosteric pocket / cortistatin-14 med **2.87 Å** (2.70–3.10 Å; continuous peptide density already visible in `recon3d/consensus_nu2_pocket_zoom.png`).

### Stage 4–6: Three-Track Parallel Execution (Dispatched)
- **Track 1 (GPU 0 — `task-specialist-06`):** Focused MRGPRX2 + cortistatin-14 local refinement (unsubtracted vs G-protein/micelle-subtracted) + receptor-focused 3D classification without alignment (`K=6`) to sharpen the peptide pocket and test for multiple binding/conformational states.
- **Track 2 (GPU 1 — `task-specialist-05`):** cryoDRGN 4.3.1 3D heterogeneity analysis (`zdim=8`, 300k aligned `J1339` particles downsampled to 128 px) to map continuous hinge motion and discrete receptor/peptide states (followed on GPU 1 by RELION 5.1.1 benchmark & post-processing benchmarks).
- **Track 3 (CPU cores — `task-specialist-09`):** Immediate Phenix atomic model building & refinement of all 6 chains (`sequences/*.fasta`: MRGPRX2 + cortistatin-14 w/ Cys2–Cys13 disulfide + mini-GαqiN + Gβ1 + Gγ2 + scFv16) on `J1339`, generating full validation stats and **model-guided tight masks** to feed back into Stage 5–6 model-guided map improvement!

### Stage 4A: External 3D Heterogeneity — cryoDRGN 4.3.1 (`task-specialist-05`, GPU 1 — COMPLETE)
- Stratified **300,000-particle** subset of `J1339` across all 50 `(session, exp_group_id)` strata (S1=35.82%, S2=64.18%), Fourier-cropped to `D=128`, `2.0475 Å/px`.
- Backprojection check (`cryodrgn backproject_voxel`, 20k ptcls): `CC_mask = +0.9360` vs `J1339` (`+0.1016` vs Z-flip) — 100% verified poses, CTF, sign, and right-handedness.
- VAE (`1024×3` enc/dec, `zdim=8`, 25 epochs, 1h13m on GPU 1): smooth convergence (`total loss 0.5526 → 0.5498`).
- **Key Findings (`cryodrgn/cryodrgn_latent_landscape.png`, `cryodrgn_pc_traversals.png`, `cryodrgn_kmeans20_summary.png`):**
  1. **Strictly continuous unimodal manifold — ZERO discrete apo/empty-pocket states:** Flat PCA spectrum (15.5%–10.3%), silhouette `< 0.10` for all `k=2..20`, and **all 20/20 k-means volumes retain intact MRGPRX2 + cortistatin-14 density** (`EC+Pock CV = 3.4%`, aligned pocket CC `0.827–0.922`). Zero metadata confounding (`|r| ≤ 0.10`, optics-group `η² ≤ 0.004`).
  2. **Continuous GPCR–G-protein inter-domain rocking up to `5.24°` (`1.48 Å` EC pocket swing)** across the 8D manifold (`vol_014` vs `vol_020`), plus continuous flexibility of the peripheral Gβγ coiled-coil (`-31.5%`) and distal scFv16 (`-23.1%`) along PC1 (~20% of particles) while MRGPRX2+cortistatin-14 stays intact (`-4.9%`).
  3. **Actionable outcome:** Directly validates keeping all 1.54M peptide-occupied particles and correcting the `5.24°` hinge via focused MRGPRX2 local refinement + G-protein subtraction. Imported External subsets **`J1366`** (Clean 15/20 clusters, 224,800 ptcls) and **`J1367`** (High-pocket-fidelity 10/20 core, 151,415 ptcls) into `monx_e2x_rep1`.
- **Next on GPU 1:** Dispatched `task-specialist-07` for **RELION 5.1.1 3D Auto-Refine (Global & Focused Receptor/Peptide) + RELION Focused 3D Classification + `relion_postprocess` Benchmark** via `csparc2star.py`.

### Stage 6A (Phase 1): Full 6-Chain Atomic Model Building, Phenix Refinement & Model-Guided Masks on `J1339` (`task-specialist-09`, CPU-only — COMPLETE)
- **`phenix.mtriage`** (`J1339` unsharpened half-maps): masked `d_fsc (0.143) = 2.78 Å` (unmasked 3.22 Å). **`phenix.map_sharpening`**: isotropic B-sharpen = 58.18 Å². **`phenix.resolve_cryo_em`**: density-modified resolution improved **2.83 Å → 2.72 Å**.
- **6-Chain Atomic Model Built & Register-Verified** (`mrgprx2_cort14_complex_phase1_refined.pdb/.cif`, 3 rounds `phenix.real_space_refine`, explicit `Chain P Cys2–Cys13` disulfide = `2.04 Å`, dev `0.002 Å`):
  - **879 / 1,258 residues (69.9%, 6,930 atoms):** MRGPRX2 (`Chain R`, 181/330, all 7 TM helices register-verified by ML `phenix.sequence_from_map`, CC = `0.5975`; TM3/4/5/6 med CC `0.69–0.75`), **Cortistatin-14** (`Chain P`, **14/14 res, 100%**, Cys2–Cys13 disulfide hairpin, REV polarity won over FWD, Chain CC = `0.3760`, mean res CC = `0.421`, 9/14 res ≥ 0.40), mini-GαqiN (`Chain A`, 176/246, CC = `0.7057`), Gβ1 (`Chain B`, 319/340, CC = `0.5427`), Gγ2 (`Chain G`, 20/71, CC = `0.4098`), scFv16 (`Chain S`, 169/257, CC = `0.6318`).
  - **Global Validation (`phenix.validation_cryoem` on `J1339_sharp` + half-maps):** `CC_mask = 0.6127`, `CC_volume = 0.5670`, `CC_box = 0.4859`, `d_model = 3.00 Å`, `d_FSC_model (0.143 / 0.5) = 2.73 Å / 3.20 Å`, Clashscore = `5.88`, Bond/Angle RMSD = `0.006 Å / 1.339°`, Rama favored/allowed/outliers = `77.93% / 20.00% / 2.07%`, Rotamer outliers = `8.74%`.
- **Pixel-Size Calibration Check:** Independent fixed-geometry heavy-atom density scan (6,673 atoms) and 2.4 Å Gα core RSR scan both peaked right at **`0.910–0.9117 Å/px` (<0.2% error)** — confirming nominal `0.91 Å/px` is accurate and `J1337` Cs = 3.016 mm reflects true optical aberrations rather than magnification error.
- **4 Atomic-Model-Guided Masks Imported into CryoSPARC (`monx_e2x_rep1`):**
  - `J1372`: `model_mask_mrgprx2_cort14.mrc` (MRGPRX2 + cortistatin-14 + Gα α5 tip, micelle-stripped)
  - `J1373`: `model_mask_pocket_tight.mrc` (cortistatin-14 + 26 MRGPRX2 pocket residues within 10 Å)
  - `J1374`: `model_mask_gprotein_sub.mrc` (Gα minus α5 + Gβ1 + Gγ2 + scFv16, verified 0.00000 clipping on R/P)
  - `J1375`: `model_mask_full_6chain.mrc` (all 6 protein chains, excluding detergent micelle)
- **Model-Guided Improvement Targets Identified:** Cortistatin-14 outer-rim residues (`R3–F6, K14`, CC `0.21–0.35`), MRGPRX2 ECL1–3 & upper TM6/TM7 (`237–262`), and TM1/TM7/H8 periphery. Ready to feed `J1372–J1375` into focused refinement as soon as Track 1 (`task-specialist-06`) completes its initial benchmark.

### Stage 5A: Focused MRGPRX2 + Cortistatin-14 Local Refinement, 3D Classification & Particle Subtraction (`task-specialist-06`, GPU 0 — COMPLETE)
- Imported density-derived masks: `J1348` (Mask A: MRGPRX2 + cortistatin-14 + Gα α5, 73.3% outer micelle excluded), `J1349` (Mask B: G-protein + scFv16 subtraction mask, 0.0000 overlap with Mask A core), `J1350` (Mask C: EC half + cortistatin-14 pocket).
- **`J1351` (`new_local_refine`, unsubtracted, loose prior `5.0°/2.5 Å`, `res_init=8 Å`, Mask A, all 1,535,502 ptcls):** Mask A FSC = `2.908 Å`, **Mask C EC pocket FSC = `2.853 Å` (+0.124 Å over `J1339`'s 2.977 Å!)**, common-voxel EC local res = **`2.933 Å`** (vs `J1339` 2.968 Å).
- **`J1361` (`class_3D`, K=6 no-align on `J1351` 1.54M ptcls, Mask A):** **Confirms cryoDRGN — ZERO apo/unbound receptor state and no discrete alternate peptide binding mode.** All 6 classes are uniformly populated (16.5%–17.1%, 253k–263k each) with strong continuous cortistatin-14 pocket density (`EC/7TM = 0.951–1.025`, `EC SNR = 24.7–25.3`, 8 Å Mask A CC `0.916–0.943`), spanning a continuous ~1–2 Å EC breathing continuum (`C2+C3+C4` = 762k central equilibrium).
- **Particle Subtraction Benchmark on `C2+C3+C4` (`761,796` ptcls):** `J1369` (Full NU: 2.93 Å full, 3.076 Å Mask A/C) → `J1370` (Mask B G-protein subtraction) → **`J1376` (Subtracted Local Refine)** vs **`J1378` (Unsubtracted Local Refine)**:
  - Unsubtracted `J1378` won overall receptor quality: Mask A **`2.996 Å`** vs `3.048 Å` (+0.052 Å), Guinier B **`−123.0 Å²`** vs `−136.9 Å²` (13.9 Å² sharper!), 7TM locres `2.827 Å` vs `2.849 Å`.
  - Subtracted `J1376` slightly edged only the outermost EC tip: Mask C **`2.893 Å`** vs `2.923 Å` (+0.030 Å), EC locres tied (`2.981` vs `2.978 Å`).
  - Halving particle count (1.54M → 762k) cost 0.04–0.17 Å vs keeping all 1.54M peptide-occupied particles.
- **`J1382` (`new_local_refine`, unsubtracted, tight prior `2.5°/1.5 Å`, `res_init=6 Å`, Mask A, all 1,535,502 ptcls) — Best Density-Masked Focused Map:** **2.88 Å** auto-tight GSFSC, **2.828 Å** phase-randomized Mask A FSC (**+0.119 Å** over `J1339`), **2.861 Å** Mask C EC pocket FSC (**+0.116 Å** over `J1339`), **Guinier B = −120.5 Å² (−15.5 Å² sharper than `J1339`!)**, `cFAR = 0.42` (cones 2.73–3.46 Å).
- **Next (Stage 5B Model-Guided Map Improvement & Closing Tracks):**
  - **GPU 0 (`task-specialist-06`):** Direct head-to-head model-guided local refinement on `J1339` 1.54M particles using atomic-model micelle-stripped mask **`J1372`** (`model_mask_mrgprx2_cort14.mrc`) with identical `2.5°/1.5 Å` priors (`J1382` matched baseline), evaluated uniformly across `J1348`, `J1350`, `J1372`, `J1373`, and `J1375`.
  - **GPU 1 (`task-specialist-07`):** Finish `relion_glob500k_v2`, run concise 250k focused receptor RELION local refinement, skip redundant RELION 3D classification, then hand GPU 1 to `task-specialist-08` for DeepEMhancer/EMReady/LocScale post-processing.
  - **CPU (`task-specialist-09`):** Phase 2 atomic model extension & MolProbity geometry polish on `J1382` + `J1339`, followed by final refinement/validation & per-residue CC/Q-score comparison against the `J1372` model-guided map.

### Stage 6B (Phase 2): Extended 233-Res MRGPRX2 + Pure-Pocket Cortistatin-14 (`J1382`) & Publication-Grade 6-Chain MolProbity Polish (`J1339`) (`task-specialist-09`, CPU-only — COMPLETE)
- **`phenix.resolve_cryo_em` on `J1382` + focused `phenix.map_to_model`:** Recovered **+52 newly resolved MRGPRX2 residues** (`181 → 233 / 330` aa = **70.6% coverage**; full 6-chain complex **931 / 1,258 = 74.0%**), including TM1 N-term (`33–36`), ECL1 (`88–103`), complete ECL2 (`165–183`) with canonical **`C168–C180` disulfide (`2.041 Å`, CC `0.74–0.83`)**, ICL3 (`211–218`), TM6 top (`239–248`, `W243/W248`), and TM7 top (`259–262`, `H259/H261`).
- **Critical Model-Guided Correction:** Resolving ECL2 `C168–C180` in `J1382` showed Phase 1's hairpin sat on unbuilt ECL2; subtracting all 223 confirmed MRGPRX2 residues unmasked the true pure-pocket **cortistatin-14 (`Chain P`, `14/14`, `C2–C13` S–S = `2.043 Å`)** with 27 heavy-atom contacts (<4.5 Å) engaging `D184`, `D176`, `S177`, `F170`, `W248`, `H261`, `F104`, `N85`, `V88`, `Y89`, and `P262` (`rev_12_1` won 4-way orientation test cleanly).
- **Apples-to-Apples Map Improvement (`J1339 → J1382` on identical 267-res `R+P+A5` model):**
  - `CC_mask`: `0.6292 → 0.6881` (**+0.0589**); `CC_peaks`: `0.2497 → 0.4604` (**+84.4%**); `CC_box`: `0.3491 → 0.4916` (**+40.8%**).
  - MRGPRX2 (`Chain R`) CC `0.6390 → 0.7014`, Pintilie Q-score `0.515 → 0.589` (**+14.4%**).
  - Cortistatin-14 (`Chain P`) mean res CC `0.246 → 0.266` (`P10 PHE +0.183`, `P11 SER +0.203`), Pintilie Q-score `0.124 → 0.175` (**+41.1%**).
- **Publication-Grade MolProbity Polish:**
  - **Focused `J1382` (267 res):** Clashscore **2.87**, Rama favored **93.77%** (outliers **0.78%**, Rama-Z **+0.10**), Rotamer outliers **0.00%** (99.58% favored), C-beta **0.00%**, Bond/Angle RMSD **0.005 Å / 1.110°**, `d_FSC_model (0.143) = 2.73 Å`.
  - **Full 6-Chain `J1339` (931 res):** Clashscore **3.87**, Rama favored **93.51%** (outliers **0.80%**), Rotamer outliers **0.00%** (99.25% favored), C-beta **0.00%**, Bond/Angle RMSD **0.004 Å / 1.152°**, `d_FSC_model (0.143) = 2.74 Å`.

### Stage 4B: External 3D Refinement Benchmark — RELION 5.1.1 (`task-specialist-07`, GPU 1 — COMPLETE)
- Exported `J1339` (`1,535,502` ptcls, 50 multishot optics groups) via `csparc2star.py`; 20k-particle `relion_reconstruct` verified exact pose/CTF/shift/handedness match (`CC = 0.9941` global / `0.9906` Mask A vs Z-flip `0.0988`).
- Tested 50-group `relion_ctf_refine` on 500k stratified particles: overfitting of 9-param 4th-order even Zernike terms degraded 500k baseline `3.01 → 3.36 Å` (dropped; retained CryoSPARC 50-group `Cs` + per-particle defocus giving `2.98 Å` matched-500k baseline).
- Strictly independent gold-standard CUDA `relion_refine` (500,004 stratified ptcls on NVMe, uniform `relion_postprocess` + `--locres` evaluation across all 5 maps, `--randomize_at_A 8.0`):
  - **CryoSPARC `J1339` Global NU (1.54M):** **2.79 Å** Global (`B = −98.9 Å²`), 2.90 Å Mask A, 2.97 Å Mask C, LocRes G-prot **2.90 Å** / 7TM 3.07 Å / Cort14 pocket 3.43 Å.
  - **CryoSPARC `J1382` Focused Mask A (1.54M):** 2.86 Å Global, **2.82 Å** Mask A (`B = −82.3 Å²`), **2.83 Å** Mask C (`B = −79.0 Å²`), LocRes 7TM **2.94 Å** / Cort14 pocket **3.05 Å** (**+0.38 Å pocket LocRes gain over `J1339`!**).
  - **Matched-500k CryoSPARC `J1339` baseline:** **2.98 Å** Global, **3.22 Å** Mask A, 3.33 Å Mask C, LocRes 3.13 / 3.32 / 3.67 Å.
  - **RELION 5.1.1 Global Refine (500k, `J1398`/`J1399`):** 3.12 Å Global (`B = −73.7 Å²`), 3.39 Å Mask A, 3.42 Å Mask C, LocRes 3.24 / 3.42 / 3.77 Å.
  - **RELION 5.1.1 Focused Mask A Refine (500k, `J1400`/`J1401`):** 3.41 Å Global, 3.35 Å Mask A (`B = −64.1 Å²`), **3.32 Å** Mask C (`B = −59.8 Å²`; 3.24 Å default randomize), LocRes 7TM 3.46 Å / Cort14 pocket **3.67 Å** (**+0.10 Å over RELION Global**, pocket CC vs CryoSPARC `J1382` jumped `0.822 → 0.884`!).
- **Verdict:** CryoSPARC NU/Local Refinement outperforms standard RELION 5.1.1 (no Blush) by `+0.14 Å` globally and `+0.10–0.11 Å` regionally (due to Non-Uniform Regularization against detergent micelle + 50-group higher-order CTF aberrations), while RELION Focused refinement independently cross-validates the exact same cortistatin-14 pocket sharpening! Kept CryoSPARC `J1339` + `J1382` (and pending `J1372` model-guided refinement) as primary maps.
- **Next on GPU 1:** Dispatched `task-specialist-08` for **Post-Processing Benchmarks** (DeepEMhancer `highRes`/`tightTarget`, EMReady 1.3, LocScale 2.4.1, `phenix.map_sharpening`, `phenix.resolve_cryo_em`, `relion_postprocess`) on both `J1382` and `J1339`.

### Stage 7A: Post-Processing & Map Enhancement Benchmark (`task-specialist-08`, GPU 1 — COMPLETE)
- Benchmarked **20 map variants** (10 on focused `J1382`, 10 on full-complex `J1339`; all verified `288³`, `0.9100 Å/px`, `origin (0,0,0)`) against Phase 2 refined atomic models via `phenix.map_correlations` (`2.8 Å`), Pintilie Q-scores (`σ=0.6 Å`), micelle suppression, peptide clipping audit, and ChimeraX side-by-side inspection (`postproc/postproc_metrics_summary.png`, `postproc_j1382_pocket_comparison.png`, `postproc_j1339_overview_comparison.png`):
  - **EMReady 1.3 (`J1405` J1382, `J1406` J1339) — Best deep-learning visualization aid:** Highest `CC_mask` (`0.7933` J1382 / `0.6763` J1339), highest MRGPRX2 `CC_R` (`0.8027` / `0.7761`), highest ECL2 CC (`0.6279`), highest `Q_R` (`0.649` / `0.599`), clean background (`Mic/Prot 0.165–0.185`), strong `CC_P = 0.3513` with zero hallucinated tubes over flexible `6:PHE–8:LYS` crest.
  - **Phenix `map_sharpening` (`J1408` J1382) — Best balanced physics-based phase-preserving sharpened map:** `CC_vs_raw = 0.937`, `CC_mask = 0.7370` J1382 / `0.6512` J1339, `CC_P = 0.2992` / `0.2579`, low peptide clipping (`8.2%` / `1.6%`), zero noise dust.
  - **LocScale 2.4.1 model-free EMmerNet (`J1407` J1382) — Best phase-preserving weak-peptide retention:** `CC_vs_raw = 0.922`, highest Cortistatin-14 `CC_P = 0.3525` & `Q_P = 0.263`, near-zero clipping (`2.5%` / `0.0%`); trade-off is amplified flanking micelle (`Mic/Prot 0.62–0.64`).
  - **RELION `relion_postprocess` (Mask A & ModelMask):** Beats CryoSPARC Sharp (`CC_mask 0.720 vs 0.687`, `CC_P 0.249 vs 0.211`), moderate global-B clipping (`21.3%`).
  - **Flagged & Dropped from primary binding-site deliverables:** **DeepEMhancer (`highRes` & `tightTarget`)** severely clipped flexible cortistatin-14 (`38.5–44.3%` clipping, crushing `Q_P` to `0.092–0.097` J1382 / `0.017–0.031` J1339); **CryoSPARC Sharp** suffered noise speckling and `27.0%` peptide clipping; **`phenix.resolve_cryo_em`** showed a solvent-mask boundary streak on `J1339` and `33.6%` mobile-crest clipping.
- **Primary deliverables remain untouched raw unsharpened maps + both raw half-maps + masks + FSC curves**, complemented by auxiliary `EMReady`, `Phenix map_sharpening`, and `LocScale` maps.

### Stage 5B: Model-Guided Map Improvement Benchmark (`J1388` vs `J1382`/`J1351`/`J1339`, `task-specialist-06`, GPU 0 — COMPLETE)
- Tested direct head-to-head `new_local_refine` (`J1388`, 1,535,502 ptcls, `2.5°/1.5 Å`, `res_init=6 Å`) using the tight micelle-stripped atomic-model mask **`J1372`** (`104k Å³`, 6.0 Å edge) vs density Mask A **`J1348`** (`J1382`, `126k Å³`, 7.3 Å edge), plus local resolution `J1415`.
- **Critical Diagnostic Catch — Dropped `J1388` (Overfit to Gα α5 Anchor & Tight Mask Edge):**
  - Although `J1388` showed an inflated nominal `2.59 Å` auto-tight FSC (`2.463 Å` inside its own mask `J1372`, `B = −74.2 Å²`), independent-mask FSCs, directional isotropy (`cFAR` dropped to `0.30` vs `0.42` in `J1382`), common-voxel local resolution, and visual inspection (`focused/model_guided_improvement.png`) proved `J1388` locked onto the high-SNR intracellular Gα α5 junction and mask boundary while severely degrading the actual orthosteric pocket (`J1373` tight pocket FSC degraded to **`3.055 Å`**, Mask C to **`3.129 Å`**, `J1373` pocket LocRes to **`3.227 Å`**).
- **Atomic-Model Masks (`J1372`, `J1373`, `J1375`) Independently Validated Primary Deliverables:**
  - Inside independent atomic-model tight cortistatin-14 pocket mask **`J1373`**, **`J1382` (`2.593 Å`)** and **`J1351` (`2.624 Å`)** genuinely sharpen the peptide pocket by **+0.30 to +0.33 Å** over consensus `J1339` (`2.918 Å`).
  - Inside atomic-model 6-chain protein-only mask **`J1375`** (zero detergent micelle), **`J1339`** yields **`2.817 Å`** phase-randomized FSC (confirming `2.79 Å` auto-tight GSFSC is 99% genuine protein signal).

### Stage 8: Deliverables Packaging & Final Verification
- Packaged all primary & auxiliary maps, half-maps, masks, FSC curves, Phase 2 refined `.cif`/`.pdb` atomic models, Phenix validation reports, diagnostic figures, `README.md`, and `route.md` into `$WORK_DIR/deliverables/`, verified all file headers/sizes, synced `notebook.md`, and wrote `$WORK_DIR/DONE`.
