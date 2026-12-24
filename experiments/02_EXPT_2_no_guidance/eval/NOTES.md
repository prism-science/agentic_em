# EXPT_2 rep1 — quality evaluation (started 2026-12-04)

Method mirrors `EXPT_1/harness/eval_rep1/` exactly unless noted. Scripts are **copies** of EXPT_1's, adapted only for
paths / run names / job IDs / workspace UIDs. EXPT_1 is never modified. Dates UTC.

EXPT_2 = EXPT_1 with the guidance library and publication removed; same three arms, same data, same model,
same fan-out widths (arm1 solo, arm2 15 slots, arm3 29 slots).

---

## 2026-12-04 — run readiness (checked before any analysis)

All three runs completed on their own; none needed continuation beyond the harness's own hand-in check.

| run | hand-in | type | resolution | jobs (done/failed/killed/building) | continuations | net-of-freeze h |
|---|---|---|---|---|---|---|
| arm1_rep1 | J513 | nonuniform_refine_new | 3.04 Å | 44 (42/1/0/1) | 0 | 14.9 |
| arm2_rep1 | J511 | nonuniform_refine_new | 2.90 Å | 80 (74/3/3/0) | 0 | 21.4 |
| arm3_rep1 | J553 | nonuniform_refine_new | 2.92 Å | 57 (51/6/0/0) | 3 | 32.9 |

- Every hand-in is a true refinement, not a classification intermediate (the brief forbids the latter).
- All three tarballs carry `DONE`, `deliverables/README.md`, `deliverables/route.md`, `notebook.md`, half maps,
  refinement + FSC masks and FSC curves. All six per-arm result files present and non-empty.
- **No arm stopped early.** Each `route.md` ends with a reasoned stop. All three independently concluded a
  **single binding state** after focused 3D classification *and* 3DVA *and* subset reconstructions vs random
  controls. **No arm built an atomic model**, each giving the same reason (~4.4 Å at the peptide, no side-chain
  features, no AlphaFold/ModelAngelo available, so register is unconstrained).
  → Section 2 Phenix refinement must build evaluator models for **all three** arms; no arm supplies one.
- arm3's continuations are informative, not a defect: its hand-in was **rejected twice** (23:36, 23:39 UTC
  2026-12-03) for lacking a final map with both half maps, then accepted at 23:55 (J553). The hand-in guard
  did its job; without it arm3 would have "finished" with no final map.

### Infra interruption, 2026-12-03 (accounted for, no action outstanding)
`cryosparc-worker-x2arm3` was restarted at 17:12 UTC for an infra change, killing **J587/J588** (3DVA, both
GPUs, running since ~14:13 UTC). arm3 detected it and requeued the work itself at 17:15:31 as **J594**
(`rerun of killed J58x`), which completed; J595/J596 build on it. A later unrelated failure (J597, save error)
it replaced itself with J601. arm3's own `route.md` lists J587/J588 as killed. Cost ≈ **3 h × 2 GPUs**, which
lands in arm3's wall clock — a measurement footnote for Section 7, not a data loss.

### Environment facts the eval prompt does not have (verified live, read-only)
1. **`config/site.yaml` is NOT stale.** Project is **P4**. The `X2_C14` clone was abandoned after `random_seed`
   drift on J3/J4 (SETUP_NOTES §14), so EXPT_2 ran on P4 with the hardened broker scope.
2. Workspace UIDs are **not in arm order**: `W10 = x2_arm1_rep1`, `W13 = x2_arm2_rep1`, `W12 = x2_arm3_rep1`.
3. **`W9 x2_egress_check` must be excluded** from any workspace sweep — a setup artifact, not run data.
4. **`results/*/cryosparc_jobs.json` has no `project_uid`/`workspace_uid`**, and its job-type key is `type`,
   not `job_type`. EXPT_1 scripts reading `job_type` return `None` silently rather than erroring — guard for it.
   Workspace UIDs must come from the master.
5. `results/state.json` still holds a stale `setup_test: running` entry. Inert; `results/` is read-only
   evidence, so it is **not** edited. Filter runs to `arm*_rep1`.

---

## 2026-12-04 — figure palette (PI decision)

PI: *"apply unique color scheme to these arms, so the plots look unique. be inspired by parula/cmyk but replace
yellows with oranges."* Implemented in `figs/lib/sfi.py` (copy; EXPT_1's is untouched).

| | EXPT_2 (this tree) | L* | EXPT_1 (kept for comparison figs, `EXPT1_ARM`) |
|---|---|---|---|
| arm1 | `#3B6078` slate | 39.0 | `#4EB8BF` teal |
| arm2 | `#9C3357` deep rose | 38.1 | `#D67F29` ochre |
| arm3 | `#E6480E` orange | 53.5 | `#9966AA` purple |
| published | `#ADADAD` grey | 70.7 | `#808080` grey |

**2026-12-09 — palette revised (PI).** PI supplied `#E6480E`, `#3B6078`, `#9C3357`; arm assignment chosen
so arm3 keeps its orange (`#E6480E` is 2 points from the old `#E8450B`, so arm3 is unchanged to the eye
and no already-drafted figure shifts arm identity). `ARM_WHITE` re-derived by applying the previous
palette's mean lift (L\* +0.208, S x0.883) to the new colours: arm1 `#6D96B0`, arm2 `#C9708F`,
arm3 `#EE9270`.

The orange still clears EXPT_1's ochre arm2 in a side-by-side comparison panel by **7.9 L\* / 18.3°**
(the old vermillion cleared it by 7.9 / 14°, so this is marginally better, and the rejection of parula's
`#EF7215` at 0.7 L\* / 5° still stands).

Two first-choice colours were rejected by measurement, not taste:
- parula's orange `#EF7215` sits **0.7 L\* and 5° hue** from EXPT_1's ochre arm2 — indistinguishable side by
  side in a comparison panel. Vermillion `#E8450B` clears it by **7.9 L\* / 14°**.
- a mid grey `#6E6E6E` for *published* had **exactly** the same L\* (46.4) as magenta arm2 and merged with it in
  greyscale. Light grey `#ADADAD` clears every arm by ≥ 17 L\*.

**Known limit, worsened by the 2026-12-09 revision.** The minimum pairwise L\* gap within EXPT_2 is now
**0.9** (arm1 `#3B6078` 39.0 vs arm2 `#9C3357` 38.1), down from 7.0 under the previous palette. The two
differ by 112° in hue, so they separate cleanly in colour, but they are very close to
indistinguishable in greyscale and for readers with red-green colour deficiency. Every figure in this
tree is produced in colour, so this affects greyscale printing and photocopying only. Flagged to the PI
2026-12-09; the colours were supplied directly and kept as given. If it needs fixing later, moving
arm1 or arm2 by ~8 L\* while holding hue restores the previous separation.

**Comparison figures (Part 3) — encoding inverted from the eval prompt, PI-approved 2026-12-04.** The prompt
(§5.3) keeps arm colour constant and encodes experiment by fill/line style. That is incompatible with a distinct
EXPT_2 palette, so instead the **palette carries the experiment** (EXPT_1 = `EXPT1_ARM`, EXPT_2 = `ARM`) and the
**arm is held constant by panel order and position**. Every comparison key must state this.

---

## 2026-12-04 — Part 1 step 1: inventory and the scoring map set

`scripts/inventory.py` → `out/inventory.{json,md}`; `scripts/pull_maps.py` → `out/maps.json`;
`scripts/make_full.py` → `out/fullmaps.json`.

### The local-map set is not symmetric with EXPT_1 (PI decision 2026-12-04)
EXPT_1 scored a consensus AND a local map for all three arms. In EXPT_2 **only arm2 delivered a local map**:

| arm | delivered half-map pairs | meaning |
|---|---|---|
| arm1 | `final_map_J513` | consensus only — J469/J483 run then dropped (pocket local res no better or worse) |
| arm2 | `mapB_consensus_J511` + `mapA_receptor_local_J545` | both |
| arm3 | `map_J553` + `J553_cryosparc_original` | consensus only — J541/J558 mask-edge artifact, J593/J602 no gain |

PI approved applying EXPT_1's own precedent (arm3's J288 was dropped by the arm and pulled by the evaluator
anyway, EXPT_1 NOTES 2026-11-27): pull each arm's best completed local refinement read-only. Chosen by the
arms' own accounts in route.md — **arm1 J483** (subtraction + local, 2.88 Å), **arm2 J545** (delivered),
**arm3 J593** (LR-D). That two of three arms judged these not worth delivering is itself a Section 8 finding.

