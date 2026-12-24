# CTF refinement and aberrations

- Fitting beam tilt, trefoil, tetrafoil, spherical aberration and anisotropic magnification improves CTF modelling; the gain is larger for higher-resolution maps.
- After particle curation, the case study tested two CryoSPARC Global CTF Refinement variants on the curated consensus refinement: (a) tilt, trefoil and anisotropic magnification; (b) the same plus tetrafoil and spherical aberration. Each was tested quickly with Homogeneous Reconstruction Only rather than a full refinement.
- In Global CTF Refinement plots, a fit is more trustworthy the brighter and more consistent the red and blue regions are in the data panel. Here tilt, trefoil and anisotropic magnification showed clear patterns while spherical aberration was ambiguous by eye, so the reconstruction test decided.
- Both Global CTF variants improved resolution in the case study; the variant including tetrafoil and spherical aberration was better.
- Per-particle defocus refinement (CryoSPARC Local CTF Refinement) changed defocus by under about 500 Å, and per-particle defocus landscapes showed a central minimum flanked by two weaker minima, typical of small particles. The reconstruction got slightly worse, so the case study did not apply it.
- After Global CTF refinement, the case study's Non-Uniform refinements also optimised per-group CTF parameters with tetrafoil and spherical aberration, but not anisotropic magnification, alongside per-particle scale minimisation and dynamic mask start at 1 Å. This reached about 2.64 Å.
- Anisotropic magnification changes little during processing, and refining it iteratively inside homogeneous or Non-Uniform refinement has occasionally been unstable, so the case study corrected it only in Global CTF Refinement.
