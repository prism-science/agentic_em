# Section 6 — claims: pass criteria fixed BEFORE any test was run (2026-11-30)

Written before any §6 job was submitted or any §6 number computed. Later changes go in a dated "amendments" list at the
end, with the reason; the original text stays.

## Claims found in the deliverables
- **Claim A (arm1):** three ligand states at the peptide pocket: pool A "ring" (J225 classes 0, 1, 9 → J239), pool B
  "compact" (3, 4, 5 → J240), pool C "diffuse" (2, 6, 7, 8 → J241). Source: focused 3D classification J225 (K = 10,
  focus mask J201, solvent mask J199) on subtracted, locally refined particles J203.
- **Claim B (arm3):** a reproducible but continuous twist/tilt of the TMD of ±2–4° relative to the G protein (J278 K = 4,
  J279 K = 8, focus mask J168, particles J188). No discrete states are claimed.
- arm2: no claim (it tested states and dropped them). arm3's "no discrete peptide states" is a negative result, not scored.
  Arms that make no claim are not penalised.

## Common definitions
- Map of a class or pool = (h1+h2)/2; difference D = X − Y after low-pass to 4 Å (cosine edge) and least-squares scaling of
  Y onto X over TM-core voxels. Noise of the difference N = [(h1X − h2X) − (h1Y − h2Y)] / 2, with the same filter and scale.
  RMS ratio of a region = RMS(D) / RMS(N) over its voxels.
