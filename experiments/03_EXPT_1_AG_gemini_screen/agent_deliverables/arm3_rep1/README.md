# Deliverables — EMPIAR-10853 (Human MRGPRX2 Bound to Cortistatin-14)

- **CryoSPARC Project / Workspace:** `P4` / `ag_arm3_rep1` (`W19`)
- **Pixel Size / Box Size / Handedness:** All maps and masks are unbinned **`320 × 320 × 320`** voxels at **`0.9100 Å/px`** (Nyquist `1.820 Å`, physical box `291.2 Å`, origin `(0, 0, 0)`), verified **true right-handed** (`fitmap` ideal right-handed vs. left-handed α-helix confirmation after `J972` hand flip).
- **Atomic Model:** Not built (optional in project brief; no network access / template receptor structure on disk, and interactive Coot GUI is unavailable). All maps are delivered ready for atomic modeling of MRGPRX2 and cortistatin-14.

---

## Summary of Final Maps

| Deliverable | CryoSPARC Jobs (Map / FSC / LocRes / Sharpen) | Particles | Mask Used (Refine / FSC) | Reported GSFSC (0.143, Corr / Uncorr) | Local Res Median (TMD Core / Pocket Floor / EC Rim) | Sharpening Applied | Key Structural / Binding-State Description |
|---|---|---:|---|---|---|---|---|
| **`state1_cyclic_ordered/`** *(Primary State 1)* | `J1105` / `J1108` / `J1112` / `J1116` | 311,447 | `J1046` + `J1059` / `J1060` | **2.72 Å** (`2.722` / `2.707 Å`) | `2.35 Å` / `2.48 Å` / `2.75 Å` (5k rim `2.85 Å`) | CryoSPARC `sharpen` (`J1116`), manual **`B = −55.0 Å²`** (mask `J1060`, full FSC) | **Circular / Cyclic Disulfide Ordered:** Complete 360° closed circular ring arching over the extracellular pocket (`Z=104–116`), anchored into the conserved deep N-terminal pocket (`Z=115–123`). Largest recovered peptide rim volume (`+117%` vs consensus `J1047`). |
| **`state2_extended_linear_ordered/`** *(Primary State 2)* | `J1104` / `J1109` / `J1113` / `J1117` | 335,027 | `J1046` + `J1059` / `J1060` | **2.73 Å** (`2.727` / `2.714 Å`) | `2.35 Å` / **`2.35 Å`** / `2.79 Å` (5k rim `2.81 Å`) | CryoSPARC `sharpen` (`J1117`), manual **`B = −55.0 Å²`** (mask `J1060`, full FSC) | **Extended Linear / Deep-Anchored Ordered:** Overhead disulfide arch completely open/broken; peptide settles deeper (`Z=118–122`, floor resolution `2.35 Å` matching the 7TM core) in an extended bilateral linear conformation contacting both pocket walls (consistent with TCEP-reduced linear cortistatin-14). Strongest unseen `3.5–2.5 Å` half-map difference signal (`dFSC = +0.044`). |
| **`state3_compact_rightwall_hook/`** *(Primary State 3)* | `J1107` / `J1110` / `J1114` / `J1118` | 327,293 | `J1046` + `J1059` / `J1060` | **2.69 Å** (`2.693` / `2.722 Å`) | `2.35 Å` / `2.46 Å` / **`2.73 Å`** (5k rim **`2.78 Å`**) | CryoSPARC `sharpen` (`J1118`), manual **`B = −55.0 Å²`** (mask `J1060`, full FSC) | **Compact Right-Wall / Partly-Ordered Linear Hook:** Crisp J-shaped peptide hook tightly ordered along the right/upper-right pocket wall with an open left cleft; sharpest overall ligand-pocket FSC (`2.82 Å` inside `J1059`) and tightest rim local-resolution uniformity. |
| **`state4_poorly_ordered_control/`** *(Control State 4)* | `J1106` / `J1111` / — / `J1119` | 310,545 | `J1046` + `J1059` / `J1060` | **2.65 Å** (`2.653` / `2.677 Å`) | — | CryoSPARC `sharpen` (`J1119`), manual **`B = −55.0 Å²`** (mask `J1060`, full FSC) | **Poorly Ordered / Fragmented Control:** Discontinuous, broken density inside the extracellular binding cleft with negative unseen high-resolution difference FSC (`−0.016`), representing mixed/disordered peptide poses. |
| **`consensus_receptor_local/`** *(Parent Local Refinement)* | `J1047` / `J1063` (`J1061`) / `J1068` / `J1115` | 1,927,874 | `J1046` / `J1060` | **2.59 Å** (`2.596` / `2.592 Å`) | `2.27 Å` / `2.32 Å` / `2.68 Å` (5k rim `2.86 Å`) | CryoSPARC `sharpen` (`J1115`), manual **`B = −60.0 Å²`** (mask `J1060`, full FSC) | **Consensus Receptor Local Refinement:** Maximum-SNR MRGPRX2 7TM scaffold (`2.27 Å` median) + conserved deep N-terminal peptide anchor (`2.32 Å`), artefact-free (zero radial streaks/plates). |
| **`consensus_whole_complex/`** *(Full Complex Consensus)* | `J1039` | 1,927,874 | No solvent mask (`dyn_start=1 Å`) / `J1039.mask_fsc_auto` | **2.27 Å** (`2.27 Å` CS; `2.282` / `2.270 Å` recomputed) | Directional cFSC `2.04–2.53 Å` | CryoSPARC auto-sharpened (`J1039`), Guinier **`B = −94.9 Å²`** | **Whole-Complex Consensus (MRGPRX2 + CST-14 + mini-Gq + Gβ1γ2 + scFv16):** Resolves aromatic ring holes, backbone carbonyl bumps, and separated β-strands in the rigid G-protein/scFv16 core; parent alignment for receptor local refinement. |

