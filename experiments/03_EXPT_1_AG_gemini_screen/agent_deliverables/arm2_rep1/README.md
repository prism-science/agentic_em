# Deliverables — Cryo-EM Processing of EMPIAR-10853 (MRGPRX2–Cortistatin-14–Gq–scFv16)

- **CryoSPARC Project / Workspace**: `P4` / `ag_arm2_rep1` (`W20`)
- **Dataset**: EMPIAR-10853 (human MRGPRX2 bound to peptide agonist cortistatin-14, chimeric Gs–mini-Gq α, Gβ1, Gγ2, and scFv16; C1; 200 kV Talos Arctica / K3; `0.91 Å/px` unbinned, box `320 × 320 × 320` voxels = `291.2 Å`)
- **Route summary**: See [`route.md`](./route.md) for the full scientific narrative of what was tried, kept, or dropped, and why. Full step-by-step lab notes are in `../notebook.md`.

---

## Summary of Final Maps

All primary maps are full-resolution unbinned `320³` volumes at **`0.91 Å/px`** (Nyquist `1.82 Å`). Reported resolutions are from official CryoSPARC `Validation (FSC)` jobs (`FSC = 0.143` / `0.500`), with Chen et al. (2013) high-resolution phase-randomization correction (`Corr`).

| Map Folder | CryoSPARC Jobs (Map / Sharp / Val / LocRes) | Particles (%) | Rec+Lig FSC 0.143 Corr (Tight / 0.5 Corr) | Ligand-Site (`J1043`) FSC 0.143 Corr (0.5 Corr) | Local Res Med [IQR] (7-TM Core / Cortistatin-14) | Primary Sharpening Applied | Key Structural Features |
|---|---|---:|---:|---:|---:|---|---|
| **`consensus_whole_complex/`** | `J1034` / `J1082` / `J1066` / — | 1,786,909 (100%) | **2.27 Å** (2.27 / 2.55 Å)* | — | *(cFSC 2.15–2.39 Å, SCF\* 0.834)* | CryoSPARC `Sharpen` **`B = -60.0 Å²`** (auto `-94.4`) | Full MRGPRX2–Gq–scFv16 complex; resolved β-strands, aromatic ring holes, side chains & carbonyls in Gq/scFv16 |
| **`receptor_local_consensus/`** | `J1038` / `J1083` / `J1067`,`J1073` / `J1040` | 1,786,909 (100%) | **2.61 Å** (2.60 / 3.05 Å) | **2.54 Å** (3.42 Å) | 2.36 [2.17–2.74] / 2.80 [2.33–3.31] Å *(core peak 2.17 Å)* | CryoSPARC `Sharpen` **`B = -50.0 Å²`** (auto `-94.7`) | Zero-artefact focused MRGPRX2 TMD + pocket (`SCF* 0.853`); >2× pocket density over `J1034`; mixture of peptide conformers |
| **`state1_circular_ordered/`** | `J1052` / `J1084` / `J1069`,`J1074` / `J1078` | 353,146 (19.8%) | **2.74 Å** (2.74 / 3.13 Å) | **2.76 Å** (3.44 Å) | 2.53 [2.33–2.88] / **2.77 [2.48–2.99] Å** *(p95 3.45 Å)* | CryoSPARC `Sharpen` **`B = -50.0 Å²`** (auto `-90.5`) | **Flagship Cyclic State (`C3+C8`)**: Closed macrocycle arch bridging the extracellular pocket (native Cys2–Cys13 disulfide cortistatin-14), confirmed in both half-maps |
| **`state2_linear_ordered/`** | `J1054` / `J1085` / `J1070`,`J1075` / `J1079` | 364,247 (20.4%) | **2.67 Å** (2.67 / 3.13 Å) | **2.83 Å** (3.40 Å) | 2.49 [2.30–2.87] / **2.77 [2.51–3.04] Å** *(p95 3.50 Å)* | CryoSPARC `Sharpen` **`B = -50.0 Å²`** (auto `-89.6`) | **Flagship Linear State (`C4+C5`)**: Continuous horizontal linear ribbon across pocket floor without elevated arch (TCEP-reduced linear cortistatin-14), confirmed in both half-maps |
| **`state3_partly_ordered/`** | `J1055` / `J1086` / `J1071`,`J1076` / `J1080` | 537,868 (30.1%) | **2.71 Å** (2.69 / 3.11 Å) | **2.79 Å** (3.43 Å) | 2.47 [2.30–2.84] / 2.76 [2.42–3.18] Å | CryoSPARC `Sharpen` **`B = -50.0 Å²`** (auto `-91.2`) | **Split-Anchor State (`C0+C1+C6`)**: Strong conserved base/wall anchoring lobes separated by a flexible/disordered central loop |
| **`state4_poorly_ordered/`** | `J1056` / `J1087` / `J1072`,`J1077` / `J1081` | 352,789 (19.7%) | **2.70 Å** (2.70 / 3.13 Å) | **2.97 Å** (3.46 Å) | 2.51 [2.31–2.88] / 2.87 [2.48–3.23] Å | CryoSPARC `Sharpen` **`B = -50.0 Å²`** (auto `-89.8`) | **Weak / Disordered State (`C2+C9`)**: Equally crisp 7-TM core (`2.70 Å`), hollowed-out/weak pocket (`2.97 Å` ligand FSC; residual pose mobility) |

