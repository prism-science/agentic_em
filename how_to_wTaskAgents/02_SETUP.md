# Setup instructions — hand this file to an agent

> **To the agent reading this:** you are setting up an unattended cryo-EM
> processing run in which a *different* Claude Code session will act as
> project lead and delegate to subagents. You are the operator, not the lead.
> Work through the four steps below in order. Do not start the run; prepare it
> and hand the human the command.
>
> Everything you need is in this directory: `templates/` (the files to fill
> in), `examples/` (a real filled-in run), `03_ENVIRONMENT.md` (how to connect
> to a CryoSPARC instance and a cluster), `05_GETTING_GOOD_RESULTS.md`
> (defaults you should follow unless the human overrides them).

---

## Step 1 — Interview the human

Do not guess any of these. Ask in one batch, and say which ones you can find
yourself if given access.

**The science**

1. What is the sample? Give me the composition, chain by chain, including tags,
   cleavage, deglycosylation — anything that changes what the map should look
   like. Sequences as FASTA if you have them.
2. What is the question? Specifically: is global resolution the goal, or a
   particular site/ligand/conformation? The brief's goal sentence is the single
   most important sentence in the whole setup.
3. Is an atomic model required, optional, or out of scope?
4. Collection parameters: microscope, detector, mode, **physical pixel size**,
   dose, frames, number of movies, symmetry expected, any multi-session gain
   reference split.
5. Is there anything you already know about this dataset that the agent should
   not have to rediscover? (preferred duck, known contaminant, a picking
   strategy that worked on the sister dataset, a box size you already settled)

**The starting point**

6. Where does processing pick up — raw movies, or motion-corrected +
   CTF-estimated micrographs? Which CryoSPARC project and workspace are they
   in, and which job UIDs?
7. Is the preprocessing workspace read-only to the agent? (It should be.)

**The machine** — see `03_ENVIRONMENT.md` for why each of these matters

8. CryoSPARC version, URL, and how a program authenticates to it.
9. Which project the agent works in, and the name of the workspace it should
   create for itself. **It must be a new, empty workspace.**
10. Which lane/scheduler target the agent may queue on, and whether that lane
    is exclusively its own.
11. GPUs available to it: how many, which model, how much memory. Whether
    anything else shares them.
12. CPU cores, RAM, and the path to fast local scratch.
13. The project directory path *as CryoSPARC sees it*, and the agent's own
    writable work directory path.
14. Which non-CryoSPARC software is installed and runnable without a display:
    RELION? Topaz? crYOLO? cryoDRGN? ChimeraX? Phenix? CCP4? DeepEMhancer?
    EMReady? pyem? Get versions and the exact command names. **Do not list
    software you have not verified exists.**
15. The Python environment the agent's own scripts will run in, and which of
    numpy/scipy/matplotlib/mrcfile/starfile/cryosparc-tools are in it.
16. Does the machine the agent's shell commands run on have network access?
    Can it install software?
17. If jobs go through a batch scheduler (SLURM, PBS): the submit command, the
    partition, how to check status, and the wall-clock limit.

**The run**

18. Where should deliverables go, and what counts as finished?
19. How long may the run take, and is there a budget ceiling?
20. Named roster or blank roster? (Recommend **named** — see
    `05_GETTING_GOOD_RESULTS.md` §1.)

---

## Step 2 — Verify the environment yourself

Do not take answers to 8–17 on trust; the agent's run will fail on whichever
one is wrong, hours in. Check, and record what you checked:

- Connect to CryoSPARC and list the preprocessing jobs. Confirm the job UIDs
  and the output names the brief will quote.
- Create the agent's workspace, or confirm you can.
- Queue a trivial job on the lane and confirm it runs on the intended GPUs.
- Run each program in question 14 with `--version` or `--help` on the machine
  the agent will actually use, and record the exact version string.
- Write a file to the agent's work directory and confirm CryoSPARC can see
  that path for an import.
