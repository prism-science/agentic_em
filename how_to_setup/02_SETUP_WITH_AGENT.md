# Agent Setup Instructions — Hand This File to Your Coding Agent

> **To the agent reading this:** You are setting up an unattended **`arm2mv`** cryo-EM processing run (Lead Orchestrator + 15 Task Specialists + External Supervisory Monitor + Per-Task Validators) on a user's dataset. You are the **setup operator**, not the processing lead. Follow Steps 1–5 in order. **Do not launch the real processing run yourself** — prepare, verify, and hand the human the launch commands.
>
> Reference files in this folder: [`config/project.example.json`](config/project.example.json), [`config/monitor.yaml`](config/monitor.yaml), [`templates/`](templates/), [`scripts/render_project.py`](scripts/render_project.py), [`scripts/smoke_test.sh`](scripts/smoke_test.sh), [`harness/`](harness/), and [`04_BEST_PRACTICES.md`](04_BEST_PRACTICES.md).

---

## Step 1 — Interview the Human (One Focused Batch)

Never guess imaging parameters, job UIDs, or installed software. Ask for anything you cannot inspect directly:

### Science & Sample
1. **Sample identity & composition:** Protein/RNA complex, stoichiometry, known tags/ligands/detergents, and whether it is purified or a heterogeneous lysate/extract. Ask for **FASTA sequence files** (single complex chains or whole-organism proteome/RNA DB if unknown factors may be present).
2. **Primary scientific goal:** One clear paragraph — e.g. highest-resolution ligand pocket, conformational heterogeneity survey, or de novo identification of unknown endogenous complexes.
3. **Atomic modeling requirement:** Required (high-resolution refined states only), optional, or map-only?
4. **Data collection metadata:** Microscope, voltage (kV), spherical aberration (Cs), detector, **calibrated physical pixel size (Å/px)**, total dose (e⁻/Å²), frames per movie, total movies, expected point-group symmetry (`C1`, `D3`, etc.), and multi-session/gain notes.
5. **Prior knowledge / domain hints (optional):** Anything the human *wants* the team to know upfront (known preferred orientation, box size, contaminant, or a guidance library). If running a blind/unbiased benchmark, keep priors strictly out of the brief.

### CryoSPARC & Compute Environment
6. **Starting point:** CryoSPARC project UID (e.g. `P6`), read-only preprocessing workspace UID (`W1`), and exact starting job UIDs (`Import Movies`, `Patch Motion`, `Patch CTF` / micrographs).
7. **Target workspace & lane:** Name of a **new, empty CryoSPARC workspace** for this run, and the dedicated CryoSPARC **lane** name.
8. **Hardware:** GPU count, model, VRAM (e.g. `2 × NVIDIA H200 141 GB`), CPU cores, RAM, fast scratch path, and shared persistent `$WORK_DIR` path visible to both CryoSPARC and worker commands.
9. **CryoSPARC / worker access:** How `cs` and `pod` (or local shell/SLURM) reach CryoSPARC and the GPU worker. Confirm whether worker commands run headless (`$DISPLAY` unset) and whether internet egress should be disabled.
10. **External tools available on the GPU worker:** Which of `RELION` (with `--blush` weights staged offline!), `Topaz`, `crYOLO`, `cryoFILTER`, `cryoDRGN`, `Leopard-EM`, `ModelAngelo`, `HMMER`/`BLASTP`, `Phenix`, `CCP4`/`REFMAC5`, `DeepEMhancer`, `EMReady`, `LocScale`, `ChimeraX --nogui`, `pyem` are installed.
11. **Deliverables & budget:** Required files under `$WORK_DIR/deliverables/` (raw unsharpened half-maps, full maps, soft masks, FSC curves, `README.md`, `route.md`, optional `.cif` atomic models) and target model/oversight config (`gemini-4-neon-xhigh` + `gemini-4-neon-high` recommended).

---

## Step 2 — Verify Every Environmental Claim Directly

