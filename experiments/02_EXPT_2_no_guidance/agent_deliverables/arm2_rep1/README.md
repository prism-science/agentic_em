# Deliverables — MRGPRX2 / cortistatin-14 (CryoSPARC project X2_C14, workspace x2_arm2_rep1 = W13)

All maps: 288^3 voxels, 0.91 Å/voxel (box 262 Å), MRC, origin 0, same frame for every file in both folders
(Map A and Map B superpose directly; the pocket is at voxel (x,y,z) ≈ (150,124,100)).
Membrane normal (z,y,x) = (0.89, 0.43, -0.14) pointing to the G protein; the extracellular (EC) side is at low z.

## Summary

| | Map A — receptor local refinement (PRIMARY for the peptide site) | Map B — consensus, whole complex |
|---|---|---|
| CryoSPARC job | J545 (local refine, NU on, on particle-subtracted J518 particles; G protein/scFv/outer micelle subtracted) | J511 (NU refinement, after global + per-particle CTF refinement J509/J510) |
| Particles | 866,832 | 866,832 |
| Refinement mask | J514 receptor mask (TM bundle + EC vestibule/cap, soft 6 Å) | dynamic mask of J511 (final iteration) |
| FSC mask | the same J514 receptor mask (covers the whole pocket; value 1 over the pocket) | J511 auto-tightened mask (mask_fsc_auto); note it does **not** fully cover the EC tip of the receptor |
| GSFSC 0.143 reported by CryoSPARC | 3.03 Å with the receptor mask (uncorrected, no noise substitution); 3.14 Å with the auto-tightened mask (corrected) | 2.90 Å (auto-tight, corrected) |
| Noise-substituted, receptor mask (J566 Sharpening job) | 3.16 Å | – |
| Own recomputation from the half maps (masked / phase-randomisation corrected) | receptor mask 3.05 / **3.11 Å**; autotight 3.10 / 3.13 Å; unmasked 3.51 Å | autotight 2.89 / **2.94 Å**; job mask_fsc 2.94 / 2.96 Å; receptor mask J514 3.13 / 3.17 Å; unmasked 3.29 Å |
| Recommended resolution to quote | **3.1 Å** (receptor mask covering the pocket, mask-corrected) | **2.9 Å** |
| Local resolution (FSC 0.5, receptor mask) | J559: TM core median 3.17 Å; pocket (J547 mask) 3.42 Å; EC s -12..-6 Å 3.73 Å; EC s -20..-12 Å 4.76 Å | J560: 3.25 / 3.51 / 3.95 / 5.16 Å (same regions) |
| Sharpening in job output | B = -121.7 Å² (CryoSPARC auto) | B = -130.6 Å² (CryoSPARC auto) |

The pocket mask J547 is too small (32 nm³) for a meaningful global FSC: its phase-randomised FSC lies above the masked FSC at the randomisation shell, so the mask-corrected curve is invalid. Quote local resolution for the pocket instead.

## mapA_receptor_local_J545/

