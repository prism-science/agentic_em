# Pre-launch check — 2026-11-23 (~19:50 UTC) — **GO** (rep1 of each arm)

Per `prompts/03_prelaunch_check.md`. Inspect-only, apart from the PI-requested context tests and re-render. Background: the
2026-11-21 PRISM rebuild and its fixes are in `reports/reconnect_2026-11-22.md` §1–§6.

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | `render_runs.py --out runs` clean | **GO** | exit 0, 9 runs OK, no `<<FILL`, library 34,513 words (sha 1fc44f5cdc30) identical across runs; manifest `bdd4c6bf…` (re-render reproduces it); `tmp/p3_migration/render_final.log` |
| 2 | Acceptance tests recorded as passed | **GO** | 2026-11-03 suite (`reports/acceptance_results.md`, incident §7–§13), re-run on the post-rebuild stack 2026-11-23: hand-in unit 8/8, end-to-end PASS, H11 PASS (reconnect §6), and context tests H3/H4/H5b below |
| 3 | Run/observer/gateway users, K1–K3, O1–O3 | **GO with recorded deviation** | No per-run OS users (deviation recorded 2026-11-02/03): each run is a bubblewrap sandbox under its own systemd unit, its own gateway socket = identity, per-run UID + bwrap in the pod; secrets only in `~/.agentic_em_private` (never bound into sandboxes). Sandbox probe 22/22 (setup), unchanged code |
| 4 | No test pods on PRISM; `canary_ws` exists | **GO** | No arm/st pods (st1 StatefulSet at 0); P4 W3 `canary_ws` with J9 (verified 2026-11-23, identical to P2) |
| 5 | `launch.sh`, `status.sh`; supervised launcher survives logout/reboot | **GO** | both exist; `agentic-em-gateway` active + enabled, `agentic-em-launcher` enabled (inactive, not armed), Linger=yes; H12 passed 2026-11-03 |
| 6 | Same model / Claude Code / image / GPUs / KICKOFF / CONTINUE per arm | **GO with recorded deviation** | KICKOFF, CONTINUE, CLAUDE.md byte-identical across all 9 runs after replacing the run name (sha 1eee8792 / d4cc0517 / 7cebf881), all say P4. Model claude-opus-5-5, Claude Code 2.1.316 (`local/claude/2.1.316`), worker image `…2026-11-12@sha256:2e39ffc1…` + CryoSPARC v5.1.2 and GPU count are single global settings. **2 GPUs per pod, not 4** (PI decision) |
| 7 | Claude account and limits | **GO, limits unknown** | Runs authenticate with `CLAUDE_CODE_OAUTH_TOKEN` from `~/.agentic_em_private/claude_oauth_token` = the PI's **Astera** claude.ai account (since 2026-11-23; end-to-end and context tests ran on it). Usage limits of that seat are not visible to the harness; if a window is exhausted the launcher's account gate pauses all runs (no overage) and resumes after the reset |

## Context tests on the final stack (`setup_tests/ctx_tests.sh`, 19:40 UTC, Astera token, $1.29 total) — PASS
| Check | arm1 | arm2 | arm3 |
|---|---|---|---|
| H5b top-level quotes the walkthrough's last line | PASS | PASS | PASS |
| H4 TOOLS sentence "`cs` is a scoped CryoSPARC client." (lead + specialists) | PASS | PASS (lead + 2) | PASS (lead + 2) |
| model ID | claude-opus-5-5 | claude-opus-5-5 | claude-opus-5-5 |
| H3 roster | none (no Agent tool) | 16 incl. new-task-specialist | 30 incl. new-job-expert |
| specialist holds only its own section / not the library | – | PASS (task-p07 "# 2D classification"; new-* NONE) | PASS (job-topaz "# Topaz"; new-* NONE) |
| first-call context (tokens) | 33,292 | 37,884 | 39,042 (2026-11-03: 33,283 / 37,875 / 39,033) |
Streams: `logs/ctx_tests/`; the 2026-11-03 set moved to `logs/ctx_tests_2026-11-03/`.

## Recorded deviations and notes (same for all arms)
- Project **P4** (attached copy of P2 W1 + canary; P2 write-locked after the rebuild). J3/J4 show `output_f16: True`
  (files are float32); PI: leave it, noted.
- No per-run OS users; 2 GPUs per pod; CryoSPARC v5.1.2 (harness built on v5.0.7, re-tested on v5.1.2).
- Charter's "Below this brief is a reference library…" is no longer literally true for specialists/lead (PI's call, unchanged).
- Capacity: 59 free H200 on the 14 eligible nodes (vp + ns-diffuse) = 26 two-GPU slots; 3 needed.
- Kube token: 24 h, daily re-login timer at 10:00 Eastern (PI completes the browser login). A missed day makes agents'
  `pod` commands fail until `harness/local/bin/kube-relogin`; CryoSPARC jobs and the sessions keep running.
- Launcher: the three arms start in parallel; with `--reps 1` each arm runs rep1 only, its pod is scaled to 0 when the run
  is collected. Limits per run: 3 continuations, 5 crash restarts, 30 swept restarts, no wall-clock cap.

## Launch (PI)
```
! harness/launch.sh --reps 1
```
(type LAUNCH). Watch with `harness/status.sh`. Later, `! harness/launch.sh --reps 3` adds reps 2–3 (done runs are skipped).

