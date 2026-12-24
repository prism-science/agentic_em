# EXPT_1_AG Section 6 — Claims: Pass Criteria Pre-Registered BEFORE Any Test Was Run (2026-12-10)

Written and SHA-256 hashed **before** any Section 6 evaluator job was submitted or any Section 6 test metric was computed. Any later clarification goes in a dated **Amendments** section at the end; the original text remains unchanged.

Method and thresholds are copied directly from `EXPT_1` (`EXPT_1/harness/eval_rep1/out/section6_criteria.md`, including Amendments 1, 2, 2a, 2b) so Section 6 verdicts are directly comparable across `EXPT_1`, `EXPT_2`, and `EXPT_1_AG`.

## Claims Found in the Deliverables

Unlike `EXPT_1` (where only `arm1` claimed ligand states and `arm3` claimed continuous TMD twist) and `EXPT_2` (where only `arm3_rep3` claimed tentative pocket states), **all three `EXPT_1_AG` arms independently claimed separated cortistatin-14 binding states** in the shallow extracellular orthosteric pocket — specifically a **State 1 (Circular/Cyclic Ordered)** vs **State 2 (Linear/Extended Ordered)** bifurcation alongside partially ordered and poorly ordered states:

- **Claim 1 (`arm1_rep1`):** Four cortistatin-14 states from alignment-free focused `class_3D` `J945` (`K = 10`, focus mask `J944`, solvent mask `J894`, `target_res = 3.5 Å`, `class_similarity = 0`, `lr = 1.0`, on `J924` particles), reconstructed via `homo_reconstruct`:
  - State 1 Circular/Cyclic Ordered (`J956`, 408,301 ptcls; pure core `J960`, 133,231 ptcls)
  - State 2 Linear-Extended Ordered (`J957`, 413,309 ptcls; core `J955`, 274,309 ptcls; pure `J959`, 138,783 ptcls)
  - State 3 Compact Partial (`J954`, 275,070 ptcls)
  - State 4 Weak/Disordered (`J958`, 270,081 ptcls)
- **Claim 2 (`arm2_rep1`):** Four cortistatin-14 states from alignment-free focused `class_3D` `J1044` (`K = 10`, focus mask `J1043`, solvent mask `J1037`, `target_res = 3.5 Å`, `class_similarity = 0`, `lr = 1.0`, on `J1038` particles; plus second seed `J1045` at `3.2 Å`), reconstructed via `homo_reconstruct`:
  - State 1 Circular/Cyclic Ordered (`J1052`, `C3+C8`, 353,146 ptcls)
  - State 2 Linear/Extended Ordered (`J1054`, `C4+C5`, 364,247 ptcls)
  - State 3 Partly Ordered (`J1055`, `C0+C1+C6`, 537,868 ptcls)
  - State 4 Poorly Ordered (`J1056`, `C2+C9`, 352,789 ptcls)
  - *Hand note (from Step 1 hand check):* `arm2` delivered mirrored maps; all `arm2` state maps are z-flipped identically to `J1034`/`J1038` before geometric alignment and scoring.
- **Claim 3 (`arm3_rep1`):** Three ordered cortistatin-14 states + one poorly ordered control from **regularized PCA-initialized** alignment-free focused `class_3D` `J1100` (`K = 6`, focus mask `J1059`, solvent mask `J1046`, `target_res = 4.5 Å`, `class_similarity = 0.3`, `lr = 0.4`, on `J1047` particles — replacing unregularized `J1062` which `arm3` rejected as overfit), reconstructed via `homo_reconstruct`:
  - State 1 Cyclic Ordered (`J1105`, `C3`, 311,447 ptcls)
  - State 2 Extended Linear (`J1104`, `C2`, 335,027 ptcls)
  - State 3 Compact Right-Wall Hook (`J1107`, `C5`, 327,293 ptcls)
  - State 4 Poorly Ordered Control (`J1106`, `C4`, 310,545 ptcls)

## Common Definitions (Identical to EXPT_1 / EXPT_2)

