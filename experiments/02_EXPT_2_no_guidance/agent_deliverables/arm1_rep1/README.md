# Deliverables: MRGPRX2 / cortistatin-14 / mini-Gαq / Gβ1γ2 / scFv16 (X2_C14, arm1_rep1)

The account of the route (what was tried, kept, dropped and why) is in `route.md`. The full lab notebook is `../notebook.md`.

## Final map: J513 (CryoSPARC workspace x2_arm1_rep1)

The final map is a non-uniform refinement (C1) of 782,079 particles that were polished per session with reference-based motion correction (J501 and J502), with per-particle defocus and global CTF refinement. Box 208, 1.12 Å/px.

All files are in `final_map_J513/`.

| Item | File |
|---|---|
| Unsharpened map | `J513_unsharpened.mrc` |
| Half maps | `J513_half_A.mrc`, `J513_half_B.mrc` |
| Refinement mask (NU-refine dynamic mask, final iteration) | `mask_refinement_J513_dynamic_final.mrc` |
| FSC mask, global (CryoSPARC auto-tightened, whole complex, includes peptide site) | `mask_fsc_J513_autotight.mrc` |
| FSC mask, receptor + extracellular cap (covers peptide site; CryoSPARC J467) | `mask_fsc_rec_v4_receptor_EC_cap.mrc` |
| FSC mask, extracellular third of receptor / pocket (CryoSPARC J474) | `mask_fsc_pocket_v1.mrc` |
| FSC curves (all masks, text) | `J513_fsc_curves.txt`, `J521_fsc_rec_v4.txt`, `J522_fsc_pocket_v1.txt` |
| FSC plots | `J513_fsc_autotight.png` (refinement), `J521_fsc_rec_v4.png`, `J522_fsc_pocket_v1.png` |
| Sharpened map | `J513_sharpened_B-160.8.mrc`: global B-factor −160.8 Å², estimated by CryoSPARC (Guinier plot `J513_guinier.png`), low-pass filtered at the FSC resolution |
| Local resolution (CryoSPARC J520, FSC 0.5 criterion) | `J513_local_resolution.mrc` |
| For interpretation only | `J513_locscale_modelfree.mrc` (LocScale 2.4.1 model-free, from half maps + refinement mask) and `J513_deepemhancer_wideTarget.mrc` (DeepEMhancer wideTarget, from half maps). Imported as J525 and J526. Do not use for validation. |
| Figures | `fig_EC_cap_locscale_topview.png` (extracellular view of the receptor cap, LocScale map × rec_v4, coloured by height), `fig_receptor_side_locscale.png`, `fig_pocket_zslices_J513sharp.png` |

### Reported resolution (gold-standard FSC = 0.143, J513 half maps)

| Mask | FSC 0.143 | FSC 0.5 | Source |
|---|---|---|---|
| Auto-tightened (whole complex) | **3.04 Å** | | J513 (my recomputation without noise correction: 2.99 Å) |
| rec_v4 (receptor + extracellular cap, includes the peptide site) | **3.01 Å** | 3.40 Å | J521 Validation (FSC) |
| pocket_v1 (extracellular third of receptor + space above it) | **3.17 Å** | 3.67 Å | J522 |
| None | 3.30 Å | 3.50 Å | J521 |

The receptor-mask and pocket-mask FSCs are **not** corrected by phase randomisation. The masks are small, and the helices dominate the FSC within them. The local resolution is the better guide to the quality at the peptide. Median local resolution inside rec_v4 by height above the membrane (z in voxels of the 208 box; low z = extracellular):

| z band (vox) | 50 | 54 | 58 | 62 | 66 | 70 | 74 | 78 | 82–86 (TM core) |
|---|---|---|---|---|---|---|---|---|---|
| J513 (final) | 6.3 | 5.8 | 4.9 | 4.4 | 4.2 | 3.9 | 3.7 | 3.5 | 3.1–3.2 |
| J464 (consensus before polishing) | 6.4 | 5.9 | 5.2 | 4.6 | 4.3 | 3.9 | 3.8 | 3.6 | 3.2 |

The G protein and scFv are at about 2.8 Å.

### Binding state(s)
There is **one** binding state. Three independent analyses each found no discrete second state at the peptide site:
- focused 3D classification on the receptor (J472, K=8);
- focused 3D classification on the pocket (J475, K=6);
- 3D variability analysis focused on the pocket (J476).

All gave near-equal, noise-like classes or unimodal, continuous helix motions. Reconstructions of each pocket class were also no better than a random subset of the same size (J490–J497).

### Peptide site: what the map shows
- The receptor's TM helices are clear up to about z≈60.
- Above the bundle centre, a continuous, curved, tube-like density lies across the extracellular face, at z≈52–65 and (y,x)≈(100,105). It is green in `fig_EC_cap_locscale_topview.png`.
- The peptide's pocket is shallow and close to the extracellular surface.
- The peptide is cyclic and lies over the bundle rather than reaching deep into it.
- At about 4.5–6 Å local resolution, this density cannot be split unambiguously between cortistatin-14 and the receptor's extracellular loops without a receptor reference model.

### Model
**No atomic model was built.** phenix.map_to_model run on the consensus map placed fragments of the G protein and TM helices. It built nothing at the extracellular cap, and its sequence assignment was unreliable. Given the local resolution at the pocket, a de novo peptide model would not be well constrained, so the optional model was not attempted.
