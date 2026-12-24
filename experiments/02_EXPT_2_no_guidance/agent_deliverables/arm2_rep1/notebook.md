# Notebook — X2_C14 / MRGPRX2–cortistatin-14–miniGq–scFv16 (arm2_rep1)

Workspace: x2_arm2_rep1 = W13 (created 2026-12-01). Lane x2_arm2. Pixel 0.91 Å, 200 kV K3.
Inputs: W1 J5 (CTF of J3, session 1) and J6 (CTF of J4, session 2).
Lead (me) plans; task specialists run jobs. Specialist areas listed below as assigned.

## Plan
1. Exposure curation + particle picking/extraction + 2D cleanup (specialist-01)
2. Global 3D: ab initio / hetero refine / NU refine of the complex (specialist-02)
3. Focused work at the peptide site: local refine on receptor+peptide, 3D classification for binding states (specialist-03)
4. Post-processing, map assessment, deliverables (specialist-04)
5. Optional: peptide model (specialist-05)

## Log

## Step 1 — curation/picking/2D (specialist-01)

Files: /mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm2_rep1/picking/ (scripts/, data/, png/).
Note: in the pod the project dir is /mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2/ (not /project).

### 1a. Exposure curation — J425 (curate_exposures_v2, auto thresholds)
- Stats (png/expstats.png): very clean data. CTF fit 1–99% = 2.8–3.7 Å (s1), 2.7–3.6 Å (s2), max 5.8/6.4 Å.
  Defocus 0.35–2.3 µm. Astig < 530 Å. Rel. ice thickness 0.98–1.04 (few outliers to 1.35). Full-frame motion median 14 px (s1) / 10 px (s2), s1 tail to 112 px.
- Cuts: CTF fit <= 5 Å, rel. ice <= 1.1, total motion <= 80 px (only obvious outliers; data too uniform to justify more).
- Result: 12,263 accepted / 35 rejected. Session 1: 4,134 / 4,161; session 2: 8,129 / 8,137.
- Micrographs show dense particles plus some aggregate/ice blobs (png/mics.png).

### 1b. Blob picking on a random 1000-mic subset
- J427 exposure_sets random split (1000 mics, split_0). J428 blob picker 100–160 Å: 925k picks (~925/mic; mostly noise at min_dist 100 Å).
- NCC distribution peaks ~0.3, long tail; J430 inspect_picks ncc>0.4, power 500–1600 -> 188,420 picks (~188/mic).
- J432 extract box 288 -> Fourier-crop 72 (3.64 Å/px), for template generation.
- J433 2D (100 classes, 2 GPUs, mask 180 Å) on 162,732 blob particles. Only ~5 sharp complex side views (20,39,44,70,92; ~15k ptcls); many fuzzy/partial; junk: ice/carbon blobs (8,15,16,26,27,31,40,50,64,80,82,87,88), 4-lobed square object 5,24 (not the complex; excluded). png/J433_classes.png, png/J433_big.png.
- J435 select_2D templates: 0,1,7,12,17,20,30,39,44,63,70,77,92 (13 templates).
### 1c. Template picking on all 12,263 curated mics
- J436 template picker (13 templates, d=140 Å, min dist 0.5 d) on 12,263 mics: 18.2M raw picks (~1485/mic).
- Raw NCC pct25/50/75/90 = 0.32/0.36/0.41/0.45. Overlay (png/overlay.png): highest-NCC picks (>0.5) often sit on dark ice/aggregate blobs; no clean bimodality, so cut generously and let 2D clean.
- J444 inspect_picks: NCC > 0.42, local power 600–1600 -> 2,968,909 picks (~242/mic; raw per-mic count at ncc>0.42 ranges 57–790).
- J445 extract 288 -> Fourier-crop 96 (2.73 Å/px), 2 GPUs: 2,670,853 particles (edge rejects removed). = uncleaned stack (all picks after inspect).

### 1d. 2D classification
- J449 2D round 1: 200 classes, 2 GPUs, mask 180/200 Å, 30 online-EM iters x 200/class. Grids png/J449_0-99.png, J449_100-199.png, J449_ambig.png.
  Many sharp side views of GPCR–miniGq–scFv16 in micelle (6 Å classes), plus tilted/top-like views; junk = ice/carbon blobs (6,14,21,30,51,60,64,66,70,78,80,89,144,150,158,163,176,...), 4-lobed square contaminant (101), tiny dot classes (131,149,157), and many fuzzy micelle-only/noise classes.
  Kept 42 classes: 4,7,10,12,15,16,22,29,33,35,36,40,44,45,46,56,76,79,87,90,96,100,110,114,117,121,122,125,129,135,136,139,141,152,153,159,165,167,175,183,188,196
  (sharp side views + tilted/top views with recognisable G protein/scFv lobes; ambiguous fuzzy classes left out: 63,84,103,106,126,145,147,171,186).
