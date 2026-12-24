# Deliverables Manifest — EMPIAR-10853 (MRGPRX2–Gq–scFv16 Bound to Cortistatin-14)

- **CryoSPARC Project / Workspace**: `P4` / `mc_ch_arm2_rep1` (`W26`)
- **Grid Geometry of All Final Reconstructions & Masks**: **`320 × 320 × 320` voxels**, unbinned native pixel size **`0.9100 Å/px`** (`291.20 Å` box, Nyquist `1.820 Å`, MRC origin `[0.0, 0.0, 0.0] Å`, `float32`).
- **Route Account**: See `route.md` in this directory for the complete scientific and methodological narrative (what was tried, kept, or dropped, and why).
- **Lab Notebook**: Full chronological lab notebook is at `../notebook.md`.

---

## 1. Summary Table of All Final Reconstructions, Resolutions, Masks, Sharpening & Models

| Deliverable Subdirectory | Biological / Conformational State | CryoSPARC Job UIDs (`Recon` / `Val` / `LocRes` / `Sharp`) | Particles (`%` of `1.894M`) | Official `FSC=0.143` Corr (`Tight`) | Local Res: 7-TM / Buried Anchor / Upper Loop (`FSC=0.5`, med) | Sharpening Applied (`Primary` & `LocalFilter`) | Atomic Model (`Chain A` Cortistatin-14 + `Chain R` Pocket) |
|---|---|---|---:|---:|---:|---|---|
| **`state1_cyclic_cortistatin14_J1734/`** | **State 1: Circular / Cyclic Disulfide-Intact Cortistatin-14** (`J1712` `C1+C2` pooled; `360°` `Cys2–Cys13` macrocycle) | `J1734` / `J1740` / `J1746` / `J1754`, `J1763` | `375,691` (`19.83%`) | **`2.72 Å`** (`2.71 Å`) | `2.61 Å` / `2.69 Å` / **`3.00 Å`** (`2.96 Å` ring) | Manual **`B = -55.0 Å²`** (`J1754`) + LocalFilter **`B = -55.0 Å²`** (`J1763`) | **`Model 1`** (`Pro1–Lys14`, `Cys2–Cys13` `Sγ–Sγ = 2.037 Å`, `MolProbity = 1.14`, `0%` Rama/Rot outliers) |
| **`state1b_pure_cyclic_C1_J1738/`** | **State 1b: Pure Circular Single-Class `C1` Cortistatin-14** (highest cyclic upper-loop conformational purity) | `J1738` / `J1741` / `J1747` / `J1759`, `J1764` | `189,264` (`9.99%`) | **`2.77 Å`** (`2.77 Å`) | `2.69 Å` / `2.73 Å` / **`3.02 Å`** (`IQR 0.22 Å`, `p90 3.26 Å`) | Manual **`B = -55.0 Å²`** (`J1759`) + LocalFilter **`B = -55.0 Å²`** (`J1764`) | **`Model 1b`** (`Pro1–Lys14`, `Cys2–Cys13` `Sγ–Sγ = 2.032 Å`, `Clash = 0.00`, `MolProbity = 0.96`, `0%` outliers) |
| **`state2_linear_cortistatin14_J1735/`** | **State 2: Linear TCEP-Reduced Ordered Cortistatin-14** (`J1712` `C0+C3+C5`; cleaved thiols, open horseshoe arch) | `J1735` / `J1742` / `J1748` / `J1757`, `J1765` | `576,773` (`30.44%`) | **`2.69 Å`** (`2.68 Å`) | **`2.58 Å`** / **`2.65 Å`** / **`3.03 Å`** | Manual **`B = -55.0 Å²`** (`J1757`) + LocalFilter **`B = -55.0 Å²`** (`J1765`) | **`Model 2`** (`Pro1–Lys14`, reduced thiols `Sγ–Sγ = 9.990 Å`, `Chain A Clash = 0.00`, `MolProbity = 1.26`, `0%` outliers) |
| **`state3_partly_ordered_cortistatin14_J1736/`** | **State 3: Partly Ordered Cortistatin-14** (`J1712` `C7+C8`; ordered buried `Pro1–Thr9` core, disordered `Phe10–Lys14` tail) | `J1736` / `J1743` / `J1749` / `J1760`, `J1766` | `376,838` (`19.89%`) | **`2.72 Å`** (`2.72 Å`) | `2.62 Å` / `2.69 Å` / `3.07 Å` | Manual **`B = -55.0 Å²`** (`J1760`) + LocalFilter **`B = -55.0 Å²`** (`J1766`) | **`Model 3`** (buried `Pro1–Thr9` core, `Clash = 0.00`, `MolProbity = 0.88`, `CC_mask = 0.575`, `0%` outliers) |
| **`state4_poorly_ordered_cortistatin14_J1737/`** | **State 4: Poorly Ordered / Pose-Mixed Cortistatin-14** (`J1712` `C4+C6+C9`; `2.58 Å` 7-TM core, fragmented mixed ligand) | `J1737` / `J1744` / `J1750` / `J1761`, `J1767` | `565,044` (`29.83%`) | **`2.71 Å`** (`2.69 Å`) | `2.58 Å` / `2.65 Å` / `3.09 Å` (fragmented) | Manual **`B = -55.0 Å²`** (`J1761`) + LocalFilter **`B = -55.0 Å²`** (`J1767`) | *Unmodelled* (residual mixed ligand poses fragment into 13 islands) |
| **`parent_focused_receptor_consensus_J1702/`** | **Parent Focused Receptor + Cortistatin-14 Local Refinement** (all `1.894M` receptor-aligned particles) | `J1702` / `J1745` / `J1751` / `J1762`, `J1768` | `1,894,488` (`100.0%`) | **`2.60 Å`** (`2.58 Å`) | **`2.39 Å`** / **`2.49 Å`** / `3.01 Å` (`IQR 0.63 Å`) | Manual **`B = -55.0 Å²`** (`J1762`), LocalFilter **`B = -55.0 Å²`** (`J1768`), & Auto (`B = -100.6 Å²`) | `mrgprx2_pocket_framework_chainR.pdb` (`180`-res de novo 7-TM pocket framework, `Mean Q = 0.753`) |
| **`whole_complex_consensus_J1695/`** | **Whole-Complex Post-RBMC Unbinned Consensus** (MRGPRX2 + Cortistatin-14 + Gαq + Gβ1γ2 + scFv16) | `J1695` / `J1699` | `1,894,488` (`100.0%`) | **`2.27 Å`** (`2.26 Å`) | Directional cFSC: **`2.11 – 2.44 Å`** (mean `2.24 Å`) | Auto Guinier **`B = -94.6 Å²`** (`2.05 Å` band-limit) | *(Whole-complex upstream reference for `P13` local refinement)* |

