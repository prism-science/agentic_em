# instructions_to_start.md — EXPT_MON_VAL

Operational entry point for **`EXPT_MON_VAL`** (`e2x_arm2vm`): controlled ablation directly against
`EXPT_MON_wExplicitAdds` (`e2x_rep1`) — identical EXPT_2 + Explicit Adds prompts/deliverables +
External Orchestrator Monitor + **Per-Task-Agent Validators** (deterministic checks + independent
read-only `agy 1.5.25` / `gemini-4-neon-high` validator gating every specialist `send_message`,
bounded at `max_revisions = 2` before escalating unresolved findings to the lead and External Monitor).

```bash
export MONV=<AGENTIC_EM_ROOT>/EXPT_MON_VAL
export KUBECONFIG=$HOME/.kube/cluster-oidc.yaml
cd "$MONV"
```

---

## Step 1 — Preflight Checks (read-only)

1. Confirm kube OIDC token is valid (renew if expired or <4 h remaining):
   ```bash
   "$MONV/harness/local/bin/kube-relogin" --check
   ```
   If needed (PI runs in terminal):
   ```bash
   <AGENTIC_EM_ROOT>/EXPT_MON_VAL/harness/local/bin/kube-relogin
   ```
2. Confirm **2 NVIDIA H200 GPUs** are free on `diffuse` and check Antigravity quota:
   ```bash
   kubectl -n diffuse get pods | grep -E 'cryosparc|mon|NAME'
   "$MONV/harness/local/agy/1.5.25" usage
   ```

---

## Step 2 — Launch `e2xv_rep1` (PI runs in terminal)

```bash
# (PI runs in terminal — starts gateway + monitor/validator + launcher; prompts for literal word LAUNCH)
<AGENTIC_EM_ROOT>/EXPT_MON_VAL/harness/launch.sh --reps 1
```

---

## Step 3 — Observe While Running

```bash
"$MONV/harness/status.sh"                                           # run, monitor, per-task validator, AND live external tools!
tail -10 "$MONV/harness/logs/monitor/e2xv_rep1/validator.jsonl"     # live specialist validation verdicts & revisions
tail -10 "$MONV/harness/logs/monitor/e2xv_rep1/monitor.jsonl"       # live external orchestrator monitor checkpoints
tail -10 "$MONV/harness/logs/gateway/e2xv_rep1/gateway.jsonl"       # live CryoSPARC & pod tool calls
"$MONV/harness/local/bin/kube-relogin" --check
```

---

## Step 4 — Post-Run Audit

```bash
<AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
  "$MONV/harness/audit.py" "$MONV/harness/results/e2xv_rep1"
```

## Stopping / Restarting

- Restart services (running runs keep going): `"$MONV/harness/launch.sh" --restart`
- Disarm & stop services: `"$MONV/harness/launch.sh" --stop`