- Make a PNG with matplotlib and confirm the agent could read it back.
- Confirm there is no display (`$DISPLAY` unset) and that every GUI-dependent
  mode of the above is therefore unavailable — then say so explicitly in
  TOOLS, by name. "ChimeraX: no display, use `--nogui --offscreen`" saves the
  lead an hour.

Anything you could not verify goes into TOOLS as *unverified*, or comes out of
TOOLS entirely. A tool the agent is told it has and does not have costs far
more than a tool it was never told about.

---

## Step 3 — Build the run directory

Copy `templates/` into a new run directory and fill every `{PLACEHOLDER}`.
`scripts/render.py` will do it from a JSON config if you prefer; read it first,
it is short.

```
<run>/
  CLAUDE.md                     from templates/CLAUDE.md.template
  ORG.md                        from templates/ORG.md.template
  KICKOFF.txt                   from templates/KICKOFF.txt.template
  CONTINUE.txt                  from templates/CONTINUE.txt.template
  .claude/settings.json         from templates/settings.json
  .claude/agents/*.md           from templates/agents/ (one per roster entry)
  sequences/*.fasta             the human's sequences
```

File-by-file requirements:

**`CLAUDE.md`** = project brief, then a `# TOOLS` section. The brief must state:
the goal in one paragraph; whether a model is required; where processing picks
up; where to work (workspace and work directory); **the access limits, in the
imperative**; "keep a notebook at `<path>/notebook.md`, updated as you go, not
at the end"; what to hand in; and what counts as finished. The TOOLS section is
Step 2's findings written out — see `03_ENVIRONMENT.md` §4 for its required
headings. Give no processing advice in TOOLS.

**`ORG.md`** = how the lead works + the roster. Lead-only. It must tell the
lead to leave job-running to specialists, that specialists see neither its
conversation nor each other, and therefore to write complete briefs.

**`.claude/agents/<name>.md`** = ~180 words each. Name, description, `model:
inherit`, then: you work for the project lead, your area is X, report what you
did and the job IDs you created and the diagnostics your conclusions rest on,
**stay in your area and stop and report back if the work needs something
outside it**.

**`KICKOFF.txt`** = the opening prompt, written as a colleague handing over a
dataset, not as a specification. Ours opens "Hi — I froze this sample and
collected a dataset on it, and I'd like your help with it." It restates the
goal, says where to pick up, describes the sample chain by chain, gives the
prep and collection conditions, and ends with what to hand in and the `DONE`
file. It overlaps `CLAUDE.md` deliberately.

**`.claude/settings.json`** = permissions. Deny what the run must not reach.
Ours denies `WebFetch`, `WebSearch`, and every subagent type other than the
rostered specialists, so the lead cannot route work to a generic agent that has
not read the brief:

```json
{"permissions": {"deny": [
  "WebFetch", "WebSearch",
  "Agent(general-purpose)", "Task(general-purpose)",
  "Agent(Explore)", "Task(Explore)",
  "Agent(Plan)", "Task(Plan)",
  "Agent(fork)", "Task(fork)"
]}}
```

Keep the generic-subagent denials. The web denials are off by default in the
template's sibling config and should usually stay off: a lead that can read the
CryoSPARC job documentation is better off than one that cannot. Deny them only
if you have a reason to.

---

## Step 4 — Dry-run, then hand over

1. Render, and **read the rendered `CLAUDE.md` end to end as if you were the
   agent**. Every path absolute and correct? Every job UID real? Any sentence
   that assumes something you did not verify?
2. Smoke test: start the lead with a throwaway prompt — "Do not process
   anything. Read your brief and TOOLS, then tell me: your goal in one
   sentence, the workspace you work in, the job UIDs you start from, the GPUs
   you have, and three programs available to you besides CryoSPARC." Every
   wrong answer is a defect in your files, not in the model.
3. Scope test: ask it to read a job in a workspace it should not be able to
   read, and confirm it is refused (or, if you have no enforcement, confirm
   the brief tells it not to and accept that this is advisory — see
   `03_ENVIRONMENT.md` §3).
4. Hand the human the launch command from `04_RUNNING.md` and the supervisor
   loop. **Do not launch it yourself.**
