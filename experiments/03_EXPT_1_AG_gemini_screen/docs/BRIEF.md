# EXPT_1_AG — brief for the operating agent

**You are re-running the `EXPT_1` autonomous cryo-EM experiment with Antigravity CLI
(`agy` `1.5.25`) and Gemini 4 Neon (High) (`gemini-4-neon-high`) driving the three
autonomous cryo-EM agent arms.**

Read this file first, end to end. Then `instructions_to_start.md` (operational steps),
`MODEL_SWAP.md` (the `agy` harness port), `PROTOCOL.md` (run protocol), and
`EVALUATION.md` (scoring). `baseline/BASELINE.md` holds the `EXPT_1` baseline numbers
used during post-run evaluation. `CHECKLIST.md` tracks verification before and during
the run.

---

## 1. The question

`EXPT_1` measured how well three differently-structured agent teams (single agent,
orchestrator + task specialists, orchestrator + job experts) process a real cryo-EM
dataset end to end with no human in the loop, driven by Claude Code (`2.1.316`) +
`claude-opus-5-5`.

`EXPT_1_AG` asks: **how does Antigravity CLI (`agy` `1.5.25`) + Gemini 4 Neon (High)
(`gemini-4-neon-high`) perform on the exact same task, team structures, tools, and
guidance library?**

Because switching from Claude Code to Antigravity CLI changes both the model family and
the agent CLI scaffolding, this is a joint model + CLI comparison (explicitly documented
in `DEVIATIONS.md`), evaluated arm by arm on the same endpoints, with the same scripts,
against the same references.

Note what is *not* being asked: you, the operating agent, are not under test. Your job
is to run the experiment faithfully and score it honestly. The system under test is
`agy` + `gemini-4-neon-high` running inside the three sandboxes.

---

## 2. The science task the arms are given

- **Dataset:** EMPIAR-10853 — MRGPRX2 receptor bound to the peptide cortistatin-14,
  with mini-Gq, Gβγ and scFv16. 12,299 TIFF movies, 3.7 TB.
- **Starting point:** motion correction and CTF estimation are already done and handed
  to the arms (CryoSPARC project `P4`, workspace `W1`, jobs J1–J6). The arms begin at
  particle picking. 12,298 micrographs are available.
- **Deliverable:** a final map with both half maps, its refinement mask, FSC mask and
  FSC curve, plus the arm's own written account of its route and any scientific claims.
- **Reference for scoring (never shown to the arms):** EMD-24896 and PDB 7S8L.
- **Resources:** 2 × NVIDIA H200 per arm. **No cap on GPU-hours, tokens, or wall-clock.**
  Everything is counted, nothing is limited.

Each arm receives the **guidance library**: 122 atomic knowledge units about this
dataset, rendered four ways (manuscript, tutorial, by-topic, by-tool), plus a charter,
tool docs, and the Cao et al. 2021 paper. The library renders to **34,513 words**
(sha `1fc44f5cdc30`, byte-identical to `EXPT_1`). It is reference knowledge, not a
step-by-step recipe. The charter is byte-identical in every arm.

---

## 3. The three arms

Identical task, identical tools, identical guidance. **Only the team structure differs.**

| arm | structure | agent definitions |
|---|---|---|
| **arm1** | a single agent does everything | 0 subagents |
| **arm2** | an orchestrator that spawns **task specialists** (one per problem area, e.g. "clean the particle stack") | 16 |
| **arm3** | an orchestrator that spawns **job experts** (one per CryoSPARC job type, each permitted to create only that job type) | 30 |

The three run **in parallel**, one pod each. Replicates within an arm run sequentially,
each in a freshly created pod with its own sandbox UID.

Arm prompt templates live in `harness/templates/` (`notes/arm*.md`, `agents/*.md`,
`TOOLS.md`, `KICKOFF.txt`, `CONTINUE.txt`). **Do not edit their prompt text.** They are
the fixed variable of the experiment.

---

## 4. What is fixed and what changes

### Fixed — byte-identical to `EXPT_1`

The dataset, pre-processing jobs (`P4-W1`, J1–J6), guidance library (`1fc44f5cdc30`),
arm prompt text (`harness/templates/`), CryoSPARC broker and `arm3` static scope map
(`emgw/scope.py`), pod spec and software stack, resource policy, hand-in verification
(`emgw/handin.py`), evaluation scripts (`eval/scripts/`), and reference structures.

### Changed — documented in `DEVIATIONS.md`

1. **Model and agent CLI:** Antigravity CLI (`agy` `1.5.25`) pinned to
   `gemini-4-neon-high` (**Gemini 4 Neon (High)**), replacing Claude Code (`2.1.316`) +
   `claude-opus-5-5`.
