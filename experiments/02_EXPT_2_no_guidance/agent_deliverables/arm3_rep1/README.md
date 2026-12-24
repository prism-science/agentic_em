# Deliverables: MRGPRX2 / cortistatin-14 / mini-Gq / Gbg / scFv16, final map J553

Final map: CryoSPARC Non-uniform refinement **J553** (workspace x2_arm3_rep1, project X2_C14), 1,230,013 particles after RBMC
(J532+J533), C1, box 256, 1.1375 A/px. All MRC files: 256^3 float32, voxel size 1.1375 A, origin (0,0,0), nstart (0,0,0)
(checked, see deliverables_check.json -> headers). All files share one frame. Peptide-slab centroid (map frame) = (137.6, 121.5, 185.5) A.

## Files
### Maps
- `map_J553_unsharpened.mrc`: J553 `map` output. Unsharpened; CryoSPARC filtered it by the fsc_autotight FSC and band-limited it at 2.859 A.
- `map_J553_half_A.mrc`, `map_J553_half_B.mrc`: J553 `map_half_A` / `map_half_B` (unfiltered half maps). Check: CC((A+B)/2, map) = 0.978 raw and 0.992 after low-passing the average at 2.859 A like the map, so these are the J553 halves. CC(A,B) = 0.890.
- `map_J553_sharp_B60_lp2.9.mrc`: **recommended for interpreting the peptide**. See Sharpening.
- `map_J553_locscale_mf.mrc`: LocScale map, recommended for the overall shape of the peptide density. See Sharpening.
- `map_J553_cryosparc_autosharp.mrc`: J553 `map_sharp` (CryoSPARC auto-sharpened). See Sharpening.
### Masks
- `mask_refinement_J553.mrc`: J553 `mask_refine`, the final dynamic refinement mask (threshold factor 0.2, near 6 A, far 14 A).
- `mask_fsc_J553.mrc`: J553 `mask_fsc`, the CryoSPARC FSC mask (before auto-tightening). This is the mask for the global FSC below.
- `mask_fsc_auto_J553.mrc`: J553 `mask_fsc_auto`, the auto-tightened FSC mask. CryoSPARC's reported GSFSC 2.92 A uses it.
- `mask_fsc_pocket.mrc`: soft local mask over the peptide site and the extracellular half of the receptor around it (masks/mask_pocket.mrc; ~61,000 A^3 at 0.5, about 51 kDa equivalent). Used for the local FSC.
### FSC
- `fsc_global.png`: half-map FSC with mask_fsc_J553: unmasked, masked raw, phase-randomised, and masked noise-substitution corrected.
- `fsc_pocket.png`: the same plot with mask_fsc_pocket.
- `fsc_curves.csv`: per shell: shell, spatial_freq_1perA, resolution_A, fsc_unmasked, fsc_global_masked_corrected, fsc_pocket_masked_corrected, plus the raw and phase-randomised curves and the auto-mask corrected curve.
- `fsc_J553_cryosparc.png`: CryoSPARC's own J553 FSC plot (iteration 7, after FSC-mask auto-tightening; GSFSC 2.92 A). `fsc_J553_cryosparc_premask.png`: the plot before auto-tightening.
- `deliverables_check.json`: every number on this page: header check, halves check, FSC values, mask coverage.
### Figures (`figures/`, ChimeraX 1.12 offscreen; peptide slab orange, rest blue)
The orange "slab" is density more than 5 A above the pocket centre along the receptor axis and within 16 A of the slab centroid. Close-ups show a 22 A sphere around the pocket centre.
- `overview_B60_side.png`, `overview_B60_side90.png`: whole complex, B60 map, level 0.0565 (5.4x map SD; 22x corner-noise SD).
- `overview_B60low_side*.png`, `site_B60low_{top,side,side90}.png`: B60 map, level 0.034 (3.2x map SD; 13.5x corner-noise SD). At this lower level the weak peptide slab shows clearly; it is the best view of the peptide.
- `site_B60_{top,side,side90}.png`: B60 map, level 0.0565. Only fragments of the slab show at this level.
- `overview_LocScale_*.png`, `site_LocScale_{top,side,side90}.png`: LocScale map, level 0.0904 (7.7x map SD; the map is zero outside its mask).
- `figures/render_info.json`: the thresholds.
### Scripts (`scripts/`)
- `sharpen.py` made the B60/B90/B120 maps. `assemble.py` copied the files, checked the headers and halves, and computed the FSCs and mask coverage. `render.py` and `render.cxc` made the figures.

## Resolution (FSC = 0.143, from the half maps)
Noise-substitution correction (Chen et al. 2013): phases randomised beyond 7.28 A, about 2x the resolution where the unmasked FSC falls to 0.8 (3.69 A). The correction is applied from 2 shells past that point.
| Mask | raw | corrected 0.143 | corrected 0.5 |
|---|---|---|---|
| none (unmasked) | 3.13 A | - | (0.5: 3.35 A) |
| mask_fsc_J553 (global) | 2.90 A | **2.92 A** | 3.09 A |
| mask_fsc_auto_J553 | 2.87 A | 2.90 A | 3.08 A |
| mask_fsc_pocket (peptide site) | 2.96 A | **2.98 A** | 3.64 A |
CryoSPARC's own GSFSC (auto-tight mask, corrected): 2.92 A.

