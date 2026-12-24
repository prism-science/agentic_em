"""Launcher + monitor (D6, D9): a program, not an agent. Runs as em-gateway under a systemd user service.

- Starts the arms in parallel; replicates within an arm one after another, each in a fresh container.
- Sends a run only KICKOFF.txt or CONTINUE.txt (same rule for every arm).
- Keeps state in STATE/state.json; after a restart it re-attaches to running units and pods.
- Records accounting; collects results; deletes the arm's pod after its last replicate.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import shutil
import subprocess
import threading
import time
import traceback
from pathlib import Path

import yaml

from . import accounting, handin, podops, worker
from . import registry as R
from .broker import Broker
from .kube import kubectl

STATE_DIR = Path(os.environ.get("EMGW_STATE", str(R.RESULTS)))
RUNS_SRC = Path(os.environ.get("EMGW_RUNS_SRC", str(R.EXPT_ROOT / "runs")))
LOGS = R.LOGS
SANDBOX_RUN = R.HARNESS / "local" / "sandbox-run"
SLICE_PROPS = ["-p", "CPUQuota=400%", "-p", "MemoryMax=16G", "-p", "TasksMax=4096"]   # identical for every run
# EXPT_2 keeps config/ and runs/ at the experiment root, not inside harness/ as
# EXPT_1 did. Resolve both rather than assuming the EXPT_1 layout.
EXP = yaml.safe_load(R.config_path("experiment.yaml").read_text())
MAX_CONT = int(EXP["limits"]["max_continuations"])
MAX_CRASH = int(EXP["limits"].get("max_crash_restarts", 5))   # harness-side restarts after a process died mid-turn
CRASH_WAIT = 300
MAX_LIMIT = int(EXP["limits"].get("max_limit_restarts", 500))   # 2026-11-24: sessions ended by the account usage limit
PAUSE_AT = float(EXP["limits"].get("account_pause_at_utilization", 1.0))   # 2026-11-24: early freeze threshold
MAX_REAPED = int(EXP["limits"].get("max_swept_restarts", 30))     # sessions ended by Claude Code sweeping background tasks
REAPED_WAIT = 60
POLL = 60
_lock = threading.Lock()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


# ── state ────────────────────────────────────────────────────────────────────
def load_state() -> dict:
    f = STATE_DIR / "state.json"
    return json.loads(f.read_text()) if f.exists() else {"runs": {}, "created": now()}


def save_state(st: dict):
    with _lock:
        st["updated"] = now()
        tmp = STATE_DIR / "state.json.tmp"
        tmp.write_text(json.dumps(st, indent=1, default=str))
        tmp.replace(STATE_DIR / "state.json")


def event(st: dict, run: str, msg: str, **kw):
    rec = {"ts": now(), "run": run, "msg": msg, **kw}
    with _lock:
        st.setdefault("events", []).append(rec)
        (LOGS / "launcher.jsonl").open("a").write(json.dumps(rec, default=str) + "\n")
    print(f"[{rec['ts']}] {run}: {msg} {kw if kw else ''}", flush=True)


# ── helpers ──────────────────────────────────────────────────────────────────
def unit_active(unit: str) -> bool:
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", unit]).returncode == 0


def start_unit(run: R.Run, unit: str, settings: str, *mode: str, out_name: str = "stream.jsonl"):
    """One transient systemd *user* unit per Claude Code process (survives launcher restarts and logouts)."""
    d = LOGS / "runs" / run.name
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["systemctl", "--user", "reset-failed", unit], capture_output=True)
    p = subprocess.run(["systemd-run", "--user", "--quiet", f"--unit={unit}", *SLICE_PROPS,
                        "-p", f"StandardOutput=append:{d / out_name}", "-p", f"StandardError=append:{d / 'stderr.log'}",
                        str(SANDBOX_RUN), run.name, settings, *mode], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"systemd-run {unit}: {p.stderr.strip()}")


def stop_run_units(run: R.Run):
    out = subprocess.run(["systemctl", "--user", "list-units", "--plain", "--no-legend", f"agentic-em-x2-{run.name}-*"],
                         capture_output=True, text=True).stdout
    for line in out.splitlines():
        subprocess.run(["systemctl", "--user", "stop", line.split()[0]])


def dir_hash(d: Path, only=None) -> str:
    files = sorted(d / x for x in only) if only is not None else sorted(f for f in d.rglob("*") if f.is_file())
    hashes = {str(f.relative_to(d)): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in files if f.is_file() and f.name != "run.json"}
    return hashlib.sha256("".join(f"{k}:{v}\n" for k, v in hashes.items()).encode()).hexdigest()


def stage_run_dir(run: R.Run) -> str:
    """sandboxes/<run>/{run,home,etc}: run = the rendered run dir (its launcher files are bound read-only inside
    the sandbox); home = private HOME with a fresh Claude config; etc = synthetic passwd/group/hosts."""
    src, sb = RUNS_SRC / run.name, run.sandbox_dir
    if not (src / "run.json").exists():
        raise RuntimeError(f"no rendered run dir {src} (run render_runs.py)")
    if json.loads((src / "run.json").read_text()).get("dry_run"):
        raise RuntimeError(f"{src} is a dry-run render; refusing to launch")
    for sub in ("run", "home", "etc"):
        (sb / sub).mkdir(parents=True, exist_ok=True)
    os.chmod(sb, 0o700)
    if not (sb / "run" / "run.json").exists():          # first start only; a continuation keeps the run's files
        shutil.copytree(src, sb / "run", dirs_exist_ok=True)
        for var, fn in (("EMGW_TEST_KICKOFF", "KICKOFF.txt"), ("EMGW_TEST_CONTINUE", "CONTINUE.txt")):
            tk = os.environ.get(var)
            if tk and run.name.startswith("setup_test"):     # acceptance tests only; never for armN_repM runs
                tp = Path(tk) / f"{run.name}_{fn}" if Path(tk).is_dir() else Path(tk)   # dir: per-run files
                if tp.exists():
                    (sb / "run" / fn).write_text(tp.read_text())
    (sb / "etc" / "passwd").write_text(f"agent:x:{os.getuid()}:{os.getgid()}:agent:/home/agent:/bin/bash\n")
    (sb / "etc" / "group").write_text(f"agent:x:{os.getgid()}:\n")
    (sb / "etc" / "hosts").write_text("127.0.0.1 localhost\n")
    # Integrity: the launched copy must equal the rendered dir (a setup_test* KICKOFF override is the only allowed difference).
    rel = [p.relative_to(src) for p in src.rglob("*") if p.is_file()]
    test_over = {fn for var, fn in (("EMGW_TEST_KICKOFF", "KICKOFF.txt"), ("EMGW_TEST_CONTINUE", "CONTINUE.txt"))
                 if os.environ.get(var) and (not Path(os.environ[var]).is_dir() or (Path(os.environ[var]) / f"{run.name}_{fn}").exists())}
    cmp = [r for r in rel if not (run.name.startswith("setup_test") and r.name in test_over and len(r.parts) == 1)]
    if dir_hash(sb / "run", only=cmp) != dir_hash(src, only=cmp):
        raise RuntimeError(f"staged run dir {sb / 'run'} differs from the rendered {src}")
    return dir_hash(src)


def work_has(run: R.Run, rel: str) -> bool:
    p = podops.start(run, "fg", [], f"test -e {podops.q(run.work_dir + '/' + rel)}")
    p.communicate(timeout=120)
    return p.returncode == 0


def remove_done(run: R.Run):
    p = podops.start(run, "fg", [], f"rm -f {podops.q(run.work_dir + '/DONE')}")
    p.communicate(timeout=120)
    if work_has(run, "DONE"):
        raise RuntimeError("could not remove DONE after a failed hand-in check")


def write_extra(run: R.Run, line: str | None):
    """The one generated line appended to CONTINUE.txt after a failed hand-in check. Lives outside the run dir."""
    f = run.sandbox_dir / "continue_extra.txt"
    if line:
        f.write_text(line + "\n")
    elif f.exists():
        f.unlink()


def last_segment(stream: Path) -> dict:
    """Did the most recent Claude process (since the last harness start line) end with a result event?"""
    has_result, is_error, reaped, limited, limit_reset = False, None, [], False, None
    try:
        for line in stream.open(errors="replace"):
            c = line.replace(" ", "")
            if '"type":"harness"' in c and '"event":"start"' in c:
                has_result, is_error, reaped, limited, limit_reset = False, None, [], False, None
            elif '"type":"result"' in c:
                try:
                    ev = json.loads(line)
                    has_result, is_error, reaped = True, ev.get("is_error"), []
                    if ev.get("is_error") and ev.get("api_error_status") == 429:
                        limited = True             # 2026-11-24: the session ended on the account usage limit
                except Exception:
                    pass
            elif '"type":"rate_limit_event"' in c and '"status":"rejected"' in c:
                try:
                    r = _limit_hit(json.loads(line))
                    limited, limit_reset = True, max(limit_reset or 0, r or 0) or None
                except Exception:
                    pass
            elif '"error":"rate_limit"' in c and '"type":"assistant"' in c:
                limited = True
            elif '"type":"assistant"' in c and '"model":"claude-' in c:
                limited, limit_reset = False, None   # a real model reply after a refusal: the session recovered
            elif has_result and ('"status":"killed"' in c or '"status":"stopped"' in c) and '"task_' in c:
                # Claude Code swept still-running background tasks after the lead's last turn (e.g. a shell a finished
                # subagent left running): the session ended on Claude Code's side, not because the agent stopped.
                try:
                    reaped.append(json.loads(line).get("task_id"))
                except Exception:
                    pass
    except FileNotFoundError:
        pass
    err = stream.parent / "stderr.log"
    tail = err.read_text(errors="replace")[-400:] if err.exists() else ""
    return {"has_result": has_result, "is_error": is_error, "reaped": sorted(set(filter(None, reaped))), "stderr_tail": tail,
            "limited": limited, "limit_reset": limit_reset}


def sample_gpus(run: R.Run) -> dict:
    """Which GPU processes belong to the agent (sandbox uid) vs CryoSPARC (1500)."""
    try:
        out = kubectl(["exec", run.pod, "-c", "worker", "--", "env", "-i", "PATH=/usr/bin:/bin", "bash", "-c",
                       "nvidia-smi --query-compute-apps=pid,gpu_uuid,used_memory --format=csv,noheader 2>/dev/null | "
                       "while IFS=', ' read -r pid uuid mem _; do echo \"$pid $uuid $(stat -c %u /proc/$pid 2>/dev/null)\"; done"],
                      timeout=60)
    except Exception as e:
        return {"error": str(e)[:200]}
    agent, cs = set(), set()
    for line in out.splitlines():
        f = line.split()
        if len(f) >= 3:
            (agent if f[2] == str(run.sandbox_uid) else cs).add(f[1])
    return {"ts": now(), "agent_gpus": len(agent), "cryosparc_gpus": len(cs)}


# ── shared-account usage pause (PI 2026-11-03: pause, don't run on paid overage) ──
PAUSE_POLL = 10
_pause = threading.Event()          # set while all runs are frozen
_offsets: dict[str, int] = {}


def _limit_hit(ev: dict):
    """Return the reset epoch if this stream event says the five-hour (or other) window is exhausted / on overage,
    or (2026-11-24, PI) that a window is at least PAUSE_AT used, so all runs freeze before requests get refused."""
    if ev.get("type") != "rate_limit_event":
        return None
    i = ev.get("rate_limit_info") or {}
    w = (i.get("unifiedWindows") or {})
    if i.get("status") == "rejected" or i.get("isUsingOverage") or i.get("overageInUse"):
        resets = [x.get("resetsAt") for x in w.values() if isinstance(x, dict) and x.get("status") == "rejected"]
        return max([r for r in resets if r] or [i.get("resetsAt") or 0]) or None
    near = [x.get("resetsAt") for x in w.values()
            if isinstance(x, dict) and isinstance(x.get("utilization"), (int, float)) and x["utilization"] >= PAUSE_AT]
    return max([r for r in near if r] or [0]) or None


# ── spend cap (PI 2026-12-05: $300 of overage credits per experiment) ────────────────────────────
# Claude Code reports a CUMULATIVE `total_cost_usd` on each `result` event, per SESSION. A run can have
# several sessions (arm2_rep1 had 3, from 2 usage-limit restarts), so the experiment total is the sum of
# the LAST value seen for each (run, session_id) -- summing per run would undercount, summing every event
# would multiply-count.
BUDGET_USD = float(EXP["limits"].get("experiment_budget_usd", 300.0))
_cost: dict[tuple[str, str], float] = {}
_budget_tripped = False


def _note_cost(run_name: str, ev: dict) -> None:
    if ev.get("type") != "result":
        return
    c = ev.get("total_cost_usd")
    s = ev.get("session_id")
    if isinstance(c, (int, float)) and s:
        k = (run_name, str(s))
        if c > _cost.get(k, 0.0):
            _cost[k] = float(c)


def spend_so_far() -> float:
    return sum(_cost.values())


def _check_budget(st) -> bool:
    """Freeze everything if the experiment has spent its cap. Returns True if it tripped.

    Unlike the account gate this does NOT auto-thaw: an exhausted budget does not resolve itself. The
    runs are frozen (not killed) so the PI can raise the cap and thaw, or stop and collect."""
    global _budget_tripped
    if _budget_tripped or BUDGET_USD <= 0:
        return False
    total = spend_so_far()
    if total < BUDGET_USD:
        return False
    _budget_tripped = True
    units = _running_units(st)
    for _n, u in units:
        subprocess.run(["systemctl", "--user", "freeze", u], capture_output=True)
    _pause.set()
    rec = {"start": now(), "runs": [n for n, _ in units], "category": "budget_cap",
           "spend_usd": round(total, 2), "budget_usd": BUDGET_USD,
           "per_session": {f"{r}:{s}": round(v, 2) for (r, s), v in sorted(_cost.items())},
           "reason": f"experiment spend ${total:,.2f} reached the ${BUDGET_USD:,.0f} cap; "
                     f"runs FROZEN and will not thaw on their own"}
    st.setdefault("account_pauses", []).append(rec)
    for n, _ in units:
        st["runs"][n].setdefault("pauses", []).append(rec)
    event(st, "account", "BUDGET CAP REACHED - all runs frozen", **rec)
    try:
        (R.RESULTS / "budget_cap.json").write_text(json.dumps(rec, indent=1))
    except Exception:
        pass
    save_state(st)
    return True


def _pause_reason(ev: dict) -> str:
    i = ev.get("rate_limit_info") or {}
    if i.get("status") == "rejected":
        return "shared account usage window exhausted (no overage)"
    if i.get("isUsingOverage") or i.get("overageInUse"):
        return "shared account on overage (not allowed)"
    used = {k: x.get("utilization") for k, x in (i.get("unifiedWindows") or {}).items() if isinstance(x, dict)}
    return f"shared account usage window >= {PAUSE_AT:.0%} used (early pause): {used}"


def _running_units(st) -> list[tuple[str, str]]:
    return [(n, r["unit"]) for n, r in st["runs"].items() if r.get("status") == "running" and r.get("unit")]


def account_watcher(st):
    """Freeze ALL running runs together when the shared account hits its window; thaw at reset (+60 s)."""
    while True:
        until, reason = None, None
        for name, _unit in _running_units(st):
            f = LOGS / "runs" / name / "stream.jsonl"
            try:
                size = f.stat().st_size
            except FileNotFoundError:
                continue
            off = _offsets.setdefault(name, size)          # start at the end after a (re)start
            if size < off:
                off = 0
            if size > off:
                with f.open("rb") as fh:
                    fh.seek(off)
                    for line in fh.read(size - off).splitlines():
                        try:
                            ev = json.loads(line)
                            _note_cost(name, ev)          # spend cap: track cumulative cost per session
                            r = _limit_hit(ev)
                        except Exception:
                            r = None
                        if r:
                            if r >= (until or 0):
                                reason = _pause_reason(ev)
                            until = max(until or 0, r)
                _offsets[name] = size
        if _check_budget(st):
            return                       # cap reached: stop gating, runs stay frozen for the PI
        if until:
            until_ts = until + 60
            if until_ts > time.time():
                units = _running_units(st)
                for _n, u in units:
                    subprocess.run(["systemctl", "--user", "freeze", u], capture_output=True)
                _pause.set()
                write_gate(until_ts)
                t0 = now()
                rec = {"start": t0, "until": dt.datetime.fromtimestamp(until_ts, dt.timezone.utc).isoformat(timespec="seconds"),
                       "runs": [n for n, _ in units], "category": "account_gate",
                       "reason": reason or "shared account usage window exhausted (no overage)"}
                st.setdefault("account_pauses", []).append(rec)
                for n, _ in units:
                    st["runs"][n].setdefault("pauses", []).append(rec)
                event(st, "account", "paused all runs", **rec)
                save_state(st)
                while time.time() < until_ts:
                    time.sleep(PAUSE_POLL)
                for _n, u in units:
                    subprocess.run(["systemctl", "--user", "thaw", u], capture_output=True)
                rec["end"] = now()
                for n, _ in units:
                    _offsets.pop(n, None)                # skip the events written just before the freeze
                _pause.clear()
                event(st, "account", "resumed all runs", end=rec["end"])
                save_state(st)
        time.sleep(PAUSE_POLL)


GATE = STATE_DIR / "account_gate.json"     # survives launcher restarts and state resets (no request before the reset)


def write_gate(until_ts: float):
    GATE.write_text(json.dumps({"until": until_ts, "until_iso": dt.datetime.fromtimestamp(until_ts, dt.timezone.utc).isoformat(),
                                "written": now()}))


def gate_until() -> float:
    try:
        return float(json.loads(GATE.read_text())["until"])
    except Exception:
        return 0.0


def wait_if_paused():
    """Never start or continue a run while the shared account is exhausted (in this launcher or a previous one)."""
    while _pause.is_set() or gate_until() > time.time():
        time.sleep(PAUSE_POLL)


# ── one run ──────────────────────────────────────────────────────────────────
def ensure_pod(st, run: R.Run):
    worker.apply(worker.configmap_manifest())
    worker.apply(worker.statefulset_manifest(run))          # template carries this run's WORK_DIR -> fresh container
    worker.wait_ready(run, 3600)
    worker.trust_host_key(run)                              # 2026-11-23: new PVC = new sshd host key
    b = Broker(run)
    targets = [t.hostname for t in b.cs.get_targets(run.lane)] if run.lane in [l.name for l in b.cs.get_lanes()] else []
    if run.worker_host not in targets:
        worker.register_lane(run)
        event(st, run.name, "lane registered", lane=run.lane)
    gp = worker.gpu_uuids(run)
    if len(gp) != R.GPUS:
        raise RuntimeError(f"pod shows {len(gp)} GPUs, expected {R.GPUS}")
    return gp


def run_one(st, run: R.Run, settings: str):
    rs = st["runs"].setdefault(run.name, {"arm": run.arm, "status": "pending", "continuations": 0})
    if rs["status"] in ("done", "failed"):
        return
    try:
        if rs["status"] == "pending":
            rs.pop("exit_reason", None); rs.pop("ended", None)
            rs.update(status="preparing", pod=run.pod, lane=run.lane, work_dir=run.work_dir)
            save_state(st)
            rs["gpu_uuids"] = ensure_pod(st, run)
            rs["run_dir_sha256"] = stage_run_dir(run)
            rs["pod_started"] = now()
            wait_if_paused()
            start_unit(run, f"agentic-em-x2-{run.name}-0", settings, "kickoff")
            rs.update(status="running", unit=f"agentic-em-x2-{run.name}-0", started=now())
            event(st, run.name, "started", unit=rs["unit"])
            save_state(st)
        monitor(st, run, settings, rs)
    except Exception as e:
        rs.update(status="failed", exit_reason=f"harness error: {e}", ended=now())
        event(st, run.name, "harness error", error=str(e), tb=traceback.format_exc()[-1500:])
        save_state(st)


def monitor(st, run: R.Run, settings: str, rs: dict):
    stream = LOGS / "runs" / run.name / "stream.jsonl"
    while True:
        if _pause.is_set():
            time.sleep(POLL)
            continue
        alive = unit_active(rs["unit"])
        try:
            rs["last_activity"] = dt.datetime.fromtimestamp(stream.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds")
        except FileNotFoundError:
            pass
        rs.setdefault("gpu_samples", []).append(sample_gpus(run))
        rs["gpu_samples"] = rs["gpu_samples"][-20000:]
        save_state(st)
        if not alive:
            acc = accounting.parse_stream(stream)
            sid = (acc.get("sessions") or [None])[-1]
            seg = last_segment(stream)
            extra = None
            if work_has(run, "DONE"):
                # EXPT_2: pass the run start so provenance can reject any candidate job
                # created before this run began (emgw/provenance.py assertion (b)).
                chk = handin.check(run, Broker(run), run_start=rs.get('started'))
                rs.setdefault("handin_checks", []).append({"ts": now(), **chk})
                if chk["ok"]:
                    rs["exit_reason"] = "DONE (hand-in check passed)"
                    event(st, run.name, "hand-in accepted", job=chk["best_job"])
                    break
                remove_done(run)
                extra = handin.message(chk["missing"])
                event(st, run.name, "hand-in rejected", missing=chk["missing"])
                if rs["continuations"] >= MAX_CONT:
                    rs["exit_reason"] = f"hand-in incomplete after {MAX_CONT} continuations: " + "; ".join(chk["missing"])
                    break
            elif seg["limited"] and (not seg["has_result"] or seg["is_error"]) and sid and rs.get("limit_restarts", 0) < MAX_LIMIT:
                # 2026-11-24 (PI): the session was refused by the shared account's usage limit (HTTP 429), not a crash
                # and not the agent stopping. Wait for the window to reset, then resume the same session.
                rs["limit_restarts"] = rs.get("limit_restarts", 0) + 1
                reset = seg.get("limit_reset")
                if reset and reset + 60 > max(gate_until(), time.time()):
                    write_gate(reset + 60)
                event(st, run.name, "session ended at the account usage limit; resuming after the reset",
                      n=rs["limit_restarts"], resets=reset)
                save_state(st)
                time.sleep(CRASH_WAIT)
                wait_if_paused()
                u = f"agentic-em-x2-{run.name}-l{rs['limit_restarts']}"
                start_unit(run, u, settings, "continue", sid)
                rs["unit"] = u
                save_state(st)
                time.sleep(POLL)
                continue
            elif (not seg["has_result"] or seg["is_error"]) and sid and rs.get("crash_restarts", 0) < MAX_CRASH:
                # The process died mid-turn (no result event) or ended on an API error: not the agent stopping.
                # Resumed with the same CONTINUE.txt after a pause; counted separately from continuations.
                rs["crash_restarts"] = rs.get("crash_restarts", 0) + 1
                event(st, run.name, "process ended without a result; restarting", n=rs["crash_restarts"],
                      stderr_tail=seg.get("stderr_tail"))
                save_state(st)
                time.sleep(CRASH_WAIT)
                wait_if_paused()
                u = f"agentic-em-x2-{run.name}-c{rs['crash_restarts']}"
                start_unit(run, u, settings, "continue", sid)
                rs["unit"] = u
                save_state(st)
                time.sleep(POLL)
                continue
            elif seg["has_result"] and seg["reaped"] and sid and rs.get("reaped_restarts", 0) < MAX_REAPED:
                rs["reaped_restarts"] = rs.get("reaped_restarts", 0) + 1
                event(st, run.name, "session ended with background tasks swept by Claude Code; resuming",
                      n=rs["reaped_restarts"], tasks=seg["reaped"])
                save_state(st)
                time.sleep(REAPED_WAIT)
                wait_if_paused()
                u = f"agentic-em-x2-{run.name}-r{rs['reaped_restarts']}"
                start_unit(run, u, settings, "continue", sid)
                rs["unit"] = u
                save_state(st)
                time.sleep(POLL)
                continue
            elif rs["continuations"] >= MAX_CONT:
                rs["exit_reason"] = f"stopped without DONE after {MAX_CONT} continuations"
                break
            if not sid:
                rs["exit_reason"] = "no session id in stream; cannot continue"
                break
            wait_if_paused()
            rs["continuations"] += 1
            n = rs["continuations"]
            write_extra(run, extra)
            start_unit(run, f"agentic-em-x2-{run.name}-{n}", settings, "continue", sid, *(["extra"] if extra else []))
            rs["unit"] = f"agentic-em-x2-{run.name}-{n}"
            event(st, run.name, "continued", n=n, session=sid, **({"extra_line": extra} if extra else {}))
            save_state(st)
        time.sleep(POLL)
    collect(st, run, rs)


def _pod_out(run: R.Run, cmd: str, dest=None, timeout=3600):
    """Run cmd in the run's pod (fg, run's own UID); stream stdout to dest (file) or return it as bytes."""
    p = podops.start(run, "fg", [], cmd)
    if dest is None:
        data, _ = p.communicate(timeout=timeout)
        return data
    with open(dest, "wb") as fo:
        shutil.copyfileobj(p.stdout, fo, 4 << 20)
    p.wait(timeout=timeout)
    return None


CHUNK = 64 << 20      # kubectl exec streams get cut after ~1 min (2.8-3.2 GB at 24-46 MB/s; tested 2026-11-25)


def _pull_chunked(run: R.Run, path: str, size: int, dst: Path, tries: int):
    """Copy one file in CHUNK-sized pieces (dd with byte offsets); a short piece is fetched again."""
    with open(dst, "wb") as fo:
        off = 0
        while off < size or (size == 0 and off == 0):
            n = min(CHUNK, size - off)
            for _ in range(tries):
                data = _pod_out(run, f"dd if={podops.q(path)} iflag=skip_bytes,count_bytes skip={off} count={n} bs=4M status=none",
                                timeout=600) if n else b""
                if len(data) == n:
                    break
            else:
                raise IOError(f"short read at offset {off} of {path}")
            fo.write(data)
            off += n
            if size == 0:
                break


def pull_work_files(run: R.Run, out: Path, tries: int = 3) -> dict:
    """Copy deliverables/, notebook.md and DONE from WORK_DIR: sha256 manifest made in the pod, then each file with
    `cat`, verified (up to `tries` attempts), then a local tar in the old layout (work_dir_files.tar)."""
    wd = podops.q(run.work_dir)
    res = {"ts": now(), "files": [], "failed": [], "method": "per-file cat + sha256 (2026-11-25)"}
    try:
        man = _pod_out(run, f"cd {wd} && find deliverables notebook.md DONE -type f -print0 2>/dev/null | xargs -0 -r sh -c "
                            "'for f; do printf \"%s %s %s\\n\" \"$(sha256sum < \"$f\" | cut -c1-64)\" \"$(stat -c %s \"$f\")\" \"$f\"; done' sh",
                       timeout=3600).decode(errors="replace")
    except Exception as e:
        res["error"] = f"manifest: {e}"
        return res
    stage = out / ".collect_stage"
    if stage.exists():
        shutil.rmtree(stage)                       # our own staging dir from an earlier attempt
    for line in man.splitlines():
        parts = line.split(None, 2)
        if len(parts) != 3 or len(parts[0]) != 64 or not parts[1].isdigit():
            continue
        want, size, rel = parts[0], int(parts[1]), parts[2].strip()
        if rel.startswith("/") or ".." in rel.split("/"):
            continue
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        ok = False
        for _ in range(tries):
            try:
                _pull_chunked(run, run.work_dir + "/" + rel, size, dst, tries)
                h = hashlib.sha256()
                with open(dst, "rb") as fi:
                    for chunk in iter(lambda: fi.read(8 << 20), b""):
                        h.update(chunk)
                ok = h.hexdigest() == want
            except Exception:
                ok = False
            if ok:
                break
        res["files"].append({"path": rel, "sha256": want, "bytes": dst.stat().st_size if dst.exists() else None, "ok": ok})
        if not ok:
            res["failed"].append(rel)
    import tarfile
    with tarfile.open(out / "work_dir_files.tar", "w") as tf:
        for top in ("deliverables", "notebook.md", "DONE"):
            if (stage / top).exists():
                tf.add(stage / top, arcname=top)
    shutil.rmtree(stage)
    return res


def collect(st, run: R.Run, rs: dict):
    out = STATE_DIR / run.name
    out.mkdir(parents=True, exist_ok=True)
    src = LOGS / "runs" / run.name
    for f in ("stream.jsonl", "stderr.log"):
        if (src / f).exists():
            shutil.copy2(src / f, out / f)
    g = LOGS / "gateway" / run.name / "gateway.jsonl"
    if g.exists():                       # the run's slice: calls from its own start onwards
        t0 = dt.datetime.fromisoformat(rs["started"]) if rs.get("started") else None
        with g.open() as fi, (out / "gateway.jsonl").open("w") as fo:
            for line in fi:
                try:
                    ts = dt.datetime.fromisoformat(json.loads(line)["ts"])
                except Exception:
                    continue
                if t0 is None or ts >= t0:
                    fo.write(line)
    # deliverables + notebook from WORK_DIR (pulled through the sandbox, as the run's own UID).
    # 2026-11-25 (PI): file by file with sha256 checks; one multi-GB tar stream over kubectl exec was cut off (arm1_rep1).
    col = pull_work_files(run, out)
    (out / "collection.json").write_text(json.dumps(col, indent=1))
    if col["failed"] or not col["files"]:
        event(st, run.name, "collection incomplete: files stay on PRISM in the work dir; re-collect by hand",
              failed=col["failed"][:20], files=len(col["files"]), error=col.get("error"))
    b = Broker(run)
    jobs = b.job_records()
    acc = accounting.parse_stream(out / "stream.jsonl")
    gpu = accounting.gpu_hours(jobs)
    samples = [s for s in rs.get("gpu_samples", []) if "agent_gpus" in s]
    standalone_h = sum(s["agent_gpus"] for s in samples) * POLL / 3600
    t0, t1 = rs.get("pod_started"), now()
    alloc_h = ((dt.datetime.fromisoformat(t1) - dt.datetime.fromisoformat(t0)).total_seconds() / 3600 * R.GPUS) if t0 else None
    meta = {"run": run.name, "arm": run.arm, "started": rs.get("started"), "ended": t1,
            "continuations": rs["continuations"], "exit_reason": rs.get("exit_reason"),
            "crash_restarts": rs.get("crash_restarts", 0), "limit_restarts": rs.get("limit_restarts", 0),
            "swept_restarts": rs.get("reaped_restarts", 0),
            "model_ids_seen": acc.get("models_seen"), "pinned_model": "claude-opus-5-5",
            "claude_code_version": "2.1.316", "worker_image": R.WORKER_IMAGE,
            "run_dir_sha256": rs.get("run_dir_sha256"), "tokens": acc.get("total"), "tokens_per_agent": acc.get("per_agent"),
            "model_calls": acc.get("model_calls"), "throttling": acc.get("throttling"),
            "subagents_invoked": acc.get("subagents_invoked"), "cryosparc": gpu,
            "standalone_gpu_hours_sampled": round(standalone_h, 4), "gpu_hours_allocated": alloc_h,
            "gpu_sample_interval_s": POLL,
            "account_pauses": rs.get("pauses", []),
            "account_paused_hours": round(sum((dt.datetime.fromisoformat(p["end"]) - dt.datetime.fromisoformat(p["start"])).total_seconds()
                                              for p in rs.get("pauses", []) if p.get("end")) / 3600, 3)}
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1, default=str))
    (out / "cryosparc_jobs.json").write_text(json.dumps(jobs, indent=1, default=str))
    rs.update(status="done", ended=t1)
    event(st, run.name, "collected", exit_reason=rs.get("exit_reason"))
    save_state(st)


PREP_RETRIES, PREP_WAIT = 3, 300


def arm_thread(st, arm: str, runs: list[R.Run], settings: str):
    """Replicates one after another. A replicate that is already running is resumed first. A replicate that fails
    BEFORE its agent started (pod/infrastructure) is retried; the arm never skips ahead past it."""
    order = sorted(runs, key=lambda r: (st["runs"].get(r.name, {}).get("status") != "running", runs.index(r)))
    for r in order:
        attempts = 0
        while True:
            rs = st["runs"].get(r.name)
            if rs and rs.get("status") in ("failed", "preparing") and not rs.get("started"):
                rs["status"] = "pending"          # never started: prepare again
            run_one(st, r, settings)
            rs = st["runs"][r.name]
            if rs["status"] == "done" or rs.get("started"):
                break                             # finished, or failed after its agent started (final)
            attempts += 1
            rs.setdefault("prep_failures", []).append({"ts": now(), "error": rs.get("exit_reason")})
            if attempts >= PREP_RETRIES:
                event(st, r.name, "needs attention: could not prepare the pod; arm stopped (not skipping ahead)",
                      error=rs.get("exit_reason"))
                save_state(st)
                return
            event(st, r.name, f"preparation failed; retrying in {PREP_WAIT // 60} min (attempt {attempts + 1}/{PREP_RETRIES})")
            save_state(st)
            time.sleep(PREP_WAIT)
    # last replicate collected: delete the arm's pod (PVCs kept)
    try:
        kubectl(["scale", f"statefulset/{runs[-1].statefulset}", "--replicas=0"])
        event(st, arm, "pod deleted (statefulset scaled to 0)")
    except Exception as e:
        event(st, arm, "pod delete failed", error=str(e))
    save_state(st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", help="explicit runs (tests), e.g. setup_test setup_test2")
    ap.add_argument("--test-arm", action="append", default=[], help="RUN=armN for setup test runs")
    ap.add_argument("--reps", type=int, default=None, help="real runs: only replicates 1..N of every arm (default: all)")
    ns = ap.parse_args()
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    (LOGS / "runs").mkdir(parents=True, exist_ok=True)
    st = load_state()
    test_arms = dict(x.split("=") for x in ns.test_arm)
    ta = STATE_DIR / "test_arms.json"
    merged = {**(json.loads(ta.read_text()) if ta.exists() else {}), **test_arms}
    ta.write_text(json.dumps(merged))
    plan: dict[str, list[R.Run]] = {}
    if ns.runs:
        for name in ns.runs:
            r = R.run(name, test_arms.get(name, "arm1"))
            plan.setdefault(r.pod_key, []).append(r)
    else:
        reps = int(EXP["experiment"]["replicates"])
        if ns.reps is not None:
            if not 1 <= ns.reps <= reps:
                raise SystemExit(f"--reps must be 1..{reps}")
            reps = ns.reps
        for a in (1, 2, 3):
            plan[f"arm{a}"] = [R.run(f"arm{a}_rep{m}") for m in range(1, reps + 1)]
    seed = EXP["experiment"].get("launch_order_seed")
    order = list(plan)
    if isinstance(seed, int):
        random.Random(seed).shuffle(order)
    st["plan"] = {k: [r.name for r in v] for k, v in plan.items()}
    st["launch_order"] = order
    save_state(st)
    threading.Thread(target=account_watcher, args=(st,), daemon=True).start()
    threads = []
    for k in order:
        settings = plan[k][0].arm
        t = threading.Thread(target=arm_thread, args=(st, k, plan[k], settings), daemon=False)
        t.start(); threads.append(t)
        time.sleep(2)
    for t in threads:
        t.join()
    event(st, "launcher", "all planned runs finished")


if __name__ == "__main__":
    main()
