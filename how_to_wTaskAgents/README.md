# Running a cryo-EM dataset with a lead agent and task specialists

A setup for handing a dataset to an agent. One Claude Code session acts as
project lead: it plans the processing, hands work to a roster of subagents
("task specialists"), reads what they report, and decides what to do next. It
runs unattended for days and hands in maps, masks, FSC curves and a written
account of the route it took.

It has taken a 12,299-movie GPCR–G-protein dataset from motion-corrected
micrographs to final maps in about 42 hours on two H200s, unattended.

Everything here is written so you can read it yourself, and so you can hand it
to an agent and have the agent build the same thing against *your* cluster,
*your* CryoSPARC instance and *your* sample.

## Read in this order

| File | For | What it covers |
|---|---|---|
| `01_HOW_IT_WORKS.md` | you | the architecture: who sees what, why the division of context is the whole design |
| `02_SETUP.md` | **your agent** | hand this to Claude Code in an empty directory; it interviews you and builds the run |
| `03_ENVIRONMENT.md` | you + agent | wiring it to a CryoSPARC instance and a compute system |
| `04_RUNNING.md` | you | the launch command, the flags that matter, the continue loop, what to watch |
| `05_GETTING_GOOD_RESULTS.md` | you | the setup choices that decide how well it works, and how to read what it hands you |

`templates/` holds the files a run directory is made of, with `{PLACEHOLDERS}`.
`examples/` holds a complete filled-in run, as actually launched.
`scripts/` holds a renderer, a run loop, and a reference scoped CryoSPARC client.
`library/` holds the reference knowledge the agent works from: a starter set of
~44 units on tools, principles, pitfalls and diagnostics; a builder that renders
them per-area and per-tool; and a script that dumps *your* CryoSPARC's job
register, which must be generated rather than shipped. Read `library/README.md`
— the third row of its table is the part nobody can ship for you.

## The shortest possible description

A run directory contains:

```
run/
  CLAUDE.md          project brief + a description of the machine   -> lead AND every specialist
  ORG.md             how the lead works + the specialist roster     -> lead only
  .claude/agents/*.md  one file per specialist                      -> that specialist only
  .claude/settings.json  permissions                                -> everyone
  KICKOFF.txt        the opening message, written as a colleague    -> lead, as the first prompt
  CONTINUE.txt       the resume message                             -> lead, on restart
  sequences/, etc.   whatever the project needs on disk
```

You start `claude -p` in that directory with `KICKOFF.txt` as the prompt. The
lead plans, delegates with the `Agent` tool, reviews, and writes its results
under `deliverables/`. When it has handed in everything the brief asks for it
creates a `DONE` file. A supervisor loop outside checks for `DONE` and, if the
session ended without it, resumes the same session with `CONTINUE.txt`.

That is the entire mechanism. Everything else here is about making the four
context channels say the right things.

## Before you point it at anything

- **It runs with `--dangerously-skip-permissions`**, unattended, for days.
  Read `03_ENVIRONMENT.md` §3 and decide what it can reach *before* you start,
  not after.
- **Give it a new, empty CryoSPARC workspace of its own.** Everything it makes
  goes there, so you can read the whole history afterwards and delete it in one
  action if you need to.
- **It is not a replacement for knowing what you are doing.** It produces a map
  and an argument for that map; both need the same scepticism you would apply
  to a student's. `05_GETTING_GOOD_RESULTS.md` §5–§6 covers the two results it
  will overstate.
- **Budget days, not hours**, and a supervisor process that survives your
  laptop closing.

## Quick start

```bash
# 1. what your CryoSPARC can actually do  (generated, never shipped)
CS_LICENSE=... CS_HOST=... CS_EMAIL=... CS_PASSWORD=... \
    python3 library/dump_job_register.py --out library/build/job_register

# 2. the reference notes the specialists work from
python3 library/build.py                          # -> library/build/by_topic, by_tool

# 3. the run directory
cp scripts/project.example.json myproject.json    # then replace every value
python3 scripts/render.py myproject.json ~/runs/my_run
cp -r library/build/by_topic ~/runs/my_run/guidance
cp library/build/job_register/index.md ~/runs/my_run/guidance/

# 4. read every file in ~/runs/my_run, especially CLAUDE.md, then
./scripts/run_lead.sh ~/runs/my_run
```

Do not skip the reading step. The rendered `CLAUDE.md` is the agent's entire
picture of your machine, and every error in it costs hours.

Built with Claude Code 2.1.316, model `claude-opus-5-5`, CryoSPARC v5.1.2.
