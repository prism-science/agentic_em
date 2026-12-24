# EMPIAR-10853 Deliverables — Human MRGPRX2–Cortistatin-14–Gq–scFv16

- **Dataset:** EMPIAR-10853 (200 kV Talos Arctica, Gatan K3, raw pixel size `0.91 Å/px`, 60-frame movies across two sessions: `20210311` at `50.74 e/Å²` and `20210312` at `47.87 e/Å²`)
- **Sample:** Human MRGPRX2 GPCR bound to agonist peptide cortistatin-14 (`PCKNFFWKTFSSCK`, native `Cys2–Cys13` disulfide incubated in 1:1 molar `100 µM` TCEP), Gs–mini-Gq chimeric Gα, Gβ1, Gγ2, and scFv16 in LMNG/GDN/CHS detergent micelle (`C1` symmetry)
- **CryoSPARC Project & Workspace:** Project `P4`, Workspace `mc_nx_arm2_rep1` (`W25`), CryoSPARC `v5.1.2`
- **Grid & Handedness (all 6 final maps and all 5 masks):** `320 × 320 × 320` voxels, unbinned `0.9100 Å/px` (Nyquist `1.820 Å`), `float32`, **verified right-handed (correct biological enantiomer)** — zero flips required. All 6 final maps live in identical aligned box coordinates and can be overlaid directly in UCSF ChimeraX.

---

## Executive Summary of Final Maps & Validated Resolutions

All 4 separated cortistatin-14 conformational states (`J1805`–`J1808`, partitioning 100.0% of the `1,710,889` classified particles with zero cherry-picking) and the Consensus Receptor Local Refinement (`J1778`) were validated in **both** our Official Membrane-Aligned Receptor+Ligand FSC Mask (`J1722`, covering 100.00% of all cortistatin-14 peptide voxels at `mask = 1.000`) and our Dedicated Orthosteric Pocket Sub-Mask (`J1831`, `0.000` G-protein voxels), using official CryoSPARC `validation` (with Chen et al. noise substitution) and independent `phenix.mtriage` (agreeing within `0.001–0.038 Å` across all 6 maps, with Nyquist tail `≈ 0.00`).

