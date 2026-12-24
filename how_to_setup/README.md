# How to Set Up and Run the Best-Ranked Harness (`arm2mv`) on Your Data

[← Back to Master Research Log](../README.md)

This folder contains everything you need to run our top-performing autonomous cryo-EM architecture — **`arm2mv` (Lead Orchestrator + 15 Task Specialists + External Supervisory Monitor + Per-Task-Agent Validators)** — on your own CryoSPARC dataset.

![Harness Selection Summary](../docs/figs/harness_selection.png)

### Why `arm2mv`?
Across Experiments 1–7 on EMPIAR-10853 and Experiment 8 on *Hfx. volcanii* whole-cell lysate:
- **Arm 2 (Lead + Named Task Specialists)** gives clean context separation, parallel GPU execution, and strong resilience even with zero prior guidance (`EXPT_2`, `EXPT_HET1`).
- **+ External Supervisory Monitor (`arm2m`)** eliminated mirrored-hand deliveries (`0/4` vs ~33% unmonitored), rescued deadlocks and GPU under-utilization, cut active runtime by ~8 h, and lifted blind Library-OFF local peptide Q to `0.707` (`EXPT_MON`).
- **+ Per-Task-Agent Validators (`arm2mv`)** audited every specialist handoff *before* it reached the lead — catching deterministic/modeling errors in flight for only `+1.9 h` overhead, lifting consensus peptide Q by `+0.082`, local peptide Q by `+0.038`, and *de novo* GPCR register accuracy from `74% → 81%` (`EXPT_MON_VAL`).
- **Recommended Models:** **`gemini-4-neon-xhigh`** for the Lead, Task Specialists, and External Monitor; **`gemini-4-neon-high`** for Per-Task Validators (screened head-to-head in `EXPT_1_AG_MODELCMP`). *(Running Claude Code instead of Antigravity CLI? See [`how_to_wTaskAgents/`](../how_to_wTaskAgents/README.md) + [`oversight/`](../oversight/PLAN.md).)*

---

## Read in Order

| File | Audience | What It Covers |
|---|---|---|
| [`01_ARCHITECTURE.md`](01_ARCHITECTURE.md) | You | How the 3 layers (Team, External Monitor, Per-Task Validators) isolate context and prevent silent errors |
| [`02_SETUP_WITH_AGENT.md`](02_SETUP_WITH_AGENT.md) | **Your AI Agent** | Hand this file directly to Antigravity (`agy`) or Claude Code — it interviews you, verifies CryoSPARC & GPUs, and renders your run directory |
| [`03_RUNNING_AND_MONITORING.md`](03_RUNNING_AND_MONITORING.md) | You | Starting gateway/monitor/launcher services, watching live progress, resuming after pauses, and checking deliverables |
| [`04_BEST_PRACTICES.md`](04_BEST_PRACTICES.md) | You | Practical lessons from Experiments 1–8 (real-space vs FSC, `RELION --blush`, avoiding checklist satisficing, handedness, model register checks) |

---

## 5-Step Quickstart

### Prerequisites
- **Workstation / control host** (Linux, always-on, with `python3 >= 3.10`, `pyyaml`, `bubblewrap` (`bwrap`), and `systemd --user` linger or `tmux`).
- **Antigravity CLI (`agy`)** authenticated on the host (never inside the sandbox).
- **CryoSPARC v4.4+ / v5.x** with `cryosparc-tools` credentials, a **read-only** preprocessing workspace (`W1` with motion-corrected & CTF-estimated micrographs), and a **fresh, empty workspace** for the agent run.
- **GPU worker node / pod** (2× H200 / A100 / L40S recommended) with optional external cryo-EM tools installed offline (`RELION 5+` w/ `--blush`, `Topaz`, `crYOLO`, `cryoFILTER`, `cryoDRGN`, `Leopard-EM`, `ModelAngelo`, `Phenix`, `ChimeraX --nogui`).

### Step 1 — Describe your dataset and cluster
Copy [`config/project.example.json`](config/project.example.json) to `my_project.json` and fill in your sample details, sequences, preprocessing job UIDs, CryoSPARC workspace/lane, GPUs, and verified external tools.