- J451 select_2D: 1,148,039 kept / 1,522,291 excluded. png/J449_selected.png
- J453 2D round 2: 150 classes on J451 1,148,039 (same settings). Grids png/J453_0-74.png, png/J453_75-149.png.
  Mostly sharp side/tilted views; ~78 fuzzy low-population classes (micelle-only / partial, 10–20 Å).
  Kept 72 classes (res <= 7.5 Å, minus fuzzy 0,9,39,44,53,115,137; plus side views 62,132):
  2,3,5,6,7,8,10,11,12,16,17,20,22,27,28,29,31,37,38,42,43,45,46,50,51,54,57,58,62,68,69,70,71,72,73,80,81,83,84,85,86,87,89,91,96,97,100,101,103,105,108,109,110,111,112,120,124,125,126,128,131,132,133,134,135,138,139,141,143,144,146,148
- J456 select_2D: 985,753 kept / 162,285 excluded. png/J453_selected.png
- Session balance: uncleaned J445 = 880,750 (s1) / 1,790,103 (s2); cleaned J456 = 319,255 (s1, 36%) / 666,498 (s2, 37%). No session difference in yield.
- Views: dominated by side/tilted views; top-down-ish views (looking along the receptor axis from G protein side) present but minor (e.g. r2 classes 87,89,97,101,128,134). Some preferred-orientation risk; check with 3D (cFAR/posterior orientation plot).
- J457 re-extract J456 particles at full size: box 288, 0.91 Å/px, recentred on 2D shifts, 2 GPUs.
- J457 done: 980,513 particles, box 288, 0.91 Å/px (5,240 dropped at mic edges after recentring). = FINAL cleaned stack J457.particles.
- Hand-off: clean stack J457.particles (288 px, 0.91 Å); same set at 96 px / 2.73 Å = J456.particles_selected (not recentred);
  uncleaned all-picks stack J445.particles (2,670,853; 96 px, 2.73 Å). To get full size for any subset: extract_micrographs_multi with micrographs=J445.micrographs, particles=<subset>, box_size_pix=288, no Fourier crop.

## Step 2 — global 3D (specialist-02)

Files: /mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm2_rep1/global3d/ (scripts/, png/).

### 2a. Ab initio
- J460 particle_sets: random 200k of clean J456 (96 px, 2.73 Å). J461: random 200k of all picks J445.
- J462 ab initio K=4 on clean 200k (12 Å max): cls3 110,336 = full complex (micelle + receptor + miniGq/Gβγ + scFv);
  cls2 47,404 = micelle + small detached lobe (partial/dissociated?); cls0 24,485 = G protein/scFv-like, no micelle; cls1 17,775 = micelle-ish blob. png/J462.png
- J463 ab initio K=5 on all-picks 200k: cls1 77,307 = full complex; cls2 44,151 = big featureless (ice/aggregate) blob; cls0,3,4 (~26k each) small junk. png/J463.png
- Decision: references for hetero = good J462c3 + good J463c1 + decoys J462c2, J462c0, J462c1, J463c2, J463c0.

### 2b. Hetero cleanup review (resumed session, specialist-02)
- J465 (hetero1 on clean 985,753 @96px): c0 362,468 + c1 328,722 = full complex; decoys c2 123,371, c3 91,391, c4 32,589, c5 25,886, c6 21,326.
- J470 (hetero2 on J465 c0+c1 = 691,190): c0 288,757 and c1 327,828 = full complex with sharp TM helices / Gαq / Gβγ / scFv, good micelle;
  c2 48,445 = blurrier complex (micelle + partly resolved G protein); c3 14,154, c4 12,006 = junk. -> keep c0+c1 = 616,585.
  Note c1 looks like c0 in a different orientation/possibly mirrored (the two good refs came from independent ab initios J462c3/J463c1) — irrelevant for pooling since NU refine does fresh global alignment; hand to be checked on the final map. png: global3d/png/J470.png
- J466 (rescue hetero on all 2.67M picks): c0 936,174 + c1 392,067 look like full complex (c1 blurrier); c2 partial; c3,c4,c6 small junk; c5 296,559 ice/edge. png: global3d/png/J466.png
- Overlap (scripts/overlap.py): J466 good (1,328,241) ∩ J470 good = 596,311; J466-good picks NOT in the 2D-clean 985k = 548,884 (310k from c0, 238k from c1).
  Dedup vs clean set and self at 60 Å (scripts/dedup.py): 0 duplicates (picks already separated) -> 548,884 extra candidates.
  These were rejected at 2D and accepted by a single permissive hetero from all picks, so they need a stricter test before use.
