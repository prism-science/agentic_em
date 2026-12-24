# The environment: two interfaces, three patterns

Everything site-specific reduces to two questions:

1. **How does the agent drive CryoSPARC?** (create jobs, set parameters,
   connect inputs, queue, wait, read the event log, pull outputs)
2. **How does the agent run everything else?** (its own Python, RELION, Topaz,
   ChimeraX, Phenix — on a GPU, on data it cannot copy to itself)

Pick an answer to each, then write it down in TOOLS. The writing-it-down is not
optional: the lead and every specialist work only from what TOOLS says.

---

## 1. Driving CryoSPARC

### Option A — `cryosparc-tools` directly (simplest)

Put `cryosparc-tools` in the agent's Python environment, put the credentials in
its environment, and tell it so in TOOLS:

```
CryoSPARC v5.x. Log in from Python with cryosparc-tools:
    from cryosparc.tools import CryoSPARC
    cs = CryoSPARC(license=os.environ["CS_LICENSE"], host=..., base_port=39000,
                   email=os.environ["CS_EMAIL"], password=os.environ["CS_PASSWORD"])
    project = cs.find_project("P12")
Work only in workspace W7. Do not touch any other workspace or project.
```

Honest about what this is: the access limits become **advisory**. The agent can
reach the whole instance and is asked not to. For your own project on your own
instance that is usually fine. For a shared instance holding other people's
work it is not.

### Option B — a scoped client (more work, real enforcement)

A command-line client, `cs`, that acts for the agent in exactly one project and
one workspace and refuses everything else with `DENIED: <reason>` and exit code
13. The agent never holds credentials and cannot import cryosparc-tools against
the server. The verb surface the lead and specialists actually used:

```
cs info                              scope, lane, project, workspace
cs workspace-create                  idempotent
cs list-jobs [preprocessing|own]
cs job J5                            type, status, params, inputs, outputs + counts
cs job-types ; cs job-spec class_2D_new
cs create <type> --title T --param k=v --input slot=J5.exposures    -> prints new UID
cs set-param J12 k=v ; cs connect J12 slot J6.out ; cs disconnect J12 slot
cs queue J12 ; cs wait J12 [--timeout S] ; cs kill J12 ; cs clear J12
cs log J12 --tail 50                 event log; each plot listed with an event id
cs log-image J12 <event_id> > fsc.png
cs files J12 [subdir] ; cs download J12 <file> > out
cs load-output J5 exposures --to-pod data/J5_exposures.cs
cs external-create / external-add-input / external-add-output / external-save
```

`scripts/cs_reference.py` is a starting-point implementation of that surface on
top of cryosparc-tools, with the scope checks. **It has not been tested against
one CryoSPARC instance — read it, test every verb, and treat it as a sketch,
not a product.**

Whichever option you choose, three things are worth copying:

- **`external-*` matters more than it looks.** It is how anything computed
  outside CryoSPARC — a particle subset chosen in Python, a cryoDRGN
  classification, a cryoFILTER result — gets back in as a connectable output.
  Without it the agent's only route back is an import job, and it will corner
  itself.
- **Interactive job types need a non-interactive path.** Select 2D Classes,
  Inspect Picks and Curate Exposures normally need the web UI. Tell the agent
  the three ways through, in TOOLS, by name: parameters
  (`selected_templates=0,3,7`, the `auto_threshold_*` family), the job's
  interactive actions once queued and `waiting`, or its own selection saved as
  an External job. Without it a run stalls at the first 2D job, indefinitely.
- **Say how file paths in `.cs` datasets resolve.** They are relative to the
  project directory; the agent cannot work that out from the data.

---

## 2. Running everything else

Three patterns, in increasing order of isolation and effort.

### Pattern 1 — one machine (recommended to start)

The agent's `Bash` tool runs on a box that can see the data, has the GPUs, and
can reach CryoSPARC. Nothing to build. TOOLS describes the box.

Costs: the agent's own long-running commands compete with CryoSPARC jobs for
the same GPUs, and it has whatever filesystem access your account has.

### Pattern 2 — agent local, compute remote

The agent runs where you are; heavy work goes elsewhere over `ssh` or a batch
scheduler. Give it **one documented command**, not raw ssh, so there is a
single place to add limits later:

