#!/usr/bin/env python3
"""End-to-end exact-parity evaluation driver for a single experiment (`EXPT_1_AG_MODELCMP` or `EXPT_MON_VAL`).

Discovers all currently-completed runs (`results/<run>/run_meta.json` + `work_dir_files.tar`),
runs `harness/audit.py`, extracts maps & delivered atomic models, runs ChimeraX + Phenix 2.3
ground-truth evaluation (with incremental caching so adding a 2nd landed run never re-runs the 1st),
and writes `<experiment>/eval_rep1/REPORT.md` + `out/summary_all.json`.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = Path("<AGENTIC_EM_ROOT>")
AUTO_DIR = Path(__file__).resolve().parent
CORE = AUTO_DIR / "eval_core"
VENV_PY = BASE / "EXPT_1" / "harness" / ".venv" / "bin" / "python"
PHENIX_PY = BASE / "EXPT_1" / "harness" / "local" / "phenix-2.3" / "bin" / "phenix.python"
CHIMERAX = "/usr/bin/chimerax"


def _run(argv: list[str], *, env: dict[str, str], label: str) -> None:
    t0 = time.monotonic()
    print(f"\n>>> [{label}] {' '.join(argv)}", flush=True)
    p = subprocess.run(argv, env=env)
    dt_s = time.monotonic() - t0
    if p.returncode != 0:
        raise RuntimeError(f"Step {label} failed with exit code {p.returncode} after {dt_s:.1f}s")
    print(f"<<< [{label}] OK ({dt_s:.1f}s)", flush=True)


def run_chimerax(script: Path, *, env: dict[str, str], label: str) -> None:
    chx_home = Path("/tmp/chx_auto_eval_home")
    for sub in ("", ".config", ".local/share", ".cache"):
        (chx_home / sub).mkdir(parents=True, exist_ok=True)
    e = {
        **env,
        "HOME": str(chx_home),
        "XDG_CONFIG_HOME": str(chx_home / ".config"),
        "XDG_DATA_HOME": str(chx_home / ".local" / "share"),
        "XDG_CACHE_HOME": str(chx_home / ".cache"),
    }
    _run([CHIMERAX, "--nogui", "--offscreen", "--exit", "--script", str(script)], env=e, label=label)


def completed_runs(experiment: str, only_runs: list[str] | None = None) -> list[str]:
    res_root = BASE / experiment / "harness" / "results"
    if not res_root.is_dir():
        return []
    out = []
    for d in sorted(res_root.iterdir()):
        if not d.is_dir():
            continue
        if only_runs and d.name not in only_runs:
            continue
        if (d / "run_meta.json").is_file() and (d / "work_dir_files.tar").is_file():
            out.append(d.name)
    return out


def evaluate_experiment(experiment: str, only_runs: list[str] | None = None, parallel_rsr: int = 3) -> Path:
    runs = completed_runs(experiment, only_runs=only_runs)
    if not runs:
        raise SystemExit(f"No completed runs found under {experiment}/harness/results/")

    eval_dir = BASE / experiment / "eval_rep1"
    eval_dir.mkdir(parents=True, exist_ok=True)
    lock_f = (eval_dir / ".eval.lock").open("w")
    fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
    env = {**os.environ, "EVAL_DIR": str(eval_dir)}

    print(f"=== Evaluating {experiment}: runs={runs} -> {eval_dir} ===", flush=True)

    # 0. Run harness/audit.py if present
    audit_py = BASE / experiment / "harness" / "audit.py"
    if audit_py.is_file():
        res_dirs = [str(BASE / experiment / "harness" / "results" / r) for r in runs]
        try:
            _run([str(VENV_PY), str(audit_py), *res_dirs], env=env, label="harness-audit")
        except Exception as exc:
            print(f"WARNING: audit.py returned error (continuing eval): {exc}", flush=True)

    # 1. Discover & extract maps + models
    run_args = []
    for r in runs:
        run_args += ["--run", f"{r}={BASE / experiment / 'harness' / 'results' / r}"]
    _run([str(VENV_PY), str(AUTO_DIR / "discover_maps.py"), "--eval-dir", str(eval_dir), *run_args],
         env=env, label="discover-maps")

    # 2. Build full.mrc averages
    _run([str(PHENIX_PY), str(CORE / "make_full.py")], env=env, label="make-full")

    # 3. Handedness & global alignment + poses
    run_chimerax(CORE / "hand_and_align.py", env=env, label="hand-and-align")
    run_chimerax(CORE / "make_poses.py", env=env, label="make-poses")

    # 4. Section A masked phase-randomized FSC + Fixed-model Pintilie Q-scores
    run_chimerax(CORE / "fsc_check.py", env=env, label="secA-fsc")
    run_chimerax(CORE / "s2_fit_q.py", env=env, label="s2-fixed-q")

    # 5. Phenix cctbx model-map FSC/CC + EMRinger
    _run([str(PHENIX_PY), str(CORE / "s2_cctbx.py")], env=env, label="s2-cctbx")
    _run([str(PHENIX_PY), str(CORE / "s2_emringer.py")], env=env, label="s2-emringer")

    # 6. Phenix 2.3 Real-Space Refinement (Primary Endpoint: Refined-Model Peptide Q!)
    run_chimerax(CORE / "rsr_prep.py", env=env, label="rsr-prep")
    rsr_root = eval_dir / "work" / "rsr"
    rsr_dirs = sorted(d for d in rsr_root.iterdir() if d.is_dir() and (d / "info.json").is_file())
    todo_rsr = [d for d in rsr_dirs if not (d / "ovf_free" / "map_corr.log").is_file() or not (d / "rsr_full.pdb").is_file()]
    if todo_rsr:
        print(f"\n>>> [rsr-run] Running Phenix 2.3 RSR on {len(todo_rsr)} maps (parallel={parallel_rsr}): {[d.name for d in todo_rsr]}", flush=True)
        def _one_rsr(d: Path):
            _run(["bash", str(CORE / "rsr_run.sh"), str(d)], env=env, label=f"rsr:{d.name}")
        with ThreadPoolExecutor(max_workers=parallel_rsr) as ex:
            list(ex.map(_one_rsr, todo_rsr))
    else:
        print(">>> [rsr-run] All RSR targets already complete (cached)", flush=True)

    run_chimerax(CORE / "s2_refined_q.py", env=env, label="s2-refined-q")
    _run([str(PHENIX_PY), str(CORE / "rsr_analyse.py")], env=env, label="rsr-analyse")

    # 7. Own delivered de novo atomic models vs 7S8L + Own-Model Q-score
    mod_man = eval_dir / "out" / "models_manifest.json"
    if mod_man.is_file() and json.loads(mod_man.read_text()):
        _run([str(PHENIX_PY), str(CORE / "eval_own_models.py")], env=env, label="own-models-vs-7s8l")
        run_chimerax(CORE / "eval_own_model_q.py", env=env, label="own-model-q")

    # 8. Build consolidated summary_all.json & REPORT.md
    _run([str(VENV_PY), str(AUTO_DIR / "build_report.py"),
          "--experiment", experiment, "--eval-dir", str(eval_dir), "--runs", *runs],
         env=env, label="build-report")

    print(f"\n=== DONE {experiment}: {eval_dir / 'REPORT.md'} ===", flush=True)
    return eval_dir / "REPORT.md"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", required=True, choices=["EXPT_1_AG_MODELCMP", "EXPT_MON_VAL"])
    ap.add_argument("--runs", nargs="*", default=None)
    ap.add_argument("--parallel-rsr", type=int, default=3)
    ns = ap.parse_args()
    evaluate_experiment(ns.experiment, only_runs=ns.runs, parallel_rsr=ns.parallel_rsr)


if __name__ == "__main__":
    main()
