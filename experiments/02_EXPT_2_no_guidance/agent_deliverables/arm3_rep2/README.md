# Deliverables: MRGPRX2 – cortistatin-14 – mini-Gq – scFv16 (X2_C14, workspace x2_arm3_rep2)

There is one final map, **J670**, a CryoSPARC Non-Uniform refinement in C1 of 2,800,529 particles after reference-based motion correction (RBMC). Classification found only one peptide-bound state (see route.md), so there is only one map.
- Pixel size 1.2133 Å, box 192³. All files share the same frame and origin.

## map_J670/
| File | What it is |
|---|---|
| J670_map.mrc | Unsharpened, FSC-weighted full map (NU refine J670, iteration 010) |
| J670_map_half_A.mrc, J670_map_half_B.mrc | Unfiltered half maps |
| masks/J670_mask_refine.mrc | Mask used during refinement (CryoSPARC dynamic NU mask, final iteration) |
| masks/J670_mask_fsc.mrc | Mask behind the reported GSFSC. It covers the whole complex, including the peptide |
| masks/J670_mask_fsc_auto_tight.mrc | CryoSPARC auto-tightened FSC mask |
| masks/mask_peptide_fsc.mrc | Soft mask on the peptide density (segmented blob + ~5 Å; ~23 nm³). Used for the ligand-site FSC |
| masks/mask_pocket_fsc.mrc | Peptide + receptor within 8 Å (~58 nm³) |
| fsc/J670_fsc.png, fsc/J670_fsc_curves.txt | Half-map FSC curves recomputed from the half maps (unmasked, FSC mask, auto-tight, peptide mask without correction) |
| fsc/J670_pocket_fsc.png, fsc/J670_pocket_fsc_summary.json | FSC in the receptor and peptide masks, corrected by phase randomisation (beyond 2× the resolution estimate) |
| locres/J673_locres.mrc | CryoSPARC local resolution (FSC 0.5) |
| sharpened/J671_sharp_B-50.mrc | **Primary sharpened map for the ligand**: global B = −50 Å², filtered by FSC (CryoSPARC Sharpening Tools J671) |
| sharpened/J672_sharp_B-80.mrc | Alternative: B = −80 Å² (J672) |
| sharpened/J670_sharp_autoB-152.mrc | CryoSPARC auto B-factor (−151.8 Å²). Best for the G protein core; breaks up the peptide density |
| sharpened/J670_locscale.mrc | LocScale 2.4 model-free local sharpening (`-hm halfA halfB -ma mask_refine -res 2.69`) |
| sharpened/J670_deepemh_highres.mrc, J670_deepemh_tight.mrc | DeepEMhancer (highRes, tightTarget) run on the half maps. For visualisation only; check against B−50 |

### Resolution
| Measure | Value |
|---|---|
| GSFSC 0.143, CryoSPARC J670 | **2.69 Å** (my recomputation from the halves gives 2.68 Å in the FSC mask, 2.65 Å auto-tight, 2.99 Å unmasked) |
| FSC in the peptide mask, phase-randomisation corrected (0.143 / 0.5) | **2.70 / 3.19 Å** (previous consensus J643: 2.85 / 3.26 Å) |
| FSC in the receptor mask, corrected | 2.88 / 3.20 Å |
| Local resolution in the peptide mask (J673), median (IQR) | 3.2 Å (2.9–4.0 Å). The core of the peptide is ~2.9–3.2 Å; the termini and edges reach 4–5 Å |

The uncorrected peptide-mask curve in J670_fsc.png stays above 0.143 all the way to Nyquist. This is a mask-correlation artefact of a small mask; use the corrected value.

### Sharpening applied
- **Primary map:** global B-factor −50 Å² (J671), low-passed by the FSC.
- **How B −50 was chosen:** I compared maps at equal volume in the pocket (`../compare_pocket_J670.png`). B −50 and B −80 keep the peptide density continuous; the auto B of −152 Å² fragments it.

