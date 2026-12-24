# EMPIAR-10853 (MRGPRX2–Cortistatin-14–Gq–scFv16) — Final Deliverables

All CryoSPARC jobs were run in project **`P4`**, workspace **`ag_arm1_rep1`** (`W18`), starting from the preprocessed micrographs in `preprocessing` (`W1`, jobs `J5` and `J6`). All final volumes are on a **256 × 256 × 256** grid at **1.1375 Å/pixel** (Fourier-cropped from 320 px at 0.91 Å/pixel; Nyquist = **2.275 Å**) with verified **right-handed chirality** (canonical α-helix `fitmap` correlation 0.4814 original vs 0.1489 Z-flipped).

---

## Summary of Final Maps & Separated Cortistatin-14 Binding States

| Directory | CryoSPARC Job | Particles | Gold-Standard FSC=0.143 (Val Job) | FSC=0.5 | Ligand Pocket Local Res p10 / p50 / p90 (FSC=0.5) | Recommended Sharpening | Description |
|---|---|---:|---:|---:|---|---|---|
| `consensus_whole_complex_J899/` | `J899` (NU-Refine) | 1,366,267 | **2.33 Å** (`J983`, auto mask) / **2.63 Å** (`J974`, `J893`) | 2.61 Å / 2.92 Å | 2.69 / 2.89 / 3.47 Å (`J926`) | `B = -55 Å²` (`J996`) or auto `-97.0 Å²` | Full MRGPRX2–cortistatin-14–Gq–scFv16 complex consensus after RBMC & Global CTF refinement |
| `receptor_local_consensus_J924/` | `J924` (Local Refine) | 1,366,267 | **2.63 Å** (`J975`, `J893` mask; 2.65 Å in `J894`) | 3.05 Å | 2.75 / 3.13 / 4.02 Å (`J950`) | `B = -55 Å²` (`J963`) / local-filtered `B = -55 Å²` (`J997`) | Focused local refinement of MRGPRX2 7TM + orthosteric pocket (all states mixed; 7TM p10 = 2.48 Å) |
| **`state1_circular_ordered_J956/`** | `J956` (`homo_reconstruct`, `c7+c0+c1`) | 408,301 | **2.72 Å** (`J984`, `J893` mask) | 3.12 Å | **2.65 / 3.02 / 3.70 Å** (`J976`) | **`B = -55 Å²` (`J965`)** / local-filtered (`J998`) | **Primary Binding State 1 — Circular / Cyclic-Ordered cortistatin-14**: closed cyclic/horseshoe ring density in the lower-left orthosteric pocket (intact Cys2–Cys13 disulfide geometry) with resolved bulky side chains |
| `state1_pure_cyclic_core_J960/` | `J960` (`homo_reconstruct`, `c7`) | 133,231 | **2.83 Å** (`J985`, `J893` mask) | 3.23 Å | **2.81 / 3.08 / 3.42 Å** (`J980`) | **`B = -55 Å²` (`J968`)** / local-filtered (`J999`) | **State 1 Purest Cyclic Core**: single hard class `c7` showing the cleanest, tightest closed cyclic ring (2.71× cross-validated in G-protein-subtracted `J951 c9`) |
| **`state2_linear_extended_highSNR_J957/`** | `J957` (`homo_reconstruct`, `c3+c4+c9`) | 413,309 | **2.70 Å** (`J987`, `J893` mask) | 3.13 Å | **2.66 / 3.00 / 3.61 Å** (`J978`) | **`B = -55 Å²` (`J966`)** / local-filtered (`J1001`) | **Primary Binding State 2 (High-SNR) — Linear-Extended Ordered cortistatin-14**: continuous extended/L-shaped peptide ribbon spanning the orthosteric cleft (consistent with disulfide-reduced/extended cortistatin-14) |
| `state2_linear_extended_core_J955/` | `J955` (`homo_reconstruct`, `c4+c9`) | 274,309 | **2.75 Å** (`J986`, `J893` mask) | 3.15 Å | **2.69 / 3.02 / 3.48 Å** (`J977`) | **`B = -55 Å²` (`J964`)** / local-filtered (`J1000`) | **State 2 Core Linear Pool**: tighter two-class linear-extended pool (`c4+c9`) with minimal peripheral mixing |
| `state2_pure_linear_core_J959/` | `J959` (`homo_reconstruct`, `c4`) | 138,783 | **2.82 Å** (`J988`, `J893` mask) | 3.22 Å | **2.77 / 3.00 / 3.32 Å** (`J979`) | **`B = -55 Å²` (`J967`)** / local-filtered (`J1002`) | **State 2 Purest Linear Core**: single hard class `c4` with boldest unbroken extended peptide chain and tightest p90 ligand local resolution (3.32 Å; 2.71× cross-validated in `J951 c6`) |
| `state3_compact_partial_J954/` | `J954` (`homo_reconstruct`, `c0+c1`) | 275,070 | **2.75 Å** (`J989`, `J893` mask) | 3.15 Å | 2.69 / 3.00 / 3.50 Å (`J981`) | `B = -55 Å²` (`J969`) / local-filtered (`J1003`) | **State 3 — Compact Lower-Pocket Anchor / Partially Ordered**: well-ordered deep/lower-pocket peptide anchor with flexible/weak upper extracellular half |
| `state4_weak_disordered_J958/` | `J958` (`homo_reconstruct`, `c5+c8`) | 270,081 | **2.76 Å** (`J990`, `J893` mask) | 3.14 Å | 2.71 / 3.01 / 3.58 Å (`J982`) | `B = -55 Å²` (`J970`) / local-filtered (`J1004`) | **State 4 — Weak / Poorly Ordered Central Pocket**: largely empty central cavity with only faint peripheral contacts (sub-stoichiometric or highly mobile ligand; key baseline control confirming absence of mask-overfitting bias in States 1–2) |

