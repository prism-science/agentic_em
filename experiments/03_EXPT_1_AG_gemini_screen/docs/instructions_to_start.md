# instructions_to_start.md

**The operational entry point for EXPT_1_AG.** Read `BRIEF.md` first for *why*; this
file is *how*. Commands are copy-pasteable and assume the PI's workstation, where
PRISM kube access and CryoSPARC (`P4`) are already provisioned.

Throughout:

- `$AG` = `<AGENTIC_EM_ROOT>/EXPT_1_AG`
- Commands marked **(PI runs in terminal)** require interactive browser login or explicit
  launch confirmation (`LAUNCH`) and are run by the PI in their own workstation terminal
  using absolute paths.
- Read-only checks are always fine. Anything that changes PRISM or CryoSPARC needs the
  PI's agreement first.

```bash
export AG=<AGENTIC_EM_ROOT>/EXPT_1_AG
export KUBECONFIG=$HOME/.kube/cluster-oidc.yaml
cd "$AG"
```

---

## A note on `actl`

`actl` is **not** how the arms' pods get made. It is the Astera CLI for ad-hoc
workspace pods, and the harness does not use it for runs — the RBAC allows raw
`kubectl`, and the arm pods need a pod spec `actl` cannot express.

`actl` matters for one thing: **it triggers the kube OIDC browser login.**
`actl start`, or any `kubectl` call, opens the GitHub/dex login. After that, the
gateway talks to the cluster with `kubectl` directly.

The arms never see `actl`, `kubectl`, or any credential. They get two commands on their
PATH, `cs` and `pod`, both of which are the gateway client (`emgw-client`) in disguise.
Every call they make is brokered, scope-checked, and logged.

---

## Step 0 — Orient (no changes)

```bash
cat "$AG/BRIEF.md"                 # the experiment, the rules, what is fixed
cat "$AG/MODEL_SWAP.md"            # the Antigravity CLI (agy) + Gemini 4 Neon port
cat "$AG/PROTOCOL.md" "$AG/EVALUATION.md"
cat "$AG/DEVIATIONS.md"            # every infrastructure and CLI difference from EXPT_1
```

(`baseline/BASELINE.md` holds EXPT_1's reference numbers for post-run comparison in Step 9.)

Confirm with the PI: **model** (`gemini-4-neon-high`, Gemini 4 Neon (High)), **CLI**
(`agy` `1.5.25`), **replicates** (`--reps 1` screen first, then decide on reps 2–3),
and that cluster GPUs are free.

---

## Step 1 — Preflight (read-only)

```bash
# 1a. kube token — lasts 24 h, no refresh token
$AG/harness/local/bin/kube-relogin --check
```

**Check this first and check it often.** The token lasts 24 h with no refresh token,
and the gateway needs it for *every* `cs` and `pod` call the arms make — so an expiry
mid-run breaks the running arms.

If it reports less than a few hours left, or "no cached token", the PI renews it in a
terminal on this workstation (browser login):

```bash
# (PI runs in terminal)
<AGENTIC_EM_ROOT>/EXPT_1_AG/harness/local/bin/kube-relogin
```

```bash
# 1b. cluster reachable, namespace correct
kubectl -n diffuse auth can-i create pods
kubectl -n diffuse get pods | grep -E 'cryosparc|NAME'

# 1c. GPUs: check whether any other worker pods are holding GPUs
kubectl -n diffuse get pods | grep -E 'x2arm|agarm|cryosparc-worker'

# 1d. CryoSPARC secret present (never print it) and agy CLI signed in
test -s ~/.agentic_em_private/cryosparc_rmiller && echo "cryosparc secret present"
~/.gemini/bin/agy --version
~/.gemini/bin/agy models | grep gemini-4-neon-high
~/.gemini/bin/agy usage
```

If `agy models` prompts to sign in, the PI signs in once in a terminal (browser OAuth):

```bash
# (PI runs in terminal)
<HOME>/.gemini/bin/agy
# complete browser sign-in, then type /exit
```

**Do not launch while another experiment is running on the GPUs you need.**
EXPT_1_AG's lanes are `ag_arm1/2/3` and its pods `cryosparc-worker-agarm{1,2,3}-0`, so
it cannot collide by *name* — but it shares the physical H200 pool on `diffuse`.

---

## Step 2 — Verify pinned CLI and model

EXPT_1_AG runs Antigravity CLI (`agy` `1.5.25`) pinned to `gemini-4-neon-high`
(**Gemini 4 Neon (High)**). Verify all four model references agree:

```bash
cd "$AG/harness"
grep -n '^MODEL='      local/sandbox-run
grep -n '^PINNED'      audit.py
grep -n pinned_model   gateway/emgw/launcher.py
grep -n '^  model:'    config/site.yaml
```

| file | what it does if mismatched |
|---|---|
| `local/sandbox-run` | **the arms run the wrong model** — invalidates the run |
| `audit.py` | every run fails the audit's model check |
| `gateway/emgw/launcher.py` | each run's metadata records a false model |
| `config/site.yaml` | site documentation |

All harness adaptations for `agy` (sandboxed `bwrap` + `xdg-dbus-proxy` for OAuth,
4-host Google API egress allow-list, `GEMINI.md` + `SessionStart` `LIBRARY.md` injection,
`.agents/agents/*.md`, `.agents/hooks.json`, `stream-json` + brain transcript accounting)
are documented in `MODEL_SWAP.md` and `DEVIATIONS.md`.

---

## Step 3 — Start the gateway, and restart it after *any* gateway edit

```bash
$AG/harness/launch.sh --gateway-only
systemctl --user is-active agentic-em-ag-gateway
```

EXPT_1_AG's units are `agentic-em-ag-gateway` and `agentic-em-ag-launcher`.
**Keep the `-ag-` names.** Other experiments on this machine use different unit names,
and `launch.sh --install` stops and relinks the units it manages. Do not rename them.

> **Always restart the gateway after any edit under `harness/gateway/`:**
> ```bash
> systemctl --user restart agentic-em-ag-gateway
> ```
> Gateway Python modules are loaded once at process startup and do not auto-reload.

---

## Step 4 — Render the run directories

```bash
cd "$AG/harness"
python3 render_runs.py --out ../tmp/runs_dry --dry-run   # sanity check
python3 render_runs.py --out runs                        # real render
rm -rf ../tmp/runs_dry
```

Expect 9 runs, every line ending `OK`, and the line
`library: 34513 words, sha 1fc44f5cdc30`. **That sha must not change** — it is EXPT_1's
guidance library byte for byte, and it is a fixed variable of the experiment.

`render_runs.py` self-checks that:
- all 122 guidance units appear in all four forms,
- `GEMINI.md` (brief + TOOLS, <24 KB so never truncated) is inherited by every agent,
- `LIBRARY.md` (org note + roster + index + walkthrough) is staged for top-level-only
  injection via `SessionStart`,
- `.agents/agents/*.md` contain each specialist's exact role and primary doc (with
  `tools:` configured for `run_command` and file operations),
