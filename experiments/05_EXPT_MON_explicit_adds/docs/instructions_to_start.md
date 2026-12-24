# instructions_to_start.md — EXPT_MON_wExplicitAdds

Operational entry point for **`EXPT_MON_wExplicitAdds`**: EXPT_2 (no guidance library, de-identified `X2_C14`,
neutral 15+1 task specialists) + External Supervisory Monitor + **explicit mandatory atomic model building /
Phenix refinement / model-guided map improvement** + **mandatory multi-tool exploration** (RELION, cryoDRGN,
Topaz/crYOLO/cryoFILTER, DeepEMhancer/EMReady/LocScale, Phenix/CCP4).

```bash
export MONX=<AGENTIC_EM_ROOT>/EXPT_MON_wExplicitAdds
export KUBECONFIG=$HOME/.kube/cluster-oidc.yaml
cd "$MONX"
```

---

## Step 1 — Preflight Checks (read-only)

1. Confirm kube OIDC token is valid (renew if expired or low):
   ```bash
   "$MONX/harness/local/bin/kube-relogin" --check
   ```
   If needed (PI runs in terminal):
   ```bash
   <AGENTIC_EM_ROOT>/EXPT_MON_wExplicitAdds/harness/local/bin/kube-relogin
   ```
2. Confirm **2 NVIDIA H200 GPUs** are free on `diffuse` (note: if `EXPT_MON` is currently using 4 H200s, this requires 6 H200s total across the cluster), and check quota & services:
   ```bash
   kubectl -n diffuse get pods | grep -E 'cryosparc|mon|NAME'
   "$MONX/harness/local/agy/1.5.25" usage
   systemctl --user is-active agentic-em-monx-gateway agentic-em-monx-monitor
   ```

---

## Step 2 — Launch `e2x_rep1` (PI runs in terminal)

```bash
# (PI runs in terminal — prompts for literal word LAUNCH)
<AGENTIC_EM_ROOT>/EXPT_MON_wExplicitAdds/harness/launch.sh --reps 1
```

Optional egress lockdown (apply ONLY after `cryosparc-worker-monx2-0` finishes first-boot CryoSPARC worker install and reaches `Ready`):

```bash
kubectl apply -f "$MONX/harness/k8s/networkpolicy_monx_egress.yaml"
```

---

## Step 3 — Observe While Running

```bash
"$MONX/harness/status.sh"                                           # run, monitor, AND live external tools exercised!
tail -10 "$MONX/harness/logs/monitor/e2x_rep1/monitor.jsonl"
tail -10 "$MONX/harness/logs/gateway/e2x_rep1/gateway.jsonl"
"$MONX/harness/local/bin/kube-relogin" --check
```

---

## Step 4 — Post-Run Audit

```bash
<AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
  "$MONX/harness/audit.py" "$MONX/harness/results/e2x_rep1"
```

## Stopping / Restarting

- Restart services (running runs keep going): `"$MONX/harness/launch.sh" --restart`
- Disarm & stop services: `"$MONX/harness/launch.sh" --stop`
