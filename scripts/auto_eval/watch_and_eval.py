#!/usr/bin/env python3
"""Lightweight watcher that triggers exact-parity evaluation the instant `nx_arm2_rep1` or `e2xv_rep1` lands.

Polls every 30s for each target run to reach `status == "done"` in `state.json` AND have both
`results/<run>/run_meta.json` and `results/<run>/work_dir_files.tar` finalized on disk.
Immediately launches `run_eval.py --experiment <exp>` for that experiment, logs to `watcher.log`,
writes `watcher_status.json`, and exits cleanly once all watched targets have been evaluated.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

BASE = Path("<AGENTIC_EM_ROOT>")
AUTO_DIR = Path(__file__).resolve().parent
VENV_PY = BASE / "EXPT_1" / "harness" / ".venv" / "bin" / "python"
LOG_PATH = AUTO_DIR / "watcher.log"
STATUS_PATH = AUTO_DIR / "watcher_status.json"

TARGETS = [
    ("EXPT_1_AG_MODELCMP", "nx_arm2_rep1"),
    ("EXPT_MON_VAL", "e2xv_rep1"),
]
POLL_S = 30


def _iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def log(msg: str) -> None:
    line = f"[{_iso()}] {msg}"
    print(line, flush=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def save_status(st: dict) -> None:
    st["updated"] = _iso()
    tmp = STATUS_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(st, indent=2))
    tmp.replace(STATUS_PATH)


def is_run_landed(exp: str, run: str) -> bool:
    st_f = BASE / exp / "harness" / "results" / "state.json"
    res_d = BASE / exp / "harness" / "results" / run
    if not (res_d / "run_meta.json").is_file() or not (res_d / "work_dir_files.tar").is_file():
        return False
    if st_f.is_file():
        try:
            st = json.loads(st_f.read_text())
            status = (st.get("runs") or {}).get(run, {}).get("status")
            if status != "done":
                return False
        except Exception:
            return False
    # Ensure tar file isn't still actively growing (2s stability check)
    s1 = (res_d / "work_dir_files.tar").stat().st_size
    if s1 == 0:
        return False
    time.sleep(2)
    s2 = (res_d / "work_dir_files.tar").stat().st_size
    return s1 == s2


def main() -> int:
    state = json.loads(STATUS_PATH.read_text()) if STATUS_PATH.is_file() else {"targets": {}}
    for exp, run in TARGETS:
        state["targets"].setdefault(f"{exp}/{run}", {"status": "watching"})
    save_status(state)
    log(f"Auto-eval watcher started for targets: {TARGETS} (poll={POLL_S}s)")

    while True:
        remaining = [t for t in TARGETS if state["targets"][f"{t[0]}/{t[1]}"]["status"] not in ("evaluated", "failed")]
        if not remaining:
            log("ALL WATCHED TARGETS EVALUATED — watcher exiting cleanly.")
            state["watcher_state"] = "completed"
            save_status(state)
            return 0

        for exp, run in remaining:
            key = f"{exp}/{run}"
            if is_run_landed(exp, run):
                log(f"DETECTED LANDED RUN: {key} — launching exact-parity evaluation immediately!")
                state["targets"][key] = {"status": "evaluating", "started": _iso()}
                save_status(state)
                eval_log = BASE / exp / "eval_rep1" / f"auto_eval_{run}.log"
                eval_log.parent.mkdir(parents=True, exist_ok=True)
                try:
                    with eval_log.open("w", encoding="utf-8") as lf:
                        p = subprocess.run(
                            [str(VENV_PY), "-u", str(AUTO_DIR / "run_eval.py"), "--experiment", exp, "--parallel-rsr", "3"],
                            stdout=lf, stderr=subprocess.STDOUT,
                        )
                    if p.returncode == 0:
                        rep = BASE / exp / "eval_rep1" / "REPORT.md"
                        log(f"EVALUATION COMPLETE for {key} -> {rep}")
                        state["targets"][key] = {
                            "status": "evaluated",
                            "finished": _iso(),
                            "report": str(rep),
                            "log": str(eval_log),
                        }
                    else:
                        log(f"EVALUATION FAILED for {key} (exit {p.returncode}); see {eval_log}")
                        state["targets"][key] = {
                            "status": "failed",
                            "finished": _iso(),
                            "exit_code": p.returncode,
                            "log": str(eval_log),
                        }
                except Exception as exc:
                    log(f"EVALUATION EXCEPTION for {key}: {exc}\n{traceback.format_exc()[-800:]}")
                    state["targets"][key] = {"status": "failed", "finished": _iso(), "error": str(exc)}
                save_status(state)

        state["watcher_state"] = "watching"
        save_status(state)
        time.sleep(POLL_S)


if __name__ == "__main__":
    sys.exit(main())
