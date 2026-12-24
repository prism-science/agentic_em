"""Launcher for EXPT_HET1 (`het1_fc_rep1..N` + `het1_nc_rep1..N` on arm2mv in parallel).

Isolated transient units `agentic-em-het1-<run>-<n>`, shared `agy usage` quota watcher,
full collection of team + external monitor + per-task validator logs/transcripts & telemetry.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import traceback
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from . import accounting, handin, monitor_service, podops, worker
from . import registry as R
from .broker import Broker
from .kube import TokenLapsed, is_token_lapse, kubectl
from .monitor_core import ExternalMonitor

STATE_DIR = Path(os.environ.get("EMGW_STATE", str(R.RESULTS)))
RUNS_SRC = Path(os.environ.get("EMGW_RUNS_SRC", str(R.HARNESS / "runs")))
LOGS = R.LOGS
SANDBOX_RUN = R.HARNESS / "local" / "bin" / "sandbox-run"
SLICE_PROPS = ["-p", "CPUQuota=400%", "-p", "MemoryMax=16G", "-p", "TasksMax=4096"]
EXP = yaml.safe_load((R.HARNESS / "config" / "experiment.yaml").read_text())
MAX_CONT = int(EXP["limits"]["max_continuations"])
MAX_CRASH = int(EXP["limits"].get("max_crash_restarts", 5))
CRASH_WAIT = 300
MAX_LIMIT = int(EXP["limits"].get("max_limit_restarts", 500))
PAUSE_AT = float(EXP["limits"].get("account_pause_at_utilization", 0.98))
MAX_REAPED = int(EXP["limits"].get("max_swept_restarts", 30))
REAPED_WAIT = 60
POLL = 60
_lock = threading.Lock()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_state() -> dict:
    f = STATE_DIR / "state.json"
    return json.loads(f.read_text()) if f.exists() else {"runs": {}, "created": now()}


def save_state(st: dict):
    with _lock:
        st["updated"] = now()
        payload = None
        for _ in range(10):
            try:
                payload = json.dumps(st, indent=1, default=str)
                break
            except RuntimeError:
                time.sleep(0.02)
        if payload is None:
            payload = json.dumps(st, indent=1, default=str)
        tmp = STATE_DIR / "state.json.tmp"
        tmp.write_text(payload)
        tmp.replace(STATE_DIR / "state.json")


def event(st: dict, run: str, msg: str, **kw):
    rec = {"ts": now(), "run": run, "msg": msg, **kw}
    with _lock:
        st.setdefault("events", []).append(rec)
        (LOGS / "launcher.jsonl").open("a").write(json.dumps(rec, default=str) + "\n")
    print(f"[{rec['ts']}] {run}: {msg} {kw if kw else ''}", flush=True)


def notify_monitor(run: R.Run, op: str, ev: dict | None = None) -> dict:
    if not run.mon_socket.is_socket():
        return {}
    try:
        return monitor_service.call_monitor(run.mon_socket, op, ev or {}, timeout=15.0)
    except Exception:
        return {}


def unit_active(unit: str) -> bool:
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", unit]).returncode == 0


def start_unit(run: R.Run, unit: str, arm: str, *mode: str, out_name: str = "stream.jsonl"):
    d = LOGS / "runs" / run.name
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["systemctl", "--user", "reset-failed", unit], capture_output=True)
    p = subprocess.run(["systemd-run", "--user", "--quiet", f"--unit={unit}", *SLICE_PROPS,
                        "-p", f"StandardOutput=append:{d / out_name}", "-p", f"StandardError=append:{d / 'stderr.log'}",
                        str(SANDBOX_RUN), run.name, arm, *mode], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"systemd-run {unit}: {p.stderr.strip()}")


def dir_hash(d: Path, only=None) -> str:
    files = sorted(d / x for x in only) if only is not None else sorted(f for f in d.rglob("*") if f.is_file())
    hashes = {str(f.relative_to(d)): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in files if f.is_file() and f.name != "run.json"}
    return hashlib.sha256("".join(f"{k}:{v}\n" for k, v in hashes.items()).encode()).hexdigest()


def stage_run_dir(run: R.Run) -> str:
    src, sb = RUNS_SRC / run.name, run.sandbox_dir
    if not (src / "run.json").exists():
        raise RuntimeError(f"no rendered run dir {src} (run render_runs.py)")
    if json.loads((src / "run.json").read_text()).get("dry_run"):
        raise RuntimeError(f"{src} is a dry-run render; refusing to launch")
    for sub in ("run", "home", "etc"):
        (sb / sub).mkdir(parents=True, exist_ok=True)
    os.chmod(sb, 0o700)
    if not (sb / "run" / "run.json").exists():
        shutil.copytree(src, sb / "run", dirs_exist_ok=True)
        for var, fn in (("EMGW_TEST_KICKOFF", "KICKOFF.txt"), ("EMGW_TEST_CONTINUE", "CONTINUE.txt")):
            tk = os.environ.get(var)
            if tk and run.name.startswith("test_"):
                tp = Path(tk) / f"{run.name}_{fn}" if Path(tk).is_dir() else Path(tk)
                if tp.exists():
                    (sb / "run" / fn).write_text(tp.read_text())
    (sb / "etc" / "passwd").write_text(f"agent:x:{os.getuid()}:{os.getgid()}:agent:/home/agent:/bin/bash\n")
    (sb / "etc" / "group").write_text(f"agent:x:{os.getgid()}:\n")
    (sb / "etc" / "hosts").write_text("127.0.0.1 localhost\n")
    rel = [p.relative_to(src) for p in src.rglob("*") if p.is_file()]
    test_over = {fn for var, fn in (("EMGW_TEST_KICKOFF", "KICKOFF.txt"), ("EMGW_TEST_CONTINUE", "CONTINUE.txt"))
                 if os.environ.get(var) and (not Path(os.environ[var]).is_dir() or (Path(os.environ[var]) / f"{run.name}_{fn}").exists())}
    cmp = [r for r in rel if not (run.name.startswith("test_") and r.name in test_over and len(r.parts) == 1)]
    if dir_hash(sb / "run", only=cmp) != dir_hash(src, only=cmp):
        raise RuntimeError(f"staged run dir {sb / 'run'} differs from rendered {src}")
    return dir_hash(src)


def work_has(run: R.Run, rel: str) -> bool:
    p = podops.start(run, "fg", [], f"test -e {podops.q(run.work_dir + '/' + rel)}")
    try:
        _, err = p.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        p.kill()
        try:
            _, err = p.communicate(timeout=10)
        except Exception:
            err = b""
        raise TokenLapsed(f"kubectl timed out checking {rel} (120s) — likely PRISM kube OIDC token expired")
    err_s = err.decode(errors="replace") if isinstance(err, (bytes, bytearray)) else str(err or "")
    if p.returncode != 0 and is_token_lapse(err_s):
        raise TokenLapsed(f"PRISM kube OIDC expired checking {rel}: {err_s.strip()[:200]}")
    return p.returncode == 0


def remove_done(run: R.Run):
    p = podops.start(run, "fg", [], f"rm -f {podops.q(run.work_dir + '/DONE')}")
    p.communicate(timeout=120)
    if work_has(run, "DONE"):
        raise RuntimeError("could not remove DONE after a failed hand-in check")


def write_extra(run: R.Run, line: str | None):
    f = run.sandbox_dir / "continue_extra.txt"
    if line:
        f.write_text(line + "\n")
    elif f.exists():
        f.unlink()


def last_segment(stream: Path) -> dict:
    has_result, is_error, reaped, limited, limit_reset = False, None, [], False, None
    try:
        for line in stream.open(errors="replace"):
            c = line.replace(" ", "")
            if '"type":"harness"' in c and '"event":"start"' in c:
                has_result, is_error, reaped, limited, limit_reset = False, None, [], False, None
            elif '"event":"result"' in c:
                try:
                    ev = json.loads(line)
                    r = ev.get("result") or {}
                    has_result = True
                    is_error = r.get("status") != "SUCCESS"
                    msg = str(r.get("error") or r.get("response") or "").lower()
                    if is_error and any(k in msg for k in ("429", "quota", "resource_exhausted", "rate_limit", "rate limit")):
                        limited = True
                except Exception:
                    pass
            elif '"step_type":"error_message"' in c:
                try:
                    ev = json.loads(line)
                    su = ev.get("step_update") or {}
                    err = str(su.get("error") or su.get("text") or "").lower()
                    if any(k in err for k in ("429", "quota", "resource_exhausted", "rate_limit", "rate limit")):
                        limited = True
                except Exception:
                    pass
            elif '"step_type":"agent_response"' in c and '"state":"DONE"' in c:
                limited, limit_reset = False, None
    except FileNotFoundError:
        pass
    err = stream.parent / "stderr.log"
    tail = err.read_text(errors="replace")[-400:] if err.exists() else ""
    if (not has_result or is_error) and any(k in tail.lower() for k in ("429", "quota", "resource_exhausted", "rate limit")):
        limited = True
    return {"has_result": has_result, "is_error": is_error, "reaped": reaped, "stderr_tail": tail,
            "limited": limited, "limit_reset": limit_reset}


def sample_gpus(run: R.Run) -> dict:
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


PAUSE_POLL = 10
USAGE_POLL = 120
_pause = threading.Event()
AGY_BIN = R.HARNESS / "local" / "agy" / R.AGY_VERSION
USAGE_LINE_RE = re.compile(
    r"Gemini Models\s+(Weekly|Five Hour)\s+Limit Remaining\s+(\d+)%\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+([A-Z]{2,5})"
)
TZ_MAP = {
    "EST": ZoneInfo("America/New_York"),
    "EDT": ZoneInfo("America/New_York"),
    "UTC": dt.timezone.utc,
    "GMT": dt.timezone.utc,
}


def _check_agy_usage() -> tuple[float | None, str | None]:
    bin_path = AGY_BIN if AGY_BIN.exists() else (Path.home() / ".gemini" / "bin" / "agy")
    if not bin_path.exists():
        return None, None
    try:
        p = subprocess.run([str(bin_path), "usage"], capture_output=True, text=True, timeout=45)
    except Exception:
        return None, None
    if p.returncode != 0:
        return None, None
    min_rem = max(0, round((1.0 - PAUSE_AT) * 100))
    until, reason = None, None
    for m in USAGE_LINE_RE.finditer(p.stdout):
        win, pct_s, dt_s, tz_s = m.group(1), m.group(2), m.group(3), m.group(4)
        pct = int(pct_s)
        if pct <= min_rem:
            tz = TZ_MAP.get(tz_s, ZoneInfo("America/New_York"))
            try:
                reset_ts = dt.datetime.strptime(dt_s, "%Y-%m-%d %H:%M").replace(tzinfo=tz).timestamp()
            except Exception:
                continue
            if reset_ts > (until or 0):
                until = reset_ts
                reason = f"Antigravity Gemini {win} quota remaining {pct}% (<= {min_rem}%; resets {dt_s} {tz_s})"
    return until, reason


def _running_units(st) -> list[tuple[str, str]]:
    return [(n, r["unit"]) for n, r in st["runs"].items() if r.get("status") == "running" and r.get("unit")]


def account_watcher(st):
    last_usage_check = 0.0
    while True:
        until, reason = None, None
        units_now = _running_units(st)
        if units_now and time.monotonic() - last_usage_check >= USAGE_POLL:
            last_usage_check = time.monotonic()
            u_ts, u_reason = _check_agy_usage()
            if u_ts:
                until, reason = u_ts, u_reason
        if until:
            until_ts = until + 60
            if until_ts > time.time():
                units = _running_units(st)
                for n, u in units:
                    subprocess.run(["systemctl", "--user", "freeze", u], capture_output=True)
                    notify_monitor(R.run(n), "freeze", {"reason": reason or "account_gate"})
                _pause.set()
                write_gate(until_ts)
                t0 = now()
                rec = {"start": t0, "until": dt.datetime.fromtimestamp(until_ts, dt.timezone.utc).isoformat(timespec="seconds"),
                       "runs": [n for n, _ in units], "reason": reason or "shared Antigravity Gemini quota exhausted"}
                st.setdefault("account_pauses", []).append(rec)
                for n, _ in units:
                    st["runs"][n].setdefault("pauses", []).append(rec)
                event(st, "account", "paused all runs + monitors", **rec)
                save_state(st)
                while time.time() < until_ts:
                    time.sleep(PAUSE_POLL)
                for n, u in units:
                    subprocess.run(["systemctl", "--user", "thaw", u], capture_output=True)
                    notify_monitor(R.run(n), "unfreeze")
                rec["end"] = now()
                _pause.clear()
                event(st, "account", "resumed all runs + monitors", end=rec["end"])
                save_state(st)
        time.sleep(PAUSE_POLL)


GATE = STATE_DIR / "account_gate.json"


def write_gate(until_ts: float):
    GATE.write_text(json.dumps({"until": until_ts, "until_iso": dt.datetime.fromtimestamp(until_ts, dt.timezone.utc).isoformat(),
                                "written": now()}))


def gate_until() -> float:
    try:
        return float(json.loads(GATE.read_text())["until"])
    except Exception:
        return 0.0


def wait_if_paused():
    while _pause.is_set() or gate_until() > time.time():
        time.sleep(PAUSE_POLL)


def ensure_pod(st, run: R.Run):
    worker.apply(worker.configmap_manifest())
    worker.apply(worker.statefulset_manifest(run))
    worker.wait_ready(run, 3600)
    worker.trust_host_key(run)
    b = Broker(run)
    targets = [t.hostname for t in b.cs.get_targets(run.lane)] if run.lane in [l.name for l in b.cs.get_lanes()] else []
    if run.worker_host not in targets:
        worker.register_lane(run)
        event(st, run.name, "lane registered", lane=run.lane)
    gp = worker.gpu_uuids(run)
    if len(gp) != R.GPUS:
        raise RuntimeError(f"pod shows {len(gp)} GPUs, expected {R.GPUS}")
    return gp


def run_one(st, run: R.Run, arm: str):
    rs = st["runs"].setdefault(run.name, {"arm": arm, "condition": run.condition, "status": "pending", "continuations": 0})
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
            notify_monitor(run, "unfreeze")
            start_unit(run, f"agentic-em-het1-{run.name}-0", arm, "kickoff")
            rs.update(status="running", unit=f"agentic-em-het1-{run.name}-0", started=now())
            event(st, run.name, "started", unit=rs["unit"], condition=run.condition)
            save_state(st)
        watch_run(st, run, arm, rs)
    except Exception as e:
        rs.update(status="failed", exit_reason=f"harness error: {e}", ended=now())
        event(st, run.name, "harness error", error=str(e), tb=traceback.format_exc()[-1500:])
        save_state(st)


def watch_run(st, run: R.Run, arm: str, rs: dict):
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
        mon_st = notify_monitor(run, "status")
        if mon_st and not mon_st.get("error"):
            rs["monitor_status"] = mon_st
        save_state(st)
        if not alive:
            acc = accounting.parse_stream(stream)
            sid = (acc.get("sessions") or [None])[-1]
            seg = last_segment(stream)
            extra = None
            try:
                has_done = work_has(run, "DONE")
            except TokenLapsed as e:
                if not rs.get("_oidc_waiting"):
                    rs["_oidc_waiting"] = True
                    notify_monitor(run, "freeze", {"reason": "oidc_lapsed"})
                    event(st, run.name, "paused awaiting PRISM kube OIDC renewal", error=str(e))
                    save_state(st)
                time.sleep(POLL)
                continue
            if rs.pop("_oidc_waiting", None):
                notify_monitor(run, "unfreeze")
                event(st, run.name, "PRISM kube OIDC restored; resuming")
                save_state(st)
            if has_done:
                chk = handin.check(run, Broker(run))
                rs.setdefault("handin_checks", []).append({"ts": now(), **chk})
                if chk["ok"]:
                    rs["exit_reason"] = "DONE (hand-in check passed)"
                    event(st, run.name, "hand-in accepted", job=chk["best_job"],
                          model_files=(chk.get("detail") or {}).get("model_files"))
                    break
                remove_done(run)
                extra = handin.message(chk["missing"])
                event(st, run.name, "hand-in rejected", missing=chk["missing"])
                if rs["continuations"] >= MAX_CONT:
                    rs["exit_reason"] = f"hand-in incomplete after {MAX_CONT} continuations: " + "; ".join(chk["missing"])
                    break
            elif seg["limited"] and (not seg["has_result"] or seg["is_error"]) and sid and rs.get("limit_restarts", 0) < MAX_LIMIT:
                rs["limit_restarts"] = rs.get("limit_restarts", 0) + 1
                reset = seg.get("limit_reset")
                if not reset:
                    reset, _ = _check_agy_usage()
                if reset and reset + 60 > max(gate_until(), time.time()):
                    write_gate(reset + 60)
                notify_monitor(run, "freeze", {"reason": "limit_restart"})
                event(st, run.name, "session ended at usage limit; resuming after reset",
                      n=rs["limit_restarts"], resets=reset)
                save_state(st)
                time.sleep(CRASH_WAIT)
                wait_if_paused()
                notify_monitor(run, "unfreeze")
                u = f"agentic-em-het1-{run.name}-l{rs['limit_restarts']}"
                start_unit(run, u, arm, "continue", sid)
                rs["unit"] = u
                save_state(st)
                time.sleep(POLL)
                continue
            elif (not seg["has_result"] or seg["is_error"]) and sid and rs.get("crash_restarts", 0) < MAX_CRASH:
                rs["crash_restarts"] = rs.get("crash_restarts", 0) + 1
                event(st, run.name, "process ended without result; restarting", n=rs["crash_restarts"],
                      stderr_tail=seg.get("stderr_tail"))
                save_state(st)
                time.sleep(CRASH_WAIT)
                wait_if_paused()
                u = f"agentic-em-het1-{run.name}-c{rs['crash_restarts']}"
                start_unit(run, u, arm, "continue", sid)
                rs["unit"] = u
                save_state(st)
                time.sleep(POLL)
                continue
            elif seg["has_result"] and seg["reaped"] and sid and rs.get("reaped_restarts", 0) < MAX_REAPED:
                rs["reaped_restarts"] = rs.get("reaped_restarts", 0) + 1
                event(st, run.name, "session ended with background tasks swept; resuming", n=rs["reaped_restarts"])
                save_state(st)
                time.sleep(REAPED_WAIT)
                wait_if_paused()
                u = f"agentic-em-het1-{run.name}-r{rs['reaped_restarts']}"
                start_unit(run, u, arm, "continue", sid)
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
            start_unit(run, f"agentic-em-het1-{run.name}-{n}", arm, "continue", sid, *(["extra"] if extra else []))
            rs["unit"] = f"agentic-em-het1-{run.name}-{n}"
            event(st, run.name, "continued", n=n, session=sid, **({"extra_line": extra} if extra else {}))
            save_state(st)
        time.sleep(POLL)
    notify_monitor(run, "freeze", {"reason": "run_finished"})
    collect(st, run, rs)


def _pod_out(run: R.Run, cmd: str, dest=None, timeout=3600):
    p = podops.start(run, "fg", [], cmd)
    if dest is None:
        data, _ = p.communicate(timeout=timeout)
        return data
    with open(dest, "wb") as fo:
        shutil.copyfileobj(p.stdout, fo, 4 << 20)
    p.wait(timeout=timeout)
    return None


CHUNK = 64 << 20


def _pull_chunked(run: R.Run, path: str, size: int, dst: Path, tries: int):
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
    wd = podops.q(run.work_dir)
    res = {"ts": now(), "files": [], "failed": [], "method": "per-file cat + sha256"}
    try:
        man = _pod_out(run, f"cd {wd} && find deliverables notebook.md DONE -type f -print0 2>/dev/null | xargs -0 -r sh -c "
                            "'for f; do printf \"%s %s %s\\n\" \"$(sha256sum < \"$f\" | cut -c1-64)\" \"$(stat -c %s \"$f\")\" \"$f\"; done' sh",
                       timeout=3600).decode(errors="replace")
    except Exception as e:
        res["error"] = f"manifest: {e}"
        return res
    stage = out / ".collect_stage"
    if stage.exists():
        shutil.rmtree(stage)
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

    brain_src = run.sandbox_dir / "home" / ".gemini" / "antigravity-cli" / "brain"
    brain_dst = out / "brain_transcripts"
    if brain_src.is_dir():
        brain_dst.mkdir(parents=True, exist_ok=True)
        for tp in sorted(brain_src.glob("*/.system_generated/logs/transcript_full.jsonl")):
            cid = tp.parents[2].name
            shutil.copy2(tp, brain_dst / f"{cid}.jsonl")

    mon_out = out / "monitor"
    mon_out.mkdir(parents=True, exist_ok=True)
    mon_log = LOGS / "monitor" / run.name / "monitor.jsonl"
    if mon_log.is_file():
        shutil.copy2(mon_log, mon_out / "monitor.jsonl")
    mon_state = run.monitor_dir / "state.json"
    mon_state_data = {}
    if mon_state.is_file():
        shutil.copy2(mon_state, mon_out / "state.json")
        try:
            mon_state_data = json.loads(mon_state.read_text())
        except Exception:
            pass
    mon_brain_src = run.monitor_dir / "home" / ".gemini" / "antigravity-cli" / "brain"
    mon_brain_dst = mon_out / "brain_transcripts"
    if mon_brain_src.is_dir():
        mon_brain_dst.mkdir(parents=True, exist_ok=True)
        for tp in sorted(mon_brain_src.glob("*/.system_generated/logs/transcript_full.jsonl")):
            cid = tp.parents[2].name
            shutil.copy2(tp, mon_brain_dst / f"{cid}.jsonl")

    val_out = out / "validator"
    val_out.mkdir(parents=True, exist_ok=True)
    val_log = LOGS / "monitor" / run.name / "validator.jsonl"
    if val_log.is_file():
        shutil.copy2(val_log, val_out / "validator.jsonl")
    val_state = run.monitor_dir / "validator_state.json"
    val_state_data = {}
    if val_state.is_file():
        shutil.copy2(val_state, val_out / "validator_state.json")
        try:
            val_state_data = json.loads(val_state.read_text())
        except Exception:
            pass
    val_homes_src = run.monitor_dir / "val_homes"
    val_brain_dst = val_out / "brain_transcripts"
    if val_homes_src.is_dir():
        val_brain_dst.mkdir(parents=True, exist_ok=True)
        for tp in sorted(val_homes_src.glob("*/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript_full.jsonl")):
            cid = tp.parents[2].name
            shutil.copy2(tp, val_brain_dst / f"{cid}.jsonl")

    gw_recs = []
    g = LOGS / "gateway" / run.name / "gateway.jsonl"
    if g.exists():
        t0 = dt.datetime.fromisoformat(rs["started"]) if rs.get("started") else None
        with g.open() as fi, (out / "gateway.jsonl").open("w") as fo:
            for line in fi:
                try:
                    rec = json.loads(line)
                    ts = dt.datetime.fromisoformat(rec["ts"])
                except Exception:
                    continue
                if t0 is None or ts >= t0:
                    fo.write(line)
                    gw_recs.append(rec)

    col = pull_work_files(run, out)
    (out / "collection.json").write_text(json.dumps(col, indent=1))
    if col["failed"] or not col["files"]:
        event(st, run.name, "collection incomplete: files stay on PRISM", failed=col["failed"][:20], error=col.get("error"))

    b = Broker(run)
    jobs = b.job_records()
    acc = accounting.parse_stream(out / "stream.jsonl", brain_dir=brain_dst if brain_dst.is_dir() else None)
    mon_acc = accounting.parse_monitor_brain(mon_brain_dst if mon_brain_dst.is_dir() else None)
    val_acc = accounting.parse_validator_brain(val_brain_dst if val_brain_dst.is_dir() else None)
    gpu = accounting.gpu_hours(jobs)
    samples = [s for s in rs.get("gpu_samples", []) if "agent_gpus" in s]
    standalone_h = sum(s["agent_gpus"] for s in samples) * POLL / 3600
    t0, t1 = rs.get("pod_started"), now()
    alloc_h = ((dt.datetime.fromisoformat(t1) - dt.datetime.fromisoformat(t0)).total_seconds() / 3600 * R.GPUS) if t0 else None

    deliv_paths = [f["path"] for f in col.get("files") or [] if f.get("ok")]
    explicit_tel = ExternalMonitor.extract_explicit_add_telemetry(
        gw_recs, jobs, "\n".join(deliv_paths),
        [p for p in deliv_paths if p.lower().endswith((".pdb", ".cif", ".mmcif"))],
    )

    ivs = mon_state_data.get("interventions") or []
    mon_meta = {
        "checkpoints": mon_state_data.get("checkpoints", 0),
        "final_checkpoints": mon_state_data.get("final_checkpoints", 0),
        "compactions_detected": len(mon_state_data.get("compaction_events") or []),
        "interventions_total": len(ivs),
        "interventions_acked": sum(1 for i in ivs if i.get("status") == "acked"),
        "interventions_expired": sum(1 for i in ivs if i.get("status") == "expired"),
        "active_min": round(float(mon_state_data.get("active_s", 0)) / 60.0, 2),
        "frozen_min": round(float(mon_state_data.get("frozen_s", 0)) / 60.0, 2),
        "reference_sha256": (mon_state_data.get("reference") or {}).get("sha256"),
        "monitor_tokens": mon_acc.get("total"),
        "monitor_calls": mon_acc.get("calls"),
        "monitor_models_seen": mon_acc.get("models_seen"),
    }
    val_meta = {
        "validations_total": val_state_data.get("validations", 0),
        "accepted_first_try": val_state_data.get("accepted_first_try", 0),
        "interim_accepted": val_state_data.get("interim_accepted", 0),
        "revisions_requested": val_state_data.get("revisions_requested", 0),
        "accepted_after_revision": val_state_data.get("accepted_after_revision", 0),
        "escalated_unresolved": val_state_data.get("escalated_unresolved", 0),
        "deterministic_failures": val_state_data.get("deterministic_failures", 0),
        "errors": val_state_data.get("errors", 0),
        "validator_tokens": val_acc.get("total"),
        "validator_calls": val_acc.get("calls"),
        "validator_models_seen": val_acc.get("models_seen"),
    }

    meta = {
        "run": run.name, "arm": run.arm, "condition": run.condition,
        "deidentify": run.deidentify, "library": run.library,
        "started": rs.get("started"), "ended": t1,
        "continuations": rs["continuations"], "exit_reason": rs.get("exit_reason"),
        "crash_restarts": rs.get("crash_restarts", 0), "limit_restarts": rs.get("limit_restarts", 0),
        "swept_restarts": rs.get("reaped_restarts", 0),
        "model_ids_seen": acc.get("models_seen"), "pinned_model": R.PINNED_MODEL,
        "agent_cli": "agy", "agent_cli_version": R.AGY_VERSION, "worker_image": R.WORKER_IMAGE,
        "run_dir_sha256": rs.get("run_dir_sha256"),
        "tokens": acc.get("total"), "tokens_per_agent": acc.get("per_agent"),
        "model_calls": acc.get("model_calls"), "throttling": acc.get("throttling"),
        "subagents_invoked": acc.get("subagents_invoked"),
        "monitor": mon_meta,
        "validator": val_meta,
        "explicit_adds": explicit_tel,
        "cryosparc": gpu,
        "standalone_gpu_hours_sampled": round(standalone_h, 4), "gpu_hours_allocated": alloc_h,
        "gpu_sample_interval_s": POLL,
        "account_pauses": rs.get("pauses", []),
        "account_paused_hours": round(sum((dt.datetime.fromisoformat(p["end"]) - dt.datetime.fromisoformat(p["start"])).total_seconds()
                                          for p in rs.get("pauses", []) if p.get("end")) / 3600, 3),
    }
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1, default=str))
    (out / "cryosparc_jobs.json").write_text(json.dumps(jobs, indent=1, default=str))
    rs.update(status="done", ended=t1)
    event(st, run.name, "collected", exit_reason=rs.get("exit_reason"),
          monitor_checkpoints=mon_meta["checkpoints"],
          validator_validations=val_meta["validations_total"],
          validator_revisions=val_meta["revisions_requested"],
          validator_escalations=val_meta["escalated_unresolved"],
          external_tools=explicit_tel["stage_coverage"])
    save_state(st)


PREP_RETRIES, PREP_WAIT = 72, 60


def arm_thread(st, arm: str, runs: list[R.Run]):
    order = sorted(runs, key=lambda r: (st["runs"].get(r.name, {}).get("status") != "running", runs.index(r)))
    for r in order:
        attempts = 0
        while True:
            rs = st["runs"].get(r.name)
            if rs and rs.get("status") in ("failed", "preparing") and not rs.get("started"):
                rs["status"] = "pending"
            run_one(st, r, r.arm)
            rs = st["runs"][r.name]
            if rs["status"] == "done" or rs.get("started"):
                break
            attempts += 1
            rs.setdefault("prep_failures", []).append({"ts": now(), "error": rs.get("exit_reason")})
            if attempts >= PREP_RETRIES:
                event(st, r.name, "needs attention: pod prep failed; stopping arm", error=rs.get("exit_reason"))
                save_state(st)
                return
            event(st, r.name, f"prep failed; retrying in {PREP_WAIT // 60} min ({attempts + 1}/{PREP_RETRIES})")
            save_state(st)
            time.sleep(PREP_WAIT)
    try:
        kubectl(["scale", f"statefulset/{runs[-1].statefulset}", "--replicas=0"])
        event(st, arm, "pod scaled down to 0")
    except Exception as e:
        event(st, arm, "pod scale down failed", error=str(e))
    save_state(st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", help="explicit runs (e.g. test_het1_fc test_het1_nc)")
    ap.add_argument("--reps", type=int, default=None, help="real runs: replicates 1..N per condition")
    ap.add_argument("--condition", choices=("both", "full_context", "no_context"), default="both",
                    help="which condition(s) to schedule when --runs is omitted")
    ns = ap.parse_args()
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    (LOGS / "runs").mkdir(parents=True, exist_ok=True)
    st = load_state()
    plan: dict[str, list[R.Run]] = {}
    if ns.runs:
        for name in ns.runs:
            r = R.run(name)
            plan.setdefault(r.pod_key, []).append(r)
    else:
        reps = int(EXP["experiment"]["replicates"])
        if ns.reps is not None:
            if not 1 <= ns.reps <= reps:
                raise SystemExit(f"--reps must be 1..{reps}")
            reps = ns.reps
        if ns.condition in ("both", "full_context"):
            plan["full_context"] = [R.run(f"het1_fc_rep{m}") for m in range(1, reps + 1)]
        if ns.condition in ("both", "no_context"):
            plan["no_context"] = [R.run(f"het1_nc_rep{m}") for m in range(1, reps + 1)]
    st["plan"] = {k: [r.name for r in v] for k, v in plan.items()}
    st["launch_order"] = list(plan)
    save_state(st)
    threading.Thread(target=account_watcher, args=(st,), daemon=True).start()
    threads = []
    for k, rlist in plan.items():
        t = threading.Thread(target=arm_thread, args=(st, k, rlist), daemon=False)
        t.start(); threads.append(t)
    for t in threads:
        t.join()
    event(st, "launcher", "all planned runs finished")


if __name__ == "__main__":
    main()
