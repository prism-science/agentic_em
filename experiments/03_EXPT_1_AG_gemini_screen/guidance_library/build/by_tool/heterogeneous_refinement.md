# Heterogeneous Refinement

- Heterogeneous refinement against one good volume plus several junk ("decoy") volumes sorts junk from good particles in 3D without a 2D selection step, so rare views are less likely to be discarded.
- The case study ran four successive rounds of CryoSPARC Heterogeneous Refinement on the ~11.5 million Fourier-cropped particles at a refinement box of 64 voxels (matching the crop; the default 128 is slower), each time keeping the best class(es). After the first round it regenerated volumes by 5-class ab initio on 20,000 particles from the best class.
- Across the case study's four heterogeneous refinement rounds, the fraction in the best class was 48%, 63%, 92% and 95%, leaving about 2.3 million particles.
- Repeated heterogeneous refinement reaches diminishing returns when about 95% of particles go to the best class.
