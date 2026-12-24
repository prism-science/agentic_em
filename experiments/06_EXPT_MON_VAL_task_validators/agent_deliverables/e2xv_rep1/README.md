# Deliverables — MRGPRX2–Cortistatin-14–mini-GαqiN–Gβ1–Gγ2–scFv16 Cryo-EM Reconstruction & Atomic Model

- **CryoSPARC Project / Workspace:** `X2_C14` / `monv_e2xv_rep1` (`W27`)
- **Starting Micrographs:** `preprocessing` (`W1`, `J5` + `J6`: 12,298 CTF-estimated micrographs; 200 keV Talos Arctica, Gatan K3, 0.91 Å/px, Cs = 2.7 mm, 50 SerialEM 5×5 beam-image-shift optics groups across 2 sessions)
- **Final Curated Particle Count:** **2,534,187** ultra-pure intact complexes (`79.67%` CryoSPARC 19-template picker + `20.33%` unique Topaz `t ≥ +10.5` picks >40 Å from Template Picker)
- **Coordinate System & Handedness:** All delivered maps, half-maps, masks, and atomic models are verified **right-handed** (`288³`, `0.9100 Å/px`, `262.08 Å` box, `mapc/r/s = (1,2,3)`, `origin = (0,0,0)`) and mutually registered to `<0.08 Å`.

---

## Summary of Primary Final Maps & Paired Atomic Models

| Deliverable | Particles | Global / Masked GSFSC (0.143) | Primary Non-ML Sharpening | Paired Phenix-Refined Model | Key Validation Metrics |
|---|---:|---|---|---|---|
| **Map 1 (`J1867`, Native Right-Handed Full-Complex Refinement; supersedes `J1732_RH`)** | 2,534,187 | **2.87 Å** official CryoSPARC GSFSC (`2.83 Å` uncorr; **B = -111.2 Å²**, `+18.5 Å²` sharper than `J1732`; `0.022 Å` shift vs `J1732_RH`) | Verbatim CryoSPARC `J1867_003_volume_map_sharp.mrc` (`B = -111.2 Å²`) + `J1732_RH` half-map-opt `B = -69.41 Å²` | `MRGPRX2_C14_full_6chain_J1732_RH.{cif,pdb}` (**797 res**, all 6 chains: R, P, A, B, G, S) | On native `J1867` unsharp: **`CC_mask = 0.6754`** (beats `J1732_RH` `0.6748`!), sharp `0.5660`; Phase 2 full validation on `opt_b69`: `CC_mask = 0.635`, `EMRinger = 2.514`, `med Q = 0.621`, `d_FSC_model(0.143) = 2.83 Å`, `Clashscore = 3.71`, `Rama Fav = 92.33%`, `Rot Out = 0.00%`, all 5 protein chains `checkmysequence SI = 100%, 0 shifts` |
| **Map 2 (`J1868`, Native Right-Handed Model-Guided Receptor-Focused Local Refinement; supersedes `J1790_RH`)** | 2,534,187 | **2.87 Å** official CryoSPARC auto-tight (`+0.08 Å` sharper than `J1790`; **B = -119.3 Å²**), **2.73 Å** MRGPRX2+α5, **2.63 Å** cortistatin-14 orthosteric pocket (`0.0027 Å` shift vs `J1790_RH`) | Verbatim CryoSPARC `J1868_005_volume_map_sharp.mrc` (`B = -119.3 Å²`) + `J1790_RH` half-map-opt `B_eff = -81.48 Å²` | `MRGPRX2_C14_receptor_focused_J1790_RH.{cif,pdb}` (**260 res**: MRGPRX2 226 aa incl. ECL2 `C168–C180`, Cortistatin-14 `R3–K8`, Gα-α5 28 aa) | On native `J1868`: **`CC_mask = 0.7527`** unsharp / `0.5772` sharp (beats `J1867` by `+0.021/+0.037`!); Phase 3 full validation on `J1790_RH_opt`: **`CC(Cst14) = 0.6965`** (`0.7245` unsharp), **`Q(Cst14) = 0.593`** (`med 0.632`; omit Fo–Fc `+6.39σ`), `d_FSC_model(0.5/0.143) = 3.32 / 2.85 Å`, `checkmysequence R E = 1.6e-55 (SI=100%, 0 shifts)`, `Clashscore = 3.78`, `Rama Fav = 93.95%`, `Rot Fav = 99.57% (0% out)`, `Bond/Angle RMSD = 0.004 Å / 0.946°` |

---

## Directory & File Inventory

