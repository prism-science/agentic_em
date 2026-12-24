# Notebook — EMPIAR-10853 (MRGPRX2–Gq–cortistatin-14), arm2_rep1

Project P4, my workspace arm2_rep1 = W5. Lane arm2. Files: /mnt/diffuse-shared/agentic_EM/EXPT_1/runs/arm2_rep1

## 2026-11-23 Start
- Preprocessing (W1, read-only): J1/J2 import (20210311: 4161 movies, 50.74 e/Å²; 20210312: 8138 movies, 47.87 e/Å²; gain flip Y, 0.91 Å, 200 kV, Cs 2.7),
  J3/J4 Patch Motion (f16 out), J5/J6 Patch CTF (J5 <- J3 4161 mics; J6 <- J4 8137 mics).
- Plan (adapted from library case study; decisions to be data-driven):
  1. Curate exposures (CTF fit, ice thickness, intensity) → P03
  2. Denoise + junk detection → P04
  3. Blob pick on subset → 2D → templates; template pick all → P05/P06/P07
  4. Ab initio good + decoys; heterogeneous refinement rounds at low res → P08
  5. Re-extract, dedupe, NU refine → P09; rebalance + per-particle-scale filter → P10
  6. Global CTF → P11; RBMC per session with corrected dose weights → P12
  7. Local refinement of receptor+ligand → P13; focused classification of ligand site → P14
  8. Masks/FSC → P15; sharpening, optional peptide model → P16

## P03 Micrograph curation

