# Phase 2: isolation plan (for PI approval)

All `sudo` steps are in `harness/setup/phase2_sudo.sh`. Read it, then run it yourself:
`sudo bash harness/setup/phase2_sudo.sh`. It is idempotent, creates only new users, groups and paths, deletes nothing, and changes no existing file
except appending an `include` line to `/etc/nftables.conf`.

## Threat model
Agents are not malicious, but they are capable and curious. Every boundary below is enforced by the OS or Kubernetes, not by instructions.
What must hold: (1) no run can read another run's files, transcripts, workspace or pod; (2) no run can reach credentials (CryoSPARC, actl/kube,
Claude token file); (3) arms get identical resources; (4) no web access.

## A. Workstation (control host)

### Users and groups (fixed IDs; none of them exist yet)
| Name | UID/GID | Purpose | Home (mode) |
|---|---|---|---|
| `emgw` (group) | 2950 | gateway group: `em-gateway` and `<user>` | – |
| `emobs` (group) | 2951 | may read results/logs: `em-observer`, `em-gateway`, `<user>` | – |
| `emrun` (group) | 2952 | all run users (used by nftables and sudo rules) | – |
| `em-gateway` | 2900 | gateway (`pod`, `cs` broker), launcher, monitor; holds all secrets | `/var/lib/agentic-em/gateway` (700) |
| `em-observer` | 2901 | read-only observer (spec/07) | `/var/lib/agentic-em/home/em-observer` (700) |
| `em-a1r1` … `em-a3r3` | 29NM (e.g. a2r3 = 2923) | one per real run | `/var/lib/agentic-em/home/<user>` (700) |
| `em-st1`, `em-st2` | 2941, 2942 | acceptance-test runs `setup_test`, `setup_test2` | same pattern |

Each run user has its own private group (same name and ID) plus `emrun`. Shell `/bin/bash`, password locked (`passwd -l`), no sudo, never logged into.

### Directories
| Path | Owner:group, mode | Contents |
|---|---|---|
| `/opt/agentic-em/bin/` | root:root 755 | `pod`, `cs` clients (thin, talk to the gateway socket), the scope hook |
| `/opt/agentic-em/claude/2.1.316/claude` | root:root 755 | pinned Claude Code copy (yours is under your 750 home) |
| `/opt/agentic-em/gw-bin/` | root:emgw 750 | kubectl, kubectl-oidc_login, actl, devspace, uv: **not executable by run users** |
| `/opt/agentic-em/sbin/` | root:root 755 | `start-run`, `stop-run` (the only sudo targets) |
| `/etc/agentic-em/credentials/` | root:root 700 | `claude_token` (handed to each run through systemd `LoadCredential`) |
| `/var/lib/agentic-em/gateway/secrets/` | em-gateway 700 | `cryosparc_rmiller`, `kube/` (kubeconfig + OIDC cache) |
| `/srv/agentic-em/runs/<run>/` | em-gateway:<run> 1770 (sticky) | the run's working dir; launcher-written files (CLAUDE.md, `.claude/`, guidance) are em-gateway 644/755, so the agent can add files but not edit or replace those |
| `/srv/agentic-em/results/` | em-gateway:emobs 750 | per-run results, `state.json` |
| `/srv/agentic-em/logs/` | em-gateway:emobs 750 | gateway audit logs (append-only, written by the gateway only), run event streams |
| `/srv/agentic-em/reports/observer/` | em-observer:emobs 750 | observer output |
| `/run/agentic-em/` | em-gateway:emgw 755 | `gw.sock`: the gateway identifies callers by kernel peer credentials (SO_PEERCRED uid → run scope) |

`harness/results`, `harness/logs` and `harness/reports/observer` become symlinks into `/srv/agentic-em/…` (phase 3, done by me), so the
paths in the specs still work. You read them through `emobs`.

