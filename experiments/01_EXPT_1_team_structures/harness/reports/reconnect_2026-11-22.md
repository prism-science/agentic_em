# Reconnect after the PRISM/Astera outage — 2026-11-22

Written by the operator agent on 2026-11-22 (~17:00 UTC). The PI said remote access is open again ("the remote server
with GPUs/actl went down. Now it is back, we need to update actl/reconnect"). All PRISM/CryoSPARC checks below were
**read-only**; nothing was created, changed or deleted on PRISM. Probe scripts: `tmp/reconnect_2026-11-22/k8s_check*.sh`.

## 1. What was done
| Step | Result |
|---|---|
| `actl update` | actl **v0.8.5 → v0.8.7** (`~/.local/bin/actl`). Its post-update `actl start` rewrote `~/.kube/cluster-oidc.yaml` (new exec args: fallback listen ports 8000/18000/28000, `connector_id=github`). |
| OIDC login | Done by the PI in the workstation browser (GitHub connector). `kubectl -n diffuse auth can-i create pods` → yes. Group `prism-science:External`. |
| Agent skill | `actl start` offered to install `~/.claude/skills/actl/SKILL.md`; skipped (non-interactive). Not needed. |

Tip: if the browser login times out (default 180 s), relaunch it with a longer window by running the kubeconfig's
`kubectl-oidc_login get-token …` args plus `--authentication-timeout-sec=900`, or simply `actl start` in a terminal.

## 2. Findings (state of PRISM on 2026-11-22)

### 2.1 The diffuse namespace was rebuilt (~2026-11-21)
- All CryoSPARC pods/StatefulSets are ~28 h old; PVC objects `cryosparc-data`/`diffuse-shared` 2d17h old, but they
  point to the **same NFS data** (raw: 12,301 entries in `raw/EMPIAR-10853`; P2 project folder intact;
  `/mnt/diffuse-shared/agentic_EM/EXPT_1/{tools,runs,setup_test}` intact; `software/cryosparc-tools` present).
- Master `cryosparc-master-0` now on **g424**. The `agentic-em` actl devspace pod (`actl-ws-<user>-agentic-em-…`)
  no longer exists.

### 2.2 CryoSPARC upgraded: v5.0.7 → **v5.1.2** (master and workers)
- Image tag is still `cryosparc:v5.0.7-ubuntu22.04-2026-11-12`, but `cryosparc_master/version` and
  `cryosparc_worker/version` both say v5.1.2.
- The harness pins `registry.WORKER_IMAGE = …v5.0.7-ubuntu22.04-2026-10-13.1@sha256:4d01…` and uses cryosparc-tools
  **5.0.3** (local `.venv`, and `/mnt/diffuse-shared/software/cryosparc-tools` which TOOLS.md tells agents about).
  cryosparc-tools warns: "v5.1.2 may not be compatible with cryosparc-tools 5.0.3; pip install cryosparc-tools~=5.1.0".
  Read-only queries (find_project / find_jobs / lanes / targets) still work.
- **Risk:** a worker started from the pinned old image may install a v5.0.7 worker that mismatches the v5.1.2 master;
  the gateway/handin/broker API calls were only tested against v5.0.7.

### 2.3 Generic arm/test workers were recreated and are holding GPUs
`cryosparc-worker-{arm1,arm2,arm3,st1,st2}` StatefulSets exist and are **Running** (1 pod each, 2 × H200, 32 CPU,
256 Gi each = **10 H200 idle**). They were re-applied by `kubectl apply` during the rebuild (presumably by Astera, from
the lanes registered in CryoSPARC), **not** by the harness:
- image `…2026-11-12`, nodes g474 (arm1), g487 (arm2), g464 (arm3), g488 (st1), g124 (st2);
- they mount all of `cryosparc-data` read-write at `/mnt/cryosparc-data` and nothing else — **none** of the harness
  isolation mounts (project subPath, raw read-only, tools, per-run work dir, `/agentic` scripts, scratch);
- new local-path software PVCs (13 G used: CryoSPARC worker only). The old software PVCs (g424/g349) are gone; that is
  fine — third-party tools are on NFS under `EXPT_1/tools`.
On 2026-11-03 the arm pods had been deleted and the launcher (`launcher.ensure_pod` → `worker.apply`) is designed to
create them itself. With these present, `kubectl apply` of the harness manifest would hit an existing StatefulSet with
different `volumeClaimTemplates` (immutable → apply error). They must be removed (or the harness adapted) before any
launch — **PI/Astera decision; ask before touching anything on PRISM.**

### 2.4 CryoSPARC P2 database — unchanged from 2026-11-03
- Workspaces: W1 `preprocessing`, W3 `canary_ws`, W10 `setup_test`.
- Jobs: J1–J6 (W1, completed), J9 (W3 canary, building), J100–J104 (W10 setup_test fixtures, completed).
- Lanes: astera-gpu, astera-gpu-burst, astera-gpu-burst2, arm1, arm2, arm3, st1, st2 (one target each).
- So `tmp/incident/cleanup_tests.sh` was **never run**. Note: its `k8s` step expects st1/st2 with 0 pods (now 1 each),
  and its `folders` step uses the devspace pod `actl-ws-<user>-agentic-em-devspace-774cc646d8-qm658`, which no
  longer exists → both steps need adjusting before use.
- Project folder has a stray `J105/` (job.json + events only, 2026-11-09 18:04): a **deleted** Patch CTF job that never
  ran. Not ours to delete; harmless.

### 2.5 Kube token lifetime is now 24 h, with no refresh token
- New ID token expires **2026-11-23 16:53 UTC** (24 h). The old one (issued 2026-11-02) lasted ~30 days.
- The oidc-login cache holds `id_token` only (no `refresh_token`), so kubectl cannot renew silently: after 24 h every
  kubectl/actl call opens a browser login on the workstation.
- **Blocker for real runs:** the gateway (`EMGW_KUBECONFIG=~/.kube/cluster-oidc.yaml`) uses kubectl for every pod
  command; a multi-day run would lose PRISM access after 24 h. Options for the PI: ask Astera for longer tokens /
  offline_access refresh tokens / a namespace service-account kubeconfig for the gateway, or re-login daily.

### 2.6 Workstation side
- `agentic-em-gateway` running since 2026-11-20 (through the outage); `agentic-em-launcher` inactive; no
  `results/launch.armed`; no `results/state.json`. Nothing ran.
- GPU room: no longer pinned to g424/g349; harness affinity is `astera.org/pool=vp` + `ns-diffuse`. g424 has 2 GPUs
  allocated (master + worker-b), g349 0.

## 3. Actions taken on 2026-11-22 (PI decisions: "#1 if we do not need them, get rid of them. #2: yes")

### 3.1 Recreated arm/test workers removed (PI-approved; one kubectl delete per command)
Checked first: 0 active CryoSPARC jobs on any lane; the only objects with lane labels arm1–3/st1/st2 were these.
Deleted StatefulSets `cryosparc-worker-{arm1,arm2,arm3,st1,st2}` and their 10 PVCs
`software-cryosparc-worker-{arm1,arm2,arm3,st1,st2}-0` and `cache-cryosparc-worker-{…}-0`. 10 H200 freed. The CryoSPARC
lanes/targets arm1–3, st1, st2 still exist (the launcher re-registers the target when it creates the pod).
Why needed: the launcher applies StatefulSets with the same names but `volumeClaimTemplates` software+scratch
(immutable), and the old `software-*` PVC would have been reused, pinning each arm to its old node.

### 3.2 Harness moved to CryoSPARC v5.1.2 (identical for all arms)
| Change | File |
|---|---|
| gateway venv cryosparc-tools 5.0.3 → **5.1.0** (`uv pip install 'cryosparc-tools~=5.1.0'`; freeze before: `tmp/reconnect_2026-11-22/venv_freeze_before.txt`) | `.venv` |
| `WORKER_IMAGE` → `cryosparc:v5.0.7-ubuntu22.04-2026-11-12@sha256:2e39ffc1…` (what Astera's own workers run); new `CRYOSPARC_VERSION = "v5.1.2"` | `gateway/emgw/registry.py` |
| worker env `CRYOSPARC_VERSION` (the image entrypoint installs this worker version onto the software PVC; without it the worker would not match the master) | `gateway/emgw/worker.py` |
| versions/image facts; `agent_facing.cryosparc_version: v5.1.2` (backup `tmp/reconnect_2026-11-22/site.yaml.bak`) | `config/site.yaml` |
| **agent-facing**: TOOLS.md software table "CryoSPARC … v5.0.7" → "v5.1.2" (PI-approved; backup `TOOLS.md.bak`) | `templates/TOOLS.md` |
| gateway restarted (`systemctl --user restart agentic-em-gateway`); `render_runs.py --out runs` re-run: 9/9 OK, word counts unchanged (CLAUDE.md 3,308 w), the line is identical in all 9 runs | `runs/` |

Verified: v5.1.2 job register == v5.0.7 register (126 types, none added/removed; `tmp/incident/job_register.json` vs
`tmp/reconnect_2026-11-22/job_types_v5.1.2.json`); every job type in `handin.FINAL_TYPES` (8), `scope.JOB_EXPERT_TYPES`
(49) and `scope.HELPERS` (6) exists; gateway connects with tools 5.1.0 (no version warning).
Left as is: agents' offline `python3` env still has cryosparc-tools 5.0.3 (only for reading `.cs` files; TOOLS.md says
5.0.3, which stays true); Astera's shared `/mnt/diffuse-shared/software/cryosparc-tools` (not ours).

**Not yet re-tested (needs pods/tokens → PI go-ahead):** `setup_tests/handin_unit.py` needs the st1 setup_test pod up
(it hung when started without it; stopped, no side effects); end-to-end hand-in test and H3/H4/H5b/H8/H11 need
`launch.sh --test …`. Minimum before a real launch: bring up one arm worker with the new image and confirm
`cryosparcw connect` + a small GPU job on v5.1.2, then the end-to-end hand-in test.

### 3.3 24 h kube tokens — renewal helper
`local/bin/kube-relogin` renews with `--force-refresh` (a plain kubectl call does **not** prompt while the old token is
still valid, so logging in "early" needs this). `kube-relogin --check` prints the expiry.
What happens if the token lapses during a run: the gateway's kubectl calls fail (each may block ~3 min while
oidc-login waits for a browser that the service can't open), so agents' `pod …` commands return errors until the PI
logs in again. CryoSPARC (`cs …`, HTTPS + password), running CryoSPARC jobs, the pods and the Claude sessions are not
affected; the launcher catches kube errors. Already-open streaming `kubectl exec` sessions keep running.

## 4. Live re-test on v5.1.2 (2026-11-22 17:20–17:45 UTC; PI asked for it) — two NEW launch blockers
Logs and scripts: `tmp/retest_2026-11-22/`; test state archived (moved) to `tmp/test_archive/retest_2026-11-22/`.
| Step | Result |
|---|---|
| st1 worker from the harness manifest (new image + `CRYOSPARC_VERSION`) | **PASS.** Note: §3.2's "hung … no side effects" was wrong — that attempt had created `cryosparc-worker-st1` (17:19) and it came up fine: worker v5.1.2 installed, 2 × H200, `/agentic` mounted, lane st1 target unchanged. |
| Patch check | Master downloaded patch **261110** on 2026-11-21 but has NOT applied it; no worker has it applied either (worker-b only holds the tarball). All unpatched v5.1.2 = consistent. If Astera applies the patch, our workers mismatch until restarted (entrypoint looks for `exports/cryosparc_worker_patch.tar.gz`). |
| `setup_tests/handin_unit.py` | **PASS 8/8** (`handin_unit.log`), same as on v5.0.7. |
| Small GPU job via Broker (homo_reconstruct ← J104 on st1, `gpu_job.py`) | **BLOCKED:** create → HTTP 409 "Project P2 Attach failed, cannot perform this action". Nothing created. |
| End-to-end hand-in test (`launch.sh --test` setup_test=arm2, incident KICKOFF) | **Did not start:** `sandbox-run` → "claude binary missing". 0 tokens, no CryoSPARC change; st1 scaled to 0 by the launcher (StatefulSet + 2 PVCs remain, 0 pods). |

**Blocker A — P2 is write-locked.** At the rebuild re-attach (2026-11-21 12:27:55, master `app` log
`core.data_management`) CryoSPARC read P2's `job_manifest.json` (last written 2026-11-09 18:04, lists J1–J105) but only
13 job dirs exist (J1–J6, J9, J100–J105; the rest were deleted 2026-11-03): "Not all jobs in the manifest were loaded
into Project P2, 92 failed to load" → `import_status = failed` → every write (create job, presumably workspace-create)
is refused. Reads still work. Fix = CryoSPARC admin action on the shared instance (e.g. re-attach P2 with a corrected
manifest) — **PI/Astera decision; not done.**

**Blocker B — pinned Claude Code binary deleted by the auto-updater.** `local/sandbox-run` uses
`~/.local/share/claude/versions/2.1.316`; only 2.1.317, 2.1.318, 2.1.330 remain (2.1.330 installed 2026-11-22 10:07).
Options (PI decision; identical for all arms either way): re-pin to an installed version (the incident fixes were tested
on 2.1.316 → re-run the e2e/H-tests), or reinstall 2.1.316. In both cases keep the pinned copy inside `agentic_EM/`
(e.g. `harness/local/claude/<ver>`, `EMGW_CLAUDE_BIN`) so updates can't remove it again.

## 5. 2026-11-23: blockers A and B resolved (PI decisions), new project P4, host-key fix
Working files, logs, backups: `tmp/p3_migration/` (backups in `backup/`), `tmp/claude_dl/`.

**Blocker B (Claude Code binary) — fixed.** PI: reinstall 2.1.316. Downloaded `claude-code-releases/2.1.316/linux-x64/claude`
from downloads.claude.ai, sha256 `fd13c700…d824` = release manifest, `--version` → 2.1.316. Stored at
`harness/local/claude/2.1.316` (outside the updater's reach); `local/sandbox-run` (default `CLAUDE_BIN`),
`local/observer-run` and `config/site.yaml` now point there. The PI's interactive CLI (2.1.330) untouched.

**Blocker A (P2 write-locked) — replaced by P4.** PI: don't repair P2; new project with the preprocessing results.
1. First try, P3 via `projects.create` + `jobs.import_job` of copies of J1–J6: UIDs kept, but v5.1.2's import rebuilt each
   main output with ONE result (J5 `exposures` 13 → 1; J3 `micrographs` 11 → 1) and dropped all input links → unusable.
   **P3 deleted** (PI-approved, `projects.delete`, folder removed). P2 re-checked afterwards: entry counts of J1–J6, J9 unchanged.
2. **P4 = attach of a prepared copy** (`projects.attach`), title "AgenticEM_processing - EMPIAR 10853, v2", folder
   `…/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2`: P2's project.json (new title/dir), workspaces.json
   (W1 preprocessing, W3 canary_ws only), job_manifest.json = J1–J6, J9; job folders with **metadata copied** and bulk data
   (`motioncorrected/`, `thumbnails/`, `ctfestimated/`, ~2.3 TB) **hardlinked** to P2 (no extra space; P2 files never
   written — they keep their timestamps). Result: import complete, 0 failed; UIDs, workspaces, lineage/inputs, every output
   result, event counts and J5/J6 datasets identical to P2 (`attach.log`). P4 accepts writes.
   CryoSPARC chose the UID (P4); the PI calls it the "new P3".
   **Known difference:** J3/J4 show `output_f16: True` (P2: False; job.json says false; files are float32, MRC mode 2) and
   new `random_seed` — the v5.1.2 attach re-applied defaults. Visible to agents in `cs job J3/J4` (identical in all arms).
   **PI decision open** (leave / try to set / hide).
3. Harness → P4 (backups in `backup/`): `config/site.yaml` (project_uid P4, project_dir), `k8s/pod-scripts/agent-exec`
   (project-dir allowlist), **agent-facing** `templates/TOOLS.md` (2 lines with the project folder path; `{PROJECT}` now
   renders P4). The J9 canary is kept as J9, so the `cs job J9` example stays true (the J9→J7 edit was not needed).
   Gateway restarted; `render_runs.py --out runs`: 9/9 OK, word counts unchanged, manifest `ab93b481…`.

**New blocker C (found and fixed): stale SSH host keys on the master.** First fixture job (P4 J10) failed: "Host key
verification failed". The master's `/opt/cryosparc/home/.ssh/known_hosts` (StrictHostKeyChecking accept-new) still had
keys of Astera's rebuild-era arm1/arm2/arm3/st1/st2 pods; a worker on a new software PVC has a new sshd key
(`/opt/cryosparc/ssh/`). Verified st1's new key via kubectl (= the offered fingerprint). PI-approved: backed up
(`backup/master_known_hosts.2026-11-23`), removed the 5 stale entries (one `ssh-keygen -R` each; ssh-keygen left
`known_hosts.old` on the master); Astera's own worker entries (lines 1–4) untouched. Harness: new `worker.trust_host_key`
called by `launcher.ensure_pod` after the pod is ready — reads the pod's host key through kubectl and replaces only that
host's entry if it differs (tested: "replaced", then "unchanged"; master → st1 SSH OK). Same for all arms.

**Test fixtures:** P4 W4 `setup_test` (st1 lane); J10 = the failed first attempt (left as a record).

**PI decisions 2026-11-23 (later):** J3/J4 `output_f16: True` in P4 — **leave it, noted** (files are float32; same for all arms).
**Daily kube re-login:** user timer `agentic-em-kube-relogin.timer` (unit files in `local/systemd/`, linked into
`~/.config/systemd/user` like the gateway/launcher) runs `local/bin/kube-relogin` every day at 10:00 America/New_York
(`Persistent=true`: runs at wake-up if the workstation slept through 10:00). It posts a desktop notification, opens the
GitHub/dex login in the browser (15-min window), then notifies "Renewed: …" or "PRISM login FAILED". The PI completes
the login; a missed day means `pod` commands fail from ~10:00 the next day until the PI runs `kube-relogin`.
Disable: `systemctl --user disable --now agentic-em-kube-relogin.timer`.
**Claude account for the runs (unchanged):** `~/.agentic_em_private/claude_oauth_token`, written 2026-11-02 from the
Davis Lab Team seat (site.yaml `claude_code.account`), NOT the PI's Astera claude.ai login. To bill the Astera account the
PI regenerates it with `claude setup-token` while logged into that account (in their own terminal, never via `!`).
**Claude account switched (2026-11-23, PI):** the PI ran `claude setup-token` with their Astera claude.ai account and stored it
with the new helper `local/bin/set-claude-token` (hidden input, backs up the old token as
`~/.agentic_em_private/claude_oauth_token.bak-<date>`, 600 perms, then one test request with the pinned 2.1.316 /
claude-opus-5-5 → **OK**). All runs, test runs and the observer now bill the Astera account; identical for all arms.
Revert: copy the `.bak-*` file over `claude_oauth_token`. The operator never saw the token.

## 6. Re-test on P4 / v5.1.2 / Astera account (2026-11-23 18:50–19:32 UTC) — PASS
| Test | Result | Evidence |
|---|---|---|
| Fixture pipeline in P4 W4 `setup_test` on lane st1 (`tmp/p3_migration/test_pipeline_p4.py`): J11 blob picker (150 mics) → J12 extract → J13 ab initio K2 → J14 hetero → J15 homo refine | **PASS** — first real GPU jobs on v5.1.2 (blob 1 min, extract 1.5, abinit 8.5, refinements ~10) | `test_pipeline_p4_run2.log`; `tmp/incident/test_fixture_jobs.json` now = P4 (P2 version in `backup/`) |
| `setup_tests/handin_unit.py` on the P4 fixtures | **PASS 8/8** | `tmp/p3_migration/handin_unit_p4.log` |
| End-to-end (`launch.sh --test` setup_test=arm2, incident prompts; KICKOFF/CONTINUE now name J14/J15, P2 versions in `backup/`) on the **Astera token** | **PASS**: bg shell (720 s) + specialist's 2 × 400 s all finished and reported; killed 0/0/0, no crash/swept restarts; incomplete hand-in rejected 19:29:23 → continuation 1 with the exact line; complete J15 hand-in accepted 19:31:33 → "DONE (hand-in check passed)"; st1 scaled to 0. H11: run_dir_sha256 `f65b931e…` = manifest | `tmp/test_archive/retest_p4_2026-11-23/` |
Note: the launcher stages CONTINUE.txt at the run's first start, so the corrected test CONTINUE was also written over the
staged copy (before continuation 1; test runs only). Afterwards: launcher disarmed, test state moved to the archive,
`render_runs.py --out runs` (9 real runs; manifest `bdd4c6bf…` — differs from `ab93b481…` only through the embedded
site.yaml account note; no run dir contains it).
Not re-run on P4 (unchanged code paths, optional): H3/H4/H5b/H8 context tests (`ctx_tests.sh`).
Leftovers (test only, don't affect arms): P4 W4 (J10 failed, J11–J15 fixtures); st1 StatefulSet at 0 pods + 2 PVCs;
P2 as a whole (read-only); `known_hosts.old` on the master; `tmp/p3_migration/attach_meta/` (no canary).
