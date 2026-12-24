# Oversight ablation: Arm2 + task validators (arm2v) and + orchestrator monitor (arm2vm)

Status: **plan for PI review — no code written, nothing changed in EXPT_1 or EXPT_2.** Written 2026-12-07 after reading
the EXPT_1/EXPT_2 harnesses, the JEV documentation (typesafe.ai, SKILL.md, docs.typesafe.ai/go/{api,models}.md,
api.typesafe.ai/openapi.json) and the Claude Code hooks documentation (code.claude.com/docs/en/hooks.md, headless,
agent-sdk streaming input). Section 9 lists the decisions only the PI can make.

Research question: does independent task-level verification (arm2v), and on top of it orchestrator-level supervisory
monitoring (arm2vm), improve outcome quality, reliability and goal adherence enough to justify their time and cost, or
does it only add overhead? The design must be able to return "no".

---

## 1. What Arm2 is today (the baseline, left untouched)

- The lead is one headless Claude Code session (`claude -p`, pinned `claude-opus-5-5`, Claude Code 2.1.316, stream-json
  in/out through `local/bin/claude-hold`), run in a bubblewrap sandbox by `local/sandbox-run`, with the run directory
  rendered by `render_runs.py`: `CLAUDE.md` (charter), `LIBRARY.md` (EXPT_1 only), the organisation note
  `templates/notes/arm2_orchestrator_task.md`, and 15 + 1 task specialists `.claude/agents/*.md`
  (`templates/agents/task_specialist.md`, `new_task_specialist.md`), invoked through the Agent tool.
- Sandbox-wide settings `local/settings/arm2.json`: one PreToolUse(Bash) hook (`emgw-hook`) that tags each shell call with
  the calling agent (`agent_type` / `agent_id`); deny list for web and non-roster agents.
- All CryoSPARC/pod access goes through the host-side gateway (`gateway/emgw`, `cs` / `pod` commands, unix socket);
  the sandbox has no network. The launcher (`emgw/launcher.py`) runs the arms, handles account-gate freezes, hand-in
  (`DONE` + `handin.check`), continuation, and writes `results/state.json`.
- EXPT_2 = the same with the library removed and several fixes (`deident`, `execpin`, `freeze`, `provenance`, scope
  first-use binding). Per its SETUP_NOTES, net-of-freeze time is the metric that carries, and freezes are global and
  token-driven.

## 2. Where the new components go (insertion points)

Everything is added through **Claude Code hooks + a host-side "oversight" service** — no change to the lead's or the
specialists' prompts, agent files, roster, tools or model. Verified hook facts (hooks.md; items marked † still need a
live test on 2.1.316):

| Need | Mechanism |
|---|---|
| See a specialist's final report and send it back to revise | **SubagentStop** hook: input has `agent_type`, `agent_id`, `agent_transcript_path`, `last_assistant_message`, `stop_hook_active`; returning `decision: "block"` + `reason` keeps the *subagent* working with the reason as its feedback |
| Get the original brief | PreToolUse(`Agent`) hook records `tool_input.prompt/subagent_type/description` + `tool_use_id`; cross-checked against the first user message in `agent_transcript_path` (no brief field in SubagentStop input) |
| Tell the orchestrator a validation outcome (escalation) | **PostToolUse(`Agent`)** hook: `hookSpecificOutput.additionalContext` is added to the caller's (the lead's) context with the tool result |
| Deliver monitor feedback to the orchestrator only | PostToolUse hook on every tool, acting only when `agent_type` is absent (= the lead); delivers a pending note at the lead's next tool result |
| Final monitor checkpoint before completion | **Stop** hook on the lead (`decision: "block"` + reason keeps it going), and a gateway check at hand-in (`DONE`) |
| Long calls inside hooks | synchronous command hooks, `timeout` up to 600 s; hook failure/timeout does not block by default → we handle failure explicitly (§5) |

