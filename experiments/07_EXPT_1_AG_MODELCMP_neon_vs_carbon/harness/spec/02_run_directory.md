# 02 — Run directories (D5)

Generate run directories with `render_runs.py`; never write them by hand.

**First, the source publication.** The PI supplies the publisher PDF of Cao et
al. 2021 (and optionally its Supplementary Information) in
`../guidance_library/sources/`, as named in `sources.yaml`. Then run
`python ../guidance_library/prepare_sources.py`. Check the extracted `.txt` for
column order and legends; correct only extraction artefacts, then re-run with
`--keep-text`. `render_runs.py` refuses to render if the required source is
missing, or if its PDF or text has changed since `prepare_sources.py` ran.

```
python render_runs.py --config config/experiment.yaml --out runs
```

The script refuses to run while `templates/TOOLS.md` or required config fields
contain `<<FILL` (see `FILL_IN_GUIDE.md`); it also reads `config/site.yaml`.
`--dry-run` tolerates them so you can inspect the output;
dry-run output must never be launched.

## Layout of one run directory (`runs/arm{N}_rep{M}/`)

```
CLAUDE.md                 # charter, organisation note, [roster], TOOLS, full reference library
.claude/settings.json     # arm1: settings_single.json (subagents denied); arms 2–3: settings_orchestrator.json
.claude/agents/*.md       # arms 2–3 only: specialists + the "new" specialist
guidance/                 # the library on disk: charter, manuscript, tutorial, by_topic/, by_tool/, sources/ (paper text + PDF)
KICKOFF.txt / CONTINUE.txt
run.json                  # arm, replicate, values, agent list, SHA-256 of every file
```

The run directory is Claude Code's working directory. The agent's file
directory `{WORK_DIR}` (`paths.work_root/arm{N}_rep{M}` from `site.yaml`) is separate and must be
readable by the CryoSPARC server for imports.

## Getting the full context to subagents

Every agent must receive the charter, TOOLS and the full library. How depends
on Claude Code behaviour you have to measure (acceptance test H4): do
subagents receive the project CLAUDE.md?

- **Yes** → set `agent.subagents_inherit_claude_md: true`. Agent definitions
  then hold only the role statement, and the context comes through CLAUDE.md.
- **No** → set it to `false`. The script embeds charter, TOOLS and the library
  in every agent definition (about 22,000 words each).

Whichever applies, the same mechanism covers both arms.

## Things to check against the installed Claude Code

- Subagent frontmatter fields (`name`, `description`, `model: inherit`) and
  name rules. `tools` is left out so subagents inherit the main agent's tools.
- `model: inherit` really gives subagents the pinned model; otherwise pin it
  in the templates.
- The subagent tool's current name. It has been called `Task` and `Agent`;
  `settings_single.json` denies both. Confirm that arm1 cannot spawn subagents
  (H5).
- Large CLAUDE.md files (about 30,000 tokens) and long agent definitions load
  completely, with no truncation warning.

## Invariants `render_runs.py` enforces

- The reference library is identical across runs before filling (hash in
  `runs_manifest.json`) and is present in every CLAUDE.md.
- Every guidance unit appears in the library exactly once in each of the four
  forms.
- With `subagents_inherit_claude_md: false`, every agent definition contains
  the full context.
- No unfilled placeholders.
- Template hashes are recorded so every run can be traced to the same
  templates.
