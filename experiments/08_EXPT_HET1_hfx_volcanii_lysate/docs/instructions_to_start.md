# Instructions to Start — `EXPT_HET1` (`full_context` vs `no_context` on `arm2mv`)

## Pre-Launch Checklist
1. Confirm CryoSPARC **`P6` `W1` (`initial_processing`)** jobs `J1` (Import Movies), `J2` (Patch Motion Correction), and `J3` (Patch CTF Estimation) are all **`completed`** on `https://cryosparc.example.org`.
2. Confirm the additive PRISM tool overlay `/mnt/diffuse-shared/agentic_EM/EXPT_HET1/tools` (RELION Blush, ModelAngelo + HMMER/BLAST+, Leopard-EM 1.3.1) is installed and offline-tested on H200.
3. Confirm local verification checks pass:
   ```bash
   python3 <AGENTIC_EM_ROOT>/EXPT_HET1/verify_libraries.py
   <AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
     <AGENTIC_EM_ROOT>/EXPT_HET1/harness/tests/test_expt_het1.py
   ```
4. Confirm PRISM kube OIDC token is fresh (`kubectl --kubeconfig ~/.kube/cluster-oidc.yaml get pods -n diffuse`).

## 1. Install & Start Local Gateway + Monitor/Validator Services
```bash
cd <AGENTIC_EM_ROOT>/EXPT_HET1
harness/launch.sh --install
harness/launch.sh --services-only
```
Verify all services are active:
```bash
systemctl --user status agentic-em-het1-gateway agentic-em-het1-monitor
```

## 2. Optional Acceptance Selftest (Before Real Runs)
```bash
# Run sandbox selftests for both full_context and no_context (zero GPU usage, ~2s each):
harness/local/bin/sandbox-run test_het1_fc arm2mv selftest
harness/local/bin/sandbox-run test_het1_nc arm2mv selftest
```

## 3. Launch Replicate 1 (`het1_fc_rep1` + `het1_nc_rep1` in Parallel)
Starts two dedicated 2× H200 pods (`cryosparc-worker-h1fc-0` lane `h1_fc` for `full_context`; `cryosparc-worker-h1nc-0` lane `h1_nc` for `no_context`) against `P6` `W1` (`initial_processing`), with:
- Orchestrator + 15+1 Task Specialists: **`gemini-4-neon-xhigh`** (`agy 1.5.25`)
- External Supervisory Monitor: **`gemini-4-neon-xhigh`**
- Per-Task Validators (`PreToolUse(send_message)`): **`gemini-4-neon-high`**

```bash
cd <AGENTIC_EM_ROOT>/EXPT_HET1
harness/launch.sh --reps 1
# Type LAUNCH when prompted
```
To launch only one condition:
```bash
harness/launch.sh --reps 1 --condition full_context
# or
harness/launch.sh --reps 1 --condition no_context
```

## 4. Monitor Progress & Stop Safely
```bash
harness/status.sh
journalctl --user -u agentic-em-het1-monitor -f
# Disarm and stop host services cleanly (does not kill running pods):
harness/launch.sh --stop
```
