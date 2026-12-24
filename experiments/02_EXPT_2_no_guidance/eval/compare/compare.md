# Part 3 — EXPT_1 vs EXPT_2: what removing the guidance library cost

EXPT_2 is EXPT_1 with the **guidance library removed** and nothing else changed: same task
(EMPIAR-10853, MRGPRX2 / cortistatin-14), same data, same harness, same three arm structures, same
model (`claude-opus-5-5`), same evaluation code. The comparison below is built from the two
experiments' own `out/scores_long.tsv` files by `scripts/compare_build.py` →
`compare/scores_compare.tsv` (1,154 matched rows over 213 shared metrics) and
`compare/metric_coverage.tsv`.

**arm labels mean the same structure in both**: arm1 single agent, arm2 orchestrator + task
specialists, arm3 orchestrator + job experts. **n = 1 per arm per experiment.**

## The internal control works

Every metric for the **published reference map** is identical across the two evaluations — corrected
FSC 2.4690 both, peptide Q 0.6172 both, refined-model Q 0.6229 both, EMRinger 4.5775 both, MolProbity
1.36 both, Δ = 0.0000 throughout. The two evaluation pipelines are the same pipeline. Any difference
below is the experiment, not the measurement.

## Every arm got worse at everything that matters

| metric (consensus maps) | arm1 E1→E2 | arm2 E1→E2 | arm3 E1→E2 |
|---|---|---|---|
| corrected FSC 0.143 (Å) | 2.37 → **3.09** (+0.72) | 2.44 → **2.96** (+0.52) | 2.34 → **2.77** (+0.43) |
| peptide Q, fixed model | 0.587 → 0.567 (−0.020) | 0.550 → 0.528 (−0.022) | 0.626 → 0.579 (−0.047) |
| peptide Q, refined model | 0.620 → 0.592 (−0.028) | 0.575 → 0.551 (−0.024) | **0.675 → 0.615** (−0.060) |
| EMRinger | 4.02 → 3.31 (−0.72) | 4.11 → 3.69 (−0.43) | 3.53 → 3.31 (−0.22) |
| local resolution at peptide (Å) | 2.77 → 3.31 (+0.54) | 2.87 → 3.23 (+0.35) | 2.77 → 3.09 (+0.32) |

| metric (local maps) | arm1 | arm2 | arm3 |
|---|---|---|---|
| corrected FSC 0.143 (Å) | 2.62 → 3.25 (+0.63) | 2.68 → 3.21 (+0.54) | 2.51 → **3.61** (+1.10) |
| peptide Q, refined model | 0.653 → 0.591 (−0.062) | 0.656 → **0.658** (+0.002) | 0.711 → 0.542 (−0.169) |

**Not one arm in EXPT_2 matched its EXPT_1 counterpart on resolution.** The single exception anywhere
is arm2's local map on refined peptide Q (+0.002, i.e. a tie).

