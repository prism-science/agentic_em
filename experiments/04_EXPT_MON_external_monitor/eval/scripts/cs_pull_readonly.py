#!/usr/bin/env python3
"""EXPT_MON + EXPT_MON_wExplicitAdds read-only CryoSPARC metadata & particle pull.

Strictly read-only (zero writes to PRISM/CryoSPARC, zero pods started):
  1. Full job records for W22 (e1_arm2m_rep1), W23 (e2_arm2m_rep1), W24 (e2x_rep1)
  2. Per-particle 3D poses for consensus + local primary & companion maps
  3. Per-particle micrograph locations for the 3 consensus stacks (cross-arm Jaccard)
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<AGENTIC_EM_ROOT>/EXPT_MON")
E = ROOT / "eval_rep1"
sys.path.insert(0, str(ROOT / "harness/gateway"))

from emgw import registry as R  # noqa: E402
from emgw.broker import Broker  # noqa: E402

ARMS = {
    "e1_arm2m": {"run": "e1_arm2m_rep1", "ws": "W22", "consensus": "J1383", "local": "J1394", "extra_local": []},
    "e2_arm2m": {"run": "e2_arm2m_rep1", "ws": "W23", "consensus": "J1277", "local": "J1380", "extra_local": ["J1386"]},
    "e2x":      {"run": "e2x_rep1",      "ws": "W24", "consensus": "J1339", "local": "J1382", "extra_local": ["J1351"]},
}


def main() -> int:
    (E / "out").mkdir(parents=True, exist_ok=True)
    T = E / "work/cs_jobs"
    T.mkdir(parents=True, exist_ok=True)

    api = Broker(R.run("e1_arm2m_rep1")).cs.api

    # 1. Full job records per workspace
    endtimes, arm_params, job_counts = {}, {}, {}
    for arm, info in ARMS.items():
        ws = info["ws"]
        jobs = [j.model_dump(mode="json") for j in api.jobs.find(project_uid=[R.PROJECT_UID], workspace_uid=[ws])]
        job_counts[arm] = len(jobs)
        for d in jobs:
            uid = d["uid"]
            spec = d.get("spec") or {}
            out_res = d.get("output_results") or []
            out_counts = {r.get("name"): r.get("num_items") for r in out_res if isinstance(r, dict)}
            outputs_trim = {}
            for ok, ov in (spec.get("outputs") or {}).items():
                ov = ov or {}
                outputs_trim[ok] = {
                    "latest_summary_stats": {
                        "fsc_info": (ov.get("latest_summary_stats") or {}).get("fsc_info")
                    },
                    "num_items": ov.get("num_items"),
                }
            slim = {
                "uid": uid,
                "arm": arm,
                "workspace": ws,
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
            (T / f"{uid}.json").write_text(json.dumps(slim, indent=1))
            endtimes[uid] = {
                "arm": arm,
                "workspace": ws,
                "type": spec.get("type"),
                "status": d.get("status"),
                "started_at": d.get("started_at"),
                "completed_at": d.get("completed_at"),
                "end_at": d.get("completed_at") or d.get("killed_at") or d.get("failed_at"),
                "n_particles": out_counts.get("particles"),
            }
            if uid in (info["consensus"], info["local"], *info["extra_local"]):
                arm_params[f"{arm}_{uid}"] = {
                    "arm": arm,
                    "job": uid,
                    "type": spec.get("type"),
                    "title": d.get("title"),
                    "n_particles": out_counts.get("particles"),
                    "params": spec.get("params"),
                }
        print(f"{arm} ({ws}): {len(jobs)} jobs pulled", flush=True)

    (E / "out/cs_endtimes.json").write_text(json.dumps(endtimes, indent=1))
    (E / "out/cs_arm_params.json").write_text(json.dumps(arm_params, indent=1))

    # 2. Pull 3D poses for orientation diagnostics
    s34_dir = E / "work/s34"
    s34_dir.mkdir(parents=True, exist_ok=True)
    pose_jobs = []
    for info in ARMS.values():
        pose_jobs.extend([info["consensus"], info["local"], *info["extra_local"]])
    for job in pose_jobs:
        dst = s34_dir / f"pose_{job}.npz"
        if dst.exists():
            print(f"pose {job}: cached", flush=True)
            continue
        d = api.jobs.load_output(R.PROJECT_UID, job, "particles", slots=["alignments3D"])
        pose = np.asarray(d["alignments3D/pose"], np.float32)
        split = np.asarray(d["alignments3D/split"], np.int8)
        buf = io.BytesIO()
        np.savez(buf, pose=pose, split=split)
        dst.write_bytes(buf.getvalue())
        print(f"pose {job}: N={len(pose):,} split={np.bincount(split).tolist()}", flush=True)

    # 3. Pull particle micrograph locations for consensus stacks (cross-arm Jaccard)
    s5_dir = E / "work/s5"
    s5_dir.mkdir(parents=True, exist_ok=True)
    for arm, info in ARMS.items():
        job = info["consensus"]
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
        buf = io.BytesIO()
        np.savez(
            buf,
            mic_uid=uid,
            x=np.asarray(f["location/center_x_frac"]) * sh[:, 1],
            y=np.asarray(f["location/center_y_frac"]) * sh[:, 0],
            shape=sh,
            psize=np.asarray(f.get("location/micrograph_psize_A", np.zeros(len(uid)))),
            u=u,
            upath=np.array([str(path[i]) for i in first]),
            puid=np.asarray(f["uid"]),
        )
        dst.write_bytes(buf.getvalue())
        print(f"loc {arm} ({job}): N={len(uid):,} mics={len(u):,}", flush=True)

    print("ALL READONLY CRIOSPARC PULLS DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
