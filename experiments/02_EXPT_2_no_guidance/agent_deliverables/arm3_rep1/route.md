# Route: MRGPRX2 / cortistatin-14 / mini-Gq / scFv16 (X2_C14, workspace x2_arm3_rep1)

**Final map: CryoSPARC NU refinement J553** (1,230,013 particles, 1.1375 Å/px, box 256).
- Global GSFSC 2.92 Å with the FSC mask. The noise-substitution-corrected FSC with a peptide-site (pocket) mask is 2.98 Å, but that figure is set by the receptor helices inside the mask.
- Local resolution on the peptide density is about 4.4 Å.
- Sharpened maps for interpretation: global B −60 Å² with a 2.9 Å low-pass, and LocScale model-free. Files and details are in README.md.

## Route
1. **Curation (J426):** 11,999 of 12,298 exposures kept (CTF fit ≤4.5 Å, astigmatism, ice and motion cut-offs).
2. **Picking and extraction:** blob picking (J429), inspect-picks thresholds (J438), extraction at 2.73 Å/px (J439): 3.62M particles.
3. **2D classification (J446/J450):** used only for references. Ab initio on all raw picks (J448) gave junk blobs and was dropped. Ab initio from the clean 2D side-view classes (J454/J455) gave the complex.
4. **Cleanup:** three rounds of heterogeneous refinement on all 3.62M particles, with two good references and junk/decoy references (J458 → J473 → J487). Result: 1,256,246 particles. Running it on everything rather than on the 2D selection recovers particles that 2D would have dropped.
5. **Re-extraction (J503):** 1.1375 Å/px, recentred. NU refinement J508 reached 2.98 Å.
6. **Masks:** receptor, receptor+micelle, pocket and receptor+Gα5 (J535/J536/J538/J539), built from J508.
7. **Focused 3D classification of the pocket, no alignment:**
   - J540 (K=8, hard): equal-sized classes with speckled pocket density, i.e. fitted noise.
   - J550 (K=4, soft): near-uniform posteriors; the pocket is identical in all classes (CC 0.92–0.99), and peptide density is present in every class.
   - **No discrete binding states or occupancy classes.**
8. **RBMC, split by exposure group** (J532/J533; the groups have different total doses). NU refinement **J553: 2.92 Å**. Kept.
9. **Local refinement, round 1** (J541, J558; tight 6 Å-edge masks, broad priors): reported 2.32 Å. This was shown to be a mask-edge FSC artefact: correlation rises at the mask edge, and edge-independent metrics showed no gain over J553. **Dropped.**
10. **3D variability analysis** (J594, plus a half-set reproducibility test J599/J600):
    - Coordinates are unimodal.
    - The only direction reproduced between halves is a flex of the lower receptor relative to the G protein, which does not reach the pocket.
    - **No reproducible heterogeneity at the pocket**, so particles were not split.
11. **Local refinement, round 2** (wide-edge masks, tight priors): J593 (LR-D, receptor+Gα5) and J602 (LR-C, G protein and scFv subtracted). Judged with edge-independent metrics: local half-map correlation in eroded receptor and pocket masks, corrected pocket FSC, and a vestibule sphere.
    - Neither beat J553 at the pocket or the vestibule at 4–3.5 Å.
    - LR-C was worse on every interior measure.
    - LR-D gained only in the 6–4 Å band and showed more correlation at its mask edge.
    - **Dropped. J553 stays the final map.**
12. **Post-processing:** compared global B −60/−90/−120, CryoSPARC auto-sharpening (B −137), DeepEMhancer (highRes, tightTarget), LocScale model-free, and EMmerNet.
    - B −60 with a 2.9 Å low-pass keeps the weak peptide slab continuous. LocScale gives the best overall shape.
    - DeepEMhancer and strong B-factors break the peptide density into fragments. Not used for interpretation.

## What the map shows at the ligand
- **Single binding state.** No discrete or continuous heterogeneity at the site could be separated.
- **Shape and position:** cortistatin-14 appears as a flat, elongated slab of non-receptor density, about 25–30 × 10–15 × 5–8 Å. It lies across the shallow extracellular vestibule, about 5–11 Å above the top of the TM bundle and off-centre toward −x. It does not reach deep into the helix bundle, which fits a shallow, open orthosteric pocket.
- **Reproducibility and strength:** the density reproduces between the half maps (CC 0.86), but it is weak, about 0.46 of TM-helix density, with local resolution around 4.4 Å.
- **Interpretation:** this reflects partial occupancy and/or mobility of the cyclic peptide on top of the receptor. Side chains are not resolved. The map shows where and how the peptide sits (a flat, membrane-parallel cap over the vestibule), not individual contacts.

## Model
I did not build an atomic model of the peptide. At about 4.4 Å, with no side-chain features, there is no receptor model to anchor register (no AlphaFold or ModelAngelo here) and many registers fit a 14-residue disulfide-cyclised peptide equally well. A model would therefore add no reliable information, and no step of the map processing needed one.

## Dropped or abandoned jobs
- J448 ab initio (junk); J523 RBMC (failed on unequal doses); External jobs J527–J531; J542 (truncated import); J541 and J558 (mask artefact); J587/J588 (killed); J597 (save error, replaced by J601); J593 and J602 (no gain).
