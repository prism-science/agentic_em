# D8: Setup report, EXPT_1 harnesses (2026-11-03)

For the PI. What was built, how it isolates the runs, versions, every deviation from the specs, test results and what is still open.
Full test evidence: `reports/acceptance_results.md`. Chronology: `reports/setup_log.md`. Inventories: `reports/environment.md` (D1),
`reports/preprocessing.md` (D2), `reports/tools_inventory.md`.

## 1. Status
- All 52 acceptance tests in spec/05, spec/07 and spec/08 pass (some with stated limits, §5). Real runs are **not** launched.
- Final run directories are rendered in `harness/runs/` (9 runs, `runs_manifest.json`; library sha 1fc44f5c…, 34,513 words; CLAUDE.md
  37.6–38.0k words; `subagents_inherit_claude_md: true` from H4).
- To launch: `harness/launch.sh` (asks you to type LAUNCH). To check: `harness/status.sh`. To stop: `harness/launch.sh --stop`.

## 2. What was built (all under `harness/`, nothing in system folders)
| Deliverable | Where | Notes |
|---|---|---|
| D1 environment inventory | reports/environment.md | |
| D2 preprocessing check | reports/preprocessing.md | 12,298 micrographs (J5 4,161 + J6 8,137), two exposure groups, one movie missing downstream (truncated when J4 ran) |
| D3 gateway: `pod` + `cs` | gateway/emgw/{server,broker,podops,scope,egress}.py, gateway/bin/emgw-client, k8s/pod-scripts/agent-exec | one unix socket per run (identity by construction), scoped broker over cryosparc-tools 5.0.3, pod commands via a per-call sandbox, append-only audit log per run (logs/gateway/) |
| D4 TOOLS.md | templates/TOOLS.md | every example run through `pod`/`cs` from a run sandbox |
| D5 run directories | runs/ (render_runs.py) | added `--test-run setup_test=armN` for acceptance tests only |
| D6 launcher + monitor | gateway/emgw/launcher.py, accounting.py, worker.py, launch.sh, status.sh, local/sandbox-run, local/systemd/*.service | arms in parallel, replicates sequential in a fresh container, continuation with CONTINUE.txt, accounting, collection, account-wide usage pause (§4) |
| D7 audit | audit.py | all spec/06 + spec/08 checks; tested on a collected run |
| D9 monitor + observer | launcher (monitor loop), local/observer-run | observer: read-only sandbox, own Claude session |
| D10 specialist scope | gateway/emgw/scope.py, local/bin/emgw-hook | **enforced** for arm-3 job experts (hook `agent_type` → gateway); task specialists, `new-…` and the lead are logged and audited |

### Architecture in one paragraph
**Workstation:** each run is a bubblewrap sandbox started as a systemd *user* unit (linger on; survives VS Code, logouts, reboots). It sees
only its run directory (launcher files bound read-only), a private HOME with a fresh Claude config, the pinned Claude binary, the `cs`/`pod`
clients and two sockets: its own gateway socket and its own egress socket. It has no network namespace in common with the host, no GPU, its
own `/proc`, and none of your files or secrets. Claude Code's HTTPS goes through the egress socket to a proxy in the gateway that allows only
`CONNECT api.anthropic.com:443` and logs per run. Settings (hook + tool denials) come from a read-only `--settings` file.
**PRISM:** each arm has one CryoSPARC worker pod, `cryosparc-worker-armN` (2 × H200, 24 CPU, 240 GiB), the only target of lane `armN`
(route A). The worker mounts P2, raw (ro), the tool tree (ro), SBGrid (ro) and only the current replicate's `{WORK_DIR}`. Every `pod`
command runs as the run's own UID (never CryoSPARC's 1500) in a per-call bwrap sandbox with no network that contains only: J1–J6 and the
run's own job dirs (ro), raw (ro), tools (ro), `{WORK_DIR}` and `$IMPORT_DIR` (rw), its own `/scratch`. Because the NFS volumes squash
every UID to 65534, separation comes only from what is mounted or bound, never from file permissions.

## 3. Versions
Claude Code 2.1.316, model `claude-opus-5-5` (pinned for lead and subagents; verified in streams); CryoSPARC v5.0.7+260921;
cryosparc-tools 5.0.3; worker image `cryosparc:v5.0.7-ubuntu22.04-2026-10-13.1@sha256:4d019af4…`; actl 0.8.5, kubectl 1.37.2,
kubelogin 1.36.4; bubblewrap 0.6.1 (pods, jammy) / host bwrap (workstation); tools: Python 3.12 stack, pyem 0.69, Topaz 0.3.20,
crYOLO 1.9.9, cryoDRGN 4.3.1, RELION 5.1.1 (CUDA sm_90), LocScale 2.4.1, cryoFILTER @32213ed, DeepEMhancer @18727e4, EMReady 1.3,
UCSF ChimeraX 1.12, Phenix 2.1-6048 and CCP4 9.0.017 (SBGrid). Launch-order seed 10853.

## 4. Deviations from the specs (and why)
1. **2 GPUs per arm, not 4** (PI): only 3 × 2 GPUs fit on the diffuse nodes with CPU to spare.
2. **No per-run OS users on the workstation** (PI rule: nothing outside the project). Isolation = one bwrap sandbox per run as the PI's
   user + one gateway socket per run. Same guarantees in the tests (A1, A11, K1); one layer instead of two.
3. **NFS all_squash**: spec/03 R5's UID/ACL design cannot work; replaced by mount/bind isolation (pods and per-call sandboxes).
4. **Pods**: raw `kubectl` StatefulSets instead of `actl pod up` (actl can't set UIDs, read-only/subPath mounts or GPU workers).
   One worker per arm; a replicate = template update (fresh container on the same node). Lanes armN have one target each.
5. **Pod security**: arm pods run with AppArmor **and seccomp** `Unconfined` (needed for unprivileged user namespaces → bwrap;
   AppArmor approved by the PI; seccomp found during build). Agents still run as non-root, no capabilities, no_new_privs, no network.
6. **Imports**: the master can't see /mnt/diffuse-shared. Each run has `$IMPORT_DIR` = `<P2>/agentic_staging/<run>` on the CryoSPARC
   volume; imports from there are **moved** (rename, no copy) into `<P2>/agentic_imports/<run>/` and then checked (plain files only);
   imports straight from `{WORK_DIR}` are copied only up to 2 GiB. Internet-fetch parameters (e.g. `emdb_id`) are refused.
7. **Interactive jobs** run on the CryoSPARC master, without a lane (Select 2D, Inspect Picks, Curate Exposures); same for all arms.
8. **Tool denials, identical in all arms** (found during tests): WebFetch, WebSearch, `Workflow` (multi-agent orchestration),
   `ListAgents`/`SendMessage` (other local sessions), RemoteTrigger, Cron*, ScheduleWakeup. Arm1 also denies Agent/Task. Arms 2–3 also deny
   Claude Code's built-in subagents (general-purpose, Explore, Plan, claude, statusline-setup) and `fork` (PI decision), so leads delegate
   only to their roster.
9. **Account usage pause** (PI): when a stream reports the usage window `rejected` or overage in use, the launcher freezes **all** running
   runs (cgroup freezer) until the window resets (+60 s), and starts/continues nothing meanwhile. Pauses are recorded per run
   (`account_pauses`, `account_paused_hours`). At most the request that hit the limit runs on overage.
10. **Phenix/CCP4** come from Astera's SBGrid hostPath (read-only), not from the pod image.
11. **H1** canary not written into your `~/.claude` (outside the project); passed by construction. **P8/K1** with 2 concurrent test runs
    (capacity), not 3. **H12** one-hour VS Code disconnect skipped (PI); restart/resume tested.
12. render_runs.py: added `--test-run` (test runs only). Template `.claude/settings.json` in run dirs is unchanged; the binding settings are
    `local/settings/armN.json` (passed with `--settings`, read-only in the sandbox).

## 5. Known limits and open items
- **Launch incident (2026-11-03):** arm3_rep1's pod preparation hit a launcher timeout bug; arm3_rep2 started first (01:45:37Z, 10 min
  after arms 1–2). Fixed; arm3_rep1 runs after arm3_rep2, then arm3_rep3 (see setup_log).
- **Usage limits**: during setup the Team plan's five-hour window was exhausted and overage was used; the pause now prevents that. A real
  `rejected` event froze a test run at 00:44 UTC; it thawed at 01:11 and finished normally (0.447 h paused, recorded). Three arms will likely hit the window repeatedly → long pauses.
  Decide (tomorrow) between allowing overage, an API key, or living with pauses.
- **RELION** CUDA build not yet exercised with a real `--gpu` job; **LocScale** model-based mode (Refmac) untested; **crYOLO** JANNI model
  not available.
- **Kube login**: the OIDC token cached for kubectl expires around 2026-12-02 (needs a browser login on the workstation).
- **Disk**: 55 TB free on the shared NFS server (P2 already 2.3 TB). Estimate 2–6 TB per run; 9 runs without clean-up could use 18–54 TB.
  The monitor reports disk use per run; there is no automatic clean-up.
- **Specialist tag** is set by a hook running as the run; a deliberately adversarial agent could spoof it. The audit cross-checks against the
  stream (`parent_tool_use_id`).

## 6. Clean-up done (PI, 2026-11-03) and what is left
- **Removed** (all created by the setup tests): CryoSPARC workspaces W2 `setup_test` and W4 `setup_test2` with jobs J7, J8, J10–J26
  (records and leftover folders, each folder checked to belong to W2/W4 first); targets/lanes st1, st2; StatefulSets
  cryosparc-worker-st1/-st2 and their PVCs; PVC actl-ws-<user>-em-setup-test-home; /mnt/diffuse-shared/agentic_EM/EXPT_1/setup_test/;
  <P2>/agentic_imports/ and agentic_staging/ test folders. Local test state moved (not deleted) to harness/tmp/test_archive/.
- **Kept on purpose:** W3 `canary_ws` (J9) for the audit's leakage check; ConfigMap agentic-em-pod-scripts (used by the arm pods); the tool
  tree /mnt/diffuse-shared/agentic_EM/EXPT_1/tools; test logs in harness/logs/ (acceptance evidence); the gateway service (running).
- P2 now: W1 preprocessing (J1–J6), W3 canary_ws (J9). Lanes: astera-gpu, astera-gpu-burst, astera-gpu-burst2.
- Workstation leftovers outside the project from before the PI's rule: ~/.local/bin tools, ~/.kube, ~/.zshrc line, ~/.local/share/uv,
  ~/.cache/uv, probe files in /tmp/claude-1000 (one contains the dex client secret copied from the kubeconfig).

## 7. Before the real launch (prelaunch check, prompts/03_prelaunch_check.md)
1. Decide the usage-limit policy (§5).
2. Capacity at clean-up time: 3 arm pods fit (2 on g424, 1 on g349). If a pod can't schedule within an hour, that run is marked failed.
3. The launcher creates `cryosparc-worker-arm{1,2,3}`, registers lanes arm1–3, stages and starts the 3 arms at once (seed order).

## 8. Update 2026-11-11 (after the 2026-11-03 incident)
The pilot launch was stopped and discarded; the harness was changed (background-work handling, hand-in check, crash and
sweep restarts, account gate, `pod wait`, slimmer context layout, compaction at 200k) and re-tested. Sections 2–7 above
describe the build as of the first launch; for the current design and status read `../HANDOFF.md` and
`incident_2026-11-03.md`.