---

## 2. File-by-File Description

### Top-Level Documentation
- `README.md` — This complete file-by-file inventory and summary table of all final deliverables.
- `route.md` — Narrative scientific and technical account of our processing route: what was tried, what was kept or dropped, and why.

### Shared Master Masks (`masks/`)
- `masks/p13_receptor_ligand_refinement_mask_vA_J1700.mrc` — De novo `20 Å`-smoothed `27.12°` membrane-aligned MRGPRX2 receptor TMD + cortistatin-14 static Local Refinement mask (`4 px` [`3.64 Å`] dilation + `18 px` [`16.38 Å`] cosine soft pad; CryoSPARC `J1700.imported_mask_1`, used for `J1702` Local Refinement and `J1712` 3D Classification solvent mask).
- `masks/p13_receptor_ligand_tight_mask_vB_J1701.mrc` — Tighter de novo G-protein-free receptor + cortistatin-14 mask (`3 px` dilation + `13 px` cosine pad; CryoSPARC `J1701.imported_mask_1`, used during `J1728` and `J1734`–`J1738` reconstructions).
- `masks/p14_cortistatin14_focus_mask_v1_J1710.mrc` — Primary de novo cortistatin-14 orthosteric pocket + solvent-entrance 3D Classification focus mask (`8,513 Å³` `mask >= 0.99` core, `2 px` dilation + `8 px` cosine soft edge; CryoSPARC `J1710.imported_mask_1`, used in `J1712`).
- `masks/p14_cortistatin14_focus_mask_v2_J1711.mrc` — Broader vestibule control focus mask (`13,052 Å³` `mask >= 0.99` core; CryoSPARC `J1711.imported_mask_1`, used in GPU-1 reproducibility control `J1713`).
- `masks/p14_non_ligand_receptor_sub_mask.mrc` — De novo non-ligand receptor subtraction mask (`0.0` inside the inner cortistatin-14 pocket cavity, `1.0` across 7-TM walls, micelle, and G-protein) used to generate bias-free receptor-subtracted pure ligand density maps.
- `masks/p15_receptor_cortistatin14_fsc_mask_J1739.mrc` — Dedicated `15.0 Å`-smoothed G-protein-free Receptor + Cortistatin-14 FSC & Local-Resolution validation mask (`6 px` [`5.46 Å`] Euclidean dilation + `10 px` [`9.10 Å`] cosine soft edge; `0.00%` G-protein `>= 0.50`, `0.00%` outer micelle `>= 0.50`, `100.00%` `mask == 1.000` coverage across all 5 cortistatin-14 states; CryoSPARC `J1739.imported_mask_1`, used for `J1740`–`J1768`).
- `masks/J1695_whole_complex_fsc_mask_auto.mrc` — Auto-tightened whole-complex FSC mask (`266,974 Å³`) from `2.27 Å` consensus refinement `J1695`.
- `masks/p15_fsc_mask_metrics.json` — Quantitative coverage and G-protein/micelle exclusion metrics comparing `J1739`, `J1701`, and `J1702.mask_fsc_auto`.

