# Orientation Diagnostics

- CryoSPARC Orientation Diagnostics reports cFAR and SCF scores and the directional resolution of a refinement. It needs a mask; when the refinement ran without a solvent mask, the refinement's `volume.mask_fsc_auto` output can be supplied by swapping the low-level mask input slot.
- For the case study's first consensus refinement, Orientation Diagnostics gave cFAR ≈ 0.67 and SCF ≈ 0.826: views were well distributed for a GPCR but not uniformly sampled.
