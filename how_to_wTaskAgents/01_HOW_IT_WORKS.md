# How it works

## The shape

One **lead** session (a normal `claude -p` run) and up to ~16 **task
specialists** (Claude Code subagents). The lead doesn't run CryoSPARC jobs
itself if the organisation note is doing its job; it plans, delegates, reads
the diagnostics that come back, and decides what to do next. Each specialist
owns one *area of processing* — picking, 2D, consensus refinement, local
refinement, sharpening — and is handed work in that area repeatedly, so it
accumulates context about that part of the project.

Specialists are plain markdown files in `.claude/agents/`. Nothing custom is
required: this is Claude Code's built-in subagent mechanism.

```
.claude/agents/task-p05-particle-picking.md
---
name: task-p05-particle-picking
description: Task specialist for Particle picking. Delegate work or questions in this area to this specialist.
model: inherit
---
You are the task specialist for **Particle picking** on a cryo-EM processing
project, working for the project lead. ...
```

The lead delegates with the `Agent` tool, naming `subagent_type:
"task-p05-particle-picking"` and writing a brief. The subagent runs in its own
context window, does the work, and returns a report.

## Who sees what — this is the design

Four channels carry context, and they have different audiences. Getting this
wrong is the main way the setup fails.

| Channel | Delivered as | Who sees it |
|---|---|---|
| `CLAUDE.md` — project brief + the machine description (TOOLS) | project memory, read automatically | **lead and every specialist** |
| `ORG.md` — how the lead works, plus the roster | `--append-system-prompt` on the lead's session only | **lead only** |
| `.claude/agents/<name>.md` | subagent system prompt | **that specialist only** |
| the brief the lead writes in each `Agent` call | the subagent's prompt | **that specialist, that task only** |

Two consequences follow, and both are load-bearing:

1. **A specialist cannot see the lead's conversation, its notebook, or any
   other specialist's report.** Its entire world is `CLAUDE.md` + its own
   agent file + the brief it was just handed. A thin brief produces a
   specialist that re-derives the project from scratch, or guesses. The
   organisation note says this explicitly, and it needs to:

   > Specialists don't see your notes or this conversation, so give each one a
   > complete brief: what its area is, the goal, the inputs (job IDs, files),
   > and what you need back.

2. **The machine description has to be in `CLAUDE.md`, not `ORG.md`**, because
   specialists are the ones actually running jobs. In a working setup
   `CLAUDE.md` is the project brief (~1,000 words) followed by a TOOLS section
   (~2,100 words) describing the hardware, how to reach CryoSPARC, the
   installed software table, how to look at images, and the access limits.
   Everyone gets it.

If you put `ORG.md` into `CLAUDE.md` to save a flag, every specialist receives
the roster and the delegation instructions, and they start delegating to each
other.

## The run loop

```
  render run dir
       |
       v
  claude -p  <- KICKOFF.txt        (session 1)
       |
       |  lead plans, delegates, waits on long jobs in background
       v
  session ends (idle, crash, usage limit, or finished)
       |
       +-- DONE file present and hand-in check passes? ---> stop
       |
       +-- otherwise: claude -p --resume <session-id>  <- CONTINUE.txt
```

The lead signals completion by creating an empty `DONE` file. The supervisor
then checks the hand-in is actually there (maps, half maps, masks, FSC,
`route.md`, a `deliverables/README.md`) before accepting it; if something is
missing it appends one line naming what is missing and resumes.

`CONTINUE.txt` is short on purpose:

> Your work was interrupted. Please pick up where you left off: read your
> notebook at `<path>/notebook.md` and check the current state of your
> workspace and of `<path>` first. ...

Which is why the brief insists on a notebook kept *as you go*. The notebook is
the only thing that survives a context reset. A run that keeps no notebook
cannot be resumed, only restarted.

## Why bother with specialists at all

- **Context.** A multi-day processing project does not fit in one context
  window. The lead's conversation compacts; a specialist's report is a
  compressed, already-summarised artifact that survives compaction. Delegation
  is the summarisation.
- **Parallelism.** Independent branches — two picking strategies, a
  classification pilot alongside a refinement — can run at once on the same
  GPUs.
- **Scope.** A specialist told "you do 2D classification, and if the work needs
  something outside that, stop and report back" is much less likely to wander
  off and restart the pipeline than a single agent with the whole project in
  front of it.

The cost is that every delegation is a chance to lose information at the
boundary. That is why the brief-completeness instruction is in `ORG.md`, and
why every specialist file ends with "report the CryoSPARC job IDs you created
and the diagnostics your conclusions rest on" — without it you get prose, and
prose is not checkable.

## How hard the lead leans on the team

Delegation is driven entirely by what `ORG.md` says, and the swing is large.
Give the lead a roster whose areas are **already named** and it will use most
of the team — on a GPCR dataset, 18 delegations across 13 specialists. Give it
the same roster with the areas left blank and "you decide how to divide the
work", and it invents three or four broad areas, delegates six times, and does
the rest itself — which is a single-agent run with extra steps.

Name the areas. `templates/roster_named.md` has a 16-area decomposition of a
single-particle project to start from.