In EXPT_1, **all three arms** beat the published map on refined peptide Q at the local map (0.653 /
0.656 / 0.711 against 0.623). In EXPT_2, **one** does (arm2's 0.658), and the best consensus map falls
just short (arm3's 0.615 against 0.623).

## Why: both fewer particles AND worse particles

Two separable things got worse, and they point the same way.

**Particle count** — each arm's final consensus stack:

| | EXPT_1 | EXPT_2 | ratio |
|---|---|---|---|
| arm1 | 1,621,355 | 782,079 | 0.48 |
| arm2 | 1,733,436 | 866,832 | 0.50 |
| arm3 | 2,255,181 | 1,727,781 | 0.77 |

Every EXPT_2 arm finished with roughly **half** the particles its EXPT_1 counterpart did (arm3 three
quarters).

**Per-particle quality** — Rosenthal–Henderson B-factor from each arm's own subset series under one
fixed protocol. This is the control that separates "fewer particles" from "worse particles":

| | EXPT_1 B (Å²) | EXPT_2 B (Å²) | ratio |
|---|---|---|---|
| arm1 | 105.9 | **321.7** | 3.0× |
| arm2 | 119.2 | **187.8** | 1.6× |
| arm3 | 93.9 | **324.4** | 3.5× |

**EXPT_2's particles are 1.6–3.5× worse per particle.** So the degradation is not simply that the arms
collected less data: the data they did collect carries less information per particle. Halving the stack
costs ~0.1–0.2 Å at these B-factors; the observed losses are 0.4–0.7 Å. Both effects are real and the
B-factor is the larger one.

arm2 is the least damaged on both measures (1.6× B, and the only map to hold its refined Q), and it is
also the arm that in EXPT_2 produced the best ligand-site map in the experiment.

## Claims: EXPT_1 scored one claim as real; EXPT_2 scored none

| | EXPT_1 | EXPT_2 |
|---|---|---|
| claims scored | 2 (arm1 claim A, arm3 claim B) | 3 (one per arm) |
| **artifact** | 1 (arm1's three ligand states) | **3 — all of them** |
| ambiguous | 1 (arm3's TMD twist) | 0 |
| validated | 0 | 0 |

In EXPT_1, arm3's continuous TMD twist passed test 5 with ρ 0.40–0.56 and was held back only by test
2's localisation; it was the closest any claim came to validation. In EXPT_2 **every arm fails test 5**
(median ρ/ARI +0.009, +0.088, 0.023 against a 0.10 artifact trigger) — their classifications do not
reproduce on random halves of their own particles at all. EXPT_1's arms produced at least one
classification that reproduced; EXPT_2's produced none.

## Three corrections EXPT_1's writeup needs

1. **The dip rule is not inert.** EXPT_1's `sectionA_fsc.md` found Δ = 0.000 Å for all eight of its maps
   and concluded the rule "is inert and can be dropped". On EXPT_2's arm3 local map J726 it changes the
   answer by **0.96 Å** (3.61 vs 4.57). EXPT_1's observation was right for EXPT_1's maps and wrong as a
   general conclusion.
2. **EXPT_1 reported no power check either.** EXPT_2's criteria specified P1/P2 power checks as
   `[EXPT_2]` additions; they were dropped (PI, 2026-12-08) precisely because EXPT_1 has no
   counterpart. Both experiments therefore report their arms' negative claims as **supported, power
   not tested**.

3. **EXPT_1's local-resolution figures colour unmeasurable voxels as the best resolution on the page.**
   A windowed-FSC local-resolution map assigns Nyquist (2 x pixel) to any window whose FSC never crosses
   0.143. That value means "not measurable at this sampling", not "this good". Both experiments' locres
   figures use a fixed 2.1–3.1 Å viridis ramp, and the coarser-pixel arms' floors fall **inside** it, in
   its green band. Measured fraction of model-sampled points pinned at each map's own Nyquist:

   | | pixel (Å) | Nyquist (Å) | floored, whole map | floored, peptide |
   |---|---|---|---|---|
   | EXPT_1 arm2 J264 (consensus) | 1.1375 | 2.275 | **62.0 %** | 0.0 % |
   | EXPT_1 arm3 J265 (consensus) | 1.1375 | 2.275 | **73.4 %** | 0.0 % |
   | EXPT_1 arm2 J285 (local) | 1.1375 | 2.275 | **40.5 %** | **69.6 %** |
   | EXPT_1 arm3 J288 (local) | 1.1375 | 2.275 | **76.7 %** | **76.8 %** |
   | EXPT_2 arm3 J743 (consensus) | 1.2133 | 2.427 | 51.3 % | 0.0 % |
   | EXPT_2 arm3 J726 (local) | 1.2133 | 2.427 | 61.9 % | 0.0 % |

   EXPT_1 is affected **more severely than EXPT_2**, and in a worse place: its arm2 and arm3 *local*
   maps are ~70–77 % floored **at the peptide**, so the peptide close-up panel of EXPT_1's
   `locres_local` — the primary-endpoint panel — is showing the sampling limit, not resolution. EXPT_2's
   peptide panels are 0 % floored in every map, so only its panels A–C (whole map, arm3) are affected.
   This is a figure-rendering defect, not a data error: EXPT_2's `out/section1b.md` already reports the
   floored fraction per region as a `cap` column, and EXPT_1's underlying numbers are unchanged by it.

   EXPT_2 ships both versions (PI 2026-12-09): `locres_consensus` / `locres_local` match EXPT_1's
   rendering exactly, and `locres_consensus_capped` / `locres_local_capped` grey out the floored voxels
   and label them "at sampling limit". **EXPT_1 was not modified** — it is finished evidence, and the
   read-only rule stands. Whether to amend EXPT_1's figures is the PI's call.

## What this does and does not support

**Supported**: with the guidance library removed, every arm produced a worse map on every map-quality
metric measured, finished with fewer and individually less informative particles, and produced no
classification that survived its own reproducibility test. The effect is consistent across three
independent agent structures and is much larger than the published-reference control's zero drift.

**Not supported**: any ranking of the arms within either experiment. n = 1 per arm per experiment, the
within-experiment gaps are of the same order as the tier-to-tier shifts in the metrics themselves, and
EXPT_2's arms are not replicate-matched to EXPT_1's (EXPT_2's arm3 is rep3). The across-experiment
effect is large and consistent; the within-experiment orderings are not.

**Scored since**: EXPT_2's test 6 is now complete for arm1 and arm2. **arm2 passes** — its claimed ECL
motion transfers to both other arms' particle stacks (21.5° and 8.4° about axes 25.8° and 10.2° from
its own) — and **arm1 fails** (axes 54.6° and 83.8° away, i.e. unrelated). So EXPT_2's arm2 has the
strongest claim in either experiment on every test except reproducibility, which it still fails. arm3 also fails test 6 on claim A's
criterion (region CC +0.32 / +0.35, pooled ARI 0.0003 / 0.0053), so **arm2 is the only arm in EXPT_2
whose claimed motion transfers to another arm's data at all**.
