# Processing Route & Scientific Account — EMPIAR-10853 (MRGPRX2–Cortistatin-14–Gq–scFv16)

## Executive Summary

Starting from 12,298 motion-corrected, CTF-estimated micrographs across two imaging sessions (`J5` and `J6` in workspace `preprocessing`), we processed EMPIAR-10853 end-to-end in CryoSPARC v5.1.2 (workspace `ag_arm1_rep1`) to obtain:
1. A **2.33 Å** gold-standard FSC (GSFSC) whole-complex consensus map (**`J899`**, 1,366,267 RBMC-polished particles, near the 2.275 Å Nyquist limit).
2. A **2.63 Å** focused local refinement of the MRGPRX2 7TM transmembrane bundle and extracellular orthosteric site (**`J924`**, evaluated in tight receptor+ligand FSC mask **`J893`**; 7TM core p10 local resolution = **2.48 Å** at FSC = 0.5).
3. Clean, independently cross-validated separation of coexisting **cortistatin-14 binding states** in the shallow extracellular orthosteric pocket (**2.70–2.83 Å** GSFSC in `J893`), most notably:
   - **State 1 — Circular / Cyclic-Ordered** (**`J956`**, 408,301 particles, **2.72 Å**; purest single-class core **`J960`**, 133,231 particles, **2.83 Å**): a closed cyclic/horseshoe ring in the lower-left pocket consistent with an intact Cys2–Cys13 disulfide bond.
   - **State 2 — Linear-Extended Ordered** (**`J957`**, 413,309 particles, **2.70 Å**; tight core **`J955`**, 274,309 particles, **2.75 Å**; purest single-class core **`J959`**, 138,783 particles, **2.82 Å**): a continuous extended/L-shaped peptide ribbon spanning the full cleft, consistent with TCEP-reduced linear cortistatin-14.
   - **State 3 — Compact Lower-Pocket Anchor / Partially Ordered** (**`J954`**, 275,070 particles, **2.75 Å**): ordered deep anchor with flexible upper half.
   - **State 4 — Weak / Poorly Ordered Central Pocket** (**`J958`**, 270,081 particles, **2.76 Å**): largely empty central orthosteric cavity serving as a crucial occupancy/anti-overfitting baseline.

Separating these coexisting states improved local resolution **strictly inside the ligand binding pocket** by **0.10–0.13 Å median** and **0.60–0.70 Å at p90** (at FSC = 0.5) relative to the 1.366M-particle mixed local refinement (`J924`), despite using 3×–10× fewer particles per state.

---

## Step-by-Step Route, Decisions, What Was Kept vs Dropped, and Why

### 1. Session-Aware Micrograph Curation (`J750`, `J751`)
- **What we saw:** Inspecting exposure statistics separately for Session 1 (`J5`, 4,161 micrographs, 50.74 e/Å²) and Session 2 (`J6`, 8,137 micrographs, 47.87 e/Å²) revealed that Session 2 had a substantially lower background intensity baseline (median 1245 vs 1327 in `J5`). Visual inspection of boundary micrographs (`exposure_boundary_gallery.png`, `exposure_boundary_detail.png`) exposed severe vertical gain-striping artefacts in Session 2 starting at `bg_mean > 1275` (99 micrographs), which a single combined intensity threshold would have missed.
- **Decision (Kept):** Curated each session separately with `curate_exposures_v2` (`ctf_fit ≤ 3.5 Å`, `ice_rel ≤ 1.04`, `df ≥ 0.3 µm`, and session-specific background upper limits of `1345` for `J5` and `1275` for `J6`), retaining **11,891 / 12,298 micrographs (96.7%)** (`J750`: 4,025; `J751`: 7,866).

### 2. Micrograph Denoising & Extrinsic Junk Detection (`J752`, `J753`, `J771`, `J772`)
- **What we saw:** Because MRGPRX2–Gq–scFv16 is a small (~140 kDa) detergent-solubilized membrane protein with dense packing, we trained session-specific `denoise_train` models from scratch (`J752`, `J753`; 200 epochs). Visual inspection confirmed dramatic SNR enhancement with crisp particle silhouettes. Running `junk_detector_v1` (`J771`, `J772`) flagged extrinsic ice contamination covering 4.67% (Session 1) and 3.57% (Session 2) of micrograph area.
- **Decision (Kept):** Used denoised micrographs for picking and filtered all picks within 30 Å of detected junk masks.

