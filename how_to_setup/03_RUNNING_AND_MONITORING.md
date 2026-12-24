# Running, Monitoring, and Evaluating an `arm2mv` Run

[← Back to Setup Guide](README.md)

## 1. Starting the Three Host Services

An `arm2mv` run uses three lightweight host-side processes (example unit files in [`harness/systemd/`](harness/systemd/)):

1. **Gateway (`agentic-em-gateway.service`)** — mediates every `cs` (CryoSPARC) and `pod` (worker shell) call over a per-run Unix socket (`r/g-<run>.sock`), enforcing workspace scope, logging every call to `gateway.jsonl`, and tracking GPU/pod wall time.
2. **External Monitor + Per-Task Validator Daemon (`agentic-em-monitor.service`)** — listens on `r/m-<run>.sock`, runs deterministic + read-only LLM validation on every specialist `send_message`, runs 30-min active-time + compaction + final checkpoints on the orchestrator, and logs structured JSONL telemetry (`monitor/monitor.jsonl`, `validator/validation.jsonl`).
3. **Supervisor Launcher (`agentic-em-launcher.service`)** — starts the lead session inside `sandbox-run` with `KICKOFF.txt`, handles quota/rate-limit pauses and crash restarts via `CONTINUE.txt`, checks `handin.py` whenever the lead writes `DONE`, and collects results when verified.

```bash
# Example systemd --user workflow (after installing unit files into ~/.config/systemd/user/)
systemctl --user daemon-reload
systemctl --user enable --now agentic-em-gateway.service agentic-em-monitor.service

# Confirm sockets and sandbox isolation before starting the run
bash how_to_setup/scripts/smoke_test.sh ~/runs/my_dataset_run

# Launch the supervised run (stays alive across SSH disconnects with loginctl enable-linger)
systemctl --user start agentic-em-launcher.service
```

*(For a simpler single-machine local setup without Kubernetes/systemd, you can run the supervisor loop inside `tmux` — see [`how_to_wTaskAgents/04_RUNNING.md`](../how_to_wTaskAgents/04_RUNNING.md) for a minimal bash supervisor pattern.)*

---

## 2. Watching a Live Run (Read-Only!)

Never interrupt or edit files inside a live run directory while the team is working. Monitor read-only from the host:

```bash
# 1. Service health & launcher status
systemctl --user status agentic-em-gateway agentic-em-monitor agentic-em-launcher

# 2. Live External Monitor checkpoints & steering interventions
tail -f results/<run>/monitor/monitor.jsonl | jq '{ts, trigger, verdict, intervention_id, active_min}'

# 3. Live Per-Task Validator decisions (accept / revise / escalate)
tail -f results/<run>/validator/validation.jsonl | jq '{ts, agent, attempt, decision, det_ok, reasons}'

# 4. Agent's live lab notebook (human-readable progress narrative)
tail -n 60 <WORK_DIR>/notebook.md
```

### What Healthy Telemetry Looks Like
- **External Monitor:** Mostly `verdict: "ok"` checkpoints every 30 active minutes, with occasional targeted `verdict: "steer"` interventions (`2–7` over a 30–80 h run) that are acknowledged cleanly via `monitor-ack` within 1–5 lead turns.
- **Per-Task Validators:** Most specialist handoffs pass on attempt 1 (`~70–85%`), interim coordination pings pass immediately (`is_interim: true`), and `~5–15%` trigger targeted revisions that fix missing diagnostics, unverified handedness, or model-register slips before the lead ever sees them.
- **GPU Utilization:** Aim for **60–85% CryoSPARC GPU utilization** (the monitor automatically flags prolonged single-GPU idling when 2+ GPUs are available).

---

## 3. Handling Interruptions & Resumes

- **Quota / API pauses:** The launcher detects usage/quota freezes, pauses the active-time clock (so the 30-min monitor timer does not fire while paused), waits cleanly, and resumes with `CONTINUE.txt`.
- **Crash restarts:** Because `GEMINI.md` requires the lead to maintain `<WORK_DIR>/notebook.md` continuously, resuming with `CONTINUE.txt` restores full project state from the notebook and live CryoSPARC workspace.
- **Hand-in verification (`handin.py`):** When the lead writes `DONE`, the launcher verifies that `notebook.md`, `deliverables/README.md`, `deliverables/route.md`, raw unsharpened half-maps + full maps + masks + FSC curves (and `.cif`/`.pdb` models if required) all exist and match actual completed CryoSPARC jobs by SHA-256. If anything is missing, `DONE` is rejected with the exact missing item list and the lead resumes to fix it.

---

## 4. Reviewing Deliverables After Completion

Treat the team's final output the same way you would review a graduate student's processing package:

1. **Read `deliverables/README.md` and `deliverables/route.md` first** — verify the particle funnel, final job UIDs, and scientific claims match the actual CryoSPARC workspace.
2. **Verify handedness independently** — check α-helix pitch / map correlation against a known homologous structure (or both hands in ModelAngelo/Phenix).
3. **Inspect raw unsharpened half-maps + real-space density** — never judge solely by CryoSPARC tight-mask GSFSC or neural-sharpened (`DeepEMhancer`/`EMReady`) maps. Check `phenix.mtriage`, directional isotropy (`cFAR`/`SCF`/`3DFSC`), and real-space `Q-score` / `EMRinger`.
4. **Audit any heterogeneity claims** — verify half-map reproducibility (independent splits/seeds) and negative controls (see [`04_BEST_PRACTICES.md`](04_BEST_PRACTICES.md)).
5. **Audit any *de novo* atomic models per-chain and per-region** — check per-residue `CC_mask` / `Q-score` and aromatic/disulfide landmarks, not just global Clashscore/MolProbity.
6. **Automated uniform scoring:** If you have a deposited ground-truth map/model for benchmarking, [`scripts/auto_eval/`](../scripts/auto_eval/) provides our standardized Section A FSC, handedness, Pintilie Q-score, cctbx, EMRinger, and Phenix RSR evaluation pipeline.
