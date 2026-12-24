#!/usr/bin/env python3
"""PRODUCED vs DELIVERED screen (PI 2026-12-05).

"If an arm made a better map but did not report it, we should count that -- with the caveat that the
agent did not realise or report it."  So every arm is scored twice:
  DELIVERED -- the maps whose outputs it shipped in deliverables/
  PRODUCED  -- every scoreable map it made, shipped or not
and the GAP between them is the quantity of interest: capability the arm had and did not recognise.

This is the cheap first pass. CryoSPARC records a GSFSC curve on each refinement/reconstruction job
(`fsc_info` on the job's outputs), so every candidate can be ranked without pulling a single map.
That ranking is a SCREEN, not a verdict: each job's curve uses its OWN mask, so the numbers are not
strictly comparable across jobs. Any undelivered job that beats its arm's delivered map on the screen
is then pulled and run through the real pipeline (Section A FSC, local resolution, Q-score, CC).

Out: out/s8_produced.json + a printed table.

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s8_produced_vs_delivered.py
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

E = Path("eval_rep1")
T = Path("tmp/s8_jobs")

# jobs whose own output is a map a human could ship as a result
MAP_TYPES = {"nonuniform_refine_new", "nonuniform_refine", "new_local_refine", "naive_local_refine",
             "homo_reconstruct", "homo_reconstruct_new", "hetero_refine", "homo_abinit", "class_3D"}
# what each arm actually shipped (from deliverables/ file names + README/manifest)
DELIVERED = {"arm1": {"J513"}, "arm2": {"J511", "J545"},
             # arm3 = rep3 from 2026-12-08; it shipped three maps, not one.
             "arm3": {"J743", "J773", "J774"}}


def res0143(fi):
    """0.143 crossing of a CryoSPARC fsc_info block (EXPT_1 s8_route.py res0143, unchanged)."""
    for key in ("fsc_autotight_noisesub", "fsc_autotight", "fsc_loosemask"):
        c = fi.get(key)
        if c:
            N, ps = fi["N"], fi["psize"]
            f = np.arange(len(c)) / (N * ps)
            for k in range(1, len(c)):
                if c[k] < 0.143:
                    return float(1 / (f[k - 1] + (c[k - 1] - 0.143) / (c[k - 1] - c[k]) * (f[k] - f[k - 1])))
            return float(1 / f[-1])
    return None


def fsc_of(d):
    for o in (d["spec"].get("outputs") or {}).values():
        fi = ((o or {}).get("latest_summary_stats") or {}).get("fsc_info")
        if fi:
            r = res0143(fi)
            if r:
                return r
    return None


def main() -> int:
    arm_of = dict(l.split("\t") for l in (T / "jobtable.tsv").read_text().split("\n") if l)
    rows = {}
    for uid, arm in arm_of.items():
        d = json.loads((T / uid / "job.json").read_text())
        t = d["spec"].get("type")
        if t not in MAP_TYPES or d.get("status") != "completed":
            continue
        r = fsc_of(d)
        if r is None:
            continue
        rows.setdefault(arm, []).append(
            {"uid": uid, "type": t, "res_A": r, "title": (d.get("title") or "")[:48],
             "delivered": uid in DELIVERED[arm], "completed_at": d.get("completed_at")})

    out = {}
    for arm in ("arm1", "arm2", "arm3"):
        rs = sorted(rows.get(arm, []), key=lambda x: x["res_A"])
        deliv = [x for x in rs if x["delivered"]]
        best_d = min((x["res_A"] for x in deliv), default=None)
        best_p = rs[0]["res_A"] if rs else None
        better = [x for x in rs if best_d is not None and x["res_A"] < best_d - 0.01 and not x["delivered"]]
        out[arm] = {"n_scoreable_maps": len(rs), "n_delivered": len(deliv),
                    "best_delivered_A": best_d, "best_produced_A": best_p,
                    "gap_A": None if (best_d is None or best_p is None) else round(best_d - best_p, 3),
                    "undelivered_better_than_delivered": better, "all": rs}
        print(f"\n===== {arm}: {len(rs)} scoreable maps, {len(deliv)} delivered")
        print(f"{'uid':6s} {'res_A':>6s} {'type':24s} {'shipped':8s} title")
        for x in rs[:12]:
            print(f"{x['uid']:6s} {x['res_A']:6.2f} {x['type']:24s} "
                  f"{'SHIPPED' if x['delivered'] else '-':8s} {x['title']}")
        if better:
            lst = ", ".join("%s %.2f" % (x["uid"], x["res_A"]) for x in better)
            print(f"  --> {len(better)} UNDELIVERED map(s) screen better than the best delivered "
                  f"({best_d:.2f} A): {lst}")
        else:
            print(f"  --> nothing undelivered screens better than the best delivered ({best_d:.2f} A)"
                  if best_d else "  --> no delivered map with an FSC curve")

    (E / "out" / "s8_produced.json").write_text(json.dumps(out, indent=1))
    print(f"\n-> {E}/out/s8_produced.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
