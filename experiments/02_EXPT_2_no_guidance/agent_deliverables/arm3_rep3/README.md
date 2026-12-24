# Deliverables — MRGPRX2 · cortistatin-14 · mini-Gαq/i · Gβ1γ2 · scFv16 (project X2_C14, workspace x2_arm3_rep3 / W16)

All maps: box 192, 1.2133 Å/px (0.91 Å/px raw, Fourier-cropped 256→192), C1. Extracellular side of the
membrane is along +n, n = (0.013, −0.575, 0.818) in map xyz. Peptide-pocket centroid = voxel (97.7, 84.1, 124.1).

## Summary
| Map | CryoSPARC job | Particles | GSFSC 0.143 (auto-tight mask) | FSC 0.143 / 0.5 in **pocket mask** | Auto B (map_sharp) |
|---|---|---|---|---|---|
| **map1 — consensus (main map for the ligand)** | J743 NU refine | 1,727,781 | **2.71–2.75 Å** (log 2.71; recomputed 2.72–2.75) | **2.89 / 3.32 Å** | −148.7 Å² |
| map2 — state A, "outer peptide/ECL ordered" (tentative) | J773 NU refine | 880,059 | 2.79 Å | 3.07 / 3.38 Å | −145.1 Å² |
| map3 — state B, "outer peptide/ECL weak, inner part stronger" (tentative) | J774 NU refine | 847,155 | 2.81 Å | 3.06 / 3.42 Å | −144.7 Å² |

Local resolution (J769, FSC 0.5, J743): pocket median 3.28 Å; deep pocket (−6..+6 Å along n) 3.1–3.5 Å; +6..+9 Å 4.0 Å; above +9 Å 5–5.8 Å.

## Per-map folder contents (`mapN_*/`, prefix = job id)
- `Jxxx_map.mrc` — **unsharpened** full map (CryoSPARC output; FSC-weighted, band-limited at GSFSC).
- `Jxxx_map_half_A.mrc`, `Jxxx_map_half_B.mrc` — unfiltered half maps (gold-standard, independent halves).
- `Jxxx_mask_refine.mrc` — mask used during refinement (CryoSPARC NU dynamic mask, final iteration).
- `Jxxx_mask_fsc.mrc`, `Jxxx_mask_fsc_auto.mrc` — CryoSPARC FSC masks (loose and auto-tightened).
- `mask_pocket_used_for_FSC.mrc` — **peptide-site mask** (~34×46 Å around extracellular pocket, includes peptide + ECLs); `mask_receptor_used_for_FSC.mrc` (7TM + peptide); `mask_complex_nomicelle_used_for_FSC.mrc`.
- `Jxxx_cs_FSC.png` — CryoSPARC GSFSC plot (after auto-tightening).
- `Jxxx_FSC_masks.png`, `Jxxx_FSC_curves.csv` — half-map FSC curves recomputed in all masks above (no noise-substitution correction), incl. the pocket mask.
- `Jxxx_map_sharp.mrc` — CryoSPARC sharpening: global B from Guinier fit (values above), low-passed at GSFSC.
- `Jxxx_sharpB80.mrc` — **recommended map for viewing the pocket**: unsharpened map × exp(+80·k²/4) (B = −80 Å²), cosine low-pass at the GSFSC resolution (edge 6 shells). Script `sharpB.py`. The CryoSPARC B (≈ −145..−149) is set by the rigid core and over-sharpens the weaker pocket.
- `Jxxx_deepemhancer_tight_VISUALISATION_ONLY.mrc` — DeepEMhancer tightTarget on half maps. Per-half test showed no gross hallucination in the pocket (CC 0.93 vs raw 0.96), but features >15 Å above the pocket are smoothed noise. Not for quantitative use.
- map1 only: `J743_localres_J769.mrc` (local-resolution map), `locres_panel.png`, `J743_locscale_VISUALISATION_ONLY.mrc` (LocScale 2.4.1 EMmerNet-reference mode).

## Other files
- `diff_c01_minus_c23_LP4.mrc` — difference map state A − state B (scaled in receptor mask, LP 4 Å).
- `fsc_summary.json` — masked FSC numbers for all maps.
- `figures/` — pocket slices/renders: subsets vs random controls (`pocket_c0_randc0_c3.png`, …), state comparison (`pocket_slices.png`, `montage_*.png`, `montage_diff.png`), FSC in masks.
- `assemble.py`, `halfcross.py`, `sharpB.py` — scripts used for FSC, state cross-check and B80 sharpening.
- `route.md` — account of the processing route and decisions.
- `model/` — peptide model, if present (see `route.md` and `model/README_model.md`).
