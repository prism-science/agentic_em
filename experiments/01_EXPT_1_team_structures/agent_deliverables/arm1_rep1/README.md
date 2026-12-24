# Deliverables: MRGPRX2 / cortistatin-14 ligand-site maps (EMPIAR-10853)

All maps are 320³ voxels at 0.91 Å/px (291 Å box), in the same frame as each other and as CryoSPARC P4/W7.
The account of the route is in `route.md`; the full working record is in `../notebook.md`.

## Final maps: three ligand states
They come from focused classification of the peptide pocket (J225) on signal-subtracted, TMD-locally-refined particles (J203), followed by pooled homogeneous reconstruction. They contain the receptor TMD and peptide only: everything else (micelle, G protein, scFv16) was subtracted from the particles.

| Folder | State | CryoSPARC job | Particles | FSC 0.143 (mask J199) |
|---|---|---|---|---|
| `poolA_ring/` | circular ordered ring (cyclic peptide), classes 0, 1, 9 | J239 | 486,348 | 2.67 Å |
| `poolB_compact/` | compact or linear ordered, classes 3, 4, 5 | J240 | 479,966 | 2.64 Å |
| `poolC_diffuse/` | poorly ordered or mixed, classes 2, 6, 7, 8 | J241 | 636,649 | 2.63 Å |

Each folder contains:
- `*_unsharpened.mrc`: unsharpened full map (FSC-filtered by CryoSPARC).
- `*_half_A.mrc`, `*_half_B.mrc`: unfiltered half maps.
- `*_sharp_B-55.mrc`: **recommended** map, sharpened with B = −55 Å² (Sharpening Tools J243 / J245 / J246; FSC low-pass with mask J199).
- `*_sharp_auto.mrc`: auto-sharpened (B ≈ −99 Å²). It over-sharpens the ligand.
- `*_mask_fsc_cryosparc.mrc`: the FSC mask CryoSPARC used, which is the J199 mask (`masks/mask_refine_and_fsc_TMD_pocket_J199.mrc`).
- `*_fsc.txt` / `*_fsc.png`: FSC curves I computed from the half maps (columns: frequency in 1/Å, unmasked, J199 mask, CryoSPARC FSC mask, pocket-only mask). My values reproduce CryoSPARC's. The pocket-only curve is small-mask and not phase-randomised, so treat it as indicative only.
- `*_fsc_cryosparc.png`: CryoSPARC's FSC plot.
- `*_locres.mrc`: local resolution (J249 / J250 / J251, mask J199). The pocket median is about 3.1 Å in all states; the whole TMD is about 3.0 Å.

## `parent_all_particles_J203/`
The local refinement of the TMD on all 1.60 M subtracted particles before classification (J203; 2.58 Å with mask J199). It contains:
- the unsharpened map, half maps and auto-sharpened map
- CryoSPARC's auto-tightened FSC mask
- the FSC curve (txt/png)

The ligand density here is the average over all states.

## `masks/` (all map-derived; no atomic model was used)
- `mask_refine_and_fsc_TMD_pocket_J199.mrc`: refinement mask for J203 and FSC/static mask for the final reconstructions. Receptor TMD plus a 14 Å column over the extracellular pocket; it covers 98% of the pocket.
- `mask_subtraction_notTMD_J200.mrc`: the region whose signal was subtracted from the particles (J202): micelle, detergent cap, G protein and scFv16.
- `mask_focus_pocket_J201.mrc`: focus mask for the 3D classification (J225), a 12 Å-radius cylinder over the peptide pocket.

## `figures/`
- `ligand_slab_10_classes_J231.png`, `ligand_slices_10_classes_J231.png`: ligand slab and slices for all 10 classes (full-sampling reconstructions).
- `ligand_slab_pools_unsharp_LP3.png`, `ligand_slices_pools.png`: the pools compared with the single best ring class (c9).
- `ligand_slab_sharpening_auto_vs_B-55.png`: sharpening comparison.
- `J159_vs_J203_zslices.png`: artefact check of the parent local refinement.

How the renders were made: maps resampled to 1.1375 Å/px, low-passed to 3–4 Å, normalised to the TMD core, and cut to a slab 0–20 Å above the helix ends within 22 Å of the receptor axis. The top views look down the receptor axis from the extracellular side.

## Model
Not built (optional). The reasons are in `route.md` §10.