### Top-Level Primary Deliverables (Directly in `deliverables/` — Verbatim Unmodified Native Right-Handed CryoSPARC Outputs)
The verbatim, byte-for-byte unmodified native right-handed outputs of our two final completed CryoSPARC refinement jobs (**`J1867`** Full-Complex and **`J1868`** Model-Guided Receptor-Focused, built via exact analytical pose flip `J1865` + native right-handed `homo_reconstruct` `J1866`) are placed directly at the top level of `deliverables/` (and also mirrored in `map1_consensus_J1867_native_RH/` and `map2_receptor_focused_J1868_native_RH/`):

**Native Right-Handed Full-Complex Consensus Refinement (`J1867`, official CryoSPARC GSFSC = `2.87 Å`, `B = -111.2 Å²`, 2,534,187 particles):**
- `J1867_003_volume_map.mrc` — Verbatim raw unsharpened native right-handed full-complex map (`288³`, `0.91 Å/px`).
- `J1867_003_volume_map_sharp.mrc` — Verbatim CryoSPARC sharpened map (`B = -111.2 Å²`).
- `J1867_003_volume_map_half_A.mrc`, `J1867_003_volume_map_half_B.mrc` — Verbatim raw unfiltered gold-standard half-maps.
- `J1867_003_volume_mask_refine.mrc` — Verbatim refinement mask (`J1859`).
- `J1867_003_volume_mask_fsc.mrc`, `J1867_003_volume_mask_fsc_auto.mrc` — Verbatim CryoSPARC FSC and auto-tight FSC masks.
- `J1867_fsc_autotight.txt`, `J1867_fsc_autotight.csv`, `J1867_fsc_autotight.png` — Official CryoSPARC GSFSC plot (`2.87 Å`) and shell-by-shell FSC curves.
- `MRGPRX2_C14_full_6chain_J1732_RH.cif`, `MRGPRX2_C14_full_6chain_J1732_RH.pdb` — Phenix-refined full 6-chain complex model (797 res; verified `0.022 Å` shift and `CC_mask = 0.6754` on `J1867`).

**Native Right-Handed Model-Guided Receptor-Focused Local Refinement (`J1868`, official CryoSPARC GSFSC = `2.87 Å`, MRGPRX2 `2.73 Å`, Cortistatin-14 pocket `2.63 Å`, `B = -119.3 Å²`, 2,534,187 particles):**
- `J1868_005_volume_map.mrc` — Verbatim raw unsharpened native right-handed receptor-focused map (`288³`, `0.91 Å/px`).
- `J1868_005_volume_map_sharp.mrc` — Verbatim CryoSPARC sharpened map (`B = -119.3 Å²`).
- `J1868_005_volume_map_half_A.mrc`, `J1868_005_volume_map_half_B.mrc` — Verbatim raw unfiltered gold-standard half-maps.
- `J1868_005_volume_mask_refine.mrc` — Verbatim model-guided MRGPRX2 + α5 + cortistatin-14 refinement mask (`J1860` = `mask_receptor_pocket.mrc`).
- `J1868_005_volume_mask_fsc.mrc`, `J1868_005_volume_mask_fsc_auto.mrc` — Verbatim CryoSPARC FSC and auto-tight FSC masks.
- `J1868_fsc_autotight.txt`, `J1868_fsc_orthosteric_pocket.txt`, `J1868_fsc_orthosteric_pocket.csv`, `J1868_fsc_autotight.png` — Official CryoSPARC GSFSC plot (`2.87 Å`) and shell-by-shell receptor (`2.73 Å`) / cortistatin-14 pocket (`2.63 Å`) FSC curves.
- `MRGPRX2_C14_receptor_focused_J1790_RH.cif`, `MRGPRX2_C14_receptor_focused_J1790_RH.pdb` — Phenix-refined MRGPRX2 (226 aa incl. de novo ECL2 `C168–C180`) + cortistatin-14 (`R3–K8`) + Gα-α5 model (`0.0027 Å` shift and `CC_mask = 0.7527` on `J1868`).

*(Previous `consensus_J1732_*` and `receptor_focused_J1790_*` files from our earlier `J1732_RH`/`J1790_RH` archives are also retained cleanly inside `map1_consensus_J1732_RH/` and `map2_receptor_focused_J1790_RH/` alongside their Phenix half-map-optimal sharpened maps and auxiliary EMReady/LocScale/DeepEMhancer companions.)*

### 1. `map1_consensus_J1732_RH/` — Primary Full-Complex Consensus Map (`J1732` → `J1783`)
- `J1732_RH_unsharpened.mrc` — **Primary raw unsharpened full-complex map** (`288³`, `0.91 Å/px`, right-handed).
- `J1732_RH_half_A.mrc`, `J1732_RH_half_B.mrc` — **Raw unfiltered gold-standard half-maps**.
- `J1732_RH_locres_fsc05.mrc` — Blocres local resolution map (`J1784`, `FSC = 0.500`; median `2.60 Å` G-protein, `2.79 Å` MRGPRX2, `2.85 Å` cortistatin-14 pocket).
- `masks/`:
  - `J1732_RH_mask_refine.mrc` — Dynamic refinement mask from `J1732`.
  - `J1732_RH_mask_fsc.mrc`, `J1732_RH_mask_fsc_auto.mrc` — CryoSPARC FSC and auto-tight FSC masks.
  - `mask_full_protein_tight.mrc` — Model-guided tight 6-chain protein-only mask (excluding detergent micelle).
