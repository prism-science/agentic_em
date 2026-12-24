# Deliverables — EMPIAR-10853, MRGPRX2–Gq–scFv16 + cortistatin-14 (workspace P4/arm3_rep1)

There is one final map: the consensus Non-Uniform refinement **J265**. It was refined from 2,256,655 particles after curation, Global CTF refinement and Reference Based Motion Correction, at 1.1375 Å/px in a 256³ box. Neither local refinement nor any classification gave a better map of the peptide site; see `route.md`. All files are on the J265 grid with origin 0.

## map1_consensus_J265/
| File | What it is |
|---|---|
| `J265_008_volume_map.mrc` | **Unsharpened map** (final iteration) |
| `J265_008_volume_map_half_A.mrc`, `..._half_B.mrc` | Half maps (gold-standard split, unchanged since the first consensus refinement) |
| `J265_008_volume_mask_refine.mrc` | Refinement mask as written by CryoSPARC. The refinement used dynamic mask start resolution 1 Å, so no solvent mask was applied during refinement and Non-Uniform regularisation was used instead. |
| `J265_008_volume_mask_fsc.mrc`, `J265_008_volume_mask_fsc_auto.mrc` | CryoSPARC's whole-complex FSC masks (auto-tightened); these give the 2.32 Å GSFSC |
| `fscmask_receptor_ligand_J169.mrc` | **FSC mask covering the receptor TMD + peptide site**, dilated 4 px with an 8 px soft edge (imported as J169). This is the main deliverable FSC mask. |
| `fscmask_ligand_pocket_J212.mrc` | Mask of the peptide pocket / extracellular vestibule (imported as J212) |
| `fsc_python_J169_receptor_ligand_rand6A.txt` / `.png` (`fsc_J169_receptor_ligand_rand6A.png`) | **Main FSC curve.** Columns: shell, 1/Å, Å, FSC unmasked, tight, phase-randomised, corrected. Phase randomisation beyond 6 Å (Chen 2013). Corrected FSC is 0.5 at 2.72 Å and **0.143 at 2.42 Å**. |
| `fsc_python_J212_ligand_pocket_lig2_rand6A.txt` / `.png` | FSC inside the pocket mask: corrected 0.5 at 3.43 Å, **0.143 at 3.05 Å** |
| `fsc_summary_rand6A.tsv` | All FSC numbers: Python and CryoSPARC Validation (FSC) jobs J299, J301 and J302, for every mask |
| `fsc_cryosparc_J299_J169_receptor_ligand.txt`, `cryosparc_J299_gsfsc.png` | CryoSPARC Validation (FSC) with the J169 mask: 0.143 at 2.40 Å. Its 0.5 value of 3.13 Å falls in a dip caused by the phase-randomisation cutoff; it is not a property of the map. |
| `J265_GSFSC_wholecomplex.png` | J265's own GSFSC: 2.32 Å, close to Nyquist (2.275 Å) |
| `J265_map_sharp_B-50_J314.mrc` | **Recommended sharpened map for the peptide site**: global B = −50 Å², FSC-weighted low-pass, CryoSPARC Sharpening Tools J314 |
| `J265_map_sharp_B-50_lp3A_J313.mrc` | Same B, with a 3.0 Å Butterworth low-pass instead (J313); the cautious version for the pocket |
| `montage_pocket_closeup_f0.15.png` | Pocket close-ups at B = 0 (unsharpened), −40, −50, −50 low-passed to 3 Å, −60, −80 and −99 (auto), for comparison |

Sharpening: the auto B-factor (−99 Å²) breaks the pocket density into pieces. B −50 is the strongest sharpening at which the pocket density stays connected. Receptor core detail away from the ligand reads best at −60 to −80 Å².

## figures/
ChimeraX renders of the final map with `pocket_description.md`, an objective description of the non-helical density in the vestibule.
- **fig1:** overview, with the masked receptor/pocket region coloured.
- **fig2:** pocket close-ups in the B −50 map.
- **fig3 / fig3b:** the same views in the unsharpened map and the 3 Å low-passed map.
- **fig4:** the non-helical density component, with projections and sections.

## exploratory_model/ (optional and exploratory — no peptide model was built)
- `receptor_autobuild_tab1.pdb`: built with `phenix.trace_and_build` (no sequence, so residue identities are meaningless; treat as poly-Ala/UNK).
  - 229 residues, about 5 of the 7 TM helices' worth. The extracellular loops are not built.
  - Map–model CC_mask 0.655; MolProbity score 2.77.
  - Validation logs are in `val_tab1/`.
- `tab1v2_diff_Slp3.mrc`: experimental map (B −50, 3 Å low-pass) minus the scaled model map.
- `tab1v2_*.png`: the residual (unexplained) vestibule density in orange.

The residual cannot separate peptide from the unbuilt ECL2 and other loops, so no peptide register or pose is claimed.