```bash
cp how_to_setup/config/project.example.json my_project.json
```

*(Tip: skip editing by hand — open an agent session and tell it to follow [`02_SETUP_WITH_AGENT.md`](02_SETUP_WITH_AGENT.md).)*

### Step 2 — Render your run directory
```bash
python3 how_to_setup/scripts/render_project.py my_project.json ~/runs/my_dataset_run
```

This creates a complete run directory with the 4 separated context channels:
```text
~/runs/my_dataset_run/
├── GEMINI.md                # Shared brief + TOOLS (seen by lead AND every specialist)
├── ORG.md                   # Lead-only delegation rules + 15-specialist roster
├── KICKOFF.txt              # Opening prompt to start the lead
├── CONTINUE.txt             # Short resume prompt after interruptions
├── run.json                 # Run metadata + allowed specialist roster (read by hooks)
├── monitor.yaml             # External Monitor + Per-Task Validator config
├── sequences/               # Your FASTA sequences (copied automatically)
└── .agents/agents/*.md      # 15 named task specialists + new-task-specialist
```

### Step 3 — Verify your environment (before launching!)
Run the preflight check and inspect the rendered `GEMINI.md` end to end:
```bash
bash how_to_setup/scripts/smoke_test.sh ~/runs/my_dataset_run
```
Every tool listed in `GEMINI.md` must actually work headless on your GPU worker. Remove anything you did not verify — listing a broken tool wastes hours.

### Step 4 — Wire the gateway, monitor, and hooks
The full battle-tested `arm2mv` runtime is bundled under [`harness/`](harness/):
- [`harness/emgw/`](harness/emgw/) — CryoSPARC/pod gateway broker (`broker.py`, `server.py`), External Monitor daemon (`monitor_service.py`, `monitor_core.py`), Two-Stage Per-Task Validator (`validator_core.py`), deterministic hand-in checker (`handin.py`), and supervisor loop (`launcher.py`).
- [`harness/hooks/`](harness/hooks/) — `emgw-hook` (wires `SessionStart`, `PreToolUse(send_message)` → Validator, `PreInvocation` → Monitor steering, `Stop` → Final Audit, and the 16 MiB lead inline-media guard), `monitor-hook` (strict read-only sandbox allowlist), `monitor-ack`, and `bwrap` runners (`sandbox-run`, `monitor-run`, `validator-run`).
- [`harness/systemd/`](harness/systemd/) — Example `systemd --user` services so multi-day runs survive terminal disconnects.

### Step 5 — Launch and monitor
Start the gateway and monitor services, verify `sandbox-selftest`, and start the launcher loop (details in [`03_RUNNING_AND_MONITORING.md`](03_RUNNING_AND_MONITORING.md)). Budget **1–4 days** depending on dataset size and heterogeneity.

---

## Directory Layout

```text
how_to_setup/
├── README.md
├── 01_ARCHITECTURE.md
├── 02_SETUP_WITH_AGENT.md
├── 03_RUNNING_AND_MONITORING.md
├── 04_BEST_PRACTICES.md
├── config/
│   ├── project.example.json         # Single config file for your dataset & cluster
│   ├── monitor.yaml                 # Production External Monitor + Per-Task Validator config
│   └── roster_15_specialists.md     # Standard 15-area cryo-EM specialist roster
├── templates/
│   ├── GEMINI.md.template           # Shared brief + TOOLS template
│   ├── ORG.md.template              # Lead-only orchestration + roster
│   ├── KICKOFF.txt.template         # Opening prompt
│   ├── CONTINUE.txt.template        # Resume prompt
│   └── agents/
│       ├── task-specialist.md.template
│       └── new-task-specialist.md
├── harness/
│   ├── emgw/                        # Gateway, External Monitor, Per-Task Validator, Launcher
│   ├── hooks/                       # agy lifecycle hooks + bwrap sandbox runners
│   └── systemd/                     # Example systemd user units
└── scripts/
    ├── render_project.py            # Renders a complete run directory from project.json
    └── smoke_test.sh                # Preflight verification script
```
