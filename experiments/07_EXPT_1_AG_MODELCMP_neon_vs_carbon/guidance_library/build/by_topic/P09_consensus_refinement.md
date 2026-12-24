# Consensus refinement

- The case study's consensus refinements used CryoSPARC Non-Uniform Refinement with "minimize over per-particle scale" on and "dynamic mask start resolution" set to 1 Å.
- Setting the dynamic mask start resolution to 1 Å means the dynamic mask never activates, so refinement runs without a solvent mask and relies on Non-Uniform regularisation to suppress noise. This sometimes gives slightly better maps; whether it does here can be checked against the default.
- Per-particle scale compares each aligned particle's contrast with a projection of the current map. Minimising over it up-weights high-contrast, well-matching particles and down-weights poor ones, which often improves map quality slightly; the resulting values are also a useful particle-quality statistic.
- A consensus refinement is judged from the unsharpened and sharpened maps, the real-space mask, the FSC and cFSC curves, and the viewing-direction distribution, not from the resolution number alone.
- The case study's first consensus Non-Uniform refinement, on the de-duplicated, re-extracted particles from 3D cleaning, reported about 2.9 Å. The unsharpened map looked good; after sharpening, regions such as the intracellular end of the TMD became fragmented.
- CryoSPARC Orientation Diagnostics reports cFAR and SCF scores and the directional resolution of a refinement. It needs a mask; when the refinement ran without a solvent mask, the refinement's `volume.mask_fsc_auto` output can be supplied by swapping the low-level mask input slot.
- For the case study's first consensus refinement, Orientation Diagnostics gave cFAR ≈ 0.67 and SCF ≈ 0.826: views were well distributed for a GPCR but not uniformly sampled.
- RELION 3D auto-refine with a soft solvent mask and Blush regularisation (RELION 5) is an alternative consensus refinement. Map behaviour can differ between CryoSPARC and RELION on the same particles, especially for small or flexible regions, so comparing them can be informative.
