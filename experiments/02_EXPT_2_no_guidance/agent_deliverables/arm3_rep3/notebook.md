# Notebook — X2_C14, MRGPRX2–cortistatin-14–miniGq–scFv16, workspace x2_arm3_rep3 (W16)

## 2026-12-06 Start
- Workspace x2_arm3_rep3 created (W16). Lane x2_arm3.
- Inputs: W1 preprocessing. J5 = Patch CTF on J3 (session 1, 4161 mics), J6 = Patch CTF on J4 (session 2). Pixel 0.91 Å, 200 kV, ~50 e/Å2.
- Particle: ~150 kDa GPCR–miniGq–Gb1g2–scFv16 + micelle; peptide 14 aa cyclic (Cys2–Cys13) in extracellular pocket.
- Plan: curate exposures -> blob pick (subset) -> 2D -> template/again pick on all -> extract (box ~256 @0.91, Fourier-crop for cleanup) -> 2D -> ab initio multi-class -> hetero refine cleanup -> NU refine -> local refine on receptor+peptide -> focused 3D classification on extracellular pocket (states?) -> local CTF / RBMC -> final refine, sharpen, local res, optional model.
- Team assignment: one job expert per job type (see "Team" below).

## Team
- job-expert-01: curate_exposures_v2
- job-expert-02: particle picking (blob_picker_gpu, template_picker_gpu, inspect_picks_v2)
- job-expert-03: extract_micrographs_multi (+ downsample_particles)
- job-expert-04: class_2D_new + select_2D

## Step 1 — Exposure curation (J675)
- curate_exposures_v2 on J5+J6. Cuts: CTF fit ≤5 Å, rel. ice ≤1.05, defocus 0.3–2.5 µm, astig ≤500 Å, total motion ≤50 px.
- Data very clean: CTF fit median 3.2 Å. Accepted 12,126 / 12,298 (172 rejected; session 1 4020/4161 — mostly high motion; session 2 8106/8137).
- Session 1 drifts more (median 14 vs 9.8 px total motion). Keep in mind for exposure groups.
- Note: project dir on pod is /mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2/ (not /project).
- Output for downstream: J675.exposures_accepted
- NOTE: experts are locked to the first job type they create. job-expert-02 is now `exposure_sets` (made J676 split into 2 x 6063 mics).
- job-expert-05: blob_picker_gpu; job-expert-06: inspect_picks_v2; job-expert-07: class_2D_new; job-expert-04: select_2D; job-expert-08: homo_abinit

## Step 2 — Picking & extraction
- J677/J678 blob_picker_gpu on J676.split_0/1, diam 90–150 Å, circle+ellipse. 13.1 M picks (~1080/mic — field fully picked, dense sample). ncc median 0.35; power median 731; high-power tail = ice contaminants.
- J679 inspect_picks_v2, calibration off, ncc≥0.35, power 450–1500 → 6,240,501 picks (~515/mic).
- J680 extract box 256 → Fourier crop 64 (3.64 Å/px), f16: 5,506,537 particles (edge losses 12%).
- Next: 2D classification on all (one GPU) + ab initio decoy classes on subset (other GPU) for hetero-refine cleanup.
- job-expert-09: hetero_refine

## Step 3 — Cleanup
- J681 2D classification (150 classes) on all J680 — running GPU0.
- J682 homo_abinit 4 classes on 300k random subset: class 2 (145k, 48%) = complex (micelle + G protein + scFv knob, clear lobes); class 0 = smooth ellipsoid (empty micelle?), 1 & 3 noisy junk. Images pngabinit/iso_smooth_grid.png.
- Launched hetero_refine round 1 on all 5.5M: class2 x2 + decoys 0,1,3; then iterate.
- J681 2D (150 cls, 20 OEM iters, batch 200, 6 Å max res): 13 clearly good classes (1.07M) + 9 ambiguous protein-like (0.36M). Most others empty micelles / junk. Few true top views. Grid png2d/J681_classes.png.
- J717 select_2D inclusive 22 classes → 1,427,231 particles (J717.particles_selected).
- J718 homo_abinit 3 cls on J717 (400k used, max res 9 Å): cls1 64% = full complex (micelle + G protein + scFv knob); cls0 22% = micelle with small cytoplasmic lobe (receptor-only/partial); cls2 14% junk.
- Hetero cleanup (box 64, 3.64 Å/px, C1): J704 (5.5M; cls1 2.51M clean + cls0 0.92M smeared kept) → J719 (3.42M; 2 good cls 2.30M) → J720 (2.30M; good cls0 1,057,999 + cls1 848,722 = 1,906,721; junk 17%). Good classes at Nyquist 7.6 Å, look identical. Images pnghet/.
- Decision: carry J720 cls0+1 (1.91M) forward; re-extract box 256 → 192 (1.213 Å/px, Nyquist 2.43 Å) for refinement. 2D selection J717 (1.43M) kept as cross-check only.
- J721 extract box 256→192 (1.2133 Å/px), all 1,906,721 kept, alignments carried.
- job-expert-10: nonuniform_refine_new. Consensus NU refine on J721 (ref J720 vol cls0), per-particle defocus + global CTF — running.