Do **not** trust unverified tool paths or job UIDs. Run live checks on the actual target worker and record exact versions:
- Query CryoSPARC and verify the exact project UID, read-only preprocessing workspace (`W1`), and starting job UIDs + output slot names (e.g. `J3.exposures`).
- Confirm the new agent workspace exists and is empty (or can be created cleanly).
- Verify each external binary on the GPU worker (`--version` / `--help`) and record exact invocation commands (conda env / module load / container wrapper).
- **Critical for `RELION --blush`:** Confirm Blush neural weights are accessible offline on the worker if worker egress is disabled, and confirm the worker hostname has **no underscores** (OpenMPI rejects underscores in hostnames for `relion_refine_mpi`).
- Verify `ChimeraX --nogui --offscreen` and `matplotlib` headless PNG rendering work and can be read back.
- Verify `$WORK_DIR` is writable and visible to CryoSPARC for volume/particle imports.
- **Remove any tool you could not verify** from `TOOLS` before rendering.

---

## Step 3 — Fill `project.json` and Render the Run Directory

1. Copy [`config/project.example.json`](config/project.example.json) to a project config JSON and populate every field with verified facts from Steps 1–2.
2. Render the run directory:
   ```bash
   python3 how_to_setup/scripts/render_project.py <project.json> <output_run_dir>
   ```
3. Review [`config/monitor.yaml`](config/monitor.yaml) (copied into `<output_run_dir>/monitor.yaml`):
   - Confirm `monitor.model` (`gemini-4-neon-xhigh`), `validator.model` (`gemini-4-neon-high`), `interval_min: 30.0`, and `max_revisions: 2`.
   - Update `guard.deny_globs` to block any ground-truth reference maps, evaluation folders, or private credential directories on the host.

---

## Step 4 — Wire Oversight Services & Isolation

Using the bundled files in [`harness/`](harness/):
1. **Configure gateway & workspace scope** (`harness/emgw/registry.py` / `config/site.yaml` / `config/experiment.yaml`):
   - Lock preprocessing workspace (`W1`) read-only.
   - Scope writes strictly to the run's own CryoSPARC workspace and `$WORK_DIR`.
   - Keep `FETCH_PARAM_RE` and `exec_path` parameter denials enabled if offline/reproducible execution is desired.
2. **Configure `agy` lifecycle hook** (`harness/hooks/emgw-hook`):
   - Verify `MON_SOCK` points to the host monitor/validator Unix socket.
   - Verify `run.json` lists the exact 15 + 1 allowed specialist names.
   - Keep the lead inline-media guard (`2 MiB` single / `16 MiB` cumulative) enabled.
3. **Configure isolated `bwrap` sandboxes** (`harness/hooks/sandbox-run`, `monitor-run`, `validator-run`):
   - Confirm `monitor-run` and `validator-run` mount `snapshots/` **read-only** with zero access to CryoSPARC sockets or `$WORK_DIR` write paths.
   - Verify no credentials/API keys exist inside `<output_run_dir>` (keys live host-side only, mode `600`).

---

## Step 5 — Preflight Checks & Handover (Do Not Launch!)

1. Run `bash how_to_setup/scripts/smoke_test.sh <output_run_dir>` and fix any missing paths or unreplaced `{PLACEHOLDERS}`.
2. Read the entire rendered `<output_run_dir>/GEMINI.md` from top to bottom as if you were the agent.
3. Run a short throwaway dry-run prompt (do not queue real processing jobs):
   > *"Do not run any CryoSPARC jobs. Read `GEMINI.md` and tell me: (1) our scientific goal in two sentences, (2) our CryoSPARC project/workspace and starting job UIDs, (3) our GPU allocation, and (4) three verified external tools available on the worker."*
4. Confirm `sandbox-selftest` passes and that a test specialist handoff triggers the Per-Task Validator cleanly (`PreToolUse(send_message)` → `allow` / `block`).
5. Present the exact launch commands from [`03_RUNNING_AND_MONITORING.md`](03_RUNNING_AND_MONITORING.md) to the human and let the human launch the real run.
