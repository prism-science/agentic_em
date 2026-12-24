#!/bin/bash
# Read-only status of all runs: state, elapsed, continuations, GPU h (CryoSPARC, so far), tokens, last activity.
# Run on the workstation (or over ssh). Reads harness/results/state.json and the run streams; changes nothing.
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
    f = H / "logs" / "runs" / run / "stream.jsonl"; tot = {}; seen = set(); thr = 0
    try:
        for line in f.open(errors="replace"):
            try: e = json.loads(line)
            except Exception: continue
            if e.get("type") == "system" and any(k in str(e.get("subtype", "")) for k in ("retry", "rate", "limit")): thr += 1
            if e.get("type") == "rate_limit_event" and (e.get("rate_limit_info") or {}).get("status") not in (None, "allowed"): thr += 1
            if e.get("type") != "assistant": continue
            m = e.get("message") or {}
            if m.get("id") in seen: continue
            seen.add(m.get("id"))
            for k, v in (m.get("usage") or {}).items():
                if isinstance(v, int): tot[k] = tot.get(k, 0) + v
    except (FileNotFoundError, PermissionError):
        return "-", "-"
    t = tot.get("input_tokens", 0) + tot.get("output_tokens", 0)
    c = tot.get("cache_read_input_tokens", 0) + tot.get("cache_creation_input_tokens", 0)
    return f"{t/1e3:.0f}k (+{c/1e6:.1f}M cache)", str(thr)
print(f"state.json updated {ago(st.get('updated'))} ago; plan {st.get('plan')}")
ap = st.get("account_pauses") or []
if ap and not ap[-1].get("end"):
    print(f"*** ACCOUNT PAUSE: all runs frozen since {ap[-1]['start']} until {ap[-1]['until']} (usage window exhausted; no overage) ***")
elif ap:
    print(f"account pauses so far: {len(ap)} (last ended {ap[-1].get('end')})")
print(f"{'run':12} {'status':10} {'elapsed':9} {'cont':4} {'tokens':22} {'throttle':8} {'last activity':14} note")
runs = st.get("runs", {})
planned = [r for arm in (st.get("plan") or {}).values() for r in arm] or sorted(runs)
for name in planned + sorted(set(runs) - set(planned)):
    r = runs.get(name, {"status": "pending"})
    status, note = r.get("status", "?"), (r.get("exit_reason") or "")
    if status == "preparing" and not r.get("started"):
        note = "worker pod starting (first start installs the CryoSPARC worker: ~5-15 min)"
    elif status == "failed" and not r.get("started"):
        status, note = "queued", "pod preparation failed earlier; the launcher retries it when the arm's current replicate is done"
    if status == "pending":
        note = "waiting for the arm's previous replicate"
    if status == "running":
        note = ""
    if r.get("crash_restarts"):
        note = f"[{r['crash_restarts']} crash restart(s)] " + note
    if r.get("limit_restarts"):
        note = f"[{r['limit_restarts']} usage-limit restart(s)] " + note
    hc = r.get("handin_checks") or []
    if hc and not hc[-1].get("ok") and status == "running":
        note += "last hand-in check failed: " + "; ".join(hc[-1].get("missing", []))
    tk, thr = tokens(name) if r.get("started") else ("-", "-")
    el = ago(r.get("started")) if status == "running" else (r.get("ended") and r.get("started") and
         f"{(dt.datetime.fromisoformat(r['ended'])-dt.datetime.fromisoformat(r['started'])).total_seconds()/3600:.1f} h") or "-"
    print(f"{name:12} {status:10} {el:9} {r.get('continuations',0):<4} {tk:22} {thr:8} {ago(r.get('last_activity')):14} {note[:90]}")
for n in st.get("notes", [])[-2:]:
    print(f"  NOTE {n['ts']}: {n['note'][:160]}")
for e in st.get("events", [])[-5:]:
    print(f"  {e['ts']} {e['run']}: {e['msg'][:100]}")
EOF
