# CHECKLIST.md

Tick through this. Anything unticked goes in `DEVIATIONS.md`.

## Before the run

- [x] `BRIEF.md` and `instructions_to_start.md` read end to end
- [x] PI agreed: `agy` `1.5.25` + `gemini-4-neon-high` (Gemini 4 Neon (High)), `--reps 1` screen first
- [x] `DEVIATIONS.md` updated with all `agy` harness adaptations and pinned binary SHA-256 (`f3eb9b40...`)
- [x] Model set to `gemini-4-neon-high` in all four places (`sandbox-run`, `audit.py`, `launcher.py`, `site.yaml`)
- [x] `agentic-em-ag-gateway` restarted after all gateway edits (`active`)
- [x] `sandbox-run setup_test arm3 selftest` passes (all checks PASS: isolation, read-only files, 4-host Google API egress allow-list, gateway identity `ag_setup_test`)
- [x] `sandbox-run setup_test2 arm1 smoke` returns `SMOKE-OK Gemini 4 Neon (High)` (`gemini-4-neon-high`)
- [x] `site.yaml` `work_root` points at `EXPT_1_AG/runs`; lanes (`ag_arm*`), pods (`agarm*`), ConfigMap (`agentic-em-ag-pod-scripts`), staging/imports (`ag_*`), and units (`agentic-em-ag-*`) are isolated
- [x] `render_runs.py --dry-run` clean, then real 9-run render; library sha `1fc44f5cdc30`; nothing under `runs/` hand-edited
- [x] Context & hook tests pass (`GEMINI.md` inherited, full `LIBRARY.md` top-level-only without truncation, `search_web` denied, `curl` egress denied, `arm1` subagents denied, `arm3` non-roster `research` denied, `job-topaz` & `new-job-expert` work in parallel)
- [x] `arm3` specialist attribution (`"agent": "job-topaz"`) and static `emgw/scope.py` denial (`nonuniform_refine_new` denied) verified live in `logs/gateway/setup_test/gateway.jsonl`, plus `accounting.py`, `audit.py`, and `analyze_runs.py` verified
- [x] Live PRISM pod acceptance test (`setup_test=arm3`) PASS (`cryosparc-worker-agst1-0`, `W17` / `ag_setup_test`, lane `ag_st1`, `J746` `exposure_sets` + `J747` `blob_picker_gpu` 19,359 particles by `job-blob-picker`, `nonuniform_refine_new` scope-denied, matplotlib PNG pull+inspect, 3 continuations `CONTINUE-OK J747`, auto-collected + scaled down to 0, `audit.py` & `analyze_runs.py` PASS)
- [x] Reference files copied and `sha256sum -c sha256.txt` clean (6/6 OK)
- [x] Nothing in `EXPT_1/` or `EXPT_2/` modified

## Launch

- [x] Kube OIDC token fresh (`18.4 h` left, expires `2026-12-08 14:51 UTC`)
- [x] Launch command handed to the PI; **PI** typed `LAUNCH` (`--reps 1`, 2026-12-07 15:27 EST / 20:27 UTC)

## During

- [x] No contact with the arms, no hints, no corrections (observe-only)
- [x] `arm3` specialist attribution verified in `logs/gateway/arm3_rep1/gateway.jsonl` within first 15 min (`job-manually-curate-exposures` -> `J749`, `job-micrograph-denoiser` -> `J757`; `arm2_rep1`: `task-p03-micrograph-quality-assessment`, `task-p01-upstream-data-and-preprocessing`; zero unmatched)
- [x] Kube token renewed before 24 h expiry (renewed 2026-12-09 `15:50 UTC`, valid `23.9 h` until `2026-12-10 15:50 UTC`)
- [x] Any apparent stall confirmed against the CryoSPARC job table before acting (two OIDC/OAuth renewals confirmed via `gateway.jsonl` & CryoSPARC job table; zero agent intervention)
- [x] Workspace UIDs recorded per run (`P4`: `arm1_rep1` = `W18`, `arm2_rep1` = `W20`, `arm3_rep1` = `W19`; test `setup_test` = `W17`; evaluator = `W21`)
- [x] `ps` only ever with `-eo pid,etime,comm`

## After

- [x] All runs collected (`stream.jsonl`, `brain_transcripts/`, `gateway.jsonl`, `work_dir_files.tar`, `run_meta.json`); hand-in outcomes recorded (`arm1_rep1`, `arm2_rep1`, `arm3_rep1` all `DONE (hand-in check passed)`, 0 failed file transfers, 0 crashes, all pods scaled to 0)
- [x] `audit.py` and `analyze_runs.py` run; all 3 arms PASS (`model`, `integrity`, `job_graph`, `leakage_strings`, `deliverables`, `attribution`; `0` `out_of_scope`, `0` `other_workspace_attempts`, `0` lead-created jobs in `arm2`/`arm3`)
- [x] Claim-test criteria written and **hashed before** any claim number computed (`eval_rep1/out/section6_criteria.md`, SHA-256 `975a7e93fa39680a282e9c273054e7fe0c0e8181829f24c7a11caa30f2844ca8`)
- [x] Evaluator jobs in their own workspace (`P4 / W21`, `J1120`–`J1194`), never on an arm lane (`astera-gpu` / `astera-gpu-burst` / `astera-gpu-burst2`)
- [x] Both Q tiers (fixed and refined) computed and reported (`out/section2.md`, `out/section2_rsr.md`, `figs/peptide/peptide_q*.pdf`)
- [x] DELIVERED and PRODUCED tiers both screened (`out/s8_produced.json`, `out/section8.md`: `PRODUCED == DELIVERED` on CryoSPARC FSC for all 3 arms)
- [x] `COMPARISON.md` written, with `n` stated on every comparison (`n = 1` screen stated throughout)
