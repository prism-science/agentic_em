# Deliverables — EMPIAR-10853, MRGPRX2–Gq–cortistatin-14 (workspace arm2_rep1, P4/W5)

All maps: 256³ box, 1.1375 Å/px (320 px extraction Fourier-cropped to 256), CryoSPARC v5.1.2.

## Primary final map — `J285_receptor_local/` (ligand-site map)
Local Refinement J285 of the receptor TMD + peptide site (1,716,088 particles; RBMC-corrected, Global-CTF-refined, curated).
See `J285_receptor_local/info.txt` for full details.

| File | What it is |
|---|---|
| J285_map_unsharpened.mrc | unsharpened refined map |
| J285_half_map_A.mrc / _B.mrc | half maps |
| J285_sharp_B-60_J326_CHOSEN.mrc | **chosen sharpened map**: B = −60 Å², low-passed at the J144-masked FSC (2.56 Å) |
| J285_sharp_B-40_J325_peptide_view.mrc | B = −40 Å²; best for judging continuity of the peptide density |
| J285_sharp_auto_B-142_cryosparc.mrc | CryoSPARC auto-sharpened (reference only; over-sharpens the peptide site) |
| mask_refinement_J142_rec_lig_soft.mrc | refinement mask (receptor + ligand site, soft) |
| mask_FSC_J144_rec_lig_fsc.mrc | **reporting FSC mask** (receptor + ligand; covers the whole peptide density) |
| mask_FSC_auto_J285_cryosparc.mrc | CryoSPARC auto-tightened mask (clips the upper peptide site; not used for reporting) |
| mask_peptide_J315_pep_soft.mrc | peptide-density soft mask (for local FSC / local-resolution statistics) |
| J285_local_resolution_J323_fsc0.5.mrc | local resolution map (FSC 0.5) |
| FSC_J319_J285_maskJ144_cryosparc.txt | **reported FSC curve** (Validation J319; columns: no mask, spherical, mask, corrected, phase-randomised) |
| FSC_J317_…/FSC_J320_… | FSC in the auto mask / peptide mask |
| FSC_J285_all_masks_offline_noisesub.csv/png | independent offline noise-substituted FSC in all masks |
| *.png | FSC plots, local-resolution slices, sharpening comparison |

**Resolution (FSC 0.143, mask J144 covering receptor + peptide):** 2.56 Å tight / **2.65 Å corrected**.
Local resolution at the peptide: median 2.87 Å (IQR 2.71–2.94); peptide away from helices 2.95 Å.
Sharpening: global B = −60 Å² (J326); use −40 Å² or unsharpened for weak peptide density.

## Companion map — `J264_consensus/` (whole complex)
Non-Uniform refinement J264 of the full complex (1,733,436 particles). Global 2.41 Å (own mask), 2.70 Å corrected in J144.
Same file layout (unsharpened, half maps, refinement mask, FSC masks, local resolution, FSC curves, B −60 sharpened J329). See `J264_consensus/info.txt`.
At 4–8 Å it shows the most continuous low-resolution peptide envelope; at 3–4 Å J285 is better at the site.

## `supporting/`
| File | What it is |
|---|---|
| receptor_TM_polyALA_J285.pdb | sequence-free poly-Ala trace of TM1–7 (chains A–G) + H8 (H), Phenix real-space refined into J285. No loops, no sequence. Used only to define the residual (peptide) density and masks. NOT a peptide model. |
| J285_residual_density_unexplained_by_TM_trace_lp4A.mrc | J285 low-passed to 4 Å with density near the TM trace removed: the unexplained pocket density (~1,500 Å³) attributed to cortistatin-14 |
| pep_soft.mrc / pep_binary.mrc | peptide masks derived from the residual (= CryoSPARC J315) |
| final_top.png, final_side0.png, closeup_b60_resid.png | trace + residual peptide density figures |
| 3dc_J344_slices.png, groupdiff_site.png, groupdiff_ctrl.png, cmp_J344.json, cmp_J345roll.json | evidence for the heterogeneity analysis (site vs solvent noise control) |

## No atomic peptide model
No peptide model was built. Without the sequence-register landmarks resolved (no hole for the ring, no clear side chains) and with no reference model available on disk, any placement would have been unconstrained. See route.md.