| Final Map | Source Job (`W25`) | Particles (`%`) | Official FSC Mask (`Val Job`) | **CS Tight / Corr `0.143`** (`Tight 0.50`) | **Phenix `mtriage` `0.143`** (`0.50`) | **LigSub `J1831`: CS Corr / `mtriage`** | **LocRes Med (`FSC=0.50`): 7TM / Cav / Pep / S1-Arch** | **OD: `cFAR` / `tFAR` / `SCF*`** | **Official Sharpening (`W25`)** |
|---|---|---:|---|---|---|---|---|---|---|
| **State 1: Cyclic Ordered** | **`J1805`** | 518,202 (`30.3%`) | `J1722` (`J1824`) | **2.78 / 2.80 Å** (`2.99 Å`) | **2.83 Å** (`3.00 Å`) | **2.80 / 2.79 Å** (`J1832`) | **2.63 / 2.77 / 2.75 / 3.05 Å** (`J1811`) | `0.54 / 0.63 / 0.841` (`J1812`) | `B = −50 Å²` (`J1838`), LocFilt (`J1844`), DEM aid (`J1850`) |
| **State 2: Linear Open-Loop** | **`J1806`** | 343,141 (`20.1%`) | `J1722` (`J1825`) | **2.86 / 2.87 Å** (`3.04 Å`) | **2.88 Å** (`3.06 Å`) | **2.82 / 2.84 Å** (`J1833`) | **2.68 / 2.83 / 2.73 / 3.27 Å** (`J1813`) | `0.55 / 0.67 / 0.849` (`J1814`) | `B = −50 Å²` (`J1839`), LocFilt (`J1845`), DEM aid (`J1851`) |
| **State 3: Partly Ordered** | **`J1807`** | 509,214 (`29.8%`) | `J1722` (`J1826`) | **2.82 / 2.84 Å** (`3.01 Å`) | **2.85 Å** (`3.04 Å`) | **2.80 / 2.82 Å** (`J1834`) | **2.64 / 2.77 / 2.72 / 3.06 Å** (`J1815`) | `0.54 / 0.64 / 0.850` (`J1816`) | `B = −50 Å²` (`J1840`), LocFilt (`J1846`), DEM aid (`J1852`) |
| **State 4: Poorly Ordered** | **`J1808`** | 340,332 (`19.9%`) | `J1722` (`J1827`) | **2.86 / 2.87 Å** (`3.04 Å`) | **2.89 Å** (`3.06 Å`) | **2.87 / 2.86 Å** (`J1835`) | **2.70 / 2.79 / 2.73 / 3.03 Å** (`J1817`) | `0.57 / 0.66 / 0.843` (`J1818`) | `B = −50 Å²` (`J1841`), LocFilt (`J1847`) |
| **Consensus MRGPRX2 Receptor** | **`J1778`** | 1,711,188 (`100%`) | `J1722` (`J1828`) | **2.55 / 2.55 Å** (`2.86 Å`) | **2.59 Å** (`2.88 Å`) | **2.71 / 2.59 Å** (`J1836`) | **2.43 / 2.57 / 2.48 / 3.08 Å** (`J1793`) | `0.47 / 0.61 / 0.852` (`J1794`) | `B = −60 Å²` (`J1842`), LocFilt (`J1848`), DEM aid (`J1853`) |
| **Whole-Complex Post-RBMC** | **`J1706`** | 1,711,188 (`100%`) | `J1706_auto` (`J1829`) | **2.26 / 2.28 Å** (`2.54 Å`) | **2.28 Å** (`2.55 Å`) | **2.83 / 2.81 Å** (`J1837`) | Whole **2.32 Å**; G-prot **2.28 Å**; 7TM **2.56 Å** (`J1823`) | `0.65 / 0.74 / 0.842` (`J1716`) | `B = −50 Å²` (`J1843`), LocFilt (`J1849`) |

---

## Biological Summary of the Four Separated Cortistatin-14 Binding States

1. **Shared Invariant Deep Pharmacophore Anchor (`h = 12.8–19.4 Å`, Sub-Pocket 1):** Virtually identical across all 4 states (`2.22–2.31 σ` in `B = −50 Å²` maps), representing conserved engagement of basic N-terminal `Lys3` in the acidic MRGPRX2 Sub-Pocket 1 (`D184^5.38` / `E164^4.60`, flanked by `W243^6.55` / `F170^ECL2`). The 7TM transmembrane core stays completely rigid across states (`r = 0.998`), with conformational coupling strictly localized to the extracellular vestibule rim/ECLs.
2. **State 1 — Circular / Cyclic Ordered (`J1805`, `30.3%`, `2.80 Å`):** Complete, unbroken **360° closed ring (`O`-shape, `18.8 × 21.6 Å` lateral span, `13.3 Å` height)** with hollow central lumen, resolved bulky side-chain lobes, and a strong upper entrance arch (`3.05 Å` local resolution — sharper than the 3.3×-larger `J1778` consensus `3.08 Å`!), representing **intact `Cys2–Cys13` disulfide-cyclized cortistatin-14**.
3. **State 2 — Linear / Open-Loop Ordered (`J1806`, `20.1%`, `2.87 Å`):** Sharp, continuous **linear / J-shaped strand** anchored from Sub-Pocket 1 along the top-center → right vestibule wall, while the **entire left cyclic arch collapses ~8–10× (`1.32 σ → 0.17 σ`)** to leave a completely vacant left groove — directly explained by **partial TCEP reduction of the `Cys2–Cys13` disulfide** (`100 µM` TCEP : `100 µM` cortistatin-14 in the published sample buffer).
4. **State 3 — Partly Ordered / Central (`J1807`, `29.8%`, `2.84 Å`):** Retains the full deep anchor and strong central-right peptide core with intermediate/partial upper bridge closure (`0.79 σ`).
5. **State 4 — Poorly Ordered / Flexible (`J1808`, `19.9%`, `2.87 Å`):** Retains the identical deep anchor (`2.31 σ`) while upper vestibule density is weak and fragmented (`0.29 σ`), representing residual flexible/mixed C-terminal conformations.