```
compute run  '<cmd>'            run and wait, stdout comes back
compute bg   NAME '<cmd>'       background; survives disconnects
compute wait NAME               block until done, print exit code + log tail
compute status NAME ; compute jobs ; compute kill NAME
compute push LOCAL REMOTE ; compute pull REMOTE LOCAL
compute info                    what it can see
```

This is exactly what our `pod` command did, and the `bg`/`wait` pair is the
important half: see §5.

With SLURM, `compute bg` becomes `sbatch` and `compute wait` becomes a poll on
`sacct`. Tell the agent the partition, the wall-clock limit, and what happens
when a job is pre-empted — it will plan around a 12 h limit if it knows about
it and be destroyed by one if it does not.

### Pattern 3 — containerised per-run pod (maximum isolation)

A per-run Kubernetes pod with the GPUs, a read-only mount of the data, a
read-write mount of the run's work directory, and no network; the agent reaches
it only through `pod run|bg|push|pull`. This is what lets several independent
agents share one CryoSPARC server safely. It is a lot of machinery, and for a
single run on your own data you almost certainly do not need it.

---

## 3. Scoping — decide this before you start

The agent will be running with `--dangerously-skip-permissions` for days. Before
you start, decide what it can reach, and prefer mechanism over instruction:

- **A new, empty workspace of its own.** Non-negotiable. Everything it makes
  goes there, so you can read the whole history afterwards and delete it in one
  action if you need to.
- **Preprocessing read-only.** It should not be able to re-queue or clear your
  existing jobs.
- **Raw data read-only**, through a mount if you can.
- **One writable directory**, named in the brief, which is also visible to
  CryoSPARC so imports work.
- **Credentials out of reach** if the instance is shared (Option B above).
- **Deny the generic subagent types** in `.claude/settings.json`, so work
  cannot be routed to an agent that has not read the brief.

The brief states these limits in the imperative, which helps. But if nothing
is enforcing them, say it to yourself out loud: *the access rules in my brief
are a request.* That is an acceptable position on your own project and a bad
one on a shared instance.

---

## 4. Writing TOOLS

TOOLS is the second half of `CLAUDE.md` and goes to everyone. A working one is
~2,100 words under these headings; keep the headings, because agents learn to
look things up under them:

```
## Where you are            the machine, and the one or two commands that reach compute
## Where you may look       workspaces, directories, and what is off limits
## CryoSPARC                version, how to reach it, the full verb surface, refusal behaviour
###   Interactive jobs      the three non-GUI routes, by job type
## Compute                  GPUs, cores, RAM, scratch, lane, who shares what
## Resource use             limits, and *how to wait without burning tokens*
## Paths                    data, project dir, work dir, Python env
## Installed software       a table: program | version | exact command | GPU?
                            plus an explicit "not installed or not usable here" line
## Seeing images            how to make a PNG and get it in front of the agent's eyes
## Network                  yes or no, and whether it can install software
```

Two headings people leave out and shouldn't:

**Seeing images.** An agent that cannot look at a micrograph, a 2D class stack
or an FSC curve is processing blind. Spell out the loop — make the PNG where
the data is, bring it back, open it with `Read` — and give recipes for
micrographs, class averages, map slices, offscreen ChimeraX renders, and
pulling the plots CryoSPARC already made out of the event log. The example in
`examples/example_CLAUDE.md` spends 25 lines on this; it is worth every one.

**Installed software, with versions and the exact command.** Including the
negative space: *"RELION 5.1.1 is installed but the Blush, ModelAngelo and
class-ranker weights are not"* stops a specialist spending two hours on
`--blush`.

---

## 5. The waiting problem

A cryo-EM job runs for hours. An agent that checks on it every two minutes
burns tokens and finishes no sooner. Put this in TOOLS verbatim, adjusted to
your commands:

> Don't spend tokens waiting. Jobs can run for many hours, and checking on a
> running job again and again uses tokens without making it finish sooner. To
> wait for a CryoSPARC job or a background job, run `cs wait J…` or
> `compute wait NAME` as a background command (Bash with `run_in_background`,
> timeout 7200000 ms, the longest allowed) and carry on, or end your turn: you
> are told when it finishes. If the job is still running when that command
> stops, start another wait.

This requires that `wait` actually blocks — build it that way. And see
`04_RUNNING.md` for the environment variable that stops Claude Code reaping
those background waits out from under the lead.
