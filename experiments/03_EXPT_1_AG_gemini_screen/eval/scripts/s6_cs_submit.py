#!/usr/bin/env python3
"""EXPT_1_AG Section 6 — submit pre-registered Test 1b (solvent control) and Test 5 (reproducibility)
into evaluator-only workspace W21 via CryoSPARC API (no kubectl dependency).

Verbatims each arm's own class_3D parameters (J945 / J1044 / J1100) with ONLY compute_use_ssd=False
and the stated test change (solvent-shifted focus mask for Test 1b; seed or 50% random half for Test 5).

Run:
    <AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
        <AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1/scripts/s6_cs_submit.py --queue
"""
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
STATE = E / "out/s6_jobs.json"
LANES = ["astera-gpu-burst", "astera-gpu-burst2", "astera-gpu"]
UPLOAD_SUBDIR = "agentic_imports/eval_rep1_ag_s6"

CLAIMS = {
    "arm1": {
        "job": "J945",
        "particles": ("J924", "particles"),
        "mask": ("J894", "imported_mask_1"),
        "mask_focus": ("J944", "imported_mask_1"),
        "n_particles": 1366267,
        "psize": 1.1375,
        "K": 10,
    },
    "arm2": {
        "job": "J1044",
        "particles": ("J1038", "particles"),
        "mask": ("J1038", "mask"),
        "mask_focus": ("J1043", "mask"),
        "n_particles": 1786909,
        "psize": 0.91,
        "K": 10,
    },
    "arm3": {
        "job": "J1100",
        "particles": ("J1047", "particles"),
        "mask": ("J1046", "imported_mask_1"),
        "mask_focus": ("J1059", "imported_mask_1"),
        "n_particles": 1927874,
        "psize": 0.91,
        "K": 6,
    },
}


def load_verbatim_params(uid: str, **overrides) -> dict:
    j = json.loads((ROOT / f"tmp/s8_jobs/{uid}/job.json").read_text())
    raw = j["spec"]["params"]
    # Keep only non-None parameters plus explicit overrides, forcing compute_use_ssd=False
    p = {k: v for k, v in raw.items() if v is not None}
    p["compute_use_ssd"] = False
    p.update(overrides)
    return p


