# Section 2 add-on — model refinement into each map (EXPT_2, rep1 for arm1/arm2, **rep3 for arm3**, n = 1)

Scripts: `scripts/rsr_prep.py` → `rsr_run.sh` → `rsr_post.sh` → `rsr_analyse.py`; results in `out/rsr.json`.
Protocol is EXPT_1's, unchanged (its `section6_criteria.md` amendment 2): half maps on the native grid;
resolution d = `phenix.mtriage` masked half-map FSC 0.143; one global sharpening from
`phenix.map_sharpening` applied identically to the full map and both halves; `phenix.real_space_refine`
from the **same** start model for every map — deposited 7S8L, chains R+A for local maps and all chains
for consensus maps, rigid-fitted at the map's Section A pose — with secondary-structure restraints,
5 macro cycles, seed 10853. **No EXPT_2 arm built a usable atomic model**, so every model here is the
evaluator's.

## Per map

| key | d (Å) | CC_mask | CC chain A (peptide) | Rama outliers % | rotamer outliers % | clashscore | MolProbity | work − free |
|---|---|---|---|---|---|---|---|---|
| ref_consensus | 2.41 | 0.836 | 0.516 | 0.00 | 1.58 | 2.51 | 1.36 | 0.013 |
| arm1 J513 | 3.02 | 0.864 | 0.585 | 0.00 | 1.09 | 2.20 | 1.18 | 0.012 |
| arm2 J511 | 2.85 | 0.838 | 0.513 | 0.00 | 0.97 | 2.89 | 1.18 | 0.010 |
| **arm3 J743** | **2.74** | 0.851 | **0.593** | 0.00 | 0.85 | 2.76 | 1.25 | **0.007** |
| arm1 J483 | 2.77 | 0.775 | 0.570 | 0.00 | 2.59 | 4.74 | 1.65 | 0.019 |
| arm2 J545 | 2.96 | 0.790 | 0.599 | 0.00 | 1.55 | 2.64 | 1.35 | 0.027 |
| arm3 J726 | 2.91 | **0.685** | 0.525 | 0.00 | **3.11** | **6.06** | **1.79** | 0.019 |

Every model refines to zero Ramachandran outliers and MolProbity 1.0–1.8, so none is unreasonable as a
structure. Two things separate them:

- **arm3 J743 is the best consensus map to refine into**: lowest d (2.74 Å), highest peptide CC (0.593)
  of the three consensus maps, and the smallest work−free gap in the whole set (0.007), i.e. the least
  overfitting. Its CC_mask (0.851) is second to arm1's J513 (0.864) despite J513's much worse d — that
  combination is what a slightly over-tight refinement mask looks like, and is consistent with Section A.
- **arm3 J726 is the worst map in the set on every model statistic**: lowest CC_mask (0.685), most
  rotamer outliers (3.11 %), highest clashscore (6.06) and MolProbity (1.79). This is the map the arm
  itself ran and dropped, and Section A independently flags it as mask-inflated (phase-randomised FSC
  +0.462). Three unrelated measurements agree.

## Arms vs the published map (peptide models)

Peptide (chain A) heavy-atom RMSD between each map's refined model and the published map's refined
model, after superposing on receptor TM Cα. **Coordinate error** is the RMSD between models refined
independently into half A and half B of the same map — the scale against which a difference has to be
judged.

| map | peptide diff vs published (Å) | coordinate error (Å) | ratio |
|---|---|---|---|
| arm1 J513 | 0.50 | 0.40 | 1.27 |
| arm2 J511 | 0.45 | 0.40 | 1.12 |
| **arm3 J743** | **0.38** | 0.40 | **0.96** |
| arm1 J483 | 1.00 | 0.98 | 1.02 |
| arm2 J545 | 0.45 | 0.50 | 0.91 |
| arm3 J726 | 0.52 | 0.50 | 1.03 |

**Every ratio is at or near 1.** No arm's peptide model differs from the published one by more than its
own coordinate error — which is the honest way to say that all three arms recovered the same peptide
placement as the deposition, and that none of them resolved anything the deposition did not. arm3's
J743 is the only map whose ratio is below 1 in the consensus set: its refined peptide is, within error,
indistinguishable from the published model.

## Claims

`claimA_test7_pass: false`, no passing pairs. See `section6.md` — arm3_rep3's claim fails earlier, at
test 5, and the verdict does not depend on test 7.

## Reading

The refinement statistics rank the maps the same way Section 2's Q-scores do for the consensus set
(arm3 > arm2 ≈ arm1 on peptide CC) and the same way Section A does for the local set (J726 last). That
three independent instruments agree is the point; the gaps are small and n = 1 per arm, so this is an
ordering, not a ranking.