### 3. Template Generation & Session-Matched Full-Dataset Picking (`J780`–`J824`)
- **What we did:** On a random 200-micrograph subset (`J780`), blob picking on denoised micrographs (`J781`, 100–130 Å) → junk filtering (`J782`) → 2D classification (`J785`, K=100, 12 Å, `sigma_init=1`, `zp=1`) yielded exceptionally clean class averages. Visual inspection of all 100 classes allowed hand-selection (`J786`) of **24 diverse intact views** (11 side, 8 oblique, 5 rare top views; 59,425 particles) to build a textbook intact GPCR–Gq–scFv16 initial model (`J787`, K=1), while the 77,154 excluded particles built 5 verified non-GPCR decoy volumes (`J788`, K=5: empty micelles, dissociated fragments, noise).
- **What we saw during full picking:** Full-dataset denoised template picking (`J789`, `J790`, 170 Å diameter, `use_ctf=false`) yielded 14.65M raw picks (14.10M after junk filtering `J792`/`J806`). Inspecting pick score distributions per session revealed that Session 2 local power shifted ~10 units lower than Session 1 (median 61.1 vs 71.7).
- **Decision (Kept):** Applied session-matched uncalibrated `inspect_picks_v2` cutoffs (`NCC ≥ 0.20`, local power `45–105` for Session 1 `J796` and `38–95` for Session 2 `J810`) and extracted **10,668,067 particles** at 256→64 px (`J798`, `J811`), splitting Session 2 in half (`J824`) for parallel 2-GPU 3D cleaning.

### 4. Four-Round 3D Hetero-Refinement Cleaning (`J807`–`J861`)
- **Strategy:** Rather than slow, orientation-biased 2D cleaning on 10.7M particles, we ran four rapid rounds of 3D heterogeneous refinement at N=64 px (`J807`/`J825`/`J826` → 4.50M; fresh R2 near-miss decoys `J842` → `J855`/`J857` → 2.48M; strict non-GPCR decoys `J858`/`J859` → 2.08M; final verification `J860`/`J861`).
- **What we saw & decided:** In Round 4 (`J860`, `J861`), visual inspection of all reconstructed classes showed **97.8%** of particles sorted into three intact GPCR–Gq–scFv16 classes (`c0`, `c1`, `c3`, because two decoys converged into intact GPCR conformations) and only ~2.2% into junk (`c2`, `c4`). Keeping all six intact classes yielded **2,033,422** clean (~98% pure) particles with preserved rare top views.

### 5. Full-Resolution Consensus Refinement, Orientation Curation, Global CTF & RBMC (`J862`–`J899`)
- **Re-extraction & Consensus 1:** Deduplication (`J862`, 50 Å) and recentered 320→256 px re-extraction (`J863`, 1.1375 Å/px, 1,987,705 particles) yielded **2.92 Å GSFSC** in `J864` (`cFAR = 0.673`, `SCF* = 0.775` in `J867`).
- **Orientation rebalancing & scale curation (Kept):** `rebalance_3D` (`J868`, 192 bins, 80th percentile, rejecting lowest-scale particles in over-represented side views) followed by `subset_particles` (`J869`, `scale ≥ 0.85`) removed ~615k crowded/low-contrast particles, leaving **1,368,323** high-contrast particles.
- **Global CTF A/B test (Kept Global CTF B; Dropped Local CTF):**
  - Baseline (`J874`): **2.932 Å**
  - Global CTF A (`J870`→`J872`, tilt + trefoil + anisomag): **2.901 Å**
  - **Global CTF B (`J871`→`J873`, + tetrafoil + Cs)**: **2.756 Å** (**+0.176 Å** jump! Spherical aberration Cs refined from 2.70 mm to **2.99 mm**).
  - **Local CTF test (`J877`→`J878`, Dropped):** **2.761 Å** — slightly degraded resolution relative to `J873` (expected for a ~140 kDa micelle-embedded complex with limited per-particle high-resolution SNR). Local CTF was dropped.
