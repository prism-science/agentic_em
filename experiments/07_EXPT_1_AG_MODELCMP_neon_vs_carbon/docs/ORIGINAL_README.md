# EXPT_1_AG_MODELCMP — Gemini 4 Neon (Extra High) vs Carbon (High) Comparison

Controlled head-to-head model screen on the exact `EXPT_1_AG` EMPIAR-10853 benchmark before launching `EXPT_HET1`.

## Design

- **Identical benchmark & context:** same CryoSPARC project `P4` (`W1` preprocessing `J1`–`J6`), same byte-identical 122-unit guidance library (`sha 1fc44f5cdc30`, `34,513` words), same templates, same `2 × H200` worker pods, same CryoSPARC `v5.1.2`, and the same pinned `agy 1.5.30` binary (`harness/local/agy/1.5.30`).
- **Models compared (pinned per run and audited):**
  - `nx` → `gemini-4-neon-xhigh` (Gemini 4 Neon, Extra High)
  - `ch` → `gemini-4-carbon-high` (Gemini 4 Carbon, High)
- **Arm selected:**
  - **`arm2` (orchestrator + task specialists):** matches the exact task-specialist architecture going into `EXPT_HET1` (`arm2` / `arm2m` / `arm2mv`), ran cleanly in `EXPT_1_AG` (`0.6879` local refined peptide Q, `2.314 Å` consensus, lowest token usage `78M`), and tests directly whether `gemini-4-neon-xhigh` or `gemini-4-carbon-high` fixes `arm2`'s two `EXPT_1_AG` errors (mirrored hand + Section 6 artifact) and closes the gap to Opus 5.5 (`0.7109`). Runs both models in parallel on 2 pods (`4 × H200` GPUs total). (`arm3` remains supported via `--arms arm3` if ever wanted later.)

## Run Matrix & Complete Isolation

| Run | Model | Arm | CryoSPARC Workspace | Lane | StatefulSet / Pod | Sandbox UID |
|---|---|---|---|---|---|---|
| `nx_arm3_rep1` | `gemini-4-neon-xhigh` | `arm3` | `mc_nx_arm3_rep1` | `mc_nx3` | `cryosparc-worker-mcnx3-0` | `35131` |
| `ch_arm3_rep1` | `gemini-4-carbon-high` | `arm3` | `mc_ch_arm3_rep1` | `mc_ch3` | `cryosparc-worker-mcch3-0` | `35231` |
| `nx_arm2_rep1` | `gemini-4-neon-xhigh` | `arm2` | `mc_nx_arm2_rep1` | `mc_nx2` | `cryosparc-worker-mcnx2-0` | `35121` |
| `ch_arm2_rep1` | `gemini-4-carbon-high` | `arm2` | `mc_ch_arm2_rep1` | `mc_ch2` | `cryosparc-worker-mcch2-0` | `35221` |
| `test_nx` | `gemini-4-neon-xhigh` | test | `mc_test_nx` | `mc_st1` | `cryosparc-worker-mcst1-0` | `35401` |
| `test_ch` | `gemini-4-carbon-high` | test | `mc_test_ch` | `mc_st2` | `cryosparc-worker-mcst2-0` | `35402` |

- **PRISM work root:** `/mnt/diffuse-shared/agentic_EM/EXPT_1_AG_MODELCMP/runs/<run>`
- **PRISM ConfigMap:** `agentic-em-mc-pod-scripts` (allows ONLY `EXPT_1_AG_MODELCMP/{runs,setup_test}/*`)
- **Sockets:** `EXPT_1_AG_MODELCMP/r/{g,e,d}-<run>.sock` (`<= 102` bytes)
- **Systemd user units:** `agentic-em-mc-gateway.service`, `agentic-em-mc-launcher.service`, transient run units `agentic-em-mc-<run>-<n>`

## Commands

See [`instructions_to_start.md`](instructions_to_start.md) for launch, monitoring, audit, and analysis commands.
