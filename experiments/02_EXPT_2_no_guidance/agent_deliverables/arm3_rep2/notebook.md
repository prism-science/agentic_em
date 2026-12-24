# Notebook — X2_C14, MRGPRX2–cortistatin-14–miniGqiN–scFv16 (arm3_rep2)

Workspace: x2_arm3_rep2 = W15 (created 2026-12-04). Lane x2_arm3. Pixel 0.91 Å.
Inputs: W1 J5 (4161 exposures, CTF of J3, session 20210311) + J6 (8137 exposures, CTF of J4, session 20210312). Total 12298.

## Plan
1. Curate exposures (CTF fit res, astig, ice thickness, motion).
2. Blob pick on subset -> 2D -> templates -> template pick on all (+ maybe Topaz) -> extract (box ~256 px @0.91, Fourier crop to ~1.2 Å/px for cleanup).
3. 2D cleanup, ab-initio (multi-class) + hetero refine with decoys to clean.
4. NU-refine full complex at full res; then local refinement on receptor+peptide (mask excluding G protein/scFv/micelle), 3D classification focused on the peptide/extracellular pocket to look for binding states.
5. Sharpen / locscale/DeepEMhancer for interpretation; optional peptide model.

## Log
- 2026-12-04: Workspace W15 created (empty dir; fresh start). Team assignments:
  - expert-01: exposure curation (curate_exposures_v2) on J5+J6.
  - expert-02: picking (blob/template picker, inspect picks) + extraction of subset; blob pick ~1000 mics, 100–160 Å, extract box 256 -> 128 (1.82 Å/px).
- Numbered job experts (01, 02) are DENIED by cs ("unknown job expert"); only new-job-expert can create jobs. Using new-job-expert per job type from now on.
- Exposure stats (expert-01 offline, curation/exposure_hist.png): CTF fit median 3.2 Å (1–99%: 2.7–3.7), defocus 0.4–2.0 µm, astig ≤530 Å, rel ice ~1.0. Very clean.
- **J628** curate_exposures_v2: CTF fit ≤4.5 Å, rel ice ≤1.1 -> 12,271 / 12,298 accepted (J628.exposures_accepted).