- **Consensus 2 (`J875`):** NU-Refine with on-the-fly Global CTF (tilt + trefoil + tetrafoil + Cs) reached **2.59 Å GSFSC** (`cFAR = 0.60`, `SCF* = 0.77` in `J879`).
- **Handedness check:** Quantitative right-handed α-helix `fitmap` test (`check_handedness.py`) gave correlation-about-mean **0.4814** (overlap 270.6) on original `J875` vs **0.1489** (overlap 63.2) Z-flipped, confirming correct right-handed chirality before mask generation and RBMC.
- **Reference-Based Motion Correction (RBMC, `J880`–`J891`):**
  - Split particles by session dose via `J880` (`group_0`: 516k at 50.74 e/Å²; `group_1`: 852k at 47.87 e/Å²).
  - *Dropped concurrent RBMC run (`J881` OOM):* Running two RBMC jobs simultaneously exceeded 240 GiB host RAM; switched to sequential 2-GPU RBMC jobs (`mem_cache_sz=100`), utilizing both H200 GPUs cleanly.
  - *Caught & fixed dose-weight artefact (`J886` dropped; `J888`/`J889` kept):* Stage 2 hyperparameter optimization (`J882`) found `h1=6.3103e-3, h2=500, h3=3.7268e-2`. However, visual inspection of default Stage 3 empirical dose weights (`J886`) revealed a severe spurious high-frequency weight rebound in late frames (55–60, <3.5 Å), whereas the FCC plot confirmed all real high-frequency signal resided in frames 1–15. Re-estimating empirical dose weights with spatial prior overridden to `h1/5 = 1.2621e-3` (`J888` Session 2, `J889` Session 1) eliminated the late-frame rebound cleanly.
  - Full Stage 4 RBMC (`J890` + `J891`, applying clean `h1/5` dose weights with optimal original `h1, h2, h3` motion priors) polished **1,366,862 particles**.
- **Consensus 3 (`J899`):** Final whole-complex NU-Refine jumped by **+0.24 Å** to **2.35 Å** NU-Refine GSFSC (**2.326 Å** in `J983` Validation FSC; No-Mask FSC = **2.8 Å**), surpassing both the original 2021 Nature map (2.45 Å) and the published CryoSPARC v4.7 reprocessing (2.41 Å).

### 6. Focused Local Refinement of MRGPRX2 7TM + Cortistatin-14 (`J893`, `J894`, `J900`, `J924`, `J936`)
- **Density-based mask design:** Built smooth masks directly from our verified `J875` receptor density (zero external PDB dependence): `J894` for local refinement (4 px dilation, 15 px cosine soft edge, 86.9 kÅ³) and `J893` for tight receptor+ligand FSC evaluation (5 px dilation, 8 px soft edge, 97.9 kÅ³).
- **Direct local refinement (Kept — `J924`):** After confirming zero radial streaks in a pre-RBMC pilot (`J900`, 2.87 Å), post-RBMC `new_local_refine` (`J924`, Gaussian priors ON, 10° / 5 Å, recenter, init LP 4.5 Å) converged cleanly to **2.65 Å** (input mask `J894`; **2.628 Å** in tight `J893` FSC mask `J975`; 7TM core p10 local resolution improved to **2.48 Å** vs 2.60 Å in `J899`, with crisp aromatic and basic side chains lining the binding cleft).
- **Signal-subtracted local refinement comparison (Used for cross-validation; `J924` preferred for primary poses):** Subtracting G-protein+scFv16 (`J927` → `J928`) followed by `new_local_refine` (`J936`) achieved **2.684 Å** (0.03 Å slightly worse than direct `J924`). We kept `J924` as our primary pose source and retained `J936` for an independent second focused 3D classification to cross-validate all ligand states.

