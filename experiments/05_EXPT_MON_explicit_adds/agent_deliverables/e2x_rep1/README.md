# Deliverables Manifest — MRGPRX2–Cortistatin-14–mini-GαqiN–Gβ1γ2–scFv16

**Location:** `/mnt/diffuse-shared/agentic_EM/EXPT_MON_wExplicitAdds/runs/e2x_rep1/deliverables/`  
**CryoSPARC Project / Workspace:** `X2_C14` / `monx_e2x_rep1` (`W24`)  
**Grid Convention (all `.mrc` maps & masks):** `288 × 288 × 288` voxels, **`0.910 Å/px`**, origin `(0, 0, 0)`, right-handed (verified via `phenix.find_helices_strands` & atomic model refinement).

---

## Top-Level Documentation
- `README.md` — This manifest describing every deliverable file.
- `route.md` — Complete end-to-end processing route, quantitative multi-tool benchmarks (CryoSPARC, Topaz, crYOLO, cryoFILTER, cryoDRGN, RELION 5.1.1, DeepEMhancer, EMReady, LocScale, Phenix), model validation tables, receptor–peptide contacts, and keep/drop rationale.
- `../notebook.md` — Chronological processing notebook with all CryoSPARC job IDs, commands, diagnostics, and decisions.

---

## 1. Primary Focused Receptor + Peptide Map (`maps/focused_mrgprx2_cort14_J1382/`)
**Best map for MRGPRX2 and cortistatin-14 binding-site interpretation** (`1,535,502` particles, C1, tight-prior unsubtracted local refinement `σ_r=2.5° / σ_s=1.5 Å`; **2.88 Å** CryoSPARC auto-tight, **2.828 Å** Mask A, **2.861 Å** Mask C EC pocket, **2.593 Å** atomic-model tight cortistatin-14 pocket `J1373`, uniform RELION **2.82 Å** Mask A / **2.83 Å** Mask C / **3.05 Å** pocket LocRes, Guinier B = **−120.5 Å²**):
- `J1382_unsharpened_map.mrc` — **Primary raw unsharpened map** (`J1382_004_volume_map.mrc`)
- `J1382_half_A.mrc`, `J1382_half_B.mrc` — **Primary raw unsharpened gold-standard half-maps**
- `J1382_mask_refine_MaskA_J1348.mrc` — Refinement & Mask A FSC mask (`MRGPRX2 + cortistatin-14 + Gα α5 tip`, micelle-trimmed)
- `J1382_mask_fsc_auto.mrc` — CryoSPARC auto-tight FSC mask
- `J1382_mask_fsc_MaskC_ECPocket_J1350.mrc` — EC orthosteric pocket FSC mask (`Mask C`)
- `J1382_mask_fsc_model_mrgprx2_cort14_J1372.mrc` — Atomic-model-derived MRGPRX2 + cortistatin-14 + Gα α5 FSC mask
- `J1382_mask_fsc_model_pocket_tight_J1373.mrc` — Atomic-model-derived tight cortistatin-14 pocket FSC mask
- `J1382_locres_J1387.mrc` — CryoSPARC local resolution map
- `J1382_cryosparc_sharp.mrc` — CryoSPARC Guinier-sharpened map (`B = −120.5 Å²`)
- `J1382_phenix_map_sharpening_J1408.mrc` — **Recommended balanced physics-based, phase-preserving sharpened map** (`CC_mask=0.737`, `CC_P=0.299`, standard MRC2014 `(1,2,3)`)
- `J1382_emready_J1405.mrc` — **Recommended deep-learning visualization aid** (`EMReady 1.3`, `CC_mask=0.793`, `CC_R=0.803`, clean background)
- `J1382_locscale_J1407.mrc` — **Recommended phase-preserving weak-peptide retention map** (`LocScale 2.4.1`, `CC_P=0.353`, `Q_P=0.263`, `2.5%` clipping)
- `J1382_relion_postprocess_MaskA.mrc` — Uniform `relion_postprocess` sharpened map (`B = −82.3 Å²`)
- `J1382_fsc_MaskA.dat`, `J1382_fsc_MaskA.star`, `J1382_fsc_MaskC.dat`, `J1382_fsc_MaskC.star`, `J1382_fsc_ModelPocketTight.dat`, `J1382_fsc_ModelRecC14.dat` — Gold-standard phase-randomized FSC curve tables (`rand_res = 8.0 Å`)
- `J1382_fsc_cryosparc.png` — CryoSPARC GSFSC plot

