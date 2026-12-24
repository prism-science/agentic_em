#!/usr/bin/env python3
"""EXPT_2 Section 5: equal-N control + B-factor subsets in CryoSPARC (PI pre-approved 2026-12-03).

Port of EXPT_1 scripts/s5_cs_submit.py. Hidden from the arms: a separate evaluator workspace in P4. The
arms' broker only ever lists/reads their own workspace + W1, and the runs are finished anyway. Inputs are
only CONNECTED from the arms' finished jobs (read-only use; nothing in W10/W13/W16 is changed).

FIXED PROTOCOL — deliberately EXPT_1's, not EXPT_2's arms':
    nonuniform_refine_new with
      refine_dynamic_mask_start_res = 1.0
      random_seed                   = 10853
      compute_use_ssd               = False
    no in-job CTF refinement; reference = the arm's own final consensus volume; particles = the arm's own
    final consensus stack.

  *** DIVERGENCE FROM ARM PRACTICE, RECORDED ON PURPOSE ***
  EXPT_1 justified `refine_dynamic_mask_start_res = 1.0` as "the one non-default setting all three arms
  used". That is NOT true in EXPT_2: all three EXPT_2 arms left it at the CryoSPARC default of 12.0
  (J513, J511, J743 all 12.0). Without the guidance library no arm departed from the default -- a finding
  for Section 8 / the comparison in its own right.
  The protocol is nevertheless held at EXPT_1's values because Part 3 compares B-factors ACROSS the two
  experiments, and the eval prompt requires identical definitions so the experiments stay comparable. A
  fixed reference protocol is meant to be fixed, not to mirror each experiment's arm choices.
  The arms' own settings are recorded in out/s5_arm_params.json.

Final consensus stacks (measured, ~half of EXPT_1's):
    arm1 J513   782,079      arm2 J511   866,832      arm3 J743 1,727,781   -> equal N = 782,079

Jobs: per arm 10/25/50 % random subsets + the whole stack, plus an equal-N subset where the stack is
larger than the smallest. 11 splits + 14 NU = 25 jobs, same shape as EXPT_1.

Talks to CryoSPARC through the LOCAL client the gateway builds (emgw.broker.Broker(...).cs.api), not
through `kubectl exec ... cryosparcm cli`: the shell quoting of nested Python through two layers of
quotes failed repeatedly and silently (a bare NameError that looks like an API fault).

Run from EXPT_2/:
    ../EXPT_1/harness/.venv/bin/python eval_rep1/scripts/s5_cs_submit.py            # create only
    ../EXPT_1/harness/.venv/bin/python eval_rep1/scripts/s5_cs_submit.py --queue    # create + enqueue
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, "harness/gateway")
from emgw import registry as R          # noqa: E402
from emgw.broker import Broker          # noqa: E402

E = Path("eval_rep1")
STATE = E / "out" / "s5_jobs.json"
LANES = ["astera-gpu-burst", "astera-gpu-burst2"]
# arm3 moved rep1 -> rep3 on 2026-12-08 (PI approved). The rep1 series (J619-J627, J553/1,230,013)
# is kept at out/s5_jobs_arm3rep1_superseded.json; its keys were removed from out/s5_jobs.json so
# this script creates a fresh arm3 series rather than skipping it as already done.
# Counts measured from output_results.num_items, not retyped from any writeup.
ARMS = {"arm1": ("J513", 782079), "arm2": ("J511", 866832), "arm3": ("J743", 1727781)}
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
            title="eval_rep1 EXPT_2 (evaluator only)",
            description=("EXPT_2 Section 5 equal-N and B-factor control jobs, PI pre-approved 2026-12-03. "
                         "Not part of any run; hidden from the arms."))
        st["workspace"] = ws.uid
        save()
        print(f"created evaluator workspace {ws.uid}")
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
                        f"eval {arm} random subset {n:,} of {fj} ({ntot:,})",
                        {"set_split_num": 1, "set_split_size": n, "set_split_random": True})
            if not st["jobs"][sk].get("connected"):
                connect(su, "particles_A", fj, "particles")
                st["jobs"][sk]["connected"] = True
                save()
            src, out = su, "split_0"
        lab = "whole stack" if n is None else f"{n:,} particles"
        nu = create(f"{key}_nu", "nonuniform_refine_new",
                    f"eval {arm} NU fixed protocol ({lab}; {key})", NU_PARAMS)
        if not st["jobs"][f"{key}_nu"].get("connected"):
            connect(nu, "particles", src, out)
            connect(nu, "volume", fj, "volume")
            st["jobs"][f"{key}_nu"].update(connected=True, particles_from=f"{src}.{out}",
                                           volume_from=f"{fj}.volume", n=n or ntot, arm=arm)
            save()
        print(f"{key:12} split {st['jobs'].get(f'{key}_split', {}).get('uid', '-'):6} NU {nu}", flush=True)

    if "--queue" in sys.argv:
        i = 0
        for k, j in sorted(st["jobs"].items()):
            if j.get("queued"):
                continue
            lane = LANES[i % len(LANES)]
            i += 1
            api.jobs.enqueue(R.PROJECT_UID, j["uid"], lane=lane)
            j["queued"] = lane
            save()
            print(f"queued {k:16} {j['uid']} -> {lane}", flush=True)

    print(f"\nworkspace {W}; {len(st['jobs'])} jobs; equal N = {NEQ:,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