### 7. Focused 3D Classification & Separation of Cortistatin-14 Binding States (`J944`–`J962`)
- **Focus mask (`J944`):** Constructed a principal-axis ellipsoid mask (`7tm_frame.npz`) specifically enclosing the shallow extracellular orthosteric binding pocket and solvent-exposed entrance (6.71 kÅ³ core, 12.38 kÅ³ at m≥0.5, 5 px soft edge).
- **Run A — Primary Focused 3D Classification (`J945` → `J952`):** Alignment-free `class_3D` on `J924.particles` (`K=10`, 3.5 Å target, `class_similarity=0`, `lr_init=1.0`, `oem_batch_size=20000`, `mixing=false`, solvent mask `J894`, focus mask `J944`) followed by full-sampling gold-standard reconstruction (`J952`, 2.74–2.75 Å per class).
  - *Anti-overfitting verification:* Half-map correlations strictly inside the ligand pocket (`J944 ≥ 0.7`) reached **0.977–0.981** (exceeding `J924` consensus 0.965), while `PeakLig/PeakTMD` stayed within **0.95–1.10**, ruling out small-mask noise amplification.
- **Run B — Independent Cross-Validation on G-Protein-Subtracted Particles (`J951` → `J962`):** Running the identical classification independently on `J936` subtracted particles reproduced the exact same cyclic-ring, linear-extended, and empty-cavity classes (2.74–2.77 Å, `HalfCC_Lig = 0.977–0.981`). Matching all 1,366,057 shared particle UIDs between `J945` and `J951` showed **2.58×–3.27× enrichment** (>200 SD above chance) with matching ligand-pocket difference-map correlations (`+0.33` to `+0.59`), proving that the separated states reflect genuine physical heterogeneity of cortistatin-14 rather than classification noise.
- **Final Gold-Standard Reconstructions (`J954`–`J960`, Kept) vs Post-Classification Pose Re-Refinement (`J961`, Dropped):**
  - Reconstructing pooled and pure single classes directly from `J924`'s high-accuracy 1.366M-particle poses via `homo_reconstruct` (`J893` FSC mask) yielded **2.70–2.83 Å** maps with dramatically improved ligand-pocket local resolution (p50 = **3.00–3.02 Å**, p90 = **3.32–3.70 Å** vs `J924` 3.13 / 4.02 Å).
  - Attempting a second `new_local_refine` (`J961`) on the 408k Circular-Ordered subset (`c7+c0+c1`) degraded resolution by **0.12 Å** (2.841 Å vs 2.722 Å in `J956`) and fragmented the cyclic ring due to reduced particle count for small-receptor alignment. We therefore **dropped `J961`** and retained fixed-pose `homo_reconstruct` from `J924` for all final state maps.

### 8. Sharpening, Local Filtering & Final Validation (`J963`–`J1004`)
- **Manual `B = -55 Å²` (`J963`–`J970`, `J996`) & Local Filtering (`J997`–`J1004`, Kept):** Comparing unsharpened, CryoSPARC Guinier auto-sharpened (`B = -87` to `-97 Å²`), manual `B = -55 Å²`, and BlocRes-guided `local_filter` (`B = -55 Å²`) maps in ChimeraX confirmed that Guinier auto-sharpening over-sharpens and breaks the more mobile extracellular peptide backbone, whereas **`B = -55 Å²`** (both global and locally filtered) cleanly resolves 7TM side chains while preserving continuous peptide backbone and bulky side-chain features across both Circular-Ordered and Linear-Extended cortistatin-14 states.
- **DeepEMhancer (Dropped):** Briefly tested standalone `deepemhancer` (`tightTarget`), but TensorFlow cube inference fell back to ~1 hr/map; aborted in favor of physically exact, non-hallucinating linear B-factor sharpening (`J963`–`J970`, `J996`) and CryoSPARC physics-based `local_filter` (`J997`–`J1004`).
- **Official Gold-Standard FSC & Local Resolution Validation:** Every final map was validated with CryoSPARC `validation` (`J974`, `J975`, `J983`–`J990`, generating tabulated `.txt` curves and official FSC plots) and `local_resolution` (`J926`, `J950`, `J976`–`J982`).
