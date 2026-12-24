# RELION

- RELION is an alternative processing package. CryoSPARC particle and micrograph metadata can be converted to RELION STAR files and back (for example with pyem's csparc2star.py), so parts of a route can be done in either package.
- RELION 3D auto-refine with a soft solvent mask and Blush regularisation (RELION 5) is an alternative consensus refinement. Map behaviour can differ between CryoSPARC and RELION on the same particles, especially for small or flexible regions, so comparing them can be informative.
- RELION Bayesian polishing is an alternative to RBMC: it estimates per-particle motion tracks and B-factor-based dose weights, and can be trained on a subset to choose motion hyperparameters. It works from RELION-format movies and particles.
- RELION masked 3D classification without alignment (typically after signal subtraction of everything outside the region) is the classic alternative for focused classification of a ligand site; regularisation parameter T and the number of classes control how finely it separates states.