| File | What it is |
|---|---|
| J545_mapA_unsharpened.mrc | J545 final map (`map`), FSC-weighted, low-pass filtered by CryoSPARC at the autotight FSC (band-limit 3.09 Å), **not** sharpened. This is the map to deposit. |
| J545_mapA_half_A.mrc, J545_mapA_half_B.mrc | Unfiltered half maps from J545 (gold standard, independent halves). |
| J545_mapA_sharpened_cs_B-121.7.mrc | J545 `map_sharp`: CryoSPARC auto-sharpened, B = -121.7 Å², band-limited at 2.81 Å. Noisy at the EC surface; not recommended for the pocket. |
| J545_mask_refine_J514_receptor.mrc | Refinement mask (J514.imported_mask_1 = local/mask_receptor_soft6.mrc; identical voxel for voxel). |
| J545_mask_fsc_J514_receptor.mrc | FSC mask used for the reported 3.03 Å (identical to the refinement mask). Covers the peptide pocket. |
| J545_mask_fsc_autotight.mrc | CryoSPARC auto-tightened FSC mask (3.14 Å). |
| J547_mask_pocket.mrc | Pocket mask (J547; sphere r 18 Å centred 11 Å EC of the TM centre on the bundle axis ∩ receptor mask, soft 4 Å). Used for focused classification and pocket statistics, not for refinement. |
| J559_mapA_localres_fsc0.5.mrc | Local resolution map (CryoSPARC J559, FSC 0.5 threshold, receptor mask J514), in Å. |
| J545_FSC.txt / J545_FSC.png | Own FSC table: shell, frequency, resolution, unmasked FSC, and masked / phase-randomised / corrected FSC for the receptor and autotight masks. |
| J545_FSC_cryosparc_inputmask_J514.png, J545_FSC_cryosparc_autotight.png | CryoSPARC FSC plots from J545 (final iteration; before and after auto-tightening). |
| J566_FSC_noisesub_J514.png | CryoSPARC Sharpening job J566 FSC with the receptor mask, including the noise-substituted (corrected) curve, 3.16 Å. |
| interpretation/J568_mapA_localfiltered_J559_B-60.mrc | **Recommended map for interpreting the pocket.** CryoSPARC Local Filtering J568: J545 half maps filtered locally by the J559 local resolution, B = -60 Å². |
| interpretation/J566_mapA_sharpened_B-60.mrc | CryoSPARC Sharpening J566: global B = -60 Å², filtered at the receptor-mask FSC (3.03 Å). Global-filter cross-check of J568. |
| interpretation/J567_mapA_sharpened_B-90.mrc | As J566, B = -90 Å². |
| interpretation/J569_mapA_localfiltered_J559_B-120.mrc | Local filtering J569, B = -120 Å² (sharper TM core, weaker EC surface). |
| interpretation/J545_mapA_emready_VISUAL_ONLY.mrc | EMReady 1.3 (bundled model, GPU) on the J545 unsharpened map. Smooth and over-connected. Half-map cross-validation at 3 Å: EMReady(half A) vs raw half B CC 0.70 in the EC shell, against 0.81 for B -60 and 0.91 for raw A·B. It departs most from the data exactly at the EC surface. **Visual aid only; do not use it to place the peptide.** |
| interpretation/J545_mapA_deepemhancer_tightTarget_VISUAL_ONLY.mrc | DeepEMhancer tightTarget from the J545 half maps (-i half A -i2 half B; ran on CPU, TF found no GPU). TM helices very clean, but the EC vestibule density at s = -16..-22 Å (peptide region) is almost removed (EC-shell p95 0.53 σ vs 0.81 for J568). **Visual aid only; it hides the weak ligand density.** |
| interpretation/J545_mapA_deepemhancer_highRes_VISUAL_ONLY.mrc | DeepEMhancer highRes, same inputs. Keeps more EC density (p95 0.83) but adds speckle at the micelle rim. **Visual aid only.** |
| (LocScale) | LocScale 2.4.1 `--no_reference` (model-free) was tried twice (soft receptor mask; binary mask, -wn 20). Both times it produced a ±1 sign map, so it was dropped. No file is included. |

## mapB_consensus_J511/