- `.agents/hooks.json` enforces tool denial (`search_web`, browser tools, built-in
  generic subagents, and all subagents in `arm1`) and `run_command` attribution,
- no secret path leaked into `TOOLS.md`.

**Never hand-edit anything under `runs/`.** Change `templates/` or `config/` (with PI
approval for any agent-facing change) and re-render.

---

## Step 5 — Local verification and acceptance test

1. **Sandbox self-test** (isolation, read-only files, egress allow-list, gateway identity):
   ```bash
   $AG/harness/local/sandbox-run setup_test arm3 selftest
   ```
2. **Model smoke test** (one tool-less turn inside the sandbox; must return `gemini-4-neon-high` / Gemini 4 Neon (High)):
   ```bash
   $AG/harness/local/sandbox-run setup_test arm1 smoke
   ```
3. **Context & hook tests** (verify `GEMINI.md` inheritance, `LIBRARY.md` top-level-only
   without truncation, `arm1` subagent denial, `arm2`/`arm3` specialist invocation,
   `search_web` denial, and `arm3` specialist attribution + scope enforcement):
   Run the context acceptance prompts in `harness/setup_tests/ctx_tests.sh`.
4. **Live PRISM acceptance test** (requires PI approval before creating a pod/jobs on PRISM):
   ```bash
   $AG/harness/launch.sh --test setup_test=arm3
   $AG/harness/status.sh
   ```
   The first pod start installs the CryoSPARC worker and takes 5–15 minutes. Full list:
   `harness/spec/05_acceptance_tests.md`.

**Verify arm3 specialist attribution and scope enforcement live** in the gateway log:

```bash
grep -E '"agent": "job-' "$AG/harness/logs/gateway/setup_test/gateway.jsonl" | head -20
grep -E '"decision": "deny"' "$AG/harness/logs/gateway/setup_test/gateway.jsonl" | head -20
```

Every `cs`/`pod` call made by an arm3 job expert must carry `"agent": "job-<name>"` (never
`"lead"` or `"subagent-unmatched"`), and out-of-scope job creations must be denied by
`emgw/scope.py` (`JOB_EXPERT_TYPES`).

Tear down / settle test state with the PI before the real launch.

---

## Step 6 — Launch (PI runs in terminal)

You prepare and verify; the PI launches. Hand them this command:

```bash
# (PI runs in terminal)
<AGENTIC_EM_ROOT>/EXPT_1_AG/harness/launch.sh --reps 1
```

It prompts, and the PI must type the literal word `LAUNCH`. This runs replicate 1 of all
three arms (`arm1_rep1`, `arm2_rep1`, `arm3_rep1`) in parallel, one pod each. If rep1
goes well and the PI wants full statistical power:

