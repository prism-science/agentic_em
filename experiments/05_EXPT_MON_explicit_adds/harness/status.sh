#!/bin/bash
# Read-only status of EXPT_MON_wExplicitAdds runs + external monitor + external tools & model progress.
exec python3 -I - "$(cd "$(dirname "$0")" && pwd)" <<'EOF'
import datetime as dt, json, sys
from pathlib import Path

H = Path(sys.argv[1])
ROOT = H.parent
st_f = H / "results" / "state.json"
if not st_f.exists():
    sys.exit("status: no state.json yet (launcher not started)")
st = json.loads(st_f.read_text())
now = dt.datetime.now(dt.timezone.utc)

def ago(s):
    if not s:
        return "-"
    d = now - dt.datetime.fromisoformat(s)
    h = d.total_seconds() / 3600
    return f"{h:.1f} h" if h >= 1 else f"{d.total_seconds()/60:.0f} min"

sys.path.insert(0, str(H / "gateway"))
from emgw import accounting, monitor_service  # noqa: E402
from emgw.monitor_core import ExternalMonitor  # noqa: E402

def tokens(run):
    f = H / "logs" / "runs" / run / "stream.jsonl"
    if not f.exists():
        f = H / "results" / run / "stream.jsonl"
    if not f.exists():
        return "-", "-"
    try:
        acc = accounting.parse_stream(f)
    except Exception:
        return "-", "-"
    tot = acc.get("total") or {}
    t = tot.get("input_tokens", 0) + tot.get("output_tokens", 0)
    c = tot.get("cache_read_input_tokens", 0)
    return f"{t/1e3:.0f}k (+{c/1e6:.1f}M c)", str(len(acc.get("throttling") or []))

def mon_info(run):
    sock = ROOT / "r" / f"m-{run}.sock"
    if sock.is_socket():
        try:
            m = monitor_service.call_monitor(sock, "status", timeout=3.0)
            if not m.get("error"):
                return f"cp={m.get('checkpoints',0)} cmp={m.get('compactions_detected',0)} iv={m.get('interventions_acked',0)}/{m.get('interventions_total',0)} ({m.get('last_verdict') or '-'})"
        except Exception:
            pass
    mf = H / "monitor_state" / run / "state.json"
    if mf.is_file():
        try:
            d = json.loads(mf.read_text())
            ivs = d.get("interventions") or []
            acked = sum(1 for i in ivs if i.get("status") == "acked")
            lv = d["history"][-1]["verdict"] if d.get("history") else "-"
            return f"cp={d.get('checkpoints',0)} cmp={len(d.get('compaction_events') or [])} iv={acked}/{len(ivs)} ({lv})"
        except Exception:
            pass
    return "-"

def ext_tools(run):
    gf = H / "logs" / "gateway" / run / "gateway.jsonl"
    if not gf.is_file():
        return "-"
    recs = []
    for l in gf.open(errors="replace"):
        try:
            recs.append(json.loads(l))
        except Exception:
            pass
    tel = ExternalMonitor.extract_explicit_add_telemetry(recs, [], "")
    used = [k for k, v in tel["external_tool_call_counts"].items() if v > 0]
    return ",".join(used) if used else "none yet"

print(f"state.json updated {ago(st.get('updated'))} ago; plan {st.get('plan')}")
ap = st.get("account_pauses") or []
if ap and not ap[-1].get("end"):
    print(f"*** ACCOUNT PAUSE: frozen since {ap[-1]['start']} until {ap[-1]['until']} ***")
print(f"{'run':11} {'status':10} {'elapsed':8} {'cont':4} {'tokens':19} {'monitor':29} {'ext tools':24} note")
runs = st.get("runs", {})
planned = [r for arm in (st.get("plan") or {}).values() for r in arm] or sorted(runs)
for name in planned + sorted(set(runs) - set(planned)):
    r = runs.get(name, {"status": "pending"})
    status = r.get("status", "?")
    note = r.get("exit_reason") or ""
    tk, _ = tokens(name) if r.get("started") else ("-", "-")
    el = ago(r.get("started")) if status == "running" else (
        r.get("ended") and r.get("started") and
        f"{(dt.datetime.fromisoformat(r['ended'])-dt.datetime.fromisoformat(r['started'])).total_seconds()/3600:.1f} h"
    ) or "-"
    print(f"{name:11} {status:10} {el:8} {r.get('continuations',0):<4} {tk:19} {mon_info(name):29} {ext_tools(name)[:24]:24} {note[:50]}")
for e in st.get("events", [])[-5:]:
    print(f"  {e['ts']} {e['run']}: {e['msg'][:100]}")
EOF
