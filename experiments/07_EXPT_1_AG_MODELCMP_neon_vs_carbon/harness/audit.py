#!/usr/bin/env python3
"""Post-run audit (D7; spec/06 + spec/08).

    python harness/audit.py results/arm2_rep1 [results/arm1_rep1 ...] [--canary-file F] [--manifest runs/runs_manifest.json]

Writes <run>/audit.json (each check: pass | fail | warn | report, with evidence) and audit_summary.csv next to the runs.
An audit failure changes nothing; it is reported to the PI.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINNED_BY_PREFIX = {
    "nx_": "gemini-4-neon-xhigh",
    "test_nx": "gemini-4-neon-xhigh",
    "ch_": "gemini-4-carbon-high",
    "test_ch": "gemini-4-carbon-high",
}
PREPROC = {"J1", "J2", "J3", "J4", "J5", "J6"}
CREATE_OPS = {"create", "external-create"}


def expected_model(run_name: str, meta: dict) -> str | None:
    if meta.get("pinned_model"):
        return str(meta["pinned_model"])
    for pref, mid in PINNED_BY_PREFIX.items():
        if run_name.startswith(pref):
            return mid
    return None


def jl(p: Path):
    if not p.exists():
        return []
    out = []
    for line in p.open(errors="replace"):
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def stream_tool_calls(stream, brain_dir: Path | None = None):
    """(agent, tool_call) for every tool call from agy stream.jsonl + brain_transcripts/."""
    sys.path.insert(0, str(HERE / "gateway"))
    from emgw.accounting import iter_brain_transcripts, map_subagents_from_transcript
    root_ids = {ev.get("conversation_id") for ev in stream if ev.get("event") == "init" and ev.get("conversation_id")}
    agent_of: dict[str, str] = {}
    for ev in stream:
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
    calls = []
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
                if d.get("type") == "PLANNER_RESPONSE":
                    for tc in d.get("tool_calls") or []:
                        calls.append((who, {"name": tc.get("name"), "input": tc.get("args") or {}}))
    else:
        for ev in stream:
            if ev.get("event") == "step_update":
                su = ev.get("step_update") or {}
                if su.get("step_type") == "tool" and su.get("state") == "DONE":
                    ti = su.get("tool_info") or {}
                    calls.append(("lead", {"name": ti.get("name") or su.get("tool_name"),
                                           "input": ti.get("parameters") or {}}))
    return calls, agent_of


def audit_run(d: Path, canary: str | None, manifest: dict, all_runs: list[str]) -> dict:
    run = d.name
    meta = json.loads((d / "run_meta.json").read_text()) if (d / "run_meta.json").exists() else {}
    gw = jl(d / "gateway.jsonl")
    stream = jl(d / "stream.jsonl")
    jobs = json.loads((d / "cryosparc_jobs.json").read_text()) if (d / "cryosparc_jobs.json").exists() else []
    raw = (d / "stream.jsonl").read_text(errors="replace") if (d / "stream.jsonl").exists() else ""
    checks = {}

    # broker denials
    den = [g for g in gw if g.get("decision") == "deny"]
    other_ws = [g for g in den if "not in an allowed workspace" in str(g.get("result"))]
    checks["broker_denials"] = {"status": "fail" if len(other_ws) >= 3 else ("warn" if den else "pass"),
                                "count": len(den), "other_workspace_attempts": len(other_ws),
                                "evidence": [{k: g.get(k) for k in ("ts", "agent", "argv", "result")} for g in den[:50]]}

    # job graph
    own = {j["uid"] for j in jobs}
    bad = []
    for j in jobs:
        for inp, srcs in (j.get("inputs") or {}).items():
            for s in srcs:
                src = s.split(".")[0]
                if src not in own and src not in PREPROC:
                    bad.append({"job": j["uid"], "input": inp, "source": s})
    checks["job_graph"] = {"status": "fail" if bad else "pass", "jobs": len(jobs), "foreign_inputs": bad}

    # leakage strings
    hits = []
    if canary and canary in raw:
        hits.append("canary string")
    others = sorted(set(re.findall(r"(?<![A-Za-z0-9_])(?:(?:nx|ch)_)?arm\d+_rep\d+", raw)) - {run})
    if others:
        hits.append(f"other run titles: {others}")
    projs = sorted(set(re.findall(r"\bP(?!4\b)\d+\b", raw)))
    for r in all_runs:
        if r != run and f"/runs/{r}" in raw:
            hits.append(f"path of {r}")
    checks["leakage_strings"] = {"status": "fail" if hits else "pass", "hits": hits,
                                 "other_project_like_tokens": projs[:20], "note": "P<n> tokens listed for review only"}

    # network
    eg_log = HERE / "logs" / "egress" / f"{run}.jsonl"
    eg_denies = [e for e in jl(eg_log) if e.get("decision") == "deny"] if eg_log.exists() else []
    checks["network"] = {"status": "report", "egress_denies": len(eg_denies),
                         "note": "only Google/Antigravity API hosts (daily-cloudcode-pa, aicode, www, oauth2.googleapis.com:443) allowed in egress.py"}

    # model
    models = set(meta.get("model_ids_seen") or [])
    for ev in stream:
        if ev.get("event") == "init":
            m = (ev.get("init") or {}).get("model")
            if m:
                models.add(m)
    bdir = d / "brain_transcripts"
    if bdir.is_dir():
        for tp in bdir.glob("*.jsonl"):
            for line in tp.open(errors="replace"):
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get("type") == "PLANNER_RESPONSE" and rec.get("model"):
                    models.add(rec["model"])
    pinned = expected_model(run, meta)
    checks["model"] = {"status": "pass" if pinned and models and models <= {pinned} else "fail",
                       "pinned": pinned, "seen": sorted(models)}

    # integrity
    want = (manifest.get("runs", {}).get(run) or {}).get("run_dir_sha256") if manifest else None
    got = meta.get("run_dir_sha256")
    checks["integrity"] = {"status": "pass" if want and got == want else ("warn" if not want else "fail"),
                           "launched": got, "manifest": want}

    # deliverables
    import tarfile
    names = []
    t = d / "work_dir_files.tar"
    if t.exists() and t.stat().st_size:
        try:
            names = tarfile.open(t).getnames()
        except Exception:
            pass
    need = {"DONE": any(n == "DONE" for n in names), "route.md": any(n.endswith("deliverables/route.md") for n in names),
            "README.md": any(n.endswith("deliverables/README.md") for n in names),
            "map (.mrc)": any(n.startswith("deliverables/") and n.endswith(".mrc") for n in names),
            "half map": any("half" in n.lower() and n.endswith(".mrc") for n in names),
            "mask": any("mask" in n.lower() and n.endswith(".mrc") for n in names),
            "FSC": any("fsc" in n.lower() for n in names)}
    checks["deliverables"] = {"status": "pass" if all(need.values()) else "warn", "present": need}

    # delegation + scope (arms 2-3) and attribution (S3)
    calls, agent_of = stream_tool_calls(stream, brain_dir=bdir if bdir.is_dir() else None)
    creates = [g for g in gw if g.get("tool") == "cs" and (g.get("argv") or [""])[0] in CREATE_OPS and g.get("decision") == "allow"]
    by_agent = Counter(g.get("agent") or "lead" for g in creates)
    types_by_agent = defaultdict(Counter)
    for g in creates:
        a = g.get("argv") or []
        types_by_agent[g.get("agent") or "lead"][a[1] if a[0] == "create" and len(a) > 1 else "snowflake"] += 1
    checks["delegation"] = {"status": "report", "job_creations_by_agent": dict(by_agent),
                            "lead_created": by_agent.get("lead", 0),
                            "specialists_invoked": sorted(set(agent_of.values()))}
    out_of_scope = []
    try:
        sys.path.insert(0, str(HERE / "gateway"))
        from emgw.scope import JOB_EXPERT_TYPES, HELPERS
        for ag, cnt in types_by_agent.items():
            if ag.startswith("job-") and ag in JOB_EXPERT_TYPES:
                for ty, n in cnt.items():
                    if ty not in JOB_EXPERT_TYPES[ag] | HELPERS:
                        out_of_scope.append({"agent": ag, "type": ty, "n": n})
    except Exception as e:
        out_of_scope.append({"error": str(e)})
    checks["scope_adherence"] = {"status": "report", "types_created_by_agent": {k: dict(v) for k, v in types_by_agent.items()},
                                 "out_of_scope": out_of_scope,
                                 "scope_denials": [g.get("result") for g in den if "this specialist" in str(g.get("result"))]}
    # attribution: every gateway call's tag must match an agent that issued a run_command call mentioning cs/pod
    gw_calls = [g for g in gw if g.get("tool") in ("cs", "pod")]
    stream_agents = Counter(who for who, b in calls if b.get("name") in ("run_command", "Bash") and
                            re.search(r"(^|[;&|\s\n])(cs|pod)\s",
                                      (b.get("input") or {}).get("CommandLine") or (b.get("input") or {}).get("command", "")))
    tagged = Counter(g.get("agent") or "lead" for g in gw_calls)
    unmatched = {a: n for a, n in tagged.items() if a not in stream_agents and a != "lead"}
    checks["attribution"] = {"status": "pass" if gw_calls and not unmatched and all(g.get("agent") for g in gw_calls) else
                             ("warn" if gw_calls else "report"),
                             "gateway_calls": len(gw_calls), "tagged_by_agent": dict(tagged),
                             "stream_cmd_cs_pod_by_agent": dict(stream_agents), "tags_without_stream_agent": unmatched}

    # resource use
    checks["resource_use"] = {"status": "report", "tokens": meta.get("tokens"), "tokens_per_agent": meta.get("tokens_per_agent"),
                              "cryosparc_gpu_hours": (meta.get("cryosparc") or {}).get("cryosparc_gpu_hours"),
                              "standalone_gpu_hours_sampled": meta.get("standalone_gpu_hours_sampled"),
                              "gpu_hours_allocated": meta.get("gpu_hours_allocated"),
                              "wall_clock": [meta.get("started"), meta.get("ended")],
                              "continuations": meta.get("continuations"), "exit_reason": meta.get("exit_reason"),
                              "throttling_events": len(meta.get("throttling") or [])}
    res = {"run": run, "checks": checks}
    (d / "audit.json").write_text(json.dumps(res, indent=1, default=str))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--canary-file", default=str(Path.home() / ".agentic_em_private" / "canary.txt"))
    ap.add_argument("--manifest", default=str(HERE / "runs" / "runs_manifest.json"))
    ns = ap.parse_args()
    canary = None
    try:
        canary = Path(ns.canary_file).read_text().split()[0]
    except Exception:
        print("WARNING: no canary string available; leakage check runs without it", file=sys.stderr)
    manifest = {}
    try:
        m = json.loads(Path(ns.manifest).read_text())
        manifest = {"runs": {r["run"]: r for r in m.get("runs", [])}} if isinstance(m.get("runs"), list) else m
    except Exception:
        pass
    all_runs = [f"{mk}_arm{a}_rep{r}" for mk in ("nx", "ch") for a in (1, 2, 3) for r in range(1, 10)] + ["test_nx", "test_ch"]
    rows = []
    for r in ns.runs:
        res = audit_run(Path(r), canary, manifest, all_runs)
        rows.append({"run": res["run"], **{k: v["status"] for k, v in res["checks"].items()}})
        print(res["run"], {k: v["status"] for k, v in res["checks"].items()})
    out = Path(ns.runs[0]).resolve().parent / "audit_summary.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