*Atomic model note:* De novo helix tracing (`phenix.find_helices_strands` on `J1842`) cleanly recovered 193 helical residues across all 7 TM helices (`CC_mask = 0.589`), confirming atomic helical pitch and right-handedness. Automated de novo peptide tracing (`phenix.map_to_model`, without network access to PDB 7S8L or ModelAngelo/Coot GUI) traced the S1 cyclic ring backbone but exhibited a 7-residue sequence-register ambiguity and `FSC(0.5) = 5.90 Å`. Per our strict quality gate, no unreliable atomic model is included; the experimental maps stand cleanly on their own.

---

## Complete Directory & File Manifest

### Top-Level Documentation & Summary Tables
- `README.md` — This file.
- `route.md` — Concise, quantitative account of the complete processing route (what was tried, what was kept or dropped, and why).
- `validation_master_table.csv` / `validation_master_table.json` — Master quantitative summary of particle counts, CryoSPARC `validation` FSCs, `phenix.mtriage` metrics, Guinier B-factors, ligand-voxel local resolutions, and Orientation Diagnostics (`cFAR`, `tFAR`, `SCF*`) across all 6 final maps.

### `maps/` — Final Unsharpened Maps, Half-Maps, Sharpened Maps, Local-Filter Maps, ML Aids & Local-Resolution Maps
Every `.mrc` map is `320³`, `0.91 Å/px`, `float32`, zero NaNs/Infs.

- **`maps/state1_cyclic_J1805/`** — **State 1: Circular/Cyclic Ordered Cortistatin-14 (`518,202` pcls, `30.3%`, `2.80 Å` Official `J1722` Corr FSC)**
  - `S1_cyclic_J1805_unsharpened.mrc` — Unsharpened full-sampling reconstruction (`J1805`, ground truth).
  - `S1_cyclic_J1805_half_A.mrc`, `S1_cyclic_J1805_half_B.mrc` — Independent gold-standard half-maps (`J1805`).
  - `S1_cyclic_J1838_sharpened_B-50.mrc` — **Primary sharpened map**: CryoSPARC `sharpen` (`J1838`, `B = −50.0 Å²`, `J1722` mask, FSC-weighted; `0.0%` unsupported cavity voxels).
  - `S1_cyclic_J1844_localfilter_B-50.mrc` — **Physics-based local-filter map**: CryoSPARC `local_filter` (`J1844`, Lanczos kernel using `J1811` LocRes, `B = −50.0 Å²`).
  - `S1_cyclic_J1850_deepemhancer_tightTarget_aid.mrc` — **Interpretive ML post-processing aid ONLY** (NOT for FSC/primary deposition): `DeepEMhancer tightTarget` from half-maps (`J1850`; audited `0.0%` unsupported cavity voxels, `94.7%` ring / `84.7%` arch retention).
  - `S1_cyclic_J1811_locres.mrc` — Local resolution map (`J1811`, `FSC = 0.50` in `J1722`, values in Å).