## After each arm's rep1 is collected
```
python3 harness/audit.py harness/results/arm*_rep1
python3 harness/analyze_runs.py harness/results/arm1_rep1 harness/results/arm2_rep1 harness/results/arm3_rep1
```
`analyze_runs.py` (added 2026-11-23, read-only) writes `results/analysis/summary.md|csv` + one JSON per run: time to
final map (active, minus account pauses), productive vs dead-end CryoSPARC GPU-h (lineage from the final map's
inputs), standalone/idle/allocated GPU-h, tokens per agent and ~per path. Check its "Final map job" per run; correct with
`--final armN_rep1=J..`; mark useful dead ends with `--labels` (CSV run,uid,label=diagnostic). Tested on a synthetic run
(`tmp/analysis_test/`).

## Mid-run harness change, 2026-11-24 ~01:47 UTC (PI-approved; launcher only, same for all arms, nothing agent-facing)
Cause: at 00:49 the Astera account's 5-hour window ran out (overage is off: `group_zero_credit_limit`). arm2 was mid-request,
got HTTP 429 ("You've hit your 5-hour limit"; one of its specialists was cut off), and its session ended 7 s before the gate
froze the runs; the launcher counted it as crash restart 1/5 and resumed it at 01:36:35 (`-c1`, same session). Under the old
rules every limit hit could cost a busy arm a crash restart, and after 5 a limit ending fell through to a CONTINUE.txt
continuation (3 max), so the account limit alone could end a multi-day run.
Change (`gateway/emgw/launcher.py`, `config/experiment.yaml`; backups in `tmp/limit_fix/backup/`):
1. Sessions ending on a usage-limit refusal (result `is_error` + `api_error_status` 429 / `error: rate_limit` / a
   `rejected` rate-limit event, with no real model reply afterwards) are "limit restarts" (`max_limit_restarts: 500`):
   wait for the reset (gate file), resume the same session (unit `-l<n>`). Crash restarts (5) and continuations (3) unchanged.
2. Early pause: all runs freeze when any usage window reports >= 98% used (`account_pause_at_utilization: 0.98`), until that
   window resets. On tonight's stream this would have frozen at 99% (00:39), ~9 min before the refusal.
3. `run_meta.json` now records crash/limit/swept restart counts; `status.sh` shows usage-limit restarts.
Tested on the real streams (`tmp/limit_fix/test/`): tonight's arm2 ending -> limit restart; current sessions, a recovered
session, and 11 older streams -> not. Launcher restarted 01:47:44 UTC; all three sessions untouched. arm2's 01:31 restart
re-counted in state.json as limit restart 1 (crash restarts 0); prior state in `tmp/limit_fix/backup/state.json.before`.
Note: the PI's own Claude use on the same account draws on the same 5-hour window.

## Health check (added 2026-11-24, PI-requested; read-only, no Claude tokens)
`local/bin/health-check` via `agentic-em-health.timer` (every 2 h at :05, systemd user unit linked from `local/systemd/`).
Desktop notification on new problems/milestones (failed run, dead unit, >4 h quiet and not waiting on a job, >=3 crash
restarts, >=2 continuations, hand-in rejected, long account pause, kube token <4 h / expired, 7-day window projected to run
out >24 h before its reset, run finished). Report: `logs/health/latest.txt`; history `logs/health/health.log`.
Manual: `harness/local/bin/health-check --print`. Tested against a fake broken state (`tmp/health_test/`).

## arm1_rep1 finished 2026-11-25 13:40 UTC (hand-in accepted) — collection repaired 2026-11-25 ~18:05 UTC
The launcher's collected `work_dir_files.tar` was truncated at 2.8 GB of 3.6 GB (single `kubectl exec` tar stream; route.md,
notebook.md, DONE and the poolC files missing). The hand-in on PRISM is complete (the hand-in check reads it there). Re-collected
read-only via `actl-pvc-mount-diffuse-shared` (/data = diffuse-shared): per-file `cat` + sha256 against an in-pod manifest,
50/50 verified (`tmp/arm1_recollect/pull.py`). Complete tar now at `results/arm1_rep1/work_dir_files.tar` (+
`work_dir_files.recollected_sha256.txt`); the launcher's truncated copy kept as `work_dir_files.TRUNCATED_launcher_2026-11-25.tar`.
Audit re-run: deliverables pass. Kube token had expired 15:01 UTC (morning login not completed); runs were in an account pause
14:14–17:51, so no agent call failed; PI re-logged in 17:50.
OPEN: arm2/arm3 collection will use the same single-stream tar -> proposed per-file verified collector (needs PI OK + launcher restart).

## Mid-run harness change 2, 2026-11-25 18:22 UTC (PI-approved; launcher only, same for all arms, nothing agent-facing)
Collector (`launcher.collect` -> `pull_work_files`): in-pod manifest (sha256 + size) of deliverables/, notebook.md, DONE;
each file pulled in 64 MB `dd` chunks (short chunk re-fetched, up to 3x), whole-file sha256 verified (3 attempts), local tar in
the old layout; `results/<run>/collection.json` lists every file + ok; failures -> launcher event "collection incomplete"
(health check: crit). Reason: kubectl exec streams are cut after ~1 min — reproduced 2026-11-25 (3.18 GB/69 s; 1.25 GB took
53 s, i.e. 24–46 MB/s). Tested: manifest + pull on arm2's live work dir (into tmp/collect_fix/), chunk logic, timings.
Also: kube-relogin notifications now include the http://localhost:8000 fallback link. Backups: `tmp/collect_fix/backup/`.
Launcher restarted 18:22:08 UTC; arm2/arm3 sessions untouched.
