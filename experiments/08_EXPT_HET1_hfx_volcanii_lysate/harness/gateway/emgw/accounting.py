"""Per-run accounting from Antigravity CLI (agy) stream, brain transcripts, monitor transcripts, and CryoSPARC jobs."""
from __future__ import annotations

import datetime as dt
import json
from collections import defaultdict
from pathlib import Path

USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def iter_brain_transcripts(brain_dir: Path | None) -> list[tuple[str, Path]]:
    """Return [(conversation_id, transcript_path)] for either collected brain_transcripts/ or live brain/."""
    if not brain_dir or not brain_dir.is_dir():
        return []
    found: dict[str, Path] = {}
    for p in sorted(brain_dir.glob("*.jsonl")):
        found[p.stem] = p
    for p in sorted(brain_dir.glob("*/.system_generated/logs/transcript_full.jsonl")):
        cid = p.parents[2].name
        found.setdefault(cid, p)
    return sorted(found.items())


def map_subagents_from_transcript(path: Path) -> dict[str, str]:
    """Map child conversation_id -> TypeName from a root conversation's transcript_full.jsonl."""
    out: dict[str, str] = {}
    steps: dict[int, dict] = {}
    if not path.is_file():
        return out
    for line in path.open(errors="replace"):
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("step_index") is not None:
            steps[d["step_index"]] = d

    for idx, d in steps.items():
        if d.get("type") == "PLANNER_RESPONSE" and d.get("tool_calls"):
            for j, tc in enumerate(d["tool_calls"]):
                if tc.get("name") == "invoke_subagent":
                    tname = (tc.get("args") or {}).get("TypeName") or "subagent"
                    res = steps.get(idx + 1 + j, {})
                    content = str(res.get("content", ""))
                    if '"conversationId"' in content:
                        pos = content.find('"conversationId"')
                        chunk = content[pos:pos + 120]
                        for tok in chunk.split('"'):
                            if len(tok) == 36 and tok.count("-") == 4:
                                out[tok] = tname
                                break
    return out


def _auto_brain_dir(stream_path: Path) -> Path | None:
    cand = stream_path.parent / "brain_transcripts"
    if cand.is_dir():
        return cand
    try:
        if stream_path.parent.parent.name == "runs" and stream_path.parent.parent.parent.name == "logs":
            run_name = stream_path.parent.name
            live = stream_path.parents[3] / "sandboxes" / run_name / "home" / ".gemini" / "antigravity-cli" / "brain"
            if live.is_dir():
                return live
    except IndexError:
        pass
    return None