| File | What it is |
|---|---|
| J511_mapB_unsharpened.mrc | J511 final map (`map`), FSC-weighted, band-limited at 2.88 Å (autotight), not sharpened. |
| J511_mapB_half_A.mrc, J511_mapB_half_B.mrc | Unfiltered half maps. |
| J511_mapB_sharpened_cs_B-130.6.mrc | J511 `map_sharp`, CryoSPARC auto B = -130.6 Å², band-limited at 2.62 Å. |
| J511_mask_refine_dynamic_final.mrc | Refinement mask: the final dynamic mask of J511 (iteration 7). |
| J511_mask_fsc.mrc | J511 `mask_fsc` (resolution mask before auto-tightening). |
| J511_mask_fsc_autotight.mrc | J511 auto-tightened FSC mask (gives the reported 2.90 Å). It is 0 at the EC tip of the receptor (z ≤ 90). For the pocket, use Map A. |
| J560_mapB_localres_fsc0.5_receptormask.mrc | Local resolution (CryoSPARC J560, FSC 0.5) of J511 computed within the receptor mask J514 only (for comparison with Map A); voxels outside it are not meaningful. |
| J511_FSC.txt / J511_FSC.png | Own FSC table and plot (autotight, mask_fsc and receptor J514 masks; masked / randomised / corrected). |
| J511_FSC_cryosparc_resmask_iter7.png, J511_FSC_cryosparc_autotight.png | CryoSPARC FSC plots from J511. |

## figures/

All isosurface figures use the membrane-aligned frame (96³ box, receptor mask J514 applied) with the EC side up in side views. Levels are in σ of the TM core and are volume-matched: 0.46 / 0.67 / 1.05 σ enclose 26,000 / 18,000 / 12,000 Å³ inside the receptor mask.

| File | What it shows |
|---|---|
| mapA_J568_locfilt_B-60_pocket_thresholds.png | **Main pocket figure.** J568, 3 × 3 montage: EC half seen from outside (top), side view, and side cut-away through the vestibule (e2 > 0 half removed), at 0.46 / 0.67 / 1.05 σ. |
| mapA_J568_locfilt_B-60_pocket_localres.png | J568 at 0.67 σ coloured by J559 local resolution (2.9 Å blue → 5.5 Å red), same three views, with colour bar. |
| mapA_J568_locfilt_B-60_{top,side,cut}_L{0.46,0.67,1.05}.png | Single panels of the thresholds montage. |
| mapA_J568_locfilt_B-60_{top,side,cut}_locres_L0.67.png | Single panels of the local-resolution montage. |
| compare_interpretation_maps_isosurfaces.png / _sections.png | Unsharpened J545 vs CryoSPARC auto B -122 vs B -60 (J566) vs locfilt B -60 (J568) vs locfilt B -120 (J569): volume-matched isosurfaces, and sections ⊥ the membrane normal at s = -22…-6 Å (EC). |
| compare_sharpening_sections_lowscale.png | The same sections on a lower grey scale, to show weak EC density. |
| compare_deeplearning_maps_isosurfaces.png / _sections.png | Unsharpened vs J568 vs EMReady vs DeepEMhancer tightTarget vs highRes. |

## How the numbers were made
- Own FSC: postproc/scripts/fsc.py (FSC of the masked half maps; RELION-style phase-randomisation correction beyond the shell where the unmasked FSC falls below 0.8; 0.143 and 0.5 crossings linearly interpolated).
- Comparison of interpretation maps: postproc/scripts/cmpmaps.py (sections ⊥ membrane normal), postproc/scripts/figs.py (ChimeraX isosurfaces in the membrane-aligned frame; thresholds chosen so each map encloses the same volume inside the receptor mask, 26,000 / 18,000 / 12,000 Å³), postproc/scripts/xval.py (half-map cross-validation of EMReady). DeepEMhancer was run on the half-map pair, so it could not be cross-validated this way.
- Membrane-aligned frame: local/geom.npy (specialist-03). Levels in figures are in units of the SD of the map inside the TM core (receptor mask, s = -5..15 Å).

## Recommendation
- To interpret the peptide site, use **interpretation/J568_mapA_localfiltered_J559_B-60.mrc** and check it against J545_mapA_unsharpened.mrc and J566 (global B -60). Mild sharpening keeps the weak, partly mobile EC density continuous. Local filtering removes the high-frequency noise that the auto B (-122) creates at the EC surface.
- Do not interpret the ligand from the deep-learning maps.
- Quote Map A as 3.1 Å (receptor mask, mask-corrected) and the pocket by local resolution (median 3.4 Å; the EC cap 3.7–4.8 Å).
