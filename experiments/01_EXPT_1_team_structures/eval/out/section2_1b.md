# Sections 2 and 1b — model-based metrics and local resolution (rep1, n = 1, raw values only; not a ranking)

Model: deposited 7S8L (PI 2026-11-28: deposited model, same for every arm). Rigid-body fit only (ChimeraX `fitmap`, 3 Å
simulated map, from the earlier poses; moves ≤ 0.2 Å). Consensus set: whole complex scored; local set: /R + /A only.
All numbers are also rows in `out/scores_long.tsv` (method + source file per row).

## Section 2 (scripts/s2_fit_q.py, s2_cctbx.py, s2_emringer.py)
Map for all model metrics: (half A + half B)/2 on the native grid, unfiltered, unsharpened.
- Q-score: Pintilie 2020 (0–2 Å shells, σ 0.6, 8 points/shell), every heavy atom. Peptide per-residue profile in
  `figures/peptide/peptide_q.*`.
- Model–map FSC, CC_mask/peaks/box/volume: cctbx mmtbx map_model_cc + mtriage (the phenix.map_model_cc / mtriage code),
  electron table, resolution = Section A corrected FSC 0.143. FSC reported masked (unmasked 0.5 values are meaningless
  for these boxes). CC_peaks / CC_box are not meaningful for local maps (box contains unmodelled G-protein density).
- EMRinger: mmtbx.programs.emringer (= phenix.emringer). Caveat: 7S8L was built into the published map, so a fixed
  deposited model favours it on EMRinger.
- Fraction of peptide atoms inside the contour at equal enclosed volume (figure maps; V = 1.21 Å³/Da × mass): saturates
  (consensus 98–100 %, local 89–95 %), not discriminating.
- Not done: Phenix real-space refinement + MolProbity on refined models (needs full Phenix; cctbx has no
  real_space_refine). MolProbity of the unrefined deposited model is identical for every arm, so not informative.

| map | Q pep | Q contact sc | Q receptor | CC_mask | FSC_model 0.5 (Å) | FSC_model 0.143 (Å) | EMRinger |
|---|---|---|---|---|---|---|---|
| published (consensus) | 0.617 | 0.649 | 0.672 | 0.858 | 2.74 | 2.26 | 4.58 |
| arm1 J189 | 0.587 | 0.621 | 0.704 | 0.860 | 2.65 | 2.17 | 4.02 |
| arm2 J264 | 0.550 | 0.518 | 0.677 | 0.846 | 2.73 | 2.32 | 4.11 |
| arm3 J265 | 0.626 | 0.641 | 0.697 | 0.860 | 2.56 | 2.28 | 3.53 |
| published (R+A) | 0.620 | 0.642 | 0.674 | 0.775 | 3.37 | 2.61 | 2.63 |
| arm1 J203 | 0.586 | 0.614 | 0.738 | 0.823 | 2.79 | 2.35 | 2.78 |
| arm2 J285 | 0.594 | 0.553 | 0.698 | 0.811 | 2.84 | 2.42 | 2.91 |
| arm3 J288 | 0.615 | 0.649 | 0.726 | 0.826 | 2.84 | 2.35 | 2.05 |

## Section 1b (scripts/s1b_locres.py, s1b_stats.py)
Method (one parameter set for all 8 maps): raw half maps on the native grid, pre-whitened with one radial filter
(1/radial amplitude of the full map; FSC-neutral); windowed FSC in a 30 Å cube × soft sphere (r 12 Å, 3 Å cosine edge);
lattice 2 Å in the 7S8L frame within 7 Å of the scored atoms; local resolution = first FSC 0.143 crossing (interpolated),
else Nyquist. Statistics at heavy atoms (trilinear).
- Pre-whitening was needed: without it low-frequency power leaks through the window and every window saturates at Nyquist.
- Per-window phase-randomisation correction was tested and rejected (window smears frequencies by ~1/12 Å⁻¹, so the
  corrected curve collapses at the randomisation edge for every map).
- **Pixel limit**: arm2/arm3 maps have 1.1375 Å pixels (Nyquist 2.275 Å). Most of their windows never cross 0.143 and
  are floored at 2.275 Å (fraction reported as `locres_*_frac_at_nyquist`). Comparisons below 2.3 Å are pixel-limited.
- Colour range for figures: 2.1–3.1 Å = pooled 2nd–98th percentile of atom local resolution over all 8 maps, rounded.

Median [IQR] local resolution at heavy atoms (Å); "cap" = fraction at Nyquist:

| map | whole | TM bundle | peptide (mean) | Gα | Gβ | Gγ | scFv16 |
|---|---|---|---|---|---|---|---|
| published (consensus) | 2.39 [2.29–2.61] | 2.75 [2.65–2.92] | 3.01 (3.01) | 2.43 | 2.29 | 2.42 | 2.30 |
| arm1 J189 | 2.25 [2.15–2.47] | 2.59 [2.47–2.74] | 2.77 (2.78) | 2.28 | 2.15 | 2.38 | 2.21 |
| arm2 J264 | 2.27 [2.27–2.55] cap 0.63 | 2.69 [2.57–2.79] | 2.87 (2.86) | 2.27 | 2.27 | 2.29 | 2.27 |
| arm3 J265 | 2.27 [2.27–2.29] cap 0.75 | 2.53 [2.29–2.70] | 2.77 (2.77) | 2.27 | 2.27 | 2.27 | 2.27 |
| published (R+A) | 2.77 [2.65–2.99] | 2.75 [2.65–2.92] | 3.00 (3.00) | – | – | – | – |
| arm1 J203 | 2.19 [2.13–2.28] | 2.18 [2.12–2.25] | 2.25 (2.26) | – | – | – | – |
| arm2 J285 | 2.27 cap 0.72 | 2.27 cap 0.77 | 2.27 (2.31) cap 0.73 | – | – | – | – |
| arm3 J288 | 2.27 cap 0.73 | 2.27 cap 0.78 | 2.27 (2.31) cap 0.80 | – | – | – | – |

Figures: `figures/locres/{consensus,local}/` (side map-only, side overlay, top map-only/overlay, peptide/pocket zoom,
each + _dark), panels `locres_<set>.svg`, colour bar `figures/locres/colorbar.*`.
