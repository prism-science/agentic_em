# Section 5 — particles (rep1, n = 1; raw values, not a ranking)

## Funnel (out/s5_funnel.json; scripts/s5_lineage.py)
Source: P4 job.json files, copied read-only to harness/tmp/s5_jobs. Lineage is traced from each arm's final consensus job.
No arm ran 2D classification: all three cleaned their template picks with 3–4 rounds of heterogeneous refinement against
decoy volumes, then removed duplicates, re-extracted, rebalanced orientations and filtered on per-particle scale.

| step | arm1 | arm2 | arm3 |
|---|---|---|---|
| micrographs picked (of 12,298) | 12,057 | 11,587 | 11,919 |
| picked (template picker) | 15,931,379 | 14,040,730 | 16,029,869 |
| after pick filtering (junk / NCC / power) | 9,844,594 | 9,650,310 | 13,217,337 |
| extracted | 8,834,981 | 8,786,611 | 11,791,394 |
| after 3D cleaning (heterogeneous refinement) | 2,730,193 (3 rounds) | 2,547,824 (4 rounds, two random halves) | 3,385,346 (4 rounds) |
| after duplicate removal | 2,730,009 | 2,547,822 | 3,385,312 |
| first consensus NU refinement | 2,660,875 | 2,483,343 | 3,296,193 |
| after orientation rebalancing | 2,128,633 | 2,134,856 | 2,822,952 |
| after per-particle scale filter | 1,623,289 | 1,737,343 | 2,258,361 |
| **final consensus refinement N** | **1,621,355 (J189)** | **1,733,436 (J264)** | **2,255,181 (J265)** |
| final local refinement N | 1,603,097 (J203) | 1,716,088 (J285) | 2,255,181 (J288) |

## Equal-N control and B-factor subsets (running)
PI-approved CryoSPARC jobs in a separate workspace, W8 "eval_rep1 (evaluator only)" in P4. The arms' broker only lists
and reads their own workspace and preprocessing, and their pods only mount their own job directories, so no run can
see these jobs. The arms' finished jobs are only used as inputs; nothing in W5/W6/W7 is changed.
Job list and parameters: `out/s5_jobs.json`; submission script: `scripts/s5_cs_submit.py`.

Fixed protocol, the same for every job: Non-uniform refinement, CryoSPARC v5.1.2 defaults, plus dynamic mask start 1.0 Å
(the one non-default setting all three arms used in their final NU), random seed 10853, no SSD cache, no in-job CTF
refinement. Reference = the arm's own final consensus volume (default 30 Å initial low-pass). Particles = the arm's own
final consensus stack, as the arm extracted it (arm1 320 px at 0.91 Å; arm2/arm3 256 px at 1.1375 Å).