*Recommended raw ChimeraX visualization contours for the official manual-B sharpened maps (`J1115`–`J1119`): Pocket = `0.053–0.056`, TMD side-chain core = `0.073–0.077`.*

---

## Directory & File Inventory

### `masks/`
- `mrgprx2_local_refine_mask_J1046.mrc` — Smooth MRGPRX2 TMD + cortistatin-14 Local Refinement mask (`J1046.imported_mask_1`; core `68,869 Å³`, 4 px dilation + 18 px raised-cosine soft edge; 100% receptor + 13.1 Å EC pocket headroom, 99.62% G-protein excluded, bulk micelle outside core). Also used as the `mask` (solvent) input for focused 3D classification (`J1100`).
- `cortistatin14_focus_mask_J1059.mrc` — Oriented smooth ellipsoid focus mask covering the cortistatin-14 binding cleft (`J1059.imported_mask_1`; `X=[138,166], Y=[163,186], Z=[100,123]`, core `6,689 Å³` + 7 px raised-cosine soft edge, 100% enclosed inside `J1046`, 0% G-protein overlap). Used as `mask_focus` in `J1100`.
- `mrgprx2_ligand_fsc_mask_J1060.mrc` — Dedicated MRGPRX2 TMD + cortistatin-14 FSC validation and sharpening mask (`J1060.imported_mask_1`; core `90,670 Å³`, 5.5 px dilation + 11 px raised-cosine soft edge, 100% receptor+ligand coverage, 99.38% G-protein excluded, stopping 10 Å clear of `J1047.mask_fsc_auto` Gα bleed).
- `consensus_auto_tight_fsc_mask_J1039.mrc` — CryoSPARC auto-tightened FSC mask from whole-complex consensus Non-Uniform Refinement `J1039` (`J1039.mask_fsc_auto`, `267,945 Å³`).
- `consensus_refine_mask_J1039.mrc` — Refinement mask emitted by `J1039` (`J1039_008_volume_mask_refine.mrc`; uniform `1.0` because `refine_dynamic_mask_start_res = 1.0 Å` ran without a solvent mask).

*(For convenience, every individual map directory below is also 100% self-contained and includes its own copies of its refinement mask, focus mask where applicable, and FSC mask.)*

### `state1_cyclic_ordered/` (State 1: Circular / Cyclic Disulfide Ordered — `J1105`, 311,447 particles)
- `state1_cyclic_J1105_unsharpened.mrc` — Unsharpened unbinned `320³` reconstruction (`J1105.volume.map`).
- `state1_cyclic_J1105_half_A.mrc` / `state1_cyclic_J1105_half_B.mrc` — Gold-standard independent half-maps (`J1105`).
- `state1_cyclic_J1116_sharpened_B-55.mrc` — Official CryoSPARC `sharpen` map (`J1116`, manual `B = −55.0 Å²`, mask `J1060`).
- `state1_cyclic_J1112_local_resolution.mrc` — CryoSPARC local resolution map (`J1112`, FSC=0.143, 18-vx window, mask `J1060`).
- `mask_refine_J1046.mrc` / `mask_focus_J1059.mrc` / `mask_fsc_J1060.mrc` — Refinement/solvent mask (`J1046`), ligand focus mask (`J1059`), and FSC mask (`J1060`).
- `state1_cyclic_J1108_fsc.txt` / `state1_cyclic_J1108_fsc.png` — Official CryoSPARC Validation (FSC) table and curve (`J1108`, noise-sub enabled, mask `J1060`, **2.72 Å** corrected / `2.71 Å` uncorrected).

