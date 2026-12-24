# Final Cryo-EM Deliverables — MRGPRX2–Cortistatin-14–mini-GαqiN/Gβ1/Gγ2–scFv16

**CryoSPARC Project:** `X2_C14` | **Workspace:** `mon_e2_arm2m_rep1` (`W23`)  
**Dataset:** 200 keV Talos Arctica / Gatan K3 counting, `0.91 Å/px`, box `320 × 320 × 320` (`291.2 Å`), `origin = (0, 0, 0)`  
**Handedness:** **Verified TRUE BIOLOGICAL RIGHT-HANDED** across 7/7 independent α-helices (3 G-protein + 4 MRGPRX2 7TM; ChimeraX `fitmap` 0.72–0.75 vs Z-flip 0.34–0.51). **No Z-flip required.**  
**Final Particle Stack:** **1,714,174** cleaned, deduplicated intact complex particles across **50 SerialEM 5×5 BIS optics groups** (`12,136` curated micrographs).

---

## Executive Summary & Binding-State Conclusion

Four independent alignment-free heterogeneity analyses inside the extracellular cortistatin-14 binding pocket (`J1403` 4.0 Å K=8 3D Classification, `J1428` 6.0 Å K=4 surgical C14 cleft 3D Classification, `J1404` 4.0 Å 3DVA, and `J1429` 6.0 Å 3DVA) verified by held-out gold-standard cross-class FSCs (`J1423/J1425/J1426`, `J1442/J1443`, `J1516/J1517`) established **ONE single, dominant, high-occupancy cortistatin-14 binding state** (zero apo/empty subpopulation, zero second discrete binding pose; unimodal Gaussian latent space with Sarle's bimodality coefficient `BC = 0.287–0.315`, held-out cross-class `ΔFSC ≈ 0.000`, Mode 0 3σ shift `|Δr| = 0.020 Å`). Retaining all **1,714,174** clean particles in tight-prior (`2.0° / 1.5 Å`) receptor-focused local refinement is therefore scientifically optimal.

Inside the orthosteric binding cleft, the cyclic **cortistatin-14** peptide (`PCRNFFWKTFSSCK`, Cys2–Cys13 disulfide arch) and its bulky aromatic side-chain lobes (`FFWK` motif) are clearly resolved in pure experimental density (`J1527` local-filtered and `J1528` global `B = −80 Å²`) nestled among MRGPRX2 TM3–TM7 and extracellular loops.

### Summary of Validated Resolutions (`320³ @ 0.91 Å/px`, C1)

| Map Deliverable | CryoSPARC Job | Primary Reported Resolution (Gold-Standard Phase-Randomized FSC `0.143`) | Independent `phenix.mtriage` `d_fsc (0.143)` / `d99` | Local Resolution at C14 Binding Site (Med / P10–P90) | Supplemental Surgical C14 Cleft Mask (`J1427`, `9.61 kÅ³`)* | Sharpening / Post-Processing |
| :--- | :---: | :--- | :--- | :--- | :---: | :--- |
| **Map 1 (Primary): Receptor-Focused, G-Protein Subtracted** | **`J1380`** | **EC Pocket (`J1318`, 78.3 kÅ³): `2.89 Å`** (`0.50`: `3.42 Å`)<br>**Tight Receptor+C14 (`J1317`, 130 kÅ³): `3.05 Å`** (`0.50`: `3.42 Å`)<br>**Refinement Mask (`J1362`, 505 kÅ³): `3.06 Å`**<br>*(CryoSPARC native auto-tight: **`3.04 Å`**, `cFAR = 0.42`, Guinier `B = −119.3 Å²`; Unmasked: `3.39 Å`)* | **`J1318`: `2.86 Å`** (`d99 3.57 Å`)<br>**`J1317`: `3.02 Å`** (`d99 3.56 Å`)<br>**Auto-mask: `3.02 Å`** (`d99 3.79 Å`; Unmasked `3.40 Å`) | **`J1427` C14 Cleft: `2.59 Å`** (`2.43–2.92 Å`)<br>`J1318` EC Pocket: `2.73 Å` (`2.42–3.91 Å`)<br>`J1317` Receptor: `2.70 Å` (`2.41–3.80 Å`) | `2.48 Å` (`0.50`: `3.36 Å`) | **`J1527`**: CryoSPARC `local_filter` (`J1389` locres, `B = −85 Å²`, primary)<br>**`J1528`**: CryoSPARC `sharpen` (FSC-wt, **`B = −80 Å²`**)<br>**`J1536`**: DeepEMhancer `highRes` (half-maps, visual aid, `99.8–100% > +1σ` vs exp) |
| **Map 2: Full-Complex Consensus (50-Group BIS CTF)** | **`J1277`** | **Global Auto-Tight Mask: `2.76 Å`** (`0.50`: `3.00 Å`)<br>*(CryoSPARC native GSFSC: **`2.78 Å`**, `cFAR = 0.65`, directional `2.53–2.97 Å`, Guinier `B = −116.9 Å²`)*<br>**Tight Receptor+C14 (`J1317`): `2.96 Å`**<br>**EC Pocket (`J1318`): `2.97 Å`**<br>*(Unmasked: `3.03 Å`)* | **Auto-mask: `2.75 Å`** (`d99 3.40 Å`; Unmasked `3.03 Å`)<br>**`mask_fsc_auto`: `2.79 Å`** (`d99 3.27 Å`)<br>**`J1317`: `2.96 Å`** (`d99 3.43 Å`) | **Whole Complex (`J1301`): `2.45 Å`** (`2.24–2.85 Å`)<br>`J1427` C14 Cleft (`J1360`): `2.68 Å` (`2.49–2.99 Å`)<br>`J1318` EC Pocket (`J1360`): `2.85 Å` (`2.49–3.72 Å`) | `2.56 Å` (`0.50`: `3.48 Å`) | **`J1531`**: CryoSPARC `local_filter` (`J1301` locres, `B = −90 Å²`)<br>**`J1534`**: CryoSPARC `sharpen` (FSC-wt, `B = −90 Å²`)<br>**`J1540`**: DeepEMhancer `tightTarget` (half-maps, visual aid) |
| **Map 3 (Companion): Receptor-Focused, Unsubtracted** | **`J1386`** | **EC Pocket (`J1318`, 78.3 kÅ³): `2.87 Å`** (`0.50`: `3.47 Å`)<br>**Tight Receptor+C14 (`J1317`, 130 kÅ³): `3.06 Å`** (`0.50`: `3.45 Å`)<br>**Refinement Mask (`J1362`, 505 kÅ³): `3.07 Å`**<br>*(CryoSPARC native auto-tight: **`3.05 Å`**, `cFAR = 0.39`, Guinier `B = −101.8 Å²`; Unmasked: `3.39 Å`)* | **`J1318`: `2.88 Å`** (`d99 3.48 Å`)<br>**`J1317`: `3.05 Å`** (`d99 3.47 Å`)<br>**Auto-mask: `2.95 Å`** (`d99 3.54 Å`; Unmasked `3.40 Å`) | **`J1427` C14 Cleft: `2.59 Å`** (`2.43–2.96 Å`)<br>`J1318` EC Pocket: `2.74 Å` (`2.42–4.10 Å`)<br>`J1317` Receptor: `2.71 Å` (`2.40–3.95 Å`) | `2.48 Å` (`0.50`: `3.38 Å`) | **`J1530`**: CryoSPARC `local_filter` (`J1402` locres, `B = −85 Å²`)<br>**`J1533`**: CryoSPARC `sharpen` (FSC-wt, `B = −80 Å²`)<br>**`J1539`**: DeepEMhancer `highRes` (half-maps, visual aid) |

*\*Methodological caveat on the supplemental `J1427` (`9.61 kÅ³`) surgical C14 cleft FSC: Because `J1427` is a compact ~20-voxel-diameter soft ellipsoid, its Fourier mask-convolution window spans ~20 shells; therefore phase randomization was initiated at `k_rand = 30` (`9.71 Å`) with noise correction applied from `k_start = 60` (`4.85 Å`), yielding a clean noise floor of `0.001–0.039` across `3.0–2.6 Å`. The resulting `2.48 Å` (`J1380`/`J1386`) vs `2.56 Å` (`J1277`) agrees closely with independent CryoSPARC local resolution (`2.59 Å` median, `2.43 Å` P10). For conservative primary reporting, we lead with the standard larger-mask `J1318` (`78.3 kÅ³`, `2.89 Å`), `J1317` (`130.0 kÅ³`, `3.05 Å`), and `J1362` (`505.4 kÅ³`, `3.06 Å`) resolutions.*

---

## Recommended Viewing Order for the Cortistatin-14 Binding Site

1. **Start with pure experimental density**: Open `map1_primary_receptor_focused_J1380/J1527_sharpened_local_filter_B-85.mrc` (primary experimental map, locally filtered to `2.4–2.6 Å` inside the pocket while smoothing peripheral flexible loops) alongside `J1528_sharpened_global_B-80.mrc` (conservative FSC-weighted global `B = −80 Å²`, `CC = 0.981` vs `J1527` inside `J1427`).
2. **Overlay the validated ML visual aid (for display/tracing convenience only)**: `J1536_visual_aid_deepemhancer_highRes.mrc` was generated from `J1380` half-maps and quantitatively audited against `J1527`/`J1528` inside `J1427` (`CC = 0.809` vs `B = −80`; **`99.8%`** of top-10% ML voxels lie `> +1.0σ` in `J1527` with `min = +0.89σ`, and **`100.0%`** lie `> +1.0σ` in `B = −80` with `min = +1.19σ` — zero hallucinated peptide density). *(Note: `EMReady` [`J1538`] was explicitly excluded from deliverables because our anti-hallucination audit detected weak trough-bridging [`7.5% < +1.0σ`, `min = −1.76σ`].)*
3. **Full-complex context**: Open `map2_full_complex_consensus_J1277/J1531_sharpened_local_filter_B-90.mrc` (same coordinate frame `320³ @ 0.91 Å/px`) to see MRGPRX2–cortistatin-14 coupled to mini-GαqiN/Gβ1/Gγ2–scFv16.
4. **Subtraction robustness check**: Compare `map1_primary_receptor_focused_J1380/J1527_sharpened_local_filter_B-85.mrc` against `map3_companion_receptor_unsubtracted_J1386/J1530_sharpened_local_filter_B-85.mrc` (`CC = 0.994` raw / `0.989` local-filtered inside the C14 cleft).

---

## Complete Directory & File Manifest

### Root Documentation
- `README.md` — This manifest, resolution summary, and viewing guide.
- `route.md` — Full scientific account of the processing pipeline, controlled ablations, what was kept vs dropped, and why.

### 1. `map1_primary_receptor_focused_J1380/` (Primary Deliverable)
- `J1380_unsharpened.mrc` — Unsharpened consensus map from `J1380` (`new_local_refine`, G-protein subtracted via `J1365`, tight prior `2.0° / 1.5 Å`, 1,714,174 particles).
- `J1380_half_A.mrc` — Unsharpened gold-standard half-map A (`J1380`).
- `J1380_half_B.mrc` — Unsharpened gold-standard half-map B (`J1380`).
- `J1527_sharpened_local_filter_B-85.mrc` — **Primary experimental sharpened map**: CryoSPARC `local_filter` (`J1527`) using `J1389` local resolution map and `B = −85.0 Å²` (Lanczos kernel, masked by `J1317`).
- `J1528_sharpened_global_B-80.mrc` — **Optimal global B-factor sharpened map**: CryoSPARC `sharpen` (`J1528`), FSC-weighted, **`B = −80.0 Å²`** (selected from `−60/−80/−95/−110 Å²` sweep peaking C14 backbone continuity), `J1317` mask.
- `J1536_visual_aid_deepemhancer_highRes.mrc` — Auxiliary ML visual aid: `DeepEMhancer -p highRes` run on `J1380` half-maps (`-s 0.91`), imported into CryoSPARC as `J1536` (`CC = 0.809`, `99.8–100% > +1σ` experimental support).
- `J1389_local_resolution.mrc` — CryoSPARC `local_resolution` (`J1389`, FSC = `0.143`) evaluated inside `J1317` tight receptor mask.
- `J1380_mask_fsc_auto.mrc` — CryoSPARC auto-tight FSC mask from `J1380` (covering MRGPRX2 + cortistatin-14).
- `mask_refinement_receptor_v2_J1362.mrc` — Zero-bleed curved-cleft receptor + micelle refinement mask (`505.4 kÅ³`, CryoSPARC `J1362`).
- `mask_subtraction_gprotein_v2_J1363.mrc` — Zero-bleed G-protein + scFv16 signal-subtraction mask (`416.3 kÅ³`, CryoSPARC `J1363`, used in `J1365`).
- `mask_fsc_tight_receptor_C14_J1317.mrc` — Micelle-free MRGPRX2 7TM + ECLs + C14 pocket FSC mask (`130.0 kÅ³`, CryoSPARC `J1317`).
- `mask_fsc_ec_pocket_C14_J1318.mrc` — Upper 7TM + ECLs + cortistatin-14 orthosteric binding-pocket FSC mask (`78.3 kÅ³`, CryoSPARC `J1318`).
- `mask_fsc_surgical_c14_cleft_J1427.mrc` — Surgical cortistatin-14 peptide-cleft mask centered at `(X=161, Y=147, Z=118)` (`9.61 kÅ³`, CryoSPARC `J1427`).
- `fsc_J1380_curves.png` — Standalone publication-grade gold-standard FSC curve figure for `J1380` across all masks (Unmasked, `J1362`, Auto-Tight, `J1317`, `J1318`, `J1427`).
- `fsc_J1380_auto_tight.csv` — Gold-standard phase-randomized FSC curve under `J1380_mask_fsc_auto` (`3.04 Å`).
- `fsc_J1380_auto_tight.xml` — EMDB-standard FSC XML under `J1380_mask_fsc_auto`.
- `fsc_J1380_J1362_refine.csv` — Gold-standard phase-randomized FSC curve under `J1362` (`3.061 Å`).
- `fsc_J1380_J1317_tight_receptor.csv` — Gold-standard phase-randomized FSC curve under `J1317` (`3.045 Å`).
- `fsc_J1380_J1317_tight_receptor.xml` — EMDB-standard FSC XML under `J1317` tight receptor+C14 mask.
- `fsc_J1380_J1318_ec_pocket.csv` — Gold-standard phase-randomized FSC curve under `J1318` (`2.885 Å`).
- `fsc_J1380_J1318_ec_pocket.xml` — EMDB-standard FSC XML under `J1318` EC cortistatin-14 pocket mask.
- `fsc_J1380_J1427_c14_cleft.csv` — Supplemental surgical C14 cleft phase-randomized FSC curve under `J1427` (`2.484 Å`).
- `fsc_J1380_unmasked.csv` — Unmasked half-map FSC curve (`3.394 Å`).
- `J1380_fsc_cryosparc_autotight.png` — Native CryoSPARC GSFSC plot from `J1380` (`3.04 Å` auto-tight).
- `J1380_fsc_cryosparc_autotight.txt` — Native CryoSPARC tabular FSC data extracted from `J1380`.
- `J1380_fsc_cryosparc_autotight.xml` — Native CryoSPARC noise-substituted FSC XML extracted from `J1380`.
- `J1543_fsc_cryosparc_J1380_J1317_tight.png` — Native CryoSPARC `validation` (`J1543`) GSFSC plot for `J1380` + `J1317` tight receptor+C14 mask (`3.04 Å`).
- `J1543_fsc_cryosparc_J1380_J1317_tight.txt` — Native CryoSPARC `validation` (`J1543`) tabular FSC data.
- `J1543_fsc_cryosparc_J1380_J1317_tight.xml` — Native CryoSPARC `validation` (`J1543`) noise-substituted FSC XML.
- `phenix_mtriage_J1380_summary.txt` — Consolidated `phenix.mtriage` validation output for `J1380` (auto-masked, `J1317`, `J1318`).

### 2. `map2_full_complex_consensus_J1277/` (Full-Complex Consensus)
- `J1277_unsharpened.mrc` — Unsharpened consensus map from `J1277` (`nonuniform_refine_new`, 50-group BIS Global CTF + per-particle defocus, 1,714,174 particles).
- `J1277_half_A.mrc` — Unsharpened gold-standard half-map A (`J1277`).
- `J1277_half_B.mrc` — Unsharpened gold-standard half-map B (`J1277`).
- `J1531_sharpened_local_filter_B-90.mrc` — CryoSPARC `local_filter` (`J1531`) using `J1301` whole-complex local resolution and `B = −90.0 Å²`.
- `J1534_sharpened_global_B-90.mrc` — CryoSPARC `sharpen` (`J1534`), FSC-weighted, `B = −90.0 Å²`, `J1277.mask_fsc_auto`.
- `J1540_visual_aid_deepemhancer_tightTarget.mrc` — Auxiliary ML visual aid: `DeepEMhancer -p tightTarget` on `J1277` half-maps (`J1540`).
- `J1301_local_resolution_full_complex.mrc` — CryoSPARC `local_resolution` (`J1301`, FSC = `0.143`) across full complex (`J1277.mask_fsc_auto`).
- `J1360_local_resolution_tight_receptor.mrc` — CryoSPARC `local_resolution` (`J1360`, FSC = `0.143`) evaluated inside `J1317` tight receptor mask.
- `J1277_mask_refine.mrc` — Dynamic refinement mask from `J1277`.
- `J1277_mask_fsc_auto.mrc` — CryoSPARC auto-tight FSC mask from `J1277` *(shared receptor/peptide masks `J1317`, `J1318`, `J1427` are provided in `map1_primary_receptor_focused_J1380/`)*.
- `fsc_J1277_curves.png` — Standalone publication-grade gold-standard FSC curve figure for `J1277` across all masks.
- `fsc_J1277_auto_tight.csv` — Gold-standard phase-randomized FSC under `J1277_mask_fsc_auto` (`2.762 Å`).
- `fsc_J1277_auto_tight.xml` — EMDB-standard FSC XML under `J1277_mask_fsc_auto`.
- `fsc_J1277_J1317_tight_receptor.csv` — Gold-standard phase-randomized FSC under `J1317` (`2.955 Å`).
- `fsc_J1277_J1317_tight_receptor.xml` — EMDB-standard FSC XML under `J1317`.
- `fsc_J1277_J1318_ec_pocket.csv` — Gold-standard phase-randomized FSC under `J1318` (`2.968 Å`).
- `fsc_J1277_J1318_ec_pocket.xml` — EMDB-standard FSC XML under `J1318`.
- `fsc_J1277_J1427_c14_cleft.csv` — Supplemental surgical C14 cleft phase-randomized FSC under `J1427` (`2.561 Å`).
- `fsc_J1277_unmasked.csv` — Unmasked half-map FSC (`3.026 Å`).
- `J1277_fsc_cryosparc_autotight.png` — Native CryoSPARC GSFSC plot from `J1277` (`2.78 Å` global auto-tight).
- `J1277_fsc_cryosparc_autotight.txt` — Native CryoSPARC tabular FSC data extracted from `J1277`.
- `J1277_fsc_cryosparc_autotight.xml` — Native CryoSPARC noise-substituted FSC XML extracted from `J1277`.
- `J1547_fsc_cryosparc_J1277_J1317_tight.png` — Native CryoSPARC `validation` (`J1547`) GSFSC plot for `J1277` + `J1317` tight receptor+C14 mask.
- `J1547_fsc_cryosparc_J1277_J1317_tight.txt` — Native CryoSPARC `validation` (`J1547`) tabular FSC data.
- `J1547_fsc_cryosparc_J1277_J1317_tight.xml` — Native CryoSPARC `validation` (`J1547`) noise-substituted FSC XML.
- `phenix_mtriage_J1277_summary.txt` — Consolidated `phenix.mtriage` validation output for `J1277` (auto-masked, `mask_fsc_auto`, `J1317`).

### 3. `map3_companion_receptor_unsubtracted_J1386/` (Companion Unsubtracted Receptor)
- `J1386_unsharpened.mrc` — Unsharpened consensus map from `J1386` (`new_local_refine`, unsubtracted tight prior `2.0° / 1.5 Å`, 1,714,174 particles).
- `J1386_half_A.mrc` — Unsharpened gold-standard half-map A (`J1386`).
- `J1386_half_B.mrc` — Unsharpened gold-standard half-map B (`J1386`).
- `J1530_sharpened_local_filter_B-85.mrc` — CryoSPARC `local_filter` (`J1530`) using `J1402` local resolution and `B = −85.0 Å²`.
- `J1533_sharpened_global_B-80.mrc` — CryoSPARC `sharpen` (`J1533`), FSC-weighted, `B = −80.0 Å²`, `J1317` mask.
- `J1539_visual_aid_deepemhancer_highRes.mrc` — Auxiliary ML visual aid: `DeepEMhancer -p highRes` on `J1386` half-maps (`J1539`).
- `J1402_local_resolution.mrc` — CryoSPARC `local_resolution` (`J1402`, FSC = `0.143`) inside `J1317`.
- `J1386_mask_fsc_auto.mrc` — CryoSPARC auto-tight FSC mask from `J1386`.
- `fsc_J1386_curves.png` — Standalone publication-grade gold-standard FSC curve figure for `J1386` across all masks.
- `fsc_J1386_auto_tight.csv` — Gold-standard phase-randomized FSC curve under `J1386_mask_fsc_auto` (`3.05 Å`).
- `fsc_J1386_auto_tight.xml` — EMDB-standard FSC XML under `J1386_mask_fsc_auto`.
- `fsc_J1386_J1362_refine.csv` — Gold-standard phase-randomized FSC under `J1362` (`3.066 Å`).
- `fsc_J1386_J1317_tight_receptor.csv` — Gold-standard phase-randomized FSC under `J1317` (`3.058 Å`).
- `fsc_J1386_J1317_tight_receptor.xml` — EMDB-standard FSC XML under `J1317`.
- `fsc_J1386_J1318_ec_pocket.csv` — Gold-standard phase-randomized FSC under `J1318` (`2.865 Å`).
- `fsc_J1386_J1318_ec_pocket.xml` — EMDB-standard FSC XML under `J1318`.
- `fsc_J1386_J1427_c14_cleft.csv` — Supplemental surgical C14 cleft phase-randomized FSC under `J1427` (`2.480 Å`).
- `fsc_J1386_unmasked.csv` — Unmasked half-map FSC (`3.390 Å`).
- `J1386_fsc_cryosparc_autotight.png` — Native CryoSPARC GSFSC plot from `J1386` (`3.05 Å` auto-tight).
- `J1386_fsc_cryosparc_autotight.txt` — Native CryoSPARC tabular FSC data extracted from `J1386`.
- `J1386_fsc_cryosparc_autotight.xml` — Native CryoSPARC noise-substituted FSC XML extracted from `J1386`.
- `J1546_fsc_cryosparc_J1386_J1317_tight.png` — Native CryoSPARC `validation` (`J1546`) GSFSC plot for `J1386` + `J1317` tight receptor+C14 mask.
- `J1546_fsc_cryosparc_J1386_J1317_tight.txt` — Native CryoSPARC `validation` (`J1546`) tabular FSC data.
- `J1546_fsc_cryosparc_J1386_J1317_tight.xml` — Native CryoSPARC `validation` (`J1546`) noise-substituted FSC XML.
- `phenix_mtriage_J1386_summary.txt` — Consolidated `phenix.mtriage` validation output for `J1386` (auto-masked, `J1317`, `J1318`).

### 4. `figures/` (Validation & Diagnostic Figures)
- `fsc_curves_all_final_maps.png` — Dedicated 3-panel summary FSC curve figure comparing `J1380`, `J1277`, and `J1386` across all masks.
- `cortistatin14_pocket_hero.png` — Main hero summary figure: `J1277` & `J1380` local resolution, top-down & orthogonal 0°/90° ChimeraX pocket renders highlighting cortistatin-14 density, 1:1 `J1527` vs `J1536` anti-hallucination peptide verification, and all-mask gold-standard FSC curves.
- `sharpening_comparison_pocket.png` — 6-method sharpening & post-processing benchmark inside the cortistatin-14 pocket (XY slices `Z = 114, 118, 122, 126` + matched-volume `P95` 3D ChimeraX top-down and cutaway side views).
- `bfactor_sweep_check.png` — Global B-factor sweep (`unsharpened, −60, −80, −95, −110 Å²`) on `J1380` and `J1386` inside the C14 cleft.
- `multishot_optics_groups.png` — Discovery and verification of the 50 SerialEM 5×5 BIS optics groups across Sessions 1 and 2.
- `consensus_fsc_and_views.png` — `J1277` vs `J1278` controlled 50-group BIS optics ablation FSCs, orientation distribution, and cFAR diagnostics.
- `consensus_map_and_localres.png` — Full-complex `J1277` views and `J1301` local resolution across G-protein, 7TM bundle, and EC pocket.
- `consensus_handedness_check.png` — Quantitative and visual 7/7 α-helix right-handedness proof on `J1277`.
- `mask_design_check.png` — Zero-bleed v2 curved-cleft receptor refinement (`J1362`), G-protein subtraction (`J1363`), tight receptor (`J1317`), and EC pocket (`J1318`) mask overlays.
- `receptor_local_comparison.png` — Systematic receptor-focused local refinement ablation (`J1277` vs `5°/3 Å` `J1364`/`J1368` vs tight-prior `2°/1.5 Å` `J1380`/`J1386`).
- `class3d_pocket_states.png` — Alignment-free 3D Classification (`J1403` K=8 & `J1428` K=4) + held-out cross-class FSC proof of single binding state.
- `3dva_pocket_modes.png` — 3D Variability Analysis (`J1404` 4 Å & `J1429` 6 Å) unimodal Gaussian latent space & held-out pole FSC proof.
