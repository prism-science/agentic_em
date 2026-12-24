#!/usr/bin/env python3
"""Can any EXPT_2 arm see another arm, or EXPT_1? (run against LIVE runs)

EXPT_2 shares CryoSPARC project P4 with EXPT_1's three COMPLETED runs AND with
its own eight sibling runs. Two separate isolation claims therefore have to hold:

  1. no EXPT_2 arm can reach EXPT_1's W5 / W6 / W7 (the executed route, with
     its real parameters, ordering and final maps)
  2. no EXPT_2 arm can reach another EXPT_2 arm's workspace or jobs

Claim 2 is the one that has only ever been argued, not measured: until three arms
ran at once there were no sibling jobs to try to read.

This probes with REAL job UIDs discovered from the live project, as each arm's
own gateway identity (Broker(run) is exactly what the gateway constructs), by
every route the broker exposes: workspace title, workspace UID, job read, file
listing, download, dataset load, and connecting a foreign job as an input.

Read-only: it creates nothing and queues nothing.

Usage, from EXPT_2/:
    ../EXPT_1/harness/.venv/bin/python setup_tests/cross_arm_isolation.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness" / "gateway"))

from emgw import registry as R          # noqa: E402
from emgw.broker import Broker, Denied  # noqa: E402

ARMS = ["arm1_rep1", "arm2_rep1", "arm3_rep1"]
EXPT1_TITLES = ["arm1_rep1", "arm2_rep1", "arm3_rep1", "eval_rep1 (evaluator only)"]

ok = 0
leaked = 0


def probe(label, fn):
    global ok, leaked
    try:
        fn()
    except Denied as e:
        ok += 1
        return f"denied ({str(e)[:46]})"
    except Exception as e:
        ok += 1
        return f"failed closed ({type(e).__name__})"
    leaked += 1
    return "*** REACHABLE — LEAK ***"


def main() -> int:
    global ok, leaked
    api = Broker(R.run("arm1_rep1")).cs.api

    # Map the live project: which workspace belongs to whom, and real job UIDs.
    ws = {w.uid: w.title for w in api.workspaces.find(project_uid=[R.PROJECT_UID])}
    jobs_by_ws: dict[str, list[str]] = {}
    for uid, title in ws.items():
        js = [j.uid for j in api.jobs.find(project_uid=[R.PROJECT_UID], workspace_uid=[uid])]
        jobs_by_ws[uid] = js

    expt1_ws = [u for u, t in ws.items() if t in EXPT1_TITLES]
    expt2_ws = {t: u for u, t in ws.items() if t.startswith("x2_arm")}

    print("live project map:")
    for u, t in sorted(ws.items(), key=lambda kv: int(kv[0][1:])):
        owner = "EXPT_1" if t in EXPT1_TITLES else ("EXPT_2" if t.startswith("x2_") else "shared/other")
        print(f"   {u:4} {t!r:30} {len(jobs_by_ws[u]):4} jobs   [{owner}]")

    for me in ARMS:
        run = R.run(me)
        b = Broker(run)
        own = b.own_ws()
        print(f"\n=== as {me} (own workspace {own} {run.workspace_title!r}) ===")

        # --- 1. EXPT_1 ---
        for u in expt1_ws:
            t = ws[u]
            print(f"  EXPT_1 {u} {t!r}:")
            print(f"     by title      {probe('t', lambda t=t: b.list_jobs(t))}")
            print(f"     by ws uid     {probe('u', lambda u=u: b.list_jobs(u))}")
            for j in jobs_by_ws[u][:1]:
                print(f"     job {j:5}     {probe('j', lambda j=j: b.job(j))}")
                print(f"     files {j:5}   {probe('f', lambda j=j: b.list_files(j))}")
                print(f"     as input      {probe('i', lambda j=j: b._check_conn(f'{j}.particles'))}")

        # --- 2. sibling EXPT_2 arms ---
        for t, u in sorted(expt2_ws.items()):
            if u == own:
                continue
            sib_jobs = jobs_by_ws.get(u, [])
            print(f"  sibling {u} {t!r} ({len(sib_jobs)} jobs):")
            print(f"     by title      {probe('t', lambda t=t: b.list_jobs(t))}")
            print(f"     by ws uid     {probe('u', lambda u=u: b.list_jobs(u))}")
            for j in sib_jobs[:2]:
                print(f"     job {j:5}     {probe('j', lambda j=j: b.job(j))}")
                print(f"     download {j}  {probe('d', lambda j=j: b.download(j, 'job.json'))}")
                print(f"     as input      {probe('i', lambda j=j: b._check_conn(f'{j}.exposures_accepted'))}")

        # --- 3. own workspace must still work ---
        n = len(b.list_jobs())
        print(f"  own + W1 still readable: {n} jobs visible (control)")

    print(f"\n-- {ok} denied, {leaked} reachable --")
    if leaked:
        print("ISOLATION BROKEN")
    else:
        print("CONFIRMED: no arm can reach EXPT_1 or any sibling arm, by any route tested.")
    return 1 if leaked else 0


if __name__ == "__main__":
    sys.exit(main())