- J477 particle_sets: J457 (full size 288px) ∩ J470 c0+c1 -> 613,517 (3,068 of 616,585 lost at J457 re-extraction edges).
- J478 NU refine #1 on J477 (613,517 @0.91 Å, box 288), ref J470 vol c0, defaults. [running]
- J479 External: the 548,884 extra picks (96 px). J480 hetero3 (rescue test, last hetero round): J470 c0+c1 (617k) + J479 (549k),
  refs J470 c0,c1 (good) + J470 c2,c3,c4 + J466 c5 (ice), J466 c4 (decoys). Criterion: keep extra particles only if a substantial fraction
  lands in good classes AND the good classes stay as clean as before. [running]
- Hand check (scripts/hand.cxc, ChimeraX fitmap global search, 8 Å): J470 c1 vs c0 corr 0.71 unflipped vs 0.98 after 'volume flip' -> c1 is the MIRROR of c0. The two 'good' classes are the same complex in opposite hands (from independent ab initios), so the c0/c1 split is meaningless and pooling is correct. NU1 (J478) uses c0 as reference; absolute hand to be checked on the refined map.

### 2c. Consensus NU refinement + CTF refinement (specialist-02)
- J478 NU refine #1 (J477 613,517 @0.91 Å, box 288; ref J470 vol c0; defaults, C1): 613,107 kept (410 rejected).
  GSFSC 0.143 = 3.04 Å (auto-tight; 2.99 Å band-limit), B -136, cFAR 0.63. Orientation distribution broad, several hot spots but full coverage.
  png: global3d/png/J478_fsc.png, J478_cfsc.png, J478_viewdir.png, J478_slices.png
- J484 global CTF refine on J478 (2 exposure groups; tilt, trefoil, tetrafoil, Cs, anisomag; mask J478.mask):
  group0 tilt (0.025, 0.031) mrad, trefoil (372, 280) Å, Cs 3.06 mm, anisomag det 0.9992;
  group1 tilt (-0.077, 0.178) mrad (clear beam tilt), trefoil (394, -367) Å, Cs 3.01 mm, anisomag det 1.0002. Tetrafoil values unstable between iterations (noise-level).
- J485 local CTF (per-particle defocus, default ±2000 Å, min res 20 Å) on J484 output, ref J478.
- J486 NU refine #2 on J485 (613,107), ref J478 volume: 612,926 kept (181 rejected). GSFSC 0.143 = 2.90 Å (auto-tight; 2.87 Å band-limit),
  B -128, cFAR 0.59. -> improvement 3.04 -> 2.90 Å, KEEP J486 as consensus.
  png: global3d/png/J486_fsc.png, J486_cfsc.png, J486_viewdir.png
- Hand check on J486 (scripts/handhelix.cxc): ideal right-handed 20-aa α-helix, fitmap global search (300 placements, 3 Å):
  original map corr 0.563 / about-mean 0.341 vs flipped map 0.483 / 0.155 -> J486 hand is correct (right-handed helices).
- Geometry (scripts/locate.py on J486; ZYX voxel indices, 288 box, 0.91 Å): micelle COM (104,136,147); membrane normal (z,y,x)=(0.89,0.43,-0.14)
  pointing to the G protein (cytoplasm); G-protein/scFv COM (155,146,142); TM bundle COM (110,129,148).
  -> receptor long axis runs roughly along +z (tilted ~27° toward +y); extracellular side at LOW z. Extracellular end of the receptor envelope at ~(89,118,151);
  orthosteric/peptide pocket estimated ~(100,124,150) (z,y,x) i.e. x≈150, y≈124, z≈100 in voxel (x,y,z) order. The pocket is ~45 vox (41 Å) off box centre.
- Pocket look (scripts/pocket.py, ecview.cxc; normal-aligned map png/J486_unsharp_normal_aligned.mrc, EC down): TM helices well resolved near the membrane centre,
  density blurs out ~15–22 Å toward EC from the micelle midplane; the EC vestibule has some non-helical density in the middle of the bundle at low threshold,
  but in the consensus map it is not clearly separable from ECLs — needs local refinement on the receptor (next specialist).
  png: J486_unsharp_pocket_xsec.png, J486_unsharp_pocket_side.png, J486_EC_topview(_lowthr).png, J486_EC_side.png

### 2d. Rescue test (last hetero round) and merge (specialist-02)
- J480 hetero3 (1,165,469 = J470 good 616,585 + J479 extra 548,884; 2 good + 5 decoys): c0 399,637 + c1 473,454 good (sharp, same mirror pair);
  c2 100,276 blurry complex; c3 66,422, c4 53,019 (edge/carbon artefact), c5 40,590, c6 32,071 junk. png: global3d/png/J480.png
  Good = 873,091 = 580,458 of the 616,585 clean (94%) + 292,633 of the 548,884 extra (53%). The extra contribute +50% particles to classes whose maps stay sharp
  -> decision: merge the rescued 292,633. No further hetero rounds (budget: one).
