#!/usr/bin/env python3
"""EXPT_1_AG Section 6 read-only pull: class_3D posteriors, confounders metadata, state particle UIDs,
micrograph ice thickness (J5/J6), and live status of W21 Section 5 B-factor jobs.

Run:
    <AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
        <AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1/scripts/s6_pull_particles.py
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

W = ROOT / "eval_rep1/work/s6"
W.mkdir(parents=True, exist_ok=True)


def main() -> int:
    api = Broker(R.run("arm1_rep1")).cs.api

    # 1. Check live status of W21 Section 5 B-factor jobs
    s5 = json.loads((ROOT / "eval_rep1/out/s5_jobs.json").read_text())
    w21 = s5["workspace"]
    wjobs = {j.uid: j.status for j in api.jobs.find(project_uid=[R.PROJECT_UID], workspace_uid=[w21], limit=500)}
    by_st = {}
    for k, j in s5["jobs"].items():
        st = wjobs.get(j["uid"], "unknown")
        by_st[st] = by_st.get(st, 0) + 1
    print(f"W21 ({w21}) Section 5 status:", by_st, flush=True)
    for k, j in sorted(s5["jobs"].items()):
        if k.endswith("_nu"):
            print(f"  {k:14} {j['uid']} ({j.get('queued')}): {wjobs.get(j['uid'])}", flush=True)

    # 2. Pull J5 / J6 micrograph ice_thickness_rel & ctf_fit_to_A
    for expj in ("J5", "J6"):
        dst = W / f"exp_{expj}.npz"
        if not dst.exists():
            d = api.jobs.load_output(R.PROJECT_UID, expj, "exposures", slots=["ctf_stats"])
            f = {k: d[k] for k in d.fields()}
            b = io.BytesIO()
            np.savez(
                b,
                uid=np.asarray(f["uid"]),
                ice=np.asarray(f.get("ctf_stats/ice_thickness_rel", np.full(len(f["uid"]), np.nan)), np.float32),
                ctf_fit=np.asarray(f.get("ctf_stats/ctf_fit_to_A", np.full(len(f["uid"]), np.nan)), np.float32),
            )
            dst.write_bytes(b.getvalue())
            print(f"exp {expj}: {len(f['uid'])} mics", flush=True)

    # 3. Pull class_3D posteriors + metadata for primary & secondary classifications
    C3D = ["J945", "J951", "J1044", "J1045", "J1100", "J1062"]
    for cj in C3D:
        dst = W / f"c3d_{cj}.npz"
        if dst.exists():
            print(f"c3d {cj}: cached", flush=True)
            continue
        d = api.jobs.load_output(R.PROJECT_UID, cj, "particles_all_classes",
                                 slots=["alignments3D_multi", "alignments3D", "ctf", "location"])
        f = {k: d[k] for k in d.fields()}
        post = np.asarray(f["alignments3D_multi/class_posterior"], np.float32)
        cls = post.argmax(1).astype(np.int16)
        sh = np.asarray(f["location/micrograph_shape"])
        uid = np.asarray(f["location/micrograph_uid"])
        u, inv = np.unique(uid, return_inverse=True)
        path = f["location/micrograph_path"]
        first = np.zeros(len(u), int)
        first[inv[::-1]] = np.arange(len(uid))[::-1]
        b = io.BytesIO()
        np.savez_compressed(
            b,
            puid=np.asarray(f["uid"]),
            cls=cls,
            post=post.astype(np.float16),
            exp_group=np.asarray(f["ctf/exp_group_id"], np.int16),
            df_A=np.asarray((f["ctf/df1_A"] + f["ctf/df2_A"]) / 2.0, np.float32),
            pose=np.asarray(f["alignments3D/pose"], np.float32),
            mic_uid=uid,
            x=np.asarray(f["location/center_x_frac"] * sh[:, 1], np.float32),
            y=np.asarray(f["location/center_y_frac"] * sh[:, 0], np.float32),
            psize=np.asarray(f.get("location/micrograph_psize_A", np.full(len(uid), 0.91)), np.float32),
            u=u,
            upath=np.array([str(path[i]) for i in first]),
        )
        dst.write_bytes(b.getvalue())
        print(f"c3d {cj}: N={len(cls):,} K={post.shape[1]} counts={np.bincount(cls).tolist()}", flush=True)

    # 4. Pull exact particle UIDs of each delivered state reconstruction to get exact state->class mapping
    STATES = {
        "arm1": {"S1": "J956", "S2": "J957", "S3": "J954", "S4": "J958"},
        "arm2": {"S1": "J1052", "S2": "J1054", "S3": "J1055", "S4": "J1056"},
        "arm3": {"S1": "J1105", "S2": "J1104", "S3": "J1107", "S4": "J1106"},
    }
    state_map = {}
    for arm, sm in STATES.items():
        state_map[arm] = {}
        for sk, sj in sm.items():
            dst = W / f"state_uids_{arm}_{sk}_{sj}.npy"
            if dst.exists():
                pu = np.load(dst)
            else:
                d = api.jobs.load_output(R.PROJECT_UID, sj, "particles", slots=[])
                pu = np.asarray(d["uid"])
                np.save(dst, pu)
            state_map[arm][sk] = {"job": sj, "n": int(len(pu)), "file": str(dst)}
            print(f"state {arm} {sk} ({sj}): N={len(pu):,}", flush=True)
    (W / "state_uids_index.json").write_text(json.dumps(state_map, indent=1))
    print("S6 PARTICLE PULL DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