---

## 2. Primary Full 6-Chain Complex Consensus Map (`maps/consensus_full_complex_J1339/`)
**Best map for the full 6-chain MRGPRX2–cortistatin-14–mini-GαqiN–Gβ1γ2–scFv16 complex** (`1,535,502` particles, C1, 50-multishot-optics-group CTF-refined; **2.79 Å** CryoSPARC & RELION GSFSC, **2.817 Å** protein-only 6-chain atomic-model mask `J1375`, **2.78 Å** `phenix.mtriage`, Guinier B = **−136.0 Å²** [CryoSPARC] / **−98.9 Å²** [RELION], `cFAR = 0.55`, G-protein core **2.40–2.58 Å**):
- `J1339_unsharpened_map.mrc` — **Primary raw unsharpened map** (`J1339_006_volume_map.mrc`)
- `J1339_half_A.mrc`, `J1339_half_B.mrc` — **Primary raw unsharpened gold-standard half-maps**
- `J1339_mask_refine.mrc` — Dynamic refinement mask
- `J1339_mask_fsc_auto.mrc` — CryoSPARC auto-tight FSC mask
- `J1339_mask_fsc_model_full6chain_J1375.mrc` — Atomic-model 6-chain protein-only FSC mask (zero detergent micelle)
- `J1339_locres_J1342.mrc` — CryoSPARC local resolution map
- `J1339_cryosparc_sharp.mrc` — CryoSPARC Guinier-sharpened map (`B = −136.0 Å²`)
- `J1339_phenix_map_sharpening.mrc` — **Recommended balanced physics-based sharpened map** (standard MRC2014 `(1,2,3)`)
- `J1339_emready_J1406.mrc` — **Recommended deep-learning visualization aid** (`EMReady 1.3`, `CC_mask=0.676`, `CC_R=0.776`)
- `J1339_relion_postprocess_Global.mrc` — Uniform `relion_postprocess` sharpened map (`B = −98.9 Å²`)
- `J1339_fsc_Global.dat`, `J1339_fsc_Global.star`, `J1339_fsc_ModelFull6Chain.dat`, `J1339_fsc_ModelFull6Chain.star`, `J1339_fsc_MaskA.dat`, `J1339_fsc_MaskC.dat` — Gold-standard phase-randomized FSC curve tables
- `J1339_fsc_cryosparc.png` — CryoSPARC GSFSC plot

---

## 3. Complementary EC-Pocket Focused Map (`maps/focused_ec_pocket_J1351/`)
**Loose-prior focused local refinement** (`1,535,502` particles, `σ_r=5.0° / σ_s=2.5 Å`, Mask A `J1348`; **2.853 Å** Mask C EC pocket, **2.624 Å** tight pocket `J1373`, best CryoSPARC common-voxel EC pocket local resolution **2.933 Å**):
- `J1351_unsharpened_map.mrc`, `J1351_half_A.mrc`, `J1351_half_B.mrc`, `J1351_cryosparc_sharp.mrc`, `J1351_mask_fsc_auto.mrc`, `J1351_locres_J1358.mrc`, `J1351_fsc_MaskA.dat`, `J1351_fsc_MaskC.dat`, `J1351_fsc_cryosparc.png`.

---

## 4. Independent RELION 5.1.1 Benchmark Maps (`maps/relion_benchmark/`)
For full reproducibility and cross-software validation (500,004 stratified particles, 50 optics groups):
- `relion_global_500k_unsharpened.mrc`, `relion_global_500k_half1_unfil.mrc`, `relion_global_500k_half2_unfil.mrc`, `relion_global_500k_postprocess.mrc`, `relion_global_500k_postprocess.star` (`J1398`/`J1399`, 3.12 Å)
- `relion_focused_MaskA_500k_unsharpened.mrc`, `relion_focused_MaskA_500k_half1_unfil.mrc`, `relion_focused_MaskA_500k_half2_unfil.mrc`, `relion_focused_MaskA_500k_postprocess_MaskC.mrc`, `relion_focused_MaskA_500k_postprocess_MaskC.star` (`J1400`/`J1401`, Mask A 3.35 Å / Mask C 3.32 Å)

