# EMPIAR-10853 Deliverables — MRGPRX2 Bound to Cortistatin-14 (Gαq–Gβ1–Gγ2–scFv16)

- **CryoSPARC Project / Workspace**: `P4` / `mon_e1_arm2m_rep1` (`W22`)
- **Voxel Grid (all final maps & masks)**: `320 × 320 × 320` voxels, unbinned **`0.91 Å/px`** (Nyquist `1.82 Å`), right-handed hand quantitatively verified (`J1282` α-helix fit `corr = 0.690` vs mirror `0.371`).
- **Atomic Model**: Not included (optional in project brief; no internet/external PDB template available). All structural conclusions are established directly from gold-standard half-map-verified `2.28–2.84 Å` cryo-EM density maps.

---

## Headline Summary of Handed-In Final Maps

| Directory | CryoSPARC Map Job | State / Role | Particles (% of 1.75M) | Official `validation` Job | FSC Mask | Corrected GSFSC (0.143) | Inner-Peptide LocRes Med (IQR) | Primary Sharpening (`sharpen` / `local_filter`) |
|---|---|---|---:|---|---|---:|---|---|
| `maps/01_consensus_full_complex_J1383/` | **`J1383`** | Full-Complex Post-RBMC Consensus | 1,752,085 (100.0%) | `J1451` / `J1453` | `J1383.mask_fsc_auto` / `J1452` | **`2.28 Å`** (`2.68 Å` rec+lig) | 3.42 Å (3.07–4.29) | `B = −60.0 Å²` (`J1479`) |
| `maps/02_receptor_local_consensus_J1394/` | **`J1394`** | Locally Refined MRGPRX2+Ligand Consensus | 1,752,085 (100.0%) | `J1454` | `J1452` (Opt Rec+Lig) | **`2.63 Å`** | 3.41 Å (3.01–4.42) | `B = −55.0 Å²` (`J1474`) & `local_filter` (`J1482`) |
| `maps/03_state1_deep_cyclic_pure_B-C8_J1439/` | **`J1439`** | **State 1 (`Pure B-C8`)**: Deep-Seated Compact Cyclic Core | 170,424 (9.7%) | `J1455` | `J1452` (Opt Rec+Lig) | **`2.84 Å`** | **`3.06 Å`** (2.94–3.15) | `B = −50.0 Å²` (`J1472`) & `local_filter` (`J1480`) |
| `maps/04_state2_circular_ring_pure_B-C9_J1440/` | **`J1440`** | **State 2 (`Pure B-C9`)**: Upper-Mouth Closed Circular Ring *(disulfide-intact cyclic)* | 175,520 (10.0%) | `J1456` | `J1452` (Opt Rec+Lig) | **`2.81 Å`** | **`3.05 Å`** (2.98–3.15) | `B = −50.0 Å²` (`J1470`) & `local_filter` (`J1471`) |
| `maps/05_state3_linear_bridge_pure_B-C3_J1441/` | **`J1441`** | **State 3 (`Pure B-C3`)**: Elevated Linear-Extended Bridge *(TCEP-reduced linear)* | 181,114 (10.3%) | `J1457` | `J1452` (Opt Rec+Lig) | **`2.83 Å`** | **`3.10 Å`** (2.99–3.24) | `B = −50.0 Å²` (`J1473`) & `local_filter` (`J1481`) |
| `maps/06_pool1_compact_cyclic_C4C5C8_J1435/` | **`J1435`** | Exhaustive Pool 1: Compact Cyclic-Seated (`C4+C5+C8`) | 516,238 (29.5%) | `J1458` | `J1452` (Opt Rec+Lig) | **`2.70 Å`** | 3.29 Å (3.00–3.63) | `B = −50.0 Å²` (`J1475`) |
| `maps/07_pool2_arched_extended_C3C9_J1436/` | **`J1436`** | Exhaustive Pool 2: Upper-Pocket Arched/Extended (`C3+C9`) | 356,634 (20.4%) | `J1459` | `J1452` (Opt Rec+Lig) | **`2.76 Å`** | 3.14 Å (3.00–3.33) | `B = −50.0 Å²` (`J1476`) |
| `maps/08_pool3_partly_ordered_C1C2_J1437/` | **`J1437`** | Exhaustive Pool 3: Partly Ordered Intermediate (`C1+C2`) | 346,960 (19.8%) | `J1460` | `J1452` (Opt Rec+Lig) | **`2.77 Å`** | 3.22 Å (3.07–3.36) | `B = −50.0 Å²` (`J1477`) |
| `maps/09_pool4_poorly_ordered_apo_C0C6C7_J1438/` | **`J1438`** | Exhaustive Pool 4: Poorly Ordered / Apo-like (`C0+C6+C7`) | 532,113 (30.4%) | `J1461` | `J1452` (Opt Rec+Lig) | **`2.70 Å`** | 3.32 Å (3.06–3.62) | `B = −50.0 Å²` (`J1478`) |