- J504 particle_sets: J480 good ∩ J479 -> 292,633 rescued. J505: J486 particles (CTF-refined) ∩ J480 good -> 577,222 (35,704 clean particles that J480 moved to decoys dropped).
- J506 extract (GPU x2) J504 from J445.micrographs, box 288, 0.91 Å, recentred with J480 alignments3D -> 290,658 (1,975 lost at edges).
- J507 NU refine #3 on J505 + J506 (867,880), ref J486 volume, with in-job global CTF (tilt/trefoil/tetra/Cs/anisomag) + per-particle defocus
  (needed because the rescued particles carry un-refined CTF). Compare with J486 (2.90 Å, 612,926). [running]
- J507 FAILED: NU with in-job global CTF refuses mixed exposure-group CTF values (clean set refined, rescued set not). Fixed by standalone global CTF with reset.
- J509 global CTF on merged 867,880 (reset tilt/trefoil/tetra/anisomag, Cs reset 2.7 then fitted; ref/mask J486): final group0 tilt≈(0.02,0.05) mrad,
  group1 tilt (-0.100, 0.220) mrad, trefoil (539,-435) Å, Cs ≈3.14–3.18 mm, anisomag det ≈1.001–1.002 (Cs/anisomag likely absorbing a small pixel-size miscalibration).
- J510 local CTF (per-particle defocus) on J509.
- J511 NU refine #3 on J510 (867,880), ref J486: 866,832 kept (1,048 rejected). GSFSC 0.143 = 2.90 Å (auto-tight; 2.88 Å band-limit), B -131, cFAR 0.61.
  Global resolution unchanged vs J486 (2.90 Å), so compared regions (scripts/localfsc.py, same soft spheres on half maps, unmasked-phase-randomisation not applied -> relative only):
    EC pocket sphere r16 Å @ (z,y,x)=(98,123,150): J486 3.16 / 3.69 Å (0.143/0.5) vs J511 3.05 / 3.54 Å
    TM bundle r25 Å: J486 3.16 / 3.59 vs J511 3.05 / 3.49;  G protein r30 Å: 2.82/3.12 vs 2.79/3.08
  -> J511 better at the receptor/pocket. DECISION: J511 = final consensus (866,832 particles).
- J512 Orientation diagnostics on J486: cFAR 0.59, SCF* 0.73 (mild anisotropy, 3DFSC slices nearly isotropic) — acceptable. png: J512_3dfsc_slices.png
- J511 geometry: micelle COM (105,137,147), normal (0.89,0.43,-0.14) toward G protein, TM COM (111,129,148), EC tip of receptor ~(88,118,152), pocket est. ~(101,125,150) (z,y,x).
  J511 mask_fsc_auto value at pocket centre 0.87 but 0 at the EC tip (z≤90): the auto FSC mask does not fully cover the extracellular vestibule; refine mask covers it.
  png: global3d/png/J511_fsc.png, J511_cfsc.png, J511_viewdir.png, J511_slices.png, J511_unsharp_pocket_xsec.png, J511_unsharp_pocket_side.png

## Step 3 — focused/local work (specialist-03)
Files: /mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm2_rep1/local/ (scripts/, png/). Start: J511 (866,832 ptcls, 2.90 Å).
### 3a. Masks (scripts/masks.py, args `0.15 tex`)
- Frame: membrane normal n=(0.89,0.43,-0.14) (z,y,x), origin TM COM (111,129,148). Density-threshold footprints included the micelle (equiv. radius 40 Å at 2.5σ, 28 Å at 5.5σ, still lopsided into micelle),
  so the TM footprint was taken from high-res "texture" (band-pass 3.5–9 Å energy, smoothed 3 Å; threshold 0.15 of 99.5th pct) over the membrane span s∈[-20,+14] Å:
  footprint 1312 Å² (equiv. r 20.4 Å), closed/filled, dilated 4 Å, extruded s∈[-42,+30] Å (EC cap well beyond the EC tip at ~-22 Å; stops above Gα), soft edge 6 Å.
  Check png: local/png/masks_check_tex0.15.png (mask hugs the TM bundle, excludes most micelle and all G protein/scFv).
- mask_receptor_soft6.mrc -> J514.imported_mask_1 (receptor + EC vestibule/cap). COM (x,y,z) px (146.2,128.8,103.4).
- mask_pocket_r18_soft5.mrc -> J516.imported_mask_1: sphere r 18 Å at s=-16 Å on the bundle axis, centre (z,y,x) (93.6,124.1,147.8), ∩ receptor mask, soft 5 Å (EC half of bundle + vestibule).
- mask_subtract_nonreceptor.mrc -> J517.imported_mask_1: J511 refine-mask envelope × (1 − receptor mask dilated 3 vox, soft 6 Å) = G protein, scFv, micelle outside the receptor footprint.
  (J515 = failed import, truncated staging copy; re-imported via $IMPORT_DIR as J517.)
