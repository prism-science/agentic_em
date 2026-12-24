# Consensus refinement

- A consensus refinement is judged from the unsharpened and sharpened maps, the real-space mask, the FSC and cFSC curves, and the viewing-direction distribution, not from the resolution number alone.
- CryoSPARC Orientation Diagnostics reports cFAR and SCF scores and the directional resolution of a refinement. It needs a mask; when the refinement ran without a solvent mask, the refinement's `volume.mask_fsc_auto` output can be supplied by swapping the low-level mask input slot.
- RELION 3D auto-refine with a soft solvent mask and Blush regularisation (RELION 5) is an alternative consensus refinement. Map behaviour can differ between CryoSPARC and RELION on the same particles, especially for small or flexible regions, so comparing them can be informative.
