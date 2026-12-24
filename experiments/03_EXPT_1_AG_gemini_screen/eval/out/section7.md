# EXPT_1_AG Section 7 — compute efficiency and idle GPUs (rep1 screen, n = 1)

Script `scripts/s7_compute.py` (faithful port of EXPT_1 / EXPT_2) -> `out/s7_compute.json`.

**Note:** Unlike EXPT_1 / EXPT_2 (which hit Claude usage-window account freezes), `EXPT_1_AG` ran with 0 account-limit pauses (`account_paused_h = 0.0` across all three arms). Note however that the Kubernetes OIDC token briefly expired twice mid-run for arm2/arm3 while waiting on operator re-login (counted as wall/latency time, documented in `DEVIATIONS.md`).

## GPU-h

| | arm1 | arm2 | arm3 |
|---|---|---|---|
| run wall time (h) | 25.26 | 42.94 | 47.74 |
| account-paused (h) | 0.0 | 0.0 | 0.0 |
| active (h) | 25.26 | 42.94 | 47.74 |
| GPU-h used (CryoSPARC) | 44.76 | 51.69 | 55.44 |
| GPU-h used (capped at 2 GPUs) | 44.73 | 51.68 | 55.45 |
| GPU-h available (2 GPUs x wall) | 50.52 | 85.89 | 95.47 |
| utilisation, wall / active | 0.89 / 0.89 | 0.60 / 0.60 | 0.58 / 0.58 |
| wasted GPU-h (failed/killed) | 0.11 | 3.86 | 4.01 |

## Idle GPU-h by kind

| idle GPU-h | arm1 | arm2 | arm3 |
|---|---|---|---|
| waiting (account pause) | 0.0 | 0.0 | 0.0 |
| agent latency (no job running) | 1.57 | 8.9 | 10.17 |
| under-allocation | 0.77 | 2.97 | 0.08 |
| parallelism (runnable work not launched) | 0.92 | 3.25 | 2.3 |
| unavoidable | 2.55 | 19.1 | 27.5 |
| **avoidable = latency + under + parallelism** | **3.25 (7.3 % of used)** | **15.12 (29.2 % of used)** | **12.55 (22.6 % of used)** |