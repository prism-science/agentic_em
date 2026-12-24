# Prompt: evaluate EXPT_2 exactly as EXPT_1 was evaluated, then compare the two experiments

You are the evaluation agent for **EXPT_2**. EXPT_1's rep1 has been fully evaluated (scoring sections A–9, Phenix model
refinement, claim tests, and a set of publication figures). Your job is to (1) apply the **identical** analysis to EXPT_2's
rep1, (2) regenerate **every** figure for EXPT_2 in the same style, and (3) build a comparison of EXPT_1 vs EXPT_2. Work
carefully and verify as you go; the PI (use they/them) will review and iterate with you.

Paths below are relative to `<AGENTIC_EM_ROOT>/` unless absolute.

---

## 0. Hard rules (non-negotiable; same as EXPT_1)

- **Write only inside `agentic_EM/`.** EXPT_2 evaluation outputs go in a new tree `EXPT_2/eval_rep1/` (mirror of
  `EXPT_1/harness/eval_rep1/`); temp files in `EXPT_2/tmp/` (create it). Never write to `/tmp`, system directories, or a
  scratchpad. No system-wide installs.
- **Do not modify EXPT_1.** Read `EXPT_1/harness/eval_rep1/` freely, but copy scripts into the EXPT_2 tree and adapt the
  copies. EXPT_1 is mid-experiment (reps 2–3 pending).
- **Never edit** `EXPT_1/guidance_library/`, the PI's files, the `preprocessing` or `canary_ws` workspaces, raw data,
  or anything under `EXPT_2/results/`, `EXPT_2/runs/`, `EXPT_2/templates/` (treat run outputs as read-only evidence).
- **Deletion:** delete only files you created, only inside `agentic_EM/`, **one item per command**. Ask before deleting
  anything on PRISM. Never delete original files.
