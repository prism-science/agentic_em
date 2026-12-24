#!/usr/bin/env python3
"""Pull any remaining job.json records truncated by limit=100, and list live CryoSPARC GPU targets."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "harness/gateway"))

from emgw import registry as R  # noqa: E402
from emgw.broker import Broker  # noqa: E402

E = ROOT / "eval_rep1"
T = ROOT / "tmp/s8_jobs"
exec(open(E / "scripts/runs.py").read())


def main() -> int:
    b = Broker(R.run("arm1_rep1"))
    api = b.cs.api

    # 1. Check live GPU targets & any active/queued jobs across P4
    targets = []
    try:
        targets = [t.model_dump(mode="json") if hasattr(t, "model_dump") else t
                   for t in api.resources.find_targets()]
    except Exception as e:
        print("find_targets err:", e)
    active = []
    try:
        active = [(j.project_uid, j.uid, j.status, getattr(j, "lane", None))
                  for j in api.jobs.find(status=["running", "queued", "launched", "started"])]
    except Exception as e:
        print("active jobs err:", e)
    print("LIVE TARGETS:")
    for t in targets:
        print(" ", t.get("lane"), t.get("name"), "gpus=", len(t.get("gpus") or []), "type=", t.get("type"))
    print("ACTIVE/QUEUED JOBS:", active, flush=True)
    (E / "out/cs_targets.json").write_text(json.dumps({"targets": targets, "active": active}, indent=1, default=str))

    # 2. Fill in ALL jobs from harness/results/*/cryosparc_jobs.json (fixing limit=100 truncation)
    endtimes = json.loads((E / "out/job_endtimes.json").read_text()) if (E / "out/job_endtimes.json").exists() else {}
    arm_params = json.loads((E / "out/s5_arm_params.json").read_text()) if (E / "out/s5_arm_params.json").exists() else {}
    table = []
    for arm, run_name in ARM_RUN.items():
        ws = RUN_INFO[run_name]["ws"]
        rec_jobs = json.loads((RESULTS_DIR / run_name / "cryosparc_jobs.json").read_text())
        pulled_new = 0
        for rj in rec_jobs:
            uid = rj["uid"]
            table.append(f"{uid}\t{arm}")
            jf = T / uid / "job.json"
            if jf.exists() and uid in endtimes:
                continue
            d = api.jobs.find_one(R.PROJECT_UID, uid).model_dump(mode="json")
            spec = d.get("spec") or {}
            outputs_trim = {}
            for ok, ov in (spec.get("outputs") or {}).items():
                ov = ov or {}
                outputs_trim[ok] = {
                    "latest_summary_stats": {"fsc_info": (ov.get("latest_summary_stats") or {}).get("fsc_info")},
                    "num_items": ov.get("num_items"),
                }
            out_res = d.get("output_results") or []
            out_counts = {r.get("name"): r.get("num_items") for r in out_res if isinstance(r, dict)}
            slim = {
                "uid": uid,
                "title": d.get("title"),
                "status": d.get("status"),
                "created_at": d.get("created_at"),
                "started_at": d.get("started_at"),
                "completed_at": d.get("completed_at"),
                "killed_at": d.get("killed_at"),
                "failed_at": d.get("failed_at"),
                "resources_allocated": d.get("resources_allocated"),
                "output_counts": out_counts,
                "spec": {
                    "type": spec.get("type"),
                    "params": spec.get("params"),
                    "inputs": spec.get("inputs"),
                    "outputs": outputs_trim,
                },
            }
            (T / uid).mkdir(exist_ok=True)
            jf.write_text(json.dumps(slim, indent=1))
            endtimes[uid] = {
                "arm": run_name,
                "workspace": ws,
                "status": d.get("status"),
                "started_at": d.get("started_at"),
                "completed_at": d.get("completed_at"),
                "killed_at": d.get("killed_at"),
                "failed_at": d.get("failed_at"),
                "end_at": d.get("completed_at") or d.get("killed_at") or d.get("failed_at"),
            }
            if uid == RUN_INFO[run_name]["handin"]:
                arm_params[arm] = {"job": uid, "n_particles": out_counts.get("particles"), "params": spec.get("params")}
            pulled_new += 1
        print(f"{arm} ({ws}): total={len(rec_jobs)} jobs, newly fetched={pulled_new}", flush=True)

    (T / "jobtable.tsv").write_text("\n".join(table) + "\n")
    (E / "out/job_endtimes.json").write_text(json.dumps(endtimes, indent=1))
    (E / "out/s5_arm_params.json").write_text(json.dumps(arm_params, indent=1))
    print(f"DONE: {len(table)} total jobs in jobtable.tsv", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