### Per-Map Deliverable Directories (Complete Self-Contained Sets)

#### 1. `state1_cyclic_cortistatin14_J1734/` — State 1: Pooled Disulfide-Intact Cyclic Cortistatin-14 (`375,691` ptcls, `2.72 Å`)
- `state1_cyclic_J1734_unsharpened_map.mrc` — Gold-standard unsharpened reconstruction (`J1734_volume_map.mrc`).
- `state1_cyclic_J1734_half_map_A.mrc` — Independent gold-standard Half-Map A (`187,049` particles).
- `state1_cyclic_J1734_half_map_B.mrc` — Independent gold-standard Half-Map B (`188,642` particles).
- `state1_cyclic_J1734_sharpened_B-55.mrc` — Primary manually sharpened map (`B = -55.0 Å²`, CryoSPARC `J1754`, used for atomic model refinement).
- `state1_cyclic_J1734_local_filtered_B-55.mrc` — Local-resolution-filtered map (`B = -55.0 Å²`, CryoSPARC `J1763` using `J1746` local resolution).
- `state1_cyclic_J1734_pure_ligand_diff_B-55.mrc` — Receptor-subtracted pure cyclic cortistatin-14 density map at `B = -55.0 Å²`.
- `state1_cyclic_J1734_local_resolution.mrc` — 3D local resolution map (`Å`, `FSC = 0.5`, CryoSPARC `J1746`).
- `state1_cyclic_J1734_refinement_mask.mrc` — Receptor+ligand static alignment mask (`J1700`) used for receptor pose alignment.
- `state1_cyclic_J1734_classification_focus_mask.mrc` — Cortistatin-14 pocket focus mask (`J1710`) used for focused 3D classification (`J1712`).
- `state1_cyclic_J1734_fsc_mask.mrc` — Dedicated G-protein-free Receptor + Cortistatin-14 FSC mask (`J1739`) covering 100% of receptor & peptide site.
- `state1_cyclic_J1734_fsc_curve.csv` — Numerical gold-standard FSC curve (`unmasked`, `tight`, `phase-randomized corrected`; `FSC=0.143` at **`2.72 Å`**).
- `state1_cyclic_J1734_fsc_cryosparc.txt` — Raw CryoSPARC `J1740_fsc.txt` table.
- `state1_cyclic_J1734_fsc_noisesub.xml` — EMDB-format noise-substituted corrected FSC XML (`J1740`).
- `state1_cyclic_J1734_fsc_plot.png` — Official CryoSPARC `J1740` Validation (FSC) plot.
- `model1_cyclic_J1734_complex.pdb` & `model1_cyclic_J1734_complex.cif` — Phenix-refined atomic model of cyclic disulfide-bonded cortistatin-14 (`Chain A: Pro1–Lys14`, `Cys2–Cys13` `Sγ–Sγ = 2.037 Å`) + de novo MRGPRX2 pocket framework (`Chain R`, `180` res).
- `model1_cyclic_J1734_cortistatin14_chainA.pdb` — Isolated `Chain A` cyclic cortistatin-14 coordinates.

