# Section A: mask check and dip rule (2026-11-28)

Script: `scripts/fsc_check.py`; full curves in `out/fsc_check.json`; rows in `out/scores_long.tsv`.
All maps on their native grids (no resampling). One fixed soft mask from 7S8L, 5 Å dilation + 6 Å cosine edge, identical for
every map: whole model (consensus set) or receptor + peptide (local set). Interim mask: switch to the PI's refined model when it arrives.
Phase randomisation beyond the shell where the unmasked FSC first falls below 0.8 (k0), independent random phases per half;
correction from k0+2 (as RELION). Crossings linearly interpolated between shells. Resolutions in Å at FSC 0.143 unless noted.

| set | arm | job | px | unmasked | masked, uncorrected | phase-randomised FSC at the crossing | corrected (dip rule) | corrected (no dip rule) | Δ | corrected @0.5 |
|---|---|---|---|---|---|---|---|---|---|---|
| consensus | published | EMD-24896 | 0.9100 | 2.78 | 2.48 | -0.021 | 2.47 | 2.47 | +0.000 | 2.80 |
| consensus | arm1 | J189 | 0.9100 | 2.83 | 2.37 | +0.006 | 2.37 | 2.37 | +0.000 | 2.69 |
| consensus | arm2 | J264 | 1.1375 | 2.88 | 2.45 | -0.020 | 2.44 | 2.44 | +0.000 | 2.75 |
| consensus | arm3 | J265 | 1.1375 | 2.81 | 2.33 | +0.024 | 2.34 | 2.34 | +0.000 | 2.63 |
| local | published | EMD-24896 | 0.9100 | 2.78 | 2.71 | +0.016 | 2.72 | 2.72 | +0.000 | 3.48 |
| local | arm1 | J203 | 0.9100 | 3.24 | 2.60 | +0.025 | 2.62 | 2.62 | +0.000 | 3.00 |
| local | arm2 | J285 | 1.1375 | 3.63 | 2.66 | +0.016 | 2.68 | 2.68 | +0.000 | 3.00 |
| local | arm3 | J288 | 1.1375 | 3.06 | 2.51 | -0.004 | 2.51 | 2.51 | +0.000 | 3.78 |

**Dip rule (exact):** search the corrected FSC for its first 0.143 crossing starting at shell k0 + 6, where k0 is the first
shell with unmasked FSC < 0.8 (the phase-randomisation start); without the rule the search starts at k0 + 2 (the first corrected
shell). Result: no change for any map (all Δ = 0.000 Å). The dip it was written for appeared only on the resampled 0.91 Å grid,
which is no longer used for FSC, so the rule is inert and can be dropped.

**Mask check:** the phase-randomised masked FSC is ≈ 0 (−0.02 to +0.03) at every crossing, and corrected and uncorrected
resolutions agree within 0.02 Å for every map. The mask is not inflating any map, the published one included. The arms' edge
over the published consensus (2.34–2.44 vs 2.47 Å) is not a mask artefact; per the PI it is not a ranking either (n = 1, gaps ~0.1 Å).
Note: arm2 and arm3 used 1.1375 Å/px (Nyquist 2.275 Å, close to their values, so they may be pixel-limited); arm1 and the published map are at 0.91 Å/px.