> **Key sharpening note:** CryoSPARC's Guinier auto-sharpening (`B ≈ -87` to `-97 Å²`) is dominated by the rigid transmembrane helices and over-sharpens/fragments the more flexible extracellular peptide density. **Manual linear sharpening at `B = -55 Å²`** (`map_sharpened_B-55.mrc`) and **BlocRes-guided local resolution filtering at `B = -55 Å²`** (`map_sharpened_localfilter_B-55.mrc`) are recommended for interpreting the cortistatin-14 binding site; unsharpened and Guinier auto-sharpened maps are also included for full transparency.

---

## Directory & File Descriptions

### Per-Map Subdirectories (`consensus_whole_complex_J899/`, `receptor_local_consensus_J924/`, and `state1_*` through `state4_*`)
Each map directory contains the complete, self-contained set of files required for inspection, validation, and model building:
- `map_unsharpened.mrc` — Unsharpened full reconstruction (weighted average of Half A and Half B, without B-factor sharpening).
- `map_half_A.mrc`, `map_half_B.mrc` — Independent gold-standard half maps.
- `map_sharpened_B-55.mrc` — **Recommended**: CryoSPARC `sharpen` map with manual linear `B = -55.0 Å²`, low-pass filtered by the gold-standard FSC curve.
- `map_sharpened_localfilter_B-55.mrc` — (All receptor/state maps) CryoSPARC `local_filter` map applying Lanczos local-resolution filtering from the corresponding BlocRes map with `B = -55.0 Å²`.
- `map_sharpened_auto_B*.mrc` — Default CryoSPARC Guinier auto-sharpened map (with exact Guinier B-factor recorded in the filename).
- `mask_refine*.mrc` — Soft mask used during refinement (`J899` dynamic refinement mask for whole complex; `J894` receptor+ligand local refinement mask for `J924` and all separated states).
- `mask_fsc*.mrc` — Soft mask covering the MRGPRX2 7TM receptor and cortistatin-14 binding site used for gold-standard FSC evaluation (`J893` for all receptor and separated-state maps; both `J899` auto mask and `J893` for `J899`).
- `mask_focus_class3d_J944.mrc` — (All separated-state maps) Ellipsoid focus mask covering the extracellular orthosteric binding pocket used in `class_3D` (`J945`).
- `fsc_*.txt` — Tabulated gold-standard FSC curves from CryoSPARC `validation` (columns: `wave_number`, `frequency [1/Å]`, `fsc_nomask`, `fsc_sphericalmask`, `fsc_mask` [noise-substituted corrected]).
- `fsc_*.png` — Official CryoSPARC Gold-Standard FSC curve plot with resolution markers.
- `local_resolution_*.mrc` — CryoSPARC BlocRes local resolution map (Å at FSC = 0.5, evaluated inside `J893`).

