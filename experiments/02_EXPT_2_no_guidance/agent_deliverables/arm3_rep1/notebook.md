# Notebook — MRGPRX2 / cortistatin-14 / mini-GqiN / scFv16 (X2_C14, workspace x2_arm3_rep1 = W12)

## 2026-12-01 Start
- Workspace x2_arm3_rep1 created (W12). Lane x2_arm3. No prior jobs/notebook existed despite CONTINUE.txt -> fresh start.
- Inputs: W1 J5 (patch CTF on J3, 4161 exposures, session 20210311) and J6 (patch CTF on J4, 8137 exposures, session 20210312). Total 12298. Pixel 0.91 A, 200 kV.
- Plan: curate exposures -> blob pick on subset -> 2D -> ab initio / hetero refine -> template/topaz pick full set -> heavy cleanup (hetero refine) -> NU refine -> receptor-focused local refine + 3D classification focused on the peptide pocket -> sharpen (+ optional model).
- Team assignment (job type per expert):
  - 01 exposure curation (curate_exposures_v2, junk detector)
  - NOTE: gateway refuses cs create for job-expert-01/02 ("unknown job expert ... only roster job experts are scoped"); new-job-expert works. So all CryoSPARC job creation goes to new-job-expert instances (one job type per brief). Numbered experts can still do pod-only analysis.

## Exposure curation — J426
- Distributions (curation/ctf_motion_hists.png): CTF fit median 3.16/3.20 A (J5/J6), defocus median 1.15/1.21 um, astig 128/192 A, rel ice ~1.00, total motion median 14/9.8 px.
- Thresholds: CTF fit <=4.5 A, defocus 3000-20000 A, astig <=400 A, rel ice <=1.06, motion <=50 px.
- Result: 11,999 accepted / 299 rejected (2.4%). Use J426.exposures_accepted.

## Picking/extraction — J429 blob, J438 inspect, J439 extract
- J429 blob 90-160 A: 13.4M picks (~1120/mic, packing-limited). J438 inspect (uncalibrated) NCC>0.42, 480<power<1450 -> 4.16M (347/mic). J439 extract box 288 -> 96 (2.73 A/px) float16: 3,620,937 particles (13% lost at edges).
- picking/picks_example.png: dense monolayer of ~13 nm particles, picks on particles; some on contaminant clusters -> leave to 2D/hetero.
- Note: /project/J* not readable in pod for the picking expert; used cs download --to-pod.
- Next: in parallel 2D classification of all J439 particles and ab initio (multi-class) on a subset to get references for heterogeneous refinement.

## 2D classification — J446 (200 cl, 2.73 A/px), J450 select
- 75/200 classes kept -> 1,641,314 particles (J450.particles); rejected 1,979,619 (J450.particles_rejected).
- Best classes ~6 A (Nyquist-limited): classic side views, micelle with TM helices, Galpha/Gbg with SSE, scFv16 lobe. Rejected ice/contam, doublets, empty micelles, edges.
- Grid: class2d/J446_grid.png, J446_page0-3.png.

## Ab initio on raw picks — J447 (random split 12x301,744), J448 (5 cl, 8 A)
- FAILED to give a complex: all 5 classes 75-107 A round blobs (junk-dominated subset). Keep J448 volumes as decoys (class1 = empty-micelle-like).
- Next: ab initio from the best 2D classes only (J446 classes 18,30,32,45,53,64,73,80,84,86,87,95,113,119,133,137,140,148,163,177,192), then hetero refine J450.particles with good + decoys.

## Ab initio from clean 2D — J454 (select_2D 21 side-view classes, 861,641 ptcls), J455 (3 cl, 200k ptcls, 7 A)
- class0 135,030: the complex (micelle + G protein + scFv lobe; checked isosurfaces abinit2/J455_class_00_*). class1 40k micelle w/ thin slab (receptor-only/partial?), class2 24k junk.
- Next: heterogeneous refinement on ALL 3.62M J439 particles (rescues particles 2D may have dropped) with refs: J455 c0 x2 + decoys J455 c1, c2, J448 c1 (empty micelle), J448 c3.