## Team (cumulative)
01 curate_exposures_v2 | 02 exposure_sets | 03 extract_micrographs_multi | 04 select_2D | 05 blob_picker_gpu | 06 inspect_picks_v2 | 07 class_2D_new | 08 homo_abinit | 09 hetero_refine | 10 nonuniform_refine_new

## Step 4 — Consensus refinement
- J722 NU refine (1,906,404 ptcls; C1; per-ptcl defocus, global CTF tilt/trefoil): GSFSC 2.97 Å (tight ~2.9), B -154. G protein/scFv best; receptor TM resolved, extracellular end weaker (flexibility; micelle dominates). Membrane normal ≈ box z, extracellular at high z (~z 125–135 vox). Compact density cap over 7TM top (peptide+ECLs likely). PNGs pngnu/.
- Next: masks (receptor; pocket) → local refine of receptor; focused 3D classification of pocket to look for binding states.

## Step 5 — Masks, local refinement, focused classification
- job-expert-11: masks (Python/ChimeraX + import_volumes). Membrane normal actually (0.013,-0.575,0.818) — 35° from z. Micelle density 0.04–0.09 vs protein >0.12 (unsharp, σ1.5 smoothed).
  - J723 receptor mask (7TM+ICL+ECL+peptide cap, no micelle/G protein), centroid vox (97.5,93.3,112.4).
  - J724 pocket mask (extracellular ~34×46 Å around cap), centroid vox (97.7,84.1,124.1).
  - J725 complex-minus-micelle mask. Files masks/out/. PNGs pngmask/.
