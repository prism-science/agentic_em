# EXPT_MON — Arm2 + External Supervisory Monitor (`arm2m`) on EXPT_1 & EXPT_2

`EXPT_MON` runs a new arm (**`arm2m`** = Arm2 orchestrator + 16 task specialists **plus an independent, read-only External Supervisory Monitor**) on **EXPT_1** and **EXPT_2** **concurrently**, driven by **Antigravity CLI (`agy` `1.5.25`)** pinned to **`gemini-4-neon-high`** (**Gemini 4 Neon (High)**).

## Concurrent Arms

| Run | Condition | Guidance Library | Roster | De-identification | Pod / Lane (2× H200 each) | CryoSPARC Workspace (`P4`) |
|---|---|---|---|---|---|---|
| `e1_arm2m_rep1` | **EXPT_1** | ON (`sha 1fc44f5cdc30`, 34,513 words) | 15 named task specialists + `new-task-specialist` | OFF (matches EXPT_1 / EXPT_1_AG) | `cryosparc-worker-mone1-0` / `mon_e1` | `mon_e1_arm2m_rep1` |
| `e2_arm2m_rep1` | **EXPT_2** | OFF (zero guidance, 6 chain FASTAs) | 15 neutral slots (`task-specialist-01..15`) + `new-task-specialist` | ON (`X2_C14`, `/project`, `/data/movies`) | `cryosparc-worker-mone2-0` / `mon_e2` | `mon_e2_arm2m_rep1` |

Total concurrent GPU footprint for `--reps 1`: **2 pods × 2 H200 = 4 NVIDIA H200 GPUs**.

## External Monitor Architecture

- **Outside the project, zero job execution:** Runs as a dedicated host-side daemon (`agentic-em-mon-monitor.service`, socket `EXPT_MON/run/mn-<run>.sock`). Each monitor turn invokes a persistent `agy 1.5.25` (`gemini-4-neon-high`) conversation inside its **own separate read-only `bwrap` sandbox** with **NO `gw.sock`, NO `cs`, NO `pod`, NO shell/write/edit/web/subagent tools** (`monitor-hook` allows ONLY read-only `view_file` / `list_dir` / `find_by_name` / `grep_search` strictly under `/home/monitor/run/snapshots/`).
- **Full multi-agent visibility:** At each checkpoint, the host service stages a read-only snapshot containing:
  - `00_IMMUTABLE_REFERENCE/` — original charter, org note/roster, and kickoff (captured once, SHA-256 verified)
  - `01_DIGEST.md` — active/frozen time, compaction alerts, CryoSPARC job graph & GPU-hours, gateway summary, deliverables checklist, prior interventions & `monitor-ack` replies
  - `02_LEAD_COT.md` — orchestrator's full chain-of-thought (`thinking`), messages, tool calls, and compaction checkpoints
  - `03_SUBAGENTS_COT/` — every task specialist's brief, full chain-of-thought (`thinking`), tool outputs, compactions, and replies
  - `04_LOGBOOKS_AND_OUTPUTS/` — local sandbox notes + PRISM `$WORK_DIR` file tree, `notebook.md`, `deliverables/README.md`, `deliverables/route.md`, FSC tables, and `cryosparc_jobs.json`
- **Event-driven + periodic triggers (active time only):**
  1. **Context Compaction (`compaction`)** — immediate **synchronous** checkpoint in `PreInvocation` whenever a native `agy` `CHECKPOINT` compaction step (or >35% context token drop) occurs in the orchestrator, catching compaction amnesia before the next action.
  2. **Subagent Compaction (`subagent_compaction`)** — asynchronous checkpoint if any task specialist compacts.
  3. **Periodic (`scheduled`)** — asynchronous checkpoint every **30 active minutes** (quota pauses & kube token lapses excluded).
  4. **Final Audit (`final`)** — synchronous checkpoint at orchestrator `Stop` (`NO_TOOL_CALL`, `fullyIdle`).
- **Prompt parity & steering protocol:** Arm2 prompts are **byte-identical** to baseline Arm2 (no upfront monitor disclosure). When the monitor emits `"verdict": "steer"`, `PreInvocation` injects `[EXTERNAL MONITOR — MON-NNN]` into the orchestrator only (never subagents) and requests acknowledgement via `monitor-ack MON-NNN "<response>"`. Unacknowledged notes re-deliver after 5 lead invocations and block `Stop` up to 3 times (strictly bounded; fail-open on errors).
- **Strict leakage isolation:** `PathGuard` blocks `eval_*`, `reference*`, `EMD-*`, `7S8L`, `EXPT_1/*`, `EXPT_2/*`, `EXPT_1_AG/*`, and `.agentic_em_private*`. For `e2_arm2m`, all staged snapshots and outgoing steering notes also pass through `deident.outbound` + `deident.scan`.

## Services & Layout

- `agentic-em-mon-gateway.service` — `cs`/`pod` broker + egress proxies (`gw-*`, `eg-*`, `me-*` in `EXPT_MON/run/`)
- `agentic-em-mon-monitor.service` — external monitor daemon (`mn-*` in `EXPT_MON/run/`)
- `agentic-em-mon-launcher.service` — runs `e1_arm2m` and `e2_arm2m` concurrently, handles quota pauses, collects results + monitor logs/brain transcripts into `EXPT_MON/harness/results/<run>/`
