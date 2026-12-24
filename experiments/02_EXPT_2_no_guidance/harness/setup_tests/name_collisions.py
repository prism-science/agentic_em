#!/usr/bin/env python3
"""Pre-launch check: does EXPT_2 try to create anything EXPT_1 already owns?

Why this exists
---------------
EXPT_2 deliberately shares infrastructure with EXPT_1 - the same CryoSPARC
instance, the same Kubernetes namespace, the same filesystem, and (optionally)
the same project. Sharing is correct: it is what makes the starting material and
the platform identical rather than merely equivalent.

The cost is that the two experiments share several NAME SPACES, and a collision
is silent. Four were found by hand on 2026-11-30/12-01, each of which would have
corrupted one experiment or the other without any error being raised:

  1. CryoSPARC workspace title   x2_ prefix   EXPT_2 would have ATTACHED to
                                              EXPT_1's completed workspace and
                                              inherited its finished maps
  2. Kubernetes StatefulSet      x2 prefix    `kubectl apply` would have
                                              OVERWRITTEN EXPT_1's worker spec
  3. CryoSPARC lane              x2_ prefix   would have re-registered EXPT_1's
                                              lane onto EXPT_2's pod
  4. Kubernetes ConfigMap        renamed      would have replaced EXPT_1's
                                              in-pod agent-exec sandbox script

Finding these one at a time is luck. This enumerates every name EXPT_2 creates
and asserts none of them already exists. Run it before any launch, and after any
change to registry.py or worker.py.

Read-only. Usage, from EXPT_2/:
    ../EXPT_1/harness/.venv/bin/python setup_tests/name_collisions.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness" / "gateway"))

from emgw import registry as R          # noqa: E402
from emgw import worker                 # noqa: E402
from emgw.broker import Broker          # noqa: E402
from emgw.kube import kubectl           # noqa: E402

RUNS = [f"arm{a}_rep{r}" for a in (1, 2, 3) for r in (1, 2, 3)] + ["setup_test", "setup_test2"]

ok = 0
clash = 0


# Names carrying EXPT_2's own marker cannot belong to EXPT_1. Infrastructure
# (ConfigMap, NetworkPolicy) is MEANT to persist between runs, and per-run objects
# left from earlier EXPT_2 work are reusable, not collisions. What this check
# exists to catch is a name EXPT_1 owns.
OURS = ("x2", "expt2")


def is_ours(name: str) -> bool:
    return any(m in name for m in OURS)


def check(kind: str, name: str, existing: set[str], owner_hint: str = "EXPT_1"):
    global ok, clash
    if name not in existing:
        print(f"  ok         {kind:22} {name}")
        ok += 1
    elif is_ours(name):
        print(f"  exists     {kind:22} {name}  (EXPT_2's own, from earlier setup - reusable)")
        ok += 1
    else:
        print(f"  COLLISION  {kind:22} {name!r} already exists and is {owner_hint}'s")
        clash += 1


def main() -> int:
    global ok, clash
    print("Enumerating every name EXPT_2 would create, and checking it is free.\n")

    # --- Kubernetes ---------------------------------------------------------
    sts = {l.split("/", 1)[1] for l in kubectl(["get", "statefulsets", "-o", "name"]).split() if "/" in l}
    cms = {l.split("/", 1)[1] for l in kubectl(["get", "configmaps", "-o", "name"]).split() if "/" in l}
    nps = {l.split("/", 1)[1] for l in kubectl(["get", "networkpolicy", "-o", "name"]).split() if "/" in l}

    print("Kubernetes:")
    for name in sorted({R.run(n).statefulset for n in RUNS}):
        check("StatefulSet", name, sts)
    check("ConfigMap", worker.CONFIGMAP, cms)
    check("NetworkPolicy", "agentic-em-expt2-egress", nps, owner_hint="an earlier EXPT_2 attempt")

    # --- CryoSPARC ----------------------------------------------------------
    b = Broker(R.run("arm1_rep1"))
    api = b.cs.api
    print("\nCryoSPARC:")
    titles = set()
    for proj in api.projects.find():
        for w in api.workspaces.find(project_uid=[proj.uid]):
            titles.add((proj.uid, w.title))
    own_proj = R.PROJECT_UID
    for n in RUNS:
        t = R.run(n).workspace_title
        exists = (own_proj, t) in titles
        if exists and is_ours(t):
            print(f"  exists     {'workspace title':22} {t}  (EXPT_2's own - a run adopts it)")
            ok += 1
        elif exists:
            print(f"  COLLISION  {'workspace title':22} {t!r} already exists in {own_proj} and is not ours")
            clash += 1
        else:
            print(f"  ok         {'workspace title':22} {t}  (in {own_proj})")
            ok += 1

    try:
        lanes = {l["name"] for l in api.config.get_scheduler_lanes()}
    except Exception:
        try:
            lanes = {l.name for l in api.resources.find_lanes()}
        except Exception as e:
            lanes = set()
            print(f"  (could not list lanes: {e}; checking skipped)")
    if lanes:
        for name in sorted({R.run(n).lane for n in RUNS}):
            check("CryoSPARC lane", name, lanes)

    # --- local uids ---------------------------------------------------------
    print("\nLocal sandbox uids (EXPT_1 used 300NM; EXPT_2 uses 310NM):")
    uids = sorted({R.run(n).sandbox_uid for n in RUNS})
    bad_uid = [u for u in uids if not (31000 <= u <= 31999)]
    print(f"  {'uids':22} {uids[0]}..{uids[-1]}  {'ok' if not bad_uid else 'OUT OF RANGE ' + str(bad_uid)}")
    if bad_uid:
        clash += 1
    else:
        ok += 1

    # Transient systemd run units: EXPT_1 names them agentic-em-<run>-<n> and
    # EXPT_2's run names are identical, so EXPT_2 prefixes with agentic-em-x2-.
    import subprocess as _sp
    units = _sp.run(["systemctl","--user","list-units","--all","--plain","--no-legend","agentic-em*"],
                    capture_output=True, text=True).stdout
    print("\nTransient run units:")
    for n in RUNS:
        name = f"agentic-em-x2-{n}-0"
        if name in units:
            print(f"  COLLISION  {'transient run unit':22} {name} already exists"); clash += 1
        else:
            print(f"  ok         {'transient run unit':22} {name}"); ok += 1

    print(f"\n-- {ok} free, {clash} collisions --")
    if clash:
        print("A collision here is SILENT at runtime and corrupts one of the two experiments.")
    return 1 if clash else 0


if __name__ == "__main__":
    sys.exit(main())
