# The library: what the agent needs to know

An agent arrives knowing cryo-EM in general. It does not know **which job types
your CryoSPARC actually has**, **what your other software can do on your
machine**, or **how your group processes this kind of sample**. Those are three
different problems with three different answers.

| Knowledge | Where it comes from | Why |
|---|---|---|
| What job types exist, their parameters, inputs and outputs | **Generated** from your instance — `dump_job_register.py` | Version-specific. A stale list is worse than none: the agent plans around a parameter that no longer exists, queues it, and finds out an hour later. |
| What RELION / cryoDRGN / Topaz / crYOLO / ChimeraX / Phenix can do, general principles, known pitfalls, what to look at | **Shipped** — `units.yaml`, ~44 units, rendered by `build.py` | Transfers between projects. This is the starter library; extend it. |
| What a good 2D class of *your* particle looks like, your box size, your contaminant, your settings, what "good enough" means here | **Yours to write.** Nobody can ship it. | This is the part that decides whether the run is good or mediocre — see `../05_GETTING_GOOD_RESULTS.md` §2. |

The first is a fact about the machine. The second is the field. The third is
you, and it is the one that is missing by default.

---

## 1. Generate the job register

```bash
CS_LICENSE=... CS_HOST=... CS_EMAIL=... CS_PASSWORD=... \
    python3 dump_job_register.py --out build/job_register
```

Writes `index.md` (every job type: type, title, category — small, put it in the
run directory), `by_category/*.md` (every parameter with its default — large,
use as lookup), and `register.json`.

`index.md` is the file that stops the agent inventing job types that do not
exist on your instance. Regenerate it when you upgrade CryoSPARC.

If you implemented the scoped `cs` client (`../scripts/cs_reference.py`), the
agent can also ask at runtime with `cs job-spec <type>`, and then `index.md`
alone is enough in the run directory.

## 2. Build the reference notes

```bash
python3 build.py                 # -> build/by_topic/ and build/by_tool/
```

`units.yaml` holds one unit per piece of knowledge. `build.py` renders them two
ways from the identical list — by processing area and by tool — and fails the
build if either rendering drops a unit, duplicates one, or alters its text.

- **`by_topic/`** is what you inline into a task specialist's agent file. A
  specialist that owns picking wants everything about picking, whatever tool
  it is done with.
- **`by_tool/`** is a lookup, and the seed for a specialist organised around
  one tool.

Copy what you want into `<run>/guidance/` and point `CLAUDE.md` at it with the
`{GUIDANCE_POINTER}` slot.

## 3. Write the part that is yours

This is the hour that matters. Add units to `units.yaml` in the same shape:

```yaml
- id: X01
  topic: P07
  tool: 2D Classification
  kind: diagnostic
  text: >
    Good 2D classes of our complex show ... Top views look like ... The class
    that shows only ... is the dissociated form and should go.
```

Rules that keep the library useful, enforced by `build.py` where it can be:

1. **Descriptive, never imperative.** "X can be used to…", "Our group uses X
   with Y because Z" — not "Run X with Y". The agent chooses its own route; a
   unit in the imperative reads as an order and it stops reasoning. The build
   rejects units starting with `Run`, `Use`, `Set`, `Make`, …
2. **One unit = one piece of knowledge, readable alone.** No "as above".
   Restate values; name the upstream step in words. Units get split across
   files, and a specialist may see only one of them.
3. **One topic, one tool** per unit (`_general` if no tool).
4. `kind` is what lets you ship or withhold a whole category at once
   (`--exclude-kinds observation,finding`). The ten kinds are listed at the top
   of `units.yaml`.

Units worth writing first, in order of value:

- `diagnostic` — what you look at to tell whether a step worked, and what the
  good and bad versions look like. The agent is working from plots and class
  averages; this is how it reads them.
- `pitfall` — the failure you have personally hit, and its signature.
- `context` — your sample: composition, tags, what is cleaved, expected
  symmetry, known preferred orientation, the usual contaminant.
- `reference` — the settings your group actually uses, with the reason.
- `rationale` — when a choice applies and when it does not.

`units.yaml` ships with one unit marked `EXAMPLE OF A SAMPLE-SPECIFIC UNIT —
REPLACE THIS WITH YOURS` (`K204`), as a model for the first kind.

### If nothing is written down yet

Most groups have none of this on paper. Ask these five questions and write the
answers up as units — twenty minutes of someone's time, and it is the highest-
value twenty minutes in the whole setup:

1. **What does a good 2D class of this particle look like, and what does the
   common junk class look like?** Including the view that is real but rare, and
   the one people keep throwing away by mistake. → `diagnostic`, P07
2. **What goes wrong with this sample, and how do you spot it?** Preferred
   orientation, a contaminant, dissociation, a bad ice regime. → `pitfall`,
   with the signature you actually look for
3. **What do you already know works?** Box size, picking diameter, extraction
   binning, mask parameters, the refinement job you reach for first.
   → `reference`, with the reason
4. **What is in the particle, exactly?** Chains, tags, what is cleaved,
   deglycosylation, micelle, nucleotide state, expected symmetry. → `context`
5. **What would make you say this run succeeded?** In terms of something
   measurable about a map. → `context`, and it should match the brief's goal

Write each answer as its own unit, in the descriptive voice, with the values
restated rather than cross-referenced.

## 4. Software notes

The installed-software table in `CLAUDE.md`'s TOOLS section says what exists
and the exact command. The `by_tool/` notes say what each one is *for*. Keep
them separate: TOOLS is verified fact about the machine, the library is
knowledge about the field, and mixing them means a stale fact in TOOLS looks
like advice.

The shipped units cover CryoSPARC job types plus RELION, cryoDRGN, Topaz,
crYOLO, cryoFILTER, ChimeraX and Phenix at the level of "what it is for and
when it helps". They do not cover command-line syntax — put that in TOOLS,
where you can verify it, or let the agent read `--help`.

## 5. Checking what you built

```bash
python3 build.py --ids           # unit ids in the output, for editing
wc -w build/by_topic/*.md        # per-area size; a specialist inlines one of these
```

A specialist's agent file is ~180 words of role plus its inlined section.
Sections of 200–800 words work well. Much more and the specialist starts
treating the library as the task.