def main() -> int:
    s5 = json.loads((E / "out/s5_jobs.json").read_text())
    W = s5["workspace"]
    cs = Broker(R.run("arm1_rep1")).cs
    api = cs.api

    st = json.loads(STATE.read_text()) if STATE.exists() else {"project": R.PROJECT_UID, "workspace": W, "jobs": {}}

    def save():
        STATE.write_text(json.dumps(st, indent=1))

    def create(key: str, typ: str, title: str, params: dict, inputs: dict[str, tuple[str, str]]) -> str:
        if key in st["jobs"] and st["jobs"][key].get("connected"):
            return st["jobs"][key]["uid"]
        if key not in st["jobs"]:
            j = api.jobs.create(R.PROJECT_UID, W, params, type=typ, title=title)
            st["jobs"][key] = {"uid": j.uid, "type": typ, "title": title, "params": params, "inputs": {}}
            save()
        uid = st["jobs"][key]["uid"]
        if not st["jobs"][key].get("connected"):
            for inp, (sj, so) in inputs.items():
                real_sj = st["jobs"][sj]["uid"] if sj in st["jobs"] else sj
                api.jobs.connect(R.PROJECT_UID, uid, inp, source_job_uid=real_sj, source_output_name=so)
                st["jobs"][key]["inputs"][inp] = f"{real_sj}.{so}"
            st["jobs"][key]["connected"] = True
            save()
            print(f"created {key:26} {uid:6}  {title}", flush=True)
        return uid

    def upload_and_import(key: str, local_path: Path, psize: float) -> str:
        if key in st["jobs"] and st["jobs"][key].get("connected"):
            return st["jobs"][key]["uid"]
        rel = f"{UPLOAD_SUBDIR}/{local_path.name}"
        print(f"uploading {local_path.name} -> {rel} ...", flush=True)
        cs.upload(R.PROJECT_UID, rel, str(local_path), overwrite=True)
        abs_path = f"{R.PROJECT_DIR}/{rel}"
        return create(
            key,
            "import_volumes",
            f"eval_ag s6 import {local_path.name}",
            {"volume_blob_path": abs_path, "volume_out_name": "mask", "volume_psize": psize},
            {},
        )

    # ---- Stage 1: Upload & import 6 solvent control masks (Test 1b) ----
    ctrl_dir = E / "work/s6/ctrl"
    for arm, cfg in CLAIMS.items():
        upload_and_import(f"imp_{arm}_ctrl_focus", ctrl_dir / f"{arm}_focus_solvent_ctrl.mrc", cfg["psize"])
        upload_and_import(f"imp_{arm}_ctrl_solv", ctrl_dir / f"{arm}_solv_plus_ctrl.mrc", cfg["psize"])

    # ---- Stage 2: Test 1b solvent-shifted focus class_3D + per-class homo_reconstruct ----
    for arm, cfg in CLAIMS.items():
        params = load_verbatim_params(cfg["job"])
        create(
            f"t1_{arm}_ctrl_class",
            "class_3D",
            f"eval_ag s6 test1b {arm} CONTROL: {cfg['job']} params, focus mask in solvent",
            params,
            {
                "particles": cfg["particles"],
                "mask": (f"imp_{arm}_ctrl_solv", "imported_mask_1"),
                "mask_focus": (f"imp_{arm}_ctrl_focus", "imported_mask_1"),
            },
        )
        for k in range(cfg["K"]):
            create(
                f"t1_{arm}_ctrl_c{k}",
                "homo_reconstruct",
                f"eval_ag s6 test1b {arm} CONTROL class {k} half-maps",
                {"compute_use_ssd": False},
                {"particles": (f"t1_{arm}_ctrl_class", f"particles_class_{k}")},
            )

    # ---- Stage 3: Test 5 within-arm reproducibility (2 disjoint 50% halves + 2 fresh seeds) ----
    for arm, cfg in CLAIMS.items():
        half = cfg["n_particles"] // 2
        create(
            f"t5_{arm}_split",
            "particle_sets",
            f"eval_ag s6 test5 {arm} 50/50 split ({half:,} each)",
            {"set_split_num": 2, "set_split_size": half, "set_split_random": True},
            {"particles_A": cfg["particles"]},
        )
        for h in (0, 1):
            create(
                f"t5_{arm}_half{h}",
                "class_3D",
                f"eval_ag s6 test5 {arm} {cfg['job']} params on random half {h}",
                load_verbatim_params(cfg["job"]),
                {
                    "particles": (f"t5_{arm}_split", f"split_{h}"),
                    "mask": cfg["mask"],
                    "mask_focus": cfg["mask_focus"],
                },
            )
        for si, seed in ((1, 10853), (2, 20853)):
            create(
                f"t5_{arm}_seed{si}",
                "class_3D",
                f"eval_ag s6 test5 {arm} {cfg['job']} params fresh seed {seed}",
                load_verbatim_params(cfg["job"], random_seed=seed),
                {
                    "particles": cfg["particles"],
                    "mask": cfg["mask"],
                    "mask_focus": cfg["mask_focus"],
                },
            )

    if "--queue" in sys.argv:
        # Queue order: imports & splits -> solvent ctrl class_3D -> test5 halves -> test5 seeds -> ctrl recons
        order = (
            [k for k in sorted(st["jobs"]) if k.startswith("imp_") or k.endswith("_split")]
            + [k for k in sorted(st["jobs"]) if k.endswith("_ctrl_class")]
            + [k for k in sorted(st["jobs"]) if "_half" in k]
            + [k for k in sorted(st["jobs"]) if "_seed" in k]
            + [k for k in sorted(st["jobs"]) if "_ctrl_c" in k and not k.endswith("_ctrl_class")]
        )
        i = 0
        for k in order:
            j = st["jobs"][k]
            if j.get("queued"):
                continue
            lane = LANES[i % len(LANES)]
            i += 1
            api.jobs.enqueue(R.PROJECT_UID, j["uid"], lane=lane)
            j["queued"] = lane
            save()
            print(f"queued  {k:26} {j['uid']:6} -> {lane}", flush=True)

    print(f"\nworkspace {W}; total Section 6 jobs in state: {len(st['jobs'])}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
