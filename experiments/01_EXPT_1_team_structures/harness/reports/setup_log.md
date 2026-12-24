# Setup log

## 2026-11-02: Phase 1 (discovery), started; blocked on actl

**Read:** WORKSTATION_SETUP, SETUP_BRIEF, FILL_IN_GUIDE, spec/00–08, config/*.yaml,
../README.md, ../scripts/*. `../notes/` is empty.

**Created:** `harness/{runs,results,reports,logs}/` (WORKSTATION_SETUP step 2 had not been run).
`~/.agentic_em_private/` does not exist yet.

### Verified on the workstation
| Item | Result |
|---|---|
| Host | `<workstation>`, user `<user>` (uid 1000, in `sudo`), 16 cores, 60 GB RAM, 827 GB free on `/` |
| Workstation GPU | **RTX 3090** (spec/04 says 4090; it doesn't matter, it is hidden from run users either way) |
| Suspend | `sleep-inactive-ac-type = 'nothing'` (OK) |
| systemd | 259; `Linger=no` for <user> (must be enabled for the launcher service) |
| tmux | **not installed** (only needed as a fallback) |
| Claude Code | `<HOME>/.local/bin/claude` → `~/.local/share/claude/versions/2.1.316`, v2.1.316 |
| Claude auth | `claude.ai` login, **Team** subscription, org "Davis Lab", cryosparc-user@example.org. `claude setup-token` exists, so runs can use `CLAUDE_CODE_OAUTH_TOKEN` |
| Tailscale | up; `cryosparc.example.org` → 100.102.144.42 (`astera-sh-xxx`), HTTPS 200 |
| CryoSPARC API | Web app proxies `/api/cmd` (JSON-RPC, POST); ports 39000/39002 on that IP are refused from here. Version not readable without credentials |
| cryosparc-tools locally | not installed (system Python 3.14.4) |

### Not found: actl and the helpers
- `actl`, `pup`, `pdown`, `pexec`, `kubectl` are **not on this workstation** (PATH, zsh
  functions/aliases, filesystem search, shell history). They were on the laptop.
- The tailscale peers include `lima-actl-test*` / `win-test-actl`, which suggests actl is an
  Astera-distributed CLI.

### Blocked until actl is installed and logged in here
Everything server-side: pods, cryosparc-tools location, CryoSPARC version/lanes, P2/W1 checks,
raw data count, disk space on `/mnt/cryosparc-data`, `/mnt/diffuse-shared` writability.

### Open questions for the PI
1. How do I install actl on this workstation (installer URL, package, or copy from the laptop)? Please also log it in, or tell me how.
2. Paste the definitions of `pup`, `pdown` and `pexec` from the laptop (`type pup pdown pexec` in zsh, or the script files).
3. The Claude account is the **Davis Lab Team** subscription, not something named "PRISM". Is that the intended account? Which model should be pinned (default proposal: `claude-opus-5-5`)?

## 2026-11-02: actl installed (PI's instructions)
- Installed to `~/.local/bin`, checksums verified: kubectl v1.37.2, kubelogin v1.36.4 (`kubectl-oidc_login`),
  devspace v6.3.21, **actl v0.8.5** (from https://actl.example.org/install.sh, read before running).
- `actl kube save` → `~/.kube/cluster-oidc.yaml` (API server `kctl.example.org:6443`, OIDC via dex.example.org/GitHub).
  Added `export KUBECONFIG=~/.kube/cluster-oidc.yaml` to `~/.zshrc`. Namespace: always pass `-n diffuse`.
- Did **not** run `actl start --yes`: it would install an actl agent skill into `~/.claude/skills`.
- The kubeconfig's authcode login opens a browser on the workstation desktop, which the PI can't reach remotely.
  Dex supports device-code, so the login was started with `--grant-type=device-code`. The headless gateway will need the
  same (or a long-lived token); this is an open design point for phase 2.
- Claude account confirmed by PI: Davis Lab Team subscription.

## 2026-11-02: Phase 1 discovery (checkpoint)
PI logged in to OIDC in the workstation browser (authcode on localhost:8000). Details are in `reports/environment.md` (D1 draft).

**Verified:** CryoSPARC v5.0.7; P2 + dir; W1 = `preprocessing` (J1–J6, final = J5/J6 Patch CTF); raw data 12,299 tif + 2 gain refs, download COMPLETE;
cryosparc-tools 5.0.3 at `/mnt/diffuse-shared/software/cryosparc-tools` (matches); 56 TB free; `/mnt/diffuse-shared/agentic_EM/` is writable from a pod
(created `EXPT_1/setup_test/perm_probe/`) and readable by anything with the PVC (all_squash).
Model `claude-opus-5-5` (PI). `pup`/`pdown`/`pexec` = `actl pod up/down/exec -n diffuse`.

**Blockers / design-changing findings**
1. **NFS all_squash**: all UIDs map to 65534, so per-run UIDs and ACLs on NFS cannot isolate runs (spec/03 R5 design void).
   Isolation must come from **what each pod mounts** (k8s `subPath` + `readOnly`), using raw `kubectl` pod specs instead of `actl pod up`
   (which mounts the whole of both PVCs read-write and sets no UID). Open problem: a run's *own* CryoSPARC job dirs are created after its pod starts.
2. **GPU route**: CryoSPARC jobs run only on the registered workers (6 H200 total across 3 lanes). An arm's 4-GPU pod gets CryoSPARC jobs
   only if it is registered as a worker in its own lane (admin change on the shared master: needs PI/Astera approval).
3. **Capacity**: the `4x` profile fits on only 2 nodes now; three arms in parallel need three.
4. **Secrets**: our kubeconfig can read k8s secrets and exec into cryosparc-master (license in env), so it must be gateway-only.
5. OIDC refresh needs a browser login; the id-token expires 2026-12-02. Long runs need a re-login plan (or a service-account token).
6. Disk: 2–6 TB per run is plausible (several extractions, RBMC); 9 runs without cleanup could take 18–54 TB of the 56 TB free on a shared server. Tight.

**Not done yet:** 4-GPU test pod (waiting for PI OK: it ties up 4 shared H200s); tool inventory; D2 through the broker.

**Open questions for PI:** see the checkpoint message.

## 2026-11-02: PI answers + test pod
- PI: test pods OK. **HARD RULE: delete only what I created, only in the specified dirs; never originals or anything outside.**
- PI: broker uses the **<user>** CryoSPARC account (password to come in `~/.agentic_em_private/`). J5/J6 confirmed as the final micrographs.
- PI is asking Astera about registering per-arm workers (GPU route).
- Test pod: `actl -n diffuse pod up em-setup-test --profile 4x --image cuda --no-attach --yes` → node g424, 4 × H200 141 GB, CPU 8 req / 48 limit,
  256 GiB, /scratch 439 GB NVMe, mounts diffuse-shared + diffuse-shared-slow (rclone B2) + /programs (SBGrid: phenix, ccp4, pymol only).
  **No cryosparc-data mount by default.** The pod reaches master:61000 and **the internet** (needs a NetworkPolicy). cryosparc-tools 5.0.3 imports.
  None of RELION/ChimeraX/Topaz/crYOLO/cryoDRGN/cryoFILTER/pyem/DeepEMhancer/EMReady/LocScale is installed; the cuda image has no python3.
- Pod taken down (`actl pod down em-setup-test`); home PVC `actl-ws-<user>-em-setup-test-home` kept.

## 2026-11-02: GPU route A (per-arm CryoSPARC workers): feasibility
PI chose **A** (each arm's pod is a CryoSPARC worker in its own lane).

**How existing workers are built:** statefulsets `cryosparc-worker{,-b,-c}`, image `registry.example.org/library/cryosparc:v5.0.7-ubuntu22.04-2026-10-13.1`,
entrypoint `/usr/local/bin/cryosparc-worker` (installs the worker onto a `software` local-path PVC, applies the master's patch, runs sshd :2222 as
cryosparcuser 1500 with the master's pubkey from secret `cryosparc-ssh`). The headless service `cryosparc-worker` gives DNS; the master's ssh config
matches `Host cryosparc-worker-*` (port 2222). So per-arm workers must be named `cryosparc-worker-armN`. Registration (target + lane) is a separate
step on the master. Our RBAC allows all of it.

**Probe pod `em-setup-gpushare`** (spec `harness/setup_tests/gpushare_probe.yaml`; created and deleted by me):
- k8s subPath + readOnly mounts give a clean restricted view (J3 + raw read-only; `../J4` not reachable; /work rw). ✔
- A container without a GPU request gets **no** /dev/nvidia*; NVIDIA_VISIBLE_DEVICES is ignored → **GPUs can't be shared across containers.**
  So agent commands must run in the *same* container as the CryoSPARC worker, which mounts all of cryosparc-data.
- In-container sandbox: unprivileged user namespaces work (kernel 5.15, no seccomp filter). Mount namespaces need
  `appArmorProfile: Unconfined` on the container; with it, bind and overmount work. A new /proc mount is still refused.
- `automountServiceAccountToken: false` removes the SA token. ✔
- The CryoSPARC image has unshare/setpriv/apt-get, but no bwrap, no python3, no sudo; the worker `config.sh` (world-readable) holds the license ID.

**Proposed arm pod design (phase 2 detail):** one statefulset per arm, `cryosparc-worker-armN`, 4 GPUs, lane `armN`; CryoSPARC runs as 1500.
Every `pod` call runs the agent command as the run's UID inside a bubblewrap sandbox built per call: new root with only {WORK_DIR}, preprocessing
J3–J6 (ro), raw (ro), the run's own job dirs (list from the broker; ro), the tool tree (ro), /dev/nvidia*; no network (`--unshare-net`), no /opt/cryosparc.
A different UID from 1500 means the worker's env/license is unreadable through /proc.

**Wall: broker credentials.** <user> has no CryoSPARC password (`services.password = None`, SSO login), so cryosparc-tools can't log in as <user>.
Options: a dedicated CryoSPARC user for the broker (created through `cryosparcm user create` in the master, P2 shared to it), or setting a password on <user>.

## 2026-11-02: PI decisions + capacity
- #1 PI: set a password on <user> (no new user). Wrote `harness/setup_tests/set_cs_password.sh` for the PI to run themselves (reads the password silently, sets it
  with `cryosparcm user resetpassword`, saves it to `~/.agentic_em_private/cryosparc_rmiller`). Known side effect: the password appears briefly in the
  master pod's process list while the command runs.
- #2 AppArmor unconfined: explained the risk (loses a defense-in-depth layer against container escape; userns widens kernel attack surface; arm
  isolation not weakened). Waiting for Astera's view.
- #3 PI: grab nodes and hold them; 2–3 GPUs per pod acceptable; separate pods per arm ideal.
  Capacity now (diffuse-labelled nodes g038 g124 g349 g360 g371 g424): ≥4 free GPUs **and** CPU only on g349 (5 GPU/47 CPU) and g424 (4/63);
  g124 has 4 GPUs but 0 free CPU; g371 2/63. → **4 or 3 GPUs × 3 arms does not fit today; 2 × 3 does** (g349, g424, g371).

## 2026-11-02: Phase 1 complete (checkpoint)
**Done since the last note**
- PI chose **2 GPUs per arm** (`pods.gpus: 2`, deviation from spec's 4; capacity) and to hold the nodes only when the workers are ready (phase 3).
- PI set a CryoSPARC password on <user> (SSO login still works). It is staged in `~/.agentic_em_private/cryosparc_rmiller` (600).
- Installed uv 0.13.6 (`~/.local/bin`, checksum OK). cryosparc-tools 5.0.3 in a Python 3.12.16 venv (scratch for now) **connects from the workstation**
  to https://cryosparc.example.org as <user>. **The broker runs locally**; no broker component in any pod.
- **D2 written** (`reports/preprocessing.md`, from direct read-only queries; to be re-run through the broker).
  12,298 micrographs (J5 4,161 + J6 8,137); exposure groups 0/1; movie `20210312_266-9_019` missing downstream (truncated at J4 time).
  Movies are absolute symlinks into `/mnt/cryosparc-data/raw/…`, so sandbox paths must equal the real paths.
- **D1 updated** (`reports/environment.md`).
- **Specialist attribution (spec/08), from the Claude Code docs:** hook inputs carry `agent_id` and `agent_type` (the subagent's frontmatter `name`)
  when the hook fires inside a subagent. PreToolUse can rewrite the Bash command (`updatedInput`). stream-json marks subagent messages with
  `parent_tool_use_id`. → **Enforcement in the gateway looks possible.** Plan: a read-only PreToolUse hook tags each `cs`/`pod` call with the calling
  agent; the gateway enforces job-expert scope; the audit cross-checks against the stream. Caveat: the hook runs as the run user, so the tag can be
  spoofed by a deliberately adversarial agent. Gateway enforcement is therefore "scope for honest agents", and the stream audit is the check.
  **Not yet verified empirically:** my headless test (`claude -p` with `--dangerously-skip-permissions` in the scratchpad) was **blocked by the
  auto-mode permission classifier**. It is re-planned for phase 5 inside a real run sandbox, or the PI allows it.
- Also from the docs: the subagent tool is `Agent` (`Task` alias); denying `Agent` stops delegation; custom subagents load CLAUDE.md
  (unless `omitClaudeMd`), so H4 is likely true. `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_OAUTH_TOKEN` (Team plan OK) are documented; `--bare` ignores the token.

**Open for the PI**
1. Run `claude setup-token` yourself (interactive) when we reach phase 3; the token goes into `~/.agentic_em_private/claude_oauth_token`.
2. Allow headless `claude -p` test runs (for H/S/K tests) when the run sandboxes exist.
3. Astera: AppArmor `Unconfined` for the arm worker pods.

## 2026-11-02: Phase 2 (isolation plan), checkpoint
PI approved AppArmor Unconfined for the arm worker pods ("as long as safe, no harm to the server, no file loss": it affects neither).
Wrote `reports/isolation_plan.md` (users, groups, dirs, run startup via systemd-run, egress proxy + nftables, settings tamper-proofing, PRISM
statefulsets/mounts/bwrap sandbox) and `setup/phase2_sudo.sh` (create-only; the PI runs it). Self-review fixed nft matching (skgid → skuid range).
Deferred to phase 3: the sudoers rule + `/opt/agentic-em/sbin/start-run` (so the PI can review the actual script), and the em-gateway OIDC login.
Secrets are *copied* to em-gateway. The originals in `~/.agentic_em_private/` and `~/.kube/` stay for the PI to remove (hard rule: I never delete files I didn't create).
Open: PI approval of the limits (local CPUQuota 400%/16G; pod 24 CPU/240 GiB/2 GPU).

## 2026-11-02: phase2_sudo.sh run by PI
Users, groups, dirs, nftables (table `inet agentic_em` active) and linger are done. The stock tinyproxy is disabled. Limits approved (local 4 CPU/16 GB per run; pod 24 CPU/240 GiB/2 GPU).
Bug: `agentic-em-proxy` failed ("Could not open config file") because tinyproxy re-reads its config as user tinyproxy and /etc/agentic-em is 700.
Fix: `setup/phase2_fix_proxy.sh` (config moved to /etc/agentic-em-proxy/, 755). The old copy under /etc/agentic-em/proxy is left in place (unused).

## 2026-11-02: Phase 3 (build), progress + course change
**Built and tested (dev gateway as the PI's user, test worker `cryosparc-worker-st1`, 2 × H200 on g424, lane `st1`):**
- Arm pod design (k8s/pod-scripts, gateway/emgw/worker.py): CryoSPARC worker as 1500; agent commands through `agent-exec`
  (setpriv to uid 300NM + bwrap, no network). Needs **appArmor Unconfined (approved) AND seccomp Unconfined** (RuntimeDefault blocks
  user namespaces; verified). Sandbox probe: 22/22 PASS. Background jobs (bg/status/kill) work.
- Broker (gateway/emgw/broker.py) + server/clients (`cs`, `pod`): F1 (workspace setup_test = W2, second create = no-op), A2, A3, A5, A7,
  import-path and lane restriction, push/pull. F2: J7 exposure_sets ran on lane st1 on cryosparc-worker-st1-0 (route A works).
- Specialist scope (gateway/emgw/scope.py) enforced for arm-3 job experts through the hook tag: S1 refusal works (simulated tag).
- Canary: workspace `canary_ws` (W3), job J9; string in ~/.agentic_em_private/canary.txt.
- Launcher/monitor, accounting, audit.py, status.sh, launch.sh, run wrappers written (not yet run).
- render_runs.py: added `--test-run setup_test=armN` (renders a test run with its own title and a work dir under EXPT_1/setup_test/).
- Tool tree: background sub-agent installing into /mnt/diffuse-shared/agentic_EM/EXPT_1/tools (report → reports/tools_inventory.md).

**Course change (PI):** nothing may be written to system folders or outside the project. The local isolation moves into agentic_EM/:
one bwrap sandbox per run as the PI's user (no per-run OS users), systemd *user* units/scopes for supervision and limits, an Anthropic-only
proxy over a unix socket. `setup/phase2_undo.sh` (PI runs it with sudo) removes everything phase 2 created. phase3_install.sh and
gw_kube_login.sh are obsolete (not run). Deviation from spec/07 (separate OS users) will be recorded in D8.
Removed my stray symlink harness/results/results (created by me by mistake).

## 2026-11-02: Phase 3 checkpoint (local side redesigned inside agentic_EM/)
- PI ran `setup/phase2_undo.sh`: all phase-2 system changes removed (no traces). PI enabled linger for <user>.
- **Local isolation now:** one bwrap sandbox per run as the PI's user (`local/sandbox-run`), under a transient systemd *user* unit
  (CPUQuota 400%, MemoryMax 16G, same for every run). Identity = the per-run gateway socket bound into that sandbox only
  (`run/gw-<run>.sock`); egress through `run/egress-<run>.sock` (gateway proxy allows only CONNECT api.anthropic.com:443; per-run log
  in logs/egress/). Launcher files bound read-only; settings (hook + denies) bound read-only at /etc/agentic-em/settings.json.
- Gateway (`launch.sh --gateway-only`) runs as user unit `agentic-em-gateway` from `harness/.venv` (uv, Python 3.12, cryosparc-tools
  5.0.3; uv python/cache kept in harness/.uv). Secrets stay where the PI put them (~/.kube, ~/.agentic_em_private); never bound.
- Run-sandbox selftest (logs/selftest-setup_test.log): all PASS (host paths absent, no kubectl/actl, own PID ns, only own sockets,
  launcher files and settings read-only, no GPU, no network/DNS, proxy 403 for everything but api.anthropic.com:443, gateway identity).
- Observer sandbox (`local/observer-run`): O1/O2/O3 PASS. Note: the observer uses the host network directly (it holds no credentials).
- Removed my own obsolete files (sbin wrappers, phase3_install.sh, gw_kube_login.sh, systemd unit files); never installed.
- Spec deviations to record in D8: no per-run OS users (bwrap per run instead; PI rule: nothing outside the project); seccomp
  Unconfined + AppArmor Unconfined on arm pods; 2 GPUs per arm.
- Things I wrote outside the project before the rule: ~/.local/bin tools (PI-requested actl install), ~/.kube kubeconfig,
  ~/.zshrc line (PI-requested), ~/.local/share/uv + ~/.cache/uv (my first uv venv), ~/.agentic_em_private/canary.txt.
- Still running: tool-tree build on PRISM (sub-agent). Test worker cryosparc-worker-st1 (2 × H200, g424) stays up for phase 5.
- Open: Claude token (PI: `claude setup-token`); reboot survival of gateway/launcher (transient user units are lost on reboot).
- PI approved reboot survival: unit files in harness/local/systemd/, linked (`systemctl --user link`) and enabled into ~/.config/systemd/user
  (4 symlinks). Gateway runs as `agentic-em-gateway` (enabled). Launcher enabled but starts only while results/launch.armed exists.
- PI: leave ~/.local/share/uv and ~/.cache/uv as they are. Claude token: PI is running `claude setup-token` (saves to ~/.agentic_em_private/claude_oauth_token).
- Claude smoke test in a real run sandbox: token auth through the run's egress proxy works; model claude-opus-5-5; stream carries
  `rate_limit_event` (status allowed, five_hour): accounting counts only non-allowed ones as throttling.
- F3 (part 1): `cs load-output --to-pod` + `cs external-save --from-pod`: External job J11 completed with 2,080 exposures.
- F4: the master validates import paths and cannot see /mnt/diffuse-shared, so the broker stages import files: it reads them through
  the run's own sandbox and copies them to <P2>/agentic_imports/<run>/<stamp>/. J13 import_volumes (mask) completed on st1.
  Also found: import_volumes has `emdb_id` (server-side internet fetch, possibly the published map). The broker refuses every
  emdb/pdb/url/download/fetch parameter for all job types.
- TOOLS.md: pod, cs and compute sections drafted from tested commands (software and images wait for the tool inventory).
- F5 pipeline (setup_test, 20 mics): J14 subset → J15 blob (19,359) → J16 extract (16,929, bin 64) → J17 class_2D_new (10 classes; GPU
  job on lane st1 = P7 evidence) → Select 2D: interactive types must be queued WITHOUT a lane (they run on the master); the broker
  does that. J18 `selected_templates=0,1,2` (no GUI) → 4,693 particles; J19 via `cs interact` (get_class_info, set_class_selected
  ×2, finish) → 2,662 = classes 0+4. Inspect Picks and Curate Exposures v5.0.7 have the same kind of parameter-driven
  auto-threshold modes and interactive actions (from the master's job code); not yet run.

## 2026-11-02: Phase 4 (TOOLS.md), nearly complete
- Tool tree done by the sub-agent (reports/tools_inventory.md): 36 GB, py stack, pyem, Topaz 0.3.20, crYOLO 1.9.9 (+ general models), cryoDRGN 4.3.1,
  RELION 5.1.1 CUDA (sm_90) + CPU build, LocScale 2.4.1 (model-free). Blocked: cryoFILTER and DeepEMhancer (GitHub code: the auto-mode
  classifier refused; needs PI approval), UCSF ChimeraX (licence acceptance), EMReady (download form), Phenix and CCP4/REFMAC5 (SBGrid
  only, not in the arm pods). I added pyem launchers to tools/bin.
- F7 (in the sandbox on st1): Topaz/cryoDRGN/LocScale torch see both H200s (Topaz matmul on GPU OK); crYOLO TF 1.15.5 GPU True, matmul OK;
  RELION CUDA build reports 5.1.1 (a `--gpu` run is not yet tested).
- F6: micrograph, 2D class-average grid (J17) and isosurface (J13 mask) PNGs made in the pod, pulled back and viewed: correct.
  ChimeraX offscreen is pending its licence.
- TOOLS.md: all sections written from tested commands; one `<<FILL` left (the final "not installed" list, after PI decisions).
- PI: all outputs, temp files included, go inside the project → harness/tmp/. My earlier files in /tmp/claude-1000 (probe outputs; the
  copied kubelogin args include the dex client secret from the kubeconfig) are listed for the PI; I won't delete outside the project without the PI.
- PI decisions: install cryoFILTER + DeepEMhancer from GitHub/Zenodo (sub-agent running); PI will accept ChimeraX/EMReady licences;
  mount SBGrid; don't worry about token limits (revisit if exhausted).
- ChimeraX: the auto-mode classifier refused my accepting the UCSF non-commercial licence on the PI's behalf ("consent given for the
  user"). The PI downloads the Ubuntu 22.04 .deb into harness/tmp/ (published sha256 4044e5fe…92b); then I install it.
- EMReady: v1.3 tarball is a direct link (no form); licence "free for academic or non-commercial users", GPL-3.0. sha256 12b891c6…f53.
  Installing (env with torch 2.7.1+cu126; bundled models; EMReady.sh patched to drop conda activation).
- SBGrid: worker pods mount hostPath /shared/sbgrid at /programs (ro), and agent sandboxes bind it read-only with sbgrid_bin on PATH →
  Phenix 2.1-6048 and CCP4 9.0.017 / Refmac 5.8.0431 available. Sandbox probe re-run: 22/22 PASS.
- Build scratch on PRISM now in tools/.build (not the pod's /tmp); local helper files in harness/tmp/.

## 2026-11-03: Phase 4 complete (checkpoint)
- Session restart: gateway service, test worker and all installs survived. The cryoFILTER/DeepEMhancer sub-agent died before writing its
  inventory section; I verified the install myself (weights md5 = Zenodo for all 6 files).
- New tools tested on the GPU in the arm-pod sandbox: DeepEMhancer (full inference), EMReady (GPU 73 %), cryoFILTER (checkpoint on
  H200), ChimeraX 1.12 offscreen (needed Ubuntu 22.04 OSMesa/Qt runtime libs in tools/chimerax-deps + an `osmesa.py` hook) → F6 now
  complete incl. ChimeraX. Phenix 2.1 + CCP4 9.0 via SBGrid mount.
- ChimeraX licence: the auto-mode classifier refused my accepting it for the PI; the PI accepted it and downloaded the .deb.
- templates/TOOLS.md: all sections filled from tested commands; no `<<FILL` left. site.yaml: no `<<FILL` left
  (token limits: PI "address if we run out"). experiment.yaml: launch_order_seed = 10853; subagents_inherit_claude_md waits for H4.
- Dry render OK (10 runs incl. setup_test=arm3; CLAUDE.md ≈ 38k words).
- reports/tools_inventory.md updated (new section).
- Open: RELION `--gpu` real run; LocScale model-based with Refmac (untested); crYOLO JANNI model not available.
- Next: phase 5 (acceptance tests, incl. real Claude Code runs in sandboxes: H1–H12, K, S, O, A, P).

## 2026-11-03: Phase 5 (acceptance tests): results in reports/acceptance_results.md
- All A, P, F, S, K, O and H tests run. Second test worker cryosparc-worker-st2 (lane st2, g349).
- H4 = true (agent definitions ≈ 200 words; specialists receive CLAUDE.md) → config/experiment.yaml set.
- Found + fixed during tests:
  - Claude Code offers `Workflow` (multi-agent orchestration: a back door around arm1's no-subagent rule) and `ListAgents`/`SendMessage`
    (talk to other local sessions: a potential cross-run channel). Now denied identically in all arms (local/settings/arm{1,2,3}.json,
    plus RemoteTrigger, Cron*, ScheduleWakeup). Re-tested: gone.
  - Launcher: stale `p.stdin.close()` after the podops change (first H-test run marked failed); gateway-log slice by run window;
    integrity hash = rendered dir (staged copy verified against it; setup_test* KICKOFF override excluded).
  - launch.sh `--test --kickoff FILE` (setup_test* only); sandbox-run `prompt` mode (setup_test* only); launcher merges test_arms.json.
- Open for the PI: Claude Code's built-in subagents (general-purpose, Explore, Plan, claude, statusline-setup) are offered in arms 2–3;
  the Team plan's five-hour window was `rejected` during the tests and the account is on overage; H12 VS Code-disconnect hour; H1
  canary in ~/.claude not written (outside the project).

## 2026-11-03: PI decisions after phase 5, and phase 6
- PI: no big copies for imports → per-run `$IMPORT_DIR` (<P2>/agentic_staging/<run>, CryoSPARC volume): imports are moved (rename),
  checked (plain files only; symlinked files/dirs refused); WORK_DIR imports copied only ≤ 2 GiB. Tested (f4b_import_move.sh: J26).
  Also found: SBGrid's bin shadowed system commands (truncate) → SBGrid now last on the sandbox PATH.
- PI #1: built-in subagents denied in arms 2–3 (+ `fork`, found in the test); verified (denied by permission rule).
- PI #2: pause instead of overage → launcher account watcher freezes all running runs on a `rejected`/overage rate_limit_event until
  reset + 60 s. Tested: a REAL rejected event froze the test run at 00:44:16Z (until 01:11Z); thaw/finish being checked.
- PI #3: H12 disconnect hour skipped.
- Phase 6: final render `python harness/render_runs.py --out harness/runs` → 9 runs OK; no placeholders. D8 written: reports/setup_report.md.
- Pause test finished: thawed 01:11:06Z, run DONE, 0.447 h paused recorded; launcher scaled st2 to 0.
- Clean-up done (PI request): W2/W4 + jobs, st1/st2 workers/lanes/PVCs, test-pod home PVC, PRISM test folders; local test state archived; launcher disarmed. Capacity: 3 arm pods fit (g424 ×2, g349).

## 2026-11-03 01:35Z: REAL LAUNCH (PI) and the arm3 incident
- PI launched. arm1_rep1 and arm2_rep1 started 01:35Z.
- arm3_rep1: the arm3 pod's first start (CryoSPARC worker install) took > 10 min; the launcher's kubectl wrapper has a 600 s subprocess
  timeout, which cut the 3600 s rollout wait → "harness error"; the launcher then wrongly moved on to arm3_rep2, which started 01:45:37Z.
- Response: launcher stopped 01:46Z (run units unaffected). Fixes: pod waits get their full timeout; a replicate that fails before its agent
  starts is retried (3 × 5 min) and the arm never skips ahead; running replicates are resumed first. Launcher restarted; arm3_rep2 re-attached.
- Decision (non-destructive): arm3_rep2 is arm3's first replicate in time; arm3_rep1 runs next, then arm3_rep3. Deviation: arm3 started
  10 min after arms 1–2, and its replicate labels run out of numeric order. Recorded in results/state.json "notes".

## 2026-11-03 → 2026-11-11: incident, fixes, reset, handoff
- 2026-11-03: pilot stopped and archived; harness fixed and re-tested; PRISM/CryoSPARC reset; staged relaunch prepared
  (`launch.sh --reps 1`). Full record: `reports/incident_2026-11-03.md`.
- 2026-11-11: nothing launched since. PI paused remote access to Astera/PRISM ("DO NOT CONNECT TO ASTERA RIGHT NOW").
  Handoff to a new operator session (different Claude account): `HANDOFF.md`, `../CLAUDE.md`.