*\*Whole-complex consensus `J1034` validated with its whole-complex auto-tight mask `J1034_whole_complex_fsc_mask.mrc` (`J1066`). All 5 receptor-focused maps (`J1038`, `J1052`, `J1054`, `J1055`, `J1056`) validated with both the optimized G-protein-free Receptor + Cortistatin-14 FSC mask `J1065_receptor_ligand_fsc_mask.mrc` and the Cortistatin-14 pocket mask `J1043_cortistatin14_focus_and_fsc_mask.mrc`. Note: Class `C7` (`178,706` particles, 10.0%, lower-seated closed oval loop) completes the 100% partition of Run 1 `J1044` (`1,786,756` classified particles) and is available in CryoSPARC `W20` as broad circular pool `J1053` (`C3+C8+C7`, `531,852` particles, `2.74 Å`); `J1052` (`C3+C8`) is handed in as the sharpest flagship circular map.*

---

## Directory & File Inventory

### Root Files
- `README.md` — This file: inventory of all deliverables, resolution metrics, sharpening parameters, and usage notes.
- `route.md` — Full processing account detailing what was tried, kept, or dropped at every stage, and the quantitative/visual justification for each choice.

### 1. `consensus_whole_complex/` (Post-RBMC Whole-Complex Consensus NU-Refinement, `J1034`)
- `J1034_unsharpened.mrc` — Unsharpened `320³` (`0.91 Å/px`) consensus map from `J1034` (`1,786,909` particles).
- `J1034_sharpened_B-60_J1082.mrc` — Primary sharpened map from CryoSPARC `Sharpening Tools` `J1082` (`B = -60.0 Å²`, filtered to `2.272 Å` with `J1034.mask_fsc_auto`).
- `J1034_half_A.mrc`, `J1034_half_B.mrc` — Independent gold-standard half-maps from `J1034`.
- `J1034_fsc_whole_complex_J1066.csv` — 7-column FSC curve (`wave_number, resolution_A, fsc_no_mask, fsc_spherical, fsc_loose, fsc_tight, fsc_corrected`) from Validation job `J1066` using `J1034_whole_complex_fsc_mask.mrc` (**2.27 Å** Corrected).

