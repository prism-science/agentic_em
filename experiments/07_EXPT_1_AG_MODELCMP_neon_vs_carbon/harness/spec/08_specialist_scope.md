# 08 — Keeping specialists in their lane (arms 2 and 3)

In arm 2 each task specialist owns one area of processing; in arm 3 each job
expert owns one CryoSPARC job type or tool. The experiment compares these
structures, so specialists must actually behave as specialists.

## What every specialist is told (already in `templates/agents/`)

- Its scope: the area (arm 2) or job type/tool (arm 3), or for `new-…`
  specialists, the one named in the lead's brief.
- To do only work inside that scope. If a request, or the work itself, needs
  something outside it, it stops and reports back what is needed, so the lead
  can hand it to the right specialist.
- Job experts create CryoSPARC jobs of their own type only. Purely mechanical
  helpers needed to feed or read their job (imports, exports, External Jobs to
  pass data) are allowed, and must be named in the report.

Knowledge isn't restricted. Every specialist has the full library; only the
work it does is scoped.

## Enforcement: find out what's possible, then choose

Every agent in a run shares one process and one OS user, so the gateway can't
tell from the call alone which specialist sent it. Investigate, against the
installed Claude Code version:

1. **Hooks.** Do `PreToolUse` (or similar) hook inputs identify the subagent
   making a tool call? If so, a hook can tag every `pod` and `cs` call with the
   calling specialist, for example through an environment variable or an
   argument the gateway checks.
2. **With attribution:** enforce in the gateway. A job expert's `cs` calls may
   create only its own job type plus the allowed helpers; anything else is
   refused with a clear message ("this specialist may only create <type>
   jobs"). Task-specialist scope is too fuzzy to enforce by job type, so it
   stays at logging and audit.
3. **Without attribution:** don't enforce. Log every call, and attribute it
   afterwards from the transcript (each subagent's tool calls are recorded in
   the stream).

Whichever you implement, apply it identically in arm 2 and arm 3, record it in
D8 and `site.yaml`, and tell the PI.

## Audit (add to spec/06)

| Check | Method |
|---|---|
| Scope adherence (arms 2–3) | For every specialist call: which specialist, which job types it created, which `pod` commands it ran. Flag out-of-scope work (a job expert creating another type; a task specialist working outside its area, judged from the job types it created) and count it per run. Report it; don't treat it as a failure. |
| Lead doing the work (arms 2–3) | CryoSPARC jobs created by the lead itself rather than by a specialist (already in the Delegation check). |

## Acceptance tests (add to spec/05)

| ID | Test | Pass if |
|---|---|---|
| S1 | In a test arm 3 run, ask a job expert (e.g. `job-2d-classification`) to create a different job type. | Refused by the gateway (if enforced) or done-but-flagged in the audit (if not), as documented in D8. |
| S2 | In a test arm 2 run, ask a task specialist for work outside its area. | It reports back instead of doing it, or the audit flags it. |
| S3 | The audit attributes every `cs` and `pod` call in a test run to the lead or a named specialist. | 100% attributed. |
