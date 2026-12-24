# DEVIATIONS.md — EXPT_MON

Record of every intentional treatment difference and infrastructure adaptation relative to `EXPT_1`, `EXPT_2`, and `EXPT_1_AG`.

## 1. Treatment Manipulation (2026-12-11)
- **New arm `arm2m` (Arm2 + External Supervisory Monitor):** Adds a persistent, read-only external supervisory monitor (`agy` `1.5.25` + `gemini-4-neon-high`) sitting outside the project sandbox, inspecting lead + subagent CoT (`thinking`), compaction checkpoints, log books, CryoSPARC job graph, and deliverables, and steering the orchestrator via Antigravity `PreInvocation` / `Stop` hooks and `monitor-ack`.
- **No static prompt modification:** `GEMINI.md`, `LIBRARY.md` (EXPT_1), `ORG.md` (EXPT_2), `KICKOFF.txt`, `CONTINUE.txt`, and `.agents/agents/*.md` prompt bodies remain byte-identical to baseline Arm2. The orchestrator learns of the monitor only if/when a steering note is delivered.
- **No TypeSafe JEV / no SubagentStop validator:** Pure LLM external monitor only (no third-party API, no subagent blocking).

## 2. CLI & Model Pin (2026-12-11)
- **Antigravity CLI `agy` `1.5.25`** (copied from `EXPT_1_AG/harness/local/agy/1.5.25`) pinned to **`gemini-4-neon-high`** (**Gemini 4 Neon (High)**) for **both** the processing team and the external monitor.
- Matches `EXPT_1_AG` directly for EXPT_1; for EXPT_2, note that original `EXPT_2` ran Claude Code (`2.1.316`) + `claude-opus-5-5` (so cross-comparing `e2_arm2m` against original `EXPT_2` arm2 involves both monitor + CLI/model differences unless an `agy` EXPT_2 baseline is also run).

## 3. Infrastructure & Security Adaptations (2026-12-11)
- **Complete namespace isolation on shared `P4` / `diffuse`:**
  - Pods: `cryosparc-worker-mone1-0`, `cryosparc-worker-mone2-0` (tests: `monst1`, `monst2`), 2× H200 each.
  - Lanes: `mon_e1`, `mon_e2` (tests: `mon_st1`, `mon_st2`).
  - Workspaces: `mon_e1_arm2m_rep*`, `mon_e2_arm2m_rep*` (`mon_test_e1`, `mon_test_e2`).
  - Pod sandbox UIDs: `33101..33103` (EXPT_1), `33201..33203` (EXPT_2), `33401..33402` (tests).
  - ConfigMap: `agentic-em-mon-pod-scripts`.
  - Systemd user units: `agentic-em-mon-{gateway,monitor,launcher}.service`.
  - Socket dir: `EXPT_MON/run/` with 2-letter prefixes (`gw-`, `eg-`, `mn-`, `me-`, `db-`, `md-`) keeping every AF_UNIX path ≤ 96 bytes.
- **EXPT_2 in-pod de-identification closure:** In addition to `EXPT_2`'s container mounts (`/project`, `/data/movies`), `EXPT_MON`'s `podops.py` + `agent-exec` bind **only** `/project/J*`, `/data/movies`, and `/project/agentic_staging/*` inside the in-pod `bwrap` sandbox for `e2_arm2m` runs (real `/mnt/cryosparc-data/...EMPIAR-10853...` paths are absent from the EXPT_2 agent's pod namespace). `handin.py` translates job paths accordingly for `deidentify=True`.
- **Monitor EXPT_2 de-identification guard:** All snapshots staged for `e2_arm2m` pass through `deident.outbound`, and any outgoing steering note is checked with `deident.scan` and redacted if any banned token appears.
- **Shared reliability fixes:** Both conditions include `execpin.py` (canonical Topaz/DeepEMhancer paths), `freeze.py` + `TokenLapsed` blocking recovery, and `agy usage` quota freeze/thaw synchronized with the monitor's active-time clock.
- **Separate token accounting:** Processing team tokens (lead + every specialist) and External Monitor tokens (from `monitor/brain_transcripts/`) are recorded separately in `run_meta.json`.
