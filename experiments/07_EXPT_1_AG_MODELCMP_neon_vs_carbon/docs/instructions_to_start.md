# Starting EXPT_1_AG_MODELCMP (`arm2`, both models in parallel)

Runs `nx_arm2_rep1` (`gemini-4-neon-xhigh`) and `ch_arm2_rep1` (`gemini-4-carbon-high`) in parallel on 2 dedicated `2 × H200` worker pods (**4 H200 GPUs total**):
- `nx_arm2_rep1` → workspace `mc_nx_arm2_rep1`, lane `mc_nx2`, pod `cryosparc-worker-mcnx2-0`, UID `35121`
- `ch_arm2_rep1` → workspace `mc_ch_arm2_rep1`, lane `mc_ch2`, pod `cryosparc-worker-mcch2-0`, UID `35221`

## Launch (prompts for `LAUNCH`)

```bash
<AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/launch.sh
```

*(Equivalent to `launch.sh --arms arm2`. If you later want to add `arm3` too, re-render with `--arms arm3,arm2` and run `launch.sh --arms arm3`.)*

## Monitor, Audit, and Analyze

```bash
# Live progress (read-only)
<AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/status.sh

# Stop/disarm launcher (active run units keep running; --restart resumes from state.json)
<AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/launch.sh --stop

# Post-run audit (verifies per-run pinned model, isolation, deliverables, attribution)
python3 <AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/audit.py \
  <AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/results/*_arm2_rep1

# Efficiency & GPU-hour / token breakdown
python3 <AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/analyze_runs.py \
  <AGENTIC_EM_ROOT>/EXPT_1_AG_MODELCMP/harness/results/*_arm2_rep1
```