#### 2. `state1b_pure_cyclic_C1_J1738/` — State 1b: Pure Single-Class `C1` Cyclic Cortistatin-14 (`189,264` ptcls, `2.77 Å`)
- `state1b_pure_cyclic_J1738_unsharpened_map.mrc` — Gold-standard unsharpened reconstruction (`J1738_volume_map.mrc`).
- `state1b_pure_cyclic_J1738_half_map_A.mrc` — Independent gold-standard Half-Map A (`94,973` particles).
- `state1b_pure_cyclic_J1738_half_map_B.mrc` — Independent gold-standard Half-Map B (`94,291` particles).
- `state1b_pure_cyclic_J1738_sharpened_B-55.mrc` — Primary manually sharpened map (`B = -55.0 Å²`, CryoSPARC `J1759`).
- `state1b_pure_cyclic_J1738_local_filtered_B-55.mrc` — Local-resolution-filtered map (`B = -55.0 Å²`, CryoSPARC `J1764`).
- `state1b_pure_cyclic_J1738_pure_ligand_diff_B-55.mrc` — Receptor-subtracted pure cyclic cortistatin-14 density map at `B = -55.0 Å²`.
- `state1b_pure_cyclic_J1738_local_resolution.mrc` — 3D local resolution map (`Å`, `FSC = 0.5`, CryoSPARC `J1747`; tightest upper-loop `IQR = 0.22 Å`).
- `state1b_pure_cyclic_J1738_refinement_mask.mrc` — Receptor+ligand static alignment mask (`J1700`).
- `state1b_pure_cyclic_J1738_classification_focus_mask.mrc` — Cortistatin-14 pocket focus mask (`J1710`).
- `state1b_pure_cyclic_J1738_fsc_mask.mrc` — Dedicated Receptor + Cortistatin-14 FSC mask (`J1739`).
- `state1b_pure_cyclic_J1738_fsc_curve.csv`, `state1b_pure_cyclic_J1738_fsc_cryosparc.txt`, `state1b_pure_cyclic_J1738_fsc_noisesub.xml`, `state1b_pure_cyclic_J1738_fsc_plot.png` — FSC data & plot (`J1741`, `FSC=0.143` at **`2.77 Å`**).
- `model1b_pure_cyclic_J1738_complex.pdb`, `model1b_pure_cyclic_J1738_complex.cif`, `model1b_pure_cyclic_J1738_cortistatin14_chainA.pdb` — Phenix-refined pure cyclic atomic model (`Cys2–Cys13` `Sγ–Sγ = 2.032 Å`, `Clashscore = 0.00`, `MolProbity = 0.96`).