### 2. `receptor_local_consensus/` (Focused Local Refinement of MRGPRX2 TMD + Cortistatin-14, `J1038`)
- `J1038_unsharpened.mrc` — Unsharpened `320³` (`0.91 Å/px`) receptor-focused map (`1,786,909` particles, refinement mask `J1037`).
- `J1038_sharpened_B-50_J1083.mrc` — Primary sharpened map from CryoSPARC `Sharpening Tools` `J1083` (`B = -50.0 Å²`, filtered to `2.607 Å` with `J1037.mask`).
- `J1038_half_A.mrc`, `J1038_half_B.mrc` — Independent gold-standard half-maps from `J1038`.
- `J1038_locres_J1040.mrc` — Local resolution map (`FSC = 0.143`) from CryoSPARC `J1040` (7-TM core peak median `2.17 Å`, broad TMD `2.36 Å`, cortistatin-14 site `2.80 Å`).
- `J1038_fsc_rec_lig_J1067.csv` — Official Validation FSC curve (`J1067`, optimized `J1065` Rec+Lig mask; **2.61 Å** Corrected).
- `J1038_fsc_ligand_site_J1073.csv` — Official Validation FSC curve (`J1073`, `J1043` Cortistatin-14 pocket mask; **2.54 Å** Corrected).

### 3. `state1_circular_ordered/` (Flagship Cyclic Cortistatin-14 State, `J1052`, `C3+C8`, 353,146 particles)
- `J1052_unsharpened.mrc` — Unsharpened `320³` (`0.91 Å/px`) reconstruction (`homo_reconstruct` retaining `J1038` alignments).
- `J1052_sharpened_B-50_J1084.mrc` — Primary sharpened map from CryoSPARC `Sharpening Tools` `J1084` (`B = -50.0 Å²`, filtered to `2.752 Å` with `J1037.mask`; `99.8%` dual half-map support).
- `J1052_half_A.mrc`, `J1052_half_B.mrc` — Independent gold-standard half-maps (both independently confirm the closed macrocycle arch).
- `J1052_locres_J1078.mrc` — Local resolution map (`FSC = 0.143`, `J1078`, `J1065` mask; cortistatin-14 site median `2.77 Å`, IQR `0.52 Å`, `p95 = 3.45 Å`).
- `J1052_fsc_rec_lig_J1069.csv` — Official Validation FSC curve (`J1069`, `J1065` Rec+Lig mask; **2.74 Å** Corrected).
- `J1052_fsc_ligand_site_J1074.csv` — Official Validation FSC curve (`J1074`, `J1043` Cortistatin-14 pocket mask; **2.76 Å** Corrected).

### 4. `state2_linear_ordered/` (Flagship Linear Cortistatin-14 State, `J1054`, `C4+C5`, 364,247 particles)
- `J1054_unsharpened.mrc` — Unsharpened `320³` (`0.91 Å/px`) reconstruction (`homo_reconstruct`).
- `J1054_sharpened_B-50_J1085.mrc` — Primary sharpened map from CryoSPARC `Sharpening Tools` `J1085` (`B = -50.0 Å²`, filtered to `2.682 Å` with `J1037.mask`; `100.0%` dual half-map support).
- `J1054_half_A.mrc`, `J1054_half_B.mrc` — Independent gold-standard half-maps (both independently confirm the continuous horizontal linear peptide ribbon).
- `J1054_locres_J1079.mrc` — Local resolution map (`FSC = 0.143`, `J1079`, `J1065` mask; cortistatin-14 site median `2.77 Å`, IQR `0.53 Å`, `p95 = 3.50 Å`).
- `J1054_fsc_rec_lig_J1070.csv` — Official Validation FSC curve (`J1070`, `J1065` Rec+Lig mask; **2.67 Å** Corrected).
- `J1054_fsc_ligand_site_J1075.csv` — Official Validation FSC curve (`J1075`, `J1043` Cortistatin-14 pocket mask; **2.83 Å** Corrected).

### 5. `state3_partly_ordered/` (Partly Ordered / Split-Anchor State, `J1055`, `C0+C1+C6`, 537,868 particles)
- `J1055_unsharpened.mrc` — Unsharpened `320³` (`0.91 Å/px`) reconstruction (`homo_reconstruct`).
- `J1055_sharpened_B-50_J1086.mrc` — Primary sharpened map from CryoSPARC `Sharpening Tools` `J1086` (`B = -50.0 Å²`, filtered to `2.709 Å`).
- `J1055_half_A.mrc`, `J1055_half_B.mrc` — Independent gold-standard half-maps.
- `J1055_locres_J1080.mrc` — Local resolution map (`FSC = 0.143`, `J1080`, `J1065` mask).
- `J1055_fsc_rec_lig_J1071.csv` — Official Validation FSC curve (`J1071`, `J1065` Rec+Lig mask; **2.71 Å** Corrected).
- `J1055_fsc_ligand_site_J1076.csv` — Official Validation FSC curve (`J1076`, `J1043` Cortistatin-14 pocket mask; **2.79 Å** Corrected).

