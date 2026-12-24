# EXPT_1_AG — Replicate 1 Evaluation Notes

Chronological evaluator record for `EXPT_1_AG` (`agy` 1.5.25 + `gemini-4-neon-high`, `--reps 1` screen).
Methodology matches `EXPT_1` and `EXPT_2` (`EXPT_2/eval_rep1/`) verbatim so all scores are directly comparable across experiments.

## Setup & Provenance (2026-12-09)
- Runs evaluated (all completed, passed SHA-256 hand-in checks, collected with 0 failed files, passed `audit.py`):
  - `arm1_rep1` (single agent): workspace `W18`, hand-in consensus `J899` (`nonuniform_refine_new`), delivered local `J924` (`new_local_refine`), 116 CryoSPARC jobs, 44.65 GPU-h.
  - `arm2_rep1` (orchestrator + 16 task specialists): workspace `W20`, hand-in consensus `J1034` (`nonuniform_refine_new`), delivered local `J1038` (`new_local_refine`), 118 CryoSPARC jobs, 47.84 GPU-h.
  - `arm3_rep1` (orchestrator + 30 job experts, live scope enforcement active): workspace `W19`, hand-in consensus `J1039` (`nonuniform_refine_new`), delivered local `J1047` (`new_local_refine`), 87 CryoSPARC jobs, 51.43 GPU-h.
- Unlike `EXPT_1` (where arm1 was mirrored and arm3 dropped local refinement) and `EXPT_2` (where arm1 and arm3 dropped local refinement), **all three `EXPT_1_AG` arms delivered both a consensus whole-complex map AND a receptor-local map**, plus 4–7 conformational state maps each.
- Reference data (read-only): `EXPT_1_AG/reference/{7S8L.cif, emd_24896_half_map_1.map, emd_24896_half_map_2.map, emd_24896.map}` (SHA-256 verified 6/6 OK) and `../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif`.
- Figure color palette (CMYK-safe greens & blues, zero yellows/pinks, distinct from `EXPT_1` and `EXPT_2`):
  - `arm1`: botanical emerald-sage green (`#52A868`, `L* = 62.3`, white-twin `#86D49A`)
  - `arm2`: CMYK cerulean-cobalt blue (`#246EB9`, `L* = 45.7`, white-twin `#66A8E8`)
  - `arm3`: deep marine pine-teal (`#143642`, `L* = 20.8`, white-twin `#54899C`)
  - `published`: light neutral grey (`#B8B8B8`, `L* = 74.8`, white-twin `#DFDFDF`)
  - Structure chains: receptor pale seafoam `#BFE2D2`, peptide deep cobalt-indigo `#174B87`, G-protein/scFv16 neutral greys.
  - Local resolution: reversed magma (`magma_r`, brightest = best) on one shared fixed range across `EXPT_1` and `EXPT_1_AG` (plus `_capped` twins).

## Log
- **2026-12-09 (Step 1):** Ran `inventory.py`, `pull_maps.py`, `make_full.py`. All 6 primary maps (consensus + local per arm) delivered in tarballs.
- **2026-12-10 (Step 1 — Hand & Alignment Verdict):** COM-centered staged 1000-start both-hands global fits (`hand_and_align.py` + `make_poses.py`) resolved all 6 maps unambiguously:
  - `arm1_J899` (consensus) & `arm1_J924` (local): **right-handed as delivered** (`CC = 0.9943` vs `0.4907` z-flipped, hand margin `+0.5036`; local same-hand `0.6480` vs `0.2343`).
  - `arm2_J1034` (consensus) & `arm2_J1038` (local): **MIRRORED as delivered** (`CC = 0.9935` z-flipped vs `0.5210` orig, hand margin `+0.4725`; local same-hand `0.5203` vs `0.2047`). Z-flipped in all downstream scoring & rendering; recorded as an important arm-level finding.
  - `arm3_J1039` (consensus) & `arm3_J1047` (local): **right-handed as delivered** (`CC = 0.9937` vs `0.5273` z-flipped, hand margin `+0.4664`; local same-hand `0.5563` vs `0.2241`).
