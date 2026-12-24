#!/usr/bin/env python3
"""Attach the prepared W1 clone as a new CryoSPARC project, then verify it job
by job against the source. Adapted from EXPT_1's attach_verify.py, which is the
route that worked for P2 -> P4 (the jobs.import_job route failed and was deleted).

READ-ONLY with respect to the source project. It attaches a directory that was
prepared separately; it never writes to, prunes or modifies P4.

Verification is the gate. Per the PI (2026-12-01): if J3/J4 parameters DRIFT from
the source, stop and fall back to P4 plus the hardened broker scope - do not
paper over it and do not hand-pin parameters. Drifted starting material breaks
comparability of everything downstream, which is the actual scientific claim,
whereas the enumeration risk is closed 20/20 by measurement and independently
covered by the provenance assertions.

Usage, from EXPT_2/:
    ../EXPT_1/harness/.venv/bin/python setup_tests/attach_and_verify.py            # attach + verify
    ../EXPT_1/harness/.venv/bin/python setup_tests/attach_and_verify.py --verify-only P5
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness" / "gateway"))

from emgw import registry as R          # noqa: E402
from emgw.broker import Broker          # noqa: E402

NEW_DIR = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-x2-c14"
SRC_UID = "P4"                          # source; NEVER modified
JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]

api = Broker(R.run("arm1_rep1")).cs.api


def ins(j):
    return {k: [(c.job_uid, c.output) for c in v.connections]
            for k, v in j.spec.inputs.root.items()} if j.spec.inputs else {}


def res(j):
    return {k: (v.num_items, sorted(r.name for r in v.results)) for k, v in j.spec.outputs.root.items()}


def params(j):
    return j.spec.params.model_dump(exclude_defaults=True) if hasattr(j.spec.params, "model_dump") else {}


def main() -> int:
    if "--verify-only" in sys.argv:
        puid = sys.argv[sys.argv.index("--verify-only") + 1]
    else:
        p = api.projects.attach(path=NEW_DIR)
        puid = p.uid
        print(f"attached as {puid} {p.title!r}  import_status={p.import_status}", flush=True)
        for _ in range(360):
            p = api.projects.find_one(puid)
            if p.import_status not in (None, "importing"):
                break
            time.sleep(10)

    p = api.projects.find_one(puid)
    print(f"\n{puid} {p.title!r}\n  dir={p.project_dir}\n  import_status={p.import_status} "
          f"failed_jobs={p.import_failed_job_count}")
    wss = [(w.uid, w.title) for w in api.workspaces.find(project_uid=[puid])]
    print(f"  workspaces: {wss}")
    if len(wss) != 1 or wss[0][0] != "W1":
        print("  WARNING: expected exactly W1 in the clone")

    print(f"\njob-by-job comparison against {SRC_UID} (the source is only READ):")
    ok = True
    drift = []
    for u in JOBS:
        a = api.jobs.find_one(SRC_UID, u)
        c = api.jobs.find_one(puid, u)
        same = dict(type=a.spec.type == c.spec.type,
                    status=str(a.status) == str(c.status),
                    inputs=ins(a) == ins(c),
                    outputs=res(a) == res(c),
                    params=params(a) == params(c),
                    title=a.title == c.title,
                    events=len(api.jobs.get_event_logs(SRC_UID, u)) == len(api.jobs.get_event_logs(puid, u)))
        bad = [k for k, v in same.items() if not v]
        ok &= not bad
        print(f"  {u} {c.spec.type:32} {str(c.status):10} -> {'IDENTICAL' if not bad else 'DIFF: ' + ', '.join(bad)}")
        if "params" in bad:
            pa, pc = params(a), params(c)
            for k in sorted(set(pa) | set(pc)):
                if pa.get(k) != pc.get(k):
                    print(f"       param {k}: source={pa.get(k)!r}  clone={pc.get(k)!r}")
                    drift.append((u, k, pa.get(k), pc.get(k)))

    print()
    if ok:
        print(f"VERDICT: the clone is identical to {SRC_UID} across all {len(JOBS)} W1 jobs.")
        print("         Starting material is byte-identical; proceed with the new project.")
        return 0
    print("VERDICT: DRIFT DETECTED.")
    for u, k, s, c in drift:
        print(f"   {u}.{k}: source={s!r} clone={c!r}")
    print("\nPer the PI's pre-approved branch: STOP. Do not hand-pin parameters.")
    print("Fall back to P4 with the hardened broker scope (20/20 enumeration denials")
    print("plus the provenance assertions), and delete this clone.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