- Equal N = 1,621,355 (arm1's whole final stack, the smallest). arm2 and arm3 get random subsets of that size.
- B-factor subsets: random 10 / 25 / 50 % of each arm's own final stack, plus 100 % (the whole stack). arm1's 100 % job
  is also its equal-N job.
- 14 NU refinements in total, run on the shared lanes astera-gpu-burst and astera-gpu-burst2 (4 × H200).

## Overlap between arms (out/s5_jaccard.json; scripts/s5_pull_locations.py, s5_jaccard.py)
Final consensus stacks (J189 / J264 / J265). Particle locations were read in memory on the master, read-only. All three
arms' coordinates refer to the same motion-corrected micrographs (5760 × 4092, 0.91 Å). Matching: same micrograph,
one-to-one mutual nearest neighbours within 37.5 Å (half the 75 Å particle radius; the arms picked with 150–160 Å diameter).
The result barely changes at 20 or 60 Å, so shared particles are essentially the same picks.

| pair | matched | Jaccard | share of first arm | share of second arm |
|---|---|---|---|---|
| arm1–arm2 | 967,321 | 0.405 | 0.60 | 0.56 |
| arm1–arm3 | 1,279,774 | 0.493 | 0.79 | 0.57 |
| arm2–arm3 | 1,349,199 | 0.511 | 0.78 | 0.60 |

## Equal-N and B-factor results (out/s5_fsc.json, out/s5_bfactor.json; figures/particles/bfactor.*)
All 25 jobs completed (2026-11-29). Half maps were copied read-only (sha256) to maps/s5/. Resolution = our corrected masked
FSC 0.143 (Section A code: whole-model mask, 5 Å + 6 Å cosine edge, phase-randomisation corrected), native grid. Every new
map is in its arm's original frame and hand: the 7S8L pose moved 0.2–0.3 Å from the original pose.

| arm | 10 % | 25 % | 50 % | 100 % (whole stack) | equal N (1,621,355) | arm's own final map (Section A) | B (Å²) |
|---|---|---|---|---|---|---|---|
| arm1 | 2.75 (162k) | 2.59 (405k) | 2.50 (811k) | 2.38 (1.62M) | 2.38 | 2.37 (J189) | 106 |
| arm2 | 2.79 (173k) | 2.70 (433k) | 2.54 (867k) | 2.46 (1.73M) | 2.45 | 2.44 (J264) | 119 |
| arm3 | 2.75 (226k) | 2.55 (564k) | 2.41 (1.13M) | 2.36 (2.26M)* | 2.38 | 2.34 (J265) | 94 |

\* arm3 at 100 % is within 0.1 Å of its Nyquist limit (2.275 Å), so that point is pixel-limited and B for arm3 is a
lower bound on its quality (an upper bound on B).
- The fixed protocol reproduces each arm's own final map within 0.01–0.02 Å, so the arms' final NU settings added
  little. At equal N, arm1 and arm3 tie (2.38 Å) and arm2 is 0.07 Å worse. arm3's extra 0.63M particles buy
  only 0.02 Å.
- arm2 is worse at every subset size, so its gap is in particle quality, not count. Its 25 % point is an outlier.
- B = 2 / slope of 1/d² on ln N (Rosenthal & Henderson 2003), four points per arm, n = 1. Treat differences of ~10 Å²
  as within noise.

## Sections 2 and 1b rerun on the fixed-protocol maps (out/s5_fit_q.json, s5_cctbx.json, s5_emringer.json, s5_locres_stats.json)
The unchanged scripts (s2_fit_q, s2_cctbx, s2_emringer, s1b_locres, s1b_stats) were run through scripts/s5_wrap.py, with
only inputs and outputs redirected, so the earlier results are untouched. Same model and steps; consensus set only.
cctbx resolution parameter = our corrected FSC from s5_fsc.json. pep_inside_equal_volume in s5_fit_q.json was measured on
the original figure maps and is not valid; ignore it.

| map | N | FSC 0.143 (Å) | Q peptide | Q contact sc | Q receptor | CC_mask | FSC_model 0.5 (Å) | EMRinger | locres TM median | locres peptide mean |
|---|---|---|---|---|---|---|---|---|---|---|
| arm1, equal N = whole stack | 1.62M | 2.38 | 0.589 | 0.593 | 0.699 | 0.858 | 2.66 | 4.36 | 2.59 | 2.82 |
| arm2, equal N | 1.62M | 2.45 | 0.546 | 0.516 | 0.677 | 0.848 | 2.74 | 3.94 | 2.69 | 2.93 |
| arm3, equal N | 1.62M | 2.38 | 0.610 | 0.633 | 0.688 | 0.857 | 2.66 | 3.29 | 2.66 | 2.92 |
| arm2, whole stack | 1.73M | 2.46 | 0.545 | 0.509 | 0.675 | 0.845 | 2.74 | 4.11 | 2.69 | 2.93 |
| arm3, whole stack | 2.26M | 2.36 | 0.617 | 0.634 | 0.687 | 0.857 | 2.58 | 3.40 | 2.55 | 2.78 |

- The fixed protocol reproduces the arms' own maps: compare Section 2 (J189 Q pep 0.587, J264 0.550, J265 0.626).
- At equal N the peptide order is unchanged: arm3 > arm1 > arm2 (Q 0.61 / 0.59 / 0.55; contact side chains 0.63 / 0.59 /
  0.52). arm2's weak peptide density therefore isn't about particle count or refinement settings.
- arm3's extra particles help the receptor core (TM local resolution 2.66 → 2.55 Å) and the peptide's local resolution
  (2.92 → 2.78 Å), but not peptide Q (0.610 → 0.617).
- Local resolution of arm2/arm3 is again floored at Nyquist over the G proteins (62–93 % of atoms). TM and peptide are
  below the floor and comparable.
- EMRinger keeps its Section 2 bias (deposited model) and ranks the arms differently from Q, so it isn't used for ranking.