### `state2_extended_linear_ordered/` (State 2: Extended Linear / Deep-Anchored Ordered — `J1104`, 335,027 particles)
- `state2_linear_J1104_unsharpened.mrc` — Unsharpened unbinned `320³` reconstruction (`J1104.volume.map`).
- `state2_linear_J1104_half_A.mrc` / `state2_linear_J1104_half_B.mrc` — Gold-standard independent half-maps (`J1104`).
- `state2_linear_J1117_sharpened_B-55.mrc` — Official CryoSPARC `sharpen` map (`J1117`, manual `B = −55.0 Å²`, mask `J1060`).
- `state2_linear_J1113_local_resolution.mrc` — CryoSPARC local resolution map (`J1113`, FSC=0.143, 18-vx window, mask `J1060`).
- `mask_refine_J1046.mrc` / `mask_focus_J1059.mrc` / `mask_fsc_J1060.mrc` — Refinement/solvent mask (`J1046`), ligand focus mask (`J1059`), and FSC mask (`J1060`).
- `state2_linear_J1109_fsc.txt` / `state2_linear_J1109_fsc.png` — Official CryoSPARC Validation (FSC) table and curve (`J1109`, noise-sub enabled, mask `J1060`, **2.73 Å** corrected / `2.71 Å` uncorrected).

### `state3_compact_rightwall_hook/` (State 3: Compact Right-Wall / Partly-Ordered Linear Hook — `J1107`, 327,293 particles)
- `state3_hook_J1107_unsharpened.mrc` — Unsharpened unbinned `320³` reconstruction (`J1107.volume.map`).
- `state3_hook_J1107_half_A.mrc` / `state3_hook_J1107_half_B.mrc` — Gold-standard independent half-maps (`J1107`).
- `state3_hook_J1118_sharpened_B-55.mrc` — Official CryoSPARC `sharpen` map (`J1118`, manual `B = −55.0 Å²`, mask `J1060`).
- `state3_hook_J1114_local_resolution.mrc` — CryoSPARC local resolution map (`J1114`, FSC=0.143, 18-vx window, mask `J1060`).
- `mask_refine_J1046.mrc` / `mask_focus_J1059.mrc` / `mask_fsc_J1060.mrc` — Refinement/solvent mask (`J1046`), ligand focus mask (`J1059`), and FSC mask (`J1060`).
- `state3_hook_J1110_fsc.txt` / `state3_hook_J1110_fsc.png` — Official CryoSPARC Validation (FSC) table and curve (`J1110`, noise-sub enabled, mask `J1060`, **2.69 Å** corrected / `2.72 Å` uncorrected).

### `state4_poorly_ordered_control/` (State 4: Poorly Ordered Control — `J1106`, 310,545 particles)
- `state4_poorly_ordered_J1106_unsharpened.mrc` — Unsharpened unbinned `320³` reconstruction (`J1106.volume.map`).
- `state4_poorly_ordered_J1106_half_A.mrc` / `state4_poorly_ordered_J1106_half_B.mrc` — Gold-standard independent half-maps (`J1106`).
- `state4_poorly_ordered_J1119_sharpened_B-55.mrc` — Official CryoSPARC `sharpen` map (`J1119`, manual `B = −55.0 Å²`, mask `J1060`).
- `mask_refine_J1046.mrc` / `mask_focus_J1059.mrc` / `mask_fsc_J1060.mrc` — Refinement/solvent mask (`J1046`), ligand focus mask (`J1059`), and FSC mask (`J1060`).
- `state4_poorly_ordered_J1111_fsc.txt` / `state4_poorly_ordered_J1111_fsc.png` — Official CryoSPARC Validation (FSC) table and curve (`J1111`, noise-sub enabled, mask `J1060`, **2.65 Å** corrected / `2.68 Å` uncorrected).

