#!/usr/bin/env python3
"""EXPT_1_AG read-only CryoSPARC metadata & particle pull via local emgw client.

Pulls (strictly read-only, zero writes to PRISM/CryoSPARC):
  1. Available scheduler lanes / targets -> eval_rep1/out/cs_lanes.json
  2. Full job records for W18 (arm1), W20 (arm2), W19 (arm3) -> tmp/s8_jobs/<uid>/job.json,
     tmp/s8_jobs/jobtable.tsv, eval_rep1/out/job_endtimes.json, eval_rep1/out/s5_arm_params.json
  3. Per-particle 3D poses for all 6 primary maps -> eval_rep1/work/s34/pose_<job>.npz
  4. Per-particle micrograph locations for the 3 consensus stacks -> eval_rep1/work/s5/loc_<arm>.npz

Run from anywhere:
    <AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
        <AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1/scripts/cs_pull_readonly.py
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "harness/gateway"))

from emgw import registry as R  # noqa: E402
from emgw.broker import Broker  # noqa: E402

E = ROOT / "eval_rep1"
T = ROOT / "tmp/s8_jobs"
exec(open(E / "scripts/runs.py").read())


def main() -> int:
    api = Broker(R.run("arm1_rep1")).cs.api

    # 1. Inspect workspaces and lanes
    try:
        wss = [w.model_dump(mode="json") for w in api.workspaces.find(project_uid=R.PROJECT_UID)]
    except Exception:
        try:
            wss = [w.model_dump(mode="json") for w in api.workspaces.find(project_uid=[R.PROJECT_UID])]
        except Exception as e:
            print("workspaces.find skipped:", e)
            wss = []
    lanes = []
    cs = Broker(R.run("arm1_rep1")).cs
    for fn in (
        lambda: [x.model_dump(mode="json") if hasattr(x, "model_dump") else x for x in api.resources.find_lanes()],
        lambda: [x.model_dump(mode="json") if hasattr(x, "model_dump") else x for x in api.resources.find_targets()],
        lambda: cs.cli.get_scheduler_lanes(),
        lambda: cs.cli.get_scheduler_targets(),
    ):
        try:
            lanes = fn()
            if lanes:
                break
        except Exception:
            pass

    (E / "out").mkdir(parents=True, exist_ok=True)
    lane_info = {
        "project": R.PROJECT_UID,
        "workspaces": [{"uid": w.get("uid"), "title": w.get("title")} for w in wss],
        "lanes": lanes,
    }
    (E / "out/cs_lanes.json").write_text(json.dumps(lane_info, indent=1, default=str))
    print("Workspaces in P4:", [(w.get("uid"), w.get("title")) for w in wss[-8:]], flush=True)
    print("Lanes:", json.dumps(lanes, default=str)[:800], flush=True)

    # 2. Full job records + endtimes + arm NU params + output counts
    T.mkdir(parents=True, exist_ok=True)
    ws_by_arm = {a: RUN_INFO[r]["ws"] for a, r in ARM_RUN.items()}
    table, endtimes, arm_params = [], {}, {}
    n_fsc, n_par = 0, 0

    for arm, ws in ws_by_arm.items():
        run_name = ARM_RUN[arm]
        jobs = [j.model_dump(mode="json") for j in api.jobs.find(project_uid=[R.PROJECT_UID], workspace_uid=[ws])]
        n_rec = 0
        for d in jobs:
            uid = d["uid"]
            spec = d.get("spec") or {}
            outputs_trim = {}
            for ok, ov in (spec.get("outputs") or {}).items():
                ov = ov or {}
                outputs_trim[ok] = {
                    "latest_summary_stats": {
                        "fsc_info": (ov.get("latest_summary_stats") or {}).get("fsc_info")
                    },
                    "num_items": ov.get("num_items"),
                }
            # Also keep output_results num_items if present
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
            (T / uid / "job.json").write_text(json.dumps(slim, indent=1))
            table.append(f"{uid}\t{arm}")
            if spec.get("params"):
                n_par += 1
            if any((o.get("latest_summary_stats") or {}).get("fsc_info") for o in outputs_trim.values()):
                n_fsc += 1

            rec = {
                "arm": run_name,
                "workspace": ws,
                "status": d.get("status"),
                "started_at": d.get("started_at"),
                "completed_at": d.get("completed_at"),
                "killed_at": d.get("killed_at"),
                "failed_at": d.get("failed_at"),
                "end_at": d.get("completed_at") or d.get("killed_at") or d.get("failed_at"),
            }
            endtimes[uid] = rec
            if rec["started_at"] and not rec["completed_at"] and rec["end_at"]:
                n_rec += 1

            if uid == RUN_INFO[run_name]["handin"]:
                arm_params[arm] = {
                    "job": uid,
                    "n_particles": out_counts.get("particles"),
                    "params": spec.get("params"),
                }
        print(f"{arm} ({ws}): {len(jobs)} jobs pulled ({n_rec} killed/failed endtimes recovered); "
              f"handin={arm_params.get(arm, {}).get('job')} n={arm_params.get(arm, {}).get('n_particles')}", flush=True)

    (T / "jobtable.tsv").write_text("\n".join(table) + "\n")
    (E / "out/job_endtimes.json").write_text(json.dumps(endtimes, indent=1))
    (E / "out/s5_arm_params.json").write_text(json.dumps(arm_params, indent=1))
    print(f"-> {T}/ ({len(table)} jobs; {n_par} params, {n_fsc} FSC)", flush=True)

    # 3. Pull 3D poses for all 6 primary maps
    s34_dir = E / "work/s34"
    s34_dir.mkdir(parents=True, exist_ok=True)
    pose_jobs = [RUN_INFO[r]["handin"] for r in ARMS] + [RUN_INFO[r]["local"] for r in ARMS]
    for job in pose_jobs:
        dst = s34_dir / f"pose_{job}.npz"
        if dst.exists():
            print(f"pose {job}: cached", flush=True)
            continue
        d = api.jobs.load_output(R.PROJECT_UID, job, "particles", slots=["alignments3D"])
        pose = np.asarray(d["alignments3D/pose"], np.float32)
        split = np.asarray(d["alignments3D/split"], np.int8)
        b = io.BytesIO()
        np.savez(b, pose=pose, split=split)
        dst.write_bytes(b.getvalue())
        print(f"pose {job}: N={len(pose):,} split={np.bincount(split).tolist()}", flush=True)

    # 4. Pull particle locations for the 3 consensus stacks
    s5_dir = E / "work/s5"
    s5_dir.mkdir(parents=True, exist_ok=True)
    for arm in ("arm1", "arm2", "arm3"):
        job = RUN_INFO[ARM_RUN[arm]]["handin"]
        dst = s5_dir / f"loc_{arm}.npz"
        if dst.exists():
            print(f"loc {arm} ({job}): cached", flush=True)
            continue
        d = api.jobs.load_output(R.PROJECT_UID, job, "particles", slots=["location"])
        f = {k: d[k] for k in d.fields()}
        uid = np.asarray(f["location/micrograph_uid"])
        u, inv = np.unique(uid, return_inverse=True)
        path = f["location/micrograph_path"]
        first = np.zeros(len(u), int)
        first[inv[::-1]] = np.arange(len(uid))[::-1]
        sh = np.asarray(f["location/micrograph_shape"])
        b = io.BytesIO()
        np.savez(
            b,
            mic_uid=uid,
            x=np.asarray(f["location/center_x_frac"]) * sh[:, 1],
            y=np.asarray(f["location/center_y_frac"]) * sh[:, 0],
            shape=sh,
            psize=np.asarray(f.get("location/micrograph_psize_A", np.zeros(len(uid)))),
            u=u,
            upath=np.array([str(path[i]) for i in first]),
            puid=np.asarray(f["uid"]),
        )
        dst.write_bytes(b.getvalue())
        print(f"loc {arm} ({job}): N={len(uid):,} mics={len(u):,}", flush=True)

    print("ALL READONLY CRIOSPARC PULLS DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