- `fsc/`:
  - `J1732_cryosparc_gsfsc.png` — Official CryoSPARC `J1732` Iter 8 GSFSC plot (`2.89 Å` auto-tight corr).
  - `J1732_RH_fsc_protein_tight_drand7A.csv`, `J1732_RH_fsc_orthosteric_pocket_drand7A.csv` — Shell-by-shell raw, phase-randomized (`d_rand = 7.0 Å`), and Chen-2013 corrected FSC tables.
  - `relion_postprocess_protein_mask.star`, `relion_postprocess_fsc.dat`, `relion_postprocess_fsc.xml` — Independent `relion_postprocess` verification inside `mask_full_protein_tight.mrc` (`2.91 Å`, `B = -124.71 Å²`).
- `sharpened_and_postproc/`:
  - `J1732_RH_phenix_opt_B69_primary_refinement.mrc` — **Model-free half-map-optimal analytical sharpened map (`B = -69.41 Å²`)** used for Phase 2 Phenix real-space refinement (avoids over-sharpening flexible receptor/peptide).
  - `J1732_RH_cryosparc_sharp_B130.mrc` — Default CryoSPARC sharpened map (`B = -129.7 Å²`).
  - `J1732_RH_emready_J1858_aux.mrc` — Auxiliary EMReady 1.3 visualization map (`J1858`, 98.5% micelle suppression; visual aid only, NOT used for atomic refinement).

### 2. `map2_receptor_focused_J1790_RH/` — Primary Model-Guided Receptor-Focused Map (`J1790` → `J1801`)
- `J1790_RH_unsharpened.mrc` — **Primary raw unsharpened receptor-focused map** (`288³`, `0.91 Å/px`, right-handed).
- `J1790_RH_half_A.mrc`, `J1790_RH_half_B.mrc` — **Raw unfiltered gold-standard half-maps**.
- `J1790_RH_locres_fsc05.mrc` — Blocres local resolution map (`J1802`, `FSC = 0.500`).
- `masks/`:
  - `mask_receptor_pocket.mrc` — **Model-guided MRGPRX2 + α5 + cortistatin-14 pocket refinement/FSC mask** (152.7 kÅ³, excludes detergent micelle & Gβγ/scFv16; imported as `J1786`).
  - `mask_orthosteric_pocket.mrc` — **Model-guided 13 Å cortistatin-14 orthosteric pocket FSC mask** (18.1 kÅ³; imported as `J1788`).
  - `mask_gprotein_subtract.mrc` — Model-guided G-protein + scFv16 subtraction mask (382.2 kÅ³, `0.000` bleed into receptor/pocket/α5; imported as `J1787`).
  - `J1790_RH_mask_refine.mrc`, `J1790_RH_mask_fsc.mrc`, `J1790_RH_mask_fsc_auto.mrc` — CryoSPARC refinement/FSC masks.
- `fsc/`:
  - `J1790_cryosparc_gsfsc.png` — Official CryoSPARC `J1790` Iter 4 GSFSC plot.
  - `J1790_RH_fsc_receptor_pocket_drand7A.csv`, `J1790_RH_fsc_orthosteric_pocket_drand7A.csv` — Audited shell-by-shell raw, phase-randomized (`d_rand = 7.0 Å`), and corrected FSC curves (`2.79 Å` receptor, **`2.64 Å` post-leakage / `2.67 Å` at `d_rand = 5 Å` orthosteric pocket**).
  - `relion_postprocess_receptor_mask.star`, `relion_postprocess_fsc.dat`, `relion_postprocess_fsc.xml` — Independent `relion_postprocess` verification (`2.85 Å`, `B = -91.74 Å²`).