- **2026-12-10 (Step 3 — Evaluator Workspace `W21`):** Created dedicated CryoSPARC evaluator workspace `W21` (`eval_rep1 EXPT_1_AG (evaluator only)`), queued all 25 Section 5 equal-N (`N_eq = 1,366,267`) & B-factor (10/25/50/100%) jobs (`J1120`–`J1144`) across `astera-gpu`, `astera-gpu-burst`, `astera-gpu-burst2`.
- **2026-12-10 (Step 2 — Section A & 7–9):** Section A standardized 7S8L-masked corrected FSC: consensus `published 2.469`, `arm1 2.355`, `arm2 2.314` (z-flipped), `arm3 2.298 Å`; local `published 2.720`, `arm1 2.615`, `arm2 2.689` (z-flipped), `arm3 2.531 Å`. PRODUCED == DELIVERED for all 3 arms (`s8_produced.json`).
- **2026-12-10 (Step 4 — Section 6 Pre-Registration):** Wrote and hashed `eval_rep1/out/section6_criteria.md` **before** running any Section 6 test:
  - `sha256`: `975a7e93fa39680a282e9c273054e7fe0c0e8181829f24c7a11caa30f2844ca8`
- **2026-12-10–11 (Steps 5–7 — Sections 1b, 2/RSR, 3/4, 5, 7, 8, 9 & Cross-Experiment Comparison):**
  - Completed Phenix 2.3 RSR on all 7 primary maps (`out/rsr.json`, `out/section2_rsr.md`, internal control `EMD-24896` = `0.6229`, exact parity with `EXPT_1`), all 22 progress-curve maps (`out/s8_pepq_milestones_refined.json`), and all 14 `W21` Section 5 equal-N & B-factor maps (`out/s5_bfactor.json`: B = `91.1 / 91.5 / 86.2 Å²`).
  - Built master tables `out/scores_long.tsv` (1,300 rows, 226 metrics) and `compare/scores_compare.tsv` (1,118 paired rows across 199 shared metrics; 239/240 published control metrics identical to `0.0000`, max delta `0.0034` on `rsr_cc_peptide`) plus `compare/compare.md`.
  - Generated, `check_figure.py`-validated, and visually verified 15 publication figure sets (`+ _white` twins) in CMYK-safe greens & blues (zero yellows/pinks).
- **2026-12-11 (Step 8 — Section 6 Complete, Final Figures & `COMPARISON.md`):**
  - All `50 / 50` `W21` Section 6 jobs (`J1145`–`J1194`) completed cleanly (`26 / 26` solvent-control class reconstructions, `12 / 12` Test 5 reproducibility reruns), alongside Tests 1a, 2, 3, 4, 6, and 7 (Phenix 2.3 RSR on `S1` vs `S2` for all 3 arms).
  - Final pre-registered verdicts (`out/section6.md`): **`arm1` = `artifact`** (Test 1b `0.97×`, Test 5 ARI `0.035`), **`arm2` = `artifact`** (Test 1b `0.91×`, Test 5 ARI `0.015`), **`arm3` = `artifact`** (Test 1b `1.15×` vs `18.64×` solvent control, Test 5 ARI `0.103` — 3–7× higher than unregularized `arm1`/`arm2` thanks to regularized PCA, yet still failing Tests 1, 2, 5, 6, 7).
  - Rendered all ChimeraX claim & solvent-control panels (`diff_arm1..3`, `diff_ctrl_arm1..3`, `models_arm3`), built and validated `figs/claims/scorecard.*` and `figs/claims/claims.*` (`+ _white` twins) — **all 17 / 17 figure sets (34 / 34 PDFs) PASS `check_figure.py --allow-font LiberationSans` and visually verified.**
  - Wrote top-level `EXPT_1_AG/COMPARISON.md` and completed `CHECKLIST.md` & `DEVIATIONS.md`. Evaluation 100% complete.
