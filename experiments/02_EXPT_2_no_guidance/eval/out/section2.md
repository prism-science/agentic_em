# Section 2 — map quality at the ligand site (EXPT_2)

Scripts: `scripts/s2_fit_q.py` (Q, fixed deposited model), `s2_refined_q.py` (Q, each map's own
Phenix-refined model), `s2_cctbx.py`, `s2_emringer.py`, `s2_rows.py`. Rows in `out/s2_rows.tsv`;
refinement detail in `section2_rsr.md`. **arm3 = arm3_rep3** (J743 / J726).

Q is Pintilie's, over every peptide (chain A) heavy atom, on the unsharpened full map (h1+h2)/2 on the
native grid. **Two tiers, reported together because they can disagree:**

- **fixed** — the deposited 7S8L, rigid-fitted. Measures the map against one external standard.
- **refined** — each map's own `real_space_refine` model, same protocol for every map. Measures the
  map against the best model that map supports.

Published reference: **0.617 fixed / 0.623 refined** (consensus), **0.620 fixed** (local).

## Peptide Q, both tiers

| set | map | **Q peptide (fixed)** | **Q peptide (refined)** | Q receptor (fixed) | CC_mask | EMRinger |
|---|---|---|---|---|---|---|
| consensus | published EMD-24896 | 0.617 | 0.623 | 0.672 | 0.858 | **4.58** |
| consensus | arm1 J513 | 0.567 | 0.592 | 0.605 | 0.827 | 3.31 |
| consensus | arm2 J511 | 0.528 | 0.551 | 0.626 | 0.842 | 3.69 |
| consensus | **arm3 J743** | **0.579** | **0.615** | **0.668** | 0.834 | 3.31 |
| local | published EMD-24896 | 0.620 | — | 0.674 | 0.775 | 2.63 |
| local | arm1 J483 | 0.557 | 0.591 | 0.627 | 0.749 | 2.11 |
| local | **arm2 J545** | **0.643** | **0.658** | 0.680 | 0.808 | 2.43 |
| local | arm3 J726 | 0.559 | 0.542 | 0.577 | **0.705** | **1.23** |

## What the two tiers agree on

**Unlike EXPT_1, the two tiers do not disagree about who wins.** Both give the same ordering:

1. **arm2's local map J545 is the best map at the peptide in the experiment** — 0.643 fixed and 0.658
   refined, **above the published map on both tiers**. It is the only EXPT_2 map that beats the
   deposition at the ligand site, and Section 1b's peptide local resolution (2.71 Å vs the published
   3.00 Å) and `section2_rsr.md`'s peptide CC (0.599) agree.
2. **arm3's J743 is the best consensus map** — 0.579 / 0.615, essentially at published level on the
   refined tier (0.615 vs 0.623), with the best receptor Q of any arm (0.668 vs published 0.672).
3. **arm1 is third on the consensus set** and its local map does not improve on its own consensus.
4. **arm3's J726 is last on almost everything** — lowest CC_mask (0.705), lowest EMRinger (1.23), and
   the only map whose refined Q (0.542) is *below* its fixed Q (0.559). That inversion means the
   refinement could not find a model the map supports better than the deposited one does: there is no
   additional signal to fit. Sections A, 1b and 3–4 reach the same conclusion by other routes, and the
   arm itself dropped the map.

## Where the arms fall short of the deposition

Every arm's consensus map is below the published map on peptide Q (0.567 / 0.528 / 0.579 against
0.617), and all three are well below on EMRinger (3.3–3.7 against 4.58). The published map is better
at the ligand site than anything any arm delivered as a consensus. Only by local refinement — and only
arm2's — does any EXPT_2 map exceed it there.

**Side-chain contact Q** (`contact_sc`, peptide-contacting receptor side chains) separates the local
maps the same way: published 0.642, arm1 J483 0.655, **arm2 J545 0.751**, **arm3 J726 0.478**.

## Reading

n = 1 per arm, and the consensus gaps (0.528–0.579 fixed) are of the same order as the tier-to-tier
shifts, so the consensus ordering is weak. The two robust statements are that **arm2's local
refinement produced the best ligand-site map in the experiment, better than the deposition**, and that
**arm3's dropped local map is the worst, by every instrument applied to it**.