> **Recommended primary maps for inspecting cortistatin-14 binding**: Use the three highest-purity ordered conformational states **`J1439`** (Deep-Seated Compact Cyclic Core), **`J1440`** (Upper-Mouth Closed Circular Ring), and **`J1441`** (Elevated Linear-Extended Bridge) — each sharpened with CryoSPARC Manual-B (`B = −50.0 Å²`) or Local Filter (`local_filter`) — alongside the `2.63 Å` locally refined MRGPRX2 consensus map **`J1394`** (`B = −55.0 Å²` / `local_filter`). Pools `J1435`–`J1438` provide an exhaustive 100%-particle accounting of all `1,751,945` classified particles.

---

## Directory & File Inventory

### Top-Level Documentation & Validation Tables
- `README.md` — This file: complete inventory and description of all handed-in deliverables.
- `route.md` — Scientific account of the end-to-end processing route: what was tried, what was kept or dropped, and quantitative justification for each decision.
- `validation_summary.md` — Master validation table (GSFSC corrected/tight/unmasked/0.500, phase-randomization start, 7TM/EC-pocket/inner-peptide local resolution medians & IQRs, Orientation Diagnostics `cFAR`/`tFAR`/`SCF*`, Guinier B-factors).
- `validation_summary.csv` — Machine-readable CSV version of `validation_summary.md`.
- `../notebook.md` — Full chronological lab notebook documenting every step, job ID, parameter, plot, and decision.

### `masks/` — Refinement, Classification, and FSC Masks (`320³`, `0.91 Å/px`)
- `Mask_Refine_FullComplex_J1383.mrc` — Refinement mask output from full-complex consensus NU-Refinement `J1383` (`refine_dynamic_mask_start_res=1.0`, spherical/inactive solvent mask).
- `Mask_TMD_Tight_refinement_J1393.mrc` — Tight MRGPRX2 7TM + extracellular pocket soft mask (`plane_val <= 161`, `4 px` dilate, `20 px` raised-cosine soft pad; ~87% of detergent micelle excluded) used for focused Local Refinement **`J1394`** (`J1393.imported_mask_1`).
- `Mask_Ligand_Pocket_Wide_class3d_J1417.mrc` — 25°-tilted soft ellipsoidal focus mask (`29.2 Å` core, `8 px` soft edge, centered at `(166, 151, 111)`, 100% inside `J1393`) covering the full cortistatin-14 orthosteric cavity and contacting EC loop rims, used for focused 3D Classification **`J1419`** (`J1417.imported_mask_1`).
- `Mask_FSC_ReceptorLigand_Opt_J1452.mrc` — Canonical optimized Receptor+Ligand FSC evaluation mask (`plane_val <= 151`, `5 px` dilate, `16 px` raised-cosine soft edge; **`100.00%`** peptide coverage inside `mask >= 0.99`, **`0.000%`** G-protein core inside `>= 0.99` and `0.304%` inside `>= 0.50`) used for official CryoSPARC `validation` (`J1453`–`J1461`), `orientation_diagnostics` (`J1462`–`J1469`), and `sharpen` (`J1470`, `J1472`–`J1478`) (`J1452.imported_mask_1`).
- `Mask_FSC_FullComplex_J1383_autotight.mrc` — CryoSPARC auto-tightened full-complex solvent mask from `J1383`, used for official full-complex GSFSC validation (`J1451`, `2.28 Å`) and full-complex sharpening (`J1479`).

