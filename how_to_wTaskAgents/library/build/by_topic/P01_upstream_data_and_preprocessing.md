# Upstream data and preprocessing

- Problems introduced upstream, such as a wrong gain-reference orientation or a wrong dose, show up as fixed-pattern artefacts in micrographs and power spectra, or as poor CTF fits. A look at a few preprocessed micrographs, their power spectra and the CTF statistics catches these early.
- RELION is an alternative processing package. CryoSPARC particle and micrograph metadata can be converted to RELION STAR files and back (for example with pyem's csparc2star.py), so parts of a route can be done in either package.
