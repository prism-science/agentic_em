# EXPT_1 rep1 — first-pass analysis (2026-11-26)

All three arms finished with the hand-in check passed: arm1 11-25 13:40, arm3 11-26 13:56, arm2 11-26 17:50 UTC.

- **Collection:** arm2 (56 files) and arm3 (71 files) were collected by the new per-file verified collector, with every
  file's sha256 verified. arm1 was re-collected by hand (see `prelaunch_2026-11-23.md`).
- **Audit** (`audit.py`): all pass apart from the usual `broker_denials` warn. arm2's first `model: fail` was a false
  positive: two `<synthetic>` "You've hit your 5-hour limit" notices from 11-24. `audit.py` now ignores `<synthetic>`
  (backup in `tmp/analysis_rep1/audit.py.before`).

Outputs:
- `results/analysis/summary.md|csv` and one JSON per run;
- figure `results/analysis/fig_overview.svg` (180 × 180 mm, PI style).

Commands:
```
python3 harness/analyze_runs.py harness/results/arm{1,2,3}_rep1 --final arm1_rep1=J241,J239,J240 --final arm2_rep1=J285,J264 --final arm3_rep1=J265
python3 harness/make_figures.py --note "arm2_rep1=incl. ~15–20 GPU-h cryoDRGN (estimate)"
```

## Final maps (each arm's own route.md / README)
| arm | final map(s) | stated result |
|---|---|---|
| arm1 (single agent) | J239/J240/J241: pooled reconstructions of 3 "ligand states" from a focused classification (J225) of subtracted, TMD-locally-refined particles (J203) | 2.63–2.67 Å (TMD mask); claims 3 states (ring / compact / diffuse) |
| arm2 (task specialists) | J285: receptor local refine. J264 is the consensus NU companion map | 2.65 Å (receptor+peptide mask); J264 2.41 Å. **No** separable states: focused 3D classification and cryoDRGN both failed matched noise controls |
| arm3 (job specialists) | J265: consensus NU | GSFSC 2.32 Å (Nyquist-limited); 2.42 Å masked. **No** separable states: 7 classifications, each tested against size-matched random subsets |

Scientific divergence for the PI to judge: arm1 reports three states. arm2 and arm3 each tested for states against
matched random/noise controls and found none.

The script's default pick (job uids in deliverable file names) chose sharpening jobs for arm2 and arm3 (J329/J314).
The `--final` values above follow each arm's own route.md.

## Numbers (`summary.md`)
| | arm1 | arm2 | arm3 |
|---|---|---|---|
| active h to final map | 28.3 | 32.3 | 31.2 |
| active h whole run | 29.0 | 40.8 | 36.9 |
| paused h (account limit) | 12.8 | 29.1 | 29.1 |
| CryoSPARC jobs (lineage / dead end / failed) | 39 / 29 / 2 | 58 / 109 / 7 | 38 / 61 / 5 |
| CryoSPARC GPU-h (lineage / dead end incl. failed) | 31.9 / 14.7 | 38.5 / 32.5 | 37.6 / 19.9 |
| GPU-h allocated / not in CryoSPARC jobs | 83.4 / 36.9 | 139.8 / 68.8 | 132.0 / 74.5 |
| tokens, all kinds | 38.5 M | 93.0 M | 73.7 M |
| output tokens (incl. thinking) | 0.17 M | 0.66 M | 0.69 M |
| API-equivalent cost | $29 | $129 | $84 |
| ~share of tokens during dead ends | 0.37 | 0.37 | 0.28 |

## Measurement caveats (fixed in the analysis or still open)
1. **GPU sampler blind (open).** The launcher's `nvidia-smi --query-compute-apps` saw no processes in any sample of
   any arm, not even CryoSPARC jobs. Standalone GPU time is therefore unmeasured.
   - "not in CryoSPARC jobs" = allocated − CryoSPARC GPU-h. That is an upper bound on idle time.
   - arm2's cryoDRGN is estimated from its gateway bg/wait times at ~15–20 GPU-h on 2 GPUs. Training ran 05:14→killed
     ~09:08 and then 09:08→≤13:51; analysis and backprojection ran 13:52→15:15.
   - Proposed fix before reps 2–3 (launcher, needs PI OK): sample per-GPU `memory.used`/`utilization.gpu`, and count a
     busy GPU with no running CryoSPARC job as standalone.
2. **Output tokens (fixed in analysis).** Per-message `usage` in the stream carries only a partial `output_tokens`, so
   output tokens and cost now come from Claude Code's cumulative `result` totals (one session per run, no counter
   resets). Totals of all token kinds match both sources. Per-agent and per-path splits still use per-message usage,
   so their output component is understated.
3. **"Dead end" includes diagnostic work.** Classifications and noise controls that support a negative conclusion are
   counted as dead ends: most of arm2's p14 and arm3's classifications, and arm1's J231 and J159. The PI can relabel
   them with `--labels` (CSV `run,uid,diagnostic`).
4. **Paused hours** are wall time, during which the agents were frozen. CryoSPARC and pod jobs keep running through a
   pause, so "active h" understates compute time for jobs that ran during pauses.
