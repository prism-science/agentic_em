# Subset Particles by Statistic

- A histogram of per-particle scale after refinement is informative. A second population or shoulder at low scale usually consists of low-contrast or poorly matching particles that contribute nothing or degrade the reconstruction. The case study saw two overlapping populations, visible as a shoulder on the main peak.
- CryoSPARC Subset Particles by Statistic (new in v4.7) splits particles on a per-particle statistic such as per-particle scale, either by fitting Gaussians or by manual thresholds.
- The case study kept particles with per-particle scale above 0.9 (manual single threshold), removing about 400,000 more and leaving about 1.6 million. Choosing a threshold that removes poor particles without hurting resolution may take trial and error.
- After rebalancing and per-particle-scale filtering, the case study's consensus map had essentially unchanged quality and GSFSC resolution, with unmasked cFAR rising slightly (about 0.70 to 0.76). The benefit appeared later, in local refinement and classification.