#### 3. `state2_linear_cortistatin14_J1735/` — State 2: Linear TCEP-Reduced Ordered Cortistatin-14 (`576,773` ptcls, `2.69 Å`)
- `state2_linear_J1735_unsharpened_map.mrc` — Gold-standard unsharpened reconstruction (`J1735_volume_map.mrc`).
- `state2_linear_J1735_half_map_A.mrc` — Independent gold-standard Half-Map A (`288,169` particles).
- `state2_linear_J1735_half_map_B.mrc` — Independent gold-standard Half-Map B (`288,604` particles).
- `state2_linear_J1735_sharpened_B-55.mrc` — Primary manually sharpened map (`B = -55.0 Å²`, CryoSPARC `J1757`).
- `state2_linear_J1735_local_filtered_B-55.mrc` — Local-resolution-filtered map (`B = -55.0 Å²`, CryoSPARC `J1765`).
- `state2_linear_J1735_pure_ligand_diff_B-55.mrc` — Receptor-subtracted pure linear cortistatin-14 density map at `B = -55.0 Å²`.
- `state2_linear_J1735_local_resolution.mrc` — 3D local resolution map (`Å`, `FSC = 0.5`, CryoSPARC `J1748`).
- `state2_linear_J1735_refinement_mask.mrc` — Receptor+ligand static alignment mask (`J1700`).
- `state2_linear_J1735_classification_focus_mask.mrc` — Cortistatin-14 pocket focus mask (`J1710`).
- `state2_linear_J1735_fsc_mask.mrc` — Dedicated Receptor + Cortistatin-14 FSC mask (`J1739`).
- `state2_linear_J1735_fsc_curve.csv`, `state2_linear_J1735_fsc_cryosparc.txt`, `state2_linear_J1735_fsc_noisesub.xml`, `state2_linear_J1735_fsc_plot.png` — FSC data & plot (`J1742`, `FSC=0.143` at **`2.69 Å`**).
- `model2_linear_J1735_complex.pdb`, `model2_linear_J1735_complex.cif`, `model2_linear_J1735_cortistatin14_chainA.pdb` — Phenix-refined TCEP-reduced linear cortistatin-14 atomic model (`Pro1–Lys14`, reduced free thiols `Cys2/Cys13` `Sγ–Sγ = 9.990 Å`).

#### 4. `state3_partly_ordered_cortistatin14_J1736/` — State 3: Partly Ordered Cortistatin-14 (`376,838` ptcls, `2.72 Å`)
- `state3_partly_J1736_unsharpened_map.mrc` — Gold-standard unsharpened reconstruction (`J1736_volume_map.mrc`).
- `state3_partly_J1736_half_map_A.mrc` & `state3_partly_J1736_half_map_B.mrc` — Independent gold-standard Half-Maps A (`189,396` ptcls) & B (`187,442` ptcls).
- `state3_partly_J1736_sharpened_B-55.mrc` — Primary manually sharpened map (`B = -55.0 Å²`, CryoSPARC `J1760`).
- `state3_partly_J1736_local_filtered_B-55.mrc` — Local-resolution-filtered map (`B = -55.0 Å²`, CryoSPARC `J1766`).
- `state3_partly_J1736_pure_ligand_diff_B-55.mrc` — Receptor-subtracted pure N-terminal core density map at `B = -55.0 Å²`.
- `state3_partly_J1736_local_resolution.mrc` — 3D local resolution map (`Å`, `FSC = 0.5`, CryoSPARC `J1749`).
- `state3_partly_J1736_refinement_mask.mrc`, `state3_partly_J1736_classification_focus_mask.mrc`, `state3_partly_J1736_fsc_mask.mrc` — Refinement (`J1700`), classification (`J1710`), and FSC (`J1739`) masks.
- `state3_partly_J1736_fsc_curve.csv`, `state3_partly_J1736_fsc_cryosparc.txt`, `state3_partly_J1736_fsc_noisesub.xml`, `state3_partly_J1736_fsc_plot.png` — FSC data & plot (`J1743`, `FSC=0.143` at **`2.72 Å`**).
- `model3_partly_J1736_complex.pdb`, `model3_partly_J1736_complex.cif`, `model3_partly_J1736_cortistatin14_chainA.pdb` — Phenix-refined atomic model of the ordered buried `Pro1–Thr9` agonist core (`Phe10–Lys14` disordered in solvent & omitted; `Clashscore = 0.00`, `MolProbity = 0.88`).

