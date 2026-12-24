# DEVIATIONS.md — EXPT_MON_VAL

Controlled deviations from `EXPT_MON_wExplicitAdds` (`e2x_arm2m`) and engineering findings verified prior to production launch:

1. **Primary Subagent Gate Placed on `PreToolUse(send_message)` Instead of `Stop` Alone (2026-12-13):**
   - Live verification on `agy 1.5.25` confirmed that subagents transmit their report to the lead via `send_message` *before* their `Stop` hook executes. Blocking only at `Stop` would allow the unrevised draft to reach the lead first.
   - `emgw-hook` therefore gates subagent `send_message` calls to `rootConversationId` in `PreToolUse` (`timeout: 300`, single `"*"` matcher so the hook never double-fires), blocking flawed handoffs via `{"decision": "deny", "reason": ...}` before delivery.
   - Subagent `Stop` acts strictly as a lightweight fallback (fast-path `{}` in `<1 ms` when an accepted/escalated `send_message` already occurred with no subsequent non-send tool calls; otherwise reminds once to send a report via `send_message`).

2. **Per-Turn Revision Reset Keyed on Lead `SYSTEM_MESSAGE` (`sender=<root_cid>`) (2026-12-13):**
   - Inspection of real `agy 1.5.25` subagent transcripts showed that both initial briefs and follow-up assignments arrive as `SYSTEM_MESSAGE` steps containing `sender=<root_cid>`, whereas background task completions carry `sender=<sub_cid>`.
   - `TaskValidator` keys per-task revision budgets (`max_revisions = 2`) by `(sub_cid, latest_lead_msg_step_index)` so multi-phase specialist re-assignments automatically receive a fresh revision budget while background completions and tool denials do not reset it.

3. **Concurrent Validator Isolation & PID-Unique D-Bus Proxy Sockets (2026-12-13):**
   - Both `monitor-run` and `validator-run` now use PID-unique D-Bus proxy sockets (`r/y-$$.sock`), and `validator-run` gives each specialist conversation its own `val_homes/<sub_cid>` and dedicated validator egress socket (`r/v-<run>.sock` -> `logs/egress/val-<run>.jsonl`) so parallel specialists and the External Monitor never contend on sockets or `agy` state.

4. **Contextual Stage-1 Deterministic Evidence Handling (2026-12-13):**
   - Live end-to-end verification on `test_e2xv` (`VAL-001`–`VAL-003`) showed that a hard regex override on `unknown_uids` can falsely reject a revised report that explicitly retracts an earlier draft typo (even when the LLM validator correctly recognizes the benign retraction).
   - Stage-1 deterministic checks (`unknown_uids`, `failed_claimed_ok`, `running_claimed_done`, `missing_deliverables`, `empty_files`) are fed prominently to Stage-2 (`VALIDATOR_GEMINI_MD` instructs strict rejection unless explicitly verified as benign/retracted in context), while unambiguous policy violations (`deident_hits`, trivially empty messages) retain a hard deterministic override.

5. **PRISM NetworkPolicy Cluster Governance:**
   - As in `EXPT_MON` and `EXPT_MON_wExplicitAdds`, namespace `NetworkPolicy` writes in `diffuse` are restricted to the cluster infra repo (`ValidatingAdmissionPolicy 'team-network-policy-writes'`). Pod command network isolation remains enforced inside every `agent-exec` invocation via `bwrap --unshare-net`.

## Pre-Launch Verification Record (2026-12-13)
- **Prompt parity check:** `GEMINI.md`, `ORG.md`, `KICKOFF.txt`, `CONTINUE.txt`, all 16 `.agents/agents/*.md`, and all 6 `sequences/*.fasta` verified byte-identical to `EXPT_MON_wExplicitAdds`.
- **Unit & socket integration suite (`tests/test_expt_mon_val.py`):** 10/10 PASS (0.78 s).
- **Sandbox selftest (`test_e2xv`):** 37/37 PASS (isolated filesystem, no network/DNS, egress allowlist, `monv_test_e2xv` de-identified `cs info`, `monitor+validator ping` `validator_enabled=True`).
- **Live E2E `agy 1.5.25` (`gemini-4-neon-high`) test (`test_e2xv`):** Confirmed `PreToolUse(send_message)` blocked flawed draft (`VAL-001`, bogus `J99999`), specialist revised and verified real `cs info` + FASTA lengths (`14` aa & `330` aa), lead received exactly 1 clean validated report (zero leakage of `J99999`), `ExternalMonitor` observed `VAL-001`–`VAL-003` in Section `4b` of `01_DIGEST.md`, `MON-001` stop-hook + `monitor-ack` succeeded, pinned model `gemini-4-neon-high` confirmed across team/monitor/validator brains, zero unexpected egress denies.
- **PRISM Kubernetes check:** `configmap/agentic-em-monv-pod-scripts` applied; server-side dry-run passed for `statefulset/cryosparc-worker-monv2` and `statefulset/cryosparc-worker-monvst`.
