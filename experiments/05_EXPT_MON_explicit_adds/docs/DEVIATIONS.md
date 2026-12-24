# DEVIATIONS.md — EXPT_MON_wExplicitAdds

Differences relative to `EXPT_MON`'s `e2_arm2m` (EXPT_2 Arm2 + External Monitor) condition:

1. **Charter & Kickoff Additions (2026-12-11):**
   - `templates/expt2/charter.md` and `templates/expt2/KICKOFF.txt` make atomic model building (at minimum MRGPRX2 + cortistatin-14, full 6-chain complex preferred), Phenix/CCP4 refinement, model-guided map improvement, and full model quality reporting **required** rather than optional.
   - `templates/expt2/charter.md` and `KICKOFF.txt` explicitly require benchmarking installed external tools across stages (Topaz/crYOLO/cryoFILTER, cryoDRGN, RELION 3D refinement, DeepEMhancer/EMReady/LocScale, Phenix/CCP4) before concluding CryoSPARC-only is optimal.
   - `GEMINI.md` fits cleanly at `22,338 B` (< 24,000 B Antigravity rule cap, zero truncation).
2. **`TOOLS.md` Path Fix (2026-12-11):**
   - Fixed the crYOLO pretrained weights path from nonexistent `/mnt/diffuse-shared/agentic_EM/EXPT_2/tools/weights/cryolo/` to the actual mounted read-only path `/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/weights/cryolo/`, and listed key Phenix modeling/validation binaries (`phenix.map_to_model`, `phenix.real_space_refine`, `phenix.validation_cryoem`, `phenix.mtriage`, `phenix.resolve_cryo_em`, `phenix.auto_sharpen`).
3. **Hand-In Verification Gate (2026-12-11):**
   - `harness/gateway/emgw/handin.py` additionally requires at least one non-empty `.cif`, `.mmcif`, or `.pdb` atomic model file (not a symlink) under `deliverables/` before accepting `DONE`.
4. **External Monitor Telemetry & Steering Objectives (2026-12-11):**
   - `monitor_core.py` and `monitor_service.py` deterministically track external tool invocations (`topaz`, `cryolo`, `cryofilter`, `cryodrgn`, `relion`, `deepemhancer`, `emready`, `locscale`, `phenix`, `refmac5/ccp4`, `chimerax`), 5-stage coverage, and `.cif`/`.pdb` model files in `01_DIGEST.md` Sections `1b`/`1c` and `run_meta.json`, and instruct the External Monitor to steer the orchestrator if external tools or atomic modeling are skipped.
5. **Infrastructure Isolation (2026-12-11):**
   - Dedicated units `agentic-em-monx-*`, pod `cryosparc-worker-monx2-0` (2× H200), lane `mon_e2x`, workspaces `monx_*`, ConfigMap `agentic-em-monx-pod-scripts`, UIDs `34101..34103`, sockets in `EXPT_MON_wExplicitAdds/r/` (≤ 102 B). Can run concurrently alongside `EXPT_MON` if 2 additional H200 GPUs are free on `diffuse`.