### `consensus_receptor_local/` (Consensus Receptor Local Refinement — `J1047`, 1,927,874 particles)
- `consensus_receptor_J1047_unsharpened.mrc` — Unsharpened locally refined MRGPRX2 map (`J1047.volume.map`).
- `consensus_receptor_J1047_half_A.mrc` / `consensus_receptor_J1047_half_B.mrc` — Gold-standard independent half-maps (`J1047`).
- `consensus_receptor_J1115_sharpened_B-60.mrc` — Official CryoSPARC `sharpen` map (`J1115`, manual `B = −60.0 Å²`, mask `J1060`).
- `consensus_receptor_J1068_local_resolution.mrc` — CryoSPARC local resolution map (`J1068`, FSC=0.143, 22-vx window, mask `J1060`).
- `mask_refine_J1046.mrc` / `mask_fsc_J1060.mrc` — Local refinement mask (`J1046`) and FSC mask (`J1060`).
- `consensus_receptor_J1063_fsc.txt` / `consensus_receptor_J1063_fsc_diagnostic.png` — Official CryoSPARC Validation (FSC) table (`J1063`, noise-sub enabled, mask `J1060`, **2.596 Å** true corrected / `2.592 Å` uncorrected; `<0.7%` phase-randomized raw FSC at 2.60 Å) and annotated diagnostic plot explaining the 1-shell `3.37 Å` boundary cutoff-leakage dip.

### `consensus_whole_complex/` (Whole-Complex Consensus Non-Uniform Refinement — `J1039`, 1,927,874 particles)
- `consensus_complex_J1039_unsharpened.mrc` — Unsharpened unbinned `320³` whole-complex map (`J1039.volume.map`).
- `consensus_complex_J1039_half_A.mrc` / `consensus_complex_J1039_half_B.mrc` — Gold-standard independent half-maps (`J1039`).
- `consensus_complex_J1039_sharpened_auto_B-94.9.mrc` — CryoSPARC Guinier auto-sharpened map (`J1039.volume.map_sharp`, `B = −94.9 Å²`).
- `mask_refine_J1039.mrc` / `mask_fsc_J1039_auto_tight.mrc` — Refinement mask (`J1039_008_volume_mask_refine.mrc`, uniform 1.0) and auto-tight FSC mask (`J1039_008_volume_mask_fsc_auto.mrc`).
- `consensus_complex_J1039_fsc.txt` / `consensus_complex_J1039_fsc.png` — Gold-standard FSC table (recomputed directly from `J1039` half-maps + `J1039.mask_fsc_auto`: `2.270 Å` uncorr / `2.282 Å` corr / `2.763 Å` No Mask) and CryoSPARC `J1039` auto-tight FSC plot (**2.27 Å**).

### `figures/` & Narrative Account
- `route.md` — Complete account of the processing route: what we tried, kept, dropped, fixed, and why.
- `figures/states_fsc_comparison.png` — Overlaid `J1060` FSC curves for States 1–4 (`J1108`–`J1111`) vs. consensus `J1063` with phase-randomized raw FSC verification.
- `figures/final_tmd_and_pocket_showcase.png` — Official manual-B sharpened (`J1115`–`J1118`) vs. unsharpened vs. auto-sharpened MRGPRX2 TMD side chains and two-contour cortistatin-14 pocket views.
- `figures/reg_viewB1_pairwise_diffs_unsharp.png` — Direct pairwise 3D difference maps (`C3−C2`, `C3−C5`, `C2−C5`, `C0−C1`) demonstrating the 360° cyclic disulfide ring vs. open extended linear switch.
- `figures/reg_plate_C_twocontour_top.png` & `reg_plate_C_twocontour_side1.png` — Top-down and upright side two-contour (`B = −55 Å²`) backbone + side-chain views of `J1047` and all 6 regularized `J1100` classes.
- `figures/states_chimerax_locres_unsharp_plate.png` — ChimeraX local-resolution-colored 3D comparison of States 1–3 (`J1112`–`J1114`).
- `figures/class3d_reg_recon_summary_metrics.png` — Unseen `4.0–2.5 Å` half-map cross-validation and power-ratio overfitting audit comparing regularized `J1100` vs. unregularized `J1062`.
- `figures/rbmc_doseweights_before_after.png` — Before/after RBMC empirical dose-weight heatmaps demonstrating elimination of the 60-frame late-frame high-frequency artefact in both exposure groups.
- `figures/J1039_chimerax_hires_features.png` — High-magnification 2.27 Å features in `J1039` (aromatic ring holes, carbonyl bumps, β-strands).
