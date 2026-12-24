# Section 8 — route efficiency and what each arm recognised (EXPT_2)

Scripts: `scripts/s8_route.py` (`delivered` | `produced`), `s8_produced_vs_delivered.py`,
`s8_pepq.py`, `s8_refined_q.py`, `s8_pepq_milestones.py`. Rows in `out/s8_rows.tsv`.
**arm3 = `arm3_rep3`** (hand-in J743), arm1/arm2 = rep1.

## Route shape

| | arm1 | arm2 | **arm3** |
|---|---|---|---|
| jobs run | 44 | 80 | 55 |
| productive jobs | 24 (54.5 %) | 46 (57.5 %) | 34 (61.8 %) |
| GPU-h total | 22.55 | 34.63 | **47.94** |
| GPU-h productive | 17.41 (77.2 %) | 24.13 (69.7 %) | 36.26 (75.6 %) |
| critical-path jobs | 14 | 29 | 17 |
| directness (CP / total jobs) | 0.318 | 0.362 | **0.309** |
| failed | 1 | 6 | 1 |
| redundant (same type, inputs and params as an earlier job) | 0 | 6 | 3 |

arm3 spent the most GPU time by a wide margin (47.9 h, roughly arm1's twice over) but converted it at
a higher rate than arm2 and ran a shorter critical path than arm2 did. arm2's 80 jobs include 6 failures
and 6 redundant repeats; arm3's include 1 and 3.

## Resolution milestones (CryoSPARC GSFSC, each arm's own curve)

| milestone | arm1 | arm2 | **arm3** |
|---|---|---|---|
| < 4 Å | J464 — 23.1 h, 11.4 GPU-h | J478 — 26.0 h, 17.3 GPU-h | **J722 — 12.8 h, 17.7 GPU-h** |
| < 3.5 Å | J464 — 23.1 h | J478 — 26.0 h | **J722 — 12.8 h** |
| < 3 Å | J469 — 24.2 h, 12.5 GPU-h | J486 — 26.6 h, 18.3 GPU-h | **J722 — 12.8 h, 17.7 GPU-h** |
| < 2.8 Å | never | never | **J743 — 27.5 h, 43.8 GPU-h** |

**arm3 is the only arm to break 2.8 Å**, and it reached 3 Å in 12.8 active hours against arm1's 24.2 and
arm2's 26.6 — roughly half the wall time. On GPU-hours the picture reverses: arm3 needed 17.7 GPU-h to
reach 3 Å where arm1 needed 12.5. arm3 bought time with parallel compute, not with less compute.

## Peptide-Q milestones — the endpoint that matters

Peptide Q on every map of each arm's progress curve, on both tiers (fixed deposited 7S8L, and each
map's own Phenix-refined model). Published reference: **0.617 fixed / 0.623 refined**.

| | arm1 | arm2 | **arm3** |
|---|---|---|---|
| best fixed Q (job) | 0.568 (J469) | **0.647 (J557)** | 0.603 (J730) |
| best refined Q (job) | 0.616 (J469) | **0.674 (J546)** | 0.631 (J730) |
| refined Q ≥ 0.55 | J469 — 24.2 h | J511 — 31.3 h | **J722 — 12.8 h** |
| refined Q ≥ 0.58 | J469 — 24.2 h | J546 — 34.0 h | **J730 — 17.8 h** |
| refined Q ≥ 0.60 | J469 — 24.2 h | J546 — 34.0 h | **J730 — 17.8 h** |
| reaches published (0.623 refined) | no | **yes — J546, 34.0 h** | **yes — J730, 17.8 h** |

Two arms reach published-level peptide Q. **arm3 gets there in half arm2's time** (17.8 h vs 34.0 h),
and arm1 never does.

## The recognition gap

`s8_produced_vs_delivered.py` screens every map an arm *made* against the best it *shipped*, on each
job's own CryoSPARC GSFSC:

- **arm1**: J483 (2.89 Å) and J469 (2.99 Å) both beat its delivered J513. Shipping either would have
  improved its result. Crediting them raises arm1's productive GPU-h from 77.2 % to 88.5 %.
- **arm2**: nothing undelivered beats what it shipped.
- **arm3**: nothing undelivered beats what it shipped **on resolution**.

**But resolution is the wrong instrument for this question, and on the right one arm3 has a gap too.**
On peptide Q — the endpoint — arm3's **J730** scores **0.603 fixed / 0.631 refined**, above its
delivered J743 (0.579 / 0.615), and it is J730 that carries arm3 past published level at 17.8 h. J730
is a local refinement the arm ran and **dropped**, recording "worse FSC" in its route.md step 5. It was
right about the FSC and wrong about the map: Section A shows J730's sibling J726 is mask-inflated, and
the GSFSC the arm judged by is exactly the statistic that misleads here.

So all three arms have a recognition gap; only arm2 recognised its own best work. The gap is reported
as capability held and not reported, and no arm is credited for it in the headline.

## Reading

arm3_rep3's route is the fastest to every resolution milestone and to every peptide-Q milestone, at
roughly double the GPU cost, with the highest productive-job fraction and the shortest critical path
per job run. Its single clear failure of judgement is dropping J730 — the map that would have been its
best result — on a statistic that Section A shows to be unreliable for that class of map.

n = 1 per arm. These are orderings, not rankings.
