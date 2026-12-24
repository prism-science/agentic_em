# 03 — Scoped CryoSPARC access: the broker (D3) and TOOLS.md (D4)

## Why a broker

cryosparc-tools authenticates as a CryoSPARC user, and that user can see every
workspace in the project. CryoSPARC cannot restrict a user to particular
workspaces. The charter tells agents not to look at other workspaces, but
nothing would stop them. The PI requires that runs **cannot** see other runs'
work, so access has to be enforced outside the agent.

## Requirements

**R1 — No credentials within the agent's reach.** The CryoSPARC license ID,
user password, API tokens, the cryosparc-tools connection object and the
`actl` credentials never reach anything the agent can read, either in the local
sandbox or in its pod: files, environment variables or process memory under
the run's UIDs. Only the gateway holds them (spec/00), running as
`access.gateway_user`. If any broker component has to run inside a pod, it
runs as a different UID that the run's UID can't read or signal.

**R1b — Pod scope.** The `pod` command reaches only the pod of the current run.
It never accepts a pod name from the agent; the gateway derives it from the
run. Raw `actl` isn't on the agent's PATH and its credentials aren't readable.
Every `pod` call (command, file transfer) is logged like broker calls (R4).

**R2 — One scope per run.** Each broker instance (or session) is bound to one
project, one read-only workspace (`preprocessing`) and one read-write workspace
(the run's own, by title). The agent cannot change its scope.

**R3 — Allowed operations.** These are only allowed inside the scope.

| Area | Allowed |
|---|---|
| Workspace | Create the own workspace once, with exactly the assigned title. |
| Discovery | List jobs, with titles, types, status, parameters and output names, for allowed workspaces only. |
| Reading | Job info, parameters, status, event-log text, and event-log images or plots; load output datasets (`.cs`); download files from an allowed job's directory. |
| Creating | Create a job of any type in the own workspace; set parameters; connect inputs **only** from jobs in allowed workspaces; queue on the configured lane(s); wait; kill or clear own jobs. |
| Interactive jobs | Whatever the installed version allows through the API for interactive jobs such as Select 2D Classes, Inspect Picks and Manually Curate Exposures, in the own workspace. |
| External jobs | Create in the own workspace, add inputs from allowed jobs, save outputs. |
| Imports | Import volumes, masks, particles or other files from `{WORK_DIR}` into jobs in the own workspace. |

**Denied:** everything else. That includes other workspaces and projects,
writes to `preprocessing`, deleting projects or workspaces, moving or linking
jobs between workspaces, user or lane administration, and any raw passthrough
to `cs.cli`, `cs.api` or an equivalent unrestricted call.

Scope rule for jobs: a job is in scope if its workspace list intersects the
allowed workspaces. CryoSPARC jobs can belong to several workspaces; since the
agent cannot link jobs, the only shared jobs should be setup's. Confirm this.

**R4 — Audit log.** Every call is logged append-only, outside anything the
agent can write: timestamp, run, operation, arguments, decision (allow or
deny) and result summary.

**R5 — File-system scope.** The agent can read:
- the job directories of `preprocessing`, read-only;
- the raw movies, read-only, if they're reachable;
- its own job directories;
- its local run directory, and `{WORK_DIR}` on the server.

On the server, the agent's commands run in its pod as the run's own UID;
server-side permissions decide what that UID can read.

It cannot read other runs' job directories, run directories or work
directories. Copying the preprocessed micrographs (about 0.5 TB) is not an
option, because standalone tools such as cryoFILTER, Topaz, crYOLO and RELION
need to read them in place.

A workable design: give each run its own UID (locally and in the pod) and set
the project directory to `711`. Grant `preprocessing` job directories a read ACL for every
run user. The broker then adds a read ACL for the run's user to each job
directory it creates for that run. An equivalent design is fine if the
acceptance tests pass.

**R6 — Interactive jobs.** Agents can't click in the GUI. Find out what works
in the installed versions: driving interactive jobs through the API, or
filtering datasets in Python and saving them through an External Job. Make it
possible through the broker and document it in TOOLS.md. The guidance
mentions Manually Curate Exposures, Inspect Picks and Select 2D Classes.

**R7 — Third-party tools.** Tools that normally talk to CryoSPARC with
credentials (for example cryoFILTER's External Job mode) can't do that here.
They run on files, and their results come back through broker External Jobs or
imports. Test this once with cryoFILTER if it's installed.

**R8 — Seeing results.** Agents need to look at images: micrographs, 2D class
averages, map slices and isosurface renders, FSC and other plots. Make sure the
pod can make PNGs (Python with mrcfile, numpy and matplotlib; ChimeraX
offscreen rendering if ChimeraX is installed), that `pod` can copy them back to
the local run directory, and that Claude Code can open them there.

**R9 — Equal compute.** Each arm's pod has 4 GPUs of the same model and the
same CPU, RAM and scratch. CryoSPARC jobs from a run must run on that arm's
GPUs (spec/00 rule 6), for example with one lane per arm, so arms don't
compete for each other's GPUs and GPU hours are attributable. Record the
route in `site.yaml` → `pods.cryosparc_gpu_route`.

## Agent-facing interface

Provide a Python client (for example `import cs_scoped`) and, if useful, a CLI
(for example `csx`). Mirror cryosparc-tools names and semantics where possible,
such as `create_job`, `connect`, `set_param`, `queue`, `wait_for_done`,
`load_output`, `download_file` and `create_external_job`, so the model's
existing cryosparc-tools knowledge carries over. Denials must return a clear
error that names the rule, for example "job J123 is not in an allowed
workspace".

## TOOLS.md (D4)

`templates/TOOLS.md` already has its structure, the access rules, the GPU and
resource-use statements, and `{{site.yaml}}` values filled in automatically.
Fill its `<<FILL` sections (see `FILL_IN_GUIDE.md`). It is the only description
of the platform the agents get, and it's identical in every arm. Cover:
- how to use the broker client: setup, every operation with a short example,
  error behaviour;
- how interactive jobs and External Jobs work here (R6, R7);
- paths: the run directory, `{WORK_DIR}`, the read-only preprocessed
  micrographs and raw movies;
- the installed software and versions from D1, with launch commands (GPU
  tools, ChimeraX offscreen, Phenix, RELION and others);
- how to make and view images (R8);
- the lane(s) to queue on.

**Do not put processing advice in TOOLS.md:** no parameter suggestions, no
workflow, no dataset facts. Those belong in the guidance, which is controlled.
Placeholders `{PROJECT}`, `{WORKSPACE}` and `{WORK_DIR}` may be used; they are
filled in per run.