---

## 5. Phenix-Refined Atomic Models & Validation Reports (`models/`)
- `mrgprx2_cort14_focused_j1382.cif` & `.pdb` — **Primary focused MRGPRX2 + Cortistatin-14 (+ Gα α5 tip) atomic model** (267 res: MRGPRX2 233/330 [70.6%, `C168–C180` S–S = 2.041 Å] + Cortistatin-14 14/14 [100%, `C2–C13` S–S = 2.043 Å] + Gα α5 20; `CC_mask=0.688`, `MRGPRX2 CC=0.701 / Q=0.589`, `Clashscore=2.87`, `Rama fav=93.77%`, `Rotamer outliers=0.00%`).
- `mrgprx2_cort14_complex_6chain_j1339.cif` & `.pdb` — **Full 6-chain complex atomic model** (931/1,258 res = 74.0%: MRGPRX2 233, Cortistatin-14 14, mini-GαqiN 176, Gβ1 319, Gγ2 20, scFv16 169; `CC_mask=0.583` sharp / `0.666` unsharp, `Clashscore=3.87`, `Rama fav=93.51%`, `Rotamer outliers=0.00%`).
- `validation_cryoem_focused_j1382.log` — Full `phenix.validation_cryoem` report for `mrgprx2_cort14_focused_j1382`.
- `cc_per_residue_focused_j1382.log` & `cc_per_residue_focused_on_j1339.log` — Per-residue map-to-model CC on `J1382` vs `J1339`.
- `validation_cryoem_full6chain_j1339.log` — Full `phenix.validation_cryoem` report for `mrgprx2_cort14_complex_6chain_j1339`.
- `cc_per_residue_full6chain_j1339.log` — Per-residue map-to-model CC across all 6 chains.
- `mtriage_j1339.log` — Independent `phenix.mtriage` half-map resolution & FSC report (`2.78 Å`).

---

## 6. Key Diagnostic Figures (`figures/`)
- `ctf_motion_histograms.png`, `multishot_astigmatism_pattern.png`, `outlier_micrographs.png` — Stage 1 Exposure QC & 50-optics-group discovery.
- `pilot_selected_10_templates.png`, `topaz_picks_overlay.png`, `cryolo_picks_overlay.png`, `cryofilter_benchmark.png` — Stage 2 Multi-tool picking & curation benchmark.
- `pilot_unbinned_handedness.png`, `global_ctf_50groups_summary.png`, `consensus_nu2_localres.png`, `consensus_nu2_pocket_zoom.png` — Stage 3 Handedness verification, 50-group CTF refinement & 2.79 Å consensus map.
- `cryodrgn_latent_landscape.png`, `cryodrgn_pc_traversals.png`, `cryodrgn_kmeans20_summary.png` — Stage 4A cryoDRGN 3D continuous heterogeneity & `5.24°` hinge analysis.
- `class3d_6classes_pocket.png`, `focused_vs_consensus_pocket.png`, `model_guided_improvement.png` — Stage 5 CryoSPARC focused 3D classification, subtraction & model-guided mask audit (`J1382` vs `J1388`).
- `relion_vs_csparc_fsc.png`, `relion_vs_csparc_pocket_density.png` — Stage 4B RELION 5.1.1 vs CryoSPARC benchmark.
- `postproc_metrics_summary.png`, `postproc_j1382_pocket_comparison.png`, `postproc_j1339_overview_comparison.png` — Stage 7 Post-processing & pocket artifact audit.
- `phase2_per_residue_cc_comparison.png`, `phase2_cort14_pocket_final.png`, `phase2_full_complex_final.png` — Stage 6 Phase 2 atomic models, per-residue CC/Q-score gains & cortistatin-14 binding pocket.