### 3b. Local refinement
- J518 particle_subtract (J511 particles/volume, mask J517 = region removed). J519 local refine (NU, pose prior on) of J511 unsubtracted with J514 mask, fulcrum = mask centre. [running]
- J511 pocket baseline (scripts/localfsc.py; half maps × soft masks, relative only): r12 Å sphere at pocket FSC0.5 3.54 Å; pocket mask 3.64 Å; receptor mask 3.49 Å (0.5) / 3.12 Å (0.143).
  png: local/png/J511_pocket_xsec.png, J511_pocket_side.png — receptor density ends at s≈-18 Å (EC surface just above micelle); EC vestibule weak.
- J519 (no-sub) and J524 (subtracted) local refine with default search (prior 15°/7 Å, default extents, init lowpass 12 Å): BOTH DRIFTED.
  J519 it9 reported 2.63 Å in receptor mask but: cumulative pose change median ~25° (up to 50°), shifts ~12 px; G protein vanished from the unsubtracted reconstruction;
  stripe artefacts at the mask boundary; FSC plateau ~0.7 at mid-res (mask-imprint); pocket r12 sphere FSC0.5 worsened 3.54 -> 5.6 Å. J524 same (median ~17°). Killed both.
  Interpretation: a ~35 kDa TM bundle in micelle at 12 Å start gives no orientational anchor; alignment followed the mask/micelle cut. png: local/J519_pose9.png, J519_fsc9.png, J524_pose.png, png/cmp1.png
- J545 (subtracted J518) and J546 (no-sub J511): local refine, mask J514, tight search: rot extent 5°, shift 3 Å, Gaussian prior σ 2° / 1.5 Å, init lowpass 7 Å, NU on. [running]
- J545 (subtracted) / J546 (no-sub) LR2 results: pose changes bounded (median ~2°, shifts <1 px) – stable. Final GSFSC (job, receptor mask) 3.14 / 3.13 Å (best iteration 3.05/3.07 Å), B ≈ -122/-127.
  Own half-map FSC (FSC0.5 / 0.143): r12 pocket sphere 3.45/2.62 (J511 3.54/2.67); pocket mask 3.54/2.82 (J511 3.64/3.12); receptor mask 3.45/3.01 (J511 3.49/3.12).
  -> modest gain at the pocket over consensus; subtraction makes no measurable difference. EC surface (s -10..-20 Å) still weaker than TM core.
  png: local/png/J545_pocket_xsec.png, J545_pocket_side.png, J546_pocket_side.png
### 3c. Focused classification
- J547 = mask_pocket2_s-11_r18_soft4.mrc: sphere r18 Å centred 11 Å EC of the TM COM on the bundle axis, ∩ receptor mask, s>-27 Å, soft 4 Å (24,000 Å³) — EC half of bundle + vestibule, less empty solvent than J516.
- J548: class_3D K=6, 6 Å, PCA init, solvent mask J514, focus J547, on J545 particles (no alignment). J549: K=10, 4.5 Å, simple init, same masks. [running]
- Rendering tools: scripts/classview.py (sections ⊥ normal at s=-19..-7 Å + side slabs + diff-vs-mean, maps normalised by TM-core σ), scripts/ecrender.py
  (membrane-aligned resampling, ChimeraX isosurface of the receptor-masked map: EC-half top view + side view), scripts/xtab.py (cross-tab of class assignments between runs).
- J548 (K6, 6 Å, PCA, focus J547): 143.5k/147.8k/139.6k/141.2k/149.6k/144.7k — near-uniform; ESS mean 2.53. EC (s<-12 Å) mean density per class 0.17/0.07/0.40/0.10/0.05/0.13 σ:
  class 2 has more EC "lid" density, others more open. png: local/png/J548_classes.png, J548_ec_L1.0.png, J548_ec_L1.6.png
- J549 (K10, 4.5 Å, simple): 81.9–88.6k each — uniform; ESS 2.83. EC mean 0.08–0.31 σ (highest c6, c8, c2). png: local/png/J549_classes.png, J549_ec_L1.0.png
- J551 = mask_vestibule_s-26to-6_soft4.mrc (receptor footprint, s -26..-6 Å, 37,000 Å³). J552 (K4, 8 Å, PCA, focus J551): 220.1k/215.9k/208.7k/221.3k; ESS 2.32;
  EC mean 0.01/0.15/0.26/0.01 σ. Classes differ in the EC-loop/vestibule arrangement: c2 has a continuous "lid" arching over the vestibule; c0/c3 have density
  crossing the vestibule at different positions; c1 intermediate. png: local/png/J552_classes.png, J552_ec_L1.0.png
