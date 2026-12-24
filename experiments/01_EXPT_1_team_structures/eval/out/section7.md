# Section 7 — compute efficiency and idle GPUs (rep1, n = 1)

Script `scripts/s7_compute.py` → `out/s7_compute.json`; figure `figs/compute/gpu_use.*` (v1: figures/compute/occupancy.*).

**Data caveats**
- The launcher's 60-s GPU sampler recorded 0 for every sample in all three runs (the known sampler bug), so per-GPU
  utilisation is not available. Occupancy is reconstructed from CryoSPARC job run windows (GPU slots × started→ended).
  No arm ran GPU tools outside CryoSPARC, so GPU use is complete; utilisation *within* a job is not measured.
- Each arm's worker pod had **2** H200 GPUs, not 4 as in the plan. Availability is computed for 2; the ideal schedule is
  given for 2 and 4.
- Account pauses (shared usage window) stopped the agents for 12.8 h (arm1) and 29.1 h (arm2, arm3). CryoSPARC jobs
  kept running through them.

## GPU-h
| | arm1 | arm2 | arm3 |
|---|---|---|---|
| run wall time (h) | 41.7 | 69.9 | 66.0 |
| account-paused (h) | 12.8 | 29.1 | 29.1 |
| GPU-h used (CryoSPARC) | 46.6 | 75.7 | 63.1 |
| GPU-h available, wall / excluding pauses | 83.4 / 57.9 | 139.8 / 81.6 | 132.0 / 73.8 |
| utilisation, wall / excluding pauses | 0.56 / 0.81 | 0.54 / 0.93 | 0.48 / 0.86 |

## Idle GPU-h by kind
Rules, first match wins per idle GPU-minute: account pause → waiting; no CryoSPARC job running → agent latency; a running
multi-GPU-capable job (extract, 2D classification, RBMC) on fewer GPUs than the pod has → under-allocation; a later job
whose inputs were all complete → parallelism; otherwise unavoidable.

| idle GPU-h | arm1 | arm2 | arm3 |
|---|---|---|---|
| waiting (account pause) | 17.8 | 48.6 | 42.9 |
| agent latency (no job running) | 2.3 | 5.9 | 8.3 |
| under-allocation | 1.1 | 0.2 | 0.1 |
| parallelism (runnable work not launched) | 1.0 | 5.0 | 1.0 |
| unavoidable | 14.6 | 4.4 | 16.7 |
| **avoidable = latency + under + parallelism** | **4.5 (9.6 % of used)** | **11.1 (14.6 %)** | **9.3 (14.8 %)** |

- Gaps between one GPU job ending and the next starting (outside pauses): median 0.8 / 0.25 / 0.3 min, 90th percentile
  14 / 12 / 8 min. The agents relaunch quickly. Most agent latency comes from a few long gaps, e.g. arm3's ~2 h at
  hours 61–63 (end-of-run writing with nothing queued).
- Unavoidable idle is mostly one GPU free while a single long one-GPU job runs. In arm1 and arm3 that job is the first
  heterogeneous refinement on 8.8 M / 11.8 M particles (J66 / J67, 6.0 / 7.5 h; further single-GPU steps followed until ~hour 20). arm2 split the same step into two random
  halves on both GPUs (J75 / J76), which is why its unavoidable idle is 4.4 GPU-h, not 15–17. By the plan's definition
  (dependency chain) this counts as unavoidable, but arm2 shows it was avoidable by splitting the data. It is listed
  under Section 8 "cleverness".
- arm2's parallelism idle (5.0 GPU-h) is concentrated around hours 20–23, where runnable jobs waited while one GPU was
  free.

## Makespan (list scheduling of the productive job graph, observed durations, zero agent latency)
| | arm1 | arm2 | arm3 |
|---|---|---|---|
| actual, first job → final map: wall / excluding pauses (h) | 41.0 / 28.2 | 51.9 / 32.2 | 47.6 / 31.1 |
| ideal, 2 GPUs (h) | 25.3 | 23.8 | 32.8 |
| ideal, 4 GPUs (h) | 25.3 | 22.5 | 30.9 |
| makespan efficiency, 2 GPUs (ideal / actual; wall – active) | 0.62 – 0.90 | 0.46 – 0.74 | 0.69 – 1.0 |

The range runs from wall time (counts all pause time against the agent) to active time (counts none of it). The truth is
in between, because jobs kept running during pauses. 4 GPUs would barely help: the productive graphs are dominated by
long single-GPU chains (2-GPU and 4-GPU ideals differ by ≤ 1.9 h). arm2's productive path is the shortest
(23.8 h ideal), but it ran more side work and had the largest absolute avoidable idle.

## Model cost and job outcomes (added 2026-12-02; figure `figs/compute/gpu_use.*` panels C–E)
| | arm1 | arm2 | arm3 |
|---|---|---|---|
| model cost, API-equivalent (Claude Code session totals, all agents) | $28.74 | $128.89 | $84.09 |
| tokens, all kinds | 38.5 M | 93.0 M | 73.7 M |
| cost per active hour (wall minus account pauses) | $0.99 | $3.16 | $2.28 |
| jobs used in the final map / exploration / wasted (Section 8 labels) | 45 / 20 / 5 | 71 / 78 / 25 | 43 / 47 / 14 |
| GPU-h used / exploration / wasted | 31.9 / 14.6 / 0.1 | 38.6 / 32.4 / 4.8 | 37.6 / 19.8 / 5.6 |

Wasted = failed + abandoned + repeated (redundant) jobs; nearly all wasted GPU-h are failed jobs. Section 8 labels
await the PI's 20 % human check.