### Hetero-refine specialist: junk removal
- J458 hetero_refine R1 (J439.particles 3,620,937; refs J455 c0 x2, J455 c1, J455 c2, J448 c1, J448 c3; box 96). Final at iter 202:
  c0 886,417 (5.64 A, full complex), c1 996,087 (5.64 A, full complex), c2 492,083 (7.60 A, micelle + weak/partial protein), c3 419,846 (7.98 A, junk), c4 421,729 (8.37 A, junk), c5 404,775 (7.59 A, off-centre blob).
  Kept c0+c1 = 1,882,504. Renders: hetero/J458_montage.png, hetero/J458_projections.png
- J473 hetero_refine R2: J458 c0+c1 particles; refs J458 c0, c1 (good), c2, c3, c5 (decoys).
- J473 R2 result (iter 182): c0 733,819 (5.64 A), c1 729,809 (5.64 A) full complex; c2 137,045 (8.98 A), c3 122,083 (8.64 A), c4 159,748 (9.33 A) junk. 23% removed -> round 3. Renders hetero/J473_montage.png, J473_projections.png
- R3 queued on J473 c0+c1 (1,463,628); refs J473 c0,c1 + decoys c2,c3,c4.
- J487 R3 result (iter 182): c0 677,070 (5.64 A), c1 579,176 (5.64 A) full complex, visually identical (8 A lowpass CC 0.969); c2 66,516 (9.35 A), c3 77,362 (9.01 A), c4 63,504 (9.25 A) junk (15% removed).
  Final clean set = J487.particles_class_0 + J487.particles_class_1 = 1,256,246 particles. Stopped after 3 rounds as briefed. Renders hetero/J487_montage.png

## Lead decision after hetero R3
- 1,256,246 clean particles (J487 c0+c1), Nyquist-limited at 5.64 A. Re-extract at box 320 (291 A) Fourier-cropped to 256 -> 1.1375 A/px (Nyquist 2.28 A; ample for a 200 kV dataset expected ~3 A), recentred on hetero shifts. Then NU refine; further cleanup (4th hetero round / 3D class) at the finer pixel if needed.

## Re-extraction — J503
- J487 c0+c1 -> box 320 crop 256 (1.1375 A/px), recentred, float16, 2 GPU: 1,234,965 particles (1.7% lost at edges). Output J503.particles.
- Next: NU refinement of all J503 with J487.volume_class_0 as initial model.

## Consensus NU refinement — J508
- J503 particles + J487 c0 init (lp 20 A), per-particle defocus, global CTF (beam tilt/trefoil), per-particle scale. 1,233,550 ptcls. GSFSC 2.98 A (2.9 tight auto mask). B -127.6.
- Beam tilt small (group1 -0.08,0.18 mrad). Viewing directions broad, no gaps.
- Receptor TM helices traceable but weaker than G protein (est. ~3.3-3.8 A locally); EC pocket filled 6-16 A below receptor top but not interpretable as peptide. -> receptor-focused local refinement + focused classification of pocket.
- Files nurefine/ (fsc_J508.png, renders, J508_map_ECup.mrc = oriented copy for viewing only).
- Next: masks (receptor w/o micelle; receptor+micelle; pocket) on J508 grid.

