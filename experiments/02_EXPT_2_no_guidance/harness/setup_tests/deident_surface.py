#!/usr/bin/env python3
"""Leakage grep #2: the CryoSPARC metadata surface, as the agent receives it.

Every field below reaches a processing agent through ordinary permitted `cs`
calls. Each is passed through `deident.outbound` exactly as the gateway does,
and must come out free of banned tokens.

Verified 2026-11-30 against P4, where four fields leaked BEFORE aliasing:
    project.title            'AgenticEM_processing - EMPIAR 10853, v2'
    project.project_dir      .../CS-agenticem-processing-empiar-10853-v2
    J1.params_set            blob_paths = <raw dir>/20210311*.tif
    J2.params_set            blob_paths = <raw dir>/20210312*.tif

PI condition 2 (2026-12-01): a NEW project creates fresh instances of
project.title, project_dir and J1/J2.params_set, so this must be re-run against
the new project, not just the old one.

Read-only. Usage, from EXPT_2/:
    ../EXPT_1/harness/.venv/bin/python setup_tests/deident_surface.py [PROJECT_UID]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness" / "gateway"))

from emgw import deident, registry as R     # noqa: E402
from emgw.broker import Broker              # noqa: E402

JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]


def main() -> int:
    puid = sys.argv[1] if len(sys.argv) > 1 else R.PROJECT_UID
    api = Broker(R.run("arm1_rep1")).cs.api
    p = api.projects.find_one(puid)

    raw_leak = alias_leak = checked = 0
    rows = []

    def check(label, obj):
        nonlocal raw_leak, alias_leak, checked
        checked += 1
        s = json.dumps(obj, default=str)
        before, after = deident.scan(s), deident.scan(deident.outbound(s))
        raw_leak += bool(before)
        alias_leak += bool(after)
        rows.append((label, before, after))

    check("project.title", p.title)
    check("project.project_dir", p.project_dir)
    for uid in JOBS:
        j = api.jobs.find_one(puid, uid)
        params = j.spec.params.model_dump(exclude_defaults=True) if hasattr(j.spec.params, "model_dump") else {}
        check(f"{uid}.params_set", params)
        check(f"{uid}.title/type", {"title": j.title, "type": j.spec.type})
    check("workspace titles", [w.title for w in api.workspaces.find(project_uid=[puid])])

    print(f"project {puid} {p.title!r}\n")
    for label, before, after in rows:
        if after:
            state = f"LEAK {after}"
        elif before:
            state = f"clean (aliased away: {','.join(before)})"
        else:
            state = "clean"
        print(f"  {label:26} {state}")

    print(f"\n  fields checked          : {checked}")
    print(f"  leaking before aliasing : {raw_leak}")
    print(f"  leaking after aliasing  : {alias_leak}")
    print("\nRESULT:", "CLEAN — nothing reaches the agent" if alias_leak == 0 else ">>> LEAK REMAINS")
    return 1 if alias_leak else 0


if __name__ == "__main__":
    sys.exit(main())