- **`maps/state2_linear_J1806/`** — **State 2: Linear/Open-Loop Ordered Cortistatin-14 (`343,141` pcls, `20.1%`, `2.87 Å` Official `J1722` Corr FSC)**
  - `S2_linear_J1806_unsharpened.mrc` — Unsharpened full-sampling reconstruction (`J1806`).
  - `S2_linear_J1806_half_A.mrc`, `S2_linear_J1806_half_B.mrc` — Independent gold-standard half-maps (`J1806`).
  - `S2_linear_J1839_sharpened_B-50.mrc` — **Primary sharpened map**: CryoSPARC `sharpen` (`J1839`, `B = −50.0 Å²`, `J1722` mask; `0.2%` unsupported, `0.0%` vacant-groove noise).
  - `S2_linear_J1845_localfilter_B-50.mrc` — **Physics-based local-filter map**: CryoSPARC `local_filter` (`J1845`, using `J1813` LocRes, `B = −50.0 Å²`).
  - `S2_linear_J1851_deepemhancer_tightTarget_aid.mrc` — **Interpretive ML post-processing aid ONLY**: `DeepEMhancer tightTarget` from half-maps (`J1851`; audited `0.0%` unsupported voxels & **`0.0%` hallucination in S2 vacant left groove**).
  - `S2_linear_J1813_locres.mrc` — Local resolution map (`J1813`, `FSC = 0.50` in `J1722`).

- **`maps/state3_partial_J1807/`** — **State 3: Partly Ordered / Central Cortistatin-14 (`509,214` pcls, `29.8%`, `2.84 Å` Official `J1722` Corr FSC)**
  - `S3_partial_J1807_unsharpened.mrc` — Unsharpened reconstruction (`J1807`).
  - `S3_partial_J1807_half_A.mrc`, `S3_partial_J1807_half_B.mrc` — Independent gold-standard half-maps (`J1807`).
  - `S3_partial_J1840_sharpened_B-50.mrc` — **Primary sharpened map**: CryoSPARC `sharpen` (`J1840`, `B = −50.0 Å²`, `J1722` mask).
  - `S3_partial_J1846_localfilter_B-50.mrc` — **Physics-based local-filter map**: CryoSPARC `local_filter` (`J1846`, using `J1815` LocRes, `B = −50.0 Å²`).
  - `S3_partial_J1852_deepemhancer_tightTarget_aid.mrc` — **Interpretive ML post-processing aid ONLY**: `DeepEMhancer tightTarget` (`J1852`, `0.0%` unsupported).
  - `S3_partial_J1815_locres.mrc` — Local resolution map (`J1815`, `FSC = 0.50` in `J1722`).

- **`maps/state4_poor_J1808/`** — **State 4: Poorly Ordered / Flexible Cortistatin-14 (`340,332` pcls, `19.9%`, `2.87 Å` Official `J1722` Corr FSC)**
  - `S4_poor_J1808_unsharpened.mrc` — Unsharpened reconstruction (`J1808`).
  - `S4_poor_J1808_half_A.mrc`, `S4_poor_J1808_half_B.mrc` — Independent gold-standard half-maps (`J1808`).
  - `S4_poor_J1841_sharpened_B-50.mrc` — **Primary sharpened map**: CryoSPARC `sharpen` (`J1841`, `B = −50.0 Å²`, `J1722` mask).
  - `S4_poor_J1847_localfilter_B-50.mrc` — **Physics-based local-filter map**: CryoSPARC `local_filter` (`J1847`, using `J1817` LocRes, `B = −50.0 Å²`).
  - `S4_poor_J1817_locres.mrc` — Local resolution map (`J1817`, `FSC = 0.50` in `J1722`).

