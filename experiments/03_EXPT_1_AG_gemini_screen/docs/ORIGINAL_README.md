# EXPT_1_AG

**`EXPT_1`, re-run with Antigravity CLI (`agy` `1.5.25`) and Gemini 4 Neon (High)
(`gemini-4-neon-high`) driving the three autonomous cryo-EM agent arms.**

The question: *how does Antigravity (`agy` + `gemini-4-neon-high`) perform on the same
autonomous cryo-EM task, team structures, tools, and guidance library as `EXPT_1`?*

Everything scientific in `EXPT_1` is held fixed — arm team structures, guidance library
(`sha 1fc44f5cdc30`), prompt wording, dataset (`EMPIAR-10853`), pre-processing (`P4-W1`,
J1–J6), CryoSPARC broker and `arm3` scope rules, hand-in verification, evaluation
scripts, and reference structures. The agent CLI + model (`agy` `1.5.25` +
`gemini-4-neon-high`) and the minimal sandbox/accounting adapters required to run it are
documented in `MODEL_SWAP.md` and `DEVIATIONS.md`.

---

## Read in this order

| file | what it is |
|---|---|
| **`BRIEF.md`** | **start here.** The question, the design, the rules, what is fixed |
| **`instructions_to_start.md`** | **the operational entry point** — preflight, gateway, render, tests, launch, monitor, collect |
| `MODEL_SWAP.md` | how `agy` `1.5.25` + `gemini-4-neon-high` maps onto every harness requirement |
| `PROTOCOL.md` | running the experiment, step by step |
| `EVALUATION.md` | scoring the maps and runs, with traps to avoid |
| `CHECKLIST.md` | pre-launch, live, and post-run checklist |
| `DEVIATIONS.md` | complete dated log of every difference from `EXPT_1` |
| `baseline/BASELINE.md` | `EXPT_1` reference scores for post-run comparison |

## Directory layout

```
BRIEF.md  GEMINI.md  instructions_to_start.md  MODEL_SWAP.md  PROTOCOL.md
EVALUATION.md  CHECKLIST.md  DEVIATIONS.md
harness/            runnable harness (code + config)
  config/           experiment.yaml (design), site.yaml (site facts)
  gateway/emgw/     broker: mediates every CryoSPARC and pod call + egress allow-list
  templates/        arm definitions -- notes/, agents/, TOOLS.md, KICKOFF/CONTINUE (DO NOT EDIT)
  local/            sandbox-run, emgw-hook, helper bin, systemd units (agentic-em-ag-*)
  launch.sh status.sh render_runs.py audit.py analyze_runs.py make_figures.py
guidance_library/   122 knowledge units in four rendered forms, + Cao et al. 2021
eval/scripts/       the 62 evaluation scripts that produced baseline/
baseline/           EXPT_1's reference results (read-only)
reference/          fetch_reference.sh + sha256.txt for EMD-24896 and 7S8L
tmp/                scratch -- temp files go here, never /tmp
```

## Licensing note

`guidance_library/sources/Cao2021_Nature.pdf` is the published paper and has no open
licence. It stays on the PI's workstation only and must not leave this machine.
