# Reference Based Motion Correction

- Souza et al. (2026) applied CryoSPARC Reference-Based Motion Correction (RBMC) to each of the six resolved 70S substates using the raw 50-frame movies and gain reference prior to final Ewald-sphere-corrected Homogeneous Refinement, improving every state by ~0.2-0.3 Å (for example, 2.7 -> 2.4 Å for AHA + E-tRNA, 2.9 -> 2.6 Å for P-tRNA, and 3.0 -> 2.8 Å for A,P-tRNA).
- Reference-Based Motion Correction requires direct read access to the original unaligned movies and gain reference linked from the initial_processing import job, and discards particles whose trajectories lie too close to the micrograph border or fail hyperparameter fitting (typically <0.5% of particles; in Souza et al., 82,198 -> 82,088 particles for AHA + E-tRNA).