- Inputs: W1 J5.exposures (session 20210311, 4161 mics, 50.74 e/A2) + J6.exposures (20210312, 8137 mics, 47.87 e/A2) = 12,298 mics.
- Exposure groups: already distinct. J5 has ctf/exp_group_id = mscope_params/exp_group_id = 0; J6 has 1. Passthrough keeps them in the curate output.
- Stats in p03/exposure_stats.csv (script: scripts/p03/stats.py, ai.py). Plots: p03/hist.png, p03/scatter.png, p03/montage_*.png, p03/zoom_cluster_top_vs_normal_bottom.png.
- CryoSPARC's "Average Intensity" equals (micrograph_blob/vmin + vmax)/2. It is not a mean count; it is centred near 15 and ranges from -100 to 650. Checked: the J16 probe log matches exactly.
- Findings:
  - CTF fit: main peak 3.18 +/- 0.16 A, with a long tail above ~3.5 A.
  - Rel. ice: peak ~1.00. Thick tail above ~1.04: smooth images, Thon rings damped quickly. There is also a separate low-ice cluster at ~0.98.
  - Avg intensity: two clearly separated populations with a valley at 60-70.
    - Cluster at 75-140 (428 mics, mostly J6, in contiguous acquisition blocks): CTF fit about 2.75 A (better than average), ice about 0.98, but low image contrast and almost no visible particles at the same defocus as normal mics. Probably very thin or empty ice, or carbon. Rejected.
    - Avg int above 150: strong vertical gain-reference stripes, with a horizontal line in the power spectrum and weak Thon rings (e.g. J6 #2200-2220). Rejected.
  - Avg int below -40: normal-looking mics. Kept.
  - CTF 3.7-3.9: Thon rings weaker, particles present (borderline). Ice 1.02-1.04: fine.
- Probe job J16 (avg int 0,70 only) is WRONG because negative values exist (accepted 9759). Do not use it.
- **Final: J21** Manually Curate Exposures. Thresholds: CTF fit <= 3.5 A; rel. ice 0.985-1.042; avg intensity <= 70 (lower bound -1000).
  - Accepted 11,587 (J5/20210311: 4029; J6/20210312: 7558). Rejected 711.
  - **Use J21.exposures_accepted downstream.**
- Not applied: total motion (about 30 mics > 60 px, J5 drifts more, median 14 vs 10 px), defocus range > 1000 A (14 mics), astigmatism (max ~530 A, no outlier population). All small and with no separate population.

## P04 Denoising and junk detection
- **J23** Micrograph Denoiser (`denoise_train`) on J21.exposures_accepted, defaults (train from scratch, 100 training mics of 373 with non-DW even/odd data, 200 epochs). Single-GPU job type (no multi-GPU option). Output at 2.96 A/px (1257x1770). 39 min.
  - Output: **J23.exposures** (adds slot `micrograph_blob_denoised`; passes everything else through). Model: J23.denoise_model.
  - Checked raw / low-pass / denoised at df 5.3k, 11.9k, 18.5k A (p04/denoise_idx*.png). Particles densely packed and clearly visible on denoised mics at all defocus values. At 5.3k A the low-pass image is mostly noise but the denoised one still shows particles. Contrast is fairly uniform across defocus. OK.
- **J34** Micrograph Junk Detector (`junk_detector_v1`) on J23.exposures, no particles, defaults (dilation 20 A, soft pad 50 A). Its micrograph input slot is `micrograph_blob` (the motion-corrected DW mics). The denoised slot is passed through. Single GPU, CPU-bound, 2 h 8 min.
  - Output: **J34.exposures** (annotation_blob, junk_stats, junk_mask_params, plus passthrough incl. micrograph_blob_denoised and ctf). **Use J34.exposures as the micrograph input for picking from now on.**
  - Summary: 11,559/11,587 mics (99.8%) have some junk. 3.95% of the total area is junk (median 2.7% per mic, 95th pct 11.2%, 99th 22.8%, max 72%).
    - Extrinsic ice (ethane/ice contamination): in 99.7% of mics, 3.73% of area.
    - Carbon/gold: 634 mics (5.5%), 0.20% of area.
    - Intrinsic (crystalline) ice: 77 mics (0.7%), 0.01% of area.
    - Session 20210311 mean 4.7% vs 20210312 3.6%. 747 mics >10% junk, 84 >25%, 7 >50%.
  - Overlays (p04/junk_overlay_*.png, junk_area_hist.png, jd_*.png) look right: large dark ice blobs, hole edge/carbon and crystalline cracks are labelled correctly. Small dark dots (~5-10 nm) are mostly NOT labelled. These may give junk picks, so leave them to pick-score thresholds and 2D/3D cleanup.
  - Decision: no micrographs excluded for junk. Junk detection only removes junk regions and keeps the clean area of each mic. Optional: drop the ~84 mics with >25% junk (curate on `auto_threshold_total_junk_area`), but pick rejection should make this unnecessary.
  - For pick rejection later: new junk_detector_v1 job with inputs exposures=J34.exposures (it carries annotation_blob, so masks should be reused) and particles=<picker>.particles (slot `location`); param min_dist=30. The spec lists only an `exposures` output; the particle outputs (accepted/rejected) are not shown before particles are connected. Check output names with `cs job` after creating the job.

## P05-P07 Picking, extraction, 2D templates
- **Blob subset (templates):** J51 Exposure Sets (random 200-mic split of J34.exposures) -> **J52** blob picker (100-130 A circular blob, denoised mics, min_distance 1.0 diam, lowpass 20 A) -> **J53** junk_detector_v1 pick rejection (min_dist 30 A, reuses J34 masks) -> **J57** inspect_picks_v2 (calibrated NCC > 0.3, local power -5..83; ~163k kept). Plots p05/blob_hist.png, blob_overlay.png, blob_crop.png.
- **J58** extract 256 px -> Fourier crop 64 px (3.64 A/px), float16, 2 GPU: 145,740 particles.
- **J59** 2D classification K=100, max res 12 A, window 160/180 A, CTF on, remove duplicates 20 A. Classes p05/J59_classes.png, J59_big_*.png.
- **J60** Select 2D: 30 template classes (side and top views of the intact complex; output J60.templates_selected; p05/J60_templates.png). **J61** broader good-class set: 58 classes, 96,714 particles kept, 49,026 excluded as junk.
- J55, J62: killed, ignore.
- **Template picking (all 11,587 mics):** J63 split J34.exposures in 2 -> **J64/J65** template_picker_gpu (30 J60 templates, diameter 170 A, denoised mics, min_distance 0.5 x diam = 85 A, lowpass 20 A, 5 deg, max 4000 hits) -> **J68** junk_detector_v1 (min_dist 30 A, J34 masks): 13,533,199 accepted (median 1181/mic).
- **J69** inspect_picks_v2 (inputs J68.particles_accepted + J64/J65.micrographs), calibrated NCC > 0.3, power -5..83 (same as blob): **9,650,310 kept** (median 855/mic; kept fraction per mic 1st-99th pct 0.46-0.82).
- **Threshold check on J69 (P05 specialist, run 2)** (scripts/p05_tcheck.py, p05_tcheck2.py; plots p05/tmpl_hist.png, J69_hist_kept_rej.png, J69_overlay.png, J69_zoom.png, J69_gallery.png):
  - Raw NCC on template picks is unimodal (peak ~0.45). There is no separate empty-ice mode, because the ice is a nearly close-packed particle monolayer at all defocus values in both sessions (20210311 and 20210312). With calibration the kept-NCC cutoff falls at raw ~0.30 (low df), ~0.33 (16-22k A) and ~0.37 (>22k A), on the low shoulder of the main peak.
  - Rejected for NCC (~2.5M): in zooms these are mostly picks in the gaps between packed particles, picks off-centre or overlapping a neighbouring kept pick (85 A min distance < 120 A particle). Some sit on particles, but those are usually already covered by an adjacent kept pick. They are not a lost population of distinct views.
  - Rejected for high power (~1.36M; raw power >~90, i.e. a second mode at 95+): the gallery and overlays show almost all are on or next to dark ice/contamination blobs and their halos, or on very dark aggregates. Correct to drop. Kept power is unimodal (peak ~60-70 raw).
  - Overlays at the 5th/95th percentile of defocus in each session (df 5.6k/17.7k A for 0311, 7.0k/17.2k A for 0312): green kept picks cover the particle field evenly, red/rejected cluster at contamination and gaps. No empty ice left, because there is no empty ice.
  - **Decision: keep J69 unchanged (calibrated NCC > 0.3, power -5..83) as the final pick set, 9,650,310 picks.** Loosening NCC would mainly add off-centre or duplicate picks in a packed field (rare views are already represented, since the 30 templates include side and top views). Raising the power ceiling would add contamination edges. 2D/3D cleanup follows.
  - Caveat for downstream: with 85 A pick spacing on ~120 A particles, the set has near-duplicates. Remove duplicates after alignment (2D remove-duplicates or Remove Duplicate Particles job, ~50-60 A).
- **Extraction of J69 picks: not done by P05 (it belongs to P06).** Recommended: extract_micrographs_multi with micrographs=J69.micrographs, particles=J69.particles, box 256 px (233 A at 0.91 A/px), Fourier crop 64 px (3.64 A/px), output_f16 true, compute_num_gpus 2. About 9.65M x 64^2 x 2 B, roughly 80 GB.

## P08 stage 1: ab initio volumes
- Ran **J70**: Ab initio, K=1, on J61.particles_selected (96,714 particles; 64 px, 3.64 Å/px; defaults, max res 12 Å). Took 169 s.
- Ran **J71**: Ab initio, K=5, on J61.particles_excluded (49,026 particles; defaults). Class sizes: c0 9,480 / c1 9,612 / c2 9,934 / c3 7,767 / c4 12,233.
- Looked at: projections, slices and isosurfaces (p08/J7*_final_volume.png); ChimeraX renders after 4 Å Gaussian smoothing at a matched enclosed volume of 3e5 Å^3 (p08/cx_montage.png; rows J70, J71 c0..c4); ChimeraX fitmap global search (60 placements) of each decoy into J70, giving correlation (about mean): c0 0.88 (0.53), c1 0.82 (0.60), c2 0.84 (0.65), c3 0.83 (0.57), c4 0.93 (0.64).
- J70.volume_class_0 = GOOD: a smooth ovoid micelle (about 110 Å long) with a distinct protruding lobe (G protein/scFv16) on one side. The slices show internal structure. Consistent with the GPCR-G protein complex.
- J71 decoys: c0 is a compact blob with a small knob (junk or a partial complex); c1, c2 and c3 are noisy, irregular junk with no defined shape; c4 is a large smooth ovoid with only a slight bump and a shell-like interior. It looks like an empty micelle or receptor without the G protein: no clear protruding G-protein lobe, so it is not the intact complex. It has the highest fit correlation to the good map (0.93), so it is borderline. Keep it as a decoy (it should catch empty micelles and dissociated receptor), but watch for over-absorption in round 1 of hetero refinement.
- Decision: use decoys J71.volume_class_0..4 (all 5). None look like the intact complex.

## P06 Full extraction

- **Job J72** (`extract_micrographs_multi`, "P06 extract full template set 256->64 f16"). Inputs: J69.micrographs (11,587) and J69.particles (9,650,310 template picks after junk rejection and pick-score filtering). Params: box_size_pix=256 (233 Å, about 2x particle), bin_size_pix=64 (Fourier crop, giving 3.64 Å/px and Nyquist 7.3 Å), output_f16=true, compute_num_gpus=2. Same settings as J58.
- Free space beforehand was 45 TB. J72 uses 71 GB on disk. Runtime 65 min (after a wait in the queue).
- **Output J72.particles: 8,786,611 particles.** 863,699 (8.9%) were dropped because their box ran past the micrograph edge, about 10% per micrograph, which is normal for a 256 px box. particles_rejected is empty. No errors or warnings in the log.
- Checks: in a montage of 50 random particles (p06/J72_montage.png) each particle is low-SNR, as expected for about 140 kDa, with no blank, NaN or striped images. The mean of 2000 random particles (p06/J72_mean.png) is a centred bright disc about 25 px (90 Å) across with a dark Fresnel ring. So the picks are centred and the contrast is correct (protein white, CryoSPARC convention).
- Decision: J72.particles is ready for low-resolution 3D cleaning (ab initio or heterogeneous refinement with decoys). Re-extract at a larger box (for example 320 px cropped to 256) after cleaning.

## Lead note: reference model availability
- Searched pod and local filesystem for PDB 7S8L / any model: none available, and no network. Model-based masks (molmap of chains R/A) as in the case study are not possible directly.
  Decision: build receptor/ligand masks by segmenting our own maps (ChimeraX segmentation / geometric masks on the consensus and local maps), and use difference-style analysis against our own maps. Revisit if we build a model ourselves (Phenix/Coot could then make model-based masks).

## P08 stage 2: heterogeneous refinement cleaning

(Specialist P08. PNGs in p08/; ChimeraX renders via p08/cxrender.py = gaussian sDev 4 px, encloseVolume 300000 A^3, fitmap-aligned to first map.)

**Setup.** J73 (hetero, full 8.79 M J72 stack, single job) was started then killed: hetero refine uses 1 GPU and was CPU-bound (~400 img/s); a full pass of 8.8 M would take ~6 h. Instead J74 (Particle Sets, random split in 2) -> 4,393,305 + 4,393,305 (1 remainder particle dropped), and the two halves were run as parallel hetero jobs (one per GPU) with identical input volumes. Params: refinement box 64 (multirefine_N=64), everything else default. Volumes: good J70.volume_class_0 + decoys J71.volume_class_0..4.

**Round 1 (J75 half A, J76 half B), ~3.4 h wall.** Classes (A | B):
- c0 good: 1,960,570 (44.6%) | 1,971,807 (44.9%)
- c1 decoy: 10.2% | 10.0%;  c2: 9.8% | 9.5%;  c3: 11.4% | 11.3%;  c4: 9.8% | 9.8%
- c5 (= borderline J71 class 4, smooth ovoid): 14.2% | 14.5%. After refinement it became a lumpy featureless blob with no G-protein lobe (p08/R1_J75_a.png, _b.png) -> junk.
- Halves agree to <0.5% per class. Only c0 shows micelle + protruding G protein/scFv lobe. Kept c0 from both: 3,932,377 particles (44.8%).

**Volume regeneration after R1.** J78 (Particle Sets, random 50k x2 from J75.particles_class_0). J79 = ab initio K=5 on 50k (split_0); J80 = ab initio K=1 on the other 50k (split_1). J79 class sizes: c0 4,876; c1 5,870; c2 7,889; c3 21,794; c4 9,571. Renders p08/AB_J79_J80_a/_b.png (order J80, J79 c0..c4): J80, J79 c2, c3, c4 = intact micelle + G-protein/scFv lobe; J79 c0 = distorted/partial lobe (near-miss); J79 c1 = micelle with no G protein (empty micelle / receptor alone).

**Round 2 (J81 half A on J75.particles_class_0; J82 half B on J76.particles_class_0).** 8 volumes: good = J79 c2, c3, c4 (classes 0-2; several good classes so view/conformation differences aren't forced into a decoy); decoys = J79 c0, c1 (near-miss) + R1 junk J75 c1, c3, c5 (classes 3-7). Box 64, defaults.

**Round 2 results (~2.4 h wall).** Classes (A J81 | B J82), of 1,960,570 | 1,971,807:
- c0 (from J79 c2): 205,779 (10.5%) | 231,296 (11.7%) - G-protein lobe fragmented, broad/smeared viewing distribution -> lower quality / near-miss, ambiguous
- c1 (from J79 c3): 1,004,746 (51.2%) | 986,867 (50.0%) - clean complex: micelle + Galpha/Gbetagamma + scFv16
- c2 (from J79 c4): 306,511 (15.6%) | 310,689 (15.8%) - intact complex, slightly less detailed
- c3 4.4|4.5%, c4 5.1|5.3% (micelle + small stub, no full G protein); c5 4.5|4.3%, c6 3.2|3.2%, c7 5.5|5.2% (junk)
Renders p08/R2_J81_a/_b.png, R2_J82_*. c1+c2 = 66.8% (clearly good). Decision: carry c0+c1+c2 (77.8%; 1,517,036 | 1,528,852) into round 3 rather than drop c0 outright, so possible rare-view/lower-contrast good particles get a second chance; c0 is re-offered as a decoy volume.

**Round 3 (J87 half A, J88 half B).** Particles = R2 c0+c1+c2 of each half. Volumes (same for both halves, from J81): good J81 c1, c2 (classes 0,1); decoys J81 c0, c3, c4, c7 (classes 2-5). Box 64.

**Round 3 results (~1.9 h).** Of 1,517,036 | 1,528,852 (A J87 | B J88):
- c0 (J81 c1 start): 858,815 (56.6%) | 865,188 (56.6%) - intact complex
- c1 (J81 c2 start): 277,464 (18.3%) | 278,568 (18.2%) - intact complex
- c2 (J81 c0 start, the "fragmented" R2 class offered as decoy): 236,489 (15.6%) | 236,516 (15.5%) - refined into an intact complex (micelle + G protein + scFv)
- c3 2.8|2.9% and c4 3.4|3.5% (micelle + partial lobe; FSC ~9.2 / 8.9 A), c5 3.2|3.3% junk
Per-class FSC (p08/R3_J87_fsc_montage.png): c0, c1, c2 all at the 64-px Nyquist limit (7.6 A reported); c3/c4 ~9 A. At this box size c0-c2 cannot be told apart in quality -> all three kept (90.5%: 1,372,768 | 1,380,272). Keeping R2 c0 in round 3 was justified: its particles produced an intact complex.

**Round 4 (J90 half A, J91 half B).** Particles = R3 c0+c1+c2 per half. Volumes (from J87): good c0, c1, c2; decoys c3, c4, c5. Box 64.

**Round 4 results (~1.8 h).** Of 1,372,768 | 1,380,272 (A J90 | B J91):
- c0 742,614 (54.1%) | 752,388 (54.5%); c1 255,864 (18.6%) | 254,984 (18.5%); c2 269,959 (19.7%) | 272,015 (19.7%) - all intact complexes, FSC at 64-px Nyquist (7.6 A)
- decoys: c3 2.3|2.1% (9.3 A), c4 3.0|3.0% (8.9 A), c5 2.3|2.3% (9.7 A)
- Good fraction 92.4% | 92.7% (R3 was 90.5%). Renders p08/R4_J90_a/_b.png, FSC p08/R4_J90_fsc_montage.png.
- After R4 the decoy c4 (and partly c3) itself looks like a complex (micelle + G-protein lobe) at ~9 A: remaining "junk" is now mostly lower-quality or partial complexes, not obvious junk. Returns are diminishing (90.5 -> 92.5%), so I stopped here rather than force a 5th round to reach 95%, which would mostly trim marginal real particles that downstream refinement/classification can handle.

**Final outputs.**
- J102.split_0: 2,547,824 particles (R4 good c0+c1+c2 from both halves; 29.0% of 8,786,611). Box 64 px / 3.64 A/px (Fourier-cropped from 256). NB alignments3D come from three different class frames -> not mutually consistent; downstream refinement should do a fresh global search (or re-extract at full size).
- J103.split_0: 142,329 borderline particles (R4 decoy c3+c4, complex-like at ~9 A), set aside, not included.
- Good volumes: J90.volume_class_0 (largest class, 54%), J90.volume_class_1 (cleanest-looking: micelle + Galpha/Gbetagamma + scFv16). Same for half B in J91.
- Fraction kept per round (good class(es) / input): R1 44.8%, R2 77.8% kept (c1+c2 clearly good = 66.8%), R3 90.5%, R4 92.5%.

## P09 Consensus refinement (task specialist)
- J104 Remove Duplicate Particles (J102.split_0 2,547,824 + J72.micrographs; min_dist 50 A, shift_key=alignments3D, score pick_stats/ncc_score): only 2 rejected -> 2,547,822 kept. Independent check (scripts/p09/nn.py): raw pick NN distance never < 85 A (picker min distance); after applying alignments3D shifts (median |shift| 6 A, 99th pct 19 A) only 4 particles < 50 A, 8,703 < 80 A. Shifts are per-particle real-space shifts, so mixed hetero-class frames don't invalidate this. Duplicates are not an issue in this stack.
- J105 Extract (J72.micrographs + J104.particles_kept): box 320 -> Fourier crop 256 (1.1375 A/px), f16, recentre on alignments3D, 2 GPUs. 2,490,412 extracted (57,410 lost at micrograph edges after recentring). 4278 s.
- J106 NU refine A (dyn mask start 1 A = no solvent mask, minimise per-particle scale) and J107 NU refine B (default dyn mask 12 A, scale min), both C1, init J90.volume_class_1, init low-pass 30 A, run in parallel.
- RESULTS J106 (A, dyn-mask start 1 A, no solvent mask) vs J107 (B, default dyn mask): both 9 iterations, 2,483,343 accepted / 7,069 rejected (alpha=0). GSFSC (auto-tight) 2.93 A both (band-limit 2.88 A); B-factor -140 (A) vs -143 (B). Real-space mask and GSFSC curves practically identical; viewing-direction plots identical (side-view bands, sparse poles, ~100 particles per bin at the poles).
- Region-masked half-map FSC on the same mask (J106 mask_fsc_auto x soft z-step; scripts/p09/regfsc.py; p09/region_fsc_J106_vs_J107.png). Map z-axis: G protein at low z, TMD+micelle z~122-172, extracellular end at high z. Whole: 2.88/2.88 A. Receptor z>122: 2.97 vs 3.00 A. Extracellular z>150: 3.13 vs 3.20 A (mean FSC 5-3.5 A 0.68 vs 0.64). G protein: 2.85/2.85 A (mid-res FSC slightly higher in B). So A is marginally better at the receptor's extracellular end and B marginally better on the G protein.
- Visual check (ChimeraX, auto-mask-multiplied maps; p09/grid*.png, p09/H_*.png, p09/zslices_TMD.png): the unsharpened maps show clear TM helices and bulky micelle density at both ends of the TMD. Global sharpening (B about -140) fragments the extracellular end and the top of the TMD in both. z-slices: density above z~162 (extracellular loops / peptide region) is weak and smeared in both. A and B are visually almost indistinguishable; A's ECL top is slightly more continuous.
- DECISION: J106 (A) is the consensus. Outputs: J106.particles (2,483,343), J106.volume (map, map_sharp, half maps, mask_fsc_auto), J106.mask_fsc_auto. The extracellular site is the weakest part of the map, which points to local/focused refinement and heterogeneity analysis next.
- J114 Orientation Diagnostics (J106 volume + particles; mask input = J106.mask_fsc_auto, accepted directly; log confirms the auto-tight mask): cFAR 0.27 (cFSC 0.143 crossings 2.77-3.39 A, mean 2.91 A; the min cFSC dips to about 0.4 at 5-8 A for a few directions), tFAR 0.64, SCF* 0.73, 0% empty Fourier bins. Anisotropy is moderate and the resolution spread is small. The low cFAR comes from a few poorly sampled (pole/top-bottom) directions at mid resolution.
- Per-particle scale (J106 alignments3D/alpha; p09/J106_alpha_hist.png): median 1.00, robust sd 0.147, 1-99% range 0.68-1.33, 4.5% below 0.75. Essentially unimodal, with a mild low-scale shoulder at 0.70-0.80 (about 1-2% excess over a Gaussian; no separate population). Alpha depends on viewing direction (0.8-1.1 across the sphere; OD plot); it is not correlated with defocus (r=0.08) and does not differ between exposure groups (medians 1.007/0.996). A low-alpha cut (<0.7, 1.7%) would remove very few particles; it is worth considering only as part of P10 stack curation.

## P10 Particle curation (task specialist)
Scripts: scripts/p10/{sim.py,chk.py,sel.py,views.py,regfsc.py}. PNGs: p10/.
- Viewing-direction convention: CryoSPARC's rebalance and viewing plots use R(pose)·z (column), not R^T·z. With the right convention, J106 has hot-spot views (192 Fibonacci bins: median 6.3k per bin, max 115k, min 1.6k). Per-particle scale depends strongly on view: bin-median alpha ranges from 0.80 (sparse, tilted/pole views) to 1.085 (populous views) (p10/J106_views_alpha.png).
- J119 Rebalance (192 bins, pct 70, by alignments3D/alpha): cap 13,055, removed 1,075,182 (43%). Too aggressive, NOT USED.
- J120 Rebalance (192 bins, pct 90, by alignments3D/alpha): cap 32,831 per bin, 20 bins overpopulated, **removed 348,487, kept 2,134,856**.
- A global alpha cut depletes rare views. On J120, alpha>=0.9 removes 59% of particles in the sparsest quarter of bins (up to 81% in some bins) versus a 38% median. The view-aware criterion (alpha / J106 bin median >= 0.9) removes 19% in sparse bins versus a 23% median (p10/view_coverage_stacks.png; 5th-percentile equal-area bin count: J106 137, A 47, B 110).
- J123 Subset Particles by Statistic (Per-particle scale (used), manual threshold 0.9) on J120: **A = 1,664,563 kept (470,293 removed)**.
- J124 External job (view-aware: alpha / bin-median(J106) >= 0.9) on J120: **B = J124.selected2, 1,737,343 kept (397,513 removed)**. (J124.selected is empty; the first save failed.)
- NU refinements (same settings as J106: dyn mask start 1 A, scale min, init J106.volume, 30 A) and OD (mask = own mask_fsc_auto):
  | job | stack | N | GSFSC | cFAR | SCF* | tFAR |
  |---|---|---|---|---|---|---|
  | J106 (P09) | full, init J90 class | 2.48M | 2.93 | 0.27 (J114) | 0.73 | 0.64 |
  | J129 control | full, init J106.volume | 2.48M | 2.90 | 0.63 (J135) | 0.73 | 0.74 |
  | J130 | rebalanced J120 | 2.13M | 2.91 | 0.64 (J136) | 0.78 | 0.73 |
  | J125 | A global alpha>=0.9 | 1.66M | 2.92 | 0.66 (J127) | 0.69 | 0.75 |
  | J126 | B view-aware | 1.74M | 2.91 | 0.64 (J128) | 0.75 | 0.73 |
- Region half-map FSC (J106 mask x z-step; p10/region_fsc_J106_J129_J130_J125_J126.png), mean FSC over 8-5 A / 5-3.5 A / 3.5-3 A:
  extracellular z>150: J106 .775/.682/.193; J129 .894/.759/.222; J130 .906/.743/.210; J125 .943/.755/.162; J126 .930/.763/.180.
  ECL top z>162: J106 .684/.544/.192; J129 .824/.596/.196; J130 .802/.562/.196; J125 .866/.607/.168; J126 .866/.628/.173.
- Interpretation: J106's mid-resolution (5-8 A) half-map FSC dip in the receptor region and its low cFAR (0.27) were mostly caused by the refinement history (J90 class-volume start). The control J129 (same particles, restarted from J106.volume) removes most of the dip (cFAR 0.63). **J129 should replace J106 as the uncurated reference.** Curation leaves GSFSC and cFAR essentially unchanged, as in the case study. Its measurable effect is higher mid-resolution consistency at the extracellular end (8-5 A: 0.93-0.94 vs 0.89 at z>150; 0.87 vs 0.80-0.82 at z>162) at the cost of slightly lower 3.5-3 A FSC from fewer particles. A and B are almost identical. B keeps 73k more particles and the rare views (SCF* 0.75 vs 0.69) and has the best 5-3.5 A FSC at the ECL top.
- DECISION: carry forward **B: J126.particles (1,736,771; refined poses) / J126.volume / J126.mask_fsc_auto**. The real test of curation is local refinement of the receptor. I recommend running the same local refinement on J126 and on the J129 full stack and checking for the radial streak/plate over-fitting artefacts.

## P13 stage 1: map-based masks (task specialist)
No atomic model available, so masks were built from J126 (final iteration J126_006, 256^3, 1.1375 A/px, origin 0). Scripts: scripts/p13/{orient,slices,stats,axis,pocket,mkmask,ov}.py, r2-r5.cxc. PNGs: p13/.
- Orientation (p13/zsl_g15*.png, r2_*.png, pocket_*.png, top_slices.png): z is the membrane normal. Micelle = ring at r~30-48 px from the bundle axis, z~126-168 (unsharpened ~0.08-0.10; solvent -0.035). The 7 TM helices lie inside r<~25 px; unsharpened helix peaks are 0.4-0.7 mid-TMD but only 0.2-0.4 at z 162-166. The bundle axis is slightly tilted: (y122,x119) at z126 -> (y127.5,x130) at z162. Helix tops/ECLs end at z~167-168, flush with the micelle top surface (the extracellular end barely protrudes). A low-density vestibule inside the helix hull at z 156-162 has its centroid at ~(y126,x132). Above z~168 there is only weak diffuse density (unsharpened median at r<10: 0.10 at z166, 0.01 at z170, solvent at z>=174; a faint blob at z 170-174 near (y~130,x~140) in the g1.5 map). No discrete peptide density is visible in the consensus map, and the sharpened map is noise above z~166. Peptide site = pocket entrance/vestibule, z~155-176.
- Masks (masks/):
  - rec_lig_soft.mrc (for local refinement): g1.5-filtered unsharpened > 0.13 (above micelle level), z>=123, within 34 px of the bundle axis, largest component (6961 vox), plus the ligand-site ellipsoid. Gaussian-blurred envelope (sigma 2.5 px) > 0.2, holes filled, dilated 3 px, cut at z>=120, 10 px cosine soft edge, tapered to 0 at z 112. Binary 68,000 A^3 (~56 kDa at 1.21 A^3/Da; masks/rec_lig_binary.mrc); >0.5 volume 133,000 A^3. Excludes the outer micelle annulus (0% of micelle voxels at r 30-48 are >0.5) but keeps a ~5-7 A shell of inner micelle around the helices; 325 G-protein voxels (z<118) lie in the soft tail >0.1.
  - rec_lig_fsc.mrc (FSC mask candidate): same envelope, dilated 2 px, 6 px soft edge, tapered at z 114-120. >0.5 volume 91,000 A^3 (~75 kDa). Receptor + ligand only, no G protein (34 voxels of the tail reach z<118).
  - ligsite_soft.mrc (focused classification / ligand-site FSC): ellipsoid centred at voxel (z165,y127,x131) = (x,y,z) (149.0,144.5,187.7) A, radii 16 px (18 A) in xy and 11 px (12.5 A) in z (core z 154-176), 6 px cosine edge. Core 17,300 A^3; >0.5 volume 28,600 A^3 (~24 kDa); does not reach the micelle annulus.
- Imports (type mask, 1.1375 A): J142 rec_lig_soft -> J142.imported_mask_1; J143 ligsite_soft -> J143.imported_mask_1; J144 rec_lig_fsc -> J144.imported_mask_1. All completed.
- Visual checks: p13/mask_overlay_slices.png (0.5/0.05 contours on unsharpened slices), m_rec_s0/s90/top.png, m2_rec_s0.png, m2_fsc_s90.png.
- Caveat: the ligand-site position is a geometric estimate (the vestibule above the bundle axis). Once a local refinement shows the peptide, rebuild the masks around the real density.

## Lead review of P13 masks (2026-11-24)
- Viewed p13/mask_overlay_slices.png and pocket_vert.png: J142 receptor mask follows helix bundle inside micelle ring, stops above G protein; J143 ligand ellipsoid sits over the extracellular vestibule (z~154-176). Accepted as first-pass masks. Peptide not distinct in J126 consensus (expected: weakest region); will rebuild ligand mask around density seen after local refinement.

## P11 CTF refinement (task specialist)
Input J126 (NU, 1,736,771 ptcls, 2.91 A). Mask for all P11 tests: J126.mask_fsc_auto. Plots: p11/ (J138_g{0,1}_{Data,Fit}_*.png, region_fsc_*.png). Script: scripts/p11/regfsc.py (p10 version that also reads homo_reconstruct file names).
- **J137** Global CTF (a) tilt+trefoil+anisomag; **J138** Global CTF (b) + tetrafoil + Cs. 2 iterations, fit 10-3.04 A. Final values (J138; J137 tilt/trefoil/aniso almost the same):
  - group 0 (session 1): tilt (A) [798, 1085] = (0.026, 0.036) mrad; trefoil [362, 123] A; Cs 2.70 -> 3.059 mm; tetrafoil [6.8k, -6.2k, -4.3k, 32.1k] A (iter 1 gave [31k,-35k,-5.6k,33k]: NOT converged); aniso [[2.8e-4,-6.1e-4],[-5.8e-4,-8.9e-4]] (det 0.9994, <0.1%).
  - group 1 (session 2): tilt [-2605, 5722] A = (-0.087, 0.191) mrad; trefoil [425, -382] A; Cs 2.70 -> 2.988 mm; tetrafoil [3.9k, -14.0k, -32.9k, 41.1k] A (iter 1 [21.7k,-76.8k,-40.4k,49.6k]: not converged); aniso [[6.5e-4,-8.2e-4],[-8.4e-4,-5.9e-4]] (det 1.00006).
  - Fit plots: group 1 tilt is a strong, clean antisymmetric pattern; group 0 tilt/trefoil weak but consistent at high res. Even-term data: faint, mostly noise at the edge. Cs moved to ~3.0 mm in both groups and was stable between iterations (+11-13% over the nominal 2.7 mm). This may partly absorb a ~3% pixel-size error, since Cs scales as apix^4; flag for the lead. Tetrafoil is poorly determined. Aniso: weak edge pattern, magnitude <0.1%.
- Homogeneous Reconstruction Only, same mask (GSFSC from CryoSPARC; regional FSC 0.143 from scripts/p11/regfsc.py on the J106 mask):
  | job | particles | GSFSC | receptor z>122 | extracell. z>150 | ECL top z>162 | G protein |
  |---|---|---|---|---|---|---|
  | J139 baseline | J126 | 2.89 | 3.03 | 3.35 | 3.60 | 2.88 |
  | J140 | GCTF a J137 | 2.85 | 2.97 | 3.31 | 3.60 | 2.85 |
  | J141 | GCTF b J138 | **2.73** | 2.94 | 3.27 | 3.51 | 2.70 |
  B-factor 135 -> 128. Decision: keep variant b (J138.particles), even though tetrafoil is poorly determined, because the reconstruction test decides.
- Launched J145 Local CTF (per-particle defocus) on J138 (vol J141, mask J126 fsc_auto) -> J147 HRO test; and in parallel **J146** NU on J138.particles (init J126.volume, scale min, dyn mask start 1 A, res_init 30, per-group CTF: tilt, trefoil, tetrafoil, Cs; no aniso).
- **J145** Local CTF (per-particle defocus, ±2000 A search, 20-2.96 A): defocus changes are ±400 A at most (sd ~100 A). Landscapes have a clear central minimum with weaker side minima (p11/J145_*.png). **J147** HRO: GSFSC 2.725 A, identical to J141. Regional FSC is mixed (extracellular 0.143 3.17 vs 3.27 A, ECL top 5-3.5 A 0.504 vs 0.511). Not applied: no gain.
- **J146** NU (J138 ptcls, init J126.volume, in-NU per-group CTF tilt/trefoil/tetra/Cs, no aniso): **GSFSC 2.60 A** (iter 7 2.68 -> 2.67 -> 2.65 -> 2.63 -> 2.60), B 112, 1,736,386 ptcls (385 rejected). Outputs J146.particles / J146.volume / J146.mask_fsc_auto.
  - In-NU per-group CTF kept drifting over iterations: Cs 3.06/2.99 -> 3.08/3.08 -> 3.12/3.13 -> 3.14/3.15 mm (g0/g1); tilt g0 [798,1085] -> [1208,1524] A, g1 [-2605,5722] -> [-4092,8786] A; tetrafoil grew too. Check: **J163** Global CTF (b) re-fit on J146 gives Cs 3.17/3.16, tilt g0 [1267,1551], g1 [-4275,9149] (stable between its 2 iterations). **J165** HRO on J163 vs **J164** HRO on J146 ptcls: 2.634 vs 2.632 A, so the terms have effectively converged. Cs ~3.16 mm vs nominal 2.7 mm (+17%) is unusually large. Cs and pixel size are coupled (Cs_eff ~ apix^-4), so this may point to a pixel-size error of a few % (~4%). FLAG for the lead: check the pixel size against PDB 7S8L before model building.
  - Regional FSC (scripts/p11/regfsc.py, p11/region_fsc_J126_J141_J146.png), mean FSC 5-3.5 A: whole J126 .965 / J146 .959; receptor .901/.860; extracellular z>150 .763/.645; **ECL top z>162 .628/.397**; G protein .971/.970 (3.5-3 A .735 -> .825). HRO with the same CTF but different poses (J141 = J126 poses vs J164 = J146 poses): ECL top 5-3.5 A .511 -> .331, extracellular .709 -> .603. So the J146 *poses* are worse for the receptor's extracellular end: the CTF gain sharpens the G protein, and the consensus alignment then follows the G protein more. Launched **J167** NU control (J138, no in-NU CTF refinement) to separate this effect from the in-NU CTF drift.
- **J167** NU control (J138 ptcls, same settings as J146 but no in-NU CTF refinement; init J126.volume): **GSFSC 2.65 A** (7 iterations, B 120). Regional mean FSC 5-3.5 A / 3.5-3 A (p11/region_fsc_J126_J146_J167.png):
  | region | J126 | J146 (in-NU CTF) | J167 (no in-NU CTF) |
  |---|---|---|---|
  | whole (0.143) | 2.88 | 2.58 | 2.65 |
  | receptor z>122 | .901/.391 | .860/.435 | **.908/.485** |
  | extracellular z>150 | .763/.180 | .645/.154 | .744/**.229** |
  | ECL top z>162 | **.628**/.173 | .397/.064 | .549/.139 |
  | G protein | .971/.735 | .970/.825 | .975/.832 |
- DECISION / recommendation: Global CTF (b) J138 is kept (2.89 -> 2.73 A HRO; 2.91 -> 2.65 A NU). Local CTF not applied. In-NU per-group CTF refinement (J146) gives the best global number (2.60 A), but it drifts (Cs, tilt) and costs the most at the extracellular end/ECL top. **For ligand-site work use J167** (J167.particles / J167.volume / J167.mask_fsc_auto): best receptor and extracellular high-res FSC, and ECL top close to J126. J146 is the "best global resolution" map. Open issue: fitted Cs ~3.0-3.17 mm vs nominal 2.7 mm. Check the pixel size before modelling.

## Lead decisions after P11 (2026-11-24)
- Carry J167 (2.65 Å, no in-NU CTF refinement; best receptor/extracellular region FSC) forward, not J146 (2.60 Å but worse extracellular region).
- Fitted Cs ~3.0–3.17 mm vs nominal 2.7 may hint at a few-% pixel-size error; no reference model on disk to calibrate. Noted; nominal 0.91 Å kept (it only rescales the map, does not affect interpretability of the ligand site). Revisit if a model is built.
- Launched in parallel: P12 RBMC (per session) on J167; P13 pilot local refinement on J167 with J142 mask to locate peptide density and refine masks.

## P12 Reference-based motion correction (specialist; in progress)
- Split by exposure group (RBMC needs one total dose per job) with External jobs: J176 = exposures g0 (20210311, 50.74 e/A2, 4029 mics; use output mics_g0 only), J177 = particles g0 (626,278), J178 = exposures g1 (20210312, 47.87 e/A2, 7558 mics), J179 = particles g1 (1,110,258). Source: J105.micrographs (movie_blob paths J1/J2 imported tifs, readable; 60 frames) and J167.particles.
- J180 (g0) / J181 (g1): RBMC stages 1-3 (hyperparameters + empirical dose weights), defaults, ref J167.volume, mask J167.mask_fsc_auto.
- J176 ended up 'failed' (one External job accepts only one saved output) -> J180 could not launch; re-made g0 exposures as J186 and reconnected J180. J176 is not used.
- J181 (g1) hyperparameters: spatial prior 6.3103e-03, correlation distance 500, acceleration prior 3.7268e-02 (search exited at the ~zero-trajectory regime). Raw particle box 320 px (0.91 A/px).
- J181 empirical dose weights (defaults) are pathological: high-frequency weight returns in the final frames (normalized >2.9 A-ish weight: last frame alone holds ~77% of hi-freq weight, last 10 frames 94%; minimum near frame 34). Same failure as the case study -> not used. p12/dw_J181_J185.png
- J185 (g1): stage 3 only, override spatial prior = 1.2621e-03 (1/5), distance 500, accel 3.7268e-02. Dose weights now physical: hi-freq weight peaks frames ~4-12, ~80% in first 10 frames, ~0 in last 10. Frames 0-2 down-weighted (initial beam-induced motion). Accept.
- J187 (g1): particle correction with J185 dose weights (hyperparameters input) + override motion hyperparameters back to J181 values (6.3103e-3/500/3.7268e-2), fcrop_box_size 256 -> 1.1375 A/px.
- J180 (g0, defaults): hyperparameters spatial 6.4276e-03, distance 500, acceleration 1.9641e-03 (accel differs from g1's 3.7268e-02; CV optimum lies along a ridge). Dose weights show the same last-frame pathology (last frame ~77% of hi-freq weight, last 10 frames 93%). Rejected.
- J193 (g0): stage 3, spatial prior override 1.2855e-03 (1/5), distance 500, accel 1.9641e-03 -> clean weights: hi-freq peak frames ~3-10, 92% in first 10 frames, ~0 in last 10. Accept.
- J198 (g0): particle correction, DW from J193 + motion hyperparameters J180 (6.4276e-3/500/1.9641e-3), box 320->256 (1.1375 A/px).
- Particle correction is slow (~1.7 movies/s on 1 GPU; J187 g1 ~3.5 h).
- 03:14 UTC: J187 (at 87%) and J198 (14%) both died together ("Kill signal sent by unknown user" / no heartbeat 180 s) - not issued by P12. Possible cause: memory pressure (two RBMC jobs x 80 GB cache + P13 local refine on a 240 GiB pod). Cleared and re-queued both with mem_cache_sz=40.

## P13 stage 2: pilot local refinement (task specialist)
Scripts: scripts/p13/{fscpts,lr_an,zoom,lig,core,blob}.py, rend.sh, rcore.sh; regional FSC scripts/p11/regfsc.py. PNGs: p13/ (lr_*, lig_slices_*, c167*/c172* core renders coloured by height, r_J1xx_* renders, blob_*).
- Initial low-pass check: J167 half-map FSC in its auto mask is 0.99 at 4.5 A, 0.97 at 4 A; inside rec_lig_soft (J142) 0.96 at 4.5 A, 0.92 at 4 A. So 4.5 A was used.
- Local Refinement (new_local_refine) has no separate FSC-mask input: the static mask (J142) is used for FSC, then auto-tightened. Regional FSC with J144/J143 masks was computed offline (scripts/p13/fscpts.py).
- **J172** Local Refinement, J167.particles + J167.volume, mask J142 (rec+lig soft), Gaussian prior on (default sigma 15 deg / 7 A), re-centre rot+shift each iteration, extent 10 deg / 5 A, init LP 4.5 A, per-particle scale minimisation on, 1 GPU. About 21-27 min per iteration, 4 iterations + final, 1.5 h in total. GSFSC (auto-tightened J142) 2.90 -> 2.83 -> 2.83 -> **2.89 A**, B 112. 1,661,173 accepted; **75,363 rejected** (scale <= 0). Iteration 0 rescaled the scales by 1.61.
  - Pose changes: in iteration 0 the angle change rises towards the search edge, peaking at 11-13 deg (uniform-in-ball shape = noise-driven). The cumulative change after iteration 1 is broad, median about 11 deg, tail to 25 deg; incremental changes then settle (most < 3 deg). Shifts: median about 1.5 px cumulative.
  - Region half-map FSC (J106 mask x z-step, regfsc.py), mean FSC 5-3.5 A, J167 -> J172: whole .969 -> .828; receptor z>122 .908 -> .808; extracellular z>150 .744 -> .600; **ECL top z>162 .549 -> .269** (0.143: 3.17 -> 3.73 A); G protein .975 -> .693 (expected, G protein outside the mask).
  - FSC within my masks (J167 -> J172): rec_lig_fsc (J144) at 6/5/4.5/4 A: .94/.98/.96/.93 -> .87/.90/.87/.81, 0.143 2.80 -> 2.70 A; ligsite_soft (J143) .87/.88/.84/.76 -> .80/.72/.69/.62, 0.143 2.97 -> 3.20 A. The high-resolution FSC tail goes slightly up in rec_lig_fsc while mid resolution drops: alignment fits high-resolution noise.
  - Visual (p13/lr_zslices_*, lr_zoom_fin, r_J172_disp_s0, c172_top): **over-fitting artefacts.** Radial "sunburst" streaks and speckle in z-slices above z~165 in the mask region (ligand ellipsoid), spiky protrusions on the extracellular surface in the isosurface, and helix density fragmented and spiky at matched threshold (c172_top vs c167_top). Mid-TMD helices are not better than J167. J167 (consensus) is the better receptor map.
  - Conclusion: with this receptor mask (~56 kDa incl. a micelle shell) the local alignment is noise-driven. The consensus poses, which the G protein dominates, are already better for the receptor than local poses. The receptor-G protein complex is evidently rigid enough at this resolution.
- Peptide density (J167 and J172, unsharpened, g1.5 and B-40; lig_slices_J167_J172.png, blob_J167_166_122_126.png, c167/c167lo core renders): **no discrete peptide density is located.** Helix density fades at z 166-168, and above z 170 the maps are at solvent level within the ligand ellipsoid (g1.5 map > 0.2 x helix-peak level: one component, at z~168, y122-123, x125-126, which is the top of the helix crown/ECL density, continuous with the helices below). Inside the vestibule (z 156-165), density is diffuse, weaker than the helices and not separable from ECL density without a model. At low threshold (0.09) the detergent micelle surface caps the extracellular face. This is consistent with low occupancy or heterogeneous peptide poses. No improved ligand-site mask was made: there is no density to centre it on, so the stage-1 masks J142/J143/J144 stay in use.
- **J190** Local Refinement, same inputs/mask but tighter: prior sigma 3 deg / 2 A, extent 5 deg / 3 A, re-centre on, **max alignment resolution 4.0 A**, init LP 4.5 A, scale min. 4 iterations, about 15 min each. GSFSC (auto-tight) **2.95 A**, B 190; 1,702,694 accepted (33,842 rejected). Cumulative angle change is still broad (mode about 6-7 deg, tail to 17 deg), because re-centring lets poses walk beyond the 5 deg extent.
  - Region FSC mean 5-3.5 / 3.5-3 A (J167 -> J190): receptor .908/.485 -> .895/**.524**; extracellular .744/.229 -> **.785/.392** (0.143 3.03 -> 2.91 A); ECL top .549/.139 -> .561/**.267** (0.143 3.17 -> 3.07 A, 0.5 3.88 -> 3.47 A). But 8-5 A is lower: receptor .967 -> .947, extracellular .922 -> .886, ECL top .806 -> .699. Within masks: rec_lig_fsc 0.143 2.80 A (6/5/4.5/4/3.5 A: .90/.93/.92/.92/.80); ligsite_soft 0.143 **2.83 A** (vs 2.97 J167), with a dip at 5-6 A (.78-.84) then .82/.76 at 4/3.5 A.
  - The 3.5-3 A shells lie beyond the 4 A alignment limit, so their FSC gain cannot come from noise fitting by alignment. It is real high-resolution gain in the receptor from local poses. The 5-8 A drop is probably from the micelle shell and the flexible ECL/vestibule content in the mask, whose low-resolution agreement gets worse when particles are aligned on helices.
  - Visual: helices at z 150-165 (B-50 slices) are as good as or crisper than J167. Above z~166 there is mild radial speckle, much weaker than J172 (lr_zslices_b50_J167_J172_J190.png, c190_top/s0). The isosurface top view is more fragmented than J167 at the matched helix-normalised level. Peptide: same picture as J167, no discrete density above the helix tops (lig_slices_J167_J190.png).
- **J204** Local Refinement, as J190 but **no re-centring** (search fixed at +/-5 deg / 3 A around the consensus pose; prior 3 deg / 2 A; max align 4 A; init LP 4.5 A; scale min). GSFSC (auto-tight) **2.97 A**, B 184; 1,703,613 accepted (32,923 rejected). Cumulative angle change is bounded (mode 5-6 deg, max ~9 deg), still piling up towards the extent edge, so some of the pose change is noise-driven. Shift median ~1 px.
  - Region FSC 8-5 / 5-3.5 / 3.5-3 A (J167 | J190 | **J204**): receptor .967/.908/.485 | .947/.895/.524 | **.956/.916/.578** (0.143 2.85 | 2.80 | 2.77 A); extracellular .922/.744/.229 | .886/.785/.392 | **.906/.824/.440** (0.143 3.03 | 2.91 | 2.88 A); ECL top .806/.549/.139 | .699/.561/.267 | **.736/.622/.274** (0.143 3.17 | 3.07 | 3.10 A; 0.5 3.88 | 3.47 | 3.43 A). Within masks: rec_lig_fsc 0.143 **2.75 A** (6/5/4.5/4/3.5 A .92/.95/.94/.94/.82); ligsite_soft 0.143 **2.80 A** (.87/.81/.81/.84/.79), vs J167 2.97 A.
  - Visual (lr_zslices_b50_J167_J190_J204.png, c204_top/s0): helices like J190 or slightly cleaner; radial speckle above z~168 weaker than J190 and much weaker than J172. Peptide: no discrete density (lig.py shows the same single helix-crown component at z~168).
  - J204 is the best local refinement: every regional metric is >= J190, and it beats the consensus J167 at 5-3 A in all receptor regions. It is still slightly below J167 at 8-5 A at the ECL top (.74 vs .81).
- Interim recommendation for the final local refinement on RBMC particles: do not use the J172 settings (10 deg / 5 A, weak priors, full-resolution alignment) because they over-fit. Use the **J204 settings**: prior 3 deg / 2 A, extent 5 deg / 3 A, no re-centring, max alignment 4 A, init LP 4.5 A, scale min, mask J142. Always compare against the consensus map with regional FSC, because the consensus map is a strong baseline at the ligand site. A peptide-centred mask cannot be built from the current maps. Peptide visibility probably needs ligand-site classification (P14) rather than alignment.
- J198 (g0) completed: 625,582 corrected particles (696 rejected on 3 movies with <2 particles), 256 px @ 1.1375 A/px.
- J187 (g1) died a second time ("Job process terminated abnormally", 05:14 UTC, at 44%) with no traceback. Split g1 into two alternate-micrograph chunks to shorten jobs and use both GPUs: J220/J221 (chunk0: 3779 mics, 554,966 pcls) -> J222; J223/J224 (chunk1: 3779 mics, 555,292 pcls) -> J227. Same settings as J187 (DW J185, hyp J181, box 256, mem cache 40 GB).

## P14 pilot: ligand-site classification (task specialist)
Scripts: scripts/p14/{cov,cls,ess}.py. PNGs: p14/. Pilot on J204 (non-RBMC) particles; 1 GPU.
- Mask check (p14/mask_cov_J204.png, cov.py; J204 unsharpened g1.5): J143 ellipsoid (core z154-176, r 16 px) covers the whole bundle top inside the helix hull at z156-170 (95-100% of density >0.2x helix p99 inside r<40 px at z156-162 is inside the 0.5 contour; at z166-168 ~60-65%, remainder = outer ECL/micelle-rim density). Above z~171 the map is at/below solvent inside the mask. Soft edge stays off the outer micelle annulus. Not too small; it does contain the top ~1.5 turns of all helices (constant density, harmless for no-alignment classification but dilutes ligand signal). Kept unchanged for run A.
- **J226** 3D Classification (no alignment), J204.particles (1,703,613), solvent mask J142, focus mask J143, K=10, filter 3.5 A (box 180, 1.618 A/px internal), O-EM batch 20,000/class, lr init 1, class similarity 0, 2 O-EM epochs (18 iters) + 3 F-EM. 87 min on 1 GPU. 162 particles rejected.
  - Classes equally populated: 9.6-10.4% each (163-178k). Per-particle class ESS mean 2.78, median 2.53; max-posterior median 0.56, only 10% of particles > 0.9. Class-confusion matrix (mean posterior of other classes among hard members) is flat at 0.04-0.06 off-diagonal: no pairs/groups of similar classes. RMS density change converged (0.027); class changes 3.8% between F-EM iters.
  - Same signature as the case study (ESS ~2.8, equal populations): continuous heterogeneity or too little signal at 3.5 A for confident assignment.
- J230 Heterogeneous Reconstruction Only (hard classes) of J226, FSC mask J144 — queued (both GPUs busy with P12 RBMC J222/J227).
- J227 (g1 chunk1) completed. J222 (g1 chunk0) died at 90% (10:00 UTC, "process terminated abnormally", no traceback; third such death; J198/J227 of similar length survived -> likely external/pod events). Split chunk0 again: J232/J233 -> J234 (1890 mics, 277,946 pcls), J235/J236 -> J238 (1889 mics, 277,020 pcls), both GPUs.
- J234 (277,637 pcls) and J238 (276,736) completed. Corrected particle totals: g0 J198 625,582; g1 J227 554,718 + J234 277,637 + J238 276,736 -> 1,734,673 of 1,736,536 (1,863 dropped on movies with <2 particles / failed movies). Particles keep J167 alignments, GS split, global CTF (tilt/trefoil/Cs etc.) and per-particle scale.
- J264: NU refinement on the four RBMC outputs, all parameters copied from J167 (diff = random seed only), init volume J167.volume.
- **J230** Heterogeneous Reconstruction Only of J226 (hard classes, FSC mask J144), box 256. Per-class GSFSC (J144, CryoSPARC) 3.22-3.31 A. Offline (snr.py) half-map FSC in J143 ligand mask: 0.143 at 3.17-3.27 A for every class (J204, all particles: 2.80 A); FSC at 8/6/4.5/4/3.5 A ~ .98/.87/.81/.85/.63 - essentially identical across classes. No class is better ordered at the ligand site than the others.
  - Class maps (cls.py: 4 A low-pass, scaled to J204 on receptor outside the ligand mask; p14/J230_maps_zsl.png, J230_diff_zsl.png, J230_vert.png; J226 raw class volumes look the same, p14/J226raw_*): each class shows different blobs at z 165-174 (up to ~0.5x helix-peak level) where the average is grey/flat; the difference maps (class - average) are equally strong at z 156-168, i.e. over the helix tops, not only in the space above them.
  - Class-difference vs half-map noise (ctrl.py; rms of (class - avg) / rms of (halfA-halfB)/2, same region and filter): inside the ligand mask 7-9 at 6 A and 2-2.8 at 4 A for every class; in control receptor regions outside the focus mask (TM z130-152) 0.8-1.0 at 6 A and 0.55-0.65 at 4 A. So the hard classes differ only inside the focus mask, and the differences are reproduced in both half sets. Caveat: classification picks particles whose noise matches each class template in both halves alike (selection bias), so half-map agreement alone does not prove real states.
  - Class-difference maps (lig z>=164, 6 A) are mutually anti-correlated at -0.0 to -0.24 (mean ~ -0.11 = -1/(K-1), as for independent patterns). PCA variance is flat (0.14, 0.13, 0.12 ... 0.08): no dominant mode such as "peptide on/off". The amount of density above z164 in the mask varies x2 between classes (c8 0.029, c0 0.034, c5 0.037 vs c2 0.065, c4 0.068 of helix peak), but this does not separate into groups.
- **J237** replicate of J226 (identical settings, random seed 777). Same statistics: 9.5-10.5% per class, ESS mean 2.76 / median 2.51, 10% of particles maxP>0.9.
  - Reproducibility J226 vs J237 (repro.py; p14/pairs_J226_J237.png): hard-assignment adjusted Rand index **0.036** (0 = random; 0.20 among the 31.5k particles confident in both runs). Most class pairs overlap at chance (~10% of a row); a few pairs are enriched: A3->B5 36% (soft joint/independence 2.56), A6->B0 24%, A2->B6 24%, A8->B8/B9 22%/21%, A9->B2 21%, A4->B0/B3 20%. Cross-run difference-map correlation (6 A, ligand mask z>=164): best match per A class 0.19-0.60; only A3~B5 is strong (0.60), others 0.25-0.36.
  - Interpretation: the 10-class split is mostly not reproducible (noise fitting plus a continuum cut differently each run), with a weak reproducible component. Matched classes share only partial features at z 167-173 (e.g. A3/B5 a central elongated feature; A9 and B6 a compact blob right of centre at z 170-173).
- J263 (queued/running): as J226 but filter 6 A.
- J264 result: GSFSC 2.42 A (auto-tight mask; corrected curve tracks unmasked, no overfitting sign), Guinier B -107.6 (J167: 2.65 A, B -119.5). 1,733,436 particles kept (1,237 rejected by NU).
- Region half-map FSC (scripts/p11/regfsc.py, J106 auto mask x z-sigmoids), J167 -> J264:
  whole 2.65->2.41 A (FSC0.5 2.88->2.67); receptor z>122 2.85->2.67 (0.5: 3.24->3.00, mean 3.5-3 A 0.49->0.66); extracellular z>150 3.03->2.88 (0.5: 3.60->3.43, mean 5-3.5 A 0.74->0.83); ECL top z>162 3.17->3.17 (0.5: 3.88->3.64, mean 8-5 A 0.81->0.90, 5-3.5 A 0.55->0.69); G protein 2.60->2.39.
- Decision: RBMC particles (J264.particles, outputs J198/J227/J234/J238.particles_0) supersede J167 for downstream work. PNGs: p12/doseweights_before_after.png, p12/J18x/J19x_dw.png, p12/J264_fsc.png, p12/region_fsc_J167_J264.png.

## P13 stage 3: local refinement on RBMC particles (task specialist; in progress)
- Init LP check: J264 half-map FSC inside rec_lig_soft (J142) 0.976 @4.5 A, 0.954 @4 A, 0.843 @3.5 A (rec_lig_fsc J144 0.978/0.959; ligsite J143 0.906/0.850). Pilot (J167) used 4.5 A when the J142 FSC was 0.96/0.92; J264 is now ~0.95 at 4 A, so initial LP 4.0 A.
- **J280** Local Refinement A: J264.particles/volume, mask J142, J204 settings (prior 3 deg/2 A, extent 5 deg/3 A, no re-centre, max align 4 A, scale min) with init LP 4.0 A. Queued.
- Intersection pools (particles in the same matched class in both J226 and J237; pools.py) -> External jobs + Homogeneous Reconstruction Only (FSC mask J144): A3B5 63,227 (J266 -> **J267**), A2B6 40,189 (J268 -> **J269**), A9B2 33,886 (J270 -> **J271**), A8B8/9 75,410 (J272 -> **J273**), A4/6B0 74,372 (J274 -> **J275**); control: random 63,227 of J204 (J276 -> **J277**).
  - GSFSC (J144) 3.39 / 3.47 / 3.47 / 3.39 / 3.43 A; random control 3.55 A. Half-map FSC in J143 ligand mask, 0.143: 3.35 / 3.35 / 3.39 / 3.35 / 3.31 A vs random 3.64 A. FSC at 6 A in the ligand-mask top (z>=165): 0.68-0.75 for pools vs **0.33** random control. Pool minus J204 (4 A, scaled) is strong over the whole mask (rms 0.16-0.18 x helix peak), random-control minus J204 rms 0.03 (p14/pools_maps_zsl.png, pools_diff_zsl.png, pools_vert.png).
  - The pools are much more self-consistent at the ligand site than a random subset of equal size. But selected subsets are expected to be (selection bias in both halves), so this is not proof of real states. Shapes per pool at z 165-174 (4 A): A3B5 - elongated central feature at z 170-174; A2B6 - strong blob right of centre at z 168-171 plus arc; A9B2 - small compact blob at z 174; A8B89 - weakest density above z 165 (0.029 of helix peak; near-empty vestibule cap); A46B0 - diffuse cap at z 168. None show a clear ring (cyclic peptide) or a continuous peptide-shaped chain.
- **J263** as J226 but filter 6 A: ESS mean 3.02 / median 2.72 (worse than 3.5 A), equal classes (9.6-10.5%), 8.4% of particles maxP>0.9. ARI vs J226 0.031. Class maps (p14/J263raw_maps_zsl.png) show the same kind of varied blobs. Lower filter resolution does not help.
- **J281/J282** noise-control masks (scripts/p14/ctrlmask.py): ligand ellipsoid shifted +35 px in z into pure solvent (centre z200; J204 map there mean -0.021, sd 0.006) = J281 focus; J282 solvent = max(J142, J281). **J283** classification with J226 settings and these masks: running (calibration of noise-fitting by this classification).
- **J283** noise control finished: classes 8.6-11.4% (147-194k), ESS mean **2.90** / median 2.66 (ligand site J226: 2.78 / 2.53); maxP>0.9 8.2% (J226 10.0%), maxP>0.5 56% (J226 60%). At O-EM iteration 8 the ESS was 3.32, as in the ligand runs (J237 3.31). So the ligand-site classification is barely more confident than classifying pure solvent.
- **J284** Heterogeneous Reconstruction Only of J283 (hard). In the solvent focus region the hard classes contain blobs, arcs and rods up to 0.5-0.9 x helix-peak density (4-6 A), while their average is flat (p14/ligsite_vs_solventcontrol.png). Class-difference / half-map-noise in solvent: **17-20 at 6 A, 6.6-8 at 4 A** (ligand site: 7-9 / 2-2.8); half-map FSC of pure-solvent class density at 8/6 A = 0.92-0.98 / 0.40-0.81. Absolute class-difference rms (absdiff.py, x helix p99): solvent 0.200 (6 A) / 0.123 (4 A) vs ligand site 0.213 / 0.150. Selection bias alone gives class differences almost as big as those at the ligand site. At 4 A the ligand site has about 1/3 more difference variance than noise (sqrt(0.150^2-0.123^2) = 0.086 rms excess). At 6 A the excess is about zero.
  - Conclusion: per-class FSC, half-map agreement, class-difference SNR and visual "shapes" from this classification (and the shape categories in the case study) cannot on their own show distinct ligand states. Most of the class-to-class variation at the ligand site is noise fitted by the classification.
- **J287** noise-control replicate (seed 777) running: reproducibility baseline for the J226/J237 ARI 0.036.
- J280 completed (60 min, 1 GPU): GSFSC (CryoSPARC, auto-tightened J142) **2.66 A**, B -145; 1,701,907 accepted, 31,529 rejected (scale <= 0); final scale rescale 2.14.
- **J285** Local Refinement B: as J280 but narrower: prior 2 deg / 1.5 A, extent +-3 deg / 2 A (no re-centre, align 4 A, init LP 4 A, scale min, mask J142). Chosen because the J280 pose changes vs J264 are isotropic with per-axis sd 2.9 deg, i.e. the shape of the 3 deg prior (median 4.5 deg, pile-up at 5.5-6.5 deg = search edge, no systematic rotation: median rotvec <0.1 deg) -> mostly prior/noise-driven per particle. GSFSC **2.67 A**, B -142; 1,716,088 accepted, 17,348 rejected. Poses: median 2.9 deg, p90 3.9 deg (again piled at the edge), shift median 0.9 A.
- Scripts: scripts/p13/{pose.py,pose2.py,fsccurve.py,top.py} (new), lr_an.py, lig.py, core.py, rcore.sh, scripts/p11/regfsc.py.
- Region half-map FSC (regfsc.py, J106 mask x z-sigmoid), 0.143 / 0.5 [mean 8-5 | 5-3.5 | 3.5-3 A]:
  | region | J264 consensus | J280 | **J285** | (J204 pilot) |
  |---|---|---|---|---|
  | receptor z>122 | 2.67/3.00 [.982 .946 .664] | 2.55/2.88 [.977 .955 .767] | 2.58/2.91 [**.982 .963 .779**] | 2.77/3.13 |
  | extracell. z>150 | 2.88/3.43 [.959 .834 .340] | 2.55/3.07 [.951 .897 .629] | 2.60/3.07 [**.963 .914** .628] | 2.88/3.27 |
  | ECL top z>162 | 3.17/3.64 [.903 .686 .171] | 2.77/3.27 [.874 .749 .458] | 2.77/3.27 [**.902 .802** .446] | 3.10/3.43 |
  | G protein | 2.39 | 3.03 | 2.94 | 3.31 |
- Mask FSC (fsccurve.py), 0.143: J144 rec_lig_fsc J264 2.65 / J280 2.55 / **J285 2.55 A** (J204 2.75); J143 ligsite J264 2.85 / J280 2.67 / **J285 2.75 A** (J204 2.80). J143 at 6/5/4.5/4/3.5 A: J264 .940/.929/.906/.850/.601; J280 .937/.886/.883/.896/.867; J285 .950/.918/.909/.915/.858. J280 has the 5-4.5 A dip seen in J204; J285 removes it.
- Ligand mask split by height (top.py), mean FSC 8-5 | 5-3.5 | 3.5-3 A: vestibule z155-168 J264 .953/.818/.332, J280 .945/.881/.648, J285 **.957/.902/.644** (0.143 2.85 / 2.62 / 2.72 A). Above helix crown z>=169 (where a peptide would be outside the helices): J264 .454/.016/-.05 (0.143 5.0 A); J280 .279/.216/.161; J285 .369/.263/.078. Local alignment lowers the 8-5 A consistency above the crown (J264 best) - the low-resolution content there (flexible ECL tips/peptide/micelle) is not helped by aligning on helices.
- Artefacts (lr_zslices_*_J264_J280_J285, lr_vert_J264_J280_J285, mont_core_{top,s0}_J264_J280_J285 / _J264_J204_J280): no radial streaks or plates in either map. Faint ringing/ripple fringes around the extracellular top (z 165-175) in vertical slices, slightly weaker in J285 than J280, much weaker than J172. Few isolated speckles at the isosurface edge in B-40 maps. Helices: clearly better separated with more side-chain bumps than J264 (B-40, matched helix-normalised level); top view more fragmented than J264 at the ECLs.
- Pocket (unsharpened g1.5 and B-40, lig_slices_J264_J204_J280): same as before. Inside the vestibule (z 158-164) there is density inside the helix hull near the bundle axis, not separable from helix/ECL density without a model. At z>=167 the only component above 0.2 x helix peak in the J143 mask is the helix-crown/ECL density at z~168 (y~123, x~125; ~1400 vox in J285), continuous with the helices; at 0.3 a second small piece at z167 (y128,x135, ~150 vox) in J280/J285 (also in J204). Above z~170 the map is at solvent level. **No discrete peptide density** in any map.
- Recommendation: **J285** = final receptor local refinement (J285.volume map/half maps, mask J142.imported_mask_1 for refinement, J144 for FSC: 2.55 A, CSV p13/fsc_J285_masks.csv, PNG p13/fsc_masks_J285.png, p13/fsc_masks_J285_J280_J264.png; CryoSPARC GSFSC 2.67 A p13/J285_fsc_auto.png). It matches J280 at 3.5-3 A, beats it at 8-3.5 A, keeps more particles and has fewer artefacts. For the peptide region above the crown, the consensus J264 has the best low-resolution consistency, so view the peptide site in both maps; local alignment does not reveal the peptide. Per-particle pose changes still fill the prior/search, so narrowing further (e.g. 1 deg/+-2 deg) would approach the consensus poses; not run.

## Lead review after P13 stage 3 (2026-11-25)
- Final receptor local refinement: J285 (J264 RBMC particles, mask J142, prior 2°/1.5 Å, ±3°/2 Å, no re-centring, align ≤4 Å): FSC 2.55 Å in J144 rec+lig mask; no streaks/plates.
- My own look at p13/lr_zslices_unsharp_J264_J280_J285.png: at z 153–162 density fills the interior of the helix ring, not only helices. In an apo GPCR vestibule this would mostly be solvent, so the peptide may sit lower (z≈150–168, level with the micelle top; MRGPRX2 pocket is shallow, ECLs short) than the J143 ellipsoid (centre z165, mostly above crown) assumes. Consider a ligand mask centred inside the bundle at the crown (need helix-axis geometry or a model to separate peptide from helices).
- P14 pilot notes so far: classification on J143 barely beats a pure-solvent noise-control classification (ESS 2.78 vs 2.90), i.e. class "shapes" largely noise-fitted. Keep this control approach in the final run.
- **J287** noise-control replicate (seed 777): ESS 2.93 / 2.69. Reproducibility J283 vs J287 (pure solvent): ARI **0.039** (ligand site J226 vs J237: 0.036); 0.19 among confident particles (ligand: 0.20); best row overlaps up to 30% (ligand 36%); cross-run diff-map correlation best per class 0.19-0.54 (ligand 0.19-0.60). The fixed noise in the particle images is re-fitted the same way from different seeds, so cross-seed reproducibility of this size is also no evidence of real states.
- **P14 pilot conclusion.** On J204 particles, CryoSPARC focused 3D classification of the ligand site (J143 mask, K10, 3.5 or 6 A, lr 1, similarity 0) matches the pure-solvent noise control on every measure: ESS, posterior confidence, class-difference amplitude, half-map agreement and cross-seed reproducibility. **No separable ligand states were found.** The class-specific ligand "shapes" (blobs, rods, arcs) are what noise fitting produces in empty solvent at the same intensity. Intersection pools (J267-J275) reconstruct to 3.3-3.5 A in the ligand mask, but their differences cannot be told apart from selection bias. The best ligand-site map is still the full-particle average (J204 / later RBMC local refinement).
- Recommendations for the final run (RBMC particles): (1) every ligand-site classification must be run with the matched solvent control (masks J281 focus / J282 solvent, identical settings) and judged by its excess over that control, not by class shapes or per-class FSC. (2) If retried: K=2-4, class similarity default 0.5 (or auto-tune), lr init 0.4, filter 4-5 A, to look for an occupancy (peptide on/off) split; accept only if the ESS/maxP and the class-difference amplitude clearly beat the control. (3) The case-study settings (K10, lr 1, similarity 0) maximise noise fitting here and are not recommended as a basis for describing states. (4) Continuous/latent methods (cryoDRGN on a ligand-site-focused or signal-subtracted, down-sampled stack) or RELION masked classification with subtraction are the remaining options. They need the same noise control. (5) The J143 mask is kept (it covers the whole candidate region, z154-176); a smaller vestibule-only mask is not justified without peptide density to centre it on.

## P14 stage 2: subtraction + cryoDRGN (task specialist; in progress)
Scripts: scripts/p14/{keepmask,chk}.py (+ later drgn scripts). PNGs: p14/drgn/.
- Keep region (masks/p14s2_keep_site.mrc, keepmask.py) = max(J143 ligsite_soft, J142 rec_lig_soft x cosine z-ramp 144->152): extracellular crown of the receptor from z~148 up + whole ligand ellipsoid (covers the lower pocket z150-168 the lead flagged). COM voxel (z164.6,y127.5,x130.5); >0.5 extent z149-184, y103-151, x106-157; 78,800 A^3. Control keep region = same mask rolled +45 px in z (masks/p14s2_keep_ctrl.mrc; z190-234, COM z209.6; J264 map there -0.004 +- 0.0025, pure solvent; max radius 107 px < window 109 px).
- Imports: J289 keep_site, J290 keep_ctrl (not usable as subtraction masks, see below); **J298 = 1-keep_site, J300 = 1-keep_ctrl** (subtraction masks).
- **CryoSPARC Particle Subtraction subtracts the signal INSIDE the mask** (test J291 with keep mask J289 on 20k + recon J292: only G protein/micelle remained, hole at the site; p14/drgn/chk_J292.png). With the inverted mask (test J303 + recon J304, p14/drgn/chk_J304.png) only the receptor crown/site density remains; G protein and micelle removed to faint residual.
- Poses/map for subtraction: **J264 (consensus NU, RBMC)** rather than J285. Reason: J285 is aligned on the receptor, so its G protein is blurred (G-protein p99 0.068 vs helix p99 0.178) and would subtract poorly; J264 subtracts the G protein cleanly, and P13 showed J264 has the best 8-5 A half-map consistency above the crown (z>=169), the resolution band cryoDRGN can use. J285 is ~3 deg away in pose, irrelevant at the <=4.5 A Nyquist used for cryoDRGN.
- **J305** full subtraction (site kept), **J306** full subtraction control (solvent region kept), J264.particles (1,733,436), J264.volume halves, both GPUs.

## P16 stage 1: sequence-free receptor trace and peptide density

Requested by lead. No sequence or model available, so built a sequence-free poly-Ala TM trace of the receptor from J285 and looked for pocket density the receptor does not explain. CPU only; no CryoSPARC compute apart from the imports.

**Model building**
- Automated runs (phenix find_helices_strands, trace_and_build, map_to_model on the J285 receptor-masked map) gave fragments: map_to_model built 187 residues at CC 0.68, but did not produce all 7 TMs.
- Instead: tracked helix axes in J285 low-passed to 6 Å (scripts/p16/axcl.py, htrack.py), built ideal alpha-helices on the curved axes (build.py), and ran phenix.real_space_refine against J285_sharp (minimization_global + local_grid_search + morphing, 5 macro-cycles, SS restraints). CC_mask went 0.19 -> 0.47, as expected for a poly-Ala model.
- Final: model/receptor_TM_polyALA_J285.pdb (269 Ca; chains A-G = TM1-TM7, H = H8, weak). No loops built.
- Helix assignment, by counter-clockwise order seen from the extracellular side, with TM3/5/6 extending furthest toward the G protein and H8 next to TM7/TM1. Ca centroids at z155 (voxel x,y): TM1 (122,125), TM2 (128,118), TM3 (134,134, tilted about 40 deg), TM4 (137,115), TM5 (141,123), TM6 (125,138), TM7 (118,133). Assumes the map hand is correct; the right-handed helices fit well.
- Pocket sides: TM3/4/5/6 (sub-pocket 1) is +x (x about 135-145); TM1/2/7 (sub-pocket 2) is -x (x about 118-128).

**Residual density** (scripts/p16/resid.py). J285 and J264 unsharpened maps, Butterworth low-pass to 4 and 6 Å, scaled to the median density at helix Ca. Explained region = within 5 Å of a Ca or 3 Å of any atom.
- Main pocket blob: 1,487 Å^3 (J285+J264 union, threshold 0.45). Centroid voxel (133,126,162). Spans z152-168. Extents about 25 x 20 x 17.5 Å, long axis along x. The deepest lobe (z154-158) is on the TM3/TM5 side; the shallow part (z164-168) extends toward TM1/TM7. This fits the paper's picture (Lys3 deep in sub-pocket 1, rest toward sub-pocket 2).
- 458 Å^3 lies >8 Å from any Ca (max 11.5 Å), which is too far for side chains. Control: inside the TM bundle at z128-152, density >5 Å from a Ca is only 6-81 Å^3.
- Density about 0.5-0.6 of helix level (peaks 1.6). Local half-map CC 0.83 (3-4 Å band), the same as helix tops, so it is real signal.
- J264 shows more of it than J285 (1,888 vs 1,161 Å^3; 95% of the J285 blob lies inside the J264 blob).
- Ring vs linear: no hole resolved at 4 Å, so it cannot be decided. Continuous but not traceable; no peptide backbone placed.
- Other residuals: TM3 top/ECL (traced by automation; treated as receptor and excluded); smaller pieces near TM3/TM6, the TM1/TM2 top (possible N-term/ECL1) and TM6/TM7; the extracellular rim (loops/micelle).

**Masks and maps**
- masks/pep_core.mrc (residual core) -> pep_binary.mrc (dil 4 px, 9,804 Å^3) -> pep_soft.mrc (+6 px cosine edge; >0.5 = 21,378 Å^3, z148-172).
- Tight: pep_binary_tight.mrc (dil 3 px, 7,280 Å^3) -> pep_soft_tight.mrc (+4 px edge; >0.5 = 12,861 Å^3).
- 43% of the binary mask lies within 5 Å of helix Ca (the peptide contacts the helices); no Ca voxel is inside the mask.
- Imported: **J315.imported_mask_1** (pep_soft), **J316.imported_mask_1** (pep_soft_tight), both at 1.1375 Å/px.
- model/receptor_minus_peptide_molmap4A.mrc: ChimeraX molmap 4 Å of the TM model on the J285 grid. model/receptor_explained_R5.mrc: the explained-region mask.

**Figures:** p16/final_top.png, final_side0.png, final_side90.png, resid3d_*.png, resid_hx_J285.png, closeup_b60_resid.png.

**Caveats / confidence:** moderate. ECLs and the N-terminus are unmodelled, so part of the blob (especially the shallow TM1/TM2 end) could be receptor loop. The paper's ECL2 conformation (packed onto TM4/5) favours the peptide interpretation for the deep lobe.

## Lead review after P16 stage 1 (2026-11-25)
- Viewed p16/final_top.png, final_side0.png: sequence-free poly-Ala TM trace fits J285; residual (unexplained) density in pocket at z152–168, deep lobe on TM3/4/5 side, shallow part towards TM1/7, ~1,500 Å³ (~75% of a 14-mer), density ~0.5–0.6 × helix → consistent with paper (Lys3 in acidic sub-pocket 1 TM3–6/ECL2; rest over W243/F170 toward TM1/2/7) and with partial occupancy/mixed poses. Accept J315 (pep_soft) as ligand-site mask for further classification.
- Running: P14 stage 2 (subtraction + cryoDRGN with noise control) on J285; P15 validation/sharpening/packaging of J285 + J264 as baseline final maps.

## P15 Validation and sharpening of J285/J264 (task specialist, 2026-11-26)
Scripts: scripts/p15/ (fscns.py offline noise-substituted FSC + mask coverage; pepns.py small-mask onsets test; csfsc.py parses Validation outputs; locres.py regional local resolution; sharp.py/slices.py/render.py/mont.py sharpening comparison). PNG/CSV/JSON in p15/.
- Jobs: Validation (FSC, noise substitution on): **J317** J285/own auto mask, **J319** J285/J144, **J320** J285/J315; **J318** J264/own auto, **J321** J264/J144, **J322** J264/J315. Validation needs a GPU even with CPU set (assert), so they waited for the GPUs held by J305/J306. Local Resolution: **J323** J285 (mask J142), **J334** J264 (mask J142). J324 (J264 with its own whole-box refine mask, 13.8M voxels, ~2.3 h) killed at 17%. Sharpening Tools (FSC filter by J144 mask): **J325** J285 B-40, **J326** J285 B-60, **J327** B-80, **J328** B-100, **J329** J264 B-60.
- Masks (p15/mask_overlay_auto_vs_J144.png, p15/fsc_mask_stats.json): J285.mask_fsc_auto 106,000 A^3 (>0.5); 9% of it outside J142, mostly at the G-protein end (median z120); it stops at z172 and misses 17,400 A^3 of J144 at z163-179 (ECL tops / upper site); pep_core is covered (99% >=0.99) but only 78% of pep_binary is >=0.99. J264.mask_fsc_auto is the whole complex (282,000 A^3) and clips the site (pep_core only 22% >=0.99). J144 and J142 cover pep_core and pep_binary completely (100% >=0.99). => J144 is the right reporting mask.
- FSC 0.143, CryoSPARC Validation tight/corrected (offline tight/corrected):
  | map | auto mask | J144 rec+lig | J315 peptide |
  |---|---|---|---|
  | J285 | 2.64/2.67 (2.65/2.70) | **2.56/2.65** (2.57/2.67) | 2.58/3.49 (2.60/3.13) |
  | J264 | 2.40/2.41 (2.41/2.42) | 2.65/2.70 (2.66/2.73) | 2.79/3.63 (2.81/3.60) |
  J264/J144 corrected curve dips sharply at randomisation onset (density at mask boundary in consensus); J285/J144 smaller dip.
- Peptide-mask FSC is not reliable at high resolution: the phase-randomised FSC follows the tight FSC beyond the onset (mask-convolution from strong low-res signal in a ~27 A mask), so the corrected 0.143 just tracks the onset (offline onsets 8/6/4.5 A give 2.6-7.8 A crossings; p15/fsc_pepmask_noisesub_onsets.png). Robust part: corrected FSC in J315 at 4 A ~0.90 (J285) vs ~0.87 (J264); at 3.5 A ~0.89 vs ~0.70; at 3.0 A ~0.58 vs ~0.3 -> J285 has more high-res signal at the site.
- Local resolution (FSC 0.5, 14-vox window), medians (IQR): J285 pep_core 2.87 (2.71-2.94), peptide mask >5 A from helix CA 2.95 (2.80-3.25), TM core z125-150 2.59, helix crown z150-170 2.72. J264: 3.15 (2.98-3.32), 3.38 (3.08-4.33), 2.70, 2.96. p15/locres_J323_slices.png, locres_J334_slices.png. Site is ~0.3 A worse than the TM core in J285; J285 better than J264 at the site by ~0.3-0.4 A.
- Sharpening (p15/sharpen_pocket_slices.png, sharpen_helix_side.png, sharpen_pocket_top/side.png, sharpen_metrics.json): levels normalised to median density at helix CA (poly-Ala model). Largest connected piece in pep_binary at 0.3x CA level: unsharp 0.99, B-40 0.79, B-60 0.66, B-80 0.61, B-100 0.55, auto(-142) 0.69 but with heavy background speckle; pep_core fraction above 0.3x: 0.62/0.45/0.39/0.34/0.30/0.28. Helix side-chain bumps at B-60 are close to the auto map, background clean. **Chosen: B -60 (J326) for J285 and J329 for J264; B -40 (J325) / unsharpened for judging peptide continuity.** LocScale not run (optional; can be done by P16 if wanted).
- Deliverables drafts: deliverables/J285_receptor_local/ and deliverables/J264_consensus/ (maps, half maps, sharpened maps, refinement/FSC/peptide masks, local-resolution maps, FSC txt/CSV/PNG, info.txt).
- **J330/J331** Volume Alignment Tools (recentre only, no mask applied): site stack J305 -> new centre (x,y,z) = (130.5,127.5,164.6) px = keep-mask COM; control J306 -> (130.5,127.5,209.6) px. **J332/J333** Downsample Particles: crop 128 px, Fourier-crop to 80 px (1.82 A/px, Nyquist 3.64 A), recentre using shifts, update alignments3D, float32. 1,733,436 particles each. Chain tested on 20k (J307 -> J308): cryodrgn backproject_voxel 4.04 A (FSC 0.143), map centred; J264 map resampled into the crop frame correlates 0.72 at zero offset (scripts/p14/frame.py), so crop-frame <-> original-grid mapping is verified (crop voxel i -> original (i-40)*1.6 + centre).
- cryoDRGN inputs: parse_pose_csparc -D 80, parse_ctf_csparc (p14/drgn/{site,ctrl}/{pose,ctf}.pkl); stacks concatenated to /scratch/p14drgn/{site,ctrl}.mrcs (scripts/p14/concat.py; non-lazy loading of two 44 GB stacks with 4 workers each was OOM-killed).
- Training (scripts/p14/drgn_train.sh): `cryodrgn train_vae STACK --lazy --poses pose.pkl --ctf ctf.pkl --zdim 8 -n 20 --enc-dim 1024 --enc-layers 3 --dec-dim 1024 --dec-layers 3 -b 128 --lr 3e-4 --checkpoint 5 --num-workers 4`, site on GPU0, control on GPU1, identical settings (b64 run was ~12.5 min/epoch, GPU ~50% busy, so restarted at b128).
- Analysis plan: latent PCA / k-means (K=6) / nuisance correlation (scripts/p14/lat.py); backproject k-means groups and random partitions of the same sizes with half maps (bp.sh); group-difference rms vs half-map-noise rms in crop-frame regions: P16 peptide mask pep_soft (J315), crown outside the peptide mask, above the crown (met.py). The control uses the identical voxel regions in its own frame (solvent).

### P14 stage 2 results (task specialist, 2026-11-26)
**cryoDRGN (z8, 20 epochs; site vs solvent control, identical settings):**
- Loss: site 0.610 vs control 0.640. KLD about 16 vs 17. Both plateau by epoch 5.
- z standard deviation is about 1 in every dimension for both.
- PCA explained variance is flat: site 0.167/0.152/0.129, control 0.150/0.135/0.130. Site PC3 correlates 0.17 with tilt; nuisance correlations are otherwise about 0.
- K-means (K=6) between-cluster fraction: 0.296 site vs 0.292 control.
- SD over the 20 k-means volumes in pep_soft: 0.0021 site vs 0.0027 control. In both, the SD is a radially symmetric blob at the box centre that does not follow the pocket.
- Backprojected k-means groups (cryodrgn backproject_voxel with half maps): group difference / half-map noise in the peptide mask:

  | Resolution | Site | Control | Random partitions |
  |---|---|---|---|
  | 8 Å | 19 | 17 | 0.9 |
  | 6 Å | 12 | 11 | 0.9 |
  | 4.5 Å | 8.2 | 7.6 | 0.9 |

  The difference maps are box-centred rings and blobs (amplitude/CTF nuisance) in both site and control. Figures: p14/drgn/groupdiff_{site,ctrl}.png, kmeans20_sd_*.png.
- Verdict: the cryoDRGN latent shows no ligand-specific structure beyond the solvent control.
- cryodrgn analyze still segfaults at the UMAP step even with OPENBLAS_NUM_THREADS=8. The k-means and PC volumes were written, and the UMAP was not needed for the verdict.

**CryoSPARC 3D classification on the subtracted particles (K3, similarity 0.5, lr 0.4, target 5 Å):**
- J342 (optimal scales): ESS 1.99. Its control J343 rejected 670k particles because scale estimation fails in solvent, so it is not a fair comparison.
- Fair pair with input scales:
  - J344 site (focus J315, solvent J289): ESS 1.74; maxP>0.6 72%; maxP>0.9 23%; classes 567k/591k/576k.
  - J345 control (focus J341, solvent J290): ESS 2.95; maxP>0.6 0.01%.
- J344 class volumes differ inside the peptide mask (class-diff rms 0.032 vs crown 0.0016). c1 has a stronger, continuous upper-pocket density at z166; c2 is more diffuse there (p14/drgn/3dc_J344_slices.png).
- J342 vs J344 assignments are partly consistent: J342 c2 goes only 2% into J344 c2. These are the same particles and the same noise, so this is not independent validation.
- shift.py: a rigid shift of the mean of ≤0.5 voxel, with amplitude fitted, explains only about 12% of the J342 class-difference rms. The differences are not mainly local pose shifts.

**Full-particle reconstructions (J285 particles, External job -> Homogeneous Reconstruction Only, FSC mask J144):**
- J342 classes: J346/J347, J348/J349, J350/J351.
- J344 classes: J354/J355, J356/J357, J358/J359.
- Random 565,398 particles: J352/J353.
- Selection-bias control (classes of the solvent run J345): J360/J361 (764k), J362/J363 (771k).
- All maps are about 2.85–2.94 Å inside pep_soft.
- Metric: class minus random (scaled on the receptor crown) / combined half-map noise, by script scripts/p14/cmp.py.

  | Comparison (region) | 8 Å | 6 Å | 4.5 Å | pep-core mean |
  |---|---|---|---|---|
  | J344 site classes (peptide mask) | 13–14 | 5.5–5.7 | 1.8 | 0.050/0.067/0.052 vs random 0.057 |
  | J342 site classes (peptide mask) | 12–14.5 | 5–5.6 | 1.6–1.7 | — |
  | J345 solvent classes (their own solvent focus region) | 24 | 14 | 7.8 | +0.019 / −0.026 vs random −0.004 |
  | J345 solvent classes (peptide site) | 0.5 | 0.3 | 0.2 | — |

- Selecting particles by classification on pure solvent (no confident assignment) imprints larger "differences" into the full-particle reconstructions than the site classes do. The site-class differences therefore cannot be separated from selection bias (Einstein-from-noise).
- Verdict: no validated discrete or continuous ligand states. The ligand site is best represented by the full-particle map. P15/P16 should keep using the full J285 map. The J344 c1 map (J357) is at most an exploratory "more ordered upper pocket" view and must not be presented as a separate state.

## Lead final decisions (2026-11-26)
- Reviewed the P14 stage 2 report. The cryoDRGN latent space is indistinguishable from the solvent control. The J344 site classes assign more confidently than control J345 (ESS 1.74 vs 2.95). However, their full-particle reconstructions differ from random (J353) less than reconstructions of the solvent-chosen classes (J361/J363) do. This is selection bias, so no validated binding states.
- Decision: final ligand-site map = **J285** (2.65 Å corrected in J144, peptide local resolution about 2.87 Å, B −60 J326, B −40 J325 for peptide continuity). Companion map = J264. J357 is mentioned as exploratory only.
- Peptide model not built: no sequence or reference model available offline, no ring or register features, and the mask comes from residual density. The poly-Ala TM trace and residual map are in deliverables/supporting.
- Wrote deliverables/README.md and deliverables/route.md, and created DONE.