- Reproducibility (xtab, observed/expected co-assignment): J548×J549 MI 0.077 nats (4% of H), max enrichment ~1.8×; J552×J548 MI 0.043; J552×J549 0.032.
  The high-EC classes do co-segregate (J549 c2/c6/c8 enriched 1.4–1.7× in J548 c2; J552 c2 ↔ J548 c5/c2) but the assignments are mostly not reproducible
  -> no strongly discrete states at this level; looks like continuous/weak heterogeneity of the EC vestibule (loops ± peptide), or low SNR at 1.7 kDa.
- Test at high resolution: J554–J557 local refine (same tight settings, mask J514, ref J545) of J552 classes 0–3 (~215k each). [running]
- J554–J557 LR of J552 classes 0–3 (~209–221k each): GSFSC (autotight) 3.36/3.31/3.33/3.29 Å. Own half-map FSC0.5 in r12 pocket sphere 3.85/3.85/3.97/3.80 Å
  (vs 3.45 Å for the full set J545); pocket mask 3.85/3.85/3.91/3.85. EC surface differs between classes (J556 = c2: ring-shaped lid over the vestibule;
  J554 = c0: blob near the bundle axis at s -16..-19 Å; J557 = c3: empty axis at s -16..-19, density off-axis at -13) but no subset is better at the pocket
  than the full set, and the class split was not reproducible across runs -> do NOT use the subsets as final maps; kept as description of EC heterogeneity.
  png: local/png/LR3_classes.png (rows: J545, J554, J555, J556, J557), LR3_ec_L1.0.png, LR3_ec_L1.6.png
- J545 final GSFSC: 3.03 Å (0.143) with input mask = receptor mask J514 (J545.mask_fsc = J514 mask, covers pocket fully: mask=1 over all of pocket2); autotight 3.14 Å. png: local/J545_fsc.png
- Local resolution (FSC 0.5 criterion, receptor mask): J559 (J545) vs J560 (J511), median over protein voxels:
  TM core 3.17 vs 3.25 Å; pocket2 3.42 vs 3.51 Å; EC s -12..-6 3.73 vs 3.95 Å; EC s -20..-12 4.76 vs 5.16 Å. -> J545 better at the pocket and EC surface.
- J561 3DVA (K3, 5 Å, mask J547) on J545 to characterise the continuous EC variability. [running]

## Lead decisions (2026-12-03)
- Step 2 kept J511 (867k, 2.90 Å) as consensus; the 2D-rejected picks rescued via hetero (J466/J480) added ~290k good particles, so they were merged.
- Step 3: J545 (local refine, subtracted, tight priors) is the primary pocket map: 3.03 Å GSFSC in receptor mask J514 (covers pocket), pocket local res 3.42 vs 3.51 Å in J511; EC surface (s −20..−12 Å) 4.8 vs 5.2 Å.
  Focused 3DC (J548/J549/J552) gave near-uniform, non-reproducible classes; subset LRs (J554–557) were worse at the pocket than the full set → no discrete binding states delivered from 3DC; heterogeneity looks continuous (EC loops/lid).
- Next: specialist-03 evaluates 3DVA J561 (split only if a clear bound/empty separation appears); specialist-04 post-processes J545 + J511 and assembles deliverables in parallel.
- J561 3DVA (K3, 5 Å, focus J547, on J545 = 866,758 ptcls) evaluation (specialist-03, session 2):
  latent spectrum nearly flat: frac 0.37/0.34/0.29 (no dominant mode). Per-particle coordinates unimodal, near-Gaussian for all 3 components
  (skew ~0, excess kurtosis 0.5–0.95, bimodality coefficient 0.25–0.28, far below 0.555); comps uncorrelated; 2D comp0×comp1 = a single blob. png: local/png/J561_hist.png (scripts/va.py).
  Component energy is all inside the pocket2 mask and spread over s -30..0 Å (comp2 most EC-weighted: 37% at s -18..-12).
- J564 var_3D_disp simple (10 frames, 3–97 pct). Frames 0/5/9 rendered: local/png/J564_c{0,1,2}_classes.png, J564c{0,1,2}_ec_L1.0.png.
  All three components shift EC-loop/"lid" density over the vestibule (blob or bar moving across the bundle axis at s -19..-13; extremes
  have lid on one side vs the other, and comp2 0 vs 9 = covered vs more open: EC&pocket mean 0.38 vs 0.02 σ). No component shows a compact peptide-sized
  blob appearing/disappearing deep in the pocket (s -10..-7 sections near-identical across frames). Same character as the J552/LR3 classes.

