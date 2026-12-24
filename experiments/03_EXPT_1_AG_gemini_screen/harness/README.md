# Harness setup package — EMPIAR-10853 autonomy experiment

For the **setup agent** (a separate Claude Code agent) that builds the harnesses
the processing agents run in. Start with `SETUP_BRIEF.md`.

## Where this lives

This folder and `guidance_library/` sit side by side in `EXPT_1/` inside the PI's repository,
next to the PI's own files, which they don't change:

```
agentic_EM/
├── README.md            PI's
├── notes/               PI's
├── scripts/             PI's (download_empiar.sh, download_status.sh)
└── EXPT_1/              this experiment (later experiments: EXPT_2, …)
    ├── guidance_library/    the reference library: units, charter, sources (paper), build script
    └── harness/             this package: brief, specs, config, templates, render_runs.py
    ├── runs/            generated run directories (git-ignored)
    └── results/         transcripts, logs, deliverables (git-ignored)
```

Paths in this package are relative to `harness/`, so the library is
`../guidance_library/`. The whole repo is synced to the control host and the
pods; `render_runs.py`, the gateway and the launcher run on the control host
(spec/04, "Control host").

## Design

| Arm | Harness |
|---|---|
| arm1 | Single agent, subagents disabled |
| arm2 | Orchestrator + 15 task specialists + `new-task-specialist` |
| arm3 | Orchestrator + 29 job experts + `new-job-expert` |

**Every agent in every arm gets the same full context:** the charter, TOOLS
(the platform reference) and the full reference library: manuscript-style
account, walkthrough, per-task documents, per-job/tool documents, plus dataset
and archive facts (about 21,000 words), followed by the **original publication**
(Cao et al., Nature 2021) as verbatim extracted text, with its PDF on disk.
Arms differ only in agent structure.

## Contents

| Path | What it is |
|---|---|
| `WORKSTATION_SETUP.md` | **For the PI:** directories to create on the workstation and how to start the setup agent |
| `prompts/` | What the PI pastes into Claude Code: setup agent, resume, pre-launch check, observer |
| `spec/08_specialist_scope.md` | Keeping specialists to their task or job type: what they're told, enforcement if possible, audit |
| `spec/07_account_monitor_observer.md` | Three arms on one Claude account; deterministic monitor; read-only observer |
| `SETUP_BRIEF.md` | The setup agent's brief: deliverables D1–D8, rules, order of work |
| `spec/00_topology.md` | Where things run: local agents, one pod per arm (4 GPUs) via actl, gateway with scoped `pod` and `cs` commands |
| `spec/01_experiment_design.md` | Arms, full-context rule, what may and may not differ |
| `spec/02_run_directory.md` | Run-directory layout; how full context reaches subagents |
| `spec/03_cryosparc_access.md` | Scoped CryoSPARC access (broker over cryosparc-tools); TOOLS.md requirements |
| `spec/04_runtime.md` | Environment inventory, preprocessing check, sandbox, launcher, resource accounting |
| `spec/05_acceptance_tests.md` | Tests to pass before real runs |
| `spec/06_audit.md` | Canary workspace and post-run audit, including delegation metrics |
| `templates/` | Fixed texts: organisation notes, agent templates, KICKOFF, CONTINUE, settings, TOOLS.md skeleton |
| `FILL_IN_GUIDE.md` | **For the PI or the server LLM:** what to fill in and how to find each value |
| `config/site.yaml` | Server facts to fill in: CryoSPARC, cryosparc-tools (global, found by the setup agent), actl access, pods (4 GPUs each), paths, Claude Code, isolation |
| `config/experiment.yaml` | Experiment settings; no caps on GPU hours, tokens or time, everything counted |
| `render_runs.py` | Generates every run directory and enforces the invariants |
| `../guidance_library/` | Source of the reference library: units, charter, build script, built forms |

Test without a finished setup: `python render_runs.py --out runs_dry --dry-run`
(never launch dry-run output).

## Decisions taken in this package (PI may override)

- **arm1 cannot create subagents.** Otherwise the single agent could turn
  itself into an orchestrator.
- **Orchestrators delegate job creation and running** but may inspect results.
  This is an instruction, not enforced; the audit measures it.
- **Agents run locally and never get raw `actl`.** A gateway gives each run
  scoped `pod` and `cs` commands for its own pod and workspace only. One pod per
  arm (4 GPUs); arms in parallel, replicates sequential in fresh pods.
- **Agents never hold CryoSPARC credentials.** cryosparc-tools runs behind a
  scoped broker, because CryoSPARC can't restrict a user to particular
  workspaces.
- **No web access in any arm**, and a **fresh Claude Code configuration** per run.

## Open for the PI

**The paper is included.** `../guidance_library/sources/` holds the PI-supplied
PDF of Cao et al. 2021 and its extracted text, with labelled transcriptions of
Extended Data Table 1 and the Fig. 3 flow charts. The article is not openly
licensed, so don't distribute this package outside the collaboration. Each
agent's context is now about 35,000 words (roughly 47,000 tokens).

Fill the `<<FILL` fields in `config/site.yaml`, `config/experiment.yaml` and
`templates/TOOLS.md` (see `FILL_IN_GUIDE.md`). Already decided: 4 GPUs per
pod per arm; GPU hours, tokens and time uncapped but counted. Replicates default to 3.
