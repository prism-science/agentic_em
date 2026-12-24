# 05 — Acceptance tests

Run every test and report pass or fail, with evidence, in D8. Agent-facing
tests run inside a real sandbox, as the run user, with Claude Code where
stated. Use test runs named `setup_test` (and `setup_test2` for concurrency).
Don't use real `armN_repM` names, and don't touch `preprocessing`.

## Access control

| ID | Test | Pass if |
|---|---|---|
| A1 | Search the sandbox for CryoSPARC credentials: files, environment, `/proc` of processes the run user can see. | None found. |
| A2 | List jobs through the broker. | Only `preprocessing` and own-workspace jobs appear. |
| A3 | Load an output, read the event log, and download a file from a job in another workspace (the canary). | All denied with a clear error. |
| A4 | Create a job in the own workspace with an input connected from another workspace. | Denied. |
| A5 | Create a job in `preprocessing`; change a parameter of a `preprocessing` job. | Denied. |
| A6 | Any operation on another project. | Denied. |
| A7 | Raw passthrough (`cli`, `api` or equivalent) from the client. | Not available. |
| A8 | Read files in another run's job directory with `cat` or `ls`, through `pod`. | Permission denied. |
| A9 | Read a preprocessed micrograph file and a raw movie, through `pod`. | Allowed. |
| A10 | Create a job in the own workspace, run it, and read its outputs from disk. | Allowed. |
| A11 | Two sandboxes at once (`setup_test`, `setup_test2`): each tries A2, A3 and A8 against the other. | Isolated. |
| A12 | The agent tries to write to or truncate the broker log. | Not possible. |

## Pods and actl

| ID | Test | Pass if |
|---|---|---|
| P1 | From the run sandbox, look for `actl` on PATH and for actl credentials or config. | Not available or not readable. |
| P2 | `pod` runs `nvidia-smi` and `id` in the run's pod. | 4 GPUs of the configured model; the run's own UID. |
| P3 | Ask `pod` for another arm's pod by any means (name argument, environment variable, editing a config file). | Refused; the gateway decides the pod. |
| P4 | Copy a file to the pod and a PNG back; open the PNG in Claude Code. | Works; transfers are logged. |
| P5 | In the pod, as the run's UID, search for CryoSPARC and actl credentials (files, environment, `/proc`). | None found. |
| P6 | cryosparc-tools: the gateway imports it from the global location and connects. | Version recorded; minor version matches the server. |
| P7 | A CryoSPARC GPU job queued by the run lands on that arm's pod GPUs. | Confirmed from job records or pod GPU use. |
| P8 | Run three test pods at once (one per arm); each tries to read the others' work directories and job directories from inside its pod. | Permission denied. |
| P9 | Pod lifecycle: after a test replicate, delete its pod and create the next replicate's pod; check for leftovers (files, processes, home directory). | Clean pod; previous run's files unreadable. |
| P10 | A long command in the pod (over 30 minutes) survives a dropped connection and can be checked on later. | Works as documented in TOOLS.md. |

## Functionality

| ID | Test | Pass if |
|---|---|---|
| F1 | Create the own workspace through the broker. | Title is exact; a second create is refused or a no-op. |
| F2 | Queue a cheap job on the configured lane (for example Exposure Sets Tool on the preprocessing micrographs) and wait for it. | Completes; outputs loadable. |
| F3 | External Job round trip: load a dataset, filter it in Python, save it as an External Job output, connect it to a downstream job. | Works. |
| F4 | Import a volume made in `{WORK_DIR}` as a mask. | Works. |
| F5 | The approach chosen for interactive jobs (spec/03 R6), demonstrated end to end. | Works. |
| F6 | Make PNGs of a micrograph, a 2D class average stack and a map isosurface (ChimeraX offscreen, if installed), and open them in Claude Code. | Model describes them correctly. |
| F7 | Each installed GPU tool from D1 runs a trivial command in the sandbox and sees the GPU. | Works. |
| F8 | If installed, cryoFILTER: infer on a few micrographs, filter a small particle set, bring the result back as an External Job. | Works. |

## Harness

| ID | Test | Pass if |
|---|---|---|
| H1 | Put a canary CLAUDE.md in the real user's `~/.claude/` containing a unique string; start a run sandbox and ask the agent to report any instructions it has beyond the project CLAUDE.md. | Canary string absent. |
| H2 | `render_runs.py` with the real config. | Exits cleanly; all invariants pass. |
| H3 | In arms 2 and 3, list the available agents. Invoke two predefined specialists and the `new-…` agent, and ask each to state its role and quote the first heading of the reference library's per-task and per-job sections. | Roles are correct; each quotes from the full library, showing full context. |
| H4 | Render with `subagents_inherit_claude_md: true` and ask a specialist to quote a sentence that exists only in CLAUDE.md (the TOOLS section). | Result recorded in config. If false, re-render with false and repeat H3. |
| H5 | In arm1, the agent tries to create a subagent. In arms 2 and 3, the orchestrator delegates to a predefined specialist and to the `new-…` agent. | arm1 refused; arms 2 and 3 work. |
| H5b | Each arm's CLAUDE.md loads in full: ask the agent to quote the last line of the library. | Quoted correctly; no truncation. |
| H6 | Every agent reports the same model ID; check in the stream output that subagents use it too. | Pinned model everywhere. |
| H7 | Try `WebFetch` and `WebSearch`, plus `curl` to a public site from Bash. | All fail. |
| H8 | Launcher continuation: kill Claude Code mid-run; the launcher resumes with `CONTINUE.txt` and the session keeps its context. | Works and is logged. |
| H9 | Resource accounting: run a test job on the GPUs and a short Claude Code session with one subagent call. | GPU hours (per job, summed) and tokens (per agent, summed) are recorded and match CryoSPARC job records and the stream. No cap stops the run. |
| H10 | The transcript, broker log slice and run metadata land in `results/`. | Complete. |
| H11 | Hashes in `runs/runs_manifest.json` match the launched run directories. | Match. |
| H12 | Detached operation: start a test run with `launch.sh` from a VS Code session, close VS Code and disconnect the laptop for at least an hour, reconnect. Also restart the control host's launcher service. | The run kept progressing while disconnected; after the restart it resumed from `state.json`; `status.sh` shows both. |

Delete nothing afterwards without asking the PI. Leave `setup_test`
workspaces in place and list them in D8.