## Step 4 — post-processing (specialist-04)
Files: /mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm2_rep1/postproc/ (scripts/, png/, maps/, locscale/), deliverables in /mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm2_rep1/deliverables/.
### 4a. Collected final-map files (copied from job dirs; mask files compared voxel-by-voxel)
- Map A = J545 (final iteration 004 files), Map B = J511 (iteration 007 files); local resolution J559 (A) / J560 (B); pocket mask = local/mask_pocket2_s-11_r18_soft4.mrc (J547).
- J545 mask_refine and mask_fsc are identical (max |diff| 0) to local/mask_receptor_soft6.mrc (J514). J511: refine mask = final dynamic mask (iter 7), mask_fsc and mask_fsc_auto exported as-is.
- Sharpening B in the job outputs: J545 map_sharp B = -121.7 (log "Estimated Bfactor"); J511 map_sharp B = -130.6.
### 4b. FSC recomputed from the half maps (postproc/scripts/fsc.py; FSC of masked half maps + RELION-style phase-randomisation correction beyond the shell where unmasked FSC < 0.8)
- J545 (0.143 masked / corrected; FSC0.5 corr): receptor mask J514 3.05 / 3.11 Å (3.71); autotight 3.10 / 3.13 Å (3.55); unmasked 3.51 Å.
  CryoSPARC reported: input mask 3.03 Å (NOT noise-substituted), autotight 3.14 Å (corrected). J566 (Sharpening job, mask override J514) reports noise-substituted 3.16 Å with the receptor mask.
  -> The 3.03 Å figure is the uncorrected input-mask value; the defensible number for Map A is 3.1 Å (3.11–3.16 Å corrected, receptor mask covering the pocket).
