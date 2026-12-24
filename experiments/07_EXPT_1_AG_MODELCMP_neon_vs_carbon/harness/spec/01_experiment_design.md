# 01 — Experiment design

## Question

Given the same full knowledge, does the **agent structure** change how well an
agent processes cryo-EM data autonomously?

## Arms

| Arm | Harness | Predefined agents |
|---|---|---|
| arm1 | **Single agent.** It does all the work itself. Subagents are disabled. | none |
| arm2 | **Orchestrator + task specialists.** One specialist per processing task (problem area), plus `new-task-specialist` for areas none of them covers. | 15 + 1 |
| arm3 | **Orchestrator + job experts.** One expert per CryoSPARC job type or external tool, plus `new-job-expert` for job types or tools none of them covers. | 29 + 1 |

In arms 2 and 3 the orchestrator plans, delegates processing to specialists,
reviews their reports and decides next steps. It may inspect results itself
but delegates creating and running jobs. This role comes from the fixed
organisation note; the audit measures how far it was followed (spec/06).

## Same full context for every agent

Every agent in every arm (the single agent, orchestrators, every specialist,
and the "new" specialists) receives the same full context:

1. the **charter**: objective, starting point, workspace and access rules,
   deliverables;
2. **TOOLS**: the platform and installed-software reference written by the
   setup agent;
3. the **full reference library**: the same body of knowledge in four forms —
   a manuscript-style account, a step-by-step walkthrough, one document per
   processing task, and one document per job type or tool. This includes the
   dataset and archive facts (EMPIAR-10853, EMD-24896, PDB 7S8L, related
   entries), the CryoSPARC case study's route, and the other tools such as
   cryoFILTER, RELION, Topaz, crYOLO and cryoDRGN;
4. the **original publication** of these data, Cao et al., Nature 600:170–175
   (2021), as text extracted verbatim from the publisher PDF, plus the PDF on
   disk so agents can see figures such as the Extended Data processing flow
   charts.

The library is generated from `../guidance_library/` and is byte-identical across
runs before per-run values are filled in. A specialist's role statement points
to the library section most relevant to its role, but adds no knowledge.

## What differs between arms (the manipulation)

- The organisation note (`templates/notes/`).
- The roster and agent definitions (`templates/agents/`), whose role
  statements contain no domain knowledge.
- Subagents: off in arm1 (Task/Agent tool denied), on in arms 2 and 3.

## What must be identical across arms

- Full context, as above.
- `KICKOFF.txt` and `CONTINUE.txt` templates.
- Model, pinned to an exact model ID, for every agent including subagents.
- Claude Code version, local sandbox image, pod image and digest, installed
  software.
- Tool permissions, apart from the subagent tool in arm1.
- Server access through the same gateway (`pod` and `cs` commands) with the
  same scope rules; no raw `actl` for any agent.
- Compute (4 GPUs per run, same lanes and resources) and resource policy:
  nothing capped (GPU hours, tokens, wall clock), everything counted
- Network policy: no web access in any arm.
- No memory carried between runs; a fresh Claude Code configuration each time.
- Starting state: the same `preprocessing` workspace and an empty own
  workspace.

## Replicates and order

Replicates per arm come from `config/experiment.yaml`. Runs are named
`arm{N}_rep{M}`; this is both the CryoSPARC workspace title and the run
directory name. Each arm has one pod with 4 GPUs (spec/00). The three arms run
at the same time, so they meet the same server conditions. Within an arm,
replicates run one after another, each in a freshly created pod. The seed in
`experiment.yaml` fixes any remaining order choices (for example which arm's
pod is created first) and is recorded.

## Points to record

- The model may already know about the CryoSPARC case study or the published
  structure. This is the same for every arm.
- In arms 2 and 3 the full context is processed once per subagent call, so
  token use is higher. Record tokens per run; cost is an outcome, not
  something to equalise.
