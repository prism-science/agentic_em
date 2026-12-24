# EXPT_2 Section 7 — compute efficiency and idle GPUs (arm1/arm2 rep1, **arm3 rep3**, n = 1)

Script `scripts/s7_compute.py` (faithful port of EXPT_1's) → `out/s7_compute.json`.

**Data caveats**
- The 60 s GPU sampler recorded 0 for every sample in all three runs — the same bug as EXPT_1 —
  so per-GPU utilisation is unavailable. Occupancy is reconstructed from CryoSPARC job windows
  (GPU slots × started→ended), capped at the pod's GPU count. Utilisation *within* a job is not measured.
- Each arm's pod had **2** GPUs. A job's window includes time queued for a slot, so raw windows
  overlap past capacity (max concurrent slots 2 / 2 / 2 against 2); capping treats that as idle.
- The account gate freezes the **agent**, not the cluster: CryoSPARC jobs kept running through
  freezes (3.23 / 2.53 / 0.0 GPU-h).
- Every pause was `account_gate`; `token_lapse` never fired.
- **arm3 is arm3_rep3**, which ran almost unpaused (0.37 h against arm1's 17.1 and arm2's
  20.6): it ran on 2026-12-06/07, after the shared-account usage window that throttled the
  rep1 runs. Its WALL-CLOCK and utilisation figures are therefore not comparable with arm1's
  and arm2's; the ACTIVE-hour and GPU-h columns are.

## GPU-h

| | arm1 | arm2 | arm3 |
|---|---|---|---|
| run wall time (h) | 32.02 | 41.97 | 31.68 |
| account-paused (h) | 17.12 | 20.6 | 0.37 |
| active (h) | 14.9 | 21.37 | 31.32 |
| GPU-h used (CryoSPARC) | 22.55 | 34.63 | 47.94 |
| GPU-h available, wall / active | 64.04 / 29.8 | 83.94 / 42.74 | 63.37 / 62.64 |
| utilisation, wall / active | 0.35 / 0.76 | 0.41 / 0.81 | 0.76 / 0.77 |

## Idle GPU-h by kind

Rules (EXPT_1): account pause → waiting; no CryoSPARC job running → agent latency; a running
multi-GPU-capable job on fewer GPUs than the pod has → under-allocation; a later GPU job whose
inputs were all complete → parallelism; otherwise unavoidable. Idle slots within a minute are
split between categories, not assigned whole.

| idle GPU-h | arm1 | arm2 | arm3 |
|---|---|---|---|
| waiting (account pause) | 31.0 | 38.67 | 0.73 |
| agent latency (no job running) | 2.53 | 2.97 | 4.67 |
| under-allocation | 0.38 | 0.0 | 0.03 |
| parallelism (runnable work not launched) | 2.28 | 2.55 | 1.53 |
| unavoidable | 5.3 | 5.3 | 8.47 |
| **avoidable = latency + under + parallelism** | **5.2 (23.1 % of used)** | **5.52 (15.9 % of used)** | **6.23 (13.0 % of used)** |