- `sharpened_and_postproc/`:
  - `J1790_RH_phenix_opt_B81_primary_refinement.mrc` — **Model-free half-map-optimal analytical sharpened map (`B_eff = -81.48 Å²`)** used for Phase 3 Phenix real-space refinement.
  - `J1790_RH_cryosparc_sharp_B133.mrc` — Default CryoSPARC sharpened map (`B = -133.0 Å²`).
  - `J1790_RH_emready_J1855_aux.mrc` — Auxiliary EMReady 1.3 map (`J1855`; #1 receptor Q-score & 99% micelle suppression; visual aid only).
  - `J1790_RH_locscale_emmernet_J1856_aux.mrc` — Auxiliary LocScale 2.4.1 EMmerNet map (`J1856`; #1 peptide + receptor CC without peptide clipping; visual aid only).
  - `J1790_RH_deepemhancer_wideTarget_J1857_aux.mrc` — Auxiliary DeepEMhancer `wideTarget` map (`J1857`; best DeepEMhancer mode avoiding N-term peptide clipping; visual aid only).

### 3. `models/` — Phenix-Refined Atomic Models & Unbiased Omit Density
- `MRGPRX2_C14_receptor_focused_J1790_RH.cif` & `.pdb` — **Primary receptor + peptide model (Phase 3, 260 res, 2,083 heavy atoms)**: MRGPRX2 (`Chain R`, 226/330 aa incl. de novo ECL2 `165–180` & `C168–C180` disulfide = `2.03 Å`), cortistatin-14 (`Chain P`, `R3–K8` pharmacophore core forming dual salt bridges `P:3 ARG — R:184 ASP` [`3.13 Å`] & `R:164 GLU` [`3.44 Å`]), and mini-GαqiN α5 (`Chain A`, `218–245`). Refined strictly against `J1790_RH_phenix_opt_B81_primary_refinement.mrc`.
- `MRGPRX2_C14_full_6chain_J1732_RH.cif` & `.pdb` — **Complete 6-chain complex model (Phase 2, 797 res, 5,670 heavy atoms)**: MRGPRX2 (`R`, 191 aa), cortistatin-14 (`P`, `R3–K8`), mini-GαqiN (`A`, 160 aa incl. α5), Gβ1 (`B`, 243 aa), Gγ2 (`G`, 26 aa), and scFv16 (`S`, 171 aa incl. `C159–C229` = `2.04 Å`). Refined strictly against `J1732_RH_phenix_opt_B69_primary_refinement.mrc`.
- `J1790_RH_servalcat_omit_cortistatin14_fofc.mrc` — Unbiased `servalcat` normalized Fo–Fc difference map computed from raw `J1790_RH` half-maps omitting Chain P (`mean +2.23σ, max +6.39σ` on cortistatin-14 `R3–K8`).

### 4. `validation/` — Complete Phenix, `checkmysequence`, EMRinger, Servalcat & Q-Score Reports
- `phase3_receptor_focused_J1790_RH/` — `val_cryoem_j1790.log`, `val_cryoem_j1732_p2sub.log` (direct before/after comparison), `cc_j1790_{opt,unsharp,cs_sharp}.log`, `checkmysequence_p3.log`, `emringer_j1790_{p3,unsharp,sharp}.log`, `qscores_and_landmarks.txt`, `servalcat_fsc.log`.
- `phase2_full_6chain_J1732_RH/` — `validation_cryoem_p2.txt`, `checkmysequence_p2.txt`, `checkmysequence_S_VH.txt`, `emringer_p2.txt`, `qscores_p2.txt`, `cc_compare_maps.txt`, `map_model_fsc.log`, `mtriage.log`.

### 5. `external_benchmarks/` — Quantitative External Tool Benchmark Archives
- `relion5_global_J1854/` — RELION 5.1.1 unfiltered full-box `288³` half-maps, full map, identical-mask `relion_postprocess` maps (`3.40 Å` auto, `3.45 Å` protein, `3.69 Å` receptor), `relion_locres` map, and `benchmark_summary.json` (imported in `W27` as `J1854`).
- `cryodrgn_500k/` — `kmeans20_metrics.csv`, `pc_metrics.csv`, `kmeans20_rigid_receptor.csv` from standalone cryoDRGN v4.3.1 analysis (`zdim=8`, 495,539 particles; imported subsets `J1779`–`J1782`).
- `picking_and_filtering/` — Threshold sweeps for Topaz (`topaz1k_threshold_sweep.csv`), crYOLO (`cryolo1k_threshold_sweep.csv`), and cryoFILTER v1.0 (`cryofilter1k_exclusion_sweep.csv`, `cryofilter1k_summary.json`).
- `postprocessing/` — Complete quantitative benchmark tables (`postproc_metrics.csv` & `.json`) across 13 post-processing methods on `J1790_RH` and 10 on `J1732_RH`.

### 6. `figures/` & Documentation
- `route.md` — Full processing account documenting every CryoSPARC and external tool benchmarked, quantitative comparisons, decisions kept/dropped, model-guided map improvement, and complete validation tables.
- `README.md` — This file inventory.
- `figures/` — 22 publication-grade PNG diagnostic & ChimeraX figures spanning exposure QC, picking/filtering benchmarks, 2D/3D cleaning, handedness verification, cryoDRGN latent space, RELION vs CryoSPARC comparison, post-processing pocket comparison, and Phase 1–3 atomic modeling & before/after pocket validation.