#### 5. `state4_poorly_ordered_cortistatin14_J1737/` — State 4: Poorly Ordered / Pose-Mixed Cortistatin-14 (`565,044` ptcls, `2.71 Å`)
- `state4_poorly_J1737_unsharpened_map.mrc` — Gold-standard unsharpened reconstruction (`J1737_volume_map.mrc`).
- `state4_poorly_J1737_half_map_A.mrc` & `state4_poorly_J1737_half_map_B.mrc` — Independent gold-standard Half-Maps A (`282,549` ptcls) & B (`282,495` ptcls).
- `state4_poorly_J1737_sharpened_B-55.mrc` — Manually sharpened map (`B = -55.0 Å²`, CryoSPARC `J1761`).
- `state4_poorly_J1737_local_filtered_B-55.mrc` — Local-resolution-filtered map (`B = -55.0 Å²`, CryoSPARC `J1767`).
- `state4_poorly_J1737_pure_ligand_diff_B-55.mrc` — Receptor-subtracted pocket density showing fragmented pose-mixed islands.
- `state4_poorly_J1737_local_resolution.mrc` — 3D local resolution map (`Å`, `FSC = 0.5`, CryoSPARC `J1750`).
- `state4_poorly_J1737_refinement_mask.mrc`, `state4_poorly_J1737_classification_focus_mask.mrc`, `state4_poorly_J1737_fsc_mask.mrc` — Refinement (`J1700`), classification (`J1710`), and FSC (`J1739`) masks.
- `state4_poorly_J1737_fsc_curve.csv`, `state4_poorly_J1737_fsc_cryosparc.txt`, `state4_poorly_J1737_fsc_noisesub.xml`, `state4_poorly_J1737_fsc_plot.png` — FSC data & plot (`J1744`, `FSC=0.143` at **`2.71 Å`**; peptide left unmodelled due to pose mixing).

#### 6. `parent_focused_receptor_consensus_J1702/` — Parent Locally Refined MRGPRX2 + Cortistatin-14 Consensus (`1,894,488` ptcls, `2.60 Å`)
- `receptor_consensus_J1702_unsharpened_map.mrc` — Gold-standard unsharpened locally refined map (`J1702_003_volume_map.mrc`).
- `receptor_consensus_J1702_half_map_A.mrc` & `receptor_consensus_J1702_half_map_B.mrc` — Independent gold-standard Half-Maps A (`947,227` ptcls) & B (`947,261` ptcls).
- `receptor_consensus_J1702_sharpened_B-55.mrc` — Optimal gentle manually sharpened map (`B = -55.0 Å²`, CryoSPARC `J1762`).
- `receptor_consensus_J1702_local_filtered_B-55.mrc` — Local-resolution-filtered map (`B = -55.0 Å²`, CryoSPARC `J1768`).
- `receptor_consensus_J1702_auto_sharpened_B-100.6.mrc` — CryoSPARC auto-sharpened map (`B = -100.6 Å²`, sharp 7-TM side chains, conformationally averaged upper peptide).
- `receptor_consensus_J1702_local_resolution.mrc` — 3D local resolution map (`Å`, `FSC = 0.5`, CryoSPARC `J1751`; `2.39 Å` 7-TM core, `2.49 Å` buried anchor).
- `receptor_consensus_J1702_refinement_mask.mrc` — Static Local Refinement mask (`J1700.imported_mask_1`).
- `receptor_consensus_J1702_fsc_mask.mrc` — Dedicated G-protein-free Receptor + Cortistatin-14 FSC mask (`J1739.imported_mask_1`).
- `receptor_consensus_J1702_fsc_curve.csv`, `receptor_consensus_J1702_fsc_cryosparc.txt`, `receptor_consensus_J1702_fsc_noisesub.xml`, `receptor_consensus_J1702_fsc_plot.png` — Official `J1745` FSC data & plot (`FSC=0.143` at **`2.60 Å`**).

#### 7. `whole_complex_consensus_J1695/` — Whole-Complex Post-RBMC Unbinned Consensus (`1,894,488` ptcls, `2.27 Å`)
- `whole_complex_J1695_unsharpened_map.mrc` — Gold-standard unsharpened whole-complex map (`J1695_008_volume_map.mrc`).
- `whole_complex_J1695_half_map_A.mrc` & `whole_complex_J1695_half_map_B.mrc` — Independent gold-standard Half-Maps A & B.
- `whole_complex_J1695_auto_sharpened_B-94.6.mrc` — CryoSPARC auto-sharpened map (`B = -94.6 Å²`, `2.05 Å` band-limit).
- `whole_complex_J1695_refinement_mask.mrc` — `J1695` refinement mask (`J1695_008_volume_mask_refine.mrc`; all ones under `dynamic_mask_start_res = 1.0 Å` unmasked Non-Uniform regularisation).
- `whole_complex_J1695_fsc_mask_auto.mrc` — Auto-tightened whole-complex FSC mask (`J1695_008_volume_mask_fsc_auto.mrc`).
- `whole_complex_J1695_fsc_curve.csv` & `whole_complex_J1695_fsc_plot.png` — Gold-standard FSC table & plot (`FSC=0.143` at **`2.27 Å` corrected / `2.26 Å` tight**).

