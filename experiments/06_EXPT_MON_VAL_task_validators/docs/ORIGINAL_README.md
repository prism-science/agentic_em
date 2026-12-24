# EXPT_MON_VAL — Arm2 + External Monitor + Per-Task-Agent Validators

Controlled ablation directly against `EXPT_MON_wExplicitAdds` (`e2x_rep1`) on the exact same EXPT_2 dataset (`X2_C14`, de-identified, no guidance library, neutral 15+1 task specialists, 6 FASTA sequences, mandatory atomic model building/Phenix refinement/model-guided map improvement, and mandatory multi-tool exploration).

**Single controlled experimental variable added:** **Per-Task-Agent Validators** (`e2x_arm2vm`) sitting outside the project alongside the External Orchestrator Monitor.

## Architecture

1. **Byte-Identical Agent Prompts (Zero Upfront Disclosure):**
   - `GEMINI.md`, `ORG.md`, `KICKOFF.txt`, `CONTINUE.txt`, all 16 specialist definitions (`.agents/agents/*.md`), and all 6 FASTA sequences are byte-identical (modulo workspace/work_dir paths) to `EXPT_MON_wExplicitAdds`.
   - Neither the orchestrator nor any specialist is told upfront about the External Monitor or Per-Task Validators.

2. **Two-Stage Per-Task Validator (`harness/gateway/emgw/validator_core.py`):**
   - **Primary Gate (`PreToolUse` on subagent `send_message` -> project lead):** Intercepts every specialist handoff **before delivery** so unvalidated or flawed drafts never reach the lead.
   - **Secondary Fallback (`Stop` on subagents):** Fast-path `<1 ms` no-op when `PreToolUse(send_message)` already validated the turn; catches specialists that abandon after a denial or exit without calling `send_message` (at most 1 reminder per turn).
   - **Stage 1 (Deterministic Checks):** Cross-checks all referenced CryoSPARC job UIDs (`J\d+`) against live workspace job statuses, verifies claimed `deliverables/` and `$WORK_DIR` files/sizes against live PRISM snapshots, and checks EXPT_2 de-identification.
   - **Stage 2 (Read-Only LLM Validator):** Runs `agy 1.5.25` + `gemini-4-neon-high` inside its own isolated read-only `bwrap` sandbox (`local/bin/validator-run`, dedicated egress socket `r/v-<run>.sock`, per-subagent `val_homes/<cid>` for concurrent parallelism) with `monitor-hook` restricting tools strictly to read-only inspection under `/home/monitor/run/snapshots/`.
   - **Domain-General & Blind Rubric:** Classifies legitimate interim coordination pings (`is_interim=true`, accepted without burning revision budget) vs task-completion reports; audits brief completeness, evidence grounding, handedness, mask/FSC rigor, high-resolution polish justification, external-tool benchmarking fairness, and per-chain/per-region atomic model & register validation — strictly blind to ground truth (`7S8L`, `EMD-24896`, prior experiments blocked by `PathGuard` and `bwrap`).

3. **Bounded Blocking Gate + Escalation Policy:**
   - Up to **`max_revisions = 2`** revisions per lead-assigned task turn (turn counter resets automatically on new follow-up assignments from the lead; background task completions do not reset it).
   - If still unresolved on the 3rd submission (`revisions_used == 2`), the report is **allowed through** (`escalate`) and the exact unresolved findings are immediately surfaced to:
     1. The **project lead** via its very next `PreInvocation` (`[TASK VALIDATOR ESCALATION — VAL-NNN]`), and
     2. The **External Orchestrator Monitor** via Section `4b` of `01_DIGEST.md`.
   - Always fails open (`allow`) on validator crash, timeout, or global cap so a run can never deadlock.

## Namespace Isolation

| Resource | `EXPT_MON_wExplicitAdds` | `EXPT_MON_VAL` |
|---|---|---|
| Runs | `e2x_rep1..3`, `test_e2x` | `e2xv_rep1..3`, `test_e2xv` |
| Arm / Condition | `e2x_arm2m` / `expt2_explicit_adds` | `e2x_arm2vm` / `expt2_explicit_adds_val` |
| CryoSPARC workspace | `monx_<run>` (`P4`) | `monv_<run>` (`P4`) |
| Worker StatefulSet / Lane | `cryosparc-worker-monx2` / `mon_e2x` | `cryosparc-worker-monv2` / `monv_e2x` |
| Pod sandbox UIDs | `34101..34103`, `34401` | `35101..35103`, `35401` |
| PRISM NFS work root | `/mnt/diffuse-shared/agentic_EM/EXPT_MON_wExplicitAdds` | `/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL` |
| ConfigMap / K8s label | `agentic-em-monx-pod-scripts` / `agentic-em-monx` | `agentic-em-monv-pod-scripts` / `agentic-em-monv` |
| Systemd user services | `agentic-em-monx-{gateway,monitor,launcher}` | `agentic-em-monv-{gateway,monitor,launcher}` |
| Sockets (`EXPT_MON_VAL/r/`) | `g-`, `e-`, `m-`, `x-` | `g-`, `e-`, `m-`, `x-`, `v-` (all ≤ 93 B) |

## Quick Links

- Launch & operations: [instructions_to_start.md](file://<AGENTIC_EM_ROOT>/EXPT_MON_VAL/instructions_to_start.md)
- Deviations & verification log: [DEVIATIONS.md](file://<AGENTIC_EM_ROOT>/EXPT_MON_VAL/DEVIATIONS.md)
- Pre-registered monitor + validator config: [monitor.yaml](file://<AGENTIC_EM_ROOT>/EXPT_MON_VAL/harness/config/monitor.yaml)
- Per-task validator engine: [validator_core.py](file://<AGENTIC_EM_ROOT>/EXPT_MON_VAL/harness/gateway/emgw/validator_core.py)