- job-expert-12: new_local_refine — receptor local refine on J722 with J723, fulcrum at receptor centroid (running).
- job-expert-13: class_3D — focused classification, pocket mask J724, 6 classes, no alignment (running).
- J727 class_3D (6 cls, 6 Å, focus J724, solvent J722 mask, simple init, 3 epochs): classes 16–17% each, mean per-particle class ESS 3.6/6, difference maps = speckle, peptide density in all classes at same place. → No distinct binding states resolved with consensus poses. Plan: repeat after local refinement poses (fewer classes, hard), and try 3DVA.
- J726 local refine (J723 mask, 15°/6 Å, no prior, NU reg): reported 2.72 Å in mask / 2.89 auto-tight, BUT pose changes vs J722 median 14° (piling at search edge, centred on 0) = near-random; FSC in J723 mask at 4 Å drops 0.91→0.72; map CC vs J722 0.67; pocket noisier. → REJECTED (receptor too weak to align alone).
- job-expert-14: var_3D (+var_3D_disp) — 3DVA on J722 with J723 mask, 3 modes, 5 Å (running).
- Launched: (a) NU refine with static mask J725 (no micelle) [expert-10]; (b) constrained local refine with priors σr 4°, σs 2 Å, 8°/4 Å [expert-12].
- J729 NU refine static no-micelle mask J725 (init lp 12 Å): 3.09 Å; worse than J722 in all masks (pocket FSC@3.5 Å 0.46 vs 0.57). REJECTED. Pose change vs J722 median 47%; within J722 last 2 iters ~14% particles moved >90° → unstable-pose subpopulation (junk/low signal).
- Launched hetero_refine on J722 particles at box 128 (1.82 Å/px): J722 vol x2 + decoys J718 cls0 (partial), J718 cls2, J720 cls2.
- J730 constrained local refine (prior 4°/2 Å, 8°/4 Å): poses moved ~prior width (median 5.6°, pile at 9–10°); receptor-mask FSC worse at 4/3.5 Å (0.88/0.55 vs J722 0.91/0.65); pocket not clearer. REJECTED. Conclusion: receptor too small to align alone; J722 consensus is already good in the pocket (uncorrected half-map FSC=0.143 at 2.91 Å inside pocket mask). Strategy now: particle cleanup + motion/CTF refinement on consensus, not local refinement.
- job-expert-15: reference_motion_correction — RBMC on J722 particles/volume launched (to be intersected with cleaned subset later).
- Team add: 11 masks/import_volumes | 12 new_local_refine | 13 class_3D | 14 var_3D | 15 reference_motion_correction
- J728 var_3D (J722 ptcls, J723 mask, 3 modes, 5 Å): eigen fractions 0.35/0.34/0.31 (flat); coords unimodal Gaussian (bimodality coeff 0.28–0.30); components = speckle at 8–20 Å, no rigid motion, peptide cap present at both extremes. → No discrete states. (var_3D_disp refused to expert-14 — lock; frames built manually.)
- Conclusion so far: one dominant binding state; J727 + J728 concur.
- J731 hetero (J722 ptcls, box 128, J722 vol x2 + 3 decoys): good cls0 941,703 + cls1 790,650 = 1,732,353; decoys 174k (9%, poses random vs J722). Good classes identical in protein (map CC 0.94), cls1 bigger/smeared micelle + more pose-inconsistent particles. Still 11–16% of good particles differ >90° from J722.
- Next: pose-consistency filter (External job; Python) — keep J731-good particles whose poses agree across J722/J729/J731; then NU refine and compare with J722 in pocket mask.
- job-expert-16: Python subsets + External jobs. J739.selected = 1,195,725 pose-stable (J731 good ∩ |ΔR vs J722|<5°, Δshift<3 Å). Agreeing peak ~1.8°; 13% flip >90°. Unstable enriched for views along membrane normal (stable frac 0.48 vs 0.75 for side views); no session effect; weak defocus effect. J729 too noisy to use as third vote.
- RBMC running as J738.
- Launched NU refine A: J739 (pose-stable) and B: J731 good (1.73M), J722 settings, to compare at pocket.

## Step 6 — RBMC
- Single RBMC failed: sessions have different total dose (s1 50.74, s2 47.87 e/Å2). Split via External jobs J734/J735 (exposures), J736/J737 (particles).
- J738 RBMC session 1 → J738.particles_0 629,006; J732 RBMC session 2 → J732.particles_0 1,273,452. Box 192 @1.2133 Å/px, ref J722. Hyperparams s1: spatial 6.18e-3, acc 3.96e-4; s2: spatial 5.49e-3, acc 5.49e-3; corr dist 500. Dose weights: early frames carry HR; odd FCC uptick last 2–3 frames (both sessions). Plots pngrbmc/.
- J740 (NU, J739 pose-stable) and J741 (NU, J731 good) queued behind RBMC; now running.
- J740 (pose-stable 1.20M) GSFSC 2.89; J741 (J731 good 1.73M) 2.91; J722 2.92 (auto-tight). Pocket-mask FSC@3.5: J722 0.574, J740 0.530, J741 0.564; @3 Å 0.176/0.143/0.181. Receptor 0.143: 2.99/3.03/2.95. cFAR 0.70/0.72/0.68. J740 depleted top views (top/side density ratio 0.54 vs 0.66–0.69) → slightly worse. Pocket maps CC 0.98–0.99. Peptide extracellular part fades (+6..+12 Å above pocket centre) in all sets.
- DECISION: J741 particle set (hetero-cleaned) is the working set; pose-stability filter dropped.
- J742 External: RBMC particles ∩ J731 good = 1,728,840 (s1 576,115 grp0; s2 1,152,725 grp1); 3,513 lost as RBMC edge rejects.

## Step 7 — Polished refinement & second classification
- NU refine J742 (ref J741, + global CTF tilt/trefoil/Cs/tetrafoil/aniso mag per group) — running [expert-10].
- class_3D round 2 on J741 poses: 4 cls, 4.5 Å, pocket focus, init from J741 vol, hard — running [expert-13].
- J743 NU refine polished J742 (full global CTF): 1,727,781 ptcls, GSFSC 2.71 Å (auto-tight; corrected ~2.8), cFAR 0.65, B -149. Masked half-map FSC 0.143/0.5: no-micelle 2.74/2.99; receptor 2.91/3.24; pocket 2.88/3.28 (pocket FSC@3.5 0.62 vs 0.56 J741). Pocket unchanged at 6 Å → limited by flexibility, not alignment. Cs drifted 2.70→3.18 (still rising), tetrafoil huge → suspect pixel-size/Cs trade-off. Beam tilt grp1 ~0.26 mrad.
- Control launched: NU refine J742 with tilt/trefoil/aniso mag only.

