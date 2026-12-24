# PROTOCOL.md — running EXPT_1_AG

Assumes you are on the PI's workstation, with kube access, CryoSPARC (`P4`), and `agy`
CLI (`1.5.25`) already provisioned. Everything below runs from `EXPT_1_AG/`.

---

## 0. Before anything

- Read `BRIEF.md` and `instructions_to_start.md`.
- Confirm with the PI: model (`gemini-4-neon-high`), replicates (`--reps 1` first, then
  decide on `--reps 3`), and that cluster GPUs are free.
- Keep `DEVIATIONS.md` up to date before launching.

---

## 1. Isolation from other experiments — verify it

`EXPT_1_AG` shares the cluster and CryoSPARC project `P4` with prior experiments, so its
pods, lanes, workspaces, sandbox UIDs, work dirs, and systemd units are all distinct:

| resource | **EXPT_1_AG** |
|---|---|
| lane | `ag_arm1`, `ag_arm2`, `ag_arm3` (tests: `ag_st1`, `ag_st2`) |
| pod | `cryosparc-worker-agarm{1,2,3}-0` |
| workspace | `ag_arm{1,2,3}_rep{1..3}` |
| sandbox UID | `32NM` (`32011`..`32033`, tests `32041`..`32042`) |
| work root | `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs` |
| systemd units | `agentic-em-ag-gateway`, `agentic-em-ag-launcher`, `agentic-em-ag-<run>-<n>` |

Verify:

```bash
cd EXPT_1_AG/harness/gateway
python3 -c "from emgw import registry as R; r=R.run('arm1_rep1');
            print(r.sandbox_uid, r.lane, r.pod, r.workspace_title, r.work_dir)"
# -> 32011 ag_arm1 cryosparc-worker-agarm1-0 ag_arm1_rep1 /mnt/diffuse-shared/agentic_EM/EXPT_1_AG/runs/arm1_rep1
grep -n '^WS_PREFIX' ../render_runs.py        # must be "ag_", matching registry
```

Confirm with the PI that the `ag_*` lanes and cluster H200 GPUs are free before
launching. Record each run's CryoSPARC workspace UID as it appears for evaluation.

---

## 2. Verify pinned `agy` CLI and `gemini-4-neon-high`

Follow `MODEL_SWAP.md`. After any gateway edit, **restart `agentic-em-ag-gateway`**,
then run the sandbox self-test and smoke test:

```bash
harness/local/sandbox-run setup_test arm3 selftest
harness/local/sandbox-run setup_test arm1 smoke
```

The smoke test must confirm `gemini-4-neon-high` / Gemini 4 Neon (High). Do not continue
until both pass.

---

## 3. Render the run directories

```bash
cd EXPT_1_AG/harness
python3 render_runs.py --out ../tmp/runs_dry --dry-run   # sanity pass
python3 render_runs.py --out runs                        # real render
rm -rf ../tmp/runs_dry
```

`render_runs.py` refuses to render while any `<<FILL` remains in the config, and
self-checks that:

- the reference library is byte-identical across all runs (`sha 1fc44f5cdc30`),
- every one of the 122 guidance units appears in all four rendered forms,
- `GEMINI.md` (<24 KB) contains brief + TOOLS only and no library document,
- `LIBRARY.md` contains the walkthrough (all 122 units once) and full index,
- every specialist under `.agents/agents/` has its exact primary doc and Antigravity
  `tools:` frontmatter,
- `.agents/hooks.json` is rendered for every run,
- `TOOLS.md` leaks no secret path from `site.yaml`.

**Never hand-edit anything under `runs/`.** Fix `templates/` (with PI approval) or
`config/` and re-render.

---

## 4. Acceptance tests

```bash
# Local context/subagent/hook/denial tests (no PRISM changes)
bash harness/setup_tests/ctx_tests.sh

# Live PRISM test (ask PI before creating pod/jobs on PRISM)
harness/launch.sh --test setup_test=arm3
harness/status.sh
```

Verify live in `harness/logs/gateway/setup_test/gateway.jsonl`:
- Every `cs`/`pod` call from an `arm3` job expert is attributed to `"agent": "job-<name>"`.
- Any out-of-scope job creation by a job expert is denied by `emgw/scope.py`.
- `egress` logs (`harness/logs/egress/setup_test.jsonl`) allow only the four Google API
  hosts and deny everything else.

---

## 5. Launch

**The operating agent never launches a real run.** Prepare and verify everything, then
hand the PI the command:

```bash
EXPT_1_AG/harness/launch.sh --reps 1   # all arms, replicate 1 screen
EXPT_1_AG/harness/launch.sh --reps 3   # add replicates 2-3 later
```

It prompts for the literal word `LAUNCH`. The PI types it.

---

## 6. While it runs

Observe only. Do not intervene or contact the arms. Safe read-only checks:

```bash
harness/status.sh
python3 -c "import json;d=json.load(open('harness/results/state.json'))['runs'];
            [print(k,v['status'],v.get('last_activity')) for k,v in d.items()]"
tail -5 harness/logs/gateway/all.jsonl
~/.gemini/bin/agy usage
harness/local/bin/kube-relogin --check
```

**Diagnosing an apparent stall:** a long gateway silence usually means the agent is
waiting on a CryoSPARC job (60–90 min gaps are normal). Check in order:

1. Pod alive? `kubectl -n diffuse get pod <worker-pod>`
2. CryoSPARC job running in `P4`? Check the CryoSPARC job table.
3. Processes alive? `ps -eo pid,etime,comm` (**never** `ps -ef` or `ps aux`).

**Do not diagnose stalls from the 60-second GPU sampler.**

**Quota-limit pauses are normal.** The launcher freezes all running runs when `agy usage`
shows a window nearing exhaustion or an HTTP 429 occurs, records the pause in
`state.json`, and thaws them at reset; evaluation subtracts pause time to get active
hours.

---

## 7. Collection

The launcher checks the hand-in (final map with both half maps, refinement mask, FSC
mask, FSC curve, `notebook.md`, `deliverables/README.md`, `deliverables/route.md`),
resumes with `CONTINUE.txt` if incomplete (up to `max_continuations: 3`), copies
`stream.jsonl`, `brain_transcripts/`, `gateway.jsonl`, `cryosparc_jobs.json`,
`run_meta.json`, and `work_dir_files.tar` into `harness/results/<run>/`, and scales the
pod down.

Three rejected hand-ins ends the run — report that outcome as data rather than rescuing
the arm.

---

## 8. Audit

```bash
cd EXPT_1_AG/harness
python3 audit.py results/arm*_rep1
```

Every audit failure gets explained in `DEVIATIONS.md` before any score is quoted.

---

## 9. Evaluate

See `EVALUATION.md`.
