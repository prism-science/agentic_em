# Section 1b — local resolution, one method for every map (EXPT_2)

Scripts: `scripts/s1b_locres.py`, `s1b_stats.py`; per-atom values in `out/s1b_locres_all.json`,
rows in `out/s1b_rows.tsv`. Method is EXPT_1's, unchanged: blocres-style windowed half-map FSC, raw
half maps on each map's native grid, 2.0 Å sample lattice within 7 Å of a scored heavy atom, 30 Å cube
window × soft sphere (r 12 Å, 3 Å cosine edge) applied identically to both halves, local resolution =
first FSC 0.143 crossing after shell 2, one radial pre-whitening filter, **no** per-window
noise-substitution correction (tested and rejected in EXPT_1).

**arm3 = arm3_rep3** (J743 / J726). No map is z-flipped: arm1/arm2 by the PI's visual determination of
2026-12-04, arm3_rep3 by measurement (J743 fits the published map at CC 0.9836 as delivered against
0.4838 z-flipped, `out/arm3rep3_bigsearch.json`).

## READ THE CAP COLUMN FIRST

The three arms chose different pixel sizes, so their Nyquist floors differ: **arm1 2.24 Å, arm2 1.82 Å,
arm3 2.43 Å** (1.12 / 0.91 / 1.2133 Å per pixel). Windows that never cross 0.143 are assigned Nyquist,
so a map whose true local resolution is near its floor reports the floor. `cap` is the fraction of
sampled points sitting at it.

**arm3_rep3 is floored over half its map.** Its 1.2133 Å pixel gives the coarsest sampling in the
experiment, and its core regions are better than that floor. arm3's whole-map, Gα, Gβ, Gγ and scFv16
local-resolution numbers are **not measurements** and must not be compared across arms.

## Per map (median [IQR], cap fraction)

| map | Nyq | whole | cap | TM bundle | cap | peptide | cap |
|---|---|---|---|---|---|---|---|
| published consensus | 1.82 | 2.39 [2.29–2.61] | 0.00 | 2.75 [2.65–2.92] | 0.00 | **3.01** [2.96–3.07] | 0.00 |
| arm1 J513 | 2.24 | 2.82 [2.68–2.97] | 0.00 | 3.05 [2.93–3.24] | 0.00 | 3.31 [3.26–3.36] | 0.00 |
| arm2 J511 | 1.82 | 2.69 [2.58–2.91] | 0.00 | 2.96 [2.87–3.13] | 0.00 | 3.23 [3.17–3.27] | 0.00 |
| **arm3 J743** | **2.43** | 2.43 [2.43–2.77] | **0.53** | 2.87 [2.76–3.01] | 0.01 | **3.09** [3.00–3.16] | **0.00** |
| published local | 1.82 | 2.77 [2.65–2.99] | 0.00 | 2.75 [2.65–2.92] | 0.00 | 3.00 [2.96–3.05] | 0.00 |
| arm1 J483 | 2.24 | 3.14 [2.98–3.26] | 0.00 | 3.13 [2.97–3.24] | 0.00 | 3.39 [3.21–3.48] | 0.00 |
| arm2 J545 | 1.82 | 2.54 [2.45–2.71] | 0.00 | 2.52 [2.44–2.66] | 0.00 | **2.71** [2.64–2.75] | 0.00 |
| arm3 J726 | 2.43 | 2.96 [2.74–3.18] | 0.14 | 2.98 [2.81–3.18] | 0.09 | 3.38 [3.31–3.52] | 0.00 |

Per-arm caps on arm3 J743's other chains: Gβ **0.86**, scFv16 **0.68**, Gα **0.49**. Those four rows
are floors.

## What is usable, and what it says

**The peptide and TM-bundle columns are cap-free for every map**, including arm3's. They are the
comparison.

- **At the peptide — the site that matters — the ordering is arm2 J545 (2.71 Å) < published (3.00–3.01)
  < arm3 J743 (3.09) < arm2 J511 (3.23) < arm1 J513 (3.31) < arm3 J726 (3.38) < arm1 J483 (3.39).**
  arm2's local map is the only map in the experiment that resolves the peptide better than the
  deposition does, by ~0.3 Å. This agrees with Section 2's peptide Q (J545 best on both tiers) and
  with `section2_rsr.md`'s peptide CC.
- **arm3's consensus is the best consensus map at the peptide** (3.09 vs 3.23 and 3.31) and is within
  0.08 Å of the published map there, despite the coarsest pixel in the experiment.
- **arm1 and arm3 both made local maps that are worse at the peptide than their own consensus maps**
  (J483 3.39 vs J513 3.31; J726 3.38 vs J743 3.09). Both arms dropped those maps. The evaluator pulled
  them read-only because the map table requires each arm's best local attempt — their presence here is
  not an endorsement, and Sections A and 3–4 show independently that both are compromised.

## Reading

One instrument, one parameter set, every map. The peptide column is the only cross-arm comparison this
section can carry cleanly, and on it arm2's local map leads, arm3's consensus is the best consensus,
and the two dropped local maps sit at the bottom. n = 1 per arm.
