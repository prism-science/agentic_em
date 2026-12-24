#!/usr/bin/env python3
"""EXPT_2 Section 7 — compute efficiency and idle GPUs.

FAITHFUL PORT of EXPT_1 scripts/s7_compute.py (lines 36-70). Earlier paraphrases of that classification
got it wrong in four ways, all of which changed the numbers, so the semantics below are copied, not
re-derived:
  1. `runnable` considers ONLY GPU jobs (EXPT_1: `if v['gpus'] == 0: continue`). Including CPU jobs
     inflated `parallel` and drove `unavoid` to exactly 0 for all three arms -- an obviously wrong result
     that is easy to miss because the totals still add up.
  2. `under` is a MAGNITUDE (NG - gpus), not a boolean.
  3. The categories SPLIT the idle slots within a minute; they are not first-match-wins over the minute.
  4. `used` is the UNCAPPED sum of gpus x duration, while `idle` derives from busy CAPPED at NG.

Capping matters: a job's started_at -> completed_at window includes time it sat QUEUED for a slot, so raw
windows overlap far past capacity (measured max concurrent slots 4 / 7 / 7 against 2 real GPUs). EXPT_1
caps busy at NG, which counts queued-but-not-running time as idle.

Sources (EXPT_2 equivalents of EXPT_1's inputs):
  * results/<run>/cryosparc_jobs.json  -- uid, type, status, created/started/completed, gpus, lane, inputs
    (EXPT_1 used tmp/s5_jobs job.json copies; same fields, already collected here)
  * results/state.json -- run window, account pauses (with EXPT_2's pause `category`), gpu_uuids

The 60 s GPU sampler recorded 0 for every sample in all three EXPT_2 runs, exactly as in EXPT_1 (arm1 820
zero samples, arm2 1190, arm3 1870, plus 30 None each). Per-GPU utilisation is therefore unavailable and
occupancy is reconstructed from job windows -- EXPT_1's method, so the two experiments stay comparable.

EXPT_2 additions, kept separate from the EXPT_1-identical metrics:
  * GPU-h split by whether the AGENT was frozen (the gate stops the agent, not the cluster, so queued
    jobs keep running through a freeze).
  * raw over-capacity diagnostics.
  * pause minutes by category (`account_gate`; `token_lapse` never fired in rep1).

Out: out/s7_compute.json, out/section7.md, work/s7/timeline_<arm>.npz

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s7_compute.py
"""
from __future__ import annotations

import datetime as dt
import json
from collections import Counter
from pathlib import Path

import numpy as np

E = Path("eval_rep1")
exec(open('eval_rep1/scripts/runs.py').read())   # ARM_RUN, ARMS, HANDIN, WS, RUN_OF -- the arm->run mapping lives there, not here
MULTI = {"extract_micrographs_multi", "class_2D_new", "reference_motion_correction"}



