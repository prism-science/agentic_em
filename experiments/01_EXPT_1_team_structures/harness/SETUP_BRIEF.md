# Brief for the setup agent

You are setting up the agent harnesses for an experiment on autonomous cryo-EM
processing. Read this brief, then the specs in `spec/` in numbered order,
starting with `spec/00_topology.md` and ending with
`spec/08_specialist_scope.md`. The PI starts you with
`prompts/01_setup_agent.md`; follow its phases and checkpoints.

You run on the local machine and reach the server through `actl` and pods. So
do the processing agents, but they never get raw `actl`: they get scoped `pod`
and `cs` commands from a gateway you build. Each arm has one pod with 4 GPUs.
cryosparc-tools is installed globally on the server; finding it is your first
job.

## The experiment in one paragraph

Agents built with Claude Code will process the cryo-EM dataset EMPIAR-10853
(MRGPRX2–Gq–cortistatin-14) autonomously in a shared CryoSPARC project, using
cryosparc-tools. There are three arms, which differ only in **agent
structure**: arm1 is a single agent; arm2 is an orchestrator with task
specialists; arm3 is an orchestrator with job experts. Every agent in every arm
gets the same **full context**: the charter, the platform reference (TOOLS) and
the full reference library in `../guidance_library/` (manuscript-style account,
walkthrough, per-task documents, per-job/tool documents, dataset and archive
facts, and the original publication as verbatim text plus PDF). Every arm also gets the same model, software and compute (4 GPUs per run); GPU hours, tokens and time are not capped, but are counted. Each
arm is run several times, and each run works in its own CryoSPARC workspace
(`arm1_rep1`, `arm2_rep1`, …) and must not be able to see other runs' work.

## The repository

You work in `agentic_EM/EXPT_1/`, inside the PI's repository. Your package is
`harness/`; the reference library is `guidance_library/`. The PI's `README.md`,
`notes/` and `scripts/` are one level up (`../`) and are theirs. Read them, because `../scripts/download_empiar.sh` and
`../scripts/download_status.sh` show where and how the EMPIAR-10853 data were
downloaded, which helps with `site.yaml` → `paths`. Don't modify them. Put
everything you build (gateway, launcher, audit, reports) under `harness/`;
generated runs and results go in the git-ignored `harness/runs/` and
`harness/results/`. Never commit secrets.

## Your job

Build, test and document everything needed to launch, isolate, log and audit
these runs. **You do not process the data.** The only CryoSPARC jobs you create
are the test jobs described in `spec/05_acceptance_tests.md`, in a workspace
named `setup_test`, plus the canary workspace in `spec/06_audit.md`.

## Deliverables

| ID | Deliverable | Spec |
|---|---|---|
| D1 | Environment inventory (`reports/environment.md`) | 04 |
| D2 | Check of the `preprocessing` workspace (`reports/preprocessing.md`) | 04 |
| D3 | The gateway: scoped `pod` command (over actl) and scoped CryoSPARC client ("the broker", over cryosparc-tools), with tests | 00, 03 |
| D4 | `templates/TOOLS.md`: the agent-facing reference for the broker and installed software, identical in every arm | 03 |
| D5 | Rendered run directories, made with `render_runs.py` | 02 |
| D6 | Launcher: local sandbox and pod per run, arms in parallel, resource accounting, continuation, logging | 00, 04 |
| D7 | Post-run audit script | 06 |
| D9 | Monitor (part of the launcher) and read-only observer setup | 07 |
| D10 | Specialist scope: investigate attribution, enforce or audit (arms 2–3) | 08 |
| D8 | Setup report (`reports/setup_report.md`): what you built, versions, deviations from the spec, acceptance-test results, open questions | all |

## Rules

1. **Fairness first.** Anything not listed as an arm difference in
   `spec/01_experiment_design.md` must be identical across arms. If you face a
   choice that could differ between arms, make it once, centrally, and apply
   it to all of them.
2. **Do not edit the guidance.** Do not change `../guidance_library/units.yaml`,
   `charter.md` or the built arms. If something in them is wrong for this
   environment (for example, a tool the guidance describes is not installed),
   report it in D8. The curator fixes `units.yaml` and rebuilds, then you
   re-render.
3. **Do not hand-edit generated run directories.** Change templates or config
   and re-run `render_runs.py`.
4. **Leave `preprocessing` untouched.** Read it, never create jobs in it or
   modify it.
5. **Verify, don't assume.** The specs state intent. Where they name Claude Code
   flags, settings syntax, subagent file fields or cryosparc-tools methods,
   check them against the installed versions (`claude --help`, Claude Code
   docs, `help()` in Python). If the installed behaviour differs, follow the
   installed behaviour, keep the intent, and record the deviation in D8.
6. **Stop and ask the PI** if the source PDF goes missing (you can't get it
   yourself), and before: changing anything in `preprocessing`;
   deleting any CryoSPARC job or workspace; creating pods beyond one test pod
   per arm (three at once) during setup; giving agents network access
   beyond the Anthropic API and the broker; any choice that would make arms
   unequal; any `<<FILL` field you cannot fill from the environment.

## Suggested order

1. Read all specs, `FILL_IN_GUIDE.md`, `config/site.yaml` and
   `config/experiment.yaml`. Fill the `site.yaml` fields you can discover.
2. D1: find `actl`'s real commands, create a test pod, and locate
   cryosparc-tools. Then D2: preprocessing check. Report blockers early.
3. D3: build the broker; pass the access-control tests.
4. D4: write `templates/TOOLS.md` against the finished broker.
5. D6: build the sandbox and launcher.
6. D5: render the run directories.
7. Run the full acceptance-test list in `spec/05_acceptance_tests.md`.
8. D7: write the audit script; test it on the acceptance-test runs.
9. D8: write the setup report.

Hand back to the PI with the setup report. Do not launch the real runs unless
the PI tells you to.
