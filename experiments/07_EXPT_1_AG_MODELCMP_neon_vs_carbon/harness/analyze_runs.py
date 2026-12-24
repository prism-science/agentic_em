#!/usr/bin/env python3
"""Post-run efficiency analysis: convergence time, productive vs dead-end GPU hours, tokens per path.

    python3 harness/analyze_runs.py results/arm1_rep1 results/arm2_rep1 results/arm3_rep1
        [--final arm2_rep1=J57] [--labels labels.csv] [--state results/state.json] [--out results/analysis]

Read-only on the collected run folders (results/<run>/ written by the launcher when a run is collected) and on the
launcher state (for the 60 s GPU samples). Writes <out>/<run>.json, <out>/summary.csv, <out>/summary.md.

How it decides things (all reported in the output so they can be checked):
- Final jobs: CryoSPARC job uids named in deliverables/ file names (fallback: in deliverables/README.md). The final map
  job is the one behind the main map (an .mrc that is not a half map or mask); ties -> latest completed. Override with
  --final RUN=JUID[,JUID...] (first = final map job), e.g. when the map came from RELION or the names carry no uid.
- Productive jobs: the deliverable jobs plus all their ancestors through the recorded input links. Everything else in
  the arm's workspace is a dead end (split into completed / failed-or-killed). A dead end can still have been a useful
  diagnostic: --labels CSV with columns run,uid,label (label = diagnostic | productive | dead_end) overrides per job.
  The notebook mention count per job is in the job table to help with that call.
- Convergence time: final map job completed_at - run start, minus account-limit pauses before that moment ("active").
- GPU hours: CryoSPARC jobs = GPUs x (completed - started); jobs with GPUs but no completed time are counted as
  "unmeasured". Standalone tools (RELION/cryoDRGN/cryoFILTER/... via pod run/bg) only exist as 60 s samples, so they
  are reported as a total, not split by path. Idle = allocated GPU-sample slots with nothing running.
- Tokens per path (APPROXIMATE): each model call is assigned to the most recent job created before it by the same
  agent (falling back to the most recent job by any agent); calls before the first job = "setup", after the final map
  job completed = "wrap-up". Exact per-agent totals are reported alongside.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
import tarfile
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
CREATE_OPS = {"create", "external-create"}
GPU_TOOLS = re.compile(r"\b(relion\w*|cryodrgn|cryofilter|topaz|cryolo|crYOLO|isonet|deepemhancer|python3?)\b", re.I)
UID = re.compile(r"(?<![A-Za-z0-9])J\d+(?![0-9])")   # also matches J24_map.mrc (\b fails before "_")
POLL_S = 60
GPUS_PER_POD = 2


def t(s):
    if s in (None, "", "None"):
        return None
    try:
        x = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None
    return x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)


def hours(a, b):
    return (b - a).total_seconds() / 3600 if a and b else None


def jl(p: Path):
    out = []
    if p.exists():
        for line in p.open(errors="replace"):
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def read_tar(d: Path):
    names, texts = [], {}
    p = d / "work_dir_files.tar"
    if p.exists() and p.stat().st_size:
        try:
            with tarfile.open(p) as tf:
                for m in tf.getmembers():
                    names.append(m.name)
                    if m.isfile() and m.name.endswith((".md", ".txt")) and m.size < 5_000_000:
                        texts[m.name] = tf.extractfile(m).read().decode(errors="replace")
        except Exception as e:
            print(f"  warning: could not read {p}: {e}", file=sys.stderr)
    return names, texts


def text_of(texts, suffix):
    return next((v for k, v in texts.items() if k.endswith(suffix)), "")


def pause_hours_before(pauses, start, until):
    tot = 0.0
    for p in pauses or []:
        a, b = t(p.get("start")), t(p.get("end")) or until
        if not a or not until:
            continue
        a, b = max(a, start or a), min(b, until)
        if b > a:
            tot += (b - a).total_seconds() / 3600
    return tot


def pick_final(run, jobs_by_uid, names, texts, override):
    if override:
        uids = [u for u in override if u in jobs_by_uid]
        return uids, (uids[0] if uids else None), f"--final override {','.join(override)}"
    deliv = [n for n in names if n.startswith("deliverables/") or "/deliverables/" in n]
    from_files = {}
    for n in deliv:
        for u in UID.findall(Path(n).name):
            if u in jobs_by_uid:
                from_files.setdefault(u, []).append(Path(n).name)
    basis = "uids in deliverables/ file names"
    if not from_files:
        readme = text_of(texts, "deliverables/README.md")
        for u in UID.findall(readme):
            if u in jobs_by_uid:
                from_files.setdefault(u, []).append("README.md")
        basis = "uids in deliverables/README.md (no uid in file names)"
    if not from_files:
        return [], None, "NONE FOUND - pass --final RUN=JUID"
    def is_main(fn):
        f = fn.lower()
        return f.endswith(".mrc") and not any(k in f for k in ("half", "mask", "_a.mrc", "_b.mrc", "locres", "local_res",
                                                               "resolution", "fsc", "angdist", "difference"))
    def is_refine(u):
        ty = str(jobs_by_uid[u].get("type", "")).lower()
        return "refine" in ty or "reconstruct" in ty or "sharpen" in ty
    main = [u for u, fs in from_files.items() if any(is_main(f) for f in fs)] or list(from_files)
    main = [u for u in main if is_refine(u)] or main      # prefer refinement/reconstruction jobs over derived maps
    main.sort(key=lambda u: t(jobs_by_uid[u].get("completed_at")) or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
    final = main[-1]
    uids = [final] + sorted((u for u in from_files if u != final), key=lambda u: int(u[1:]))
    return uids, final, basis


def ancestors(roots, jobs_by_uid):
    seen, stack = set(), list(roots)
    while stack:
        u = stack.pop()
        if u in seen or u not in jobs_by_uid:
            continue
        seen.add(u)
        for conns in (jobs_by_uid[u].get("inputs") or {}).values():
            for c in conns:
                stack.append(str(c).split(".")[0])
    return seen


def job_gpu_h(j):
    a, b, g = t(j.get("started_at")), t(j.get("completed_at")), j.get("gpus") or 0
    if not g:
        return 0.0, False
    if a and b:
        return (b - a).total_seconds() / 3600 * g, False
    return 0.0, bool(a)          # had GPUs and started, but no completed time -> unmeasured


def stream_calls(stream, brain_dir: Path | None = None):
    """[(ts, agent, usage dict)] one per model call across lead and all subagents (Antigravity CLI)."""
    sys.path.insert(0, str(HERE / "gateway"))
    from emgw.accounting import iter_brain_transcripts, map_subagents_from_transcript
    events = list(stream)
    root_ids = {ev.get("conversation_id") for ev in events if ev.get("event") == "init" and ev.get("conversation_id")}
    agent_of: dict[str, str] = {}
    for ev in events:
        if ev.get("event") == "step_update":
            su = ev.get("step_update") or {}
            if su.get("step_type") == "subagent":
                for sub in (su.get("subagent_info") or {}).get("subagents") or []:
                    if sub.get("conversation_id") and sub.get("type_name"):
                        agent_of[sub["conversation_id"]] = sub["type_name"]
    transcripts = iter_brain_transcripts(brain_dir)
    for cid, tp in transcripts:
        if cid in root_ids or not root_ids:
            agent_of.update(map_subagents_from_transcript(tp))
    out, seen_steps = [], set()
    if transcripts:
        for cid, tp in transcripts:
            who = "lead" if cid in root_ids else agent_of.get(cid, f"subagent:{cid}")
            for line in tp.open(errors="replace"):
                if not line.strip():
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("type") != "PLANNER_RESPONSE":
                    continue
                sidx = d.get("step_index")
                if sidx is not None:
                    key = (cid, int(sidx))
                    if key in seen_steps:
                        continue
                    seen_steps.add(key)
                out.append((t(d.get("created_at")), who, {
                    "input_tokens": int(d.get("input_tokens") or 0),
                    "output_tokens": int(d.get("output_tokens") or 0),
                    "cache_read_input_tokens": int(d.get("cache_read_tokens") or 0),
                    "cache_creation_input_tokens": 0,
                }))
        out.sort(key=lambda x: x[0] or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
        return out
    # Fallback to stream-only lead steps if brain_transcripts/ is absent
    for ev in events:
        if ev.get("event") == "step_update":
            su = ev.get("step_update") or {}
            if su.get("step_type") == "agent_response" and su.get("state") == "DONE":
                u = su.get("usage") or {}
                out.append((None, "lead", {
                    "input_tokens": int(u.get("input_tokens") or 0),
                    "output_tokens": int(u.get("output_tokens") or 0),
                    "cache_read_input_tokens": int(u.get("cache_read_tokens") or 0),
                    "cache_creation_input_tokens": 0,
                }))
    return out


def job_creators(jobs, gw):
    """uid -> agent, by matching each job's created_at to the nearest allowed create call in the gateway log (<=120 s)."""
    creates = [(t(g.get("ts")), g.get("agent") or "lead") for g in gw
               if g.get("tool") == "cs" and (g.get("argv") or [""])[0] in CREATE_OPS and g.get("decision") == "allow"]
    creates = [c for c in creates if c[0]]
    used, out = set(), {}
    for j in sorted(jobs, key=lambda j: t(j.get("created_at")) or dt.datetime.max.replace(tzinfo=dt.timezone.utc)):
        ca = t(j.get("created_at"))
        if not ca:
            continue
        best = min(((abs((c[0] - ca).total_seconds()), i) for i, c in enumerate(creates) if i not in used), default=None)
        if best and best[0] <= 120:
            used.add(best[1]); out[j["uid"]] = creates[best[1]][1]
    return out