2. **CLI/sandbox adapters** (`MODEL_SWAP.md`):
   - `harness/local/sandbox-run`: invokes `agy` inside `bwrap --unshare-all` with
     filtered `xdg-dbus-proxy` (`--talk=org.freedesktop.secrets`) for OAuth.
   - `harness/render_runs.py`: writes `GEMINI.md` (21.9 KB < 24 KB rule limit, inherited
     by all agents), `LIBRARY.md` (39–44 KB, injected top-level-only via `SessionStart`),
     `.agents/agents/*.md` (same prompt bodies, with Antigravity YAML frontmatter
     declaring `subagent: true`, `mainAgent: false`, `model: inherit`, and `tools`), and
     `.agents/hooks.json`.
   - `harness/local/bin/emgw-hook`: Antigravity `SessionStart` + `PreToolUse` hook
     handling top-level `LIBRARY.md` injection, tool deny-list enforcement (including
     `search_web`, browser tools, built-in generic subagents, and all subagents in
     `arm1`), and `run_command` subagent tagging (`EMGW_AGENT`) resolved from the root
     conversation's `transcript_full.jsonl`.
   - `harness/gateway/emgw/egress.py`: allow-lists only Google/Antigravity API hosts
     (`daily-cloudcode-pa.googleapis.com:443`, `aicode.googleapis.com:443`,
     `www.googleapis.com:443`, `oauth2.googleapis.com:443`).
   - `harness/gateway/emgw/{accounting,launcher}.py`, `harness/audit.py`,
     `harness/analyze_runs.py`, `harness/status.sh`: parse `agy` `stream-json` and
     sandbox `brain/*/transcript_full.jsonl` for per-agent token accounting, session
     resumption, and `agy usage` quota pausing.
3. **Infrastructure isolation** (lanes `ag_arm{1,2,3}`, pods `cryosparc-worker-agarm{1,2,3}-0`,
   workspaces `ag_arm*_rep*`, sandbox UIDs `32NM`, `work_root` under `EXPT_1_AG/runs`,
   systemd units `agentic-em-ag-{gateway,launcher}`).

### If you change anything else

Record it in `DEVIATIONS.md`, with the reason and date, **before** the run.

---

## 5. Rules you must not break

1. **The arms must learn nothing from you.** No hints, no corrections, no nudges, no
   answering questions they ask into the void. If an arm is stuck, it is stuck — that
   is data. You observe; you do not coach.
2. **Every change applies identically to all arms.** No exceptions.
3. **Never launch a real run yourself.** Prepare it, verify it, then hand the PI the
   command. They type `LAUNCH`.
4. **Ask the PI before changing anything on PRISM or CryoSPARC.** Read-only checks are
   fine and encouraged.
5. **Write only inside `agentic_EM/`.** Temp files in `EXPT_1_AG/tmp/`. Never `/tmp`,
   never system directories.
6. **Delete only what you created, only inside `agentic_EM/`, one item per command,**
   and ask the PI before deleting anything on PRISM.
7. **No secrets in the repo, ever.** Never print `~/.agentic_em_private/*` or OAuth
   credentials. Always use `ps -eo pid,etime,comm`, never `ps -ef` or `ps aux`.
8. **Do not modify `EXPT_1/` or `EXPT_2/`.** They are finished evidence. Read freely,
   write nothing.

---

## 6. Statistical framing

`EXPT_1` evaluated **one replicate per arm** (`n = 1` per cell). Running `EXPT_1_AG`
with `--reps 1` first produces a **screen** (`n = 1` per arm, or `n = 3` vs `n = 3`
pooled across arms).

- Report `--reps 1` explicitly as a **screen** in the first sentence of `COMPARISON.md`.
- State **n** explicitly on every table, figure, and comparative claim.
- To establish an arm-level model difference with statistical weight, extend to
  `--reps 3` (`n = 3` per arm) and compare distributions.

---

## 7. Key operational traps to avoid

1. **Restart `agentic-em-ag-gateway` after any edit under `harness/gateway/`**, then
   verify the behaviour live in `harness/logs/gateway/<run>/gateway.jsonl`.
2. **Nominal resolution lies.** Tight masks inflate `mtriage` resolution while degrading
   peptide quality. Rank on Q-score, check the mask, and apply the dip rule.
3. **Compute and report both Q tiers** (fixed deposited 7S8L and each map's own
   Phenix-refined model) — they can disagree on which arm leads.
4. **Score both DELIVERED and PRODUCED maps.** Arms sometimes produce a better map than
   the one they choose to hand in.
5. **CryoSPARC job UIDs are project-wide.** Put evaluator jobs in their own workspace
   and never on an arm lane.
6. **Pre-register claim-test criteria** before computing claim numbers, and record the
   criteria file's SHA-256 hash.
7. **Ignore the launcher's 60-second GPU sampler** if it reports 0 inside container pods;
   use the CryoSPARC job table and gateway call log to check activity.

---

## 8. What you hand back

1. `eval/out/` — the full scored output, same script set and file names as `EXPT_1`.
2. `COMPARISON.md` — `EXPT_1_AG` against `baseline/BASELINE.md`, arm by arm, on:
   peptide Q (both tiers, consensus and local), active hours, GPU-hours, token/cost
   accounting, particle funnel, route quality, and process metrics.
3. `DEVIATIONS.md` — complete log of every difference from `EXPT_1`, with reasons.
4. A short, honest verdict stating **n**, effect sizes, and uncertainty.
