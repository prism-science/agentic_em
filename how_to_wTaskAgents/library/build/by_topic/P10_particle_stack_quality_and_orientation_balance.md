# Particle stack quality and orientation balance

- CryoSPARC Rebalance Orientations removes particles from over-represented viewing directions. Its intra-bin exclusion criterion decides which particles go; `alignments3D/alpha` is CryoSPARC's internal name for per-particle scale, so choosing it removes the lowest-scale particles in crowded views.
- A histogram of per-particle scale after refinement is informative. A second population or shoulder at low scale usually consists of low-contrast or poorly matching particles that contribute nothing or degrade the reconstruction. Two overlapping populations show up as a shoulder on the main peak.
- CryoSPARC Subset Particles by Statistic (new in v4.7) splits particles on a per-particle statistic such as per-particle scale, either by fitting Gaussians or by manual thresholds.