def session_totals(stream, calls=None):
    """Cumulative token totals across lead and subagents (agy does not emit inline USD; set 0.0 until pricing applied)."""
    tot_in = sum(u["input_tokens"] for _, _, u in (calls or []))
    tot_out = sum(u["output_tokens"] for _, _, u in (calls or []))
    tot_cr = sum(u["cache_read_input_tokens"] for _, _, u in (calls or []))
    tot_thk = 0
    for ev in stream:
        if ev.get("event") == "step_update":
            su = ev.get("step_update") or {}
            if su.get("step_type") == "agent_response" and su.get("state") == "DONE":
                tot_thk += int((su.get("usage") or {}).get("thinking_tokens") or 0)
    return {
        "api_equiv_cost_usd": 0.0,
        "outputTokens": tot_out,
        "thinkingTokens": tot_thk,
        "inputTokens": tot_in,
        "cacheReadInputTokens": tot_cr,
        "cacheCreationInputTokens": 0,
    }


def analyze(d: Path, state_runs: dict, override, labels: dict):
    run = d.name
    meta = json.loads((d / "run_meta.json").read_text()) if (d / "run_meta.json").exists() else {}
    jobs = json.loads((d / "cryosparc_jobs.json").read_text()) if (d / "cryosparc_jobs.json").exists() else []
    if isinstance(jobs, dict):
        jobs = list(jobs.values()) if all(isinstance(v, dict) for v in jobs.values()) else []
    gw, stream = jl(d / "gateway.jsonl"), jl(d / "stream.jsonl")
    names, texts = read_tar(d)
    notebook = text_of(texts, "notebook.md")
    rs = state_runs.get(run, {})
    warnings = []
    if not meta:
        warnings.append("no run_meta.json (run not collected yet?)")
    start, end = t(meta.get("started") or rs.get("started")), t(meta.get("ended") or rs.get("ended"))
    pauses = meta.get("account_pauses") or rs.get("pauses") or []
    by_uid = {j["uid"]: j for j in jobs}

    finals, final, basis = pick_final(run, by_uid, names, texts, override)
    if not final:
        warnings.append(f"final job: {basis}")
    productive = ancestors(finals, by_uid)

    # per-job table
    rows = []
    agg = defaultdict(float)
    cnt = defaultdict(int)
    unmeasured = 0
    creators = job_creators(jobs, gw)
    for j in sorted(jobs, key=lambda j: int(j["uid"][1:]) if j["uid"][1:].isdigit() else 0):
        u = j["uid"]
        st = str(j.get("status", "")).split(".")[-1].lower()
        if u in productive:
            cls = "productive"
        elif st in ("failed", "killed"):
            cls = "dead_end_failed"
        else:
            cls = "dead_end"
        lab = labels.get((run, u))
        if lab:
            cls = {"productive": "productive", "diagnostic": "diagnostic", "dead_end": "dead_end"}.get(lab, cls)
        gh, unm = job_gpu_h(j)
        unmeasured += unm
        agg[cls] += gh
        cnt[cls] += 1
        rows.append({"uid": u, "type": j.get("type"), "status": st, "class": cls, "labelled": bool(lab),
                     "gpus": j.get("gpus"), "gpu_hours": round(gh, 3), "gpu_hours_unmeasured": unm,
                     "created_by": creators.get(u), "created_at": j.get("created_at"),
                     "completed_at": j.get("completed_at"),
                     "parents": sorted({str(c).split(".")[0] for v in (j.get("inputs") or {}).values() for c in v}),
                     "notebook_mentions": len(re.findall(rf"(?<![A-Za-z0-9]){u}(?![0-9])", notebook))})

    # convergence
    fin_t = t(by_uid[final].get("completed_at")) if final else None
    last_deliv_t = max((t(by_uid[u].get("completed_at")) for u in finals if t(by_uid[u].get("completed_at"))), default=None)
    conv = {"final_map_job": final, "deliverable_jobs": finals, "basis": basis,
            "run_started": str(start) if start else None, "final_map_completed": str(fin_t) if fin_t else None,
            "hours_to_final_map_wall": round(hours(start, fin_t), 3) if fin_t and start else None,
            "hours_to_final_map_active": round(hours(start, fin_t) - pause_hours_before(pauses, start, fin_t), 3)
            if fin_t and start else None,
            "hours_to_last_deliverable_job_active": round(hours(start, last_deliv_t) - pause_hours_before(pauses, start, last_deliv_t), 3)
            if last_deliv_t and start else None,
            "run_hours_wall": round(hours(start, end), 3) if start and end else None,
            "run_hours_active": round(hours(start, end) - pause_hours_before(pauses, start, end), 3) if start and end else None,
            "account_paused_hours_total": round(pause_hours_before(pauses, start, end), 3) if end else None,
            "continuations": meta.get("continuations"), "exit_reason": meta.get("exit_reason")}

    # GPU
    samples = rs.get("gpu_samples") or []
    if start and samples and t(samples[0].get("ts")) and t(samples[0]["ts"]) > start + dt.timedelta(minutes=5):
        warnings.append("GPU samples start after the run start (launcher keeps the last 20000 = ~14 days)")
    s_agent = sum(s.get("agent_gpus", 0) for s in samples) * POLL_S / 3600
    s_cs = sum(s.get("cryosparc_gpus", 0) for s in samples) * POLL_S / 3600
    s_idle = sum(max(0, GPUS_PER_POD - s.get("agent_gpus", 0) - s.get("cryosparc_gpus", 0)) for s in samples) * POLL_S / 3600
    cs_total = sum(agg.values())
    blind = bool(samples) and not any(x.get("agent_gpus") or x.get("cryosparc_gpus") for x in samples)
    if blind:
        warnings.append("GPU sampler never saw a GPU process (nvidia-smi shows no PIDs in the pod): standalone GPU-h unmeasured, "
                        "idle = allocated - CryoSPARC GPU-h is an upper bound")
    gpu = {"cryosparc_total": round(cs_total, 3), "cryosparc_productive": round(agg["productive"], 3),
           "cryosparc_diagnostic": round(agg["diagnostic"], 3),
           "cryosparc_dead_end_completed": round(agg["dead_end"], 3),
           "cryosparc_dead_end_failed_killed": round(agg["dead_end_failed"], 3),
           "cryosparc_dead_end_share": round((agg["dead_end"] + agg["dead_end_failed"]) / cs_total, 3) if cs_total else None,
           "cryosparc_jobs_unmeasured": unmeasured,
           "standalone_sampled": round(meta.get("standalone_gpu_hours_sampled", s_agent) or 0, 3),
           "cryosparc_sampled": round(s_cs, 3), "sampler_blind": blind,
           "idle_sampled": (round(meta["gpu_hours_allocated"] - cs_total, 3) if meta.get("gpu_hours_allocated") else None) if blind else round(s_idle, 3),
           "allocated": round(meta["gpu_hours_allocated"], 3) if meta.get("gpu_hours_allocated") else None,
           "samples": len(samples)}
    standalone_cmds = [{"ts": g.get("ts"), "agent": g.get("agent"), "argv": g.get("argv")[:3]} for g in gw
                       if g.get("tool") == "pod" and (g.get("argv") or [""])[0] in ("bg", "run") and g.get("decision") == "allow"
                       and GPU_TOOLS.search(" ".join(map(str, g.get("argv")[1:]))) and
                       re.search(r"relion|cryodrgn|cryofilter|topaz|cryolo|isonet|--gpu|cuda", " ".join(map(str, g.get("argv")[1:])), re.I)]

    # tokens
    bdir = d / "brain_transcripts"
    calls = stream_calls(stream, brain_dir=bdir if bdir.is_dir() else None)
    per_agent = defaultdict(lambda: defaultdict(int))
    for _, who, u in calls:
        for k in USAGE_KEYS:
            per_agent[who][k] += u[k]
        per_agent[who]["calls"] += 1
    created = sorted(((t(j.get("created_at")), j["uid"]) for j in jobs if t(j.get("created_at"))), key=lambda x: x[0])
    ct = [c[0] for c in created]
    by_agent_created = defaultdict(list)
    for c in created:
        by_agent_created[creators.get(c[1])].append(c)
    cls_of = {r["uid"]: r["class"] for r in rows}
    path = defaultdict(lambda: defaultdict(int))
    untimed = 0
    for ts, who, u in calls:
        if not ts:
            bucket = "untimed"; untimed += 1
        elif fin_t and ts > fin_t:
            bucket = "wrap_up"
        else:
            mine = by_agent_created.get(who) or []
            i = bisect_right([c[0] for c in mine], ts)
            if i:
                bucket = cls_of[mine[i - 1][1]]
            else:
                k = bisect_right(ct, ts)
                bucket = cls_of[created[k - 1][1]] if k else "setup"
        for kk in USAGE_KEYS:
            path[bucket][kk] += u[kk]
        path[bucket]["calls"] += 1
    tot = {k: sum(a[k] for a in per_agent.values()) for k in USAGE_KEYS}
    allk = lambda d_: sum(d_.get(k, 0) for k in USAGE_KEYS)
    grand = allk(tot)
    tokens = {"total": tot, "total_all_kinds": grand, "model_calls": len(calls),
              "per_agent": {k: dict(v) for k, v in per_agent.items()},
              "by_path_approx": {k: dict(v) for k, v in path.items()},
              "dead_end_share_approx": round(sum(allk(path[b]) for b in ("dead_end", "dead_end_failed")) / grand, 3) if grand else None,
              "dead_end_output_share_approx": round(sum(path[b]["output_tokens"] for b in ("dead_end", "dead_end_failed"))
                                                    / tot["output_tokens"], 3) if tot["output_tokens"] else None,
              "session_totals": session_totals(stream, calls=calls),
              "matches_run_meta": (meta.get("tokens") and all(meta["tokens"].get(k) == tot.get(k) for k in USAGE_KEYS)) if meta.get("tokens") else None}

    m_arm = re.search(r"arm\d+", run)
    arm_name = meta.get("arm") or (m_arm.group(0) if m_arm else run.split("_")[0])
    model_name = meta.get("pinned_model") or ("gemini-4-neon-xhigh" if run.startswith(("nx_", "test_nx")) else "gemini-4-carbon-high" if run.startswith(("ch_", "test_ch")) else None)
    res = {"run": run, "arm": arm_name, "model": model_name, "warnings": warnings, "convergence": conv, "gpu_hours": gpu,
           "tokens": tokens, "job_counts": dict(cnt), "jobs": rows, "standalone_gpu_tool_commands": standalone_cmds}
    return res


