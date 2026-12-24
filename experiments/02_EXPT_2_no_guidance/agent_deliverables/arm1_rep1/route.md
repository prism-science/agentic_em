# Route taken (arm1_rep1)

1. **Input.** W1 preprocessing: J3/J4 motion correction and J5/J6 CTF, 12,298 micrographs from two sessions.
2. **Curation (J423).** Kept micrographs with CTF fit ≤5 Å and relative ice ≤1.1: 12,275 kept.
3. **Picking.**
   - Blob picker, 100–150 Å (J424): 11.4 M picks.
   - Pick thresholds NCC>0.4, power 650–1500 (J431): 2.10 M picks.
   - Extraction at 1.82 Å/px (J434): 1.83 M particles.
   - **Dropped:** template, Topaz and crYOLO picking. The blob picks plus decoy-based heterogeneous refinement recovered enough good particles, so the extra effort wasn't justified.
4. **Cleaning.**
   - 2D classification (J437) gave 15 clear complex classes, 329k particles (J440). These were used only to make references.
   - Ab initio: 3 good references (J441) and 4 decoy references from rejected particles (J442).
   - Heterogeneous refinement of **all** 1.83 M particles against good + decoy references, two rounds (J443, J452): 786k particles.
   - **Kept** this approach: it recovers good particles that 2D classification misses.
5. **Consensus.** Re-extraction at 1.12 Å/px, box 208 (J459). NU refinement with defocus and global CTF refinement (J464): 3.05 Å.
6. **Masks.** Plain thresholding could not separate the receptor from the LMNG/GDN micelle. I built a protein-only receptor mask from a local high-pass "envelope" of the sharpened map, extended to cover the extracellular cap: rec_v4 (J467). I also made a pocket mask (pocket_v1, J474) and a subtraction mask (J481).
7. **Local refinement, tried and dropped.**
   - Local refinement with the receptor mask: J469, 2.96 Å.
   - Signal subtraction (J482) plus local refinement: J483, 2.88 Å.
   - Both raised the masked FSC, but local resolution at the extracellular pocket was **no better, or worse** (J488, J489 vs J468). The receptor/peptide (~40 kDa in a micelle) is too small to align on its own.
   - These maps were not used as final maps.
8. **Binding states.**
   - Focused 3D classification on the receptor (J472, K=8) and on the pocket (J475, K=6).
   - 3D variability analysis on the pocket (J476).
   - Per-class reconstructions compared with a random-subset baseline (J490–J497).
   - All found **no discrete second state**: only continuous, unimodal helix motions concentrated at the intracellular end. **Decision: one binding state; keep all particles.**
9. **Polishing (kept).**
   - Reference-based motion correction, run per session because the two sessions differ in total dose (50.74 vs 47.87 e/Å²; a single run failed, J498).
   - Particles were split by exposure group into J499 and J500, then polished in J501 and J502.
   - NU refinement of the 782k polished particles (J513): 3.04 Å globally (unchanged).
   - Local resolution at the extracellular cap improved by 0.1–0.3 Å in every height band (for example z58 5.2 → 4.9 Å, z62 4.6 → 4.4 Å).
   - **J513 is the final map.**
10. **Validation.** FSC of J513 within masks covering the peptide site:
    - rec_v4: 3.01 Å (J521);
    - pocket_v1: 3.17 Å (J522);
    - both uncorrected (see the README caveat).
    - Local resolution: J520.
    - My own phase-randomised FSC for the small masks was unstable, so it was dropped.
11. **Interpretation aids.** LocScale (model-free) and DeepEMhancer (wideTarget) maps from the J513 half maps, imported as J525 and J526.
12. **Model, not built.** phenix.map_to_model built no fragments at the extracellular cap, and its sequence registration was unreliable. A peptide model at 4.5–6 Å local resolution would be weakly constrained. The optional model was therefore not attempted.

**Other ideas not pursued, and why.**
- Re-picking with Topaz: the particle number was not limiting. 783k particles already gave 3.0 Å, and the pocket is limited by flexibility and order, not by particle count.
- cryoDRGN: 3DVA and focused classification showed only continuous motions, with no discrete states to find.