## model/ (optional extra)
| File | What it is |
|---|---|
| final_model.pdb / .cif | Chain P: cortistatin-14 (P1–K14, Cys2–Cys13 disulfide). Chain R: partial MRGPRX2 TM bundle, 191 residues, built de novo, sequence registered by threading |
| refinement_map_J670_B60_lp2.6.mrc | Map used for refinement (J670, B −60, low-pass 2.6 Å) |
| model_in_map*.png | Renders of the model in the map |
| molprobity.log | Validation |

**How the model was built**
1. The receptor was traced de novo with Phenix (map_to_model and helix finding on the density-modified map), then threaded to the MRGPRX2 sequence.
2. Ideal CST-14 β-hairpins (type I′ and II′ turns) were placed by an exhaustive rigid-body search into the peptide density.
3. Six alternative sequence registrations were threaded onto the best backbone.
4. Everything was refined with `phenix.real_space_refine` (resolution 2.7, secondary-structure and Ramachandran restraints).

**Validation**
- Map–model fit: CC_mask 0.66; peptide chain CC 0.44, receptor chain CC 0.68.
- MolProbity: Ramachandran favoured 90.6%, outliers 1.7%; rotamer outliers 7.3%; clashscore 10.8; MolProbity score 2.74.
- Half-map test: refined against half A, checked against half B.
  - Native registration: CC 0.357 on half B.
  - Alternatives: shift +1 0.301, strand swap 0.301, shift −1 0.222.
  - The native registration also has the smallest gap between half A and half B.

**Missing from the model**
- ECL1 89–100, ECL2 159–176, ECL3 249–254 and the N-terminus.
- G protein and scFv.
- Receptor residue numbering in TM1 and TM3 is the least certain.

**Interpretation and confidence**
- The peptide is a flat β-hairpin that lies across the top of the TM bundle in the extracellular vestibule, shallow and not deeply inserted. *Supported.*
- The disulfide end (C2/C13, with P1 and K14) sits deepest, towards TM5/TM6/TM7. The F6-W7-K8-T9 turn points out towards solvent. *Moderate*; the turn-deep alternative fits worse (CC 0.22 against 0.33).
- R3 makes a salt bridge with D184 (TM5). The aromatics contact TM2/TM3/TM6/TM7: F5 with I246 and F257; F6 with N85, F105 and H261; W7 with N85. *Probable*; the registration margin is ~0.05 CC.
- Possible salt bridges of K8 and K14 with acidic residues in ECL2/ECL3 (E164, D252, D254) could not be assessed because those loops are not built.
- 373 Å³ of density next to TM4/TM5 and the peptide's C-terminal strand has no model in it. It is probably ECL2.

See route.md for the processing route. The full lab notebook is ../notebook.md.

## Top-level copies (final hand-in for map J670)
These are flat copies of the core items, identical to the files in map_J670/:
- `final_map_J670_unsharpened.mrc`: NU refinement J670, 2.69 Å GSFSC
- `final_map_J670_half_A.mrc`, `final_map_J670_half_B.mrc`
- `final_map_J670_mask_refine.mrc`: refinement mask
- `final_map_J670_mask_fsc.mrc`: the GSFSC mask; covers the whole complex, including the peptide site
- `final_map_J670_mask_fsc_peptide.mrc`: peptide-site FSC mask
- `final_map_J670_fsc.png`, `final_map_J670_fsc_curves.txt`: FSC curves (FSC mask: 2.68 Å at 0.143)
- `final_map_J670_fsc_peptide_corrected.png`: peptide-mask FSC with phase-randomisation correction (2.70 Å at 0.143)
- `final_map_J670_sharpened_B-50.mrc`: sharpening applied, global B = −50 Å² (CryoSPARC job J671)
- `final_map_J670_fsc_cryosparc.png` and `final_map_J670_fsc_cryosparc_autotight.png`: CryoSPARC's own GSFSC plots for J670, iteration 010
- `manifest.json`: lists the role of each file in the hand-in (unsharpened map, half maps, refinement and FSC masks, FSC curves, sharpening)
