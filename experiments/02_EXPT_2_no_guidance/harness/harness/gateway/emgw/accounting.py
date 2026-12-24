"""Per-run accounting from the Claude Code stream and CryoSPARC job records (spec/04 step 4; spec/07 K3)."""
from __future__ import annotations

import datetime as dt
import json
from collections import defaultdict
from pathlib import Path

USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def parse_stream(path: Path) -> dict:
    """Tokens per agent and per model call, model IDs seen, session IDs, throttling events, subagent calls."""
    per_agent = defaultdict(lambda: defaultdict(int))
    calls, models, sessions, throttles, results, rate_events = [], set(), [], [], [], []
    agent_of_tool_use = {}                 # Agent tool_use id -> subagent name (from the Agent call input)
    seen_msg = set()
    if not path.exists():
        return {}
    for line in path.open(errors="replace"):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            sessions.append(ev.get("session_id")); models.add(ev.get("model"))
        if t == "system" and any(k in str(ev.get("subtype", "")) for k in ("retry", "rate", "limit", "overload")):
            throttles.append({k: ev.get(k) for k in ("subtype", "attempt", "retry_delay_ms", "error_status", "error", "ts")})
        if t == "rate_limit_event":
            info = ev.get("rate_limit_info") or {}
            rate_events.append(info)
            if info.get("status") not in (None, "allowed"):        # allowed = informational, not a throttle
                throttles.append({"type": t, **info})
        if t == "result":
            results.append({k: ev.get(k) for k in ("subtype", "is_error", "duration_ms", "num_turns", "total_cost_usd",
                                                   "usage", "modelUsage", "session_id")})
        if t == "assistant":
            msg = ev.get("message") or {}
            parent = ev.get("parent_tool_use_id")
            who = agent_of_tool_use.get(parent, "lead" if parent is None else f"subagent:{parent}")
            for blk in msg.get("content") or []:
                if blk.get("type") == "tool_use" and blk.get("name") in ("Agent", "Task"):
                    agent_of_tool_use[blk.get("id")] = (blk.get("input") or {}).get("subagent_type") or "subagent"
            mid = msg.get("id")
            if mid and mid in seen_msg:
                continue                      # the same model call can be streamed in several events
            seen_msg.add(mid)
            if msg.get("model"):
                models.add(msg.get("model"))
            u = msg.get("usage") or {}
            for k in USAGE_KEYS:
                per_agent[who][k] += int(u.get(k) or 0)
            per_agent[who]["calls"] += 1
            calls.append({"agent": who, "model": msg.get("model"), **{k: int(u.get(k) or 0) for k in USAGE_KEYS}})
    total = {k: sum(a[k] for a in per_agent.values()) for k in USAGE_KEYS}
    return {"per_agent": {k: dict(v) for k, v in per_agent.items()}, "total": total, "model_calls": len(calls),
            "models_seen": sorted(m for m in models if m), "sessions": sessions, "throttling": throttles,
            "results": results, "subagents_invoked": sorted(set(agent_of_tool_use.values())),
            "rate_limit_status_seen": sorted({str(r.get("status")) for r in rate_events}),
            "rate_limit_types_seen": sorted({str(r.get("rateLimitType")) for r in rate_events})}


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
