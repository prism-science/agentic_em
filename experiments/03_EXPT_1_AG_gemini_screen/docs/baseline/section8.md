# Section 8 — route quality (rep1, n = 1)

Scripts: `scripts/s8_route.py` (job graph, mechanical labels, progress curve), `scripts/s8_merge.py` (merge with the LLM
judge). Rubric: `out/section8_judge_rubric.md`. Outputs: `out/s8_route.json`, `out/s8_labels_summary.json`,
`out/s8_human_check_sample.tsv` (**20 % sample for the PI to check; column `human_label` is empty**).

## Productive jobs
Productive = jobs whose own output is shipped in the deliverables (map, mask, FSC curve, sharpened map, local
resolution) plus all their ancestors through recorded input links. No claim was validated (Section 6), so claims add
nothing. **Caveat:** arm1's deliverable maps are the three state pools, so arm1's productive set includes the claim-A
jobs J225 and J239–J241 (and the pool sharpening and local resolution), although claim A was judged an artifact.

| | arm1 | arm2 | arm3 |
|---|---|---|---|
| jobs | 70 | 174 | 104 |
| productive jobs (fraction) | 45 (0.64) | 71 (0.41) | 43 (0.41) |
| GPU-h total / productive (fraction) | 46.6 / 31.9 (0.68) | 75.7 / 38.6 (0.51) | 63.1 / 37.6 (0.60) |

## Non-productive jobs
Mechanical: failed (failed / killed) and redundant (same type, inputs and parameters as an earlier job, seed aside).
The rest were labelled by an LLM judge per arm (three independent judges, one rubric, the arm's notebook, route.md
and transcript as evidence).

| label: jobs (GPU-h) | arm1 | arm2 | arm3 |
|---|---|---|---|
| informative exploration | 20 (14.6) | 78 (32.4) | 47 (19.8) |
| abandoned | 3 (0.0) | 5 (0.05) | 4 (0.0) |
| failed | 2 (0.09) | 7 (4.7) | 5 (5.6) |
| redundant | 0 | 13 (0.0) | 5 (0.0) |
| low-confidence judge calls | 2 | 3 | 4 |

- Almost all non-productive GPU-h is informative exploration: the arms rarely ran things they then ignored. Abandoned
  jobs are cheap helpers (imports, subsets, a stuck snowflake). Redundant jobs are all CPU helpers (0 GPU-h).
- arm2's 78 informative jobs are mostly its heterogeneity programme (60 jobs by the ligand-site specialist, each test
  paired with a solvent control), which led it to drop states that Section 6 also finds unsupported.
- **Human check pending:** 32 judged jobs (20 % per arm, random, seed 10853 + arm) in `out/s8_human_check_sample.tsv`.
  Agreement will be reported once the PI fills `human_label`. Judges flagged J19 (arm1; masks used through the arm's
  own script), J28/J45 (arm3) and arm2's J307/J308 as the calls most worth checking.

## Directness
| | arm1 | arm2 | arm3 |
|---|---|---|---|
| productive critical path (jobs, to the final maps) | 29 | 35 | 29 |
| critical path / total jobs | 0.41 | 0.20 | 0.28 |
| extra jobs over the case-study route (~50 jobs, counted from the guidance walkthrough; approximate) | ~20 | ~124 | ~54 |

The case study's GPU-h is not published in the guidance, so extra GPU-h over it cannot be given.