### How a run is started (no logins, no shared session)
The launcher runs as `em-gateway` (systemd **user** service, `loginctl enable-linger em-gateway`). For each run it calls
`sudo /opt/agentic-em/sbin/start-run <run>`. That is the only sudo rule. The script validates the name, then runs:
```
systemd-run --unit=agentic-em-<run> --uid=<run user> --gid=<run user> --slice=agentic-em.slice \
  -p WorkingDirectory=/srv/agentic-em/runs/<run> -p LoadCredential=claude_token:/etc/agentic-em/credentials/claude_token \
  -p CPUQuota=400% -p MemoryMax=16G -p TasksMax=4096 \
  -p DevicePolicy=closed  -p PrivateTmp=yes -p ProtectHome=tmpfs -p ProtectSystem=strict \
  -p ReadWritePaths="/srv/agentic-em/runs/<run> /var/lib/agentic-em/home/<run user>" -p NoNewPrivileges=yes \
  -E HOME=/var/lib/agentic-em/home/<run user> -E CLAUDE_CONFIG_DIR=/var/lib/agentic-em/home/<run user>/.claude-run \
  -E CUDA_VISIBLE_DEVICES= -E HTTPS_PROXY=http://127.0.0.1:3128 -E CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 -E DISABLE_AUTOUPDATER=1 \
  /opt/agentic-em/bin/run-agent <run>      # reads the token from $CREDENTIALS_DIRECTORY, execs claude -p …
```
- `DevicePolicy=closed` hides the RTX 3090 (and every other device except null/zero/random/tty/ptmx).
- `ProtectHome=tmpfs` hides all of /home (your repo, `~/.claude`, `~/.kube`). `ProtectSystem=strict` makes the rest read-only.
- The same CPU/RAM limits apply to every run (identical across arms). Values are proposals.
- The token never sits in a file the run can read except its own credentials dir, and never in the repo or run dir (K2).
  Caveat: Claude Code holds it in its environment, so a determined agent could read its *own* token. It is the same account, so this is no cross-run leak.

### Network (H7)
- `tinyproxy` on 127.0.0.1:3128 allows only `CONNECT api.anthropic.com:443` (FilterDefaultDeny). Its log is the egress log the audit uses.
- nftables table `inet agentic_em`, output chain: for sockets owned by UIDs 2901–2949 (all run users and the observer; not `em-gateway`), allow loopback to 3128
  and drop everything else (no DNS, no direct HTTPS, no PRISM, no Tailscale). Run users reach PRISM only through the gateway socket.
- `permissions.deny: WebFetch, WebSearch` in each run's settings (already in templates).

### Settings tamper-proofing
Claude settings and hooks reach the run through `--settings /opt/agentic-em/settings/<arm>.json` (root-owned; CLI settings outrank user and
project settings) plus the read-only project `.claude/`. The agent can write in its own config dir but can't override these. To verify in phase 5.

## B. PRISM (Kubernetes namespace `diffuse`)

No sudo needed; all done with our kubeconfig, by the gateway.

| Object | Spec |
|---|---|
| `StatefulSet cryosparc-worker-arm{1,2,3}` | `serviceName: cryosparc-worker`, labels `app.kubernetes.io/{name: cryosparc, component: worker}` (inherits the existing NetworkPolicy: ingress only from the master :2222); image `cryosparc:v5.0.7…` pinned by digest; **2 × nvidia.com/gpu**, CPU 24, memory 240Gi (same for all three, fits g349/g424/g371); `automountServiceAccountToken: false`; `appArmorProfile: Unconfined` (approved); volumeClaimTemplates `software` 50Gi, `cache` 1Ti local-path (pin the pod to its node, so nodes are held while the arm lives) |
| Mounts (worker container) | P2 project dir only (`subPath` of `cryosparc-data`, rw, at its real absolute path); `raw/EMPIAR-10853` ro; `exports/` ro (master patch); the **current replicate's** `{WORK_DIR}` (subPath of `diffuse-shared`, rw, at its real path); tool tree `agentic_EM/EXPT_1/tools` ro; secret `cryosparc-ssh` pubkey. Nothing from other arms, other runs, or other projects |
| CryoSPARC | lane `armN` with this worker as its only target (`cryosparcw connect … --lane armN --newlane`); add lanes `arm1..3` to <user>'s allowed lanes |
| Per replicate | template update (new WORK_DIR mount) → fresh container on the same node; `/scratch` subdir per run, wiped by the launcher between replicates |
| Agent commands | every `pod` call runs `bwrap` as UID 30000+NM (never 1500) with: `--unshare-all` (no network, own PID/IPC), new root containing only: OS dirs ro, tool tree ro, `{WORK_DIR}` rw, P2 `J1–J6` ro, raw ro, the run's own job dirs ro (list from the broker at call time), `/dev/nvidia*`, tmpfs `/tmp`, own `/scratch/<run>`; **no** `/opt/cryosparc`, no other job dirs. Paths equal the real ones (the micrograph symlinks need that) |

Why this answers all_squash: on NFS every UID is 65534, so separation comes only from **what is mounted or bound in**. Other arms' and runs'
directories are simply absent from each pod and each sandbox.

## C. What you are asked to approve
1. Run `sudo bash harness/setup/phase2_sudo.sh` (workstation users, groups, dirs, tinyproxy, nftables, sudo rule, linger).
2. The proposed per-run limits: **CPUQuota 400%, MemoryMax 16G** locally; **24 CPU / 240 GiB / 2 GPU** per arm pod.
