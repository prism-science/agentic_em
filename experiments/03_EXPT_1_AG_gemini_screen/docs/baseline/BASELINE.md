# EXPT_1 baseline — what `claude-opus-5-5` achieved

This is the result EXPT_1_AG is measured against. Every number here was recomputed
from the files in this directory on 2026-12-07; none is quoted from memory.

Replicate 1 only (`arm1_rep1`, `arm2_rep1`, `arm3_rep1`). **n = 1 per arm.**

---

## 1. Primary endpoint — peptide Q-score

The cortistatin-14 peptide (chain A, residues 3–8) is the hard part of this structure
and the thing the whole experiment is really asking about. Q-score (Pintilie 2020) is
computed on the peptide's heavy atoms against the arm's own map.

**Two tiers, and they disagree — report both.**

| tier | model used | why it exists |
|---|---|---|
| **fixed** | deposited 7S8L, rigid-body fitted only | same ruler for every map; penalises a map whose density has genuinely moved |
| **refined** | each map's *own* Phenix `real_space_refine` model | asks "how good is this map", not "how close is it to the deposition" |

The published map EMD-24896, put through the identical treatment, scores
**0.617 fixed / 0.6229 refined**. That is the line to beat.

### Endpoint values (refined tier, `s2_refined_q.json`)

| arm | consensus map | Q | local map | Q |
|---|---|---|---|---|
| arm1 single agent | J189 | 0.620 | J203 | 0.653 |
| arm2 orch + task specialists | J264 | 0.575 | J285 | 0.656 |
| **arm3 orch + job experts** | **J265** | **0.675** | **J288** | **0.711** |
| published EMD-24896 | — | — | — | 0.6229 |

arm3 is ahead on both, by a margin (+0.055 consensus, +0.055 local over the next arm).

### Progress curve and cost of reaching published quality

Best-so-far refined peptide Q over the run, against three cost axes.
"Active hours" = wall hours minus account (usage-limit) pauses, during which the
agents were stopped. Model cost is API-equivalent USD.

| arm | first map ≥ published | active h | GPU-h | USD | best Q | at job |
|---|---|---|---|---|---|---|
| arm1 | J112 | **18.2** | **24.9** | **$15** | 0.655 | J159 |
| arm2 | J172 | 24.3 | 39.9 | $44 | 0.656 | J285 |
| arm3 | J195 | 24.9 | 37.2 | $32 | **0.711** | J288 |

Whole run, to completion:

| arm | active h | GPU-h | USD |
|---|---|---|---|
| arm1 | 29.0 | 46.6 | $29 |
| arm2 | **40.8** | **75.7** | **$129** |
| arm3 | 36.9 | 63.1 | $84 |

**arm1 is the cheap arm on every axis; arm2 is the expensive arm on every axis;
arm3 buys the best map at middling cost.** Do not describe arm3 as the expensive
one — that error is easy to make by comparing it only against arm1.

### Where each curve starts

No arm can be scored until it produces its first refinement with half maps.
Everything before that — picking, filtering, extraction, 3–4 rounds of
heterogeneous-refinement cleaning — is invisible to the endpoint.

| arm | first scored map | active h | GPU-h | USD | Q | curve points |
|---|---|---|---|---|---|---|
| arm1 | J89 | 14.3 | 19.2 | $10 | 0.530 | 11 |
| arm2 | J107 | 17.8 | 29.4 | $25 | 0.572 | 14 |
| arm3 | J148 | 21.8 | 26.9 | $21 | 0.526 | 7 |

arm3 starts latest on the clock but at **fewer** GPU-hours than arm2: arm2 ran its
cleaning across both GPUs in parallel (1.65 GPU-h per active hour vs arm3's 1.23),
buying wall-clock with GPU time.

---

## 2. Particle funnel (`s5_funnel.json`)

12,298 micrographs available to all three. No arm ran 2D classification; all three
cleaned template picks with heterogeneous refinement against decoy volumes.

| | arm1 | arm2 | arm3 |
|---|---|---|---|
| micrographs picked | 12,057 | 11,587 | 11,919 |
| particles picked | 15,931,379 | 14,040,730 | 16,029,869 |
| after pick filter | 9,844,594 | 9,650,310 | 13,217,337 |
| extracted | 8,834,981 | 8,786,611 | 11,791,394 |
| hetero-refine rounds | **3** | **4** | **4** |
| after 3D cleaning | 2,730,193 | 2,547,824 | 3,385,346 |
| final consensus | 1,621,355 (J189) | 1,733,436 (J264) | 2,255,181 (J265) |

arm3 carried ~34 % more particles through extraction than arm1. That is the leading
candidate explanation for both its slower start and its better final map — but it is
an association in n = 1, not something EXPT_1 demonstrates.

---

## 3. The other sections

Full prose is in the `section*.md` files here. Headline findings worth carrying forward:

- **`sectionA_fsc.md`** — a tight mask buys nominal resolution and costs real quality.
  Maps with the best `mtriage` resolution carried the *worst* peptide Q. Never rank on
  nominal resolution alone.
- **`section8.md`** — route quality: job graph, mechanical labels (failed / redundant),
  LLM judge for the rest, 20 % human check sample.
- **`section9.md`** — process: tokens, sessions, continuations, restarts per arm.
- **`section6.md` / `section6_criteria.md`** — scientific claims the arms made, with
  **pass criteria fixed and hashed before any test ran**. Reproduce that discipline.

---

## 4. Honest statistics

Three arms × one replicate = **n = 1 per cell**. EXPT_1's design calls for 3 replicates;
only rep1 is evaluated. A single EXPT_1_AG run therefore cannot establish that one
model is better than another — run-to-run variance in this pipeline is large
(EXPT_2's arm3 replicates took 19.7 h, 33.6 h and 53.5 h to reach comparable stages).

Treat a one-replicate EXPT_1_AG as a **screen**, and say so in any writeup.
See `../BRIEF.md` §6 for what it takes to make the comparison carry weight.
