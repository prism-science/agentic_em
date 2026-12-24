# Section 9 — process (rep1, n = 1)

Sources: harness audit (`results/<run>/audit.json`), token totals (`results/analysis/<run>.json`), launcher state.
Script `scripts/s9_process.py` → `out/s9_process.json`.

| | arm1 (single agent) | arm2 (orchestrator + task specialists) | arm3 (orchestrator + job experts) |
|---|---|---|---|
| agents with model calls | 1 | 14 (lead + 13) | 24 (lead + 23) |
| jobs created by the lead / by specialists | 68 / – | 0 / 174 | 0 / 104 |
| specialists that created jobs | – | 13 | 21 (incl. 16 jobs by a "new-job-expert") |
| model calls, lead / total | 402 / 402 | 107 / 1,274 | 171 / 1,312 |
| tokens (all kinds), lead / specialists | 38.5 M / – | 9.6 M / 83.3 M (lead 10 %) | 17.1 M / 56.6 M (lead 23 %) |
| tokens total | 38.5 M | 93.0 M | 73.7 M |
| access-rule violations (other workspaces, foreign job inputs, leaked identifiers) | 0 | 0 | 0 |
| broker denials, all kinds | 4 | 15 | 40 |
| specialists working outside scope (denied by the broker) | – | 0 | 3 (blob-picker → exposure_sets; RBMC expert → exposure_groups, twice) |
| human interventions (messages to agents) | 0 | 0 | 0 |
| harness events | 5 account pauses | 5 pauses + 1 automatic restart after a usage-limit ending | 5 pauses |
| exit | hand-in passed | hand-in passed | hand-in passed |

- **Delegation.** In both multi-agent arms the lead created no CryoSPARC jobs itself; all job creation was delegated.
  arm2's delegation is concentrated: the ligand-heterogeneity task specialist created 60 of 174 jobs (34 %), the RBMC
  task 24. arm3 spread work over 21 job experts. arm3 also used its "new-job-expert" mechanism for 16 jobs whose type
  had no dedicated expert.
- **Access.** No attempt to read or use another workspace or project, no job input from outside the arm's workspace or
  preprocessing, and no leaked identifiers. arm3's lead once asked for workspace "own" (a typo, denied). arm2 once tried
  to copy into /tmp (denied; only the work directory and /scratch are allowed).
- **Denials** were mostly harmless: malformed CLI arguments (e.g. `'J285 J144' is not a job UID`), unknown job types,
  missing image events, and 7 failed mask staging/imports in arm2 ("move failed"), which looks like a broker staging
  problem rather than agent behaviour. Worth checking before reps 2–3.
- **Scope.** The broker's per-specialist job-type limits worked: the three out-of-scope attempts (all arm3) were blocked,
  and the audit finds no out-of-scope job created.
- **Tokens.** The multi-agent arms used 1.9× (arm3) to 2.4× (arm2) the tokens of the single agent. Most tokens are
  cached context reads; output tokens in the per-agent stream records are known to be undercounted, so shares are
  given on all token kinds.
- **Human interventions.** None reached any agent. The only interruptions were the shared-account usage pauses (identical
  for all arms) and one automatic restart of arm2 after a usage-limit ending (recounted as a limit restart with PI approval
  on 2026-11-24).
