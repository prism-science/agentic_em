# EXPT_1_AG — Section 5: Particle Funnel, Stack Overlap, Rosenthal-Henderson B-Factor & Equal-N Control

All three arms' final consensus particle stacks were re-refined in dedicated evaluator workspace `W21` (`out/s5_jobs.json`, `J1120`–`J1144`) using the exact `EXPT_1` / `EXPT_2` fixed NU protocol (`refine_dynamic_mask_start_res = 1.0`, `random_seed = 10853`, `compute_use_ssd = False`, no in-job CTF refinement) across random 10%, 25%, 50%, 100% subsets plus equal-N (`N_eq = 1,366,267`, matching `arm1`'s full stack), and evaluated with the identical Section A masked phase-randomized FSC (`scripts/s5_fsc.py`, z-flipping `arm2`).

## Particle Funnel (`out/s5_funnel.json`)

| Stage | `arm1` (`J899`) | `arm2` (`J1034`) | `arm3` (`J1039`) |
|---|---:|---:|---:|
| Micrographs curated / picked (of 12,298) | 11,891 | 11,502 | 11,537 |
| Template picked (170 Å, denoised) | 14,654,178 | 14,500,812 | 13,887,986 |
| After junk-mask + inspect-picks filter | 11,934,684 | 11,140,019 | 11,768,020 |
| Extracted (`64³`, 3.64 Å/px) | 10,668,067 | 10,032,820 | 10,538,975 |
| After 4 rounds 3D hetero cleaning + dedup | 2,033,421 | 2,667,757 | 3,090,828 |
| First consensus NU (256³, 1.1375 Å/px) | 1,983,421 | 2,600,168 | 3,010,450 |
| After orientation rebalance + scale filter | 1,368,323 | 1,788,698 | 1,931,220 |
| **Final consensus & local stack** | **1,366,267** (`256³`) | **1,786,909** (`320³`) | **1,927,874** (`320³`) |

## Cross-Arm Particle Overlap (`out/s5_jaccard.json`, same micrograph, 37.5 Å mutual NN)

- `arm1` vs `arm2`: `1,051,861` shared particles (`Jaccard = 0.501`)
- `arm1` vs `arm3`: `1,082,642` shared particles (`Jaccard = 0.490`)
- `arm2` vs `arm3`: `1,431,765` shared particles (`Jaccard = 0.627`)

## Fixed-Protocol Rosenthal-Henderson B-Factor & Equal-N Control (`out/s5_bfactor.json`)

| Arm | Pixel / Nyquist (Å) | 10% (Å) | 25% (Å) | 50% (Å) | 100% Full (N → Å) | **Equal-N `1.37M` (Å)** | **B-Factor (Å²)** | Linear $R^2$ |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `arm1` | 1.1375 / 2.275 | 2.798 | 2.607 | 2.470 | 1,366,267 → 2.373 | 2.373 | **91.1** | 0.998 |
| `arm2` (z-flip) | 0.9100 / 1.820 | 2.761 | 2.550 | 2.437 | 1,786,909 → 2.316 | 2.347 | **91.5** | 0.996 |
| **`arm3`** | 0.9100 / 1.820 | 2.728 | 2.521 | 2.432 | 1,927,874 → **2.299** | **2.346** | **86.2** | 0.992 |

## Key Findings

1. **Uniformly exceptional per-particle information quality:** All three arms achieve Rosenthal-Henderson B-factors of **`86.2–91.5 Å²`** (`R² >= 0.992`), outperforming every arm of `EXPT_1` (`93.9–119.2 Å²`).
2. **Equal-N separates stack quality & pixel size from stack size:** At identical `N = 1,366,267` particles under one fixed refinement protocol, unbinned `arm3` (`2.346 Å`) and `arm2` (`2.347 Å`) tie and beat `1.1375 Å/px` `arm1` (`2.373 Å`) by `0.026 Å`. `arm3`'s further lead to `2.299 Å` at full stack comes from combining both the lowest B-factor (`86.2 Å²`, best per-particle quality) and the largest curated stack (`1.93M` particles).
3. **Fixed-protocol sanity check:** Full-stack fixed-protocol resolutions (`2.373`, `2.316`, `2.299 Å`) closely reproduce each arm's delivered consensus resolutions (`2.355`, `2.314`, `2.298 Å`), confirming that gains reflect genuinely better particle curation, CTF, and RBMC rather than NU-refinement hyperparameter tuning.