### Step 7b — J745 class3D round 2 (pocket focus, 4 classes, 4.5 Å, on J741)
- Classes 0..3: 444,270 / 438,309 / 429,025 / 420,521; soft (mean max posterior 0.705, ESS 1.89).
- Inter-class CC 0.58–0.68 (random-split expectation 0.978) -> real differences; partial reproducibility vs J727 (Cramér's V 0.19).
- Class 0 strongest outer peptide/ECL density (6–12 Å above pocket centre, +25–40% vs consensus); 1 intermediate; 2,3 weaker; 3 outer core near empty.
- Interpretation: order/occupancy gradient, not a distinct pose. Must test with gold-standard maps vs size-matched random subsets.

### Step 7c — J748 control NU (Cs + tetrafoil NOT fitted; tilt/trefoil/aniso only)
- J748 GSFSC 2.89 Å vs J743 2.75 Å (J743 reruns analysis gave 2.75; log reported 2.71). cFAR 0.71 vs 0.65.
- Pocket mask: identical (FSC0.143 2.88 Å both; FSC@3.5 0.64 vs 0.62); pocket map CC 0.9916.
- Decision: keep J743 as consensus (gain is real in core; pocket unaffected). Fitted Cs ~3.2 treated as effective parameter.

### Step 7d — subsets of polished J743 particles by J745 class (expert-16)
- J755.c0 443,060 | J756.c01 880,247 | J759.c23 847,326 | J760.c3 419,417 | J761.rand_c0 443,060 | J762.rand_c01 880,247 (rng 20261207). J754 dead (ignore).
- Next: fixed-pose reconstructions of all six (J743 poses), compare pocket FSC / outer density at matched N.

### Step 8 — J769 local resolution of J743 (J725 no-micelle mask, FSC 0.5 defaults)
- Median: complex 2.92 Å, receptor 3.10, pocket 3.28 (5–95%: 2.72–5.83).
- Along normal from pocket centroid (pocket mask median): −6..−3 3.07; 0..+3 3.29; +3..+6 3.50; +6..+9 4.04; +9..+12 5.04; +12..+18 ~5.6–5.8 Å.
- => deep pocket interpretable (~3.1–3.5 Å); outer peptide/ECL above +6 Å poorly ordered. PNGs pnglocres/.

### Step 9 — fixed-pose reconstructions of J745-class subsets (J763–J768, homo_reconstruct, J743 poses/split, J743 mask)
| subset | job | N | GSFSC | pocket FSC0.143 | 6–12/0–6 slab ratio | 12–18/0–6 |
|---|---|---|---|---|---|---|
| c0 | J763 | 443k | 3.01 | 3.20 | 0.74 | 0.16 |
| rand_c0 | J767 | 443k | 2.97 | 3.20 | 0.59 | 0.094 |
| c3 | J766 | 419k | 2.99 | 3.23 | 0.51 | 0.080 |
| c01 | J764 | 880k | 2.93 | 3.14 | 0.70 | 0.137 |
| rand_c01 | J768 | 880k | 2.93 | 3.10 | 0.59 | 0.094 |
| c23 | J765 | 847k | 2.92 | 3.12 | 0.50 | 0.072 |
- Random-subset noise in slab means ~1e-4; c0 vs rand_c0 differences 20–40x noise. Outer density enrichment is REAL; no resolution gain at matched N.
- Visual (pnghrsub/png/pocket_c0_randc0_c3.png): +9 Å slice in c0 shows more connected density; c3 weakest.
- Decision: describe as two occupancy/order sub-states of the outer peptide/ECL region (not distinct poses). Refine c01 ("outer-ordered", 880k) and c23 ("outer-disordered", 847k) with NU refinement as state maps; J743 remains the consensus/main map for the deep pocket.

### Step 10 — post-processing of J743 (expert-19; files post/J743/, PNGs pngpost/)
- DeepEMhancer tightTarget + highRes (half maps; GPU needs wrapper scripts/deh_gpu.sh for CUDA libs), LocScale 2.4.1 EMmerNet-reference mode (pseudo-model route fails: servalcat error).
- Pocket/TM-core density ratio: sharp 0.42, unsharp 0.56, deep_tight 0.55, highRes 0.48, LocScale 0.61. Density fades to noise ~+10 Å above centroid in all.
- Hallucination test: DeepEMhancer per-half CC in pocket 0.926 vs raw 0.955 -> no gross hallucination.
- My view of montage_pk.png: deep_tight most readable; sharp (B −149) over-sharpened/noisy at pocket. Decision: deliver CryoSPARC map_sharp as the official sharpening, plus deep_tight/LocScale as visualisation aids, flagged as such; consider a milder B (~−80) sharpened map for the pocket.

### Step 11 — NU refinements of the subsets (J773 c01 880k, J774 c23 847k; ref J743, no CTF refinement, keep split)
- GSFSC: J773 2.79 Å, J774 2.81 Å (J743 2.75). Pocket mask FSC0.143: 3.07 / 3.03 (J743 2.88). No resolution gain.
- Pocket CC c01 vs c23 0.828 (receptor-wide 0.929). Slab ratio 6–12/0–6: c01 0.71, c23 0.48, J743 0.58. c01 weaker at 0–6 Å, stronger 6–18 Å.
- Difference map c01−c23 (LP4, nu6/diff_c01_minus_c23_LP4.mrc): extremes +6.6/−9.4 sd, all inside pocket mask; alternating lobes, no single extra blob.
- My assessment: differences confined to the focused-classification mask region with alternating sign — consistent with a peptide shift/rearrangement along the normal, BUT also with selection bias from mask-focused classification (noise fitting). Supporting reality: inter-class CC far below random-split, partial agreement with independent J727 (V=0.19), fixed-pose slab differences 20–40x random-subset noise. Decision: report J743 as the main ligand map (best FSC, all particles) and J773/J774 as TENTATIVE sub-states (outer-peptide ordered "state A" vs inner-shifted/outer-disordered "state B"), with this caveat stated.

### Step 12 — deliverables assembly (scripts/assemble.py)
- deliverables/map1_consensus_J743, map2_stateA_outerOrdered_J773, map3_stateB_outerWeak_J774: map, half maps, map_sharp, mask_refine, mask_fsc, mask_fsc_auto, my FSC masks, FSC csv+png, CryoSPARC FSC png.
- My FSC check (0.143/0.5 Å): J743 cs_auto 2.72/2.99, pocket 2.89/3.32; J773 auto 2.81, pocket 3.07; J774 auto 2.83, pocket 3.06. Auto B: −148.7 / −145.1 / −144.7.
- Launched: expert-19 B−80 sharpening + DeepEMhancer of J773/J774; expert-20 peptide model building (Phenix, bounded).

### Step 13 — milder sharpening + state check
- expert-19: B=−80 maps (scripts/sharpB.py; F·exp(−B k²/4)·cosine LP at GSFSC, w=6 shells) post/J7xx/J7xx_sharpB80.mrc; DeepEMhancer tight for J773/J774. B80 reads better than map_sharp (B≈−145..−149) at pocket. pngpost2/png2/.
- Half-map cross check (scripts/halfcross.py, LP 4 Å, pocket mask): within-map A–B CC J773 0.981, J774 0.978; cross-state A–B 0.815/0.813. => J773 vs J774 pocket difference is far above half-map noise (caveat: focused-classification selection bias cannot be excluded by this test).

### Step 14 — peptide model (expert-20; model/final/, pngmodel/)
- Isolated component in pocket traced as 13-res cyclic loop; CST14 1–13 threaded (register not discriminated: CC 0.614–0.642), RSR vs B80 weight 1.0, SS bond restrained.
- CC_mask 0.58; peptide MolProbity poor (score 3.36); half-map test peptide FSC0.5 6.47 (A) / 6.66 Å (B): no overfitting, but only placement supported.
- Decision: deliver as low-confidence placement model (deliverables/model/README_model.md). No further map improvement routes left that are likely to help (local refine failed; classification exhausted).

### Step 15 — hand-in
- deliverables/ complete: README.md, route.md, 3 maps (J743 main; J773/J774 tentative states) with half maps, masks, FSC; model/. DONE written.
