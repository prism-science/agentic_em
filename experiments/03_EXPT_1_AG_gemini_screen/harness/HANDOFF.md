# HANDOFF — EXPT_1 harness (written 2026-11-11 for the next operator agent)

You are taking over as the **setup/operator agent** for EXPT_1 of the agentic cryo-EM experiment (EMPIAR-10853,
CryoSPARC project P2). The previous agent built and tested the harness, ran a pilot, investigated an incident, fixed the
harness, reset everything and prepared a staged relaunch. **Nothing is running now.** Read this file first, then
`reports/incident_2026-11-03.md` (what happened and why the harness looks the way it does).

> **UPDATE 2026-11-22 — read this box first.** PRISM/Astera had an outage and the `diffuse` namespace was rebuilt
> (~2026-11-21). Remote access is **open again** (PI, 2026-11-22); actl updated to v0.8.7 and re-logged in. A read-only
> check found four things that block a launch. Full details: `reports/reconnect_2026-11-22.md`.
> 1. **CryoSPARC is now v5.1.2** (was v5.0.7). **Harness updated 2026-11-22 (PI-approved):** gateway cryosparc-tools
>    5.1.0, new worker image + `CRYOSPARC_VERSION` env, TOOLS.md says v5.1.2, runs re-rendered (report §3.2). Job
>    register unchanged. **Still to do (needs PI OK — creates pods/spends tokens):** live re-test on v5.1.2 (arm worker
>    up + `cryosparcw connect` + small GPU job, `handin_unit.py` with the st1 pod, end-to-end hand-in test).
> 2. ~~Generic arm/st StatefulSets recreated by the rebuild~~ **Deleted 2026-11-22 (PI-approved)** with their 10 PVCs;
>    10 H200 freed (report §3.1). CryoSPARC lanes arm1–3/st1/st2 remain.
> 3. **Kube ID token now lasts 24 h, no refresh token.** Renew before expiry with `local/bin/kube-relogin` (forces a new
>    browser login; `--check` shows expiry). A lapse doesn't kill runs, but `pod` commands fail until re-login
>    (report §3.3). A longer-lived credential from Astera is still the better fix.
> 4. Test clean-up was **never run** (J100–J104, W10, lanes st1/st2 still exist); `cleanup_tests.sh` `k8s` and
>    `folders` steps need fixing first (st1/st2 now have pods; the devspace pod it uses is gone).
> 5. **Re-test 2026-11-22 (report §4):** st1 worker on v5.1.2 OK, hand-in unit 8/8 PASS; but **P2 is write-locked**
>    (re-attach failed: stale job_manifest.json, 92 jobs missing → 409 on every write) and the **pinned Claude Code
>    2.1.316 binary was removed by the auto-updater** (e2e test could not start). Both need PI decisions.
> 6. **2026-11-23 (report §5):** Claude Code 2.1.316 re-pinned at `harness/local/claude/2.1.316`. **The experiment now uses
>    project P4** ("…EMPIAR 10853, v2" = attached copy of P2 W1 J1–J6 + W3 canary J9, data hardlinked; P3 attempt deleted;
>    P2 left as is, read-only). Harness/TOOLS.md point at P4. Stale master SSH host keys removed + `worker.trust_host_key`.
>    J3/J4 `output_f16` shows True in P4: PI says leave it (noted). Daily kube re-login timer 10:00 Eastern. **Re-test on P4
>    PASS** (fixtures J11–J15 on v5.1.2, hand-in unit 8/8, end-to-end + context tests on the Astera token; report §6).
>    **Pre-launch check GO** (`reports/prelaunch_2026-11-23.md`); PI to launch `--reps 1`; runs now bill the PI's Astera Claude account (token switched 2026-11-23, report §5).
> Unchanged: raw data, P2 project (W1, W3, W10 only), shared tools, workstation harness (launcher off, nothing ran).

## 0. Hard rules from the PI (verbatim where quoted; they override anything else)
- **Remote access:** paused on 2026-11-11 ("DO NOT CONNECT TO ASTERA RIGHT NOW"); **re-opened by the PI on 2026-11-22.**
  Read-only checks (kubectl get/describe/exec ls, CryoSPARC find_*) are fine. Anything that changes PRISM or CryoSPARC
  (create/scale/delete pods, StatefulSets, PVCs, jobs, workspaces, lanes) needs the PI's OK first.
- Deletion: "you can ONLY ever delete files that you have created and within the specified directories. YOU CAN NEVER
  DELETE ORIGINAL FILES OR FILES OUTSIDE OF SPECIFIED LOCATIONS, HARD RULE." "ask before deleting anything on PRISM or
  creating users." And: delete **one item per command** so the PI can approve each one.
- "we should NOT be writing to system folders or outside of this project." All outputs and temp files go under
  `agentic_EM/` (use `harness/tmp/`); never /tmp or system dirs. Don't modify `../README.md`, `../notes/`, `../scripts/`.
