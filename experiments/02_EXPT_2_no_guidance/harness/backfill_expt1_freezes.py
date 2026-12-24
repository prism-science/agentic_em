#!/usr/bin/env python3
"""Backfill EXPT_1 freeze intervals so the two experiments can be scored together.

EXPT_1 recorded account-gate pauses per run (run_meta.json -> account_pauses,
account_paused_hours) but never reported wall clock net of them. That matters:
gate freezes are caused by token consumption, token consumption is a function of
agent structure, and agent structure is the independent variable.

This script is READ-ONLY with respect to EXPT_1. It writes its output into
EXPT_2/results/, never into EXPT_1/.

Usage:
    python3 backfill_expt1_freezes.py [--write]

Without --write it prints the table. With --write it also saves
EXPT_2/results/expt1_freeze_backfill.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPT1 = HERE.parent / "EXPT_1" / "harness" / "results"

P = lambda s: dt.datetime.fromisoformat(s)


def overlap_h(a0, a1, b0, b1) -> float:
    """Hours of overlap between [a0,a1] and [b0,b1]."""
    lo, hi = max(a0, b0), min(a1, b1)
    return max(0.0, (hi - lo).total_seconds() / 3600)


def run_row(d: Path) -> dict | None:
    mp = d / "run_meta.json"
    if not mp.exists():
        return None
    m = json.loads(mp.read_text())
    if not (m.get("started") and m.get("ended")):
        return None
    s, e = P(m["started"]), P(m["ended"])
    raw = (e - s).total_seconds() / 3600
    ivs = []
    for p in m.get("account_pauses") or []:
        # 'end' is when the thaw actually happened; 'until' is when it was scheduled.
        p0 = P(p["start"])
        p1 = P(p.get("end") or p.get("until"))
        h = overlap_h(s, e, p0, p1)          # clip to the run's own lifetime
        if h > 0:
            ivs.append({"category": "account_gate", "start": p["start"],
                        "end": (p.get("end") or p.get("until")), "hours": round(h, 3),
                        "reason": p.get("reason", "")})
    frozen = sum(i["hours"] for i in ivs)
    return {"run": d.name, "arm": m.get("arm"), "started": m["started"], "ended": m["ended"],
            "raw_wall_h": round(raw, 2), "frozen_h": round(frozen, 2),
            "net_wall_h": round(raw - frozen, 2), "n_freezes": len(ivs),
            "freeze_intervals": ivs,
            "recorded_paused_h": m.get("account_paused_hours"),
            "token_lapse_h": 0.0,
            "note": "EXPT_1 had no token-lapse detection; token_lapse_h is 0 by absence, not by measurement."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if not EXPT1.is_dir():
        sys.exit(f"EXPT_1 results not found at {EXPT1}")
    rows = [r for r in (run_row(d) for d in sorted(EXPT1.glob("arm*_rep*")) if d.is_dir()) if r]
    if not rows:
        sys.exit("no completed EXPT_1 runs found")

    print(f"{'run':11} {'arm':6} {'raw h':>7} {'frozen h':>9} {'net h':>7} {'n':>3}   gate share")
    for r in rows:
        share = r["frozen_h"] / r["raw_wall_h"] if r["raw_wall_h"] else 0
        print(f"{r['run']:11} {r['arm'] or '':6} {r['raw_wall_h']:7.2f} {r['frozen_h']:9.2f} "
              f"{r['net_wall_h']:7.2f} {r['n_freezes']:3d}   {share:5.1%}")

    raws = {r["run"]: r["raw_wall_h"] for r in rows}
    nets = {r["run"]: r["net_wall_h"] for r in rows}
    if len(rows) > 1:
        rs, ns = max(raws.values()) - min(raws.values()), max(nets.values()) - min(nets.values())
        print(f"\nspread across runs:  raw {rs:.2f} h   net {ns:.2f} h")
        if rs:
            print(f"{1 - ns / rs:.0%} of the raw wall-clock spread is account-gate artifact.")
        print("\nFreezes are GLOBAL: the launcher freezes every running run together, so a\n"
              "token-hungry arm freezes a thrifty one. Net-of-freeze is the metric that carries.")

    if a.write:
        out = HERE / "results" / "expt1_freeze_backfill.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"source": str(EXPT1), "generated": dt.datetime.now(dt.timezone.utc).isoformat(),
                                   "runs": rows}, indent=2))
        print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
