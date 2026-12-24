#!/usr/bin/env python3
"""EXPT_1_AG Section 7 — compute efficiency and idle GPUs (faithful port of EXPT_1 / EXPT_2 s7_compute.py).

Out: out/s7_compute.json, out/s7_rows.tsv, out/section7.md, work/s7/timeline_<arm>.npz
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from collections import Counter
from pathlib import Path

import numpy as np

E = Path("eval_rep1")
exec(open("eval_rep1/scripts/runs.py").read())
MULTI = {"extract_micrographs_multi", "class_2D_new", "reference_motion_correction"}


def ts(x):
    if x is None:
        return None
    if isinstance(x, dict):
        x = x.get("$date")
    s = str(x).strip()
    if s in ("", "None", "null", "NaT"):
        return None
    s = s.replace("Z", "+00:00").replace(" ", "T", 1)
    try:
        return dt.datetime.fromisoformat(s).timestamp()
    except ValueError:
        return None


def main() -> int:
    st = json.load(open(RESULTS_DIR / "state.json"))["runs"]
    endt = json.load(open(E / "out" / "job_endtimes.json"))
    res = {}
    rows = []

    for arm in ARMS:
        r = st[arm]
        t0, t1 = ts(r["started"]), ts(r["ended"])
        NG = len(r.get("gpu_uuids") or []) or 2
        raw = json.load(open(RESULTS_DIR / arm / "cryosparc_jobs.json"))

        J, n_recovered = {}, 0
        for j in raw:
            parents = sorted({str(ref).split(".")[0]
                              for lst in (j.get("inputs") or {}).values() for ref in (lst or [])})
            end = ts(j.get("completed_at"))
            if end is None:
                end = ts((endt.get(j["uid"]) or {}).get("end_at"))
                if end is not None and ts(j.get("started_at")) is not None:
                    n_recovered += 1
            J[j["uid"]] = {
                "type": j.get("type"), "status": j.get("status"),
                "start": ts(j.get("started_at")), "end": end,
                "gpus": int(j.get("gpus") or 0), "parents": parents,
                "done": ts(j.get("completed_at")),
            }
        ran = {u: v for u, v in J.items() if v["start"] and v["end"] and v["end"] > v["start"]}

        tm = np.arange(t0, t1, 60.0)
        n = len(tm)
        busy = np.zeros(n)
        cpu = np.zeros(n, bool)
        under = np.zeros(n)
        paused = np.zeros(n, bool)
        runnable = np.zeros(n, bool)

        pcat: Counter = Counter()
        for p in (r.get("pauses") or []):
            a, b = ts(p["start"]), ts(p.get("end") or p.get("until"))
            if a and b:
                m = (tm >= a) & (tm < b)
                paused |= m
                pcat[p.get("category", "uncategorised")] += int(m.sum())

        for u, v in ran.items():
            m = (tm >= v["start"]) & (tm < v["end"])
            if v["gpus"] > 0:
                busy[m] += v["gpus"]
                if v["type"] in MULTI and v["gpus"] < NG:
                    under[m] = np.maximum(under[m], NG - v["gpus"])
            else:
                cpu |= m

        for u, v in ran.items():
            if v["gpus"] == 0:
                continue
            dep = [J[p]["done"] for p in v["parents"] if p in J]
            if any(d is None for d in dep):
                continue
            r0 = max(dep) if dep else t0
            runnable |= (tm >= r0) & (tm < v["start"])

        busy_raw = busy.copy()
        busy = np.minimum(busy, NG)
        idle = NG - busy
        anyjob = (busy > 0) | cpu

        cat = {k: np.zeros(n) for k in ("waiting", "latency", "under", "parallel", "unavoid")}
        cat["waiting"][paused] = idle[paused]
        lat = ~paused & ~anyjob
        cat["latency"][lat] = idle[lat]
        rest = ~paused & anyjob
        u_ = np.minimum(under, idle) * rest
        cat["under"] = u_
        left = idle * rest - u_
        cat["parallel"][rest & runnable] = left[rest & runnable]
        cat["unavoid"][rest & ~runnable] = left[rest & ~runnable]

        def h(x):
            return float(np.asarray(x, dtype=float).sum() / 60.0)

        used = float(sum(v["gpus"] * (v["end"] - v["start"]) for v in ran.values()) / 3600)
        used_capped = h(busy)
        wall_h = (t1 - t0) / 3600.0
        pause_h = h(paused.astype(float))
        active_h = wall_h - pause_h
        avoidable = h(cat["latency"]) + h(cat["under"]) + h(cat["parallel"])

        (E / "work" / "s7").mkdir(parents=True, exist_ok=True)
        np.savez(E / "work" / "s7" / f"timeline_{arm}.npz", busy=busy, busy_raw=busy_raw,
                 cpu=cpu, under=under, paused=paused, runnable=runnable, t0=t0, NG=NG)

        res[arm] = {
            "n_gpus_pod": NG,
            "run_wall_h": round(wall_h, 2),
            "account_paused_h": round(pause_h, 2),
            "run_active_h": round(active_h, 2),
            "gpuh_used_cryosparc": round(used, 2),
            "gpuh_available_wall": round(NG * wall_h, 2),
            "gpuh_available_active": round(NG * active_h, 2),
            "utilisation_wall": round(used / (NG * wall_h), 4),
            "utilisation_active": round(used / (NG * active_h), 4) if active_h else None,
            "idle_gpuh": {k: round(h(v), 2) for k, v in cat.items()},
            "avoidable_gpuh": round(avoidable, 2),
            "avoidable_pct_of_used": round(100 * avoidable / used, 1) if used else None,
            "gpuh_used_capped": round(used_capped, 2),
            "gpuh_while_agent_frozen": round(h(busy[paused]), 2),
            "gpuh_while_agent_active": round(h(busy[~paused]), 2),
            "max_concurrent_slots_raw": int(busy_raw.max()),
            "minutes_over_capacity_raw": int((busy_raw > NG).sum()),
            "pause_minutes_by_category": dict(pcat),
            "n_jobs": len(raw),
            "n_jobs_gpu": sum(1 for v in J.values() if v["gpus"] > 0),
            "gpu_sampler_usable": False,
            "end_times_recovered_from_master": n_recovered,
            "wasted_gpuh_failed_killed": round(
                sum(v["gpus"] * (v["end"] - v["start"]) for v in ran.values()
                    if str(v["status"]) in ("failed", "killed") and v["gpus"] > 0) / 3600, 2),
            "handin_job": HANDIN[arm],
        }
        an = arm.split("_")[0]
        METH = "CryoSPARC job windows (scripts/s7_compute.py); 2 GPUs/pod"
        for mk, mv in [
            ("s7_run_wall_h", res[arm]["run_wall_h"]),
            ("s7_run_active_h", res[arm]["run_active_h"]),
            ("s7_gpuh_used_cryosparc", res[arm]["gpuh_used_cryosparc"]),
            ("s7_gpuh_used_capped", res[arm]["gpuh_used_capped"]),
            ("s7_utilisation_wall", res[arm]["utilisation_wall"]),
            ("s7_utilisation_active", res[arm]["utilisation_active"]),
            ("s7_avoidable_gpuh", res[arm]["avoidable_gpuh"]),
            ("s7_wasted_gpuh_failed_killed", res[arm]["wasted_gpuh_failed_killed"]),
        ]:
            rows.append([an, "1", "run", mk, f"{mv:.4f}", METH, "out/s7_compute.json"])
        for ik, iv in res[arm]["idle_gpuh"].items():
            rows.append([an, "1", "run", f"s7_idle_{ik}_gpuh", f"{iv:.4f}", METH, "out/s7_compute.json"])

        print(f"{arm}: wall {wall_h:.1f} h | active {active_h:.1f} h | GPU-h {used:.1f} (capped {used_capped:.1f}) | "
              f"util {100*used/(NG*wall_h):.0f}% | avoidable {avoidable:.1f} | wasted_fk {res[arm]['wasted_gpuh_failed_killed']:.2f}")

    (E / "out").mkdir(parents=True, exist_ok=True)
    (E / "out" / "s7_compute.json").write_text(json.dumps(res, indent=1))
    HEAD = ["arm", "replicate", "map_job", "metric", "value", "method", "source_file"]
    with open(E / "out" / "s7_rows.tsv", "w", newline="") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows([HEAD] + rows)

    md = ["# EXPT_1_AG Section 7 — compute efficiency and idle GPUs (rep1 screen, n = 1)", "",
          "Script `scripts/s7_compute.py` (faithful port of EXPT_1 / EXPT_2) -> `out/s7_compute.json`.", "",
          "**Note:** Unlike EXPT_1 / EXPT_2 (which hit Claude usage-window account freezes), `EXPT_1_AG` ran with "
          "0 account-limit pauses (`account_paused_h = 0.0` across all three arms). Note however that the Kubernetes "
          "OIDC token briefly expired twice mid-run for arm2/arm3 while waiting on operator re-login (counted as "
          "wall/latency time, documented in `DEVIATIONS.md`).", "",
          "## GPU-h", "", "| | arm1 | arm2 | arm3 |", "|---|---|---|---|"]

    def row(lbl, f):
        md.append(f"| {lbl} | " + " | ".join(f(res[a]) for a in ARMS) + " |")

    row("run wall time (h)", lambda v: f"{v['run_wall_h']}")
    row("account-paused (h)", lambda v: f"{v['account_paused_h']}")
    row("active (h)", lambda v: f"{v['run_active_h']}")
    row("GPU-h used (CryoSPARC)", lambda v: f"{v['gpuh_used_cryosparc']}")
    row("GPU-h used (capped at 2 GPUs)", lambda v: f"{v['gpuh_used_capped']}")
    row("GPU-h available (2 GPUs x wall)", lambda v: f"{v['gpuh_available_wall']}")
    row("utilisation, wall / active", lambda v: f"{v['utilisation_wall']:.2f} / {v['utilisation_active']:.2f}")
    row("wasted GPU-h (failed/killed)", lambda v: f"{v['wasted_gpuh_failed_killed']}")
    md += ["", "## Idle GPU-h by kind", "", "| idle GPU-h | arm1 | arm2 | arm3 |", "|---|---|---|---|"]
    for k, lbl in (("waiting", "waiting (account pause)"), ("latency", "agent latency (no job running)"),
                   ("under", "under-allocation"), ("parallel", "parallelism (runnable work not launched)"),
                   ("unavoid", "unavoidable")):
        md.append(f"| {lbl} | " + " | ".join(f"{res[a]['idle_gpuh'][k]}" for a in ARMS) + " |")
    md.append("| **avoidable = latency + under + parallelism** | "
              + " | ".join(f"**{res[a]['avoidable_gpuh']} ({res[a]['avoidable_pct_of_used']} % of used)**"
                           for a in ARMS) + " |")
    (E / "out" / "section7.md").write_text("\n".join(md))
    print("\nWROTE out/s7_compute.json, out/s7_rows.tsv, out/section7.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