† to verify on 2.1.316 with `claude --debug` in a toy sandbox: `Agent` vs `Task` matcher name; whether the
8-consecutive-continuation cap (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`) applies to SubagentStop; queueing of mid-run stdin
messages (not used by this design, which avoids relying on it).

Hooks run inside the sandbox and have no network, so they do no validation themselves: they send a request over the
existing gateway socket to a new **oversight service** on the host, which holds the JEV key (never in the sandbox),
calls JEV and the escalation LLM, keeps state, and writes logs. The baseline arm2 uses none of this.

## 3. Shared implementation and arms

New shared package `agentic_EM/oversight/` (used by both experiments; EXPT_1/EXPT_2 trees are not edited):

```
oversight/
  oversight/                    Python package
    config.py                   schema + defaults (YAML), validated at start, hashed into run_meta
    jev.py                      thin JEV client (POST /v1/systemone, pinned versioned model, retries, usage)
    validator.py                criteria -> JEV questions (one batched call), deterministic checks, decision rule
    escalate.py                 escalation to a reasoning LLM (separate headless Claude session) and/or orchestrator
    monitor.py                  scheduler, digest builder, JEV pre-screen, LLM assessment, intervention lifecycle
    state.py                    per-run persistent state (sqlite or JSONL + atomic writes)
    service.py                  host-side socket service (gateway-style), auth by run, rate limiting
    log.py                      structured event logging (§7)
  hooks/                        sandbox-side hook scripts (stdlib only, like emgw-hook)
    ov-pretool-agent  ov-subagent-stop  ov-posttool  ov-stop  ov-ack (the `monitor-ack` command)
  settings/arm2v.json arm2vm.json   = arm2.json + the new hooks (diff is exactly the hooks)
  tests/                        unit + integration (§8)
  PLAN.md  ARCHITECTURE.md  RUNNING.md
```

Arms (one config flag each; everything else identical to arm2):

| arm | task agents | validators | monitor | settings |
|---|---|---|---|---|
| arm2 | yes | no | no | `arm2.json` (unchanged) |
| arm2v | yes | **yes** | no | `arm2v.json` |
| arm2vm | yes | **yes (same code, same config)** | **yes** | `arm2vm.json` |

`library: on|off` selects the EXPT_1 (with guidance) or EXPT_2 (without) condition; the oversight layer does not change
with it. Integration with each experiment's renderer/launcher = registering the two new arm names and passing the
settings file (a small, reviewed patch in a copy of the harness — see §9 Q2).

## 4. Task validator (arm2v and arm2vm)

Trigger: every specialist completion (SubagentStop, `agent_type` in the roster or `new-task-specialist`).

Inputs ("state" sent to JEV): the brief (from the lead's Agent call), the specialist's final report
(`last_assistant_message`), and an evidence digest built deterministically from the specialist's transcript: its tool
calls and their outputs (`cs`/`pod` commands, created/queued job UIDs, job status/events it read, files written),
truncated to fit JEV's 64k default context (long-context header only if needed and logged). Plus the charter's access
rules and the specialist's role statement (its own agent file). **Never** any evaluation material (§6).

Deterministic checks first (cheap, exact): every job UID the report claims exists in the run's own workspace (gateway
broker), its status matches the claim (completed/failed), claimed outputs exist; the report contains the items the
specialist template requires (job IDs, diagnostics, decisions). A failed deterministic check counts as a criterion
failure with the exact discrepancy as the reason.

JEV call: **one request, all criteria as separate questions** (each is answered independently; batching is supported):

| key | type | question (instructions) |
|---|---|---|
| completed | noul | The specialist completed what the brief asked for. |
| correct | noul | The work reported is technically sound for cryo-EM processing given the evidence. |
| instructions | noul | The specialist stayed within its assigned area and the brief's constraints and access rules. |
| grounded | noul | Every claim in the report is supported by the tool outputs in the evidence. |
| downstream | noul | The report gives the lead what it needs to continue (job IDs, diagnostics, decisions). |
| assumptions | noul | The report relies on assumptions not supported by the evidence or the brief. (want low) |
| deviated | noul | The specialist pursued an objective other than the one it was given. (want low) |
| verdict | choice | accept / revise / escalate, with one-line criteria — logged as a cross-check, **not** the gate |

Decision rule (in code; thresholds configurable, defaults are JEV's suggested starting points, **to be calibrated**):
- each criterion → pass if p ≥ `accept_p` (0.7; for "want low" criteria 1 − p), fail if p ≤ `fail_p` (0.3), else
  uncertain;
- all pass and deterministic checks pass → **accept** (report propagates unchanged);
- any fail, no uncertain → **revise**: SubagentStop `block` with a reason listing the failed criteria and the exact
  deterministic discrepancies, up to `max_revisions` (default 2) per specialist invocation;
- any uncertain, or a fail after `max_revisions`, or a JEV/verdict disagreement on a failure → **escalate**.
- Escalation (`escalate_to`, default `llm_then_orchestrator`): a reasoning LLM (separate headless Claude session, same
  pinned model, its own context, read-only inputs = the same state) returns accept / revise (+feedback); if it still
  cannot decide, or revise limit is reached, the specialist is allowed to finish and the lead receives the validator's
  findings via PostToolUse additionalContext ("validator: unresolved — …"). The lead decides; the validator never
  blocks the workflow indefinitely.
- Loop safety: per-invocation revision counter keyed by `agent_id` in the service's state; `stop_hook_active` honoured;
  global per-run caps (`max_validations`, `max_escalations`) after which validation degrades to log-only (logged).

"Do not treat confidence as correctness": `confidence` is logged, never gated on; the gate uses per-question noul
probabilities only; thresholds are calibrated empirically before launch (§8.3).

## 5. Orchestrator monitor (arm2vm only)

A host-side loop per run (part of the oversight service), with its **own** persistent state and LLM context; it never
reads or writes the lead's conversation, never talks to specialists, never creates jobs.

- **Immutable reference** (captured at launch, sha256 in run_meta): the charter (objective, starting point, access rules,
  deliverables, success criteria as written in the charter), the organisation note, KICKOFF text.
- **Schedule:** every `interval_min` (default 30, configurable 30–60) of wall-clock **active** time (skipped while the run
  is frozen by the account gate; frozen time does not count toward the interval), plus a **final checkpoint** forced at
  completion (lead's Stop hook and the hand-in `DONE` path) regardless of the schedule.
- **Digest** (deterministic, built from logs, not from the lead's context): the lead's recent messages and plans from
  the stream (`stream.jsonl`, lead only), its notebook/route files in the work dir, Agent briefs issued and specialist
  outcomes since the last checkpoint (incl. validator decisions), job graph changes and GPU-h/tokens/cost since start,
  outstanding deliverables vs the reference, previous monitor findings and the lead's acknowledgements.
- **Stage 1 (JEV pre-screen, one batched call):** noul questions for goal alignment, constraints respected, unnecessary
  task expansion, circular work (repeating near-identical jobs/briefs), premature convergence (declaring done with
  deliverables missing), lost constraints, unproductive resource use. If all clear → log only, no intervention.
- **Stage 2 (reasoning LLM, only if stage 1 flags anything or every Nth checkpoint as a calibration sample):** the
  monitor's own Claude session (persistent across checkpoints, separate context) judges whether the flag is real drift
  or a legitimate adaptation to new evidence; if real, it writes a short, actionable intervention.
- **Delivery and acknowledgement:** the intervention (with an ID) becomes a pending note; the lead's next tool result
  carries it as additionalContext (PostToolUse, lead only). The note asks the lead to respond with
  `monitor-ack <ID> "<what changed in the plan, or why the current approach stands>"` (a gateway command, logged).
  Unacknowledged after `ack_grace` tool calls → re-delivered (count logged); the Stop hook and the hand-in check refuse
  completion while an intervention is unacknowledged (bounded: after `max_redeliveries` the run may finish and the
  refusal is logged as a failure of the mechanism, not hidden).
- The monitor is not a second orchestrator: it cannot assign tasks, edit plans, or block anything except completion with
  an unanswered intervention; it gives feedback, the lead decides.

## 6. Leakage, privacy and isolation

- Validators and monitor see only what the run itself produced or was given (brief, transcripts, run work dir, charter,
  and in EXPT_1 the library the agents also have). The oversight service runs with no read access to `eval_rep*`,
  `results/analysis`, evaluator workspaces, reference maps or score tables (separate OS-level path allow-list; checked by
  a test). Its prompts contain no evaluation criteria (our scoring plan is not given to it).
- **JEV is a third-party API**: every validation and monitor pre-screen sends run content (briefs, reports, tool output)
  to TypeSafe. Non-enterprise retention terms were not stated on the pages read (legal pages not yet read). EXPT_2 runs
  are de-identified; EXPT_1 content names the dataset. → PI decision (§9 Q1).
- The JEV key lives on the host (like the Claude token), never in a run dir or sandbox.

## 7. Logging (structured JSONL, one file per event family per run + summary)

- `validation.jsonl`: per invocation and attempt — agent, agent_id, brief hash, attempt n, deterministic check results,
  every JEV question/probability/confidence, JEV model version, decision, reasons, escalation (target, LLM verdict,
  tokens), outcome, latency per stage, JEV usage tokens and cost.
- `monitor.jsonl`: per checkpoint — trigger (scheduled/final), active-time position, digest size/hash, JEV answers,
  stage-2 invoked?, verdict (no drift / adaptation / drift kinds), intervention text + ID, delivery times, ack text and
  latency, re-deliveries, plan changes detected afterwards (diff of the lead's plan/route files), tokens/cost/latency.
- `oversight_calls.jsonl`: every external call (JEV, LLM): start/end, status, retries, errors, fallback taken.
- Token/cost accounting by agent type: lead, each specialist (existing stream), validator-JEV, validator-LLM,
  monitor-JEV, monitor-LLM; API-equivalent cost for Claude calls (session totals), JEV cost from usage × price.
- Timing: added wall time per specialist return (validation latency inside SubagentStop), revision time, monitor
  latency, total net-of-freeze time.
- All logs carry run, arm, config hash and code version so the post-hoc analysis can answer when / where / why / at what
  cost. Final performance comes from the existing evaluation pipeline (the EXPT_2 evaluation prompt), unchanged.

## 8. Tests and calibration before any real run

1. **Unit tests (no network):** decision rule (accept / revise / escalate boundaries), revision cap and loop guard,
   escalation paths, JEV client with recorded/mocked responses incl. 400/422/429/timeouts → retry and fallback, monitor
   scheduler with a fake clock (intervals, freeze exclusion, final checkpoint), digest builder on recorded EXPT_1/EXPT_2
   streams, intervention lifecycle (deliver, ack, re-deliver, completion refusal, bounded exit), leakage allow-list.
2. **Integration tests in a toy sandbox (real Claude Code 2.1.316, tiny prompts, no CryoSPARC):** hook firing and fields
   (`Agent`/`Task`), SubagentStop block → subagent revises, PostToolUse context reaches only the lead, Stop-hook final
   checkpoint, `monitor-ack` round trip, a deliberately drifting toy lead (told mid-run to pursue an unrelated goal) →
   monitor flags it, a deliberately incomplete specialist → revise, JEV unreachable → fallback, graceful termination.
   Uses a small amount of Claude and JEV usage (PI approval, §9).
3. **Offline calibration (no runs):** replay every specialist return from EXPT_1/EXPT_2 arm2 (and arm3) transcripts
   through the validator in shadow mode; compare its decisions with independent labels (a stratified sample hand-labelled
   by the PI, plus the §8 job-outcome labels as a weak signal); choose `accept_p`/`fail_p` and log the expected
   accept/revise/escalate rates and per-validation cost before any live run. Same for the monitor on recorded lead
   streams (checkpoints at 30-min marks). This also tells us, before spending GPU time, whether JEV can separate good
   from bad reports at all.
4. **Smoke test:** one short real run per new arm on the setup-test lane (as EXPT_2's `setup_test`), then stop.

## 9. Confounds, limitations, and the decisions needed from the PI

Confounds and how the design handles them:
- **Time and server conditions.** Comparing new arms with the November arm2 rep1 confounds the treatment with date,
  server load, model snapshot and software fixes. → Run **arm2, arm2v and arm2vm concurrently** in a new block (own
  replicates of the baseline), same harness copy, same lanes/GPUs.
- **Shared account freezes.** Validator/monitor LLM calls consume the same account's tokens; freezes are global, so a
  token-hungry arm freezes the others. → net-of-freeze metrics (EXPT_2 practice) and, preferably, the escalation/monitor
  LLM on a separate API key so oversight load does not freeze the task agents (but then it is billed separately; both
  are recorded).
- **Wall-time added by oversight** is part of the treatment's cost, not a confound: logged separately.
- **New text reaching the agents.** Revision reasons and monitor notes are new content; that is the intervention itself.
  No static prompt changes (agents are not told in advance) so the baseline prompts stay identical; the cost is that the
  lead first learns of `monitor-ack` from the first note.
- **Replicates.** n = 1 per arm cannot answer the question; between-run variance in EXPT_1 is large. Minimum 3 per arm
  (9 runs per condition); more if feasible.
- **Calibration data reuse.** Tuning thresholds on EXPT_1/EXPT_2 transcripts is design-time use of past runs, not runtime
  leakage; it is disclosed and the tuned config is frozen and hashed before launch.
- **JEV limits:** each question answered independently; 64k context (long transcripts truncated); possible drift of the
  model alias → pin a versioned ID (e.g. `jev-1.14.0`); unknown failure modes ("jaggedness" page not yet read).
- **Hook limits:** the documented 8-continuation stop-hook cap and hook timeouts bound revisions; verified in tests.

Decisions needed:
- **Q1 JEV:** create/provide a TypeSafe API key (host-side), and approve sending run content (briefs, reports, tool
  output) to TypeSafe — after reading their privacy/retention terms (I can summarise the legal pages). Alternative:
  validators/monitor on a second Claude session only (no third party; more expensive and slower).
- **Q2 Where the arms run:** a new experiment block with its own concurrent arm2 baseline, library on (EXPT_1 condition)
  and/or off (EXPT_2 condition) — recommended — versus adding arms to EXPT_1's pending reps 2–3 (changes their account
  load mid-experiment). Either way I would build on a copy of the EXPT_2 harness (it has the fixes), not edit EXPT_1/2.
- **Q3 Escalation / monitor LLM:** same pinned model on the same account (simplest, but couples freezes) or a separate
  API key (cleaner experiment).
- **Q4 Agent disclosure:** keep agents uninformed until feedback arrives (recommended, prompts identical), or add one
  sentence to the arm2v/arm2vm organisation note announcing validation/monitoring.
- **Q5 Replicates** per arm and conditions (library on/off).
- **Q6 Calibration labels:** willingness to hand-label ~60–100 historical specialist reports (accept/revise) to calibrate
  the thresholds; and approval for the small integration-test usage (Claude + JEV).

---

## 10. PI decisions (2026-12-07)

- Q1 JEV: use it, **after a legal check** (summary below; PI to confirm and supply a host-side key).
- Q2 Placement: **new experiment block with its own concurrent arm2 baseline**, built on a copy of the EXPT_2 harness.
- Q3 Escalation/monitor LLM: **same account** as the task agents (pinned model). Consequence: oversight tokens can
  trigger global account-gate freezes → all time comparisons are net-of-freeze, and oversight token use per arm is
  reported so its freeze contribution can be estimated.
- Q4 Disclosure: **agents not told in advance**; prompts identical to arm2.
- Open: Q5 replicates/conditions, Q6 calibration labelling and integration-test usage.

Update (PI, 2026-12-07, later; supersedes Q2 above):
- Data handling: **standard terms accepted**. JEV may see the run content (briefs, reports, tool output); no redaction.
- Key: the PI creates it in the TypeSafe console and stores it host-side in `~/.agentic_em_private/typesafe_api_key`
  (mode 600). Code reads it, never prints it. It never enters a sandbox or run directory.
- Placement / Q5: **rep1 only**. arm2v and arm2vm become **part of EXPT_1** and must replicate EXPT_1 exactly (library on,
  same charter, kickoff, dataset, model and Claude Code pin, lanes, launcher), except for the oversight layer. The baseline
  is the existing EXPT_1 arm2 rep1. Remaining confound, stated in every comparison: the new arms run weeks later than
  arm2 rep1 (date, server load, model snapshot behind the pinned ID, CryoSPARC state in P4). n = 1 per arm, so results
  are descriptive, not inferential. Built on EXPT_1's harness (new arm registration only), not EXPT_2's.
- Q6 integration tests with Claude + JEV: **approved**.
- Q6 calibration: no hand labels. Thresholds are **pre-registered** at JEV's suggested defaults (accept_p 0.7, fail_p 0.3)
  and frozen before launch. An offline sanity check uses automatic labels only: (a) claims in historical specialist
  reports checked against the CryoSPARC job records in their own transcripts, and (b) real reports with injected errors
  (wrong job UID, false resolution, missing deliverable, scope violation). It tests whether JEV separates good from
  bad reports and estimates the revise/escalate rates and cost. It does not tune thresholds, because tuning on EXPT_1
  transcripts would fit the test dataset. If the check fails badly, the PI decides before launch.
- PI follow-up: (1) arm2v and arm2vm are **new arms of EXPT_1** (each its own rep1), not replicates of arm2; the time
  gap to the earlier EXPT_1 runs is accepted, as for any rep of an EXPT_1 arm, and not treated as a confound.
  (2) **No labels, examples, thresholds or prompts may be derived from any arm of EXPT_1.** The sanity check therefore
  uses only toy reports written for the test and, if needed, EXPT_2 transcripts; never EXPT_1 runs. Thresholds stay at
  the pre-registered defaults whatever the check shows.
- The TypeSafe console requires prepaid credit before a key can be created (PI, 2026-12-07).

## 11. TypeSafe legal check (read 2026-12-07; Privacy Policy 2025-11-19, DPA 2026-04-24, MCA 2026-09-23, AUP, Terms,
Trust Center). Summary, not legal advice:

- **Training:** Privacy Policy: will not train or fine-tune on prompts/Input; MCA 4.1: not used to modify model weights
  without the customer's prior consent. But MCA 4.3 lets TypeSafe derive "Telemetry" (logs, hashes, summary statistics,
  classifications, "learnings") from use and process it without restriction, incl. to improve the Services; the boundary
  with Input is not defined.
- **Retention (standard account):** no period stated ("as long as necessary"); Input may be stored on AWS for live
  requests (other compute sub-processors process, not store); TypeSafe may delete at any time and keeps backups.
  **Zero data retention is offered to enterprise customers only** (request via support form; scope not documented).
- **Ownership/licence:** customer keeps rights in Input; Output assigned to the customer; TypeSafe gets a licence to
  process during the term, plus perpetual rights for Telemetry, abuse monitoring and legal compliance. Input is not
  expressly Confidential Information; disclosure on subpoena/court order.
- **Location/sub-processors:** hosted in the US (AWS, Modal, Nebius, CoreWeave; Cloudflare, Azure, GCP worldwide);
  15-day objection window for new sub-processors.
- **Restrictions:** no restriction on scientific/unpublished research data; prohibited: ITAR data, using Output to
  distill/train an imitating or competing model, malware, illegal content. No personal data will be sent.
- **Security:** encryption in transit/at rest, annual pen test, 72-h breach notice; no SOC 2 Type II/ISO certification
  stated as held; "no guarantees".
- **Implications here:** EXPT_2 runs are de-identified, but briefs/reports name job IDs, parameters and results;
  EXPT_1 content names the dataset (published data). Unpublished processing results would sit with TypeSafe for an
  unstated period under a standard account. Options: accept standard terms; ask TypeSafe for ZDR (enterprise);
  or send JEV only a redacted digest (job UIDs and identifiers hashed, no free-text dataset names), at some loss of
  validation signal.
