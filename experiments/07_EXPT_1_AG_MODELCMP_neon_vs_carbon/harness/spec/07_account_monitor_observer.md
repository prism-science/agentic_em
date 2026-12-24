# 07 — One Claude account, a monitor, and an observer

## Three arms on one Claude account

All runs use the PI's single Claude account (the PRISM account) on the
workstation. Sharing an account is fine: Claude Code sessions don't see each
other's conversations. What *can* leak between sessions is local state on the
workstation: the user-level `~/.claude/` (settings, CLAUDE.md, memory, session
history) and the files on disk. Isolation therefore works like this:

- **Separate OS user per run**, for example `em-a1r1` … `em-a3r3`, each with its
  own home directory and its own Claude Code configuration directory
  (`CLAUDE_CONFIG_DIR`, if the installed version supports it, or a separate
  `HOME`). No run can read another's run directory, configuration or
  transcripts (spec/03 R5).
- **Same account credentials, given to each run by the launcher.** Find out
  how Claude Code authenticates non-interactively with this account, for
  example a long-lived token (`claude setup-token`, then
  `CLAUDE_CODE_OAUTH_TOKEN`) for a subscription, or `ANTHROPIC_API_KEY` for an
  API account. Confirm against `claude --help` and the docs. The launcher
  injects it into each run's environment; it is never written into run
  directories, the repo or the guidance.
- **Shared limits are a fairness risk.** Three arms on one account share its
  usage and rate limits. Under a subscription, the arms could be paused by
  plan usage windows; under an API key, by rate limits. Record every
  throttling event per run (time waited, error) so it can be accounted for,
  and report the account type and its limits in D8. If throttling is
  frequent, tell the PI. Options include an API key with higher limits, or
  staggered but balanced scheduling.

## The monitor (deterministic, sees everything, says nothing)

The "super orchestrator" is a **program, not an agent**: the launcher plus a
monitor loop, running as the gateway user. It:

- starts the three arms at the same time, then each arm's replicates in
  sequence (spec/04), creating and deleting pods;
- watches each run (process alive, last activity, `DONE` file, pod health,
  throttling) and writes `harness/results/state.json`;
- resumes a run that stopped early, with **only** the fixed `CONTINUE.txt`
  (spec/04), the same for every arm;
- records accounting (GPU hours, tokens, wall clock) and collects results.

It never sends a run anything other than `KICKOFF.txt` and `CONTINUE.txt`, never
summarises one run to another, and never adjusts a run based on another run's
progress. `harness/status.sh` prints its state for the PI.

## The observer (an LLM, read-only, reports to the PI)

Optionally, the PI can start a Claude Code session with
`harness/prompts/04_observer.md` to get a readable summary of all runs. The
observer:

- runs as its own OS user (`em-observer`), with **read-only** access to
  `harness/results/`, `harness/logs/` and `state.json`, and write access only
  to `harness/reports/observer/`;
- has no access to the gateway (`pod`, `cs`), actl, CryoSPARC or the run
  directories, and can't signal or restart processes;
- describes, and doesn't judge or advise. Its reports go to the PI only.

Its reports can't reach the arms: the runs' users can't read
`harness/reports/`.

## Acceptance tests (add to spec/05 results)

| ID | Test | Pass if |
|---|---|---|
| K1 | Start three test sessions at once, as three run users, with the shared account credentials. | All authenticate; none can read another's config directory or transcripts. |
| K2 | Look for the account token or key in each run directory, in the repo and in `harness/runs/`. | Not found; only the launcher's environment for that process holds it. |
| K3 | Force a throttling event (or simulate one) in a test run. | It is recorded in that run's accounting with the time waited. |
| O1 | As `em-observer`: read results and state, write a report. | Works. |
| O2 | As `em-observer`: use `pod` or `cs`, write into a run directory or `harness/results/`, signal the launcher. | All refused. |
| O3 | As a run user: read `harness/reports/observer/`. | Permission denied. |