- **`maps/consensus_receptor_J1778/`** — **Consensus MRGPRX2 Receptor Local Refinement (`1,711,188` pcls, `2.55 Å` Official `J1722` Corr FSC; 7TM Core `2.43 Å`)**
  - `consensus_receptor_J1778_unsharpened.mrc` — Unsharpened locally refined map (`J1778` iter 3).
  - `consensus_receptor_J1778_half_A.mrc`, `consensus_receptor_J1778_half_B.mrc` — Independent gold-standard half-maps (`J1778` iter 3).
  - `consensus_receptor_J1842_sharpened_B-60.mrc` — **Primary sharpened map**: CryoSPARC `sharpen` (`J1842`, `B = −60.0 Å²`, `J1722` mask; sharp 7TM side chains & backbone carbonyls).
  - `consensus_receptor_J1848_localfilter_B-60.mrc` — **Physics-based local-filter map**: CryoSPARC `local_filter` (`J1848`, using `J1793` LocRes, `B = −60.0 Å²`).
  - `consensus_receptor_J1853_deepemhancer_tightTarget_aid.mrc` — **Interpretive ML post-processing aid ONLY**: `DeepEMhancer tightTarget` (`J1853`, `0.0%` unsupported).
  - `consensus_receptor_J1793_locres.mrc` — Local resolution map (`J1793`, `FSC = 0.50` in `J1722`).

- **`maps/whole_complex_J1706/`** — **Whole-Complex Post-RBMC Consensus (`1,711,188` pcls, `2.28 Å` Auto-Tight Corr FSC)**
  - `whole_complex_J1706_unsharpened.mrc` — Unsharpened consensus map (`J1706` iter 8).
  - `whole_complex_J1706_half_A.mrc`, `whole_complex_J1706_half_B.mrc` — Independent gold-standard half-maps (`J1706` iter 8).
  - `whole_complex_J1843_sharpened_B-50.mrc` — **Primary sharpened map**: CryoSPARC `sharpen` (`J1843`, `B = −50.0 Å²`, `J1706.mask_fsc_auto`; avoids auto-sharpening fragmentation of TMD while retaining crisp 2.28 Å G-protein β-strands & side chains).
  - `whole_complex_J1849_localfilter_B-50.mrc` — **Physics-based local-filter map**: CryoSPARC `local_filter` (`J1849`, using `J1823` LocRes, `B = −50.0 Å²`).
  - `whole_complex_J1823_locres.mrc` — Whole-complex local resolution map (`J1823`, `FSC = 0.50` in `J1706.mask_fsc_auto`).

### `masks/` — Refinement, Classification & Official FSC Masks (`320³`, `0.91 Å/px`, `[0, 1]`)
- `receptor_local_ref_mask_J1721.mrc` — Membrane-aligned MRGPRX2 7TM + cortistatin-14 local refinement soft mask (`J1721`; `2.5 px` dil + `16 px` [`14.6 Å`] raised-cosine pad; excludes detergent micelle & G-protein). Used for `J1778` Local Refinement and as solvent mask in `J1796`/`J1797` `class_3D`.
- `receptor_fsc_mask_J1722.mrc` — **Official Receptor+Ligand FSC Mask** (`J1722`; `2.5 px` dil + `9 px` [`8.2 Å`] raised-cosine pad; `100.0%` of S1 cyclic ring, S1 upper arch, S2 linear strand, and 7TM strictly at `1.000`; `0.000` G-protein below `h = −36 px`). Used for `J1824`–`J1828`, `J1830`, `J1838`–`J1842`, and `J1793`/`J1811`–`J1818`.
- `ligand_focus_class3d_mask_J1795.mrc` — Focused alignment-free 3D classification mask (`J1795`; `14,715` vox `>0.90`, eq. diam. `27.7 Å`, `7 px` pad, nested inside `J1721`). Used for `J1796` & `J1797`.
- `ligand_site_fsc_submask_J1831.mrc` — Dedicated Orthosteric Binding-Pocket FSC Sub-Mask (`J1831`; `13,689` vox `≥0.99`, `9 px` pad, `0.000000` G-protein, `100.0%` peptide at `1.000`). Used for targeted pocket FSCs (`J1832`–`J1837`).
- `whole_complex_fsc_mask_J1706_auto.mrc` — CryoSPARC auto-tightened FSC mask for whole-complex `J1706` (`J1829`, `J1823`, `J1843`).