### 2D classification of blob subset (2D expert)
- J633 class_2D_new on J632.particles (274,145): K=100, mask 170 A, 40 online-EM iters, batch 200/class, 2 GPUs. Grid: class2d/2D_blob_grid.png
- About 11 classes show sharp side views of the complex at 6-7 A (micelle + G protein + scFv16). Many classes are blurry grainy blobs at 10-14 A, and some are large ice/carbon/edge blobs (21,27,33,34,55,69,74,90,...).
- J634 select_2D kept 16 classes: 6,9,29,37,43,46,49,52,57,76,80,85,89,91,96,99. That is 72,748 particles kept and 201,397 rejected.
- Lead review of J633 grid: ~11 sharp side-view classes (6–7 Å, TM helices + Gαq/Gβ + scFv visible). Many grainy 10–14 Å blobs (could be top views or junk) — will resolve with 3D decoy classification rather than 2D.
- J629 exposure_sets random 1000 mics; J630 blob pick 100–160 Å (924k); J631 inspect NCC≥0.35, power 500–1600 (312k); J632 extract 256->128 (1.82 Å/px) 274,145.
- Note: in pod, project files are at /mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2/ (not /project).
- Next: (a) ab-initio 3 classes on J634 for a reference + decoys; (b) template pick all 12,271 mics with J634 class averages.
- **J635** homo_abinit 3 cl on J634.particles_selected (72,748): cl0 11.4k junk blob, cl1 17.2k micelle/broken decoy, **cl2 44.2k = complex** (micelle + Gαβγ + scFv lobe; abinit/abinit_cls2.png). Use cl2 as reference, cl0/cl1 as decoys.
- **J636** template pick (J634 templates, 150 Å, min sep 0.6 d) -> 13.1M picks; **J637** inspect NCC≥0.40, power 500–2000 -> 4.98M; **J638** extract 256->128 (1.82 Å/px) -> **4,538,981**. Micrographs are close-packed; NCC not discriminative, so cleanup is left to 3D decoy classification.
- Decision: skip 2D on 4.5M; run heterogeneous refinement directly with J635 cl2 (good) + junk decoys (cl0, cl1) — decoy classification is more robust for sorting top views than 2D. Then remove duplicates, second round.
- **J639** hetero R1 (4 refs: good×2, decoys cl0, cl1; 1 GPU, batch 3000): cl0 1.87M 3.75 Å, cl1 1.46M 3.85 Å good; cl2 657k, cl3 556k junk.
- **J640** dedup 60 Å: 3,326,625 -> 3,326,272 (353 removed). NN analysis: no neighbours <60 Å after shifts; median spacing reflects close-packed real particles.
- **J641** hetero R2: cl0 1.648M 3.73 Å, cl1 1.182M 3.77 Å (both intact complex, at bin2 Nyquist 3.64 Å); 496k to decoys. Good set = J641 cl0+cl1 = **2,829,858**. Projections show clear helices in TM and G protein (hetero/R2_cls0.png).
- Decision: re-extract good set at box 256 -> 192 (1.2133 Å/px, Nyquist 2.43 Å) — compromise between disk (~210 GB f16) and expected ~2.6–3 Å resolution on 200 kV Arctica. Then consensus NU-refine.
- **J642** re-extract 256->192 (1.2133 Å/px): 2,824,778.
- **J643** NU-refine consensus (per-particle defocus + per-group CTF): **2.92 Å** GSFSC (auto-tight 2.95), B −158, 2.81M particles used. Beam tilt ~0.2 mrad in optics group 1. G protein/scFv sharp; receptor TM weaker; extracellular vestibule has a central plug (putative CST-14), not traceable yet. Renders refine/NU_consensus_v*.png.
- Next: masks (receptor+peptide; pocket; G protein/scFv for subtraction) and local resolution; then local refinement on receptor and focused 3D classification on pocket.
- **J644** local_resolution (FSC 0.5) on J643: G protein ≤2.8 Å (estimator floor 2.72), TM core 2.8–3.0 Å, extracellular vestibule 3.2 Å near helix tips -> 4.5–5.5 Å at top; pocket centre ~5–6 Å (likely the peptide's exposed part). Membrane normal = map z; extracellular at low z (~48–66), G protein at high z. Confirms need for receptor-focused refinement/classification.
- Masks (from J643, soft 6 px cosine; masks/make.py; protein vs micelle separated by local HF energy): **J645** mask_receptor (TM + ECL cap +15 Å), **J646** mask_pocket (15 Å-radius sphere on TM axis 24 Å extracellular of micelle centre; centre (110.2,131.9,75.3) Å), **J647** mask_subtract (all minus receptor), **J648** Gαβγ+scFv. Membrane normal (0.135,−0.458,0.879). Checked masks/mask_sections.png — sensible. No distinct peptide density visible in consensus.
- Next: particle subtraction (J647) -> local refine (J645) and focused 3D classification (J646) in parallel.
- **J649** particle_subtract (J643 particles/volume, mask J647): 2,811,074 subtracted particles; sanity check OK (removed signal = G protein/scFv + micelle projection).
- Launching in parallel: local refine on J649 with mask J645 (GPU 0); focused 3D classification (no alignment) on J649 with pocket mask J646 (GPU 1).
- **J650** local refine on J649 (mask J645, priors 5°/2 Å, extent 10°/4 Å, fulcrum mask centre, NU on): 3.05 Å (auto-tight), 2.9 Å with input mask; poses drifted 5–15° from J643 (possible noise fitting); resolution plateaued after iter 3. Pocket metric (top-12%-in-mask threshold): fraction of 14 Å pocket sphere above threshold 0.069 vs 0.105 in consensus J643 -> local refine NOT clearly better at the pocket. Mesh renders uninformative. Need a quantitative pocket metric -> half-map FSC within pocket mask.
- **J651** class_3D K8, focus mask pocket J646, solvent mask J645, 6 Å, simple init: 8 equal classes (11.8–13.9%), median max-posterior 0.43, pairwise pocket correlations 0.55–0.66 uniform, all classes have pocket density, no empty class -> noise split; no discrete states detectable at 6 Å in 15 Å sphere.
- Next (parallel): class_3D K4 with receptor mask focus at 4.5 Å, hard classification (ECL/peptide pose states); local refine v2 with tight priors (3°/1.5 Å), no recentering.
- Eval tool eval/evalmap.py (pocket/receptor-masked half-map FSC + phase-rand correction, slices, ChimeraX). Results: receptor-mask FSC0.143 J643 3.05 Å, J650 2.99 Å; pocket-mask corrected J643 3.05 vs J650 3.33 Å -> consensus J643 better at pocket; J650 noisier/over-sharpened. **Pocket mask J646 is mislocated**: upper half sits in solvent above the receptor (density starts ~h=0 along n); helix tops begin ~+2–8 Å. So J651 focused classification looked mostly at solvent — invalid test; needs redoing with a correct mask.
- No obvious ring-shaped cyclic peptide density above the bundle; candidate densities between helix tops near axis at +2..+12 Å along n. Need a receptor model to assign density -> model-building (Phenix map_to_model) to locate peptide and design a proper peptide mask.
- Model-building (Phenix, model/): resolve_cryo_em denmod of J643 halves (est. 2.5 Å, model/denmod_full.mrc); map_to_model + find_helices gives partial receptor (~150 res, register unverified, CC 0.5–0.7). Unexplained density in vestibule: centroid (108.6,130.8,83.5) Å, ~815–1470 Å³ (40–70% of 14-mer), h −28..−5 Å along n (caps top of TM bundle), curved/branched arc, half-map CC 0.82. Lined by TM2/ECL1, TM3, ECL2, TM6 (+TM4/ECL2, TM7). = putative CST-14. Masks: masks/mask_peptide_v2.mrc (blob+~5 Å, 23 nm³) and masks/mask_pocket_v2.mrc (blob+8 Å receptor, 58 nm³). Image model/peptide_blob.png — looks like plausible peptide position at top of TM bundle.
- Next: import v2 masks; redo focused classification with mask_peptide_v2 (valid state test).
- **J653** local refine v2 tight (prior 3°/1.5 Å, extent 6°/3 Å, no recentring): 3.03 Å auto-tight; median pose change 3.5° (vs 10° for J650).
- Pocket comparison with eval/evalmap.py using peptide mask v2 (half-map FSC within mask, phase-randomisation corrected, 0.143/0.5): **J643 consensus 2.85/3.26 Å**; J653 3.29/3.67; J650 3.57/4.15. Local refinements show high phase-randomised FSC in the small mask (mask/alignment-induced correlation) and worse corrected FSC -> receptor-only local alignment does not add real signal. **Decision: keep consensus J643 poses; improve via particle selection (peptide-focused classification) and data quality (RBMC), not local alignment.**
- **J652** class_3D K4, receptor focus J645, 4.5 Å, hard: 23.5/23.5/28.2/24.8%; pocket CC between classes 0.75–0.82; all classes have pocket density of similar strength; differences small, scattered on cytoplasmic side (subtraction residue). -> no discrete states.
- Launching RBMC (reference-based motion correction) on J643 particles on the free GPU.
- **J654/J655** imported mask_peptide_v2 / mask_pocket_v2. **J656** class_3D K6, focus pocket-v2, solvent receptor, 4 Å, hard: 16.1–17.0% each; all classes peptide density ≈2.2× receptor mean (±7%); pocket CC 0.61–0.70; receptor outside pocket CC 0.99; diffs = speckle -> noise. **Conclusion: three classifications (J651, J652, J656) find a single, occupied peptide state; no discrete alternatives.**
- J657 RBMC running. Next: 3D variability analysis on pocket for continuous heterogeneity (thoroughness).
- **J658** 3DVA (600k random subset of J649, mask J655, 5 Å, 3 comps): flat eigenvalues, unimodal Gaussian coordinate distributions, frame differences = mask-filling speckle; peptide density constant (±2–9%). No continuous motion or occupancy gradient. J666 (display) cleared — redundant.
- RBMC J657 failed (sessions differ in total dose 50.74 vs 47.87 e/Å²). Split by session (J659–J663 snowflake/External splits) -> J664 (session1) and J665 (session2) RBMC running.
- Post-processing test on J643 (post/): J668 sharpen B−60, J669 B−100; DeepEMhancer tight/highRes (needs LD_LIBRARY_PATH fix for GPU; post/scripts/run_deep.sh); LocScale model-free (EMmerNet-predicted reference) and feature-enhanced (background artefacts, rejected). Auto B−158 fragments pocket; B−60 most honest connected map; DeepEMhancer highRes most connected/tube-like (interpretation aid, verify against B−60); LocScale MF smooth, good. Recipe for final map: B≈−60 reference + DeepEMhancer highRes + LocScale MF.
- RBMC: J657 failed (sessions differ in dose). Split by session: J663/J660 exposures, J661/J662 particles. **J665** session2 RBMC -> 1,862,790; J664 session1 died (RAM; ~125 GB/RBMC process); **J667** session1 rerun (hyperparams from J664) -> 946,911. Total 2,809,701 at 192 px/1.2133 Å. Hyperparams s1 (5.48e-3, 500, 1.48e-2), s2 (6.43e-3, 500, 1.96e-3). Dose weights sensible (frames 1–6 strongest). Lesson: never run two RBMC jobs concurrently.
- Next: NU-refine on J665.particles_0 + J667.particles_0 (with per-particle defocus, per-group CTF incl. higher-order).

## NU refine after RBMC — J670
- J670 nonuniform_refine_new, J665.particles_0 + J667.particles_0, init J643.volume, C1, per-particle scale + defocus, per-group CTF (tilt, trefoil, Cs, tetrafoil, aniso mag). 10 iterations, ~2.8 h.
- **GSFSC 2.69 Å** (J643: 2.92), B −152, 2,800,529 particles used (9,172 rejected with scale ≤0). Beam tilt grp1 ~0.27 mrad; aniso mag det 0.998/0.999.
- Pocket eval (mask_peptide_v2, phase-randomisation corrected, 0.143/0.5): **J670 2.70/3.19** vs J643 2.85/3.26. Receptor-mask corrected: 2.88 vs 3.05.
- Decision: J670 is the final map. Next: sharpening, local resolution, DeepEMhancer/LocScale, deliverables.
- Post-processing of J670 in CryoSPARC:
  - J671 sharpen B−50; J672 sharpen B−80.
  - J673 local resolution (FSC 0.5, J670 FSC mask). Core floors at 2.72 Å; median 2.80 Å.
  - J674 local filter (auto B −150). Used as a local-resolution guide only.
- Local resolution in masks (median, IQR):
  - mask_peptide_v2: 3.23 Å (2.90–3.96)
  - mask_pocket_v2: 3.23 Å (2.88–4.15)
  - receptor: 3.04 Å (2.77–3.47)
- The peptide core is near 3 Å and its periphery and termini are 4–5 Å, so I keep a moderate B (−50 to −80). DeepEMhancer, LocScale and the peptide model are running.
- DeepEMhancer highRes and tightTarget, plus LocScale MF (-res 2.69), on the J670 halves → post/J670_*.mrc (GPU 1; LocScale OOMs if run alongside DeepEMhancer).
- Pocket comparison: post/compare_pocket_J670.png.
  - At equal volume, B−50 and B−80 give connected peptide density; B−152 fragments it.
  - DeepEMhancer is crisp but must be checked against B−50. LocScale is the smoothest.
  - Peptide-mask mean-over-threshold: B−50 0.38, B−80 0.32, B−152 0.15, LocScale 0.52.
  - **Primary sharpened map: J671 (B−50).**
- Deliverables assembled in deliverables/map_J670/ (scripts/assemble.sh). My own FSC recomputation from the halves gives 0.143 at:

  | mask | resolution |
  |---|---|
  | unmasked | 3.0 Å |
  | J670 FSC mask | 2.7 Å |
  | auto-tight | 2.65–2.68 Å |

  The uncorrected peptide-mask FSC never drops below 0.143 because the mask is small (mask correlation); the phase-randomisation corrected value is 2.70 Å (eval).

## Peptide model (optional) — pepmodel/
- Ideal CST-14 hairpins (I′ and II′) placed by rigid-body search. Best fit: type I′ with the turn pointing out of the pocket (chain-P CC 0.33, against ≤0.22 for the others).
- Six registrations threaded and refined against half A, checked against half B:

| Registration | CC on half B |
|---|---|
| native | **0.357** |
| shift +1 | 0.301 |
| strand swap | 0.301 |
| shift −1 | 0.222 |

- Final model: pepmodel/final_model.pdb. CC_mask 0.66, peptide CC 0.44; Ramachandran favoured 90.6%; clashscore 10.8; MolProbity score 2.74.
- Pose: a flat hairpin, shallow in the vestibule. The C2–C13 disulfide end is deepest. The R3–D184 salt bridge (TM5) follows from the registration. Aromatics F5, F6 and W7 contact TM2/3/6/7.
- ECL1/2/3 are not built; 373 Å³ of density near TM4/TM5 is unmodelled (probably ECL2).

## Hand-in
- deliverables/: README.md, route.md, map_J670/ (maps, halves, masks, FSC, locres, sharpened maps), model/, compare_pocket_J670.png. Run finished.

## Resume (after interruption)
- All deliverables were present on disk but readable only by their owner, and DONE was missing. I made deliverables/ and notebook.md world-readable (chmod a+rX) and added flat final_map_J670_* copies at the top of deliverables/ (listed in README). I recreated DONE.
- Resume 2: DONE was missing again. Added CryoSPARC's FSC plots for J670 and deliverables/manifest.json (the role of each file), then recreated DONE.
