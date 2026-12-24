# Section 5 — equal-N control, B-factors and particle overlap (EXPT_2)

Scripts: `scripts/s5_cs_submit.py` (25 evaluator jobs in W14), `s5_lineage.py`, `s5_funnel.py`,
`s5_fsc.py`, `s5_bfactor.py`, `s5_jaccard.py`, `s5_wrap.py`. Rows in `out/s5_rows.tsv`.
**arm3 = arm3_rep3**; its series was resubmitted against J743 as J829–J837 (the rep1 series J619–J627
is archived at `out/s5_jobs_arm3rep1_superseded.json` and left in place on PRISM).

Fixed protocol for every subset, deliberately EXPT_1's and **not** any EXPT_2 arm's:
`nonuniform_refine_new`, `refine_dynamic_mask_start_res = 1.0`, `random_seed = 10853`.
Recorded divergence: all three EXPT_2 arms left that parameter at the CryoSPARC default of 12.0 — a
finding in its own right (`out/s5_arm_params.json`), since in EXPT_1 it was "the one non-default
setting all three arms used". Without the guidance library, no arm departed from the default.

## The funnel

| step | arm1 | arm2 | **arm3** |
|---|---|---|---|
| micrographs available | 12,298 | 12,298 | 12,298 |
| kept by curation and picked | 12,275 | 12,263 | 12,126 |
| picked | 11,385,094 | 18,211,092 | 13,125,934 |
| after pick inspection | 2,103,527 | 2,968,909 | **6,240,501** |
| extracted | 1,833,715 | 2,670,853 | **5,506,537** |
| after 2D | — | 985,753 | — |
| after decoy heterogeneous refinement | 785,924 (2 rounds) | 616,585 (2) | **1,906,721 (3)** |
| re-extracted at the refinement box | 783,746 | 980,513 | 1,906,721 |
| first consensus NU | 783,519 | 613,107 | 1,906,404 |
| after reference-based motion correction | 782,530 | — | 1,902,458 |
| 4th heterogeneous refinement (parallel branch) | — | — | 1,732,353 |
| polished ∩ clean | — | 867,880 | 1,728,840 |
| **final consensus** | **782,079** | **866,832** | **1,727,781** |

arm3 ends with roughly **twice** either other arm's particle count. The divergence is at pick
inspection: it kept 6.24 M of 13.1 M picks where arm1 kept 2.10 M of 11.4 M and arm2 2.97 M of 18.2 M.
It then cleaned with four rounds of decoy heterogeneous refinement rather than 2D selection, which it
chose deliberately ("keeps rare views and is less subjective", its route.md step 3).

## B-factors (Rosenthal–Henderson, each arm's own subsets, fixed protocol)

| arm | 10 % | 25 % | 50 % | 100 % | B (Å²) | r² | at full stack | **at equal N = 782,079** |
|---|---|---|---|---|---|---|---|---|
| arm1 | 3.320 | 3.216 | 3.167 | 3.079 | 321.7 | 0.988 | 3.079 | 3.079 |
| arm2 | 3.339 | 3.212 | 3.052 | 2.970 | **187.8** | 0.984 | 2.970 | 2.976 |
| **arm3** | 3.115 | 3.030 | 2.978 | **2.918** | 324.4 | **0.999** | **2.918** | 2.977 |

**This is the most important control in the experiment.** arm3's final map is the best in EXPT_2
(2.918 Å) — but at equal particle count the three arms are **2.977 / 2.976 / 3.079 Å**, i.e. arm3 and
arm2 are indistinguishable and arm1 trails by ~0.10 Å. **arm3's advantage is particle count, not
per-particle data quality.**

arm2 has much the best B-factor (187.8 vs ~322 for both others): its particles improve fastest per
added particle, so it extracts more from each one. arm3's r² of 0.999 is the cleanest fit of the three.

Measured directly rather than extrapolated, the equal-N subsets give arm3 2.858 Å, arm2 2.948 and
arm1 3.044 (`out/s5_fsc.json`) — the same ordering, with arm3 ahead by ~0.09 Å. The two instruments
disagree by about that much; neither supports a gap of the size the headline numbers suggest.

## Particle overlap between arms (Jaccard, 37.5 Å match radius)

| pair | Jaccard |
|---|---|
| arm1 – arm2 | 0.206 |
| arm1 – arm3 | 0.209 |
| arm2 – arm3 | **0.241** |

The three arms selected **largely different particles from the same micrographs** — about a fifth of
each pair's union is shared. They are not three routes to the same stack; they are three different
stacks. That is worth holding on to when reading any cross-arm comparison, and it is the reason the
equal-N control above is a control on *count* and not on *identity*.

## Reading

Remove the particle-count advantage and EXPT_2's three arms produce maps within ~0.10 Å of each other,
from largely disjoint particle sets, at very different compute costs (`section7.md`). n = 1 per arm.