### 6. `state4_poorly_ordered/` (Poorly Ordered / Weak Pocket State, `J1056`, `C2+C9`, 352,789 particles)
- `J1056_unsharpened.mrc` — Unsharpened `320³` (`0.91 Å/px`) reconstruction (`homo_reconstruct`).
- `J1056_sharpened_B-50_J1087.mrc` — Primary sharpened map from CryoSPARC `Sharpening Tools` `J1087` (`B = -50.0 Å²`, filtered to `2.721 Å`).
- `J1056_half_A.mrc`, `J1056_half_B.mrc` — Independent gold-standard half-maps.
- `J1056_locres_J1081.mrc` — Local resolution map (`FSC = 0.143`, `J1081`, `J1065` mask).
- `J1056_fsc_rec_lig_J1072.csv` — Official Validation FSC curve (`J1072`, `J1065` Rec+Lig mask; **2.70 Å** Corrected).
- `J1056_fsc_ligand_site_J1077.csv` — Official Validation FSC curve (`J1077`, `J1043` Cortistatin-14 pocket mask; **2.97 Å** Corrected).

### 7. `masks/` (All Refinement, Classification, and FSC Masks — `320³`, `0.91 Å/px`)
- `J1034_whole_complex_fsc_mask.mrc` — Auto-tight whole-complex FSC mask from `J1034` (`J1034_008_volume_mask_fsc_auto.mrc`; used in `J1066` and `J1082`). Note: `J1034` NU-refinement ran without a solvent mask (`dynamic_mask_start_res = 1.0 Å`).
- `J1037_receptor_ligand_refinement_mask.mrc` — Soft micelle-excluding MRGPRX2 7-TM + cortistatin-14 refinement & solvent mask (`J1037_mask.mrc`: `dil=3 px`, `pad=18 px`; used in `J1038` Local Refinement, `J1044`/`J1045` 3D Classification, `J1050`–`J1056` reconstructions, and `J1083`–`J1087` sharpening).
- `J1043_cortistatin14_focus_and_fsc_mask.mrc` — Focused cortistatin-14 orthosteric pocket mask (`J1043_mask.mrc`: tilted ellipsoid centered at `(165.5, 144.5, 209.5) px`, `pad=7 px`, `0.5` box `34.6×29.1×21.8 Å`; used as focus mask in `J1044`/`J1045` and ligand-site FSC mask in `J1073`–`J1077`).
- `J1065_receptor_ligand_fsc_mask.mrc` — Optimized G-protein-free, micelle-free Receptor + Cortistatin-14 FSC mask (`J1065_mask.mrc`: `dil=5 px`, `pad=8 px`, `100.0%` flat `1.0` plateau coverage of both cyclic & linear peptide conformations, `0` voxels G-protein overlap; used in `J1067`, `J1069`–`J1072`, and `J1078`–`J1081`).

### 8. `supplementary/` (Verified ML Local-Sharpening Visualization Companions)
- `state1_circular_J1052_emready_J1088.mrc` — `EMReady 1.3` local-sharpened companion of `J1052` (imported into `W20` as `J1088`; `98.4%` dual half-map support).
- `state2_linear_J1054_emready_J1089.mrc` — `EMReady 1.3` local-sharpened companion of `J1054` (imported into `W20` as `J1089`; `99.2%` dual half-map support).
- **Caveat**: These EMReady volumes apply a learned protein prior to the full unsharpened map and can slightly thicken thin backbone necks (`7–13` unsupported voxels in the ligand pocket). Always treat the linear Fourier B-factor maps (`J1084`/`J1085`), unsharpened maps, and independent half-maps as the primary quantitative ground truth.

