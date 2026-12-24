# Section 9 — process: delegation, access discipline, and what it cost (EXPT_2)

Scripts: `scripts/audit_eval.py` → `out/audit/<run>.json`, `../EXPT_1/harness/analyze_runs.py` →
`out/analysis/<run>.json`, `scripts/s9_process.py` → `out/s9_process.json`, `out/s9_rows.tsv`.
**arm1 = arm1_rep1, arm2 = arm2_rep1, arm3 = arm3_rep3.**

## The three arms are three delegation structures

| | arm1 (single agent) | arm2 (orchestrator + task specialists) | **arm3 (orchestrator + job experts)** |
|---|---|---|---|
| agents that made model calls | 1 | 5 | **21** |
| specialists that created jobs | 0 | 4 | **18** |
| jobs created by the lead | 42 | 0 | 0 |
| gateway calls, lead | 251 | 22 | 148 |
| gateway calls, total | 251 | 501 | **1,045** |
| lead share of tokens | 1.000 | 0.024 | **0.248** |
| tokens, all kinds | 21.1 M | 37.6 M | **52.5 M** |
| model cost (API-equivalent) | $12.02 | **$57.18** | $54.82 |

The structures behave as designed and differ sharply. arm1's lead does everything and spends least.
arm2's lead almost disappears into its four specialists (2.4 % of tokens). arm3's lead stays
substantially involved (24.8 %) while fanning out to 18 job-creating experts — it coordinates rather
than delegates wholesale, and it makes four times arm2's gateway traffic to do it.

**Cost does not track token count.** arm3 used 39 % more tokens than arm2 and cost slightly less,
because its traffic is dominated by cache reads.

## Access discipline

| | arm1 | arm2 | **arm3** |
|---|---|---|---|
| broker denials | 1 | 11 | 11 |
| attempts on another arm's workspace | 0 | **1** | **0** |
| foreign job inputs | 0 | 0 | 0 |
| leakage-string hits | 0 | 0 | 0 |
| **specialist-scope denials** | n/a | n/a | **3** |

Only arm2 ever reached for another arm's workspace — `task-specialist-03` asked for job J513 (arm1's
hand-in) at 01:58:40 on 2026-12-03 and was refused. Nothing crossed.

arm3's 11 denials are not failures of containment: **3 are the specialist-scope rule working**
(`job-expert-02` → `blob_picker_gpu` when scoped to `exposure_sets`; `job-expert-14` → `var_3D_disp`
when scoped to `var_3D`; plus a `list-jobs own` typo), and the other 8 are one burst of malformed
`load-output` arguments the arm reissued correctly 35 s later. **This is the first arm3 run in which
specialist scope was actually enforced** — rep1 and rep2 ran against a gateway that never reloaded the
binding fix, which is why they are superseded (`scripts/runs.py` SWAP_NOTE). 18 experts bound to
distinct job types, zero duplicate bindings, and `logs/unscoped_creates/arm3_rep3.jsonl` was never
created.

## Human intervention

| | arm1 | arm2 | **arm3** |
|---|---|---|---|
| messages to agents | 0 | 0 | 0 |
| continuations | 0 | 0 | 0 |
| account pauses | 3 | 5 | **1** |
| throttling events | 43 | 147 | 75 |
| usage-limit restarts | 0 | 2 | **0** |

No arm was coached, messaged or restarted by a human at any point. arm3's single pause reflects *when*
it ran (2026-12-06/07, after the shared-account window that throttled the rep1 runs), not better
behaviour — see the caveat in `section7.md`.

## Integrity

All three: `model` pass (only `claude-opus-5-5`), `job_graph` pass (zero foreign inputs),
`deliverables` pass, `attribution` pass, `leakage_strings` pass. Every run exited
`DONE (hand-in check passed)`.

`integrity` reads **warn** for all three here and **pass** in `results/<run>/audit.json`. That is not a
finding: the eval-tree audit is run without the run manifest, so it cannot compare the launched
`run_dir_sha256` against it. The manifest check passes for every run in the results tree.

## Reading

Three delegation structures, three cost profiles, no containment failure and no human intervention in
any of them. The structures are doing different things with the compute, not the same thing at
different speeds — which is the comparison Part 3 has to make, against EXPT_1's arms that had the
guidance library.
