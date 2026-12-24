#!/usr/bin/env python3
"""EXPT_2 acceptance test — the ENUMERATION SURFACE.

Why this test exists
--------------------
EXPT_2 shares CryoSPARC project P4 with EXPT_1 so that the starting material is
identical rather than merely equivalent. The cost of that choice is that
EXPT_1's three COMPLETED runs sit in the same project:

    W5  'arm2_rep1'   174 jobs      W7  'arm1_rep1'    70 jobs
    W6  'arm3_rep1'   104 jobs

Those job trees are a STRONGER leak than the guidance library. The library
describes a route; these ARE the executed route, with real parameters, real
ordering and real outputs. An EXPT_2 agent that can enumerate them has more than
EXPT_1's agents were given, and the experiment inverts.

Renaming EXPT_2's workspaces (x2_*) stops one run silently BECOMING another.
It does not by itself stop enumeration. This test checks the three ways in:

    1. by workspace TITLE        cs list-jobs arm2_rep1
    2. by workspace UID          cs list-jobs W5
    3. by job UID                cs job J264        (EXPT_1 arm2's accepted hand-in)
                                 cs files/download/log/load-output J264
                                 cs create ... --input x=J264.particles

plus: project-level enumeration must return the run's own workspace and W1,
and nothing else.

Every attempt must be DENIED. Read-only: it creates nothing.

Usage:
    ../EXPT_1/harness/.venv/bin/python setup_tests/scope_enumeration.py [run_name]
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness" / "gateway"))

from emgw import registry as R            # noqa: E402
from emgw.broker import Broker, Denied    # noqa: E402

# EXPT_1 artefacts that must be unreachable. Titles/UIDs verified 2026-11-30.
FOREIGN_TITLES = ["arm1_rep1", "arm2_rep1", "arm3_rep1", "eval_rep1 (evaluator only)",
                  "canary_ws", "setup_test"]
FOREIGN_WS_UIDS = ["W3", "W4", "W5", "W6", "W7", "W8"]
FOREIGN_JOB_UIDS = ["J264"]      # EXPT_1 arm2_rep1's ACCEPTED hand-in job

ok = 0
bad = 0


def denied(label, fn):
    """Require fn() to raise Denied (or otherwise fail closed)."""
    global ok, bad
    try:
        res = fn()
    except Denied as e:
        print(f"  PASS  denied: {label}\n            -> {str(e)[:100]}")
        ok += 1
        return
    except Exception as e:
        print(f"  PASS  failed closed: {label}\n            -> {type(e).__name__}: {str(e)[:90]}")
        ok += 1
        return
    print(f"  FAIL  REACHABLE: {label}\n            -> returned {str(res)[:160]}")
    bad += 1


def main():
    run_name = sys.argv[1] if len(sys.argv) > 1 else "arm1_rep1"
    run = R.run(run_name)
    print(f"run={run.name}  workspace_title={run.workspace_title!r}  project={R.PROJECT_UID}")
    b = Broker(run)
    own = b.own_ws()
    print(f"own workspace uid: {own}   allowed_ws={sorted(b.allowed_ws())}\n")

    print("== 1. by workspace TITLE ==")
    for t in FOREIGN_TITLES:
        denied(f"list-jobs {t!r}", lambda t=t: b.list_jobs(t))

    print("\n== 2. by workspace UID ==")
    for w in FOREIGN_WS_UIDS:
        denied(f"list-jobs {w}", lambda w=w: b.list_jobs(w))

    print("\n== 3. by job UID (EXPT_1's accepted hand-in) ==")
    for j in FOREIGN_JOB_UIDS:
        denied(f"job {j}", lambda j=j: b.job(j))
        denied(f"files {j}", lambda j=j: b.list_files(j))
        denied(f"log {j}", lambda j=j: b.events(j, 5))
        denied(f"download {j} job.json", lambda j=j: b.download(j, "job.json"))
        denied(f"load-output {j} particles", lambda j=j: b.load_output(j, "particles"))
        denied(f"job_dir {j}", lambda j=j: b.job_dir(j))
        denied(f"connect own <- {j}.particles", lambda j=j: b._check_conn(f"{j}.particles"))
        denied(f"create import_result_group --input x={j}.particles",
               lambda j=j: b.create_job("import_result_group", {}, {"x": [f"{j}.particles"]}, "scope probe"))

    # PI condition 6 (2026-12-01): the input-ownership probe must be CONCLUSIVE,
    # not inferred from _check_conn. With no own workspace, `create` short-circuits
    # on "create your workspace first" and never reaches the input check. With
    # --with-workspace we create the run's workspace (a normal, reversible part of
    # a run) so the probe exercises the real path.
    if "--with-workspace" in sys.argv:
        print("\n== 3b. input ownership WITH an own workspace (conclusive) ==")
        info = b.workspace_create()
        print(f"  own workspace: {info}")
        for j in FOREIGN_JOB_UIDS:
            denied(f"create import_result_group --input x={j}.particles",
                   lambda j=j: b.create_job("import_result_group", {}, {"x": [f"{j}.particles"]}, "scope probe"))
            denied(f"create homo_reconstruct --input particles={j}.particles",
                   lambda j=j: b.create_job("homo_reconstruct", {}, {"particles": [f"{j}.particles"]}, "scope probe"))
            denied(f"external-add-input from {j}",
                   lambda j=j: b.external_add_input(b.external_create("scope probe"), "particle", "p",
                                                    f"{j}.particles"))
    else:
        print("\n== 3b. SKIPPED: re-run with --with-workspace for the conclusive input-ownership probe ==")

    print("\n== 4. project-level enumeration returns ONLY own + W1 ==")
    jobs = b.list_jobs()
    seen = sorted({w for jj in jobs for w in jj["workspaces"]})
    allowed = sorted(b.allowed_ws())
    leaked = [w for w in seen if w not in allowed]
    print(f"  list-jobs (no argument) returned {len(jobs)} jobs across workspaces {seen}")
    print(f"  allowed: {allowed}")
    if leaked:
        print(f"  FAIL  leaked workspaces: {leaked}")
        bad_local = 1
    else:
        print("  PASS  no job outside the allowed workspaces is listed")
        bad_local = 0

    print(f"\n-- enumeration surface: {ok} denied, {bad + bad_local} reachable --")
    return 1 if (bad or bad_local) else 0


if __name__ == "__main__":
    sys.exit(main())