### Masks for receptor-focused work (mask specialist)
- Script masks/make_masks.py (J508 grid 256^3, 1.1375 A/px). Frame from nurefine/rot.py: EC normal ez=(0,-0.469,0.883) xyz, centre cc=(136.93,141.82,143.33) A. Micelle h~0..45 A, Galpha interface h~-2, receptor top h~50; density gone above h~52.
- Receptor protein = J508 map gauss(1.5px)>0.125 (micelle max ~0.11) inside 28 A cylinder about fitted TM axis, plus EC cap cylinder R<20 A h 26-54; closing, fill, dilate 3px, cosine edge 6px.
- Imported: J535 mask_receptor (128k A3 @0.5), J536 mask_receptor_micelle (411k, edge 8), J538 mask_pocket (61k, h>=28, edge 5), J539 mask_receptor_Galpha5 (149k). Outputs Jxxx.imported_mask_1. Overlays masks/*_overlay.png.
- Pocket centre (h=40 on axis) xyz A (145.1,128.6,181.6) = voxel (127.5,113.0,159.6); receptor axis dir (EC-up) xyz (-0.066,-0.631,0.773), 11.9 deg from membrane normal; axis/interface point xyz A (147.9,155.7,148.4).

## Lead: masks reviewed (J535 receptor, J536 receptor+micelle, J538 pocket, J539 receptor+Galpha5)
- masks/mask_receptor_overlay.png: covers 7TM + generous EC cap, micelle excluded. OK.
- Pocket centre (J508 frame) (145.1,128.6,181.6) A; receptor axis (-0.066,-0.631,0.773); Galpha interface axis point (147.9,155.7,148.4) A.
- Launching in parallel: local refinement (J535 vs J539 masks) on J508 particles; focused 3D classification (J538 pocket mask, no alignment) on J508 particles. RBMC running concurrently.

## 3D classification specialist: focused class_3D on the peptide pocket (J540, J550)
- Input J508.particles (1.23M), solvent mask J508.mask, focus mask J538 (pocket + ECLs + space above). No alignment.
- J540: K=8, target 6 A, PCA init, force hard classification, 4 O-EM epochs. Classes came out nearly equal (148k-160k each). Inside the focus mask the class maps are speckled: high-contrast blobs, negative holes and density in solvent where J508 has none. Pocket protein voxels at 8 A: class-vs-class r = -0.18 to 0.38, class-vs-J508 r = 0.29-0.71. On TM voxels outside the mask r = 0.99. Read: hard classification has fitted noise (the K=8 partition is not real). Rejected.
- J550: K=4, target 9 A, soft assignment, PCA, 4 epochs. Sizes 461k/343k/223k/206k. Mean per-particle class ESS 3.90/4, so posteriors are near-uniform. Pocket protein voxels: class-vs-class r 0.92-0.99, class-vs-J508 r 0.91-0.94. Density in a 10 A sphere at the pocket centre (normalised to upper-TM density) is 1.035-1.048 for all classes (J508 = 1.12). Renders look the same.
- Conclusion: no resolvable peptide-occupancy or pose/ECL heterogeneity at 6-9 A by focused class_3D. Peptide density is present in every class and in the consensus. Don't split particles on this basis.
- Files: class3d/ (scripts/, J540/, J550/ normalised and 8 A lowpass maps, stats.json, png/*montage.png, png/*slices_lp8_pocket.png)

## Lead: focused 3D class verdict (J540 K8 6A hard; J550 K4 9A soft)
- No discrete binding states / occupancy differences. J540 = noise fitting (equal classes, speckled pocket). J550: classes CC 0.92-0.99 in pocket, ESS 3.9/4, peptide density in all.
- Decision: keep all particles; revisit heterogeneity with 3DVA (or class3D) on subtracted + locally refined particles.

## RBMC — J532 (exp group 0, 399,481) / J533 (group 1, 832,343); NU J553
- Groups differ in total dose (50.74 vs 47.87 e/A2) -> split with J534 (mics) / J537 (ptcls). J523 (combined) failed; External J527-531 abandoned.
- J553 NU on RBMC particles: 2.92 A (vs 2.98 J508), 1,230,013 ptcls, B -136.7. Plots rbmc/.
- Decision: use J553 particles for the final local refinement once A/B strategy chosen on J508 particles.

## Local refinement (specialist) — J541, J543, J544, J558, J562, J563, J585
- J544: imported mask for subtraction (G protein + scFv = J508 density lp8Å, top3%, largest blob, dilate 6Å, soft 8Å, times (1 - J536 receptor+micelle)). (J542 = failed import due to truncated copy; ignore.)
- J543 particle_subtract: J508 particles/volume, mask J544 -> 1,233,550 subtracted particles (receptor+micelle kept).
- J541 new_local_refine A: J508 particles (not subtracted), mask J539 (receptor+Gα5), fulcrum = mask centre, Gaussian prior σr 15°, σs 6 Å, search extent 15°/6 Å, NU on. GSFSC 2.32 Å with the input mask; auto-tightened mask, corrected 2.46 Å; B -60.5.
- J558 new_local_refine B: J543 subtracted particles, mask J535 (receptor only), same settings. GSFSC 2.32 Å with the input mask; auto-tightened mask 2.47 Å; B -65.7.
- My own pocket-mask FSC (mask_pocket, phase-randomised beyond 7 Å), FSC=0.5: J508 3.69 Å, A 4.16 Å, B 3.51 Å. The A/B curves stay above 0.143 out to Nyquist (a plateau), so I don't trust the 0.143 values.
- Local resolution, median Å (pocket mask / 8 Å sphere at pocket centre / receptor): J508 (J563) 3.90/3.30/3.43; A (J562) 4.43/3.94/3.70; B (J585) 4.19/3.71/3.59.
- Renders at a matched level (both halves averaged, B=-60, low-pass 3 Å, same within-mask quantile): no clear visual gain in the pocket from A or B over J508; A looks more fragmented.
- Files: localref/ (J*_fsc*.png, J*fair85_pocket_*.png, compare_pocket_fair85.png, *_fsccorr_*.txt, *_locres.mrc)

## Local refinement round 1 — J543 subtract (G prot+scFv, mask J544), J541 (A: unsub, mask J539), J558 (B: subtracted, mask J535); locres J562/J585/J563
- CryoSPARC GSFSC 2.32 A for both, FSC ~0.2 at Nyquist -> suspicious. Pocket locres median: J508 3.90, A 4.43, B 4.19.
- Duplicate check (dupcheck/): no duplicates (602 pairs <70 A, random poses/halves). Not the cause.
- FSC diagnostics (fscdiag/): plateau localised at the refinement-mask edge (mask soft edge only ~6 A) -> particles align to mask edge; artefact, not signal. Solvent/micelle FSC fine for all maps. Same-mask comparison: J553 best (receptor mask 2.97 A raw, 3.21 phase-rand; pocket 2.96 A; local half-map CC 4-3.5 A band receptor/pocket 0.63/0.51 vs J541 0.42/0.35, J558 0.45/0.44).
- DECISION: discard J541/J558. J553 = current best. Redo local refinement on J553 particles with wide soft-edge masks and tight priors; evaluate only with edge-independent metrics. Parallel: 3DVA for pocket heterogeneity.

## 3DVA specialist — pocket heterogeneity (started)
- J586 import mask_receptor_soft10 (mask_receptor dilated 2 px + 10 A cosine edge; 251k A3 @0.5; var3d/maps/mask_receptor_soft10.mrc).
- J587 var_3D K=3, filter 5 A, mask J536 (receptor+micelle), J553.particles full 1.23M.
- J588 var_3D K=3, filter 5 A, mask J586 (receptor soft10, no micelle), same particles. Running both because micelle may dominate J587 modes.

## Post-processing of J553 (postproc/, pod only)
- Versions: half-avg B60/90/120 lp2.9, DeepEMhancer highRes/tightTarget (needs LD_LIBRARY_PATH fix -> GPU, see deh.sh), LocScale model-free (EMmerNet ref), EMmerNet.
- Pocket: flat elongated non-receptor slab over the EC vestibule at h +5..+11 A, ~25-30 x 10-15 x 5-8 A, centroid (137.6,121.5,185.5) A (8 A off axis toward -x). Real (half-map CC 0.86) but weak: ~0.46 of TM density, locres ~4.4 A (TM core 3.05). No reliable side chains. Not deep in bundle.
- Best for peptide: B60 lp2.9 globally; LocScale MF for shape. DEH fragments the weak density (avoid for interpretation).
- Implication: partial occupancy/mobility. Next: focused classification with a tight mask on this slab (on subtracted particles), pending 3DVA + localref2.
- J587 and J588 both FAILED at 17:15 ("Kill signal sent by unknown user", no heartbeat) at iterations 12/14 of 20 — not killed by me; no outputs. ~8 min/iter for 1.23M with two jobs sharing the pod.
- Rerun only the receptor-only soft mask (more pocket-relevant; avoids micelle-dominated modes and halves GPU load): J594 var_3D K=3, 5 A, mask J586, var_num_particles=500000.
- J594 done (4831 s; 499,988 ptcls used, components at 216 px / 1.348 A). J595 var_3D_disp simple 10 fr (var_N 256). J596 intermediates 10 fr, 5 A (running).
- Component analysis (var3d/scripts/an_comp.py, J594_comp_stats.json): fraction of component power in pocket mask 0.37/0.35/0.34, receptor non-pocket 0.51/0.55/0.52, micelle 0.09/0.08/0.12; per-voxel rms pocket/receptor 0.89/0.84/0.84 -> NOT pocket-concentrated; variance spread evenly over the whole receptor.
- Component power spectrum: ~85% at 8-20 A for all 3 modes (similar for all). Slices (png/J594_comp_slices.png): speckled +/- blobs throughout the mask, no coherent helix-dipole pattern.
- Reaction coords: unimodal Gaussian, skew |<0.04|, excess kurtosis 0.24-0.34, bimodality coeff ~0.30 (<0.555) for all modes; 2D scatter isotropic blob (png/J594_coord_hist.png, J594_coord_2d.png).
- Renders of simple-mode first (blue)/last (red) frames, receptor-masked: png/J595_mode*_{pocket,side}_first_blue_last_red.png, J595_montage.png — interleaved blobs, no rigid shift / ECL swing / pocket density appearing.
- J596 intermediates (10 fr, 5 A, real reconstructions, scaled to common mean in receptor; var3d/scripts/an_int.py, J596_frame_stats.json): frame-to-frame std / upper-TM density: pocket 0.27/0.25/0.25, receptor non-pocket 0.31/0.30/0.30, micelle 0.10 -> pocket NOT more variable than rest of receptor. CC first-vs-last frame: pocket 0.47/0.49/0.54, receptor 0.43/0.41/0.45, micelle 0.80 (adjacent frames 0.99, windows overlap). 8 A sphere at pocket centre / upper-TM density per frame: mode0 1.39->1.63 monotonic; mode1 flat 1.49-1.51; mode2 1.48->1.54.
- Large but spatially uniform end-to-end change (receptor CC ~0.43) with Gaussian coordinates and no nuisance correlation (|r|<0.03 with defocus, scale, exp group, GS split, error) looks like the known 3DVA selection-bias effect (reconstructing particles binned on a noise-fitted component reproduces that component). Need a reproducibility test.
- Reproducibility test: J597 (External, half0 output; job shows 'failed' only because second save errored, output has 300k) and J598 (half1): disjoint random 300k subsets from GS split 0 / split 1 of J553. J599 / J600 var_3D K3 5 A mask J586 on each. If components agree between halves -> real; if not -> noise.

### Local refinement round 2: wide-edge masks, tight priors (local-refine specialist)
- J602 "LR-C": new_local_refine on J592 subtracted particles (G protein+scFv removed), vol J553 (half_map_init), mask J589 (receptor+micelle wide edge), lowpass 9 Å, fulcrum mask_center, priors 5°/3 Å, extents 8°/4 Å, NU on. All other params copied from J593 (LR-D).
- Evaluation script localref2/eval3.py (eval2 plus vestibule metrics: 10 Å sphere at (137.6,121.5,185.5) Å, half-map corr 6–4 and 4–3.5 Å, occupancy proxy = (mean density in sphere − box-corner background)/(mean of top 20% of receptor-interior density), half-map average lowpassed to 4 Å).
- J593 (LR-D) vs J553: pocket 4–3.5 Å lc 0.431 vs 0.503 (worse); rec_int6 4–3.5 0.595 vs 0.630 (worse); vestibule 6–4 Å lc 0.701 vs 0.625 (better), vestibule 4–3.5 0.367 vs 0.427 (worse); pocket corrected FSC0.143 3.03 vs 3.05 (same); edge excess (3.5–3.2) 0.106 vs 0.065 (more edge signal); occupancy proxy 0.239 vs 0.264. Verdict: D does not beat J553.
- J597 left 'failed' (second save error) -> J599 sat queued; made J601 (External, half0 300k, same file), reconnected J599 -> J601.half0. J599 (half0) and J600 (half1) completed (~47 min each).
- Reproducibility (var3d/scripts/repro.py, shared.py): canonical correlations between the J599 and J600 component subspaces in the soft receptor mask are 0.50 / 0.22 / 0.08 (noise expectation ~0.1). So ONE direction is partly reproducible (mainly mode 0 of each, |CC| 0.45); modes 2-3 are noise.
- Where the reproducible direction lives (CC(sa,sb) by height relative to the pocket centre along the receptor axis): -40..-10 A: 0.55-0.66 (TM core and cytoplasmic half); 0..10: 0.18; 10..30 (pocket/ECL level): 0.03 / -0.11. Micelle 0.18. Rigid-body (6 dof of receptor) explains R2 0.25 of it; global density scaling R2 0.00. Read: a partly rigid motion/flex of the lower receptor relative to the G protein-aligned frame. It does NOT reach the pocket.
- Pocket occupancy test: in the shared mode, the pocket 8 A sphere minus ECL ring = -0.18 (J599) / -0.08 (J600) rms units vs null SD 0.10/0.09 -> not significant. The J596 mode-0 pocket-sphere trend (1.42->1.65) is not reproducible across halves = selection bias from binning on a noise-dominated component.
- CONCLUSION: no reproducible pocket heterogeneity (occupancy, pose, ECL) at 5 A by 3DVA; coordinates unimodal. Cluster mode skipped (condition in brief not met). No particle subsets recommended. Shared mode map: var3d/maps/shared_mode_J599_J600.mrc.

## Lead: 3DVA verdict (J594/J595/J596, half-set J599/J600)
- No reproducible pocket heterogeneity; modes speckled, coords unimodal; only reproducible direction = lower-receptor flex vs G protein (not at pocket). J587/J588 killed (likely memory contention running two full-set 3DVA).
- Conclusion with J540/J550: single binding state; weak peptide density = partial occupancy/mobility, not separable. Keep all J553 particles.
- Next: await LR-C/LR-D evaluation; maybe local refine with upper-receptor mask + pocket fulcrum.
- J602 (LR-C) finished (6 iterations, CryoSPARC GSFSC autotight ~2.96 Å; not trusted). eval3 vs J553: pocket corrected FSC0.143 3.43 vs 3.05 (worse); pocket lc 4–3.5 0.367 vs 0.503; rec_int6 4–3.5 0.548 vs 0.630; vestibule lc 6–4 0.626 vs 0.625 (same), 4–3.5 0.249 vs 0.427 (worse); occupancy proxy 0.228 vs 0.264. Worse on every interior metric. Results: localref2/eval3_results_J553_J593_J602.json, fsc_pocket_J553_J593_J602.png, edge_J553_J593_J602.png.
- Renders (same contour, 2.0 SD of receptor-masked fair map, zone 22 Å, side view clipped ±7 Å): localref2/pocket_{J553,J593,J602}_{side,top}.png, pocket_compare_J553_J593_J602.png. All three look alike; C and D have more speckle, and the vestibule shows no new density.
- Decision: keep J553 as the pocket map. Local refinement with wide-edge masks and tight priors does not improve the extracellular pocket. Subtraction (C) makes it worse, probably because the receptor+micelle alone is too small and featureless for alignment. D only gains in the vestibule 6–4 Å band, which is not enough.

## Deliverables assembled (post-processing specialist) — deliverables/
- Copied J553 map/halves/masks/sharpened maps into deliverables/ (headers set: 1.1375 A/px, origin 0, nstart 0; all 256^3). Halves check: CC((A+B)/2, J553 map) 0.978 raw / 0.992 after lp 2.859 A (the map's CryoSPARC band limit) -> correct halves.
- FSC from halves (scripts/deliv/assemble.py), noise substitution with phases randomised beyond 7.28 A (~2x the unmasked FSC=0.8 resolution, 3.69 A): unmasked 3.13 A; global mask_fsc_J553 corrected 2.92 A (raw 2.90); auto mask 2.90 A; pocket mask corrected 2.98 A (raw 2.96; FSC0.5 3.64 A). Randomising at the 0.8 point itself over-corrects the small pocket mask (corrected curve negative past cutoff, spurious 3.62 A) -> used 2x. Pocket FSC is dominated by TM helices; peptide slab locres stays ~4.4 A.
- Mask coverage at slab centroid (137.6,121.5,185.5) A: mask_fsc 0.78 (6 A sphere >0.5: 71%); mask_fsc_auto 0.42 (43%); pocket 1.00 (100%); refine 1.00. Slab density voxels (B60>0.034, 276 vox): 100% inside mask_fsc>0.5, 100% inside pocket mask, 95% inside auto mask. Centroid sits at outer slab surface, so sphere test samples solvent.
- Note: LocScale map was computed with mask_fsc_auto and is zero outside it; slab essentially intact (100% of slab voxels at mask>0.01).
- Figures: deliverables/figures (overview + site, B60 at 0.0565 and 0.034, LocScale at 0.0904). CryoSPARC FSC plot fetched (fsc_J553_cryosparc.png). README.md lists everything.

## Lead: final decision and hand-in
- Final map = J553 (2.92 A global; pocket-mask corrected FSC 2.98 A, receptor-dominated; peptide locres ~4.4 A). Deliverables assembled by post-processing specialist (deliverables/README.md); route.md written.
- No peptide model: density too weak (no side chains, ~4.4 A), no receptor model available to anchor; would be speculative.
- DONE created.
- (resume) DONE was missing after the interruption; deliverables checked intact; plain-text FSC curves added; DONE re-created.
- (resume 2) DONE removed again; added deliverables/final_map_J553/ with conventional names + manifest.json; DONE re-created.
- (resume 3) DONE removed again; added deliverables/J553_cryosparc_original/ with unmodified J553_007 output files (data identical to the earlier copies) + FSC curves; DONE re-created.