### `fsc_curves/` — Per-Shell Gold-Standard FSC Data (`.csv`)
Each CSV contains exact per-shell spatial frequency (`spatial_freq_invA`), resolution (`res_A`), `fsc_nomask`, `fsc_spherical`, `fsc_loose`, `fsc_tight`, `fsc_corrected` (Chen et al. phase-randomized), and `fsc_noisesub_raw`:
- Official mask curves: `fsc_S1_cyclic_J1805.csv` (`J1824`), `fsc_S2_linear_J1806.csv` (`J1825`), `fsc_S3_partial_J1807.csv` (`J1826`), `fsc_S4_poor_J1808.csv` (`J1827`), `fsc_consensus_receptor_J1778.csv` (`J1828`), `fsc_whole_complex_J1706.csv` (`J1829`), `fsc_whole_complex_J1706_in_J1722.csv` (`J1830`).
- Targeted orthosteric pocket sub-mask (`J1831`) curves: `fsc_ligsub_S1_cyclic_J1805.csv` (`J1832`), `fsc_ligsub_S2_linear_J1806.csv` (`J1833`), `fsc_ligsub_S3_partial_J1807.csv` (`J1834`), `fsc_ligsub_S4_poor_J1808.csv` (`J1835`), `fsc_ligsub_consensus_receptor_J1778.csv` (`J1836`), `fsc_ligsub_whole_complex_J1706.csv` (`J1837`).

### `figures/` — Publication-Grade Diagnostic, Validation & Showcase Figures
- `01_cortistatin14_binding_states_showcase.png` — Showcase of all 6 final maps: `2.28 Å` whole complex, `2.55 Å` MRGPRX2 7TM side chains/carbonyls, and side-by-side S1 Cyclic (`360°` ring) vs S2 Linear (open left groove) vs S3 Partial vs S4 Poor states.
- `02_final_fsc_and_validation_summary.png` — Official CryoSPARC `validation` FSC curves, `J1831` ligand-pocket FSCs, `phenix.mtriage` cross-validation, peptide-voxel local resolution, and orientation isotropy across all 6 maps.
- `03_fsc_mask_audit.png` — Proof that `J1722` & `J1831` cover 100.0% of all cortistatin-14 states without G-protein or micelle leakage (contrasted against `J1778`/`J1706` auto-tight masks).
- `04_sharpening_sweep_and_audit.png` — B-factor sweep (`0` to auto) and mandatory half-map hallucination audit comparing `CS Manual`, `CS Local Filter`, `DeepEMhancer`, `EMReady`, and `CS Auto`.
- `05_pooled_states_comparison.png` — Multi-angle ChimeraX gallery, difference maps vs `J1778`, local resolution, and `homo_reconstruct` vs state-specific `new_local_refine` audit for S1–S4.
- `06_all_10_classes_gallery.png` — All 10 Run 1 classes (`J1803`) + independent Run 1 (`simple`) vs Run 2 (`PCA`) cross-validation matrix (including `r = +0.23–0.31` reproducibility strictly beyond the `3.5 Å` cutoff).
- `07_local_ref_overfitting_and_fsc.png` — Head-to-head P13 benchmark (`J1706` vs L1/L1b/L2/L3 `J1778`), pose-delta distributions, and raw zero-streak overfitting audit.
- `08_local_ref_map_and_pocket_gallery.png` — Before (`J1706`) vs after (`J1778`) local refinement 7TM/pocket renders and local-resolution heatmaps (`−0.515 Å` inner cavity gain).
- `09_post_rbmc_consensus_comparison.png` — Pre-RBMC (`J1669`, `2.57 Å`) vs Post-RBMC unbinned (`J1706`, `2.28 Å`) FSC, cFSC, and ChimeraX renders breaking past the `2.275 Å` binned Nyquist wall.
- `10_rbmc_doseweights_and_motion.png` — RBMC Phase A late-frame rebound vs Phase B `h1/5` fixed empirical dose weights and 1.71M per-particle trajectories.