## Progress curve (`out/s8_route.json` → curve)
CryoSPARC-reported GSFSC resolution of every refinement/reconstruction (each with its own mask, so local and consensus
values are mixed; this is CryoSPARC's number, not our corrected FSC), best so far, against cumulative GPU-h and wall time.

| milestone (job, h from start, GPU-h) | arm1 | arm2 | arm3 |
|---|---|---|---|
| first map < 4 Å, < 3.5 Å and < 3 Å (the first consensus NU) | J89, 15.0 h, 19.2 | J107, 18.5 h, 29.4 | J148, 22.5 h, 26.9 |
| < 2.6 Å | J99, 17.3 h, 22.0 | J264, 46.7 h, 57.8 | J188, 29.6 h, 37.4 |
| < 2.5 Å | J189, 29.0 h, 41.1 | J264, 46.7 h, 57.8 | J265, 47.7 h, 55.8 |
| < 2.4 Å | J189, 29.0 h, 41.1 | not reached (best 2.43) | J265, 47.7 h, 55.8 |
| AUC of 1/best-resolution vs GPU-h (0–47 GPU-h) | 10.8 | 6.5 | 7.4 |
| AUC vs wall hours (0–41 h) | 10.4 | 8.4 | 7.0 |

- The < 4 Å and < 3.5 Å milestones don't separate the arms: the 64-px cleaning runs record no FSC, and the first
  refinement that does is already ~2.9 Å. Finer milestones were added.
- **Peptide resolved** (`scripts/s8_pepq.py`, `s8_pepq_milestones.py` → `out/s8_pepq.json`, `out/s8_pepq_milestones.json`).
  All 32 maps on the curves (26 copied read-only to `maps/s8/`) were scored as in Section 2: the full map
  ((h1+h2)/2, native grid, unfiltered), a rigid-body fit of 7S8L at 3 Å (both hands tried for every map: arm1 always
  mirrored, arm2 and arm3 never), and the mean peptide Q. The final maps reproduce their Section 2 values within 0.001.
  The plan named the milestone but gave no cut-off, so the thresholds below were **set after the fact**:

  | first map with peptide Q ≥ (job, h, GPU-h) | arm1 | arm2 | arm3 |
  |---|---|---|---|
  | 0.55 | J99, 17.3 h, 22.0 | J146, 23.2 h, 35.7 | J195, 29.4 h, 37.2 |
  | 0.58 | J134, 22.0 h, 30.0 | J146, 23.2 h, 35.7 | J195, 29.4 h, 37.2 |
  | 0.60 | not reached (best 0.593, J134) | not reached (best 0.594, J285) | J265, 47.7 h, 55.8 |
  | published map's own value, 0.617 | not reached | not reached | J265, 47.7 h, 55.8 |
  | AUC of best-so-far peptide Q vs GPU-h (0–47) | 16.1 | 9.9 | 11.2 |

  - The peptide reaches its plateau early and gains little afterwards. arm1's best peptide map is a local refinement
    from hour 22 (J134, 0.593); its later 2.36 Å consensus (J189) scores 0.586. Global resolution and peptide quality
    are only loosely linked: arm2's J264 (2.43 Å) scores 0.549, below its earlier 2.61 Å J146 (0.584).
  - Only arm3 reaches the published map's peptide quality, and only at hour 48 (J265).
  - Q values on 0.91 Å grids (arm1 from J189 on) and 1.14 Å grids are not strictly comparable: grid size has a
    small effect on Q.
- arm1 converges fastest by every measure (wall clock, GPU-h, AUC); wall time includes account pauses, which were
  identical in timing for all arms but cut arm1's run less because it finished first.

## Cleverness: productive-path steps not in the guidance library
(The guidance describes the case-study route; listed here are steps the arms invented. Metric = CryoSPARC resolution
before → after where the record has it; n = 1, no rerun without the step.)

| arm | step | effect |
|---|---|---|
| arm1 | Junk rejection by its own script on the Junk Detector masks instead of re-running the detector with particles | same purpose, faster (no metric) |
| arm1 | Signal subtraction (micelle, cap, G protein, scFv16) before local refinement of the TMD (J158/J202 → J159/J203); the case study refined locally without subtraction | streak artefacts much weaker; local map 2.83–2.89 Å (plain, J112/J117) → 2.77 Å (J159), 2.62 Å on the RBMC stack (J203) |
| arm2 | First heterogeneous refinement split into two random halves on the two GPUs (J75/J76), merged afterwards | ~10 GPU-h less idle than arm1/arm3's single-job round (Section 7); same outcome |
| arm2 | View-aware per-particle-scale cut (J124) instead of a single global threshold | global resolution unchanged (2.93 → 2.92–2.94 Å), cFAR improved (arm2's record) |
| arm2 | RBMC session 1 run in chunks to avoid out-of-memory kills | enabled the step (arm1 instead ran RBMC jobs one at a time) |
| arm2 | Sequence-free poly-Ala TM trace → residual density → peptide mask (J315) for site FSC and local statistics | made a model-free peptide mask; no resolution effect |
| arm3 | View-normalised per-particle-scale subset (J162) after a plain 0.9 cut removed 12–44 % of some views (J155) | kept rare views; global resolution unchanged |
| arm3 | Phase randomisation beyond 6 Å for small-mask FSCs (J299 and own scripts) to avoid artificial dips | reporting change only |
| arm3 | Junk rejection through a Python External job (J54) using the J28 junk masks | same purpose (no metric) |

### Peptide resolved, refined-model version (added 2026-12-03; PI: both versions)
Same 32 progress-curve maps and thresholds, but peptide Q on each map's own Phenix-refined model (full-map RSR, amendment-2
settings; scripts/s8_rsr_prep.py → s8_rsr_run.sh → s8_refined_q.py → s8_pepq_milestones.py refined; out/s8_pepq_refined.json,
out/s8_pepq_milestones_refined.json, rows s8r_pepq_*). "published" = the published map's refined-model value (0.623).
The fixed-model version above is unchanged (re-run reproduces it exactly).

| first map reaching | arm1 fixed / refined | arm2 fixed / refined | arm3 fixed / refined |
|---|---|---|---|
| Q ≥ 0.55 | J99 17.3 h (22.0 GPU-h) / same | J146 23.2 h (35.7) / J107 18.5 h (29.4) | J195 29.4 h (37.2) / J166 23.9 h (28.2) |
| Q ≥ 0.58 | J134 22.0 h (30.0) / J99 17.3 h (22.0) | J146 / same | J195 / same |
| Q ≥ 0.60 | not reached / J112 18.9 h (24.9) | not reached / J146 23.2 h (35.7) | J265 47.7 h (55.8) / J195 29.4 h (37.2) |
| Q ≥ published | not reached / J112 18.9 h (24.9) | not reached / J172 27.4 h (39.9) | J265 47.7 h (55.8) / J195 29.4 h (37.2) |
| best on curve | 0.593 J134 / 0.655 J159 | 0.594 J285 / 0.656 J285 | 0.626 J265 / 0.711 J288 |
| AUC (best-so-far Q vs GPU-h, 0–47) | 16.0 / 17.6 | 9.9 / 10.8 | 11.2 / 12.4 |

- With refined models every arm reaches the published value; arm1 first (J112, 18.9 h / 24.9 GPU-h), arm3 next (J195,
  29.4 h / 37.2 GPU-h), arm2 last (J172, 27.4 h / 39.9 GPU-h: earlier in hours, later in GPU-h than arm3).
- The fixed (deposited) model was built into the published map and understates the arms; refined models remove that bias.
  J106 (arm2, 2.87 Å) is the one map whose Q did not change on refinement (0.418 → 0.418; the peptide moved 0.6 Å).
- Thresholds remain post hoc, n = 1.
