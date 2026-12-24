#!/usr/bin/env python3
"""EXPT_1_AG Section 5: equal-N control + B-factor subsets in CryoSPARC (dedicated eval_rep1_ag workspace).

Exact EXPT_1 / EXPT_2 fixed reference protocol:
  nonuniform_refine_new with:
    refine_dynamic_mask_start_res = 1.0
    random_seed                   = 10853
    compute_use_ssd               = False
  no in-job CTF refinement; reference = arm's own final consensus volume; particles = arm's own final stack.

Final consensus stacks (verified live from CryoSPARC outputs):
  arm1 J899   1,366,267
  arm2 J1034  1,786,909
  arm3 J1039  1,927,874  -> equal N = 1,366,267

Submits 11 random splits + 14 NU refinements = 25 jobs into a dedicated evaluator workspace
("eval_rep1 EXPT_1_AG (evaluator only)") across astera-gpu, astera-gpu-burst, astera-gpu-burst2.

Run:
    <AGENTIC_EM_ROOT>/EXPT_1/harness/.venv/bin/python \
        <AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1/scripts/s5_cs_submit.py --queue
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
STATE = E / "out" / "s5_jobs.json"
LANES = ["astera-gpu-burst", "astera-gpu-burst2", "astera-gpu"]

ARMS = {"arm1": ("J899", 1366267), "arm2": ("J1034", 1786909), "arm3": ("J1039", 1927874)}
NEQ = min(n for _, n in ARMS.values())
NU_PARAMS = {"refine_dynamic_mask_start_res": 1.0, "random_seed": 10853, "compute_use_ssd": False}


def main() -> int:
    api = Broker(R.run("arm1_rep1")).cs.api
    st = json.loads(STATE.read_text()) if STATE.exists() else {"project": R.PROJECT_UID, "jobs": {}}

    def save():
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(st, indent=1))

    if "workspace" not in st:
        ws = api.workspaces.create(
            R.PROJECT_UID,
            title="eval_rep1 EXPT_1_AG (evaluator only)",
            description=("EXPT_1_AG Section 5 equal-N & B-factor control jobs + Section 6 claim tests. "
                         "Evaluator only; arms finished."))
        st["workspace"] = ws.uid
        save()
        print(f"created evaluator workspace {ws.uid}", flush=True)
    W = st["workspace"]

    def create(key, typ, title, params):
        if key in st["jobs"]:
            return st["jobs"][key]["uid"]
        j = api.jobs.create(R.PROJECT_UID, W, params, type=typ, title=title)
        st["jobs"][key] = {"uid": j.uid, "type": typ, "title": title, "params": params}
        save()
        return j.uid

    def connect(uid, inp, src, out):
        api.jobs.connect(R.PROJECT_UID, uid, inp, source_job_uid=src, source_output_name=out)

    plan = []
    for arm, (fj, n) in ARMS.items():
        for pct in (10, 25, 50):
            plan.append((f"{arm}_p{pct}", arm, round(n * pct / 100)))
        plan.append((f"{arm}_p100", arm, None))
        if n > NEQ:
            plan.append((f"{arm}_eqN", arm, NEQ))

    for key, arm, n in plan:
        fj, ntot = ARMS[arm]
        if f"{key}_nu" in st["jobs"] and st["jobs"][f"{key}_nu"].get("connected"):
            continue
        if n is None:
            src, out = fj, "particles"
        else:
            sk = f"{key}_split"
            su = create(sk, "particle_sets",
                        f"eval_ag {arm} random subset {n:,} of {fj} ({ntot:,})",
                        {"set_split_num": 1, "set_split_size": n, "set_split_random": True})
            if not st["jobs"][sk].get("connected"):
                connect(su, "particles_A", fj, "particles")
                st["jobs"][sk]["connected"] = True
                save()
            src, out = su, "split_0"
        lab = "whole stack" if n is None else f"{n:,} particles"
        nu = create(f"{key}_nu", "nonuniform_refine_new",
                    f"eval_ag {arm} NU fixed protocol ({lab}; {key})", NU_PARAMS)
        if not st["jobs"][f"{key}_nu"].get("connected"):
            connect(nu, "particles", src, out)
            connect(nu, "volume", fj, "volume")
            st["jobs"][f"{key}_nu"].update(connected=True, particles_from=f"{src}.{out}",
                                           volume_from=f"{fj}.volume", n=n or ntot, arm=arm)
            save()
        print(f"{key:12} split {st['jobs'].get(f'{key}_split', {}).get('uid', '-'):6} NU {nu}", flush=True)

    if "--queue" in sys.argv:
        i = 0
        # Queue splits first (CPU, instant), then NU jobs round-robin across all 3 GPU lanes
        for pass_split in (True, False):
            for k, j in sorted(st["jobs"].items()):
                is_split = k.endswith("_split")
                if is_split != pass_split or j.get("queued"):
                    continue
                lane = LANES[i % len(LANES)]
                i += 1
                api.jobs.enqueue(R.PROJECT_UID, j["uid"], lane=lane)
                j["queued"] = lane
                save()
                print(f"queued {k:16} {j['uid']} -> {lane}", flush=True)

    print(f"\nworkspace {W}; {len(st['jobs'])} jobs; equal N = {NEQ:,}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
