# Getting good results

Two setup choices decide most of how well this works (§1, §2). Three
behaviours you should expect and plan for (§3, §4). Two results it will
overstate (§5, §6).

---

## 1. Name the specialists' areas

The cheapest lever there is. If `ORG.md` hands the lead a roster whose areas
are already named, it uses the team: on a GPCR dataset, 18 delegations across
13 specialists. Hand it the same number of slots with the areas blank and
"you decide how to divide the work", and it invents three or four broad areas,
delegates six times, and does the rest itself.

`templates/roster_named.md` has 16 areas covering a single-particle project.
Edit them to your sample — delete the ones you will not use rather than leaving
them on the roster, and add the ones your project needs (helical symmetry,
tomography sub-volumes, a tricky lipid, whatever it is).

## 2. Put your lab's knowledge in the run directory

This is the difference between a competent run and a mediocre one, and it is
worth more than any other hour you spend on setup.

The agent arrives knowing cryo-EM in general and nothing about your sample,
your instrument's quirks, or how your group decides anything. In side-by-side
runs on the same dataset, taking the written-down domain knowledge out of the
run directory cost **0.4–0.7 Å** of resolution, **halved** the final particle
count, and left the particles that *were* kept **1.6–3.5× worse per particle**
by Rosenthal–Henderson B-factor. That last number is the one to notice: the
agents without guidance did not merely collect less data, they kept worse data.
Halving a stack costs ~0.1–0.2 Å at these B-factors; the losses were far
larger than that.

So write it down. A page per area is plenty:

- your SOP for this sample class, and where it differs from the textbook
- the box size, picking diameter and extraction binning you already know work
- how you decide a 2D class is junk, in words, with the thing you actually look at
- the refinement settings your group uses and why
- the contaminant, the preferred orientation, the bad grid square pattern —
  anything you would tell a new student in their first week
- what "good enough" looks like for *this* project

`library/` is the machinery for this. It ships ~44 starter units covering what
the tools do, general principles, known pitfalls and what to look at — the
parts that transfer — and `library/README.md` §3 says how to add yours in the
same shape. `library/build.py` renders them per-area and per-tool; copy the
per-area docs into `<run>/guidance/`, inline each area's section into that
specialist's agent file, and point at it from `CLAUDE.md` (there is a
`{GUIDANCE_POINTER}` slot for exactly this). See
`examples/example_task-specialist-with-guidance.md` for the shape.

Separately, run `library/dump_job_register.py` against your CryoSPARC. That
file tells the agent which job types actually exist on your instance, with
their real parameter names — the one thing in the library that must be
generated rather than written, because a stale copy sends it to queue a job
with a parameter that was renamed two versions ago.

Say explicitly that it is advice, not instruction:

> Our group's notes on processing this sample class are in `guidance/`. They
> are advice from people who have done this before; where they conflict with
> what you can see in the data, follow the data and say so in your notebook.

## 3. Expect it to under-delegate, and to stop early

Two behaviours show up in every run:

- **It will do work itself** if `ORG.md` lets it. Keep this sentence, in the
  imperative: *"Leave creating and running CryoSPARC jobs and other processing
  to the specialists; you can look at results and diagnostics yourself to make
  decisions."*
- **It will stop early**, handing in a classification or a clean-up job as if
  it were a final map. That is why the brief defines "finished" in terms of
  artifacts — a map, half maps, masks, an FSC curve whose mask covers the
  region you care about — and why the supervisor checks before accepting
  `DONE`. Expect some runs to need one to three continuations before the
  hand-in is complete. Each continuation should say *what is missing*, not just
  "keep going".

## 4. The operational traps

- **Background task reaping.** In `-p` mode Claude Code kills background
  subagents and shells about 10 minutes after the lead's last turn, and exits.
  With multi-hour `wait` commands in the background, that ends the run. Set
  `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`. This one has cost a whole run.
- **Token burn on polling.** Unless TOOLS tells it how to wait properly, the
  lead will check a running job every couple of minutes for six hours. The
  wording that fixes it is in `03_ENVIRONMENT.md` §5.
- **Interactive job types.** Select 2D Classes, Inspect Picks and Curate
  Exposures normally need the web UI, and a run stalls at the first one
  forever without a documented non-GUI route. Give three routes in TOOLS, by
  job type: parameters, the job's interactive actions, or its own selection
  saved as an External job.
- **No display.** Every GUI mode of every program is unavailable. Say so
  explicitly, per program, or specialists will spend hours finding out one at
  a time.
- **Tools that log in to CryoSPARC themselves** (cryoFILTER's External Job
  mode, cryosparc-tools scripts on a compute node) fail if that machine has no
  network or no credentials. Say so, and say what to do instead: run them on
  files, bring results back as an External job.
- **A notebook written at the end is not a notebook.** The brief says "update
  it as you go, not at the end" because it is the only thing that survives
  compaction and the only thing `CONTINUE.txt` can point at.

## 5. Don't believe a classification without a reproducibility test

An agent that has done 3D classification will narrate a biological story about
its classes — a conformational change, a partial-occupancy state, a gating
motion. The story is generated from the same data that produced the classes
and is not independent evidence for them.

In practice this is where these runs are least trustworthy. Re-running an
agent's own classification on random halves of its own particles has given
median ρ/ARI agreement around +0.01 to +0.09 against a 0.10 artifact
threshold — i.e. the classifications did not reproduce on the agent's own data
at all, while the write-up described them as states.

**If you plan to act on a heterogeneity result, budget for the half-split test
and treat it as the deciding measurement.** It is cheap next to the processing
that produced the claim.

## 6. Watch for Nyquist flooring in local-resolution maps

Windowed-FSC local resolution assigns Nyquist (2 × pixel size) to any window
whose FSC never crosses 0.143. That means "not measurable at this sampling",
not "this good" — but it plots at the good end of a fixed colour ramp, and it
enters a median like any other number.

This is not hypothetical: in real runs up to **80 %** of the model-sampled
points in a region have sat at the floor, which made a coarser-pixel map look
*sharper* than a finer-pixel one in exactly the panel the conclusion rested on.

So when the agent hands you a local-resolution figure or a median local
resolution, ask what fraction of the region is pinned at that map's own
Nyquist before reading anything into it. Above about 50 %, the reported median
*is* the floor.

## 7. Defaults worth keeping

- Named roster.
- Lab guidance written first, roster shaped to match it.
- Web access **on**. A lead that can read the CryoSPARC job documentation is
  better off than one that cannot. (`templates/settings.json` denies it;
  delete those two lines.)
- Generic subagent types denied, so work cannot be routed to an agent that has
  not read the brief.
- A new, empty CryoSPARC workspace, preprocessing read-only.
- A supervisor that outlives your terminal.
- Read `notebook.md` once a day rather than watching the stream.
