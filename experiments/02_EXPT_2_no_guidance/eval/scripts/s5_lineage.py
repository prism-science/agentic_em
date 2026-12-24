#!/usr/bin/env python3
"""EXPT_2 Section 5 funnel: trace the particle lineage of each arm's final consensus job.

Port of EXPT_1 scripts/s5_lineage.py. Method identical -- the tree is read out of the CryoSPARC
job.json files and nothing is computed from the particle data itself.

The one adaptation: EXPT_1 worked from a pre-made read-only copy of the job.json files
(harness/tmp/s5_jobs, made by a separate step). Here the walker fetches each job.json on demand with a
single read-only `kubectl exec ... cat` and caches it in work/s5_jobs/<uid>.json, so the lineage and its
cache are produced by one script. Nothing on PRISM is written.

Out: work/s5_jobs/<uid>.json (cache) and the printed tree (-> work/s5_lineage_<arm>.txt).

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s5_lineage.py J513 J511 J553
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "harness/gateway")
from emgw import registry as R          # noqa: E402

E = Path("eval_rep1")
CACHE = E / "work" / "s5_jobs"
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
ENV = {**os.environ, "KUBECONFIG": KC}
PD = R.PROJECT_DIR

J: dict[str, dict] = {}


def job(u: str) -> dict:
    """job.json of one job, from the local cache or (once) read-only from the master."""
    if u in J:
        return J[u]
    p = CACHE / f"{u}.json"
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--",
                            "sh", "-c", f"cat {PD}/{u}/job.json"],
                           stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=300)
        if r.returncode != 0:
            raise SystemExit(f"{u}: cat job.json failed rc={r.returncode}: {r.stderr.decode()[:300]}")
        p.write_bytes(r.stdout)
    J[u] = json.load(open(p))
    return J[u]


def pin(d: dict):
    """particle input connections: (slot name, source job uid, source group name)"""
    out = []
    for g in d.get("input_slot_groups", []):
        if g.get("type") != "particle":
            continue
        for c in g.get("connections", []):
            out.append((g["name"], c["job_uid"], c["group_name"]))
    return out


def cnt(d: dict, grp: str):
    for o in d.get("output_result_groups", []):
        if o["name"] == grp:
            return o.get("num_items")
    return None


seen: set[str] = set()


def walk(u: str, grp: str, depth: int, w) -> None:
    d = job(u)
    line = ("  " * depth +
            f"{u} {d['job_type']} [{grp}={cnt(d, grp)}] {(d.get('title') or '')[:60]}")
    print(line, flush=True)
    w.write(line + "\n")
    if u in seen:
        print("  " * depth + "  (see above)")
        w.write("  " * depth + "  (see above)\n")
        return
    seen.add(u)
    for _slot, pu, pg in pin(d):
        walk(pu, pg, depth + 1, w)


if __name__ == "__main__":
    for u in sys.argv[1:]:
        seen.clear()
        with open(E / "work" / f"s5_lineage_{u}.txt", "w") as w:
            print("=====", u)
            w.write(f"===== {u}\n")
            walk(u, "particles", 0, w)