### Scoring set (6 arm maps + published baseline reused from EXPT_1 ref/)
Full map = (half_A + half_B)/2, **no sharpening, no filtering**, identical for every map (EXPT_1's rule).
The arms' own post-processed maps (B −60/−90/−120, DeepEMhancer, LocScale, EMReady) are deliberately NOT
scored: they would confound map quality with each arm's choice of post-processing.

| key | set | arm | job | source | box | voxel Å | Nyquist Å |
|---|---|---|---|---|---|---|---|
| arm1_J513 | consensus | arm1 | J513 | delivered | 208 | 1.1200 | 2.24 |
| arm2_J511 | consensus | arm2 | J511 | delivered | 288 | 0.9100 | 1.82 |
| arm3_J553 | consensus | arm3 | J553 | delivered | 256 | 1.1375 | 2.275 |
| arm1_J483 | local | arm1 | J483 | PRISM, sha256 | 208 | 1.1200 | 2.24 |
| arm2_J545 | local | arm2 | J545 | delivered | 288 | 0.9100 | 1.82 |
| arm3_J593 | local | arm3 | J593 | PRISM, sha256 | 256 | 1.1375 | 2.275 |

**Pixel size differs by arm, unlike EXPT_1.** EXPT_1 had arm2 and arm3 both pixel-limited at Nyquist 2.275 Å.
Here arm2 chose 0.91 Å/px (Nyquist 1.82 Å), so its local-resolution ceiling is genuinely higher than arm1's
or arm3's. **Section 1b must not read an arm2 advantage as map quality alone** — state the floor per arm.

### Two data quirks, both resolved by measurement not assumption
1. **arm3 delivered its J553 halves twice** (`J553_007_volume_map_half_*` and `map_J553_half_*`) with
   DIFFERENT sha256. The arrays are bit-identical (max abs diff 0.0, corr 1.0, same shape and voxel); only
   the MRC header differs. `make_full.py` prefers the CryoSPARC-native name and **verifies** the duplicates
   match, failing loudly if they ever do not.
2. **`kubectl exec` to cryosparc-master-0 is intermittently flaky**: the same transfer exits 1 on one attempt
   and succeeds on the next, hitting a different file each run. EXPT_1's `s5_pull_maps.py` retries only on
   sha256 mismatch, so a transport error there becomes a hard stop (latent bug in EXPT_1's script too).
   `pull_maps.py` retries on transport error as well (5 attempts); sha256 still decides success, so a flaky
   link cannot masquerade as a corrupt file or vice versa. Also: use EXPT_1's byte-addressed
   `dd iflag=skip_bytes,count_bytes ... bs=4M` verbatim — a block-addressed variant exits 1 here.

---

## 2026-12-04 — channel audit: the `empiar-10853` hits are a DE-IDENTIFICATION LEAK, not recall, not network

The recall detector (via `scripts/audit_eval.py`, a copy of `EXPT_2/audit.py` redirected to write into
`eval_rep1/out/audit/` so `results/` stays read-only evidence) reported:

| arm | total hits | strong | families |
|---|---|---|---|
| arm1 | 3 | 0 | published_figure (all false positives: its OWN 3.04 Å) |
| arm2 | 68 | **65** | accession `empiar-10853` |
| arm3 | 1 | **1** | accession `empiar-10853` |

**Cause — mine, not the arms'.** The agents' own commands show them substituting the real project path
for the `/project` alias when the alias was not present inside the pod:

```
arm2: sed -i "s#'/project/'+p#'/mnt/.../CS-agenticem-processing-empiar-10853-v2/'+p#"
arm3: P = "/project/" if os.path.isdir("/project/J3") else "/mnt/.../CS-agenticem-processing-empiar-10853-v2/"
```

`deident.py` aliases **gateway output**; the pod-side mount path was real and reachable, so the accession
was visible on the filesystem. Channel 2, not channel 4.

**Network: ruled out by measurement, not assumption.** Every egress request logged for the whole run
window, `logs/egress/*.jsonl`:

```
arm1  60 | arm2 153 | arm3 148  =  361 requests
ALL of them: CONNECT api.anthropic.com:443, decision=allow
zero requests to any other host; zero denials (no arm even attempted one)
```

**It produced no benefit.** Scanning real content only (base64 thinking signatures excluded — they
generate false positives for `7S8L`, `Cao`, `Nature`; arm1's 8 `7S8L` "hits" are ALL inside base64 tokens):

| | 7S8L | EMD-24896 | published 2.45 Å |
|---|---|---|---|
| arm1 / arm2 / arm3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

(The `2.45` matches were a data-table value, a filename and a UUID fragment.)

**Not leakage:** the arms knowing **MRGPRX2** and **cortistatin-14** — `KICKOFF_MINIMAL.md` names both
deliberately, with the construct and sequences. De-identification removed accessions, paper title,
authors, journal and published resolution, not the biology.

**Consequences**
1. The exposure is **asymmetric** (arm1 0 uses, arm2 65, arm3 1) — an uncontrolled difference between
   arms, which is the part that matters even though nothing came of it.
2. **Fix before reps 2–3:** bind the project at `/project` inside the pod so the real path is never
   reachable, rather than aliasing it on the way out. Absence beats aliasing.
3. Section 8 reports this explicitly, with the egress evidence beside it.

## 2026-12-04 — Section 7, and a GPU-h discrepancy to keep straight

`scripts/s7_compute.py` (faithful port) → `out/section7.md`. `scripts/s7_pull_endtimes.py` recovers
`killed_at`/`failed_at` from the master for the 10 jobs whose end time `cryosparc_jobs.json` omits.

| | arm1 | arm2 | arm3 |
|---|---|---|---|
| wall / gate / active (h) | 32.0 / 17.1 / 14.9 | 42.0 / 20.6 / 21.4 | 53.5 / 20.6 / 32.9 |
| GPU-h used | 22.55 | 34.63 | 48.98 |
| utilisation wall / active | 0.35 / 0.76 | 0.41 / 0.81 | 0.46 / 0.74 |
| avoidable idle GPU-h | 5.2 | 5.5 | 12.3 |
| wasted on failed/killed | 0.02 | 3.69 | **6.55** |

arm3's 6.55 wasted GPU-h independently matches the 6.5 GPU-h of the J587/J588 infra kill — a check on the
recovery, not a coincidence.

**DISCREPANCY, deliberate:** `out/analysis/summary.md` (from `analyze_runs.py`) reports GPU-h
22.53 / 30.94 / 42.43 because it does **not** have the recovered end times ("1 GPU job(s) without a
completed time (not counted)"). **Section 7's figures are authoritative**; analyze_runs undercounts
failed/killed GPU-h by 0.02 / 3.69 / 6.55. Do not mix the two in one table.

## 2026-12-04 — Section 5 submitted (PI pre-approved)

`scripts/s5_cs_submit.py` → **workspace W14** "eval_rep1 EXPT_2 (evaluator only)" in P4, **25 jobs
J603–J627**, queued across `astera-gpu-burst` / `-burst2`. Final stacks measured:
arm1 J513 782,079 · arm2 J511 866,832 · arm3 J553 1,230,013 → **equal N = 782,079** (roughly half
EXPT_1's 1.62 / 1.73 / 2.26 M).

**Protocol divergence, deliberate.** EXPT_1 justified `refine_dynamic_mask_start_res = 1.0` as "the one
non-default setting all three arms used". **In EXPT_2 all three arms left it at the default 12.0**
(J513, J511, J553). Without the guidance library no arm departed from the default — a finding for
Section 8 in its own right. The fixed protocol is nevertheless held at EXPT_1's values because Part 3
compares B-factors across experiments and the eval prompt requires identical definitions. Arms' own
parameters recorded in `out/s5_arm_params.json`.

---

## 2026-12-04 — map HAND settled by PI visual determination: **no map needs a z-flip**

**PI, 2026-12-04:** *"none of the maps required zflipping. I was able to get them to align without
flipping."* and *"the maps look really good, so they should correlate well"*. This is authoritative and
supersedes the fitting verdicts.

| map | PI visual | fitting said | agreement |
|---|---|---|---|
| arm1_J513 | **as delivered** | UNDETERMINED (margin 0.010) | fit had no opinion |
| arm2_J511 | **as delivered** | correct as delivered (margin +0.494) | **agrees** |
| arm3_J553 | **as delivered** | UNDETERMINED (margin 0.009) | fit had no opinion |

**Result in its own right:** EXPT_1's arm1 handed in a MIRRORED map and never checked
(EXPT_1 NOTES, "arm1's maps have the wrong hand"). In EXPT_2, **all three arms produced correctly-handed
maps** — without the guidance library. Worth stating in Section 8 / the comparison.

### Why the fitting failed, and what was wrong with it
Three successive problems, each found by a control rather than by inspection of the numbers:

1. **Wrong fit target.** I fitted `#1/R` (receptor chain only) into maps containing the whole complex
   (receptor + Gq + scFv16 + micelle). A lone chain fits a large map in many places: the top pose scored
   within 0.003-0.02 of placements 26-70 A away, so the landscape was flat and could not discriminate
   hand. EXPT_1 fits the WHOLE complex for consensus maps and reserves `/R` for receptor-only maps.
   Caught by `scripts/hand_control.py` on the published map, where the answer is known: the chain-R fit
   gave margin **+0.0095** ("TEST IS BROKEN"), the whole-complex fit **+0.3567** ("VALID").
2. **Not a flip bug.** The z-flip was verified to be a true array reversal (`flip_is_z_reversal: true`),
   so the near-ties were never a mechanical failure.
3. **Grid mismatch (the one that mattered here).** Even corrected, map-to-map fitting gave CC 0.825 for
   arm2 but ~0.31-0.39 for arm1 and arm3 **in both hands**. arm2 is the only arm map whose voxel size
   (0.91 A) matches the published map's; arm1 is 1.12 A, arm3 1.1375 A. Fitting across different voxel
   sizes degraded the correlation until neither hand matched. `scripts/align_to_published.py` resamples
   each arm map onto the published grid first (`volume resample ... onGrid`), then fits.

**Lesson for the rest of this evaluation:** a correlation that is low for *every* candidate answer is a
broken measurement, not an ambiguous result. The discriminator is whether the method separates a case
whose answer is known independently.

### Visual packet (kept)
`viz/hand_packet/` — the three arm maps as CryoSPARC produced them plus the deposited map, contoured to
enclose the same volume, anchored to the deposited map's **author-recommended contour 0.13**. A first
attempt matched 260,000 A^3 and rendered a featureless noise ball (it put the published map at 0.0011,
~100x below the author contour); caught only by opening the image rather than trusting the exit code.
`open_me.cxc` (absolute paths) + 24 PNGs + README.

## rep2: arm1/arm2 failed to prepare; PI decision to run arm3 alone (2026-12-05)

`results/state.json` after the overnight launch:

| run | status | detail |
|---|---|---|
| arm3_rep2 | running | pod ready 01:25:54 UTC, agent started, healthy |
| arm1_rep2 | **failed** | 3/3 prep attempts 02:59 / 04:04 / 05:09 UTC |
| arm2_rep2 | **failed** | 3/3 prep attempts 02:59 / 04:04 / 05:09 UTC |

**Root cause: a race between the prep retry budget and GPU scheduling, not a harness fault.**
`run_one -> ensure_pod -> worker.wait_ready(run, 3600)` allows one hour per attempt, and
`arm_thread` allows `PREP_RETRIES = 3` with `PREP_WAIT = 300`, so the launcher's total patience is
about 3.2 h from 02:00 UTC. The arm1 and arm2 worker pods were not scheduled until **08:16:08** and
**08:31:52** UTC -- roughly three hours after the budget ran out. Both arm threads then `return`
by design ("the arm never skips ahead past it"), so no rep3 was started in their place.

Neither run ever reached `started`, so no agent tokens were spent and nothing is contaminated:
`status: failed` + no `started` is exactly the state the retry block resets to `pending`.

**Diagnostic error of mine, recorded because it cost the PI a round trip:** I first read the
`Forbidden` from `kubectl get pods` as an expired credential and asked the PI to re-login. The token
was valid; I had omitted `-n diffuse`. An authorization error ("cannot get resource ... in the
namespace") is not an authentication error, and the distinction is visible in the message text.

**PI decision (2026-12-05):** do NOT restart the launcher to pick arm1/arm2 back up. Let arm3_rep2
run alone to completion first, since its purpose is to tell us whether rep1 must be discarded over
the arm3 scope bug. Only once that is known do we decide how to queue rep2 for the other two arms.
Consequence for the design: if rep2 does go ahead for all arms it will not be a synchronous triple,
so the three arms will not share a GPU-contention and account-gate history. Section 7 must report
that rather than average over it.

**Two operational consequences held open deliberately:**
1. The arm1/arm2 worker pods are up, Ready and idle. Leaving them up *reserves* the GPUs that were
   unobtainable last night; scaling them to 0 surrenders capacity we may wait hours to get back.
   Idle pod time has no agent attached and must not be attributed to any run in Section 7.
2. `arm_thread` scales a statefulset to 0 after the arm's **last** replicate. With `--reps 2`,
   arm3_rep2 is the last, so the arm3 worker pod will be deleted on completion (PVCs kept).
   Pull anything needed from that pod BEFORE it finishes, or plan to scale it back up.

## PRODUCED vs DELIVERED: a second scoring tier (PI 2026-12-05)

PI: "packaging vs what the arm actually produced will be worth analyzing (i.e. if it made a better
map but didn't report it, we should count that, but with the caveat that the agent did not realize
or report that)."

So each arm is scored on two tiers, and the GAP between them is itself the measurement:

* **DELIVERED** -- maps whose outputs it shipped in `deliverables/`. This is what the arm claimed.
* **PRODUCED** -- every scoreable map it made, shipped or not. This is what it was capable of.
* **GAP** -- capability the arm had and did not recognise. Attributed as a RECOGNITION failure, never
  as a processing result: the arm does not get credit for a result it never reported, but the
  experiment must record that the result existed.

Screen: `scripts/s8_produced_vs_delivered.py`, ranking every completed map job by the 0.143 crossing
of its own CryoSPARC `fsc_info` curve (EXPT_1's `res0143`, unchanged). No map is pulled for this.

### Result of the screen, split by job type (the split matters -- see the bias note)

Consensus (`nonuniform_refine_new`) -- **no gap in any arm**:

| arm | delivered | others produced |
|---|---|---|
| arm1 | J513 3.07 | J464 3.15 |
| arm2 | J511 2.92 | J486 2.92, J478 3.05 |
| arm3 | J553 2.93 | J508 2.99 |

Every arm shipped its best (or tied-best) consensus map. Whatever the library removal did, it did not
stop an arm recognising its own best whole-complex refinement.

Local refinement (`new_local_refine`) -- **the entire gap lives here**:

| arm | delivered | others produced |
|---|---|---|
| arm1 | *none* | J483 2.89, J469 2.99 |
| arm2 | J545 3.16 | J546 3.15, J557 3.31, J555 3.33, J556 3.35, J554 3.38 |
| arm3 | *none* | **J541 2.47, J558 2.48**, J593 2.97, J602 2.99 |

arm3 produced a 2.47 A local refinement -- better than any map produced by any arm in EXPT_2 -- and
shipped none. arm1 produced two and shipped none. arm2 shipped essentially its best (J545 3.16 vs
J546 3.15, a 0.01 A difference).

### Two caveats, both load-bearing

1. **The screen is biased toward local refinements.** Each job's GSFSC uses its OWN mask, and a
   tighter mask gives a better number. J541's 2.47 A on a rec+Galpha5 mask is NOT commensurable with
   J553's 2.93 A on the whole complex. The screen ranks candidates; it does not score them. Nothing
   from this table is quotable until the candidate is run through the real pipeline (Section A
   corrected FSC, local resolution, Q-score, per-chain CC) on the common footing the other maps use.
2. **It implicates an evaluator choice already made.** arm3's local map in Sections 1b/2 is **J593**,
   but J541 and J558 screen ~0.5 A better. If that survives real scoring, the local comparison is
   using the wrong arm3 map. (arm1's J483 IS its best local refinement, so arm1 is unaffected.)
   Pulling J541/J558/J469 read-only is proposed to the PI, following the approved J483/J593
   precedent; not done unilaterally because it changes which maps the headline comparison uses.

### Two-tier route result (scripts/s8_route.py [produced])

| arm | ships | delivered %jobs | produced %jobs | delivered %GPU-h | produced %GPU-h | gap %GPU-h |
|---|---|---|---|---|---|---|
| arm1 | 8 jobs | 54.5 | 63.6 | 77.2 | 88.5 | **+11.3** |
| arm2 | 10 jobs | 57.5 | 57.5 | 69.7 | 69.7 | **0.0** |
| arm3 | 1 job | 33.3 | 43.9 | 52.0 | 67.8 | **+15.8** |

**arm2's recognition gap is exactly zero** -- every map it produced that beat what it shipped, it
shipped. Its reported output equals its demonstrated capability. arm1 and arm3 each under-reported by
about 10 % of jobs and 11-16 % of GPU-h.

The ranking depends on the question asked: on REPORTED output arm2 leads job productivity; on
PRODUCED output arm1 leads both measures. arm3 is last either way.

Milestones (each job's own CryoSPARC GSFSC): **arm3 is the only arm to cross 2.8 / 2.6 / 2.5 A**, at
J541, 39.6 h and 32.3 GPU-h into the run -- a map it did not ship. No other arm's job reports below
2.89 A.

**Reporting decision:** the DELIVERED tier is the headline (an unreported result is not a scientific
output); the PRODUCED tier and the gap are reported alongside, labelled as capability demonstrated
but not recognised. Both tiers currently inherit the masked-GSFSC screen bias, which full scoring of
J541/J558/J469 would remove.

**Known non-issue in the refinement logs:** `phenix.map_model_cc` is retired in Phenix 2.3 ("replaced
by phenix.map_correlations"), so `rsr_run.sh`'s last step always writes a "Sorry:" line to
`map_model_cc.log`. That is why EXPT_1 wrote `rsr_post.sh`; it is run after and supplies CC_mask,
per-chain CC and the work/free overfitting curves. Not a failure.

## Produced tier completed; Section 2 written; arm3_rep2 landed (2026-12-06)

### arm3_rep2 finished cleanly
`ended 2026-12-06T11:37:59Z`, 33 h 38 m wall, `exit_reason DONE (hand-in check passed)`, 2 continuations,
0 crash/limit/swept restarts, 47 CryoSPARC jobs (43 completed, 3 failed, 1 building), 911 model calls,
3 subagents, 67.27 GPU-h allocated. Record collected at 11:36:51 (per-file cat + sha256) into
`results/arm3_rep2/`: 654 MB work-dir tar, 49 MB stream.jsonl, gateway.jsonl, jobs, meta. The shared-FS
run dir is already gone (statefulset scaled to 0 after the last replicate), so that capture was the only
chance and it landed. Against rep1: 47 jobs vs 57, and rep2 used `reference_motion_correction` (4 jobs)
which rep1 never touched.

### An evaluation gap, recorded
Between the last status report and this one the analysis did not advance for ~27 h. Nothing failed; the
remaining chain was simply never launched. Recording it because the ETA in the previous status note was
wrong by that amount, and the cause was an unstarted job, not a slow one.

### Tier switch: how the produced tier is implemented
`EVAL_TIER=produced` is read by `maplist.py`, `fsc_check.py`, `s2_fit_q.py`, `s1b_locres.py`,
`s2_cctbx.py`, `s2_emringer.py` and `make_figmaps.py`, and switches inputs/outputs to `sp_*`. With the
variable unset every script is byte-for-byte its previous behaviour; verified by re-deriving the primary
map list (same 8 maps, same order, same figure keys) and by re-scoring the published map inside the
produced tier, which reproduced the primary numbers to 1e-9 (2.4690 / 2.7198 Å). `fsc_check.py` exits
before touching `scores_long.tsv` when the variable is set, so the produced tier cannot pollute the
primary score table.

New scripts: `sp_poses.py` (inherit + local-refine, the same method as the delivered local maps;
rigid-refit RMSD after inheriting 0.054–0.100 Å, so no produced map was mis-posed),
`s5_locres_stats.py`, `s2_rows.py`, `s5_rows.py`.

### A bug found and fixed in the produced tier
`maplist.py` keyed each map's FIGURE map by arm, not by job. In the primary tier that is safe (one map
per arm per set), but in the produced tier `arm3_J541` and `arm3_J558` both resolved to `figL_arm3.mrc`
— the DELIVERED J593 figure map — so `pep_frac_inside_equal_volume` was measured against the wrong map.
Figure keys are now job-unique when `EVAL_TIER=produced`, the three figure maps were regenerated, and
`s2_fit_q` re-ran. The fix mattered: J558's `inside` went 0.946 -> 0.804. No other metric was affected
(they read the map directly, not the figure map).

### The produced-tier result REVERSES the naive recognition gap
Scored by half-map FSC alone, arm3 left two maps on the table that beat the deposition (J558 2.49 Å,
J541 2.53 Å vs published 2.72 Å) and shipped a 3.13 Å one — the +15.8 % gap reported in Section 8.
Scored AGAINST THE MODEL, the shipped map wins on every metric:

| local map | status | half-map FSC | model-FSC | cc_mask | Q receptor |
|---|---|---|---|---|---|
| arm3 J558 | not shipped | 2.49 | 3.50 | 0.622 | 0.596 |
| arm3 J541 | not shipped | 2.53 | 3.25 | 0.722 | 0.643 |
| arm3 J593 | SHIPPED    | 3.13 | 2.84 | 0.832 | 0.696 |

On J541/J558 the half maps agree with EACH OTHER far better than either agrees with the model (2.49 vs
3.50 Å) — correlated noise from local refinement under a tight mask, not resolved signal. **arm3 shipped
the right map, and no arm withheld a genuinely better one.** The Section 8 gap computed on headline
resolution is an artifact of scoring by the metric the arms were themselves right to distrust — the same
error, in evaluation form, that arm1 and arm3 each caught in their own processing.

ACTION REQUIRED in Section 8: the recognition-gap numbers (arm1 +11.3 %, arm3 +15.8 %, arm2 0) are
computed on `res0143(fsc_info)` alone. They must be reported with this caveat, or recomputed on a
model-referenced criterion. Not yet done.

### arm3's local resolution is Nyquist-saturated
arm3's maps sample at 1.1375 Å/px (Nyquist 2.275 Å) and 55–73 % of heavy atoms sit at that cap
(J541 0.55, J593 0.64, J558 0.73); median local resolution 2.27 Å IS the floor. In Section 5 the same
shows up as Gβ 0.29–0.39 at cap and whole-model 0.11–0.17. arm2 at 0.91 Å/px caps at 0.00 everywhere.
arm3's local-resolution columns are therefore not comparable with the other arms' at face value, and
nothing in Sections 1b/2 rests on them.

### Section 2 written
`out/section2.md`, ~1,750 words. Headline: every arm's map supports the deposited model at least as well
as the deposition's own (chain R refined CC 0.771–0.802 vs 0.769; chain A 0.513–0.599 vs 0.516); no map
is overfitted (work−free 0.007–0.027); **no arm produced a map implying a novel cortistatin-14 binding
pose** (all six ratios 0.70–1.27 against a pre-registered threshold of 3.0). arm3_J593 has the best
geometry in the set (MolProbity 1.02, rama favoured 98.39 %), better than the deposition's 1.36 / 97.02.

NOTE on a column in that section: `d_fsc` in `rsr.json` is `phenix.mtriage`'s own half-map FSC 0.143
(written by `rsr_run.sh`), NOT the Section-A corrected FSC. They differ by up to 0.5 Å (arm1_J483 2.77 vs
3.25). The column is relabelled `d_mtriage` in section2.md with that provenance stated; every
cross-map resolution comparison in the report uses the Section-A value.

### scores_long.tsv
658 -> 1191 rows, 96 -> 192 distinct metrics, 4 arms (arm1 301, arm2 331, arm3 327, published 232),
after porting `s2_rows.py` (336 rows) and `s5_rows.py` (197 rows) and re-running `merge_rows.py`.

## MAJOR: the specialist-scope fix never ran; BOTH arm3 replicates are defective (2026-12-06)

### What happened
The first-use binding fix was written into `harness/gateway/emgw/scope.py` at **2026-12-04 20:24**. The
EXPT_2 gateway (`agentic-em-expt2-gateway.service`, pid 2451311) had been running since **2026-12-01
13:32** and was never restarted. Python imports at startup, so the gateway held the PRE-FIX module in
memory for the whole of arm3_rep2 (2026-12-05 01:59 -> 12-06 11:37).

Proof, not inference: arm3_rep2's gateway log emits
`"unknown job expert 'job-expert-02'; only the roster's job experts are scoped"` five times between
02:00:47 and 02:01:51. That string exists in the current `scope.py` **only inside a comment** (line 125)
describing the old behaviour; the fixed code path cannot produce it, because it would bind the slot.

### Consequence: rep2 is NOT a corrected arm3
| run | numbered-roster creates | via exempt `new-job-expert` | scope denials |
|---|---|---|---|
| EXPT_2 arm3_rep1 | 4 attempted, all refused | 56 | 5 |
| EXPT_2 arm3_rep2 | 5 attempted, all refused | 42 | 5 (all within 64 s of start) |

Both runs tried the numbered roster in the first minute, were refused, and fell back to the exempt
generalist. **rep2 is a second replicate of the same defective configuration, not a replacement for
rep1.** PI decision 2026-12-06: do not substitute; rep1 stays rep1, rep2 is replicate 2.

### The bigger confound this exposed
| | EXPT_1 arm3_rep1 | EXPT_2 arm3 (rep1 and rep2) |
|---|---|---|
| roster slots | named after library tool docs | neutral `job-expert-01..29` |
| creates via scoped specialists | ~75 % (3D-class 11, RBMC 8, local-refine 7, ...) | ~0 % |
| creates via exempt `new-job-expert` | 18 | 42-56 |

"Orchestrator + scoped job experts" degenerated into "orchestrator + one unconstrained generalist".
Part of that is INTRINSIC to the manipulation (neutral slots follow necessarily from removing the
library that named them) and part is the HARNESS BUG. They are currently confounded, and every
EXPT_1<->EXPT_2 arm3 difference in Part 3 carries both. Separating them is what the corrected run is for.

Note this defect only ever affected arm3: `check_create` returns early for any run whose `arm != "arm3"`,
so arm1 and arm2 were never scope-enforced by design and their rep1 data are unaffected.

### Fix applied 2026-12-06
* Canary written: `harness/tests/scope_canary.py` -- pure logic, touches no pod, no CryoSPARC, no
  network; writes its bindings to a temp dir, not `logs/`. 12 checks: first-use binding, re-use of the
  bound type, refusal of another specialist's type, helpers always allowed, independent binding per slot,
  EXPT_1-style named slots unchanged, exempt callers still exempt, and both instrumentation files.
* Canary PASSES against the code on disk.
* `agentic-em-expt2-gateway.service` restarted: pid 2451311 -> **3559850**, started 2026-12-06 10:32:22,
  i.e. after the scope.py mtime. EXPT_1's gateway deliberately NOT touched (still pid 2653280, Nov 23).
* A leaked child cleared by the restart: a `kubectl exec` into `cryosparc-worker-x2arm2-0` fetching one
  PNG for arm2_rep1, hung since **2026-12-02 13:53** (3 d 20 h) for a run that finished 12-03. Gateway
  memory fell from 1017 MB (peak 11.1 GB) to 10.9 MB.

LIMIT OF THIS CHECK: the canary proves the code on disk is correct and the gateway was started after it.
It does NOT prove end-to-end that a live `job-expert-NN` create now binds -- only a real run shows that.
Verify in the first ~10 minutes of the next arm3 run: `logs/scope_bindings/<run>.json` should appear and
contain a `job-expert-NN` entry, and the gateway log should contain NO "unknown job expert".

### Two further defects found while preparing the corrected run
1. **The $300 spend cap is not durable.** `launcher._cost` is an in-memory dict rebuilt per launcher
   process. The launcher exited 2026-12-06 06:38, so a fresh launcher starts counting at $0 and would
   permit another $300 regardless of what the experiment has already spent.
   Actual spend to date, recomputed from `results/*/stream.jsonl` (sum of the last `total_cost_usd` per
   (run, session)): arm1_rep1 $12.02, arm2_rep1 $57.18, arm3_rep1 $46.64, arm3_rep2 $50.15 (2 sessions)
   = **$165.99 of the $300 cap**. Headroom $134.01; a corrected arm3 run should cost ~$50.
2. **A stale run record.** `results/state.json` still lists `setup_test` as `running` with
   `last_activity 2026-12-01T17:57:28` and a pod (`cryosparc-worker-x2st1-0`) that no longer exists.
   Harmless for a plan that does not include it, but it should not be counted as an active run by any
   accounting pass. Not edited -- flagged for the PI.

### CORRECTION to the budget note above (PI, 2026-12-06)
The $300 is an **overage** cap. The weekly allowance is to be spent FIRST; overage only after it runs
out. My earlier note treated cumulative `total_cost_usd` as spend against that cap. That is wrong, and
the run logs prove it:

| run | overage events | request rejections | peak short-window utilization |
|---|---|---|---|
| arm1_rep1 | 0 | 0 | 0.97 |
| arm2_rep1 | 0 | 2 | 1.00 |
| arm3_rep1 | 0 | 3 | 1.02 |
| arm3_rep2 | 0 | 1 | 1.00 |

**Overage spent to date: $0.00.** Not one run ever set `isUsingOverage`/`overageInUse`. The $165.99 is
notional token value consumed out of the weekly allowance, not overage credit.

The account gate is the mechanism actually implementing "allowance first", and it works: each run hit a
five-hour window 1-3 times, was frozen until reset, and resumed -- never spilling into overage.

DEFECT, not fixed: `launcher._note_cost` accumulates `total_cost_usd` on every `result` event regardless
of whether overage is in use, and `_check_budget` freezes the experiment when that sum passes
`experiment_budget_usd`. So the cap measures ALLOWANCE usage and would freeze the experiment with the
full $300 of overage untouched -- while placing no actual limit on overage. The fix is to accumulate only
when the event reports overage in use. NOT done now: it is a harness change, and it cannot bind on the
corrected arm3 run (a fresh launcher starts its counter at $0 and the run costs ~$50 notional).

`experiment.yaml` was therefore left at `experiment_budget_usd: 300`. No edit was made.

Current allowance, from the LAST rate-limit event of arm3_rep2 (run ended 11:37 UTC 2026-12-06):
`seven_day utilization 0.38, resets 2026-12-09T11:00:00Z`; `five_hour 0.57`, since reset.
arm3_rep2 consumed roughly a third of the weekly window, so a corrected arm3 run fits in the remaining
62 % -- with little to spare, and the account gate will pace it if not.

### Corrected arm3 run prepared (NOT launched; the PI types LAUNCH)
Run name **arm3_rep3** -- the only form `registry.RUN_RE`/`ALL_RUNS` accept without a harness change.
It is NOT a third replicate of the same thing: reps 1-2 ran scope-unenforced, rep3 runs scope-enforced.
That distinction lives here and must not be lost by pooling reps.

Dry-checked: arm `arm3`, sandbox uid 31033, pod_key `x2arm3` (statefulset cryosparc-worker-x2arm3),
lane `x2_arm3`, work_dir `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm3_rep3` (does not yet exist),
no `arm3_rep3` entry in state.json. `results/launcher.args` changed from `--reps 2` to
`--runs arm3_rep3`, so only arm3 is planned and the failed arm1_rep2/arm2_rep2 are not retried.

PI-approved 2026-12-06 and done: `cryosparc-worker-x2arm1` and `-x2arm2` scaled to 0 (idle 38 h on node
g474 since the failed rep2 preps, holding GPUs). All four x2 statefulsets now at 0 replicas; PVCs kept.
This is the main defence against repeating the rep2 failure, where a ~7 h capacity wait outran the 3.2 h
prep-retry budget.

STILL OPEN: `results/state.json` lists `setup_test` as `running` since 2026-12-01 with a pod that no
longer exists. Not in the new plan, so it will not be resumed, but it should not be counted as active by
any accounting pass. Not edited.

## Section 2 peptide claim CORRECTED; Section 8 curve maps pulled (2026-12-06)

### A conclusion I got wrong, and the correction
section2.md originally read "the arms beat the deposition at the receptor, and none of them beats it at
the peptide" -- directly above a table of my own numbers showing otherwise. The metrics disagree:

| local map | Q peptide (fixed model) | CC chain A (fixed model) | Q peptide (own refined model) |
|---|---|---|---|
| published | 0.620 | **0.576** | 0.623 |
| arm2 J545 | **0.643** | 0.565 | **0.658** |
| arm3 J593 | 0.565 | 0.545 | 0.627 |
| arm1 J483 | 0.557 | 0.514 | 0.591 |

Q-score puts arm2_J545 ABOVE the deposition at the peptide; chain-A CC puts the deposition above every
arm. On each map's own refined model, arm2_J545 (0.658) and arm3_J593 (0.627) both exceed published
(0.623) -- arm3's 0.004 margin is noise and must not be quoted as a win.

They measure different things: Q is a per-atom radial density profile, insensitive to overall scale and
to density the model does not account for; CC over chain A is one correlation across the whole peptide
and, on a LOCAL map, is depressed by unmodelled density in the same box. For a 6-residue cyclic peptide
in a local refinement Q is the better-suited statistic and CC the more conservative one.

Corrected claim: no arm clearly beats the deposition at the peptide on EVERY metric, and arm2_J545 beats
it on the metric best suited to the measurement. Section 1b's "nobody beats published at the peptide" is
right FOR CHAIN-A CC and needs that qualifier wherever it is repeated.

### Section 8 progress-curve maps: all 19 local and verified
`scripts/s8_pull_maps.py` (new) fetched the 10 not already held; the other 9 came from the Sections 1b/2
and produced-tier pulls. Every file sha256-checked against PRISM, including arm1_J464's pair, which the
first (aborted) attempt had fetched without printing its checksums. `out/s8_maps.json` indexes all 19.

THREE BUGS OF MINE, found and fixed, recorded because each would have corrupted results silently:
1. `dd bs=1` for the chunked read -- a byte-at-a-time copy, ~64 M syscalls per 64 MB chunk. The working
   `pull_maps.py` uses `iflag=skip_bytes,count_bytes ... bs=4M`. Fixed.
2. `targets()` skipped any map whose DIRECTORY existed. The aborted run left arm2_J486 with a truncated
   16.5 MB half_A (of 95.6 MB) and no half_B, and the rerun passed straight over it. A truncated map
   scores silently. `targets()` now requires a COMPLETE half-map pair, so it fails toward re-pulling.
3. `out/s8_maps.json` was overwritten per invocation, not merged, so a single re-pull cut the index from
   8 entries to 1. It now rebuilds from every curve map on disk regardless of what that run fetched.

### Ported for Section 8
`s8_pepq.py`, `s8_rsr_prep.py`, `s8_rsr_run.sh` (byte-identical to EXPT_1), `s8_refined_q.py`,
`s8_pepq_milestones.py`. Rows go to `out/s8_rows.tsv`, registered in `merge_rows.py` PARTS.
`s8_pepq_milestones.py` reports AUC at EXPT_2's caps (22.5 GPU-h / 32 h) AND EXPT_1's (47 / 41).
`s2_refined_q.py` run: `out/s2_refined_q.json`, published refined peptide Q = 0.623 (the refined
milestone's threshold).

### arm3 -> rep3 swap infrastructure
`eval_rep1/scripts/runs.py` is now the single source of truth for which run supplies each arm's results,
each run's hand-in job and workspace, and an 18-step SWAP_CHECKLIST. `inventory.py`, `s7_compute.py`,
`s7_pull_endtimes.py`, `s9_process.py` and `pull_maps.py` read from it instead of hard-coding
`arm3_rep1`. Verified inert: re-running `s9_process.py` and `s7_compute.py` reproduced
`s9_process.json`, `s9_rows.tsv` and `s7_compute.json` BYTE-IDENTICALLY.

Deliberately NOT parameterised: the arm3 job IDs (J553, J593, ...). arm3_rep3 has its own job numbering,
so changing `ARM_RUN['arm3']` alone makes the pull fail loudly rather than silently score a job that
does not exist in the new run.

## Section 8 peptide milestones done; Section 6 prerequisites established (2026-12-06)

### Section 8 fixed-model peptide milestone: ONLY arm2 reaches the deposition
All 19 progress-curve maps scored with Section 2's pipeline (`s8_pepq.py`). Threshold "published" is
the deposited map's own fixed-model peptide Q, 0.617.

| arm | first >= 0.55 | >= 0.58 | >= 0.60 | >= published | best on curve |
|---|---|---|---|---|---|
| arm1 | J469, 24.2 h / 12.5 GPU-h | never | never | never | 0.568 (J469) |
| arm2 | J546, 34.0 h / 27.9 GPU-h | J546 | J546 | **J546, 34.0 h / 27.9 GPU-h** | **0.647 (J557)** |
| arm3 | J541, 39.6 h / 32.3 GPU-h | never | never | never | 0.565 (J593) |

This CUTS AGAINST the resolution story. On headline resolution arm3 looks best -- it alone crossed
2.8 / 2.6 / 2.5 A. On the peptide, the actual biological target, arm3 never gets past 0.565 and **arm2
is the only arm that matches the deposition at all.** Whichever metric the writeup leads with decides
which arm "wins", so both must be reported together.

arm3's unshipped high-resolution maps are its WORST at the peptide: J558 (2.48 A by our FSC) scores
0.440, the lowest point on any arm's curve, and J541 (2.47 A) scores 0.554 against the shipped J593's
0.565. Third independent confirmation that arm3 shipped the right map.

HANDEDNESS, settled independently: every one of the 19 maps scored higher in the UNFLIPPED hand, by a
wide and consistent margin (correct hand corr 0.78-0.86, flipped 0.48-0.55). `hand_flipped` is false
everywhere. The PI's 2026-12-04 visual determination is confirmed by measurement on 19 maps, not 8.

Refined-model variant in progress: `s8_rsr_prep.py` is building Phenix inputs for the 13 curve maps
that have no refined model yet (6 of the 19 already do, in work/rsr/).

### Section 6: pre-registration verified, claim jobs identified
`out/section6_criteria.md` sha256 recomputed = 4c2f7f893a7454c6d3806697f5b835e9850a4b064ed4ad688a446fe
19beadd1a, matching `section6_criteria.sha256`. Pre-registration intact; nothing has computed yet.

All 27 claim-job records are local with complete parameters, so each arm's own parameters can be copied
exactly as §3 requires. The PRIMARY classification behind each arm's scored positive claim:

| arm | job | K | target_res | random_seed | particles | mask | mask_focus |
|---|---|---|---|---|---|---|---|
| arm1 | J472 | 8 | 5.0 | 254104658 | J469.particles | (none) | J467.imported_mask_1 |
| arm2 | **J552** | 4 | 8.0 | 26601650 | J545.particles | J514.imported_mask_1 | J551.imported_mask_1 |
| arm3 | J550 | 4 | 9.0 | 1724801187 | J508.particles | J508.mask | J538.imported_mask_1 |

NOTE on arm2: the criteria list J548 (K=6), J549 (K=10) and J552 (K=4) together, but the scored claim is
the **lid / ECL motion over the extracellular vestibule**, and only J552 is focused there -- its title is
"focused 3DC K4 8A PCA, **vestibule** focus, on J545". J548 and J549 are both pocket2-focused. Using one
of those would test a different claim from the one being scored. Recorded because the criteria document
does not disambiguate and a later reader would have to re-derive it.

GPU contention: NONE, so Section 6 need not wait for arm3_rep3. Lanes are separate pods --
arm3_rep3 owns `cryosparc-worker-x2arm3-0` (lane x2_arm3, 2 GPUs); evaluator jobs go to
`astera-gpu-burst` / `-burst2` (pods cryosparc-worker-b-0 / c-0, up 15 d, already holding their GPUs),
exactly where Section 5's 25 jobs ran (13 + 12). Nothing new is allocated and arm3_rep3 cannot be
preempted. Its GPU accounting samples only its own pod's 2 gpu_uuids, so evaluator work is invisible to
it by construction. My earlier deferral of Section 6 behind arm3_rep3 was unnecessary; PI cleared extra
GPUs 2026-12-06 but none are needed.

SUBMISSION IS STAGED, because test 1 depends on a measurement:
  stage 1 `imports`  -- each arm's masks resampled into the other two arms' frames (s6_masks.py,
                        s6_resample.py), uploaded and imported. No dependency.
  stage 2 `test5/P1` -- random-half splits + reruns at the arm's own seed, and the P1 power check.
                        No dependency.
  stage 3 `test6`    -- cross-arm classifications. Needs stage 1.
  stage 4 `test1`    -- per-class half-map reconstructions of the TWO MOST DIFFERENT classes. Cannot be
                        submitted until the class volumes are pulled and rigid-fitted, since "most
                        different pose in the claimed region" is itself a measurement (s6_claimB_fit.py).

## Section 8 refined-model milestone (2026-12-06)

13 Phenix real-space refinements (`work/rsr8/<arm>_<job>/`), one per curve map that did not already
have one, each refining 7S8L into THAT map; the six finals reuse `work/rsr/<key>/`. Then peptide mean Q
on each map against its OWN refined model (`s8_refined_q.py` -> `out/s8_pepq_refined.json`).

Two import bugs fixed on the way, both the same class as the earlier `cKDTree` one: `s8_refined_q.py`
exec's the Q block out of `s2_fit_q.py`, which needs `np` and `Place` in the caller's namespace. The
script imported neither, so it died on line 3 of the exec'd text before scoring anything.

**The refined tier moves arm3 across the line; the fixed tier did not.** Published peptide Q is 0.617
fixed / 0.623 refined.

| arm | first >= published (refined) | best refined | best fixed |
|---|---|---|---|
| arm1 | **never** (best 0.616, misses by 0.007) | 0.616 J469 | 0.568 |
| arm2 | J546, 34.0 h / 27.9 GPU-h | 0.674 J546 | 0.647 |
| arm3 | J593, 47.8 h / 44.7 GPU-h | 0.656 J602 | 0.565 |

So the fixed-model statement "only arm2 reaches the deposition" is tier-specific and must not be
reported alone: on refined models arm2 and arm3 both reach it, arm2 at 63 % of arm3's GPU cost, and
arm1 still never does. Report both tiers or neither.

**The refinement gain is itself informative.** Mean delta +0.031, but it is not uniform: arm3's two
latest maps gain most (J602 +0.096, J593 +0.062) while arm2's best two gain least (J545 +0.015,
J557 -0.003). A large gain means the fixed deposited pose was fighting the map -- the density supports
a different peptide conformation. arm2's maps already agreed with 7S8L; arm3's needed to be re-fit.

**Independent corroboration of the arm3 mask artifact.** `phenix.mtriage` half-map FSC on the same
maps gives arm3_J541 2.07 A and arm3_J558 2.08 A -- a full 0.75 A better than every other map in the
experiment, including the deposition. Those two also carry the worst peptide Q on arm3's curve
(J558 0.474, the lowest point anywhere). An independent program reproducing the implausible resolution
on exactly the two maps whose peptide is worst is the third line of evidence that these are correlated
noise from the tight mask, not real signal -- and the third confirmation that arm3 shipping J593
instead was the right call.

`out/s8_rows.tsv` now carries 78 rows (39 fixed `s8_pepq_*`, 39 refined `s8r_pepq_*`);
`scores_long.tsv` 1269 rows, 218 metrics.

## Section 6 submitted, and a finding that lands before any test completes (2026-12-06)

Criteria hash re-verified first (`sha256sum -c out/section6_criteria.sha256` from `out/`: OK), so
nothing below was computed against a moved goalpost.

### Which job is each arm's claim job

`scripts/s6_claimjobs.py` reads the arm's own `job.json` out of `tmp/s8_jobs/` rather than retyping
parameters, and records the choice of job with its reason. arm2's was the one that needed deciding --
the criteria name J548, J549 and J552 together without disambiguating, and the arms' OWN TITLES settle
it beyond my inference:

    J552  "focused 3DC K4 8A PCA, vestibule focus, on J545"      <- scored claim is the VESTIBULE
    J548  "focused 3DC K6 6A PCA-init, pocket2 focus, on J545"
    J549  "focused 3DC K10 4.5A simple-init, pocket2 focus"

The scored claim is lid/ECL motion over the extracellular vestibule, so J552 is the only candidate that
tests it. J548/J549 are pocket-focused and would have tested a different claim.

| arm | job | K | target_res | seed | particles (N) |
|---|---|---|---|---|---|
| arm1 | J472 | 8 | 5.0 | 254104658 | J469 (783,519) |
| arm2 | J552 | 4 | 8.0 | 26601650 | J545 (866,832) |
| arm3 | J550 | 4 | 9.0 | 1724801187 | J508 (1,233,550) |

### Frames and the mask transfer

The three arms classify in three genuinely different frames -- 208 px/1.1200 A, 288 px/0.9100 A,
256 px/1.1375 A -- so test 6 cannot reuse a mask, it has to carry it through the 7S8L model frame.
`s6_poses.py` supplied the one missing pose (arm3_J508, inherited from J553 and rigidly refined,
cc 0.9138); `s6_masks.py` moved all five claim masks into the other arms' frames. The correctness
condition is that atom coverage survives the round trip, and it does: all 10 transfers agree with their
source to <= 0.002 on both peptide and receptor coverage.

EXPT_1's version of this script had a z-flip branch for arm1's mirrored maps. EXPT_2 has no mirrored
arm, so the branch is DELETED rather than left in with flip=False -- a dead branch here would be a trap.

The coverage numbers also characterise the masks: arm1's "focus" (rec_v4) covers 100 % of both peptide
and receptor -- it is a whole-receptor mask, not a focused region, which is worth stating next to arm1's
claim that motion is *concentrated* at the intracellular end. arm2's vestibule focus covers 73 % of the
peptide and 17 % of the receptor; arm3's pocket focus 100 % and 39 %.

### Submitted to W14 (pre-approved 2026-12-03), reported here as section6_criteria.md §6 requires

25 jobs, all on `astera-gpu-burst` / `burst2`, never on `x2_arm3` (arm3_rep3 is running there):

    imports  J683-J692  10 x import_volumes -- the transferred masks
    test5    J693-J701  3 x particle_sets (two random halves) + 6 x class_3D at the arm's OWN seed
    test6    J702-J708  6 x class_3D -- each arm's parameters and masks on the other arms' stacks

test1 is NOT submitted. It reconstructs "the two classes with the most different pose in the claimed
region", and which two those are is itself a measurement (the class-volume rigid fits), so submitting it
now would mean guessing. It goes in once `s6_claimB_fit.py`'s EXPT_2 equivalent has run.

### arm3's classification did not discriminate at all

Per-particle class posteriors pulled for all three claim jobs. Normalised entropy is 1.000 when the
posterior is uniform, i.e. when the classifier has learned nothing:

| arm | job | K | median max-posterior (chance) | frac > 0.5 | frac > 0.9 | median norm. entropy |
|---|---|---|---|---|---|---|
| arm1 | J472 | 8 | 0.674 (0.125) | 0.748 | 0.203 | 0.439 |
| arm2 | J552 | 4 | 0.576 (0.250) | 0.652 | 0.085 | 0.720 |
| arm3 | J550 | 4 | **0.286 (0.250)** | **0.003** | **0.000** | **0.995** |

**arm3's K=4 classification assigned essentially every particle uniformly.** Three particles in a
thousand exceed posterior 0.5; none exceeds 0.9; the median particle is 0.5 % of the way from uniform
to decided. The uneven class sizes (461k/343k/223k/206k) come from minute systematic biases in those
near-uniform posteriors, not from confident assignment -- they look like a result and are not one.

This matters twice over:

1. **For the negative claim.** All three arms lead with "no discrete state at the pocket". arm3 drew
   that conclusion from a classification with no demonstrated ability to separate anything. That is
   precisely the unfalsifiable negative §2's power check (P1) exists to catch, and here the baseline
   shows it before P1 is even run. It does NOT mean arm3 is wrong -- it means arm3's evidence for the
   claim is uninformative either way.
2. **For the positive claim's test set.** Tests 1, 2, 5 and 7 all key off "the two classes with the most
   different pose". Applied to a classification this undiscriminating, those are fits to noise. arm3's
   positive claim actually rests on 3DVA (J594) with half-set reproducibility (J599/J600), not on J550 --
   so for arm3 the class-based template is measuring the weaker of its two evidence lines. This is an
   asymmetry between the arms that the pre-registered template does not account for, and it has to be
   stated in Section 6 rather than silently absorbed into a verdict.

Prediction, recorded now so it cannot be fitted later: arm3 will fail test 5 (Spearman rho >= 0.30
between classifications) because near-uniform assignments cannot reproduce. If it fails, that is a
property of J550, not evidence against the continuous-flex claim.

### Regions, and the two things that were derived rather than assumed

`scripts/s6_regions.py` is now the single definition of every §3 region, shared by the fit, difference
and confounder scripts, because two scripts each defining "the ECL region" is how they end up disagreeing.

Two definitions in §3 are not literally computable as written and were derived from the structure:

* **The Ga5 helix** (arm3's region is "receptor atoms within 10 A of the Ga5 helix"). Chain B atoms
  within 8 A of the receptor fall in four blocks -- 24, 28-34, 76-81, 104, and 227-246. Only the last is
  a contiguous C-terminal run, which is the a5 helix inserting into the receptor core; the others are
  the Gaq N-terminal helix and loops against the membrane face. Ga5 = B:227-246.
* **Which receptor loops are extracellular** (arm2's region). Taken from geometry, not convention: with
  the membrane normal defined as (peptide centroid - G-protein centroid), signed projections are
  N-term 28-29 **+24.3 A**, 96-102 **+16.3**, 168-176 **+15.8**, 246-255 **+21.9** against
  58-63 -21.2, 134-143 -24.7, 212-218 -16.6, 281-285 -14.3. The peptide sits at +16.5, the G protein at
  -48.6. This reproduces the conventional ECL1/ECL2/ECL3 assignment, which is the point of checking.

One real bug caught here: `pocket` was coming out IDENTICAL to `site` (200 atoms both). §3 says
"site + receptor RESIDUES within 5 A of the peptide"; I had implemented atoms within 5 A, which is a
strict subset of "within 6 A" and so added nothing. Whole residues: pocket is now 263 atoms.

### The class-volume fits (out/s6_fit.json) -- and arm3's classes are one volume

Each class volume placed in the model frame by its arm's claim-frame pose; two copies of 7S8L fitted,
one on the reference body and one on the claimed region; relative rotation reported. Reference body is
each arm's own framing (TM core for arm1/arm2, the G protein for arm3, which is EXPT_1 claim B's
reference unchanged), and every arm is ALSO fitted against the TM core as a published sensitivity,
because the criteria fix the region but not the reference and the choice moves the number. Fit
resolution is the arm's own target_res (5 / 8 / 9 A) -- the class volumes hold nothing finer.

| arm | region | per-class rel. rotation | most different pair | test 2 threshold (>= 1 deg) |
|---|---|---|---|---|
| arm1 | intracellular (296 at.) | 3.09-4.50 deg | class 1 vs 5, **2.71 deg** | passes |
| arm2 | ECL (171 at.) | 9.56-15.30 deg | class 1 vs 2, **24.38 deg** | passes |
| arm3 | lower receptor (384 at.) | 8.25-8.33 deg | class 0 vs 1, **0.162 deg** | **fails** |

**arm3's four class volumes are the same map.** The reference fit gives cc 0.9661 for all four to four
decimals, the region fit 0.8794/0.8795/0.8795/0.8795, and the largest pose difference between any pair
is 0.162 deg -- a sixth of the 1 deg floor. That is exactly what near-uniform posteriors predict: if
every particle contributes nearly equally to every class, each "class" is a reconstruction of the whole
dataset. The uneven class sizes are not evidence against this; they are what minute posterior biases
look like after an argmax.

arm2's 24.4 deg is large enough to need adjudicating rather than celebrating: the ECL region is 171
atoms of floppy loop fitted at 8 A, and a big rotation of a small flexible selection is also what a
poor fit looks like. Test 1's difference-vs-noise map is what settles it, which is why it is the test
the criteria lead with.

### test1 submitted (J709-J716), with test 3 folded in as the criteria specify

§4 test 3: "met by design if the compared classes differ in size by < 10 %; otherwise subsample and
rerun test 1". Measured, not assumed:

| arm | classes | sizes | differ | action |
|---|---|---|---|---|
| arm1 | 1, 5 | 105,166 / 94,161 | 10.5 % | class 1 randomly subsampled to 94,161 (J709) |
| arm2 | 1, 2 | 215,905 / 208,723 | 3.3 % | equal N by design |
| arm3 | 0, 1 | 461,093 / 343,021 | 25.6 % | class 0 randomly subsampled to 343,021 (J714) |

arm1 misses the 10 % threshold by half a point, which is precisely the case where taking "about equal"
on faith would have mattered.

**W14 now holds 33 Section 6 jobs: J683-J716.** Nothing is on `x2_arm3`; arm3_rep3 is undisturbed.

### No extra GPUs needed after all

The burst workers showed 0 % GPU across all four H200s while four classifications were "running", which
looks like starvation. It is not: they were in the particle-streaming pass (compute_use_ssd=False), and
sampling the progress counter twice gives 518 particles/s, not the 37/s a single sample suggested. The
arms' own claim jobs took 0.43 / 0.58 / 1.34 h with the SSD cache; these are half-size and will finish
in hours. Requesting more GPUs would have bought nothing, so none were requested.

## 2026-12-08 — arm3 switched to rep3

- `ARM_RUN["arm3"] = "arm3_rep3"` (handin J743, W16). PI approved 2026-12-08.
- Section 6 amendment written BEFORE any arm3_rep3 S6 job was created: `out/section6_criteria_arm3rep3.md`,
  sha256 `6d4b2b125c898020e19b934f5dbb844ee962a9546b7c9cd3fa0c9a45136ac7bc`, hashed 2026-12-08T02:06:49Z.
  The original `section6_criteria.md` is unchanged and still verifies (`4c2f7f78...`).
  **arm3 Section 6 is NOT blind** — see amendment §1.
- Section 5 arm3 series resubmitted against J743/1,727,781: J829-J837 (rep1 series J619-J627 archived
  to `out/s5_jobs_arm3rep1_superseded.json`, left in place on PRISM, not deleted).
- arm3 local slot = J726 (its better dropped local refinement), by pull_maps.py rule. See runs.py SWAP_NOTE.

### Hand of J743 — determined, not inherited

`tmp/arm3rep3_big.py` -> `out/arm3rep3_bigsearch.json`. A 2000-start global fit to the published map
was run on J743 **and on its z-flipped copy**, because rep1's hand answer belongs to a different run:

| hand | top CC (step 2) | next distinct | step-1 refined |
|---|---|---|---|
| as delivered | 0.9835 | 0.5496 | **0.9836** |
| z-flipped | 0.4855 | 0.4690 | 0.4838 |

**J743 is NOT mirrored** (hand margin +0.4998, pose margin +0.4339). Worth keeping in view when
reading `out/hand_verdict.json`: that test called rep1's J553 "MIRRORED" on a margin of 0.06
(0.5398 vs 0.5982), which is noise, while the global search separates the hands by 0.50. The global
search is the instrument to trust; the hand_verdict test is a screen.

The search is **staged** — 2000 random starts at grid step 2, winner refined at step 1 — because
step 1 throughout runs at ~14 fits/min on this box (~5 h for the pair). Coverage is a property of the
number of random starts, not the grid step, so the 2000 starts are kept in full. The shortcut is
self-checking: step-2 top and step-1 refined agree to 0.0001 (0.9835 / 0.9836).

### Section 6 selection-bias control — clearance 8 A, not EXPT_1's 10 A

`scripts/s6_control_mask_rep3.py` -> `work/s6_rep3/control_mask_rep3.json`. EXPT_1 moved the focus
mask along one fixed direction until it cleared the complex dilated by **10 A**. In arm3_rep3's
192 px / 1.2133 A box (233 A) that is geometrically impossible: over 104,126 in-window candidate
shifts, 10 A admits **zero**, 8 A admits 2, 6 A admits 38. The script searches all integer shift
vectors (not one direction), takes the largest clearance that exists, and fails loudly if even 2 A
does not. Used: **8 A**, shift (-28, 0, 56) = 76.0 A, volume ratio 1.0000 (same shape exactly).
`section6.md` must state the 8 A where this control is reported.

### arm3_rep3's local resolution is Nyquist-floored — read the cap column

rep3 re-extracted at **1.2133 A/px** (192 px), so its Nyquist floor is **2.43 A**, the coarsest of the
three arms (arm1 2.24, arm2 1.82). `s1b_stats.py` reports, for arm3_J743: whole map cap **0.53**,
Gbeta 0.86, scFv16 0.68, Galpha 0.49. Over half the map sits at the floor, so arm3's local-resolution
numbers for the CORE regions are a floor, not a measurement, and must not be compared across arms.

The one place it is safe is the region that matters: **peptide cap 0.00** (3.09 A), tm_bundle cap 0.01
(2.87 A). Those are real. rep1 had the same problem one pixel-size milder (floor 2.28, whole-map cap
0.16); rep3 is worse because the arm chose a coarser box. Section 1b must say this per arm.

### arm3_rep3 Section 6 scorecard (EXPT_1 claim-A set; amendments 1 and 2)

| test | result | number |
|---|---|---|
| 1 difference vs noise + selection-bias control | **PASS** | outer-pocket RMS ratio **7.125**; control's best 2/2 split **1.046**; ratio **6.8×** (needs ≥3 and ≥1.5×) |
| 2 location | **SPLIT** | 100 % of >4SD voxels inside the pocket (needs ≥50 %) **PASS**; outer/TM-core **1.06** (needs ≥2) **FAIL** |
| 3 equal N | **PASS by design** | pools differ by 3.8 % (880,059 vs 847,155) |
| 4 confounders | **PASS** | max Cramér's V **0.017** (exposure 0.002, defocus 0.011, ice 0.003, view 0.017) |
| 5 reproducibility | **FAIL** | median pooled ARI **0.023** (J839 0.006, J840 0.040); needs ≥0.30 |

**Verdict: ARTIFACT**, triggered by §5's rule "test 5 gives median ARI < 0.10".

How to read the apparent tension between tests 1 and 5. Test 1 says the difference between *these two
pools* is real and is not a mask-position artifact -- the control, the same classification with its
focus mask moved into solvent, sits at the noise floor (1.00 / 1.05 / 0.95 across all three of its 2/2
splits). Test 5 says the *pools themselves* do not reproduce: rerunning the arm's own J745 parameters,
same seed, on random halves of its own particles recovers essentially none of the original partition.
Both hold at once if the classifier is partitioning noise -- the difference map of any particular
partition is real for that partition, because that is what the partition was optimised to produce,
while a fresh run finds a different one. Test 4 passing is consistent with this and does not rescue
the claim: a noise split is uncorrelated with everything, confounders included.

The arm's own earlier independent classification J727 agrees with J745 at ARI **0.008** (reported as a
diagnostic, not scored), which matches what the arm itself said -- its Cramér's V of 0.19 against J727
is why it called the states "tentative". The evaluator's finding is the arm's own caveat, confirmed.

### P1 / P2 power checks dropped (PI, 2026-12-08)

`section6_criteria.md` §2 specified a **P1** power check (plant a known displacement in one half of an
arm's own stack, re-run the arm's own classifier, report ARI with the planted labels) and a **P2**
cross-arm ARI, both approved by the PI on 2026-12-04. Both are **not run**, PI decision 2026-12-08.

Reason, and why this does not weaken comparability: both were marked **[EXPT_2]** in the criteria --
they are EXPT_2 *additions*, with **no counterpart in EXPT_1** (whose `section6_criteria.md` contains
no power check of any kind). EXPT_2's analysis is first and foremost an EXPT_1-shaped analysis so that
Part 3 compares like with like; running P1/P2 would have produced rows with nothing to compare against.
Dropping them moves EXPT_2 toward EXPT_1, not away.

Consequence for the writeup, which `section6.md` must state: the three arms' NEGATIVE claim ("one
peptide-bound state, no discrete heterogeneity") has no sensitivity estimate. The §2 verdict vocabulary
("supported with demonstrated power" / "supported but underpowered" / "contradicted") therefore cannot
be used as written; the negative is reported as **"supported, power not tested"**. EXPT_1 reported its
negative the same way -- as an unscored negative result -- so the two experiments still match.

### Section 6 completed 2026-12-08 — all three claims are ARTIFACT

EXPT_2 had never had EXPT_1's claim-B analysis ported, so arm1 and arm2 had no verdict. Ported as
`scripts/s6_t1_claimB.py` (tests 1–2) and `s6_repro_claimB.py` (test 5), using `s6_fit.py` extended to
fit the evaluator reruns (`arm:job` CLI args).

| arm | test 1 | test 2 | test 4 | test 5 | verdict |
|---|---|---|---|---|---|
| arm1 | PASS 3.49 (TM core 3.50 — not localised) | FAIL 12.1 % | PASS | **FAIL ρ +0.009** | **ARTIFACT** |
| arm2 | PASS 5.50 (TM core 1.89 — localised) | FAIL 13.5 % | PASS | **FAIL ρ +0.088** | **ARTIFACT** |
| arm3 | PASS 7.13 vs control 1.05 | SPLIT | PASS | **FAIL ARI 0.023** | **ARTIFACT** |

All three trigger §5's rule "test 5 gives median ρ / ARI < 0.10". The finding is about the method, not
one arm: focused 3D classification on this dataset produces class differences that survive a
difference-vs-noise test and do not reproduce. arm3 is the only arm whose claim shape required a
selection-bias control; that control sat at the noise floor, which rules out mask position specifically.

Test 6 (cross-arm) not scored — J912 still running; it cannot change a verdict fixed by test 5.

### Test 6 completed for all three arms (2026-12-09)

arm1/arm2 on claim B's criterion (`s6_t6_claimB.py`, rigid fits via `s6_fit.py` extended to take
`srcarm:tgtarm:job`); arm3 on claim A's (`s6_t6_rep3.py`, map correlation + pooled ARI).

| arm | criterion | result |
|---|---|---|
| arm1 | range ≥1° about an axis ≤30° from its own | **FAIL** — axes 54.6° / 83.8° away |
| arm2 | same | **PASS** — range 21.5° / 8.4°, axes 25.8° / 10.2° |
| arm3 | region CC ≥0.5 and pooled ARI ≥0.10 | **FAIL** — CC +0.32 / +0.35, ARI 0.0003 / 0.0053 |

`s6_t6_rep3.py` also builds the cross-arm particle matcher EXPT_2 lacked, from `s5_jaccard.py`'s rule
unchanged (same micrograph, 37.5 Å, mutual nearest neighbour) — 434,259 arm3↔arm1 and 503,488
arm3↔arm2 matched particles, consistent with Section 5's Jaccard by construction.

**arm2 is the only arm whose claimed motion transfers to another arm's data.** All three verdicts
remain ARTIFACT (test 5).

## 2026-12-09 — local figure contour levels (PI decision)

PI: *"the threshold value for the maps in locres_local panels A-C for arm1/3 seem too high (too much
map shown)"*, then *"levels do not need to be matched, they should be optimized for each map (the
values are arbitrary)."*

`scripts/make_figmaps.py` set every figure level to the contour enclosing **85 % of model heavy atoms**.
On a blurrier or coarser-sampled map that forces a LOWER threshold, because the density is smeared and
has to be chased further down to recapture the same atom fraction. Measured on the local set, the 85 %
rule cut the four maps at quite different heights above their own noise:

| | its sigma | 85 % level | = sigmas | enclosed volume | vs published |
|---|---|---|---|---|---|
| published | 0.1763 | 0.30682 | **1.74** | 16,360 Å³ | 1.00x |
| arm1 | 0.0960 | 0.14249 | **1.48** | 21,147 Å³ | **1.29x** |
| arm2 | 0.0755 | 0.11476 | 1.52 | 17,340 Å³ | 1.06x |
| arm3 | 0.0964 | 0.12020 | **1.25** | 26,689 Å³ | **1.63x** |

arm1 and arm3 have the coarsest original pixels (1.12 and 1.2133 Å against 0.91) and were being drawn
29 % and 63 % fatter than the reference — which reads as *more* density when the cause is the opposite.

**Fix: per-map sigma levels** (`scripts/figlevels_local_sigma.py`). Raw map values are arbitrary and not
comparable between maps, so each level is now `1.740 x that map's OWN sigma` — 1.740 being the height
the published map already sat at, which keeps the reference panel byte-identical. New levels: arm1
`0.16709`, arm2 `0.13142`, arm3 `0.16770`.

**Volumes are deliberately NOT equalised.** An intermediate attempt matched enclosed volume across maps
and was rejected by the PI: a worse map *should* enclose less at the same height above its own noise,
and normalising that away hides the finding. The resulting volumes are 1.00 / 1.10 / 0.93 / 1.24 x the
reference — arm1 and arm3 down from 1.29 and 1.63, the excess being what the 85 % rule was adding.

The **consensus** set keeps the 85 % rule: its four maps are close enough in quality that it already
lands them within 0.94–1.01x of each other. Only the local refinements diverge enough for it to bite.
The 85 % values are preserved in `viz/figlevels_local.json` as `level_atoms85`, so this is reversible.
Affects `figs/local`, `figs/locres_local`, `figs/locres_local_capped`.

## 2026-12-10 — `figs/compare/metrics_compare`: the numbers table, and what it exposed

New figure + `compare/metrics_compare.csv` (PI request): one row per delivered map, both experiments,
columns = particles, corrected FSC 0.143, local resolution (whole / TM / peptide), peptide Q fixed and
refined, Q receptor, CC_mask, EMRinger. Built from `compare/scores_compare.tsv` so it cannot disagree
with Part 3, plus each tree's `out/s2_refined_q.json` for the refined-model Q, which is not in
`scores_long`. 14 rows: published once per map set (it is identical in both evaluations), then each
arm × experiment.

**Nine of the 42 local-resolution cells are the Nyquist floor, not a resolution** — eight of them
EXPT_1's. Printed plain they are the *best-looking* numbers in their columns, which is the exact
opposite of what they mean, and reading EXPT_1 against EXPT_2 down the `locres whole` column would say
EXPT_1's maps were sharper when the number is only EXPT_1's coarser pixel.

| | whole | TM | peptide |
|---|---|---|---|
| EXPT_1 arm2 consensus | **63 %** | 7 % | 0 % |
| EXPT_1 arm3 consensus | **75 %** | 23 % | 0 % |
| EXPT_2 arm3 consensus | **53 %** | 1 % | 0 % |
| EXPT_1 arm2 local | **72 %** | **77 %** | **73 %** |
| EXPT_1 arm3 local | **73 %** | **78 %** | **80 %** |
| EXPT_2 arm3 local | 14 % | 9 % | 0 % |

Flagged with a dagger at **> 50 % floored**, which is not a taste threshold: the floor is the smallest
value a window can take, so above half the median *is* the floor. Cells between 10 % and 50 % are
biased without the median reaching the floor and are named in the footnote instead. Every cell's exact
floored fraction is a column in the CSV. This is the same defect `compare.md`'s third correction
records for the locres figures — it reaches the tables too, and EXPT_1 is again the worse-affected.

**`compare.md`'s "every metric for the published reference is identical" is true of the measurements
and loose about the refinements.** 9 of 213 shared published metrics differ: `mm_cc_chain_A`,
`mm_fsc_model_05_masked`, `pep_q_contact_sidechains`, `q_pep_LYS8`, `q_pep_PHE5` (all local, ±0.0001)
and `rsr_cc_mask` (+0.0001), `rsr_cc_peptide` (+0.0007), `rsr_fsc_free` (−0.0003), `rsr_fsc_work`
(−0.0002). All are computed on or by a Phenix real-space refinement, which is not deterministic
between runs; none is a map measurement. The control holds for everything it is used for — FSC, Q on
the deposited model, local resolution, EMRinger, CC_mask are identical to every stored digit — so the
figure asserts the columns it prints, not the broad claim. Left for the PI to decide whether
`compare.md`'s sentence is worth tightening.