### Consolidated Atomic Models & Validation Reports (`models/`)
- `models/model1_cyclic_J1734_complex.pdb`, `models/model1_cyclic_J1734_complex.cif`, `models/model1_cyclic_J1734_cortistatin14_chainA.pdb` — State 1 Pooled Cyclic model (`2.72 Å`).
- `models/model1b_pure_cyclic_J1738_complex.pdb`, `models/model1b_pure_cyclic_J1738_complex.cif`, `models/model1b_pure_cyclic_J1738_cortistatin14_chainA.pdb` — State 1b Pure Cyclic `C1` model (`2.77 Å`).
- `models/model2_linear_J1735_complex.pdb`, `models/model2_linear_J1735_complex.cif`, `models/model2_linear_J1735_cortistatin14_chainA.pdb` — State 2 Linear TCEP-Reduced model (`2.69 Å`).
- `models/model3_partly_J1736_complex.pdb`, `models/model3_partly_J1736_complex.cif`, `models/model3_partly_J1736_cortistatin14_chainA.pdb` — State 3 Partly Ordered `Pro1–Thr9` core model (`2.72 Å`).
- `models/mrgprx2_pocket_framework_chainR.pdb` — De novo `phenix.map_to_model` 180-residue poly-Ala/Gly MRGPRX2 7-TM & orthosteric pocket framework (`Chain R`).
- `models/p16_models_validation_report.json` — Complete MolProbity geometry, Map–Model FSC (`Full`, `Half-A`, `Half-B`), Pintilie atomic Q-score, per-residue `CC_mask`, and `+1 / -1 / Reversed N↔C` sequence-register decoy validation report.
- `models/p16_sharpening_summary.json` & `models/p16_bfactor_scan_metrics.json` — Quantitative sharpening optimization and `DeepEMhancer` half-map audit metrics.

### Key Diagnostic Summary Figures (`figures/`)
- `figures/01_p09_whole_complex_consensus_2.27A.png` — Final `2.27 Å` unbinned post-RBMC whole-complex consensus summary (`J1695`).
- `figures/02_p11_global_vs_local_ctf_aberrations.png` — Per-session optical aberration phase residuals & controlled `homo_reconstruct` benchmark (`J1586`–`J1592`).
- `figures/03_p12_rbmc_doseweight_spatial_prior_fix.png` — Default vs `1/5 ×` spatial-prior 60-frame empirical dose weights & `0.91 Å/px` polishing (`J1600`–`J1690`).
- `figures/04_p13_receptor_local_refinement_and_streak_audit.png` — `27.12°` membrane-tilted local refinement comparison & zero-radial-streak audit (`J1702`).
- `figures/05_p14_all10_cortistatin14_difference_maps.png` — All 10 full-sampling de novo receptor-subtracted cortistatin-14 class surfaces (`J1728`).
- `figures/06_p14_separated_cortistatin14_states_overview.png` — Gold-standard separated cortistatin-14 binding states (`J1734`–`J1738`).
- `figures/07_p15_fsc_mask_audit_and_local_resolution.png` — Official `Validation (FSC)` curves & 3D local-resolution anatomy across states (`J1739`–`J1751`).
- `figures/08_p16_sharpening_optimization_B-55.png` — Quantitative B-factor continuity/SNR optimization & `DeepEMhancer` audit (`J1753`–`J1768`).
- `figures/09_p16_cortistatin14_models_in_cryoem_density.png` — Refined Cyclic, Pure-Cyclic, Linear-Reduced, and Partly-Ordered cortistatin-14 atomic models in `-55 Å²` cryo-EM density mesh.
- `figures/10_p16_redox_superposition_register_proof_and_fsc.png` — 3D state superposition, `+1/-1/Reversed` sequence-register proof, half-map Map–Model FSC cross-validation, and per-residue Q-score profile.
