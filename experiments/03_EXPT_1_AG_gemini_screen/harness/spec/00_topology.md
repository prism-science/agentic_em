# 00 — Topology: agents on the workstation, pods on PRISM via actl

"Local" in every spec means the PI's always-on Linux workstation (the control
host, spec/04). The server is PRISM.

Read this first. It describes where everything runs; the other specs build on it.

```
WORKSTATION (control host)                      PRISM (reached only via actl)
┌───────────────────────────────────────┐       ┌──────────────────────────────────┐
│ run sandbox (one per run, own user)   │       │ pod for arm N  (4 GPUs)          │
│   Claude Code + its subagents         │       │   runs as the run's own UID      │
│   run dir: CLAUDE.md, guidance/, …    │       │   {WORK_DIR}  (read-write)       │
│   tools on PATH:                      │       │   preprocessing data (read-only) │
│     pod  ──► gateway ─── actl ───────────────►│   cryosparc-tools (global)       │
│     cs   ──► gateway ─── broker ─────────────►│   ChimeraX, cryoFILTER, …        │
│                                       │       └───────────────┬──────────────────┘
│ gateway (privileged, NOT reachable by │                       │
│   the agent's user): holds actl and   │       ┌───────────────▼──────────────────┐
│   CryoSPARC credentials, logs all     │       │ CryoSPARC master, project {PROJECT}│
│   calls, enforces scope               │       │   preprocessing  │ armN_repM │ …  │
└───────────────────────────────────────┘       └──────────────────────────────────┘
```

## Rules

1. **Agents run locally.** Claude Code, its subagents, the run directory, the
   transcripts and the guidance all live on the local machine, in one sandbox
   per run.
2. **All server work goes through the agent's pod.** Each arm has one pod with
   4 GPUs (and whatever CPU, RAM and storage it needs, set in `site.yaml`).
   Agents run commands, read and write files, and launch GPU tools there.
3. **Agents never call `actl` directly.** `actl` can reach every pod, including
   other arms' pods. The agent gets two scoped commands, served by a
   **gateway** that the agent's user cannot read or modify:
   - `pod`: run a command in, and copy files to or from, *this run's* pod only.
     It is a thin wrapper over the matching `actl` operations.
   - `cs`: the scoped CryoSPARC client (the broker, spec/03), which uses
     cryosparc-tools on the agent's behalf.
   The gateway holds the actl and CryoSPARC credentials, checks every call
   against the run's scope, and appends it to the run's audit log.
4. **cryosparc-tools is installed globally on the server.** The setup agent
   finds it (spec/04, D1) and records its location and version in `site.yaml`.
   The broker uses it. Agents don't hold CryoSPARC credentials, so they don't
   use cryosparc-tools directly, even if they can import it in the pod.
5. **One pod per arm; replicates run one after another.** The three arms run
   at the same time, each in its own pod, so they share the same server
   conditions. Within an arm, replicate M+1 starts only after replicate M
   finishes, in a **freshly created pod** running as replicate M+1's UID. Then
   nothing carries over, and replicate M+1 can't read replicate M's files.
   (`site.yaml` → `pods.scope: arm`. If the PI prefers one pod per run,
   set `pods.scope: run` and keep the same rules.)
6. **GPU jobs launched by CryoSPARC must use the arm's 4 GPUs.** How depends on
   the server, for example registering each arm's pod as a CryoSPARC worker in
   its own lane. Record the mechanism in `site.yaml` → `pods.cryosparc_gpu_route`.
   Every arm must get the same GPU access, and GPU hours must be attributable
   to runs.

## What the setup agent has to discover (it can't be assumed)

- `actl`'s real subcommands for creating, deleting, listing, executing in and
  copying to and from pods, and how it authenticates (`actl --help`, the site
  documentation). Record them in D1 and `site.yaml` → `access`.
- The pod image or spec that gives 4 GPUs, the mounts (project data, work
  root) and the per-run UID.
- Where cryosparc-tools is installed and which version, plus whether its minor
  version matches the CryoSPARC server.
- How CryoSPARC jobs reach the arm's GPUs (rule 6).
- Whether the gateway reaches CryoSPARC directly from the local machine, or
  only through `actl` (for example a broker process inside a pod running as a
  privileged user the agent's UID can't touch). Either is fine if the
  acceptance tests in spec/05 pass.
