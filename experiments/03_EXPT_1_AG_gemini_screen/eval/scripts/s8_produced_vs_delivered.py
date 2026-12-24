#!/usr/bin/env python3
"""EXPT_1_AG PRODUCED vs DELIVERED screen (mirrors EXPT_2 scripts/s8_produced_vs_delivered.py)."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np

E = Path("eval_rep1")
T = Path("tmp/s8_jobs")

MAP_TYPES = {"nonuniform_refine_new", "nonuniform_refine", "new_local_refine", "naive_local_refine",
             "homo_reconstruct", "homo_reconstruct_new", "hetero_refine", "homo_abinit", "class_3D"}

# Delivered map jobs per arm (consensus + local + conformational states shipped in deliverables/)
DELIVERED = {
    "arm1": {"J899", "J924", "J954", "J955", "J956", "J957", "J958", "J959", "J960"},
    "arm2": {"J1034", "J1038", "J1052", "J1054", "J1055", "J1056"},
    "arm3": {"J1039", "J1047", "J1104", "J1105", "J1106", "J1107"},
}


def res0143(fi):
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
        rows.setdefault(arm, []).append({
            "uid": uid, "type": t, "res_A": r, "title": (d.get("title") or "")[:52],
            "delivered": uid in DELIVERED[arm], "completed_at": d.get("completed_at"),
        })

    out = {}
    for arm in ("arm1", "arm2", "arm3"):
        rs = sorted(rows.get(arm, []), key=lambda x: x["res_A"])
        deliv = [x for x in rs if x["delivered"]]
        best_d = min((x["res_A"] for x in deliv), default=None)
        best_p = rs[0]["res_A"] if rs else None
        better = [x for x in rs if best_d is not None and x["res_A"] < best_d - 0.01 and not x["delivered"]]
        out[arm] = {
            "n_scoreable_maps": len(rs), "n_delivered": len(deliv),
            "best_delivered_A": best_d, "best_produced_A": best_p,
            "gap_A": None if (best_d is None or best_p is None) else round(best_d - best_p, 3),
            "undelivered_better_than_delivered": better, "all": rs,
        }
        print(f"\n===== {arm}: {len(rs)} scoreable maps, {len(deliv)} delivered")
        print(f"{'uid':6s} {'res_A':>6s} {'type':24s} {'shipped':8s} title")
        for x in rs[:12]:
            print(f"{x['uid']:6s} {x['res_A']:6.2f} {x['type']:24s} "
                  f"{'SHIPPED' if x['delivered'] else '-':8s} {x['title']}")
        if better:
            print("  --> UNDELIVERED BETTER:", [(x["uid"], round(x["res_A"], 2)) for x in better])
        else:
            print(f"  --> nothing undelivered screens better than best delivered ({best_d:.2f} A)")

    (E / "out" / "s8_produced.json").write_text(json.dumps(out, indent=1))
    print(f"\n-> {E}/out/s8_produced.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
