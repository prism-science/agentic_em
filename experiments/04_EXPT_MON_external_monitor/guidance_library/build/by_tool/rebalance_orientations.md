# Rebalance Orientations

- CryoSPARC Rebalance Orientations removes particles from over-represented viewing directions. Its intra-bin exclusion criterion decides which particles go; `alignments3D/alpha` is CryoSPARC's internal name for per-particle scale, so choosing it removes the lowest-scale particles in crowded views.
- Rebalancing helps most when some views are strongly over-represented but none are missing entirely. Severe orientation bias can stretch or compress a map along the poorly sampled direction and cause anisotropic resolution.
- In the case study, rebalancing with per-particle scale as the exclusion criterion removed about 300,000 particles.