### `masks/`
Consolidated copies of all five masks used across refinement, classification, and FSC validation:
- `receptor_local_refine_mask_J894.mrc` — Density-based MRGPRX2 7TM + ligand pocket mask (4 px dilation, 15 px cosine soft edge; `V(m≥0.99) = 86.9 kÅ³`).
- `receptor_ligand_fsc_mask_J893.mrc` — Tight MRGPRX2 7TM + ligand pocket FSC mask (5 px dilation, 8 px cosine soft edge; `V(m≥0.99) = 97.9 kÅ³`).
- `ligand_focus_class3d_mask_J944.mrc` — Principal-axis ellipsoid focus mask around the extracellular cortistatin-14 orthosteric site (`5 px` soft edge; `V(m≥0.99) = 6.71 kÅ³`, `V(m≥0.5) = 12.38 kÅ³`).
- `whole_complex_refine_mask_J899.mrc` & `whole_complex_fsc_auto_mask_J899.mrc` — Whole-complex masks from `J899`.

### `figures/`
Visual verification and summary figures generated directly from these maps:
- `summary_fsc_all_final.png` — Overlay of noise-substituted corrected gold-standard FSC curves across all final maps.
- `ligand_states_B-55_top_and_oblique.png` — Top-down and oblique ChimeraX views of the MRGPRX2 pocket (translucent grey) and cortistatin-14 density (red) across `J924` consensus and all separated states at `B = -55 Å²`.
- `sharpening_comparison_unsharp_auto_B-55.png` — Direct comparison of Unsharpened vs Auto-sharpened vs Manual `B = -55 Å²`.
- `sharpening_comparison_B-55_vs_localfilter.png` — Direct comparison of Global `B = -55 Å²` vs Local-Filtered `B = -55 Å²`.
- `crossvalidation_J945_vs_J951.png` — Particle overlap enrichment matrix (2.6×–3.3×) and ligand-pocket difference-map CC matrix (+0.33 to +0.59) across independent unsubtracted (`J945`) and G-protein-subtracted (`J951`) focused 3D classifications.
- `J952_all10_classes_top_highcontour.png` & `J962_subtracted_all10_classes_top_highcontour.png` — All 10 full-resolution reconstructed classes from Run A (`J952`) and cross-validation Run B (`J962`).
- `J924_receptor_7TM_axial_slices.png`, `J924_receptor_local_3d_view.png`, `J899_whole_complex_slices.png` — Structural quality and side-chain verification views of `J924` and `J899`.

### Top-Level Documentation
- `README.md` — This inventory and guide.
- `route.md` — Complete scientific account of the processing strategy, decisions made, approaches kept or dropped, and quantitative justification.
- Full running lab notebook is at `../notebook.md`.

### Note on Atomic Modeling
An atomic model was not built because no external starting coordinates (e.g., PDB 7S8L) were available in this offline environment and building a de novo 14-residue flexible peptide + 7TM receptor model was optional under the project brief; all effort was invested in maximizing map quality, resolving and cross-validating coexisting cortistatin-14 binding states, and providing rigorously validated maps ready for atomic modeling.