def parse_stream(path: Path, brain_dir: Path | None = None) -> dict:
    per_agent = defaultdict(lambda: defaultdict(int))
    calls, models, sessions, throttles, results = [], set(), [], [], []
    seen_sessions: set[str] = set()
    agent_of_conv: dict[str, str] = {}
    lead_thinking: dict[tuple[str, int], int] = {}
    stream_lead_calls: list[dict] = []

    if not path.exists():
        return {}

    for line in path.open(errors="replace"):
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        ename = ev.get("event")
        if ename == "init":
            cid = ev.get("conversation_id")
            if cid and cid not in seen_sessions:
                seen_sessions.add(cid)
                sessions.append(cid)
            m = (ev.get("init") or {}).get("model")
            if m:
                models.add(m)
        elif ename == "step_update":
            su = ev.get("step_update") or {}
            cid = su.get("conversation_id") or (sessions[-1] if sessions else "")
            stype = su.get("step_type")
            if stype == "subagent":
                for sub in (su.get("subagent_info") or {}).get("subagents") or []:
                    scid = sub.get("conversation_id")
                    tname = sub.get("type_name")
                    if scid and tname:
                        agent_of_conv[scid] = tname
            elif stype == "agent_response" and su.get("state") == "DONE":
                u = su.get("usage") or {}
                sidx = su.get("step_index")
                if cid and sidx is not None:
                    lead_thinking[(cid, sidx)] = int(u.get("thinking_tokens") or 0)
                stream_lead_calls.append({
                    "cid": cid,
                    "step_index": sidx,
                    "input_tokens": int(u.get("input_tokens") or 0),
                    "output_tokens": int(u.get("output_tokens") or 0),
                    "thinking_tokens": int(u.get("thinking_tokens") or 0),
                    "cache_read_input_tokens": int(u.get("cache_read_tokens") or 0),
                    "cache_creation_input_tokens": 0,
                })
            elif stype == "error_message":
                err = str(su.get("error") or su.get("text") or "")
                if any(k in err.lower() for k in ("429", "503", "quota", "rate", "capacity", "exhausted", "limit")):
                    throttles.append({"source": "stream", "step_index": su.get("step_index"), "error": err[:300]})
        elif ename == "result":
            r = ev.get("result") or {}
            cid = r.get("conversation_id")
            if cid and cid not in seen_sessions:
                seen_sessions.add(cid)
                sessions.append(cid)
            results.append({
                "conversation_id": cid,
                "status": r.get("status"),
                "is_error": r.get("status") != "SUCCESS",
                "duration_seconds": r.get("duration_seconds"),
                "num_turns": r.get("num_turns"),
                "usage": r.get("usage"),
            })

    bdir = brain_dir or _auto_brain_dir(path)
    transcripts = iter_brain_transcripts(bdir)
    root_set = set(sessions)

    for cid, tp in transcripts:
        if cid in root_set or not root_set:
            agent_of_conv.update(map_subagents_from_transcript(tp))

    seen_steps: set[tuple[str, int]] = set()
    if transcripts:
        for cid, tp in transcripts:
            who = "lead" if cid in root_set else agent_of_conv.get(cid, f"subagent:{cid}")
            for line in tp.open(errors="replace"):
                if not line.strip():
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                dtype = d.get("type")
                if dtype == "ERROR_MESSAGE":
                    err = str(d.get("error") or d.get("content") or "")
                    if any(k in err.lower() for k in ("429", "503", "quota", "rate", "capacity", "exhausted", "limit")):
                        throttles.append({"agent": who, "cid": cid, "ts": d.get("created_at"), "error": err[:300]})
                    continue
                if dtype != "PLANNER_RESPONSE":
                    continue
                sidx = d.get("step_index")
                if sidx is not None:
                    key = (cid, int(sidx))
                    if key in seen_steps:
                        continue
                    seen_steps.add(key)
                m = d.get("model")
                if m:
                    models.add(m)
                inp = int(d.get("input_tokens") or 0)
                out = int(d.get("output_tokens") or 0)
                crd = int(d.get("cache_read_tokens") or 0)
                thk = lead_thinking.get((cid, sidx), 0) if sidx is not None else 0
                per_agent[who]["input_tokens"] += inp
                per_agent[who]["output_tokens"] += out
                per_agent[who]["cache_read_input_tokens"] += crd
                per_agent[who]["cache_creation_input_tokens"] += 0
                per_agent[who]["thinking_tokens"] += thk
                per_agent[who]["calls"] += 1
                calls.append({
                    "ts": d.get("created_at"), "agent": who, "cid": cid, "model": m,
                    "input_tokens": inp, "output_tokens": out, "thinking_tokens": thk,
                    "cache_read_input_tokens": crd, "cache_creation_input_tokens": 0,
                })
    else:
        seen_lead: set[tuple[str, int]] = set()
        default_model = sorted(models)[0] if models else None
        for rec in stream_lead_calls:
            key = (rec["cid"], rec["step_index"])
            if rec["step_index"] is not None and key in seen_lead:
                continue
            seen_lead.add(key)
            for k in USAGE_KEYS:
                per_agent["lead"][k] += rec[k]
            per_agent["lead"]["thinking_tokens"] += rec["thinking_tokens"]
            per_agent["lead"]["calls"] += 1
            calls.append({"agent": "lead", "model": default_model, **{k: rec[k] for k in USAGE_KEYS},
                          "thinking_tokens": rec["thinking_tokens"]})

    total = {k: sum(a[k] for a in per_agent.values()) for k in USAGE_KEYS}
    total["thinking_tokens"] = sum(a["thinking_tokens"] for a in per_agent.values())
    return {
        "per_agent": {k: dict(v) for k, v in per_agent.items()},
        "total": total,
        "model_calls": len(calls),
        "calls": calls,
        "models_seen": sorted(m for m in models if m),
        "sessions": sessions,
        "throttling": throttles,
        "results": results,
        "subagents_invoked": sorted(set(agent_of_conv.values())),
        "agent_of_conv": agent_of_conv,
    }


