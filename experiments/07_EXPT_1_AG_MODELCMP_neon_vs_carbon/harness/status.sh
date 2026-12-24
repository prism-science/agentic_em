#!/bin/bash
# Read-only status of all EXPT_1_AG_MODELCMP runs: model, arm, state, elapsed, continuations, tokens, last activity.
exec python3 -I - "$(cd "$(dirname "$0")" && pwd)" <<'EOF'
import datetime as dt, json, sys
from pathlib import Path
H = Path(sys.argv[1]); st_f = H / "results" / "state.json"
try:
    st = json.loads(st_f.read_text())
except PermissionError:
    sys.exit("status: permission denied")
except FileNotFoundError:
    sys.exit("status: no state.json yet (launcher not started)")
now = dt.datetime.now(dt.timezone.utc)
def ago(s):
    if not s: return "-"
    d = now - dt.datetime.fromisoformat(s); h = d.total_seconds() / 3600
    return f"{h:.1f} h" if h >= 1 else f"{d.total_seconds()/60:.0f} min"
def tokens(run):
    sys.path.insert(0, str(H / "gateway"))
    from emgw import accounting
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
    thr = len(acc.get("throttling") or [])
    return f"{t/1e3:.0f}k (+{c/1e6:.1f}M cache)", str(thr)
def short_model(name, r):
    m = r.get("model") or ("gemini-4-neon-xhigh" if name.startswith(("nx_", "test_nx")) else "gemini-4-carbon-high" if name.startswith(("ch_", "test_ch")) else "?")
    return m.replace("gemini-4-", "")
print(f"state.json updated {ago(st.get('updated'))} ago; plan {st.get('plan')}")
ap = st.get("account_pauses") or []
if ap and not ap[-1].get("end"):
    print(f"*** ACCOUNT PAUSE: all runs frozen since {ap[-1]['start']} until {ap[-1]['until']} ({ap[-1].get('reason', 'quota exhausted')}) ***")
elif ap:
    print(f"account pauses so far: {len(ap)} (last ended {ap[-1].get('end')})")
print(f"{'run':14} {'model':12} {'status':10} {'elapsed':9} {'cont':4} {'tokens':22} {'thr':4} {'last act':11} note")
runs = st.get("runs", {})
planned = [r for grp in (st.get("plan") or {}).values() for r in grp] or sorted(runs)
for name in planned + sorted(set(runs) - set(planned)):
    r = runs.get(name, {"status": "pending"})
    status, note = r.get("status", "?"), (r.get("exit_reason") or "")
    if status == "preparing" and not r.get("started"):
        note = "worker pod starting (first start installs CryoSPARC worker: ~5-15 min)"
    elif status == "failed" and not r.get("started"):
        status, note = "queued", "pod prep failed earlier; retrying when lane's current run finishes"
    if status == "pending":
        note = "waiting in lane queue"
    if status == "running":
        note = ""
    if r.get("crash_restarts"):
        note = f"[{r['crash_restarts']} crash] " + note
    if r.get("limit_restarts"):
        note = f"[{r['limit_restarts']} quota] " + note
    hc = r.get("handin_checks") or []
    if hc and not hc[-1].get("ok") and status == "running":
        note += "last hand-in rejected: " + "; ".join(hc[-1].get("missing", []))
    tk, thr = tokens(name) if r.get("started") else ("-", "-")
    el = ago(r.get("started")) if status == "running" else (r.get("ended") and r.get("started") and
         f"{(dt.datetime.fromisoformat(r['ended'])-dt.datetime.fromisoformat(r['started'])).total_seconds()/3600:.1f} h") or "-"
    print(f"{name:14} {short_model(name, r):12} {status:10} {el:9} {r.get('continuations',0):<4} {tk:22} {thr:4} {ago(r.get('last_activity')):11} {note[:85]}")
for n in st.get("notes", [])[-2:]:
    print(f"  NOTE {n['ts']}: {n['note'][:160]}")
for e in st.get("events", [])[-6:]:
    print(f"  {e['ts']} {e['run']}: {e['msg'][:100]}")
EOF
