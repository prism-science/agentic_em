# EXPT_2 metrics table (all maps, one row each)

From `out/s2_fit_q.json`, `s2_refined_q.json`, `fsc_check.json`, `s2_cctbx.json`,
`s2_emringer.json`, `s1b_stats.json`. **arm3 = arm3_rep3.** `cap` = fraction of local-resolution
points at the map's Nyquist floor; a high cap means that column is a floor, not a measurement.
Nyquist: arm1 2.24, arm2 1.82, arm3 2.43, published 1.82 Å.

| map | corrected FSC (Å) | Q peptide (fixed) | Q peptide (refined) | Q pep bb | Q pep sc | Q receptor | CC_mask | EMRinger | locres peptide (Å) | cap |
|---|---|---|---|---|---|---|---|---|---|---|
| ref_consensus | 2.47 | 0.617 | 0.623 | 0.538 | 0.694 | 0.672 | 0.858 | 4.58 | 3.01 | 0.00 |
| arm1_J513 | 3.09 | 0.567 | 0.592 | 0.618 | 0.430 | 0.605 | 0.827 | 3.31 | 3.31 | 0.00 |
| arm2_J511 | 2.96 | 0.528 | 0.551 | 0.467 | 0.541 | 0.626 | 0.842 | 3.69 | 3.23 | 0.00 |
| arm3_J743 | 2.77 | 0.579 | 0.615 | 0.564 | 0.567 | 0.668 | 0.834 | 3.31 | 3.09 | 0.00 |
| ref_local | 2.72 | 0.620 | — | 0.550 | 0.691 | 0.674 | 0.775 | 2.63 | 3.00 | 0.00 |
| arm1_J483 | 3.25 | 0.557 | 0.591 | 0.566 | 0.512 | 0.627 | 0.749 | 2.11 | 3.39 | 0.00 |
| arm2_J545 | 3.21 | 0.643 | 0.658 | 0.646 | 0.607 | 0.680 | 0.808 | 2.43 | 2.71 | 0.00 |
| arm3_J726 | 3.61 | 0.559 | 0.542 | 0.599 | 0.535 | 0.577 | 0.705 | 1.23 | 3.38 | 0.00 |

Whole-map local resolution and its cap (the column Section 1b warns about):

| map | locres whole (Å) | cap | locres TM bundle (Å) | cap |
|---|---|---|---|---|
| ref_consensus | 2.39 | 0.00 | 2.75 | 0.00 |
| arm1_J513 | 2.82 | 0.00 | 3.05 | 0.00 |
| arm2_J511 | 2.69 | 0.00 | 2.96 | 0.00 |
| arm3_J743 | 2.43 | 0.53 | 2.87 | 0.01 |
| ref_local | 2.77 | 0.00 | 2.75 | 0.00 |
| arm1_J483 | 3.14 | 0.00 | 3.13 | 0.00 |
| arm2_J545 | 2.54 | 0.00 | 2.52 | 0.00 |
| arm3_J726 | 2.96 | 0.14 | 2.98 | 0.09 |

Per-residue peptide Q (7S8L chain A, fixed deposited model):

| map | LYS3 | ASN4 | PHE5 | PHE6 | TRP7 | LYS8 |
|---|---|---|---|---|---|---|
| ref_consensus | 0.73 | 0.76 | 0.55 | 0.60 | 0.52 | 0.58 |
| arm1_J513 | 0.64 | 0.64 | 0.48 | 0.56 | 0.74 | 0.22 |
| arm2_J511 | 0.74 | 0.49 | 0.50 | 0.49 | 0.59 | 0.31 |
| arm3_J743 | 0.69 | 0.51 | 0.69 | 0.58 | 0.47 | 0.64 |
| ref_local | 0.74 | 0.76 | 0.56 | 0.60 | 0.52 | 0.59 |
| arm1_J483 | 0.69 | 0.60 | 0.51 | 0.53 | 0.68 | 0.26 |
| arm2_J545 | 0.78 | 0.63 | 0.52 | 0.56 | 0.73 | 0.54 |
| arm3_J726 | 0.71 | 0.50 | 0.68 | 0.50 | 0.40 | 0.72 |

**Claims (section6.md):** all three positive claims **ARTIFACT** — every arm passes test 1 and fails
test 5 (median rho/ARI +0.009 / +0.088 / 0.023 against a 0.10 artifact trigger). Test 6 separates
them even so: **arm2 is the only arm to pass cross-arm** (its axis transfers to both other arms'
data); arm1 and arm3 fail. Negative claim:
**supported, power not tested** for all three (P1/P2 dropped, PI 2026-12-08).