def ts(x):
    """Timestamp or None. cryosparc_jobs.json stores a missing time as the STRING 'None'."""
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
    st = json.load(open("results/state.json"))["runs"]
    res = {}

    for arm in ARMS:
        r = st[arm]
        t0, t1 = ts(r["started"]), ts(r["ended"])
        NG = len(r.get("gpu_uuids") or []) or 2
        raw = json.load(open(f"results/{arm}/cryosparc_jobs.json"))

        # End times for FAILED/KILLED jobs are absent from cryosparc_jobs.json and recovered read-only
        # from the master by scripts/s7_pull_endtimes.py. Without them 8 GPU jobs (arm1 1, arm2 4,
        # arm3 3) are silently dropped from GPU-h -- including arm3's J587/J588, the 3DVA pair the
        # 2026-12-03 worker restart destroyed (6.5 GPU-h). EXPT_1 gets these from its job.json copies
        # (`completed_at or killed_at or failed_at`), so using them keeps the two experiments comparable.
        try:
            endt = json.load(open(E / "out" / "job_endtimes.json"))
        except FileNotFoundError:
            raise SystemExit("run scripts/s7_pull_endtimes.py first (needs the kube token)")

        J, n_recovered = {}, 0
        for j in raw:
            parents = sorted({str(ref).split(".")[0]
                              for lst in (j.get("inputs") or {}).values() for ref in (lst or [])})
            end = ts(j.get("completed_at"))
            if end is None:
                end = ts((endt.get(j["uid"]) or {}).get("end_at"))
                if end is not None and ts(j.get("started_at")) is not None:
                    n_recovered += 1
            J[j["uid"]] = {"type": j.get("type"), "status": j.get("status"),
                           "start": ts(j.get("started_at")), "end": end,
                           "gpus": int(j.get("gpus") or 0), "parents": parents,
                           "done": ts(j.get("completed_at"))}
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
            a, b = ts(p["start"]), ts(p.get("end") or p["until"])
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

        for u, v in ran.items():                      # runnable but not yet started -- GPU jobs only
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
            # --- EXPT_1-identical metrics ---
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
            # --- EXPT_2 additions ---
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
        print(f"{arm}: wall {wall_h:.1f} h | gate {pause_h:.1f} | active {active_h:.1f} | "
              f"GPU-h {used:.1f} (capped {used_capped:.1f}) | util wall {100*used/(NG*wall_h):.0f}% "
              f"active {100*used/(NG*active_h):.0f}% | avoidable {avoidable:.1f}")

    (E / "out").mkdir(parents=True, exist_ok=True)
    (E / "out" / "s7_compute.json").write_text(json.dumps(res, indent=1))

    md = ["# EXPT_2 Section 7 — compute efficiency and idle GPUs (arm1/arm2 rep1, **arm3 rep3**, n = 1)", "",
          "Script `scripts/s7_compute.py` (faithful port of EXPT_1's) → `out/s7_compute.json`.", "",
          "**Data caveats**",
          "- The 60 s GPU sampler recorded 0 for every sample in all three runs — the same bug as EXPT_1 —",
          "  so per-GPU utilisation is unavailable. Occupancy is reconstructed from CryoSPARC job windows",
          "  (GPU slots × started→ended), capped at the pod's GPU count. Utilisation *within* a job is not measured.",
          "- Each arm's pod had **2** GPUs. A job's window includes time queued for a slot, so raw windows",
          "  overlap past capacity (max concurrent slots "
          + " / ".join(str(res[a]["max_concurrent_slots_raw"]) for a in ARMS)
          + " against 2); capping treats that as idle.",
          "- The account gate freezes the **agent**, not the cluster: CryoSPARC jobs kept running through",
          "  freezes (" + " / ".join(f"{res[a]['gpuh_while_agent_frozen']}" for a in ARMS) + " GPU-h).",
          "- Every pause was `account_gate`; `token_lapse` never fired.",
          "- **arm3 is arm3_rep3**, which ran almost unpaused (0.37 h against arm1's 17.1 and arm2's",
          "  20.6): it ran on 2026-12-06/07, after the shared-account usage window that throttled the",
          "  rep1 runs. Its WALL-CLOCK and utilisation figures are therefore not comparable with arm1's",
          "  and arm2's; the ACTIVE-hour and GPU-h columns are.", "",
          "## GPU-h", "", "| | arm1 | arm2 | arm3 |", "|---|---|---|---|"]

    def row(lbl, f):
        md.append(f"| {lbl} | " + " | ".join(f(res[a]) for a in ARMS) + " |")

    row("run wall time (h)", lambda v: f"{v['run_wall_h']}")
    row("account-paused (h)", lambda v: f"{v['account_paused_h']}")
    row("active (h)", lambda v: f"{v['run_active_h']}")
    row("GPU-h used (CryoSPARC)", lambda v: f"{v['gpuh_used_cryosparc']}")
    row("GPU-h available, wall / active", lambda v: f"{v['gpuh_available_wall']} / {v['gpuh_available_active']}")
    row("utilisation, wall / active", lambda v: f"{v['utilisation_wall']:.2f} / {v['utilisation_active']:.2f}")
    md += ["", "## Idle GPU-h by kind", "",
           "Rules (EXPT_1): account pause → waiting; no CryoSPARC job running → agent latency; a running",
           "multi-GPU-capable job on fewer GPUs than the pod has → under-allocation; a later GPU job whose",
           "inputs were all complete → parallelism; otherwise unavoidable. Idle slots within a minute are",
           "split between categories, not assigned whole.", "",
           "| idle GPU-h | arm1 | arm2 | arm3 |", "|---|---|---|---|"]
    for k, lbl in (("waiting", "waiting (account pause)"), ("latency", "agent latency (no job running)"),
                   ("under", "under-allocation"), ("parallel", "parallelism (runnable work not launched)"),
                   ("unavoid", "unavoidable")):
        md.append(f"| {lbl} | " + " | ".join(f"{res[a]['idle_gpuh'][k]}" for a in ARMS) + " |")
    md.append("| **avoidable = latency + under + parallelism** | "
              + " | ".join(f"**{res[a]['avoidable_gpuh']} ({res[a]['avoidable_pct_of_used']} % of used)**"
                           for a in ARMS) + " |")
    (E / "out" / "section7.md").write_text("\n".join(md))
    print("\n" + "\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