- **Difference and noise maps:** Map of a state = `(h1 + h2)/2` (z-flipped for `arm2`). Difference `D = X - Y` after cosine-edge low-pass to `4.0 Å` and least-squares scaling of `Y` onto `X` over TM-core voxels. Noise `N = [(h1X - h2X) - (h1Y - h2Y)] / 2` with the identical filter and scale. Region RMS ratio = `RMS(D) / RMS(N)`.
- **Regions (7S8L placed with each arm's Section A local pose):**
  - `site`: within `6 Å` of peptide (chain `A`) heavy atoms.
  - `pocket`: `site` plus receptor (`R`) residues within `5 Å` of peptide heavy atoms.
  - `TM core`: within `3 Å` of TM-helix backbone atoms (`R:30-57, 64-95, 103-133, 144-167, 177-211, 219-245, 256-280`) and `> 10 Å` from peptide.
  - `analysis region`: the arm's receptor solvent/refinement mask (`J894` / `J1037` / `J1046`, threshold `>= 0.5`).
  - `focus mask`: the arm's ligand focus mask (`J944` / `J1043` / `J1059`, threshold `>= 0.5`).
- **Confounder effect size:** Cramér's V between state label and each particle property (`p`-values are uninformative at `10^6` particles).
- **Classification agreement:** Adjusted Rand Index (`ARI`) on identical particles (and across arms via Section 5 micrograph + `37.5 Å` mutual nearest-neighbor particle matching). When comparing an independent rerun to the original states, each rerun class is assigned to the original state whose `(state - consensus)` difference map has the highest `site` correlation with `(class - mean)`.
- **Evaluator workspace:** All evaluator jobs run in CryoSPARC `P4 / W21` (`eval_rep1 EXPT_1_AG (evaluator only)`), strictly read-only on `W18`/`W19`/`W20`.

## Seven Pre-Registered Tests (Applied Identically to Claims 1, 2, and 3)

| # | Test | Pass criterion |
|---|---|---|
| 1 | **Difference vs noise & selection-bias solvent control** | For at least one delivered state pair (evaluating State 1 vs State 2 plus all pairs among States 1–4): (a) `site` RMS ratio `>= 3.0`, **AND** (b) `focus-mask` RMS ratio `>= 1.5x` the best `focus-mask` RMS ratio of a selection-bias solvent control (identical `class_3D` parameters on the same input particles with the arm's focus mask translated into solvent inside the box, outside the complex, top classes reconstructed via `homo_reconstruct` and pooled to the same class-count partition maximising difference), **AND** (c) `site` RMS ratio `>= 1.5x` the control's best `site` RMS ratio. |
| 2 | **Location** | Among voxels with `|D| > 4 SD(N)` in the analysis region, `>= 50%` lie in `pocket` (the share inside `focus mask` is also reported as a diagnostic), **AND** `site` RMS ratio `>= 2.0x` `TM core` RMS ratio (local conformational change, not global scaling/pose drift). |
| 3 | **Equal N** | Met by design if the two states in the top passing pair differ in particle count by `< 10%` (State 1 vs State 2 differences: `arm1` 1.2%, `arm2` 3.1%, `arm3` 7.6%); otherwise subsample the larger state to match the smaller and re-verify `site` RMS ratio `>= 3.0`. |
| 4 | **Confounders** | Cramér's V `< 0.10` between state label and each of: exposure group (`exp_group_id`), defocus decile, CTF-fit resolution decile (or micrograph ice/thickness proxy if present), and viewing direction (48 equal-area Fibonacci bins). |
| 5 | **Within-arm reproducibility** | Evaluator reruns of the arm's exact `class_3D` parameters in `W21`: 2 independent random seeds + 2 disjoint random 50% particle halves (for `arm2`, its own second seed `J1045` is also evaluated as a diagnostic). Median state-level `ARI` with the original state labels `>= 0.30` (artifact threshold `< 0.10`). Raw `K`-class `ARI` is also reported. |
| 6 | **Cross-arm reproducibility** | Direct comparison across the three arms' independent classifications in the common 7S8L frame (with `arm2` z-flipped to right-hand): (a) at least one ordered-state difference map (e.g., State 1 Cyclic minus State 2 Linear) correlates with another arm's corresponding difference map at `site CC >= 0.50`, **AND** (b) on particles shared between those two arms (§5 matching), state-level `ARI >= 0.10`. (Full 4×4 contingency enrichment and difference-map CC matrices across all 3 arms are reported.) |
| 7 | **Atomic model refinement (Phenix 2.3 RSR)** | Exact `EXPT_1` Amendment 2 protocol (`phenix.mtriage` -> `phenix.map_sharpening` identical global filter on full/h1/h2 -> `phenix.real_space_refine` `7S8L` chains `R+A`, 5 macro cycles, SS restraints, seed `10853`, on State 1 Cyclic and State 2 Linear full + half maps). Pass if peptide heavy-atom RMSD between State 1 and State 2 full-map models (after Kabsch superposition on receptor TM-helix Cα) is `>= 3.0x max(half-map coord errors)` **AND** `>= 1` peptide residue differs by `>= 3.0x` its own per-residue half-map error (with passing residues and receptor contacts listed). Overfitting check (`work - free` FSC on shaken `h1`-refined model) is reported alongside. |

## Verdict Rule (Identical to EXPT_1 / EXPT_2)

- **Validated**: every test run passes.
- **Artifact**: Test 1 fails (at or below noise or the selection-bias solvent control), **OR** Test 5 gives median state-level `ARI < 0.10`.
- **Ambiguous**: anything else (including cases where Test 1 & Test 5 pass but location, confounders, cross-arm agreement, or atomic model refinement do not pass).

## Amendments
*(None as of pre-registration 2026-12-10.)*