def parse_monitor_brain(brain_dir: Path | None) -> dict:
    """Count exact tokens, calls, and models seen across the external monitor's own brain transcripts."""
    totals = {k: 0 for k in USAGE_KEYS}
    totals["thinking_tokens"] = 0
    models: set[str] = set()
    calls = 0
    seen_steps: set[tuple[str, int]] = set()
    for cid, tp in iter_brain_transcripts(brain_dir):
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
            if d.get("model"):
                models.add(d["model"])
            totals["input_tokens"] += int(d.get("input_tokens") or 0)
            totals["output_tokens"] += int(d.get("output_tokens") or 0)
            totals["cache_read_input_tokens"] += int(d.get("cache_read_tokens") or 0)
            calls += 1
    return {"total": totals, "calls": calls, "models_seen": sorted(models)}


def parse_validator_brain(brain_or_homes_dir: Path | None) -> dict:
    """Count exact tokens, calls, and models seen across per-task validator brain transcripts.

    Accepts either collected `results/<run>/validator/brain_transcripts/` (*.jsonl) OR live
    `monitor_state/<run>/val_homes/` (<sub_tag>/.gemini/antigravity-cli/brain/<cid>/.../transcript_full.jsonl).
    """
    totals = {k: 0 for k in USAGE_KEYS}
    totals["thinking_tokens"] = 0
    models: set[str] = set()
    calls = 0
    seen_steps: set[tuple[str, int]] = set()
    if not brain_or_homes_dir or not brain_or_homes_dir.is_dir():
        return {"total": totals, "calls": calls, "models_seen": []}
    found: dict[str, Path] = {}
    for p in sorted(brain_or_homes_dir.glob("*.jsonl")):
        found[p.stem] = p
    for p in sorted(brain_or_homes_dir.glob("*/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript_full.jsonl")):
        cid = p.parents[2].name
        found.setdefault(cid, p)
    for p in sorted(brain_or_homes_dir.glob("*/.system_generated/logs/transcript_full.jsonl")):
        cid = p.parents[2].name
        found.setdefault(cid, p)
    for cid, tp in sorted(found.items()):
        with tp.open(errors="replace") as fh:
            for line in fh:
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
                if d.get("model"):
                    models.add(d["model"])
                totals["input_tokens"] += int(d.get("input_tokens") or 0)
                totals["output_tokens"] += int(d.get("output_tokens") or 0)
                totals["cache_read_input_tokens"] += int(d.get("cache_read_tokens") or 0)
                calls += 1
    return {"total": totals, "calls": calls, "models_seen": sorted(models)}


def _t(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def gpu_hours(job_records: list[dict]) -> dict:
    rows, total = [], 0.0
    for j in job_records:
        a, b, g = _t(j.get("started_at")), _t(j.get("completed_at")), j.get("gpus") or 0
        h = (b - a).total_seconds() / 3600 * g if a and b and g else 0.0
        total += h
        rows.append({"uid": j["uid"], "type": j["type"], "gpus": g, "gpu_hours": round(h, 4), "status": j["status"]})
    types = defaultdict(int)
    for j in job_records:
        types[j["type"]] += 1
    return {"cryosparc_gpu_hours": round(total, 4), "jobs": rows, "job_count": len(job_records), "job_types": dict(types)}