def fmt(x, nd=2):
    return "–" if x is None else (f"{x:,.{nd}f}" if isinstance(x, float) else f"{x:,}" if isinstance(x, int) else str(x))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--final", action="append", default=[], help="RUN=JUID[,JUID...] (first = final map job)")
    ap.add_argument("--labels", help="CSV with run,uid,label (productive|diagnostic|dead_end)")
    ap.add_argument("--state", default=str(HERE / "results" / "state.json"))
    ap.add_argument("--out", default=str(HERE / "results" / "analysis"))
    ns = ap.parse_args()
    overrides = {}
    for f in ns.final:
        r, _, v = f.partition("=")
        overrides[r] = [x.strip() for x in v.split(",") if x.strip()]
    labels = {}
    if ns.labels:
        for row in csv.DictReader(open(ns.labels)):
            labels[(row["run"].strip(), row["uid"].strip())] = row["label"].strip().lower()
    try:
        state_runs = json.loads(Path(ns.state).read_text()).get("runs", {})
    except Exception:
        state_runs = {}
        print(f"warning: no launcher state at {ns.state}; GPU samples unavailable", file=sys.stderr)
    out = Path(ns.out); out.mkdir(parents=True, exist_ok=True)
    results = []
    for r in ns.runs:
        d = Path(r)
        if not d.is_dir():
            print(f"skip {r}: not a directory", file=sys.stderr); continue
        res = analyze(d, state_runs, overrides.get(d.name), labels)
        (out / f"{d.name}.json").write_text(json.dumps(res, indent=1, default=str))
        results.append(res)
        print(f"{d.name}: final={res['convergence']['final_map_job']} ({res['convergence']['basis']}); "
              f"warnings={len(res['warnings'])}")

    cols = [("run", lambda r: r["run"]),
            ("model", lambda r: r.get("model") or "–"),
            ("arm", lambda r: r.get("arm") or "–"),
            ("final_map_job", lambda r: r["convergence"]["final_map_job"]),
            ("h_to_final_map_active", lambda r: r["convergence"]["hours_to_final_map_active"]),
            ("h_run_active", lambda r: r["convergence"]["run_hours_active"]),
            ("h_account_paused", lambda r: r["convergence"]["account_paused_hours_total"]),
            ("jobs_total", lambda r: len(r["jobs"])),
            ("jobs_productive", lambda r: r["job_counts"].get("productive", 0)),
            ("jobs_diagnostic", lambda r: r["job_counts"].get("diagnostic", 0)),
            ("jobs_dead_end", lambda r: r["job_counts"].get("dead_end", 0)),
            ("jobs_failed_killed", lambda r: r["job_counts"].get("dead_end_failed", 0)),
            ("gpuh_cs_total", lambda r: r["gpu_hours"]["cryosparc_total"]),
            ("gpuh_cs_productive", lambda r: r["gpu_hours"]["cryosparc_productive"]),
            ("gpuh_cs_dead_end", lambda r: round(r["gpu_hours"]["cryosparc_dead_end_completed"] + r["gpu_hours"]["cryosparc_dead_end_failed_killed"], 3)),
            ("cs_dead_end_share", lambda r: r["gpu_hours"]["cryosparc_dead_end_share"]),
            ("gpuh_standalone", lambda r: r["gpu_hours"]["standalone_sampled"]),
            ("gpuh_idle", lambda r: r["gpu_hours"]["idle_sampled"]),
            ("gpuh_allocated", lambda r: r["gpu_hours"]["allocated"]),
            ("tokens_all", lambda r: r["tokens"]["total_all_kinds"]),
            ("tokens_output", lambda r: r["tokens"]["session_totals"]["outputTokens"]),
            ("api_equiv_cost_usd", lambda r: r["tokens"]["session_totals"]["api_equiv_cost_usd"]),
            ("model_calls", lambda r: r["tokens"]["model_calls"]),
            ("tok_dead_end_share~", lambda r: r["tokens"]["dead_end_share_approx"]),
            ("warnings", lambda r: "; ".join(r["warnings"]))]
    with (out / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f); w.writerow([c for c, _ in cols])
        for r in results:
            w.writerow([fn(r) for _, fn in cols])

    md = io.StringIO()
    md.write(f"# Run efficiency analysis ({dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC)\n\n")
    md.write("Generated by `harness/analyze_runs.py`; method in its docstring. `~` = approximate.\n\n")
    md.write("| " + " | ".join(c for c, _ in cols[:-1]) + " |\n|" + "---|" * (len(cols) - 1) + "\n")
    for r in results:
        md.write("| " + " | ".join(fmt(fn(r)) for _, fn in cols[:-1]) + " |\n")
    for r in results:
        c, g, tk = r["convergence"], r["gpu_hours"], r["tokens"]
        md.write(f"\n## {r['run']}\n\n")
        for wmsg in r["warnings"]:
            md.write(f"- **warning:** {wmsg}\n")
        md.write(f"- Final map job **{c['final_map_job']}** (basis: {c['basis']}); deliverable jobs {', '.join(c['deliverable_jobs']) or '–'}\n")
        md.write(f"- Time to final map: {fmt(c['hours_to_final_map_active'])} h active ({fmt(c['hours_to_final_map_wall'])} h wall); "
                 f"whole run {fmt(c['run_hours_active'])} h active; continuations {c['continuations']}; exit: {c['exit_reason']}\n")
        md.write(f"- CryoSPARC GPU-h: {fmt(g['cryosparc_total'])} total = {fmt(g['cryosparc_productive'])} productive + "
                 f"{fmt(g['cryosparc_diagnostic'])} diagnostic + {fmt(g['cryosparc_dead_end_completed'])} dead-end + "
                 f"{fmt(g['cryosparc_dead_end_failed_killed'])} failed/killed"
                 + (f"; {g['cryosparc_jobs_unmeasured']} GPU job(s) without a completed time (not counted)" if g['cryosparc_jobs_unmeasured'] else "") + "\n")
        md.write(f"- Standalone GPU-h (sampled, not split by path): {fmt(g['standalone_sampled'])}; idle {fmt(g['idle_sampled'])}; "
                 f"allocated {fmt(g['allocated'])}\n")
        bp = tk["by_path_approx"]
        md.write(f"- Tokens: {fmt(tk['total_all_kinds'])} all kinds ({fmt(tk['session_totals']['outputTokens'])} output incl. {fmt(tk['session_totals']['thinkingTokens'])} lead thinking, per agy transcripts; API-equivalent ${tk['session_totals']['api_equiv_cost_usd']:,.2f}) in {tk['model_calls']} calls; "
                 "by path ~ " + ", ".join(f"{k} {sum(v.get(x, 0) for x in USAGE_KEYS):,}" for k, v in sorted(bp.items())) + "\n")
        md.write("- Tokens per agent: " + ", ".join(f"{a} {sum(v.get(x, 0) for x in USAGE_KEYS):,} ({v.get('calls', 0)} calls)"
                                                  for a, v in sorted(tk["per_agent"].items(), key=lambda kv: -sum(kv[1].get(x, 0) for x in USAGE_KEYS))) + "\n")
        if r["standalone_gpu_tool_commands"]:
            md.write(f"- Standalone GPU-tool commands ({len(r['standalone_gpu_tool_commands'])}): see {r['run']}.json\n")
        md.write("\n| uid | type | status | class | GPUs | GPU-h | by | parents | notebook mentions |\n|---|---|---|---|---|---|---|---|---|\n")
        for j in r["jobs"]:
            md.write(f"| {j['uid']} | {j['type']} | {j['status']} | {j['class']}{'*' if j['labelled'] else ''} | {fmt(j['gpus'])} | "
                     f"{fmt(j['gpu_hours'], 3)}{' ?' if j['gpu_hours_unmeasured'] else ''} | {j['created_by'] or '–'} | "
                     f"{', '.join(j['parents']) or '–'} | {j['notebook_mentions']} |\n")
    (out / "summary.md").write_text(md.getvalue())
    print(f"wrote {out}/summary.md, summary.csv and one JSON per run")


if __name__ == "__main__":
    main()