- **PRISM / CryoSPARC:** read-only checks are fine (`kubectl -n diffuse exec cryosparc-master-0 …`,
  `KUBECONFIG=~/.kube/cluster-oidc.yaml`; tokens last 24 h, re-login is a browser step the PI does).
  **Pre-approved by the PI (2026-12-03):** the evaluator-only CryoSPARC jobs that Sections 5 and 6 need (B-factor subset
  refinements; claim-test reruns, controls and reconstructions), run exactly as EXPT_1 ran them — in a dedicated evaluator
  workspace hidden from the arms (EXPT_1 used W8), copying each arm's own job parameters and changing only the seed, the
  particle subset or the mask frame (EXPT_1 `section6_criteria.md` general rules; `scripts/s5_cs_submit.py`). Tell the PI
  when you submit them (job UIDs, workspace) and log them in NOTES.md. **Ask the PI before anything else on PRISM/CryoSPARC**
  (other job types, changes to the arms' workspaces, deletions, pods, settings).
- **Secrets:** never read or print `~/.agentic_em_private/*`, tokens or credentials; no secrets in files you write.
- **No leakage into runs:** EXPT_2 runs were de-identified (no dataset name / library). Nothing you write may enter any
  `EXPT_2/runs/` or sandbox directory, and do not launch real runs (the PI types LAUNCH).
- **Pre-registration:** for any test with a pass/fail rule that has not yet been computed on EXPT_2 data (Section 6 claim
  tests in particular), write the criteria file **before** computing, exactly as `EXPT_1/harness/eval_rep1/out/section6_criteria.md`
  was written; record later changes as dated amendments with the reason and what had been seen.
- Report faithfully: if something fails, is approximate or was skipped, say so.

---

## 1. Read first (orientation)

1. `EXPT_2/SETUP_NOTES.md` — what differs from EXPT_1 and why. Key: **EXPT_2 = EXPT_1 with the guidance library removed**
   (same three arms: arm1 single agent, arm2 orchestrator + task specialists, arm3 orchestrator + job experts; same data
   starting point, same model, same fan-out widths). §7: freezes (account-gate pauses) are global and token-driven →
   **net-of-freeze (active) time is the metric that carries**; idle accounting has `account_gate` and `token_lapse` kept
   apart. §12–§14: workspaces are titled `x2_<run>`; EXPT_2 used its own project/W1 clone — **determine the CryoSPARC
   project UID and the `x2_*` workspace UIDs from `EXPT_2/results/*/cryosparc_jobs.json` and the master (read-only)**;
   `EXPT_2/config/site.yaml` still says P4 and may be stale.
2. `EXPT_2/results/` — `state.json` (runs `arm1_rep1`…`arm3_rep1`, all `done`; start/end, pauses, GPU UUIDs),
   `arm*_rep1/{run_meta.json, stream.jsonl, gateway.jsonl, cryosparc_jobs.json, collection.json, work_dir_files.tar}`.
   Note: unlike EXPT_1, there is no `audit.json` per run and no `results/analysis/`; regenerate those with the EXPT_2 copy
   of the harness tools (`EXPT_2/audit.py`; adapt `EXPT_1/harness/analyze_runs.py` → token totals, API-equivalent cost,
   job classes) **into your eval tree**, not into `results/`.
3. The EXPT_1 evaluation you are reproducing:
   - `EXPT_1/harness/eval_rep1/NOTES.md` — chronological log of every analysis step, decision and pitfall. **Read all of it.**
   - `EXPT_1/harness/eval_rep1/out/section*.md` — the reports (A_fsc, 1b, 2 + 2_rsr, 34, 5, 6 + 6_criteria, 7, 8 + judge
     rubric, 9). Reproduce the same tables for EXPT_2.
   - `EXPT_1/harness/eval_rep1/scripts/` — every analysis script (headers document the method; run commands in each).
   - `EXPT_1/harness/eval_rep1/figs/` — the current figure set (the old `figures/` tree is v1, superseded). Each figure
     script's header documents its data and design.
   - `EXPT_1/harness/eval_rep1/out/scores_long.tsv` — long-format score table (arm, replicate, map_job, metric, value,
     method, source). Produce the same for EXPT_2 with identical metric names.
   - The PI's analysis plan / scoring plan referenced in NOTES.md and HANDOFF (`EXPT_1/harness/HANDOFF.md`).
4. The figure style skill: `EXPT_1/harness/tmp/sfi_skill/scientific-figures-illustrator/` (SKILL.md, references/
   style_spec.md, tufte_rules.md, lessons.md, model_style.md). The shared implementation is
   `EXPT_1/harness/eval_rep1/figs/lib/{sfi.py, figstyle.py, check_figure.py}` — copy it, do not reinvent it.

---

## 2. Environment and tools (as used for EXPT_1)

- Python with cctbx/numpy/scipy/matplotlib/pymupdf/mrcfile: `EXPT_1/harness/local/envs/cctbx/bin/python` (reuse it;
  do not install elsewhere).
- Phenix 2.3: `EXPT_1/harness/local/phenix-2.3/bin/` (mtriage, map_sharpening, real_space_refine, molprobity,
  map_correlations, pdbtools). `phenix.map_model_cc` is retired in 2.3 → use `phenix.map_correlations`.
- ChimeraX 1.11 headless: `chimerax --nogui --offscreen --exit --script "<script> [args]"` (run from the directory the
  script expects; most EXPT_1 scripts use paths relative to `harness/` or `eval_rep1/` — check each header).
- References: deposited model 7S8L and published map EMD-24896 (half maps) are in `EXPT_1/harness/eval_rep1/ref/` and
  the processed comparison maps in `EXPT_1/harness/eval_rep1/viz/`. Reuse them (read-only); the published baseline is the
  same for both experiments.
- zsh quirks: word-splitting needs `${=VAR}`; `pkill -f` patterns can match their own command line — use specific PIDs.

---

## 3. Part 1 — reproduce the EXPT_1 analysis on EXPT_2

Create `EXPT_2/eval_rep1/{scripts,out,work,maps,figs,viz,chimerax}` and a `NOTES.md` you keep up to date. Copy each
EXPT_1 script, change only paths / run names / job IDs / workspace UIDs, and keep the method identical (note any forced
deviation in NOTES.md and the section report). Typical order (follow EXPT_1 NOTES.md for details and dependencies):

1. **Inventory:** list each arm's deliverables (from `collection.json` / `work_dir_files.tar` / hand-in), the final
   consensus and local maps, and the CryoSPARC job graph (`cryosparc_jobs.json`; job.json copies via read-only `cs`
   queries like EXPT_1's `tmp/s5_jobs/`). Pull half maps read-only into `EXPT_2/eval_rep1/maps/`.
2. **Map hand:** for every map, fit 7S8L in **both hands** before any analysis (EXPT_1's arm1 maps were mirrored and need a
   z-flip; never assume). Record poses (EXPT_1: `out/poses.json`, `s5_poses.json`, `arm1_axis_flip.json`).
3. **Section A** FSC with one fixed 7S8L soft mask, phase-randomisation correction, dip rule (`scripts/fsc_check.py`).
4. **Section 1b** local resolution (`s1b_locres.py`, `s1b_stats.py`). **PI decision (2026-12-03): colour by the magma
   scheme on ONE fixed range shared by every map of both experiments** (published + EXPT_1 arms + EXPT_2 arms, consensus
   and local): range = pooled 2nd–98th percentile of heavy-atom local resolution over all those maps, rounded to 0.1 Å
   (EXPT_1 alone gave 2.1–3.1 Å with viridis). Direction as in EXPT_1: **best resolution = brightest** → reversed magma
   (matplotlib `magma_r`; for ChimeraX `color sample` build the palette from ~9 evenly spaced `magma_r` samples, as
   `figs/structures/render.py` does for viridis in `VIR`/`PAL`). Re-render EXPT_1's local-resolution panels with the same
   palette and range **into the EXPT_2 tree** (e.g. `EXPT_2/eval_rep1/compare/locres_expt1/`), never into EXPT_1, so the
   two experiments' local-resolution figures are directly comparable.
5. **Section 2** peptide Q-score (fixed deposited model, `s2_fit_q.py`), cctbx CC/FSC-model (`s2_cctbx.py`), EMRinger
   (`s2_emringer.py`); **Phenix refinement** of each final map (`rsr_prep.py` → `rsr_run.sh` → `rsr_post.sh` →
   `rsr_analyse.py`, criteria/protocol = EXPT_1 `section6_criteria.md` amendment 2 + notes 2a/2b); **refined-model peptide
   Q** (`s2_refined_q.py`). Comparisons between maps use full-map models; half maps only for coordinate error and the
   overfitting check.
6. **Sections 3/4** anisotropy / orientation distribution (`s34_*`).
7. **Section 5** particles: funnel, Jaccard, B-factor subsets (`s5_*`). The B-factor needs evaluator-only NU refinements
   on random 10/25/50/100 % subsets (+ the equal-N subsets) of each arm's final consensus stack with one fixed protocol
   (`s5_cs_submit.py`) → **pre-approved**: submit them in the hidden evaluator workspace and tell the PI the job UIDs.
8. **Section 6** claims: identify what each EXPT_2 arm claimed (heterogeneity / states / motions) from its notebook,
   route.md and transcript. If an arm made a claim, write pre-registered criteria (reuse EXPT_1's seven-test template)
   **before** computing, then run the tests. Their evaluator CryoSPARC jobs (reruns with new seeds and on random halves,
   the solvent-focused selection-bias control, cross-arm classifications, class reconstructions with half maps) are
   **pre-approved**: same rules as above. If no arm made a claim, say so (EXPT_1's arm2 made none and was not penalised).
9. **Section 7** compute and idle GPUs (`s7_compute.py`) with EXPT_2's extra idle classes (`account_gate`, `token_lapse`).
10. **Section 8** route: job graph, mechanical labels, LLM-judge labels with the same rubric (`out/section8_judge_rubric.md`;
    three independent judges, `s8_route.py`, `s8_merge.py`), 20 % human-check sample for the PI, progress curves,
    milestones; **peptide-resolved milestone in both versions** — fixed deposited model (`s8_pepq.py`,
    `s8_pepq_milestones.py`) and each map's own refined model (`s8_rsr_prep.py` → `s8_rsr_run.sh` → `s8_refined_q.py` →
    `s8_pepq_milestones.py refined`; "published" threshold = the published map's value under the same treatment).
11. **Section 9** process / tokens / access (`s9_process.py`) and the cost timeline (`s9_cost_timeline.py`: session-total
    API-equivalent cost apportioned over time by price-weighted tokens per call; exact totals, approximate timing).
12. `scores_long.tsv` for EXPT_2 with the same metric names; keep a backup before each rewrite.

Use the **same thresholds and definitions** as EXPT_1 throughout (they were partly set post hoc in EXPT_1 — e.g. peptide-Q
milestones 0.55/0.58/0.60/published; keep them identical so the experiments are comparable, and say they are post hoc).

---

## 4. Part 2 — regenerate every figure for EXPT_2

Copy `EXPT_1/harness/eval_rep1/figs/` scripts into `EXPT_2/eval_rep1/figs/` and point them at EXPT_2 data. Figures
(script → what it shows; keep each design exactly unless the data force a change):

| Figure | Script(s) | Content |
|---|---|---|
| compute | `compute/gpu_use.py` (+ `gpu_use_caption.md`) | A GPU lanes over time (busy / avoidable idle black / blocked white / paused grey), brackets for notable single-GPU jobs; B GPU-h by state; C jobs and GPU-h by outcome (used / exploration tint / wasted black); D model cost + tokens; E cost vs active hours with $/h lines |
| consensus | `structures/render.py` + `structures/assemble.py` | A map (arm colour), B map over model, C top view (white receptor, light-grey peptide, clip −8 Å in front of peptide, gentle depth cue), D peptide close-up (MATLAB heteroatom colours on sticks only), E four FSC plots CryoSPARC-style (masked solid, corrected dotted, Nyquist marked, Nyquist shell dropped, axes from origin) |
| local, locres_consensus, locres_local | same scripts | locres: A side, B top, C "pocket" (30 % transparent, no depth cue, clip caps off), D close-up, colour bar; dashed removable region boxes on locres_consensus A. **Colour: reversed magma (best = brightest) on the range shared by both experiments** (§3 item 4); colour bar to match |
| particles | `particles/bfactor.py`, `particles/orientations.py`, `particles/views_render.py`, `particles/views_project.py` | resolution vs particles (axes in Å and millions, Nyquist line); Mollweide view maps + view-angle profile + representative surfaces and matched 2D projections |
| peptide | `peptide/peptide_q.py` (main = refined models; `fixed` arg = supplementary) | per-residue Q (expected-Q band), per-residue CC, per-atom Q violins |
| claims | `claims/render_claims.py`, `claims/claims.py`, `claims/scorecard.py` | only if EXPT_2 arms made claims; one message per row, plot titles state the takeaway |
| overall | `overall/overall.py` | best-so-far refined peptide Q vs active hours / GPU-h / model $, cost of reaching published-level quality, best Q |

Style requirements (PI decisions; see memory notes and the skill):
- Davis-lab skill style: 90 or 180 mm wide, ≤ 200 mm tall; 10 pt bold panel letters, 8 pt lower-case axis titles, 6 pt
  ticks; 0.5 pt lines; **x and y axes meet at the origin** (`sfi.despine` default offset 0); short plain labels; legends
  / job IDs in captions not on the figure.
- Local resolution: reversed magma on the shared range (PI 2026-12-03), in every local-resolution panel, colour bar and
  comparison figure.
- Arm colours (shared, `figs/lib/sfi.py`): arm1 `#4EB8BF`, arm2 `#D67F29`, arm3 `#9966AA`, published `#808080`;
  white-twin tints in `ARM_WHITE`. Peptide `#C4C4C4` in white-model panels; receptor white `#FFFFFF`.
- ChimeraX: the skill's shadow-free lighting issued last; black silhouettes; 1200 dpi at placed size; transparent; a
  `_white` twin for every page; `.cxs` + `.cxc` per structure panel; no text in renders.
- Every page and its `_white` twin must pass `figs/lib/check_figure.py <pdf> --allow-font LiberationSans` (no Myriad Pro
  on this workstation; SVGs carry font-family Myriad Pro). Look at every preview (and crops) before reporting.
- Known pitfalls (all hit in EXPT_1; solutions are in the scripts): offscreen `camera ortho` needs
  `opengl_context.stereo = False`; frame cameras with `fit()` (camera-local bbox), not `view`/`zoom`; `wait 1` before
  orienting so cartoon geometry exists; heteroatom colouring must use `target a` (else ribbons recolour); `surface cap
  false` with clip planes; soft zones saved to disk and reopened; matplotlib `despine` resets tick-label styling — style
  after it; Liberation Sans lacks U+207B (avoid superscript minus); `mtriage` writes fixed filenames (run in separate dirs).

---

## 5. Part 3 — EXPT_1 vs EXPT_2 comparison

The scientific question: **what is the guidance library worth, per agent organisation?** (EXPT_1 = with library,
EXPT_2 = without; arms otherwise identical.) n = 1 replicate per cell — present paired differences and effect sizes,
no p-values, and say n = 1 plainly.

Build `EXPT_2/eval_rep1/compare/` with:
1. **`compare.md`** — one table per theme, EXPT_1 vs EXPT_2 per arm, with differences: map quality (Section A
   resolution, local resolution, refined-model peptide Q consensus/local, CC_mask, MolProbity), particles (counts, B-factor,
   orientation SCF), claims (made? verdict), compute (GPU-h, avoidable idle, active vs paused hours — net-of-freeze),
   route (jobs, productive fraction, wasted GPU-h, directness), milestones (time / GPU-h / cost to published-level peptide,
   both model versions), process (tokens, API-equivalent cost, delegation, broker denials), and a short plain-language
   summary of what changed without the library.
2. **`scores_compare.tsv`** — both experiments' `scores_long` rows with an `experiment` column (EXPT_1 / EXPT_2).
3. **Comparison figures** (same style; arm keeps its colour, **experiment is encoded by fill/line style**: EXPT_1 solid /
   filled, EXPT_2 dashed / open or a light tint — state it in the key):
   - **overall_compare**: the overall-performance figure with both experiments (best-so-far peptide Q vs active hours,
     GPU-h and model $; cost of reaching published-level quality; best Q), arms × experiments.
   - **quality_compare**: per arm paired dots (EXPT_1 → EXPT_2) for resolution, peptide Q (refined; consensus and local),
     CC; the published value as a reference line.
   - **compute_compare**: GPU-h by state and jobs by outcome side by side per arm; model cost and $/active hour.
   - **route_compare** (optional): progress curves (best resolution and best peptide Q vs GPU-h) for both experiments.
   - Claims: a combined scorecard if either experiment's arms made claims.
4. Captions for each comparison figure (short, in the PI's voice, defining terms in one sentence; see
   `EXPT_1/harness/eval_rep1/figs/compute/gpu_use_caption.md` for the tone).

---

## 6. Working with the PI

Decisions already made by the PI (2026-12-03): (1) local resolution in reversed magma on one range shared by both
experiments; (2) the evaluator-only CryoSPARC jobs for Sections 5 and 6 are pre-approved (rules in §0).


- Report progress in short messages; ask only for genuine decisions (PRISM changes other than the pre-approved evaluator
  jobs, deletions, pre-registration choices, anything that changes what is measured). Offer a recommendation with each question.
- When you finish, report: what was done, where everything is, what differs from EXPT_1's method and why, what is
  approximate or post hoc, and the open items (e.g. the Section 8 human-check sample).
- Keep `EXPT_2/eval_rep1/NOTES.md` as the running log (dates in UTC, file paths, sha256 prefixes of any criteria file).
