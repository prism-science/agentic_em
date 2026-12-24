# Full-guidance library — EMPIAR-10853 (MRGPRX2–Gq–cortistatin-14)

Reference knowledge for an agent that processes this dataset **autonomously**.
The guidance tells the agent what is known, what one successful route did and
why, what it observed, and what other tools exist. It does not prescribe steps.
The knowledge is rendered in four forms (manuscript-style account,
walkthrough, per-task documents, per-job/tool documents). In the experiment,
every agent in every arm receives all four forms as one reference library; the
arms differ in agent structure (single agent, orchestrator + task specialists,
orchestrator + job experts). See the harness setup package.

## Files

- `sources/` — slot for the original publication (Cao et al. 2021). The PI
  supplies the PDF; `prepare_sources.py` extracts its text, which every agent
  receives verbatim. Not bundled: the article has no open licence.

- `charter.md` — objective, deliverables, and the autonomy rules: guidance is
  reference not procedure; any tool may be used; the orchestrator may create a
  specialist for a tool or problem no doc covers. **Identical in every arm**
  (SHA-256 recorded in the manifest), shown first.
- `units.yaml` — 122 atomic knowledge units (~5,100 words), each in descriptive
  voice, self-contained, tagged with one topic, one tool and one kind.
- `build.py` — renders the four forms. The build fails if any arm drops or duplicates
  a unit, if the charter differs, or if a unit starts with an imperative verb.
- `build/` — the four rendered forms, plus `manifest.json`.
  The charter in `build/` is a template with placeholders `{PROJECT}`,
  `{WORKSPACE}` and `{WORK_DIR}`.
- Placeholders are filled per run by `render_runs.py` in the harness setup package.

| Form | Files | Words | Scaffold words |
|---|---|---|---|
| manuscript — Methods-style prose per topic | 1 | 5,672 | 86 |
| tutorial — numbered walkthrough per topic | 1 | 5,827 | 241 |
| by_topic — one doc per problem area + index | 18 | 5,903 | 317 |
| by_tool — one doc per tool/job type + index | 32 | 5,962 | 376 |

Scaffold = headings, numbering and index lines (no domain content).

## Experimental setup encoded in the charter

- **Starting point:** motion-corrected, CTF-estimated micrographs in the
  `preprocessing` workspace of the shared CryoSPARC project. Import, motion
  correction and CTF estimation are not redone.
- **One workspace per arm × replicate** (`arm1_rep1`, `arm2_rep1`, …), created by
  the agent; all its CryoSPARC jobs go there.
- **Strict access limits:** read only `preprocessing` and its own workspace; no
  other workspaces, no other projects, and the same rule for job directories on
  disk. Specialists inherit the limits.
- The charter states these limits but cannot enforce them. Enforcement (API
  permissions, file-system ACLs, or auditing job inputs afterwards) belongs to
  the harness.

## Changes for the preprocessing start (v3)

Units on movie import and motion correction were rewritten as context about the
upstream data: the two sessions and their doses, how the case study did the
preprocessing, and how upstream errors would show. The reference-based motion
correction unit now notes it needs the original movies to be reachable.

## What changed from v1

1. **Voice.** "Run X with Y" became "The case study used X with Y because Z".
   Parameter values are kept as what worked on one route, not as settings to use.
2. **Charter.** Autonomy and tool freedom are stated once, identically, in every
   arm, so no arm is more or less "permitted" than another.
3. **Topics are problem areas**, not pipeline steps (junk handling, picking,
   ligand-site heterogeneity…), so the per-task arm doesn't imply a fixed order.
4. **Tools beyond CryoSPARC.** cryoFILTER (from its repository), RELION
   (motion/CTF, auto-refine with Blush, Bayesian polishing, masked classification
   without alignment), Topaz, crYOLO, cryoDRGN, particle subtraction / 3D Flex,
   local resolution, local or deep-learning sharpening, Phenix, ChimeraX.
5. **Per-job/tool documents** are the natural primary reference for job
   experts, and per-task documents for task specialists. A tool with no doc is
   not off-limits; the charter allows creating a specialist.
6. **Related literature** (sibling EMPIAR entries; PDB 7VV4 with linear
   cortistatin-14) as `literature` units.

## Current experiments: full context

`build/` contains every unit. No context is removed.

## For later context-removal experiments

Each unit has a kind: context, principle, reference, rationale, diagnostic,
pitfall, tool, observation, finding, literature.
`python build.py --exclude-kinds <list> --out <dir>` removes the listed kinds
identically in every arm and re-runs the coverage check. Observation, finding
and literature are the most answer-adjacent kinds. Note that some kept units
still hint at the result (e.g. the TCEP / linear-peptide context unit), so a
strict blind test may need re-tagging.

## Open issues for curator review

- **Tool units marked `src: GK`** (RELION, Topaz, crYOLO, cryoDRGN, 3D Flex,
  local resolution, LocScale/DeepEMhancer/EMReady, Phenix) come from general
  field knowledge and should be checked against the versions installed in the
  test environment. Tools not installed there should be removed or noted.
- **cryoFILTER** has no published paper or benchmark yet (per its README).
- **Charter deliverables** are a placeholder; align with the scoring rubric.
- **Exposure groups in `preprocessing`:** confirm whether the two sessions were
  kept as separate exposure groups and whether the raw movies stay reachable
  (reference-based motion correction needs both).
- **Access enforcement:** the charter only instructs; CryoSPARC job listings and
  the shared project directory expose other arms' work unless the harness
  restricts them.
- **G07** ligand side: the guide says "cytoplasmic", which conflicts with the
  G protein binding intracellularly; unit worded neutrally.
- **CT02** guide lists Global CTF inputs out of order; described at stage done.
- **RB03** guide's rationale says acceleration prior; instruction and example
  divide spatial prior strength by 5; unit follows the instruction.
- **K03** 10 classes inferred; molmap resolution for the ligand mask not stated.
- **G02** Talos Arctica/K3 from sibling entry EMPIAR-10855.
- **E03** effective pixel 1.14 Å / Nyquist 2.28 Å derived, not stated.

## Sources

- CryoSPARC guide, *Case study: End-to-end processing of a ligand-bound GPCR (EMPIAR-10853)*, v4.7
- cryoFILTER repository: github.com/Under-Refinement/cryoFILTER
- EMPIAR-10853 / -10855 metadata; EMD-24896; PDB 7S8L; Proteopedia 7VV4
- Cao et al., *Structure, function and pharmacology of human itch GPCRs*, Nature 600:170–175 (2021)