- Never edit `guidance_library/` (except when the PI dictates exact text, as for the charter on 2026-11-03), the PI's own
  files (`harness/README.md`, `SETUP_BRIEF.md`, `spec/`, …), or the `preprocessing` workspace (P2-W1), `canary_ws`
  (W3), or the raw data.
- No secrets in the repo. Secrets live only in `~/.agentic_em_private/` (`cryosparc_rmiller`, `claude_oauth_token`,
  `canary.txt`) and `~/.kube`. Never print them, never bind them into sandboxes.
- **The arms must not learn anything from you.** The only text a run ever receives is `KICKOFF.txt`, `CONTINUE.txt` and
  the launcher's one generated line after a failed hand-in check. Every change applies identically to all arms.
- Don't launch real runs yourself: give the PI the command (it asks them to type LAUNCH).
- If a change would alter what the agents are told, ask the PI first.

## 1. Where things stand (2026-11-11)
- Pilot (2026-11-03 01:35–16:42 UTC) stopped and **discarded**; archived in `results/_pilot_2026-11-03/`.
- Root cause: in headless `claude -p` mode Claude Code killed background subagents 10 min after the lead's last turn and
  exited; the launcher counted that as the agent stopping and ran out of continuations. Plus: DONE was accepted unchecked.
- Fixes, all identical across arms and all tested (details and evidence: `reports/incident_2026-11-03.md` §3, §7–§13):
  1. `local/bin/claude-hold` wraps every run: the prompt is sent as stream-json and stdin stays open, so background work
     is never swept; the session ends only when the lead is idle and no background task is left.
     (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` kept as a fallback.)
  2. Hand-in check (`gateway/emgw/handin.py`): DONE accepted only with notebook.md, deliverables/README.md + route.md and
     one final map + both half maps + refinement mask + FSC mask + FSC plot from ONE completed refinement/reconstruction
     job of the run's workspace, matched by SHA-256 to the job records. Otherwise DONE is removed and the run resumes
     with CONTINUE.txt + "Your hand-in is incomplete: <items>." (counts as a continuation; max 3).
  3. Crash restarts (no result / API error) and "swept" restarts don't count as continuations (max 5 / 30).
  4. Account gate `results/account_gate.json`: no request is sent while the usage window is exhausted, across restarts.
  5. `pod wait NAME` (new) and `cs wait J` block in the gateway at no token cost.
  6. `cs external-add-input` without `--slots` works.
- PI-approved changes to what agents are told (identical in all arms):
  - Charter: the "When you're finished." paragraph (after "What to hand in").
  - TOOLS.md: "Your pod has 2 GPUs; use all of them …" and "Don't spend tokens waiting … `cs wait`/`pod wait` as a
    background command … timeout 7200000 ms …".
  - **Context layout (cost redesign):** CLAUDE.md (inherited by every agent) = brief + TOOLS only (3,308 words).
    `LIBRARY.md` (top-level session only, via `--append-system-prompt-file`) = org note + roster + an index of all 50
    library files + ONE form of the library (the walkthrough). Specialists: role + their own by_topic/by_tool document;
    `new-*` specialists: role only. Everything is on disk under `guidance/`. Same model (claude-opus-5-5) for every agent.
  - `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200k` for every agent.
- Tests on the final harness: hand-in unit tests 8/8, end-to-end (reject → resume with the line → accept) PASS, H8, H11,
  H3/H4/H5b on the new layout PASS. Measured first-call context: arm1 33k, leads 38–39k, specialists 19–20k tokens.
- Cost estimate (list-price equivalent, ±2×): ~$105–135 per full run; rep1 of each arm ~$340; all 9 runs ~$1.0k.
- Reset done on 2026-11-03: arm pods + scratch PVCs deleted (software PVCs kept: arm1/arm3 on node g424, arm2 on g349);
  workspaces W5–W9 and jobs J27–J99 deleted (~564 GiB freed); run folders deleted; live state cleared; 9 runs rendered.

## 2. What's next (in this order)
1. ~~Wait for remote access; read-only state check~~ **Done 2026-11-22** → `reports/reconnect_2026-11-22.md`. Resolve
   the four blockers in the box at the top (credentials, the recreated arm/st StatefulSets, CryoSPARC v5.1.2 →
   cryosparc-tools/worker image + re-test: hand-in unit tests, end-to-end, H3/H4/H5b/H8/H11 per
   `reports/acceptance_results.md`). Kube login: `actl start` (or any kubectl call) opens the GitHub/dex login in the
   workstation browser; the token lasts 24 h.
2. **Test clean-up (PI approved; NOT run as of 2026-11-22; fix the `k8s` and `folders` steps first, see box).** `tmp/incident/cleanup_tests.sh` has one
   checked step per command: `jobs` (J100–J104), `workspace` (W10), `lanes` (st1, st2), `k8s` (st1/st2 StatefulSets + 4
   PVCs), `folders` (EXPT_1/setup_test/{setup_test,setup_test2} + 2 empty staging dirs). The auto-mode classifier refused
   to let the previous agent run the CryoSPARC deletion, so the PI runs these with `! harness/tmp/incident/cleanup_tests.sh <step>`.
   The leftovers don't affect the arms.
3. **Pre-launch check** (`prompts/03_prelaunch_check.md`; record deviations: no per-run OS users, 2 GPUs not 4). Re-run
   `python harness/render_runs.py --out harness/runs` only if something changed (it passed on 2026-11-03).
4. **Staged launch (PI's decision):** rep1 of each arm first: the PI runs `! harness/launch.sh --reps 1` (types LAUNCH).
   If those work, `! harness/launch.sh --reps 3` adds reps 2–3 (the launcher skips runs already done).
5. While running: `harness/status.sh`; don't message the runs. Add the run start times to the incident log.
6. After the runs: `python3 harness/audit.py harness/results/arm*_rep*`.

## 3. Open decisions for the PI (don't decide them yourself)
- Usage/overage plan: the runs use the PI's Davis Lab Team seat (OAuth token from `claude setup-token`, inference-only).
  On 2026-11-03 the weekly window was at 77 %. The launcher pauses all runs when a window is exhausted (no overage).
  Which credit pool `claude -p` overage would use needs an org owner/admin (the PI's account can't see the admin console).
- **If the PI switches Claude accounts:** the interactive session and the runs are separate. The runs keep using
  `~/.agentic_em_private/claude_oauth_token` (Davis Lab) until the PI replaces it with a new `claude setup-token` from
  the account the runs should bill to (never read or print the token yourself).
- The charter's "The background material" paragraph says "Below this brief is a reference library…", which is no longer
  literally true (lead: walkthrough + index; specialists: their own section). Reword or leave: PI's call.
- Open items from setup: RELION `--gpu` not exercised in a real job; LocScale model-based mode untested; crYOLO JANNI
  model missing.

## 4. How the harness works (short)
- Workstation (this machine, user <user>, linger on): systemd **user** services `agentic-em-gateway` (one unix
  socket per run = identity; egress proxy that allows only api.anthropic.com) and `agentic-em-launcher` (armed by
  `results/launch.armed`, args in `results/launcher.args`). Each run = bubblewrap sandbox under its own transient unit,
  started by `local/sandbox-run` → `claude-hold` → `claude -p` (Claude Code 2.1.316, `claude-opus-5-5`).
- PRISM (namespace `diffuse`): one CryoSPARC worker StatefulSet per arm (`cryosparc-worker-armN`, 2 × H200, lane `armN`),
  created by the launcher; agent commands run in a per-call bwrap sandbox in the pod as the run's own UID.
- CryoSPARC **v5.1.2 since the 2026-11-21 rebuild** (harness built/tested on v5.0.7), project P2; master at
  https://cryosparc.example.org (Tailscale), pod `cryosparc-master-0`. Gateway uses the <user> account.
- actl v0.8.7 (`~/.local/bin/actl`, always `-n diffuse`); `KUBECONFIG=~/.kube/cluster-oidc.yaml`.
- Commands: `harness/launch.sh [--reps N | --test … | --gateway-only | --restart | --stop | --install]`,
  `harness/status.sh`, `harness/audit.py`, `harness/render_runs.py --out harness/runs [--test-run setup_test=armN]`.

## 5. Map of files
| Path (under harness/) | What |
|---|---|
| `reports/reconnect_2026-11-22.md` | post-outage reconnect: actl update, PRISM/CryoSPARC state, launch blockers |
| `reports/incident_2026-11-03.md` | full incident log: investigation, fixes, deletions, tests, cost (start here after this file) |
| `reports/setup_report.md`, `setup_log.md`, `acceptance_results.md` | setup deliverables (D8), chronology, all test evidence |
| `config/site.yaml`, `config/experiment.yaml` | site facts; limits (max_continuations 3, crash 5, swept 30), seed |
| `templates/` | TOOLS.md, KICKOFF/CONTINUE, agent and note templates (rendered into `runs/`) |
| `render_runs.py` → `runs/` | renders the 9 run dirs + `runs_manifest.json` (checks the context layout) |
| `gateway/emgw/` | gateway (`server.py`, `broker.py`, `podops.py`, `scope.py`), `launcher.py`, `handin.py`, `accounting.py`, `worker.py` |
| `local/sandbox-run`, `local/bin/claude-hold`, `local/settings/armN.json`, `local/systemd/` | workstation side of each run |
| `setup_tests/` | test scripts; `handin_unit.py`, `ctx_tests.sh`, `prompts/incident/` (incident tests) |
| `results/_pilot_2026-11-03/` | pilot archive (transcripts, logs, job lists, work-dir files) |
| `tmp/incident/` | incident working files: `cleanup_tests.sh`, cost models, test logs, backups of changed files |
| `tmp/test_archive/` | archived test state (moved, not deleted) |

Memory notes from the previous agent are in `~/.claude/projects/-home-<user>-Documents-DavisLab-Projects-PRISM-agentic-EM-EXPT-1/memory/`
(the same Linux user, so a new Claude account on this workstation sees them too).