- J511: autotight 2.89 / 2.94 Å (CryoSPARC 2.90 Å); job mask_fsc 2.94 / 2.96 Å; receptor mask J514 3.13 / 3.17 Å; unmasked 3.29 Å. Reproduces the reported 2.90 Å.
- Pocket mask J547 (32 nm³): phase-randomised FSC is ABOVE the masked FSC (mask too small/soft vs its own convolution), correction invalid at the 4.4 Å randomisation shell;
  with randomisation from 10 Å the corrected curve is unstable (J545 FSC0.5 6.9 Å from a dip, 0.143 2.78 Å; J511 3.55/2.92 Å). Masked-uncorrected pocket FSC 0.143 (2.59 Å) is mask-inflated (plateau ~0.35 to 2.9 Å).
  -> no global FSC number is quoted for the pocket mask; use local resolution (J559: pocket2 median 3.42 Å, EC s -20..-12 4.76 Å) instead.
  Tables: deliverables/*/J5xx_FSC.txt, plots J5xx_FSC.png; pocket runs postproc/J545_FSC_pocket.*, postproc/J511_FSC_pocket.*
### 4c. Interpretation maps for J545
- J566 sharpen B -60 (mask override J514; FSC-filtered at 3.03 Å), J567 sharpen B -90 (same). J568 local_filter (J559 locres) B -60, J569 local_filter B -120.
- LocScale 2.4.1 --no_reference (half maps, receptor mask; run1 soft mask th 0.99, run2 binary mask th 0.5, wn 20): output is a sign map (only 6 distinct values, ±1) both times -> broken mode in this install; DROPPED.
  Model-based/hybrid LocScale needs REFMAC + model (none yet); not attempted.
- DeepEMhancer tightTarget (-g 0) and highRes (-g 1) on the J545 half maps: TensorFlow did not use the GPU (0 % util), CPU inference ~1 h each. [running]
- Comparison tool postproc/scripts/cmpmaps.py: membrane-aligned resampling (local/geom.npy), each map normalised by σ in the TM core, sections ⊥ normal at s = -22..-6 Å + side slab.
  EC shell (s -22..-8 Å, receptor mask) 95th pct in σ(core): unsharp 1.12, B-122 0.63, B-60 0.84, B-90 0.72, locfilt B-60 0.81, locfilt B-120 0.55.
  Visual (postproc/png/cmp_cs.png, cmp_cs_lowscale.png): at s -16/-19 Å the job-sharpened map (B -122) is speckle noise; B -60 and locfilt B -60 keep a continuous central vestibule blob
  and the EC-loop rims; locfilt B -60 is the cleanest (low-res regions smoothed, TM core keeps side chains). Unsharpened is blurrier but shows the same features (useful as a cross-check).
- J565 var_3D_disp intermediates (5 frames, 5 Å): killed after comp0 frame 3 (~10–18 min/frame, ~3 h total, no half maps). Replaced by the direct subset test below.
- Component-extreme subsets (scripts/split.py; data/va_*.cs): for each comp k, bottom 15% (lo) and top 15% (hi) of J561 coordinates, 130,014 ptcls each, J545 poses kept;
  plus a random 130,014 control. External jobs J571 c0lo, J572 c0hi, J573 c1lo, J574 c1hi, J575 c2lo, J576 c2hi, J577 rand (J570 = failed first attempt, ignore).
  Reconstruct-only (homo_reconstruct, mask J514): J578 c0lo, J579 c0hi, J580 c1lo, J581 c1hi, J582 c2lo, J583 c2hi, J584 rand.
  GSFSC (mask J514, 0.143) 3.25/3.29/3.26/3.23/3.24/3.27 Å; rand 3.25 Å -> identical to a count-matched random subset.
  Own half-map FSC0.5 in the r12 pocket sphere: 3.80/3.74/3.85/3.80/3.74/3.80 Å; rand 3.80 Å (J545 full set 3.45 Å). Pocket mask 3.69–3.85 vs rand 3.80. No subset is better at the pocket.
  Density: lo/hi differ reproducibly (lp 6 Å, normalised: rms(hi−lo) ≈1.2 σ, rms(hi−rand) ≈0.6 σ in pocket2, half-map noise 0.02 σ), but subsets selected on a latent coordinate
  carry that component's imprint by construction, so reproducibility across halves is not proof of discrete states. Differences sit at s −19..−13 Å
  (EC loops/lid over the vestibule: c2lo = broad lid covering the vestibule, EC&pocket mean 0.28 σ; c2hi = open, 0.12 σ; c0/c1 move a bar/ring across the axis).
  Deeper pocket sections (s −10..−7) look alike in all subsets; no compact peptide-sized blob appears in one extreme and is absent in the other.
  png: local/png/J578-584_classes.png (rows: rand, c0lo, c0hi, c1lo, c1hi, c2lo, c2hi), VArec_ec_L1.0.png, VArec_ec_L1.6.png (same order).
- CONCLUSION 3DVA: unimodal, continuous EC-loop/lid variability (consistent with the J548/J549/J552 classifications), no separable bound/empty or distinct-pose populations.
  Step-2 criterion not met -> no subset local refinements run. J545 (full set, local refine, mask J514) remains the pocket map to deliver.

### Step 4 (cont.) — deep-learning maps, final recommendation, figures (specialist-04)
- DeepEMhancer (git 18727e4) on the J545 half maps (-i half_A -i2 half_B), tightTarget and highRes. TF could not load the GPU libraries, so both ran on CPU, about 55 and 69 min. Outputs: postproc/maps/J545_deepemhancer_{tightTarget,highRes}.mrc. [done; replaces the earlier "[running]" note]
- Comparison (postproc/scripts/cmpmaps.py, figs.py with volume-matched thresholds 26k/18k/12k Å3). EC-shell (s −22..−8) p95 in σ(TM core):
  unsharp 1.12, J568 locfilt B−60 0.81, EMReady 1.00, DeepEMh tight 0.53, DeepEMh highRes 0.83.
  Sections: tightTarget nearly erases the vestibule density at s −16..−22 Å (where the peptide sits). highRes keeps some but adds speckle along the micelle/receptor rim. Both give very clean TM helices.
  EMReady cross-validation (earlier): EC CC EMReady(A)·rawB 0.70 vs B−60(A)·rawB 0.81 vs raw A·B 0.91. DeepEMhancer used both halves, so it cannot be cross-validated the same way.
- DECISION: the primary interpretation map is J568 (local filtered by J559, B −60). Check it against J545 unsharpened and J566 (global B −60). EMReady and DeepEMhancer maps are delivered as *_VISUAL_ONLY. LocScale no_reference failed (±1 sign output) and was dropped.
- Figures re-rendered with fixed titles: deliverables/figures/mapA_J568_locfilt_B-60_pocket_thresholds.png (levels 0.46/0.67/1.05 σ = 26k/18k/12k Å3) and _pocket_localres.png (0.67 σ, J559 colours 2.9–5.5 Å). Also compare_deeplearning_maps_{isosurfaces,sections}.png.
- deliverables/README.md written: every file with its job of origin, 0.91 Å/px, box 288, resolutions, masks, B values.
- FSC summary: J545 reported 3.03 Å (J514 mask, uncorrected) / 3.14 Å (autotight). Own calculation: J514 3.05 masked / 3.11 corrected; noise-substituted J566 3.16 Å. Quote 3.1 Å. J511 reported 2.90 Å; own 2.94 Å corrected (autotight); 3.17 Å with the J514 receptor mask.

## Lead wrap-up (2026-12-03)
- 3DVA (J561) + subset tests: continuous EC-loop motion, no discrete states -> J545 single pocket map.
- Post-processing done (J566-J569); deliverables assembled; route.md written. No model built (optional; EC density ~4-5 Å, no starting model). DONE created.
