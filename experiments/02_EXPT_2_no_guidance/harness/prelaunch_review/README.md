# EXPT_2 pre-launch review package

Everything here is **post-render**, copied out of `runs/`, with every
placeholder resolved. These are the actual bytes the agents receive — not the
templates. Generated from `runs/arm{1,2,3}_rep1`; reps 2 and 3 differ only in
the run identifier.

Nothing has been launched.

## What the lead agent receives at t=0

| File | arm1 | arm2 | arm3 | What it is |
|---|---|---|---|---|
| `CLAUDE.md` | 3,164 w | 3,164 w | 3,164 w | project brief (charter) + TOOLS. Inherited by every agent. |
| `ORG.md` | 25 w | 339 w | 375 w | organisation note + roster. **Top-level session only**, via `--append-system-prompt-file`. |
| `KICKOFF.txt` | 779 w | 779 w | 779 w | the collaborator's handover; the t=0 prompt. |
| `CONTINUE.txt` | 50 w | 50 w | 50 w | resume prompt after an interruption. |
| `settings.json` | 41 w | 53 w | 53 w | tool permissions. |

Also in each run directory (not reproduced here): `sequences/` (6 FASTA),
`run.json` (manifest + SHA-256 of every file), and for arms 2–3
`.claude/agents/*.md`.

**There is no `guidance/`, no `LIBRARY.md`, no PDF and no dataset-facts
document.** Total context at t=0: arm1 = 4,018 words. EXPT_1's lead carried
~39,000 words in `LIBRARY.md` alone.

## Specialist briefs (what a delegate actually sees)

- `arm2/task-specialist-07.md` — representative slot
- `arm2/new-task-specialist.md` — the generic
- `arm3/job-expert-07.md` — representative slot
- `arm3/new-job-expert.md` — the generic

Slots differ from their siblings **only by index**; verified by hashing all 15
(and all 29) with the index normalised.

## Diffs

`diffs/arm1_vs_arm2.diff`, `diffs/arm2_vs_arm3.diff`, `diffs/arm1_vs_arm3.diff`.

Read them with this in mind: the raw diffs show `CLAUDE.md`, `KICKOFF.txt` and
`CONTINUE.txt` differing, but **every one of those differences is the run
identifier** (`arm1_rep1` vs `arm2_rep1`) and the work-directory path derived
from it. Those are per-run values, not arm differences.

Normalising the run identifier and hashing proves it:

```
file            arm1         arm2         arm3         verdict
CLAUDE.md       7cd69688b5   7cd69688b5   7cd69688b5   IDENTICAL across arms
KICKOFF.txt     286d46db8a   286d46db8a   286d46db8a   IDENTICAL across arms
CONTINUE.txt    259fa1b5a2   259fa1b5a2   259fa1b5a2   IDENTICAL across arms
ORG.md          56f4c953ae   1eb4379b07   41dc9de403   differs (structural)
settings.json   c997bce7ad   d4e0615945   d4e0615945   differs (structural)
```

So the only things that vary between arms are the **organisation note + roster**
and the **subagent permissions** — the manipulation, and nothing else. Note
arm2 and arm3 share a `settings.json` hash (both orchestrators); arm1 differs
because subagents are denied outright.

## Leakage greps

`greps.txt` holds both, re-run against this rendered tree:

1. **Run directories** — `10853 | EMPIAR | EMD | 7S8L | 2.45 | Cao | ZINC | Nature`
   over 247 files: **EMPTY**.
2. **CryoSPARC metadata** as the agent would receive it, each field passed
   through `deident.outbound` exactly as the gateway does: 15 fields, **4
   leaking before aliasing, 0 after**.