### 9. `figures/` (Publication-Grade Diagnostic & Structural Interpretation Figures)
- `all_maps_fsc_summary.png` — Official gold-standard FSC curves (No Mask, Spherical, Loose, Tight, Phase-Randomization Corrected) across all 6 maps (`J1066`–`J1077`).
- `fsc_mask_verification.png` — Orthogonal slice & 3D verification of optimized `J1065` Rec+Lig FSC mask covering 100% of `J1052` circular arch and `J1054` linear ribbon with zero G-protein bleed.
- `states_local_resolution.png` — 5-map CryoSPARC local resolution comparison (`J1040`, `J1078`–`J1081`) plus Z-profile proving `+1.60–1.65 Å` upper-pocket `p95` improvement in States 1 & 2 over consensus.
- `final_states_comparison.png` — Side-by-side 3D ChimeraX views (Top unsharp, Top `B=-55`, Side cutaway, Isolated peptide, Difference vs State 4) & FSCs of all 4 separated states vs `J1038`.
- `cross_run_particle_overlap.png` — Within-run co-assignment and `J1044 × J1045` cross-run single-particle reproducibility matrices (`1.82×–2.25×` enrichment across `1.787M` particles).
- `sharpening_bfactor_sweep.png` — Systematic B-factor sweep (`Unsharp`, `-40`, `-50`, `-60`, `-70`, Auto) justifying `B = -50.0 Å²` for receptor+ligand maps.
- `postproc_comparison.png` — Anti-hallucination audit comparing Unsharpened, Half-Map A, Half-Map B, CryoSPARC `B = -50 Å²`, DeepEMhancer (`tightTarget`/`highRes`), EMReady, and LocScale.
- `structural_interpretation.png` — High-magnification structural interpretation of `J1034`/`J1082` (2.27 Å Gq/scFv16), `J1038`/`J1083` (2.17 Å 7-TM helices), all 4 separated cortistatin-14 states (`J1084`–`J1087`), and Half-Map A/B + EMReady verification of the cyclic arch vs linear ribbon.

---

## Note on Optional Atomic Modeling
No de novo atomic model was built: the project brief notes that model building is optional, and no pre-staged reference PDB (7S8L) or interactive Coot/ModelAngelo environment was present on disk. All processing effort was prioritized on maximizing map fidelity, eliminating artefacts, rigorously validating masks and resolutions, separating and proving the reproducibility of coexisting circular (disulfide-bonded) and linear (TCEP-reduced) cortistatin-14 binding states, and optimizing unbiased map sharpening.

---

## Per-Map Self-Contained Copies (Masks & Native CryoSPARC FSC `.txt`)
For convenience and standalone inspection, each of the 6 map folders above also includes direct copies of its corresponding masks and CryoSPARC native Validation (FSC) `.txt` files:
- `consensus_whole_complex/`: `J1034_mask_refine.mrc`, `J1034_mask_fsc.mrc`, `J1034_fsc_whole_complex_J1066.txt`
- `receptor_local_consensus/` (`J1038`), `state1_circular_ordered/` (`J1052`), `state2_linear_ordered/` (`J1054`), `state3_partly_ordered/` (`J1055`), `state4_poorly_ordered/` (`J1056`):
  - `<MAP>_mask_refine_J1037.mrc` (refinement/solvent mask `J1037`)
  - `<MAP>_mask_fsc_rec_lig_J1065.mrc` (optimized Rec+Lig FSC mask `J1065`)
  - `<MAP>_mask_fsc_ligand_site_J1043.mrc` (Cortistatin-14 pocket FSC mask `J1043`)
  - `<MAP>_fsc_rec_lig_<VAL>.txt` and `<MAP>_fsc_ligand_site_<VAL>.txt` (native CryoSPARC Validation FSC curves)
- `masks/J1034_whole_complex_refinement_mask.mrc` also added alongside the other 4 canonical masks.