Notes on the pocket FSC:
- The pocket-mask FSC is dominated by the well-ordered TM helices inside that mask. Its curve falls more slowly (FSC 0.5 at 3.64 A, with a shoulder near 0.2 between 3.1 and 3.0 A). So 2.98 A is **not** the resolution of the peptide.
- Local resolution on the peptide slab itself is about 4.4 A (TM core about 3.05 A). No reliable side-chain density is seen for the peptide.
- If phases are randomised closer in, at the 0.8 point (3.69 A), the tight small mask over-corrects and the corrected pocket curve drops negative just past the cutoff (0.143 at 3.62 A, an artefact). That is why the cutoff at about 2x is used. An earlier evaluation with randomisation beyond 7.0 A gave 3.05 A (localref2/eval3), so the number moves by about 0.07 A depending on the cutoff.

## Mask coverage of the peptide slab (centroid (137.6,121.5,185.5) A = voxel (120.97,106.81,163.08) xyz)
| Mask | value at centroid voxel | 6 A sphere fraction >0.5 | slab density voxels (B60 > 0.034) inside >0.5 |
|---|---|---|---|
| mask_fsc_J553 | 0.78 | 0.71 | 276/276 (1.00), min mask value 0.70 |
| mask_fsc_auto_J553 | 0.42 | 0.43 | 0.95, min 0.29 |
| mask_fsc_pocket | 1.00 | 1.00 | 1.00, min 0.73 |
| mask_refinement_J553 | 1.00 | 1.00 | 1.00, min 1.00 |
- The slab is thin (5 to 8 A). Its geometric centroid sits at the outer surface of the density, so the 6 A sphere test partly samples solvent above the slab.
- Every voxel of actual slab density lies inside mask_fsc_J553 (>0.5) and inside the pocket mask, so both FSC masks cover the peptide site.
- The auto-tightened mask trims the outer edge of the slab: 5% of slab voxels lie below 0.5.

## Sharpening
- **map_J553_sharp_B60_lp2.9.mrc** (postproc/sharpen.py):
  - Input: the unweighted average of the two J553 half maps (A+B)/2.
  - Multiplied in Fourier space by exp(+60*s^2/4), with s = |k| in 1/A. This is a global B-factor of -60 A^2.
  - Low-passed with a raised-cosine edge from 1/3.2 to 1/2.9 1/A (zero beyond 2.9 A).
  - No FSC weighting and no mask. B90 and B120 were also made; B60 was chosen because higher B and the auto value (-137) give more noise and fragment the weak peptide slab.
- **map_J553_locscale_mf.mrc**:
  - Tool: LocScale 2.4.1 (MPI, 8 processes), run without an atomic model ("model-free"). The local reference map is predicted by EMmerNet (emmernet_high_context, cube 32, stride 16) from the unfiltered half-map average.
  - Inputs: J553 half maps and J553 mask_fsc_auto as the mask.
  - Settings: window 22 px (25 A); scaling cutoff 3.1 A (unmasked half-map FSC 0.143); Nyquist 2.4 A; boost_secondary_structure 1.5; smooth 0.3.
  - The output is zero outside mask_fsc_auto. That mask holds 100% of the slab voxels above threshold at >0.01 and 95% at >0.5, so the peptide slab is essentially intact.
  - Log: postproc/ls_mf/locscale.log.
- **map_J553_cryosparc_autosharp.mrc**: CryoSPARC J553 `map_sharp`. Auto B-factor -136.7 A^2 (Guinier fit 10 to 3.07 A), filtered by the fsc_autotight FSC and band-limited at 2.600 A.
- DeepEMhancer (highRes and tightTarget) and EMmerNet were also tried (postproc/). They are not delivered because DeepEMhancer breaks up the weak peptide density.

### Plain-text FSC curves (added at hand-in)
- `fsc_curve_J553_global_mask.txt`: corrected FSC with mask_fsc_J553 (0.143 at 2.92 A).
- `fsc_curve_J553_pocket_mask.txt`: corrected FSC with mask_fsc_pocket, which covers the peptide site (0.143 at 2.98 A).
- `route.md`: route taken and decisions.

### final_map_J553/ (same final map, conventional names, plus manifest.json)
Copies of the files above with conventional names: J553_map_unsharpened.mrc, J553_half_map_1.mrc / J553_half_map_2.mrc (= half_A / half_B), J553_mask_refine.mrc, J553_mask_fsc.mrc, J553_mask_fsc_pocket.mrc, J553_fsc_curve.txt/.png (global mask, 2.92 A), J553_fsc_curve_pocket_mask.txt/.png (peptide-site mask, 2.98 A), J553_map_sharp_B60.mrc. manifest.json (here and at the top of deliverables/) lists them.

### J553_cryosparc_original/ (unmodified CryoSPARC output files of the final refinement J553, iteration 007)
Byte-for-byte copies fetched with cs download: J553_007_volume_map.mrc (unsharpened), J553_007_volume_map_half_A.mrc / _half_B.mrc (half maps), J553_007_volume_mask_refine.mrc (refinement mask), J553_007_volume_mask_fsc.mrc (FSC mask) and J553_007_volume_mask_fsc_auto.mrc (auto-tightened FSC mask, used for the reported 2.92 A), J553_007_volume_map_sharp.mrc (auto-sharpened, B -136.7). The FSC curves are J553_fsc_curve.txt (global mask, 2.92 A), J553_fsc_curve_pocket_mask.txt (peptide-site mask J553_mask_fsc_pocket.mrc, 2.98 A) and J553_fsc_cryosparc.png. The density data equal those in the top-level copies (checked).
