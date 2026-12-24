# `arm2mv` Architecture — Team + External Monitor + Per-Task Validators

[← Back to Setup Guide](README.md)

The winning harness separates **execution** from **oversight** across three isolated layers. Neither the lead nor any specialist is told upfront that oversight exists — oversight only intervenes when something actually drifts or fails a check.

```text
                         ┌───────────────────────────────────────────┐
                         │        EXTERNAL SUPERVISORY MONITOR       │
                         │  (Read-only bwrap sandbox · neon-xhigh)   │
                         │  • Sees immutable charter + live digest   │
                         │  • Runs every 30 active min + compaction  │
                         │    + final Stop audit                     │
                         │  • Injects [MON-NNN] steering into Lead   │
                         └─────────────────────┬─────────────────────┘
                                               │ PreInvocation injectSteps
                                               ▼
┌────────────────────────────────────────────────────────────────────────────┐
│  PROJECT LEAD / ORCHESTRATOR (agy · gemini-4-neon-xhigh · isolated bwrap)  │
│  Sees: GEMINI.md + ORG.md (lead-only via SessionStart) + KICKOFF.txt       │
│  Role: Plans pipeline, delegates to 15 specialists, reviews, writes route  │
└───────────────┬──────────────────────────────────────────▲─────────────────┘
                │ invoke_subagent (complete brief)         │ validated report
                ▼                                          │
┌──────────────────────────────────────┐   ┌───────────────┴─────────────────┐
│   15 NAMED TASK SPECIALISTS (+1)     │   │    PER-TASK-AGENT VALIDATOR     │
│   (agy · neon-xhigh · own context)   ├──►│ PreToolUse(send_message -> Lead)│
│   Sees: GEMINI.md + own agent file   │   │ • Stage 1: Deterministic check  │
│         + lead's brief ONLY          │   │   (real CS job UIDs & files)    │
│   Runs CryoSPARC + external tools    │   │ • Stage 2: Read-only LLM audit  │
│   via scoped gateway (cs / pod)      │   │   (neon-high, isolated bwrap)   │
└──────────────────────────────────────┘   │ • Blocks flawed handoff (<=2×)  │
                                           │   then escalates to Lead + Mon  │
                                           └─────────────────────────────────┘
```

---

## Layer 1 — Lead + 15 Named Task Specialists (`arm2`)

Four strict context channels keep multi-day runs coherent without context bloat:

| Channel | Mechanism | Who Sees It | Why It Matters |
|---|---|---|---|
| `GEMINI.md` | Project memory (brief + `TOOLS` section) | **Lead AND every specialist** | Specialists run the actual jobs, so hardware/CryoSPARC/software facts must live here |
| `ORG.md` | Injected at `SessionStart` for `rootConversationId` only (`emgw-hook`) | **Lead only** | Prevents specialists from trying to delegate to each other |
| `.agents/agents/<name>.md` | Subagent prompt | **That specialist only** | Locks scope ("stay in your area, report job IDs & diagnostics") |
| Delegation brief | `invoke_subagent` prompt | **That specialist, that task** | Specialists cannot see the lead's conversation or other specialists; briefs must carry concrete job UIDs, paths, and goals |

**Key lesson from Experiments 1–3:** Always give the lead a **named roster** (e.g. `task-p05-particle-picking`, `task-p09-consensus-refinement`, `task-p13-focused-refinement`, `task-p16-modeling-and-validation`). Leaving specialist slots unnamed causes the lead to under-delegate and behave like a bloated single agent.

---

## Layer 2 — External Supervisory Monitor (`monitor_core.py` + `monitor_service.py`)

Runs as a separate host-side daemon in its own **read-only `bwrap` sandbox** (no `cs`, no `pod`, no shell/write tools — `monitor-hook` allows read-only file inspection strictly inside staged `snapshots/`).

- **Triggers (active wall time only — pauses/quota freezes excluded):**
  1. **Context Compaction** (immediate synchronous check in `PreInvocation` when the lead compacts, preventing compaction amnesia).
  2. **Subagent Compaction** (async check when a specialist compacts).
  3. **Periodic** (every **30 active minutes**).
  4. **Final Audit** (synchronous check when the lead tries to finish at `Stop`).
- **What it inspects:** Staged snapshots containing the immutable charter/kickoff, `01_DIGEST.md` (job graph, GPU-hours, active time, deliverables, external-tool counts), lead chain-of-thought (`02_LEAD_COT.md`), specialist chain-of-thought (`03_SUBAGENTS_COT/`), and `$WORK_DIR` logbooks (`notebook.md`, `deliverables/`).
- **Steering & acknowledgement:** When real drift, deadlock, GPU idle waste, handedness omission, or premature stopping occurs, the monitor queues `[EXTERNAL MONITOR — MON-NNN]` into the lead's next `PreInvocation`. The lead acknowledges via `monitor-ack MON-NNN "<action taken>"`. Strictly bounded (`max_redeliveries: 3`, fail-open on errors) so it can never deadlock a run.

---

## Layer 3 — Two-Stage Per-Task-Agent Validators (`validator_core.py`)

Intercepts every specialist's `send_message` back to the project lead via `PreToolUse` in `emgw-hook`:

1. **Stage 1 — Deterministic Verification (fast, exact):**
   - Verifies every CryoSPARC job UID (`J\d+`) cited in the specialist's report actually exists in the run's workspace and matches its claimed status (`completed` vs `failed`).
   - Checks that claimed output files in `$WORK_DIR` / `deliverables/` exist on disk and are non-empty.
   - Flags out-of-scope access or atomic models built on low-resolution / k-means maps.
2. **Stage 2 — Read-Only LLM Audit (`gemini-4-neon-high` in isolated `bwrap`):**
   - Classifies interim progress pings (`is_interim=true`, passes through immediately without spending revision budget) vs task completion reports.
   - Checks brief completeness, evidence grounding, handedness verification, soft-masked FSC + directional isotropy + real-space density rigor, fair matched external-tool benchmarking, and per-chain/per-region atomic model register verification (never accepting global MolProbity alone).
3. **Bounded Blocking Gate:**
   - Blocks flawed handoffs and sends actionable critique back to the specialist (at most **`max_revisions = 2`** per lead-assigned task turn).
   - If still unresolved on the 3rd attempt, **allows delivery and escalates** exact findings to both the Lead (`PreInvocation`) and External Monitor (`01_DIGEST.md`). Always fails open on timeout/error.

---

## Important Runtime Guardrails Built Into `emgw-hook`
- **No nested subagents & strict roster allowlist:** Only the lead may invoke subagents, and only from the roster in `run.json`.
- **Lead inline-media budget guard:** Caps single image/PDF reads at `2 MiB` and cumulative lead session media at `16 MiB` (resetting automatically on compaction) to prevent gRPC inline-media payload crashes during multi-day runs.
- **Zero-trust CryoSPARC gateway (`broker.py` + `execpin.py`):** Enforces read-only preprocessing workspace (`W1`), own-workspace-only writes, blocks internet-fetching CryoSPARC parameters (`emdb_id`, `pdb_id`, `url`) and arbitrary `exec_path` escapes.
