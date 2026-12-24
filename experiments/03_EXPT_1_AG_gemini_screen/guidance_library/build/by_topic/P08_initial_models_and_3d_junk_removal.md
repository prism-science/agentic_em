# Initial models and 3D junk removal

- Heterogeneous refinement against one good volume plus several junk ("decoy") volumes sorts junk from good particles in 3D without a 2D selection step, so rare views are less likely to be discarded.
- The case study made its good volume by ab initio reconstruction (1 class) from the particles selected in 2D classification of the blob picks, and its decoy volumes by ab initio reconstruction (5 classes) from the particles rejected in that 2D selection. A decoy that turned out to look like a good GPCR would be left out of the decoy set.
- The number of decoy classes needed depends on how diverse the junk is; 1–5 is sufficient in most cases. Ab initio volumes for cleaning can be made from a small particle subset: 20,000 particles sufficed in the case study, with 50,000–100,000 suggested if volumes look poor.
- The case study ran four successive rounds of CryoSPARC Heterogeneous Refinement on the ~11.5 million Fourier-cropped particles at a refinement box of 64 voxels (matching the crop; the default 128 is slower), each time keeping the best class(es). After the first round it regenerated volumes by 5-class ab initio on 20,000 particles from the best class.
- Across the case study's four heterogeneous refinement rounds, the fraction in the best class was 48%, 63%, 92% and 95%, leaving about 2.3 million particles.
- Repeated heterogeneous refinement reaches diminishing returns when about 95% of particles go to the best class.
