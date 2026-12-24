# Route — EMPIAR-10853 (MRGPRX2–Gs/mini-Gq–scFv16 + cortistatin-14), arm2_rep1

Full details (job IDs, plots, numbers) are in ../notebook.md. Here is the short account.

## Result in one paragraph
The final ligand-site map is a receptor-focused Local Refinement (**J285**, 1.72 M particles, 2.65 Å corrected FSC in a receptor+peptide mask; ~2.9 Å local resolution at the peptide), with the whole-complex consensus **J264** (2.41 Å) as a companion. The pocket holds ~1,500 Å³ of density not explained by the receptor helices (about 75% of a 14-mer). It sits at the extracellular entrance, with a deep lobe on the TM3/TM5 side (sub-pocket 1) and a shallow part extending toward TM1/TM7. This matches the published binding mode. The density is about 0.5–0.6 of the helix level, which suggests partial occupancy or a mixture of poses. I tried hard to separate binding states (focused 3D classification and cryoDRGN). Every apparent state failed a matched solvent noise control, so I report **one** ligand-site map and do **not** claim separate states. Ring (disulfide) versus linear peptide cannot be decided from these maps.

## Steps (kept unless noted)
1. **Curation** (J21): CTF fit, ice thickness and intensity thresholds chosen from the distributions → 11,587 / 12,298 micrographs.
2. **Denoiser + Junk Detector** (J23, J34): used for picking and for rejecting picks near junk.
3. **Templates**: blob picks on a random subset → 2D (J59) → 30 templates covering all views, including rare top views (J60).
4. **Template picking** on all micrographs (J64/J65) → junk rejection (J68) → 9.65 M picks. Extraction at 256 px → 64 px (J72, 8.79 M).
5. **3D cleaning instead of 2D selection**: 1 good ab initio volume plus 5 decoys from the rejected 2D classes. Four rounds of heterogeneous refinement at 64 px, with the stack split across two GPUs. Result: 2.55 M particles. Duplicates removed and re-extracted at 320 → 256 px (J104/J105, 2.49 M).
6. **Consensus NU** (J106, 2.93 Å; per-particle scale on, dynamic mask start 1 Å).
7. **Stack curation**: Rebalance Orientations by per-particle scale (J120), then a view-aware per-particle-scale cut (J124) → 1.74 M. Global resolution was unchanged, cFAR improved, and the stack was cleaner for local work.
8. **Global CTF** (J138: tilt, trefoil, tetrafoil, Cs, aniso mag) → NU J167, 2.65 Å.
   - Dropped: fitting CTF inside NU (J146), because it degraded the extracellular region.
   - Note: the fitted Cs is ≈3.0 mm, against the nominal 2.7 mm. This possibly reflects a small pixel-size miscalibration. It is absorbed by the CTF fit and was not pursued further.
9. **RBMC per session** (two dose groups). The default empirical dose weights put high-frequency weight back into the late frames. I re-estimated them with the spatial prior at ⅕ of its estimate and kept the original motion hyperparameters. Session 1 was chunked to avoid out-of-memory kills. Result: NU J264, 2.41 Å.
10. **Local refinement of receptor + site** (mask J142, map-derived because no PDB/sequence was available offline).
    - Dropped: the case-study settings (±10°/5 Å with re-centring, J172), which over-fitted with radial streaks.
    - Kept, **J285**: Gaussian priors 2°/1.5 Å, search ±3°/2 Å, no re-centring, alignment limited to 4 Å, initial low-pass 4 Å. The map is artefact-free and has better helix and pocket density.
11. **Peptide localisation (P16)**: sequence-free poly-Ala TM trace (Phenix RSR) → residual density → peptide masks pep_soft/pep_binary (J315/J316).
12. **Heterogeneity (P14)**, every test paired with an identical-geometry solvent noise control:
    - Focused 3D classification without alignment on J204/J285 particles (several settings, K=3–10): ESS was indistinguishable from the control.
    - Signal subtraction (J305/J306) + cryoDRGN (z8). The latent space, PCA, k-means and group-difference maps were all indistinguishable from the control. The differences were box-centred amplitude/CTF rings, not the pocket.
    - Focused classification of the subtracted particles (J344, fair control J345). Site ESS 1.74 against 2.95 in the control, so the assignment is more confident. However, the full-particle reconstructions of the classes (J355/J357/J359) differ from a random subset (J353) **less** than reconstructions of classes chosen on pure solvent (J361/J363) differ from it. The site-class differences (±15% in peptide-core density) therefore cannot be separated from selection bias.
    - **Dropped** as states. J357 (J344 class c1, a more continuous upper-pocket density) exists in the workspace as an exploratory view only.
13. **Validation and sharpening (P15)**:
    - Validation (FSC) with noise substitution in several masks. J144 (receptor + whole peptide) is the reporting mask; the auto mask clips the upper site.
    - Peptide-only mask FSC is unreliable: the mask is too small, and the phase-randomised curve tracks the tight curve.
    - Local resolution J323.
    - B-factor series −40…−142: B −60 is the best compromise (side chains plus a clean background). B −40 or the unsharpened map keeps the peptide most continuous; the auto value (−142) fragments it.

## What I did not do and why
- **Peptide atomic model**: not built. No reference model or sequence file was available offline. The density gives no ring hole or side-chain register at the site. A model would be unconstrained, and it would not have improved the mask, since the residual-density mask already serves that purpose.
- LocScale/DeepEMhancer: not used for the deliverable, to avoid adding density not supported by the data.
- Split-half "classify one half, validate on the other" test of the J344 classes: judged unlikely to change the verdict given the solvent-control result.

## Interpretation
- Cortistatin-14 binds as a single shallow-pocket density: deep in the TM3–TM5 acidic side, then extending toward TM1/2/7. This is consistent with Lys3 in sub-pocket 1 and the rest of the peptide over the hydrophobic sub-pocket 2.
- The density is weaker than the helices and partly discontinuous at higher B. This fits partial order, or a mixture of conformations (possibly cyclic and TCEP-reduced linear forms), that these data could not separate into distinct, validated states.
