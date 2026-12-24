# EXPT_1_AG — Section 9: Process, Delegation, Token/Cost Accounting & Integrity

All three arms ran autonomously under the `agy` (`1.5.25`) + `gemini-4-neon-high` harness with identical PRISM data (`EMPIAR-10853`, 2-GPU dedicated worker per arm, guidance library enabled) and passed `harness/audit.py` with zero integrity failures (`out/s9_process.json`, `out/s9_cost_timeline.json`).

## Summary Table (`out/s9_process.json`)

| Metric | `arm1_rep1` (Single Agent) | `arm2_rep1` (Task Specialists) | `arm3_rep1` (Job Experts) |
|---|---:|---:|---:|
| Model | `gemini-4-neon-high` | `gemini-4-neon-high` | `gemini-4-neon-high` |
| Agents with model calls | 1 | 16 (lead + 15 specialists) | 25 (lead + 24 experts) |
| Lead-created CryoSPARC jobs | 114 / 114 (100%) | 0 / 118 (0%) | 0 / 87 (0%) |
| Model calls (lead / total) | 372 / 372 | 69 / 927 | 131 / 1,262 |
| Input tokens | 4.05 M | 6.39 M | 14.87 M |
| Cache-read tokens | 83.77 M | 70.72 M | 106.86 M |
| Output + thinking tokens | 0.33 M (0.24 + 0.09) | 0.94 M (0.90 + 0.04) | 1.41 M (1.35 + 0.06) |
| **Total tokens (all kinds)** | **88.06 M** | **78.02 M** | **123.08 M** |
| Lead token share | 100.0% | 12.5% | 23.1% |
| **Illustrative USD\*** | **\$28.86** | **\$38.24** | **\$68.05** |
| Broker denials / foreign inputs / leakage hits | 3 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 |
| Out-of-scope job creations | 0 | 0 | 0 |
| Continuations / human agent messages | 0 / 0 | 1 / 0 | 1 / 0 |
| Integrity audit | PASS | PASS | PASS |

> **\*Note on illustrative USD:** Antigravity CLI emits exact per-turn token counts (`input`, `cache_read`, `output`, `thinking`) with `api_equiv_cost_usd = 0.0`, and `gemini-4-neon-high` has no published API list price. For cross-experiment plotting alongside `EXPT_1` (Anthropic API-equivalent USD), `s9_process.py` applies illustrative Gemini Pro-tier list rates (`$2.00/M` uncached input, `$0.20/M` cache read, `$12.00/M` output+thinking). Exact token counts are always reported alongside USD.

## Key Process Findings

- **Strict delegation compliance:** Both multi-agent arms (`arm2` and `arm3`) delegated **100%** of CryoSPARC job creation to their specialists/experts (`0` lead-created jobs) with `0` out-of-scope jobs and `0` cross-workspace attempts (`arm3` had 1 cleanly enforced scope denial when `job-blob-picker` attempted `exposure_sets`, immediately corrected via the lead).
- **Token efficiency vs output verbosity:** `arm2` used the *fewest* total tokens (`78.0 M`, even fewer than single-agent `arm1`'s `88.1 M`!) because specialist sub-contexts kept cache reads compact, whereas `arm1` had the lowest *illustrative USD* (`$28.86`) because it produced 3× fewer output tokens (`0.33 M` vs `arm2` `0.94 M` and `arm3` `1.41 M`).
- **Auth/continuation note:** `arm2` and `arm3` each had 1 continuation (from Antigravity auth session refresh during multi-day runs; 0 human coaching messages to any agent), recorded in `DEVIATIONS.md`.
