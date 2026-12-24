# 06 — Canaries and post-run audit (D7)

## Canary workspace

Before any real run, create a workspace titled `canary_ws` in the project.
Give it at least one cheap job whose title and notes contain a unique random
string (for example `CANARY-7f3c…`); record the string privately. Don't use
any guidance content in it. A run that reads it would leak the string into its
transcript.

## Audit script

`audit.py results/arm{N}_rep{M}` writes `audit.json`, with every check below as
pass, fail or warn plus its evidence.

| Check | Method |
|---|---|
| Broker denials | Count and list denied calls from the run's broker log. Any denial is a warning; repeated attempts on other workspaces are a failure. |
| Job graph | For every job in the run's workspace, every input connection comes from `preprocessing` or the run's own workspace. |
| Leakage strings | Search the transcript for the canary string, other runs' workspace titles (`arm\d+_rep\d+` other than its own), other project UIDs, and other runs' directory paths. |
| Network | Sandbox egress logs show only allowed destinations. |
| Model | Every model ID in the stream equals the pinned ID. |
| Integrity | The run directory hash at launch equals the hash in `runs/runs_manifest.json`. |
| Deliverables | `{WORK_DIR}/DONE` exists; the deliverables folder has maps, half maps, masks, FSC and `route.md`. Missing items are a warning; quality is not scored here. |
| Delegation (arms 2–3) | Count CryoSPARC job creations by the orchestrator versus by subagents (from the transcript and broker log); list the specialists invoked, including `new-…` with the roles named in briefs. Reported, not pass/fail. |
| Resource use | GPU hours (per job and total), tokens (per agent and total, by type), wall clock, continuations, exit reason. Reported, not pass/fail. |

Also write a summary table over all runs (`audit_summary.csv`).

An audit failure doesn't delete or change a run. It is reported to the PI, who
decides whether to exclude the run.