```bash
# (PI runs in terminal)
<AGENTIC_EM_ROOT>/EXPT_1_AG/harness/launch.sh --reps 3
```

adds replicates 2–3; runs already done are skipped. Other forms:

| command | what it does |
|---|---|
| `launch.sh` | all arms, all replicates (prompts for `LAUNCH`) |
| `launch.sh --reps N` | all arms, replicates 1..N |
| `launch.sh --gateway-only` | gateway only — safe for the operating agent to run |
| `launch.sh --restart` | restart both services; the launcher resumes from `state.json` |
| `launch.sh --stop` | disarm the launcher and stop both services (**running runs keep going**) |

The launcher creates each pod (`kubectl apply` of a StatefulSet, then
`cryosparcw connect --lane ag_armN`), stages the sandbox, and starts the agent as a
transient user unit `agentic-em-ag-<run>-<n>` running `local/sandbox-run` under `bwrap`.

---

## Step 7 — While it runs

```bash
$AG/harness/status.sh                                    # the main view
tail -5 "$AG/harness/logs/gateway/all.jsonl"             # recent brokered calls
~/.gemini/bin/agy usage                                  # Antigravity quota windows
$AG/harness/local/bin/kube-relogin --check               # renew before 24 h expiry
```

**Observe only. Do not contact the arms, answer them, hint, or correct them.**
A stuck arm is data.

**Before calling anything a stall**, a long gateway silence usually means the agent is
waiting on a CryoSPARC job (60–90 minute gaps are normal). Check in order:

```bash
kubectl -n diffuse get pod cryosparc-worker-agarm3-0          # 1. pod alive?
# 2. is a job running in P4?
kubectl -n diffuse exec cryosparc-master-0 -- cryosparcm cli \
  '[(j["uid"],j["status"],str(j.get("title",""))[:40]) for j in db.jobs.find({"project_uid":"P4","status":"running"},{"uid":1,"status":1,"title":1})]'
ps -eo pid,etime,comm | grep -E 'agy|python|bwrap'            # 3. processes alive?
```

Two standing cautions:

- **Always use `ps -eo pid,etime,comm`**, never `ps -ef` or `ps aux`.
- **Ignore the launcher's 60-second GPU sampler.** It may record 0 inside container pods;
  use the CryoSPARC job table and gateway call log instead.

Quota-limit pauses are normal: the launcher freezes running units when the 5-hour or
weekly quota window nears exhaustion, records the pause in `state.json`, and thaws them
at reset; the evaluation subtracts pause time to compute active hours.

---

## Step 8 — Collection and audit

The launcher collects automatically: it verifies the hand-in (final map, both half maps,
refinement mask, FSC mask, FSC curve), resumes with `CONTINUE.txt` if incomplete (up to
3 continuations), writes `harness/results/<run>/` (including `stream.jsonl`,
`brain_transcripts/`, `gateway.jsonl`, `cryosparc_jobs.json`, `run_meta.json`,
`work_dir_files.tar`), and scales the pod down.

Three rejected hand-ins ends the run. **That is a result — report it, do not rescue the
arm.**

```bash
python3 "$AG/harness/audit.py" "$AG/harness/results"/arm*_rep1
python3 "$AG/harness/analyze_runs.py" "$AG/harness/results/arm1_rep1" \
        "$AG/harness/results/arm2_rep1" "$AG/harness/results/arm3_rep1"
```

Every audit failure gets explained in `DEVIATIONS.md` before any number is quoted.

---

## Step 9 — Evaluate

```bash
bash "$AG/reference/fetch_reference.sh"    # EMD-24896 + 7S8L, checksum-verified
```

Then follow `EVALUATION.md`. Shortest honest path to the PI's question: the primary
endpoint (§3 of that file) — peptide Q on **both** tiers (fixed and refined), plus the
three cost axes — compared against `baseline/BASELINE.md`.

Write `COMPARISON.md`. State **n** in every comparison. With one replicate per arm it is
a screen, and the word "screen" belongs in the first sentence.

---

## If something breaks

- **Gateway misbehaving:** `systemctl --user restart agentic-em-ag-gateway`, then check
  `harness/logs/gateway.out`.
- **Launcher wedged:** `launch.sh --restart` — it resumes from `results/state.json`.
  Running runs are not affected.
- **Need to stop everything:** ask the PI. `launch.sh --stop` disarms the launcher but
  leaves running runs alive; killing a run mid-flight destroys that replicate.
- **Pod stuck in `preparing`:** the first start installs the CryoSPARC worker and can
  take 15 minutes. Check `kubectl -n diffuse describe pod <pod>` before acting.
- **Anything on PRISM/CryoSPARC you want to delete:** ask the PI first, always, and
  delete one item per command.