### `maps/` — Self-Contained Per-State Map Suites
Each subdirectory under `maps/` is completely self-contained and includes:
- `*_unsharpened.mrc` — Raw gold-standard unsharpened reconstruction (`320³`, `0.91 Å/px`).
- `*_half_A.mrc`, `*_half_B.mrc` — Independent gold-standard half maps (`320³`, `0.91 Å/px`).
- `*_sharpened_B-XX_Jxxxx.mrc` — Primary scientifically rigorous sharpened map generated via CryoSPARC `sharpen` (`B = −60 Å²` for `J1383`, `−55 Å²` for `J1394`, `−50 Å²` for `J1435`–`J1441`; verified `0.00%` hallucination against independent half maps).
- `*_localfilter_Jxxxx.mrc` *(in `02`, `03`, `04`, `05`)* — Co-recommended CryoSPARC `local_filter` map (`localfilter_use_mask=false`), filtering the `2.5–2.8 Å` 7TM core sharply while preserving unbroken `3.05–3.10 Å` cortistatin-14 density (`0.00%` hallucination, highest Dice overlap `0.774` with Half-A ∩ Half-B).
- `*_mask_refine*.mrc` — Refinement mask used for that map's pose alignment (`J1383` full-complex mask for `01`; `J1393` `Mask_TMD_Tight` used in `J1394` for `02`–`09`), plus `*_mask_class3d_focus_J1417.mrc` for classified states `03`–`09`.
- `*_mask_fsc*.mrc` — FSC evaluation mask used for official resolution reporting (`J1383` auto-tight + `J1452` for `01`; canonical optimized Receptor+Ligand mask `J1452` for `02`–`09`).
- `*_locres_Jxxxx.mrc` — CryoSPARC `local_resolution` (`FSC = 0.143`) voxel map (`Å`).
- `*_fsc_*.csv`, `*_fsc_*.txt`, `*_fsc_*_noisesub.xml`, `*_fsc_*.png` — Official CryoSPARC `validation` Gold-Standard FSC curves in CSV, native CryoSPARC `.txt`, EMDB XML, and official plot PNG formats.

### `fsc_curves/` — Combined & Per-Map Official FSC Tables & Plots
- `all_maps_official_fsc_curves.csv` — Combined CSV of all 10 official CryoSPARC `validation` runs (`J1451`, `J1453`–`J1461`).
- Per-map `.csv`, native CryoSPARC `.txt`, EMDB `*_fsc_mask_noisesub.xml`, and official CryoSPARC `*_cs_val_fsc.png` plots for all 10 validation jobs (`J1451`, `J1453`–`J1461`).

### `figures/` — Key Validation, Diagnostic & Structural Interpretation Figures
- `p12_doseweights_default_vs_fixed.png` — Proof of RBMC spurious late-frame dose-weight rebound in both sessions and its elimination via 1/5th spatial prior override (`J1352`–`J1355`).
- `p12_fsc_comparison.png` — Consensus resolution progression (`2.90 → 2.54 → 2.28 Å`) smashing the 256-px Nyquist limit via unbinned `320 px` (`0.91 Å/px`) RBMC.
- `p13_locres_comparison.png` & `p13_overfitting_audit_slices.png` — Apples-to-apples receptor Local Refinement gain (`+0.20 Å` EC pocket median) and proof of zero radial overfitting streaks in `J1394`.
- `pocket_clustering_and_reproducibility.png` — Cross-run reproducibility (`χ² = 278,578`, up to 14× selectivity) across independent focused 3D Classifications (`J1418`/`J1433` vs `J1419`/`J1434`).
- `final_ordered_states_spotlight_3D.png` & `final_4pooled_states_3D_comparison.png` — Multi-angle 3D visualizations of the separated cortistatin-14 conformations (`J1439`, `J1440`, `J1441`, and Pools `J1435`–`J1438`) vs parent `J1394`.
- `final_fsc_mask_verification_overlay.png` — Verification that canonical FSC mask `J1452` encloses `100.00%` of cortistatin-14 density across all states while strictly excluding G-protein (`0.000%` inside `>=0.99`).
- `official_gsfsc_curves_comparison.png` & `orientation_diagnostics_and_locres_summary.png` — Official GSFSC + phase-randomized control curves, `cFAR`/`SCF*` zero-view-bias proof (`SCF* = 0.884–0.893`, `0.00%` empty bins), and anatomical local resolution breakdown.
- `p16_bfactor_sweep_comparison.png` — B-factor optimization sweep justifying `B = −50 / −55 / −60 Å²` over auto-sharpening (`−88` to `−102 Å²`).
- `p16_halfmap_reproducibility_audit.png` — Independent Half-Map A vs Half-Map B proof (`CC_half = 0.724–0.747` vs cross-state `0.197–0.459`) of all three pure cortistatin-14 conformations.
- `p16_postprocessing_faithfulness_comparison.png` — Quantitative faithfulness comparison of Unsharpened, CryoSPARC Manual-B, CryoSPARC Local Filter, DeepEMhancer, and EMReady against Half-A ∩ Half-B.
- `p16_structural_interpretation_panel.png` — Hero structural interpretation figure showing high-resolution map features (`2.28–2.84 Å`), conserved deep orthosteric anchor (`CC = 0.44–0.62`), and diverging solvent-exposed cyclic ring vs linear bridge conformations (`CC = 0.13`).