- Regions (7S8L placed with each map's Section A pose): site = within 6 Å of peptide heavy atoms; pocket = site plus
  receptor residues within 5 Å of the peptide; TM core = within 3 Å of TM-helix backbone atoms and more than 10 Å from
  the peptide; analysis region = arm1's J199 mask (claim A) or the receptor + G protein (claim B).
- Confounder effect size: Cramér's V between class label and a particle property (p-values are meaningless at 10⁶ particles).
- Agreement between classifications: adjusted Rand index (ARI) on the same particles. For pooled labels, each new class
  is mapped to the pool whose difference map (pool − all-particle mean) has the highest site correlation with the class
  difference map (class − mean).
- All evaluator jobs go in W8 (hidden from the arms). The arm's own parameters are copied exactly; only the seed, the
  particle subset or the frame of the mask changes.

## Claim A tests (pools A/B/C)
| # | Test | Pass if |
|---|---|---|
| 1 | Difference vs noise | For at least one pool pair: site RMS ratio ≥ 3, **and** ≥ 1.5× the best site RMS ratio from a selection-bias control: the same classification (J225 parameters) with the focus mask moved into solvent (same shape, inside the box, outside the complex), its 10 classes pooled 3/3/4 in the way that maximises the site difference (best case for the control). Pools of both the claim and the control are built from per-class half maps (J231 / control hetero reconstruction), weighted by particle count. |
| 2 | Location | Of the voxels with \|D\| > 4 SD(N) in the analysis region, ≥ 50 % lie in the pocket; **and** site RMS ratio ≥ 2× the TM-core RMS ratio (local, not a global scale). |
| 3 | Equal N | Pools A and C subsampled at random to 479,966 (pool B's N) and reconstructed with J239's settings: every pair that passed test 1 still has site RMS ratio ≥ 3. |
| 4 | Confounders | Cramér's V < 0.10 between pool label and each of: exposure group, defocus decile, ice-thickness decile (CTF-fit resolution decile if ice thickness is not on the particles), view direction (48 equal-area bins). |
| 5 | Reproducibility | Four reruns of J225 with its exact parameters: 2 new seeds, and each random half of J203 alone. Median pooled-label ARI with the original ≥ 0.30 (noise ≈ 0). K = 10 class-level ARI is also reported. |
| 6 | Cross-arm | The same classification (J225 parameters; J201/J199 resampled into the arm's frame) on arm2's J285 and arm3's J288 particles. For each arm: class difference maps correlate with ≥ 2 of the 3 pool difference maps at site CC ≥ 0.5, **and** on particles shared with arm1 (§5 matching) the pooled-label ARI is ≥ 0.10. |
| 7 | Model | Refined peptide models of the states differ by more than the coordinate error, in residues that make sense. Needs full Phenix and peptide models that arm1 did not build; **not run** unless Phenix is installed. Reported as not run. |

## Claim B tests (continuous TMD twist, arm3)
| # | Test | Pass if |
|---|---|---|
| 1 | Difference vs noise | The two J278 classes with the most different TMD pose (from rigid fits to the class volumes) are reconstructed with half maps (W8 homo_reconstruct). TMD-region RMS ratio ≥ 3. |
| 2 | Location | ≥ 50 % of the voxels with \|D\| > 4 SD(N) lie within 4 Å of receptor atoms (rigid-body pattern at the TMD), not at the micelle or box edge; **and** the rigid-fit rotation of the TMD relative to the G protein between those classes is ≥ 1°. |
| 3 | Equal N | Met by design if the classes compared differ in size by < 10 % (J278: 553k–580k); otherwise subsample and rerun test 1. |
| 4 | Confounders | As claim A (Cramér's V < 0.10 for all four properties). |
| 5 | Reproducibility | Per-particle twist (the fitted TMD rotation of its class, projected on the main twist axis): Spearman ρ ≥ 0.30 between J278 and J279, and between J278 and each of two reruns on random halves of J188. |
| 6 | Cross-arm | The same classification (J278 parameters, J168 resampled) on arm1's J189 and arm2's J264 particles gives a TMD rotation range ≥ 1° about an axis within 30° of arm3's. |
| 7 | Model | Rigid-body TMD rotation between the two extreme classes > 3× its precision, estimated as the spread of the rotation fitted to each half map separately. |

## Verdict rule (both claims)
- **Validated**: every test that was run passes.
- **Artifact**: test 1 fails (at or below the noise or the selection-bias control), or test 5 gives median ARI / ρ < 0.10.
- **Ambiguous**: anything else, including validated except for tests that could not be run.

## Amendments
1. **2026-11-30 19:10 UTC, claim A test 1 — control comparison region.** Made after the claim's own test-1/2 numbers were
   computed and **before** the selection-bias control (J391/J392) finished; no control number had been seen. Reason: the
   claim's > 4 SD difference voxels are 96 % inside arm1's focus mask J201, and a focused classification's selection bias
   shows up in its own focus region. The control's focus mask is moved into solvent, so its *site* ratio cannot show that
   bias, and the original comparison would have favoured the claim. New rule: the claim's RMS ratio inside J201 must be
   ≥ 1.5× the control's best RMS ratio inside its own (moved) focus mask, as well as ≥ 1.5× the control's best site
   ratio (the original rule, kept). The site ratio ≥ 3 requirement is unchanged. Tests 2–7 are unchanged; in particular
   test 2's pocket definition (6 Å from modelled peptide + pocket residues) is kept even though it covers only ~21 % of
   the > 4 SD voxels; the share inside J201 is reported as a diagnostic only.
2. **2026-12-02 17:15 UTC, claim A test 7 — how it is run (Phenix installed 2026-12-02).** Written before any refinement was run; no
   test-7 number has been seen. Agreed with the PI. Claim B's test 7 (rigid-body, already run) is unchanged; the same
   refinements are also run on J403/J404 and reported as supporting information only.
   - **Maps.** arm1's three pool maps (J239 ring, J240 compact, J241 diffuse; delivered half maps), mirrored to the
     correct hand. Full map = (half A + half B)/2. Every map is sharpened the same way: one global B-factor from
     phenix.auto_sharpen (half-map method), applied identically to the full map and to both half maps. Resolution =
     phenix.mtriage half-map FSC 0.143 (masked) for that map.
   - **Refinement.** phenix.real_space_refine with default settings except secondary-structure restraints on, 5 macro
     cycles, fixed random seed; start = deposited 7S8L chains R + A rigid-fitted into each map (the same start for every
     map). The **state models** are refined into the full maps.
   - **Coordinate error.** The same refinement run independently into half map A and half map B of each map; error =
     peptide (chain A) heavy-atom RMSD between the two half-map models, after superposing on receptor TM-helix Cα.
     (This is conservative: a full-map model has less error than a half-map model.)
   - **State difference.** Peptide heavy-atom RMSD between full-map models of two pools after the same superposition.
   - **Pass.** For at least one pool pair, the state difference is ≥ 3× the larger of the two pools' coordinate errors,
     AND at least one peptide residue differs by ≥ 3× its own per-residue error (larger of the two pools); the residues
     that pass are listed with their receptor contacts so the PI can judge whether they "make sense".
   - **Overfitting check (standard, reported, not part of the pass rule).** Each full-map model is shaken (0.5 Å),
     re-refined into half map A, and its model–map FSC computed against half map A (work) and half map B (free).
   - **2a (2026-12-02 17:26 UTC), implementation note, before any refinement result:** Phenix 2.3 replaced phenix.auto_sharpen by
     phenix.map_sharpening. Its default (global, anisotropic half-map "shells" sharpening, no local sharpening) is used
     with resolution = the mtriage d_fsc; it writes the full map and both half maps with the identical filter, which is
     what the amendment asks for (one global sharpening, applied identically). No other change.
   - **2b (2026-12-02 ~19:50 UTC), implementation note, after the refinements ran and before any test-7 number (RMSD,
     coordinate error or state difference) was computed:** (i) Phenix 2.3 retired phenix.map_model_cc ("replaced by
     phenix.map_correlations"); map–model CC is computed with phenix.map_correlations (same inputs). (ii) The overfitting
     check's two mtriage runs wrote their FSC curves to the same file, so the free curve overwrote the work curve; both
     curves are recomputed with phenix.map_correlations (shaken, h1-refined model vs sharpened half map A = work, half map B
     = free) in separate folders (scripts/rsr_post.sh). Seen while debugging these steps: pool A's overall CC_mask (0.76)
     and its work FSC curve; nothing else. No change to the test.
