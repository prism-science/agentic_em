# instructions_to_start.md — EXPT_MON

**Operational entry point for `EXPT_MON`**: running the **Arm2 + External Supervisory Monitor (`arm2m`)**
on **EXPT_1** (`e1_arm2m`, library ON) and **EXPT_2** (`e2_arm2m`, library OFF, de-identified `X2_C14`)
**concurrently** using Antigravity CLI (`agy` `1.5.25`) + **Gemini 4 Neon (High)** (`gemini-4-neon-high`).

```bash
export MON=<AGENTIC_EM_ROOT>/EXPT_MON
export KUBECONFIG=$HOME/.kube/cluster-oidc.yaml
cd "$MON"
```

---

## Step 1 — Renew PRISM Kube OIDC Token (PI runs in terminal)

The kube token lasts 24 h with no refresh token and is used by both the gateway (`cs`/`pod`) and the
monitor's read-only PRISM logbook snapshotter. Check and renew before launching:

```bash
"$MON/harness/local/bin/kube-relogin" --check
```

If expired or under a few hours remaining, renew in your workstation terminal (interactive browser login):

```bash
# (PI runs in terminal)
<AGENTIC_EM_ROOT>/EXPT_MON/harness/local/bin/kube-relogin
```

---

## Step 2 — Verify Cluster GPUs, Quota, and Services (read-only)

Confirm at least **4 NVIDIA H200 GPUs** are available on `diffuse` (2 × H200 for `e1_arm2m`, 2 × H200 for `e2_arm2m`),
and check Antigravity quota and systemd services:

```bash
kubectl -n diffuse get pods | grep -E 'cryosparc|x2arm|agarm|mon|NAME'
"$MON/harness/local/agy/1.5.25" usage
systemctl --user is-active agentic-em-mon-gateway agentic-em-mon-monitor
```

If services are not active (or after any edit under `harness/gateway/`):

```bash
"$MON/harness/launch.sh" --services-only
# or after code edits:
"$MON/harness/launch.sh" --restart
```

---

## Step 3 — Verify Rendered Runs & Local Tests (already verified during setup)

```bash
# Re-render only if templates or config changed (never hand-edit harness/runs/)
<AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
  "$MON/harness/render_runs.py" --out "$MON/harness/runs"

# Unit + hook + isolation tests
<AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
  "$MON/harness/tests/test_expt_mon.py"
```

Expected:
- EXPT_1 library: `34513 words, sha 1fc44f5cdc30`
- EXPT_2: zero library files, zero banned tokens, all 6 FASTA files verified
- 12/12 tests PASS

---

## Step 4 — Launch EXPT_1 + EXPT_2 Monitor Arms Concurrently (PI runs in terminal)

Start replicate 1 of BOTH `e1_arm2m_rep1` (EXPT_1) and `e2_arm2m_rep1` (EXPT_2) at the same time:

```bash
# (PI runs in terminal — prompts for literal word LAUNCH)
<AGENTIC_EM_ROOT>/EXPT_MON/harness/launch.sh --reps 1
```

To add replicates 2–3 later (completed reps are skipped automatically):

```bash
# (PI runs in terminal)
<AGENTIC_EM_ROOT>/EXPT_MON/harness/launch.sh --reps 3
```

Optional EXPT_2 pod egress lockdown: once `cryosparc-worker-mone2-0` has finished its first-boot CryoSPARC
worker installation onto its local PVC (pod status `Ready`), you may apply the EXPT_2 egress NetworkPolicy:

```bash
# (PI runs in terminal, only after mone2-0 is Ready)
kubectl apply -f "$MON/harness/k8s/networkpolicy_mon_expt2_egress.yaml"
```

---

## Step 5 — Monitor While Running (observe only)

```bash
"$MON/harness/status.sh"                                      # run + external monitor status (cp, compactions, interventions, acks)
tail -10 "$MON/harness/logs/monitor/e1_arm2m_rep1/monitor.jsonl"
tail -10 "$MON/harness/logs/monitor/e2_arm2m_rep1/monitor.jsonl"
tail -10 "$MON/harness/logs/gateway/all.jsonl"
"$MON/harness/local/bin/kube-relogin" --check                 # renew before 24 h expiry!
"$MON/harness/local/agy/1.5.25" usage
```

Remember: **do not contact or hint the runs manually.** All steering comes exclusively from the automated
External Monitor and is logged in `harness/logs/monitor/<run>/monitor.jsonl`.

---

## Step 6 — Collection and Audit

When runs finish, the launcher automatically collects:
- Processing team `stream.jsonl`, `brain_transcripts/`, `gateway.jsonl`, `cryosparc_jobs.json`, `work_dir_files.tar`
- External Monitor `monitor/monitor.jsonl`, `monitor/state.json`, `monitor/brain_transcripts/`
- Unified `run_meta.json` (with separate `tokens` and `monitor.monitor_tokens` blocks)

Run post-run audit:

```bash
<AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
  "$MON/harness/audit.py" "$MON/harness/results/e1_arm2m_rep1" "$MON/harness/results/e2_arm2m_rep1"
```

## Stopping / Restarting

- Restart services (running runs unaffected): `"$MON/harness/launch.sh" --restart`
- Disarm & stop services (running runs keep going): `"$MON/harness/launch.sh" --stop`
