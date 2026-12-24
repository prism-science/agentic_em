"""Host-side External Monitor + Per-Task Validator socket service (`agentic-em-het1-monitor.service`).

Listens on one Unix socket per run (`EXPT_HET1/r/m-<run>.sock`) completely separate from the
execution gateway (`g-<run>.sock`). Cannot execute CryoSPARC jobs or mutate `$WORK_DIR`; only
reads transcripts, local notes, read-only CryoSPARC job summaries, and read-only `$WORK_DIR`
logbooks/deliverables.

Wire format: one JSON line in `{"op": ..., "event": {...}}`, one JSON line out.
Ops:
  ping | pre_invocation | stop | ack | freeze | unfreeze | status | checkpoint_now
  validate_send | validate_subagent_stop | validator_status
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import socketserver
import threading
import time
import traceback
from pathlib import Path

from . import podops
from . import registry as R
from .broker import Broker
from .monitor_core import ExternalMonitor, MonitorConfig
from .validator_core import TaskValidator, ValidatorConfig

_POD_READONLY_SNAPSHOT_PY = r'''
import json, os, sys
wd = sys.argv[1]
max_file = int(sys.argv[2])
max_total = int(sys.argv[3])
tree_lines = []
model_files = []
files = {}
total = 0
if os.path.isdir(wd):
    for root, dirs, fnames in os.walk(wd):
        dirs[:] = sorted(d for d in dirs if d != ".pod")
        for fn in sorted(fnames):
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, wd)
            try:
                st = os.lstat(p)
                sz = st.st_size
            except OSError:
                continue
            if len(tree_lines) < 2000:
                tree_lines.append(f"{rel} ({sz} B)")
            low = rel.lower()
            if sz > 0 and low.endswith((".pdb", ".cif", ".mmcif")) and not os.path.islink(p):
                model_files.append(rel)
            is_text = (low in ("notebook.md", "done") or (
                       low.endswith((".md", ".txt", ".csv", ".json", ".log"))
                       and (low.startswith(("deliverables/", "model", "phenix", "notes/", "relion", "cryodrgn", "topaz", "cryolo", "leopard", "modelangelo", "validation")) or "/" not in low)))
            if is_text and total < max_total and not os.path.islink(p):
                try:
                    if sz <= max_file:
                        with open(p, "r", errors="replace") as f:
                            txt = f.read(max_file)
                    else:
                        head_n = min(4000, max_file // 4)
                        tail_n = max(1000, max_file - head_n - 80)
                        with open(p, "rb") as fb:
                            head_b = fb.read(head_n)
                            fb.seek(max(0, sz - tail_n))
                            tail_b = fb.read(tail_n)
                        txt = (
                            head_b.decode("utf-8", errors="replace")
                            + "\n\n... [middle truncated; showing latest tail] ...\n\n"
                            + tail_b.decode("utf-8", errors="replace")
                        )
                    if total + len(txt) <= max_total:
                        files[rel] = txt
                        total += len(txt)
                except OSError:
                    pass
print(json.dumps({"tree": "\n".join(tree_lines), "model_files": model_files, "files": files}))
'''


def make_jobs_provider(run: R.Run):
    """Read-only CryoSPARC job summary provider (fail-soft if CryoSPARC is unreachable)."""
    def _fetch() -> list[dict]:
        b = Broker(run)
        return b.job_records()
    return _fetch


def _kube_token_valid() -> bool:
    """Fast local check (<1 ms) of cached OIDC token expiry so monitor/validator never hangs on browser login."""
    cache = Path.home() / ".kube" / "cache" / "oidc-login"
    if not cache.is_dir():
        return False
    files = sorted((p for p in cache.iterdir() if p.is_file() and not p.name.endswith(".lock")),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return False
    try:
        tok = json.loads(files[0].read_text()).get("id_token", "")
        parts = tok.split(".")
        if len(parts) < 2:
            return False
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        exp = float(json.loads(base64.urlsafe_b64decode(payload))["exp"])
        return exp > time.time() + 30
    except Exception:
        return False


def make_prism_provider(run: R.Run, cfg: MonitorConfig):
    """Read-only `$WORK_DIR` file tree & logbook snapshot via podops (fail-soft with short timeout)."""
    def _fetch() -> dict:
        if not _kube_token_valid():
            return {"error": "kube token expired or absent; PRISM snapshot skipped"}
        script_b64 = base64.b64encode(_POD_READONLY_SNAPSHOT_PY.encode()).decode()
        cmd = (f"python3 -c \"import base64; exec(base64.b64decode('{script_b64}').decode())\" "
               f"{podops.q(run.work_dir)} {cfg.max_logbook_file_chars} {cfg.max_logbook_total_chars}")
        p = podops.start(run, "fg", [], cmd)
        try:
            o, e = p.communicate(timeout=30)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
            return {"error": "pod snapshot timed out"}
        if p.returncode != 0:
            return {"error": f"pod snapshot exit {p.returncode}: {e.decode(errors='replace')[-200:]}"}
        try:
            return json.loads(o.decode(errors="replace"))
        except Exception as exc:
            return {"error": f"pod snapshot non-json: {exc}"}
    return _fetch


class MonitorHandler(socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline(4_000_000)
        if not line:
            return
        try:
            req = json.loads(line.decode("utf-8", errors="replace"))
        except Exception:
            self.wfile.write(b'{"error":"bad_json"}\n')
            return
        op = str(req.get("op") or "")
        ev = req.get("event") or {}
        mon: ExternalMonitor = self.server.monitor
        val: TaskValidator | None = getattr(self.server, "validator", None)
        try:
            if op == "ping":
                resp = {
                    "ok": True,
                    "run": mon.run.name,
                    "condition": mon.run.condition,
                    "validator_enabled": bool(val and val.cfg.enabled),
                }
            elif op == "pre_invocation":
                resp = mon.on_pre_invocation(ev)
            elif op == "stop":
                resp = mon.on_stop(ev)
            elif op == "ack":
                resp = mon.on_ack(str(ev.get("id") or ""), str(ev.get("text") or ""), str(ev.get("agent") or "lead"))
            elif op == "freeze":
                mon.active_clock.freeze(str(ev.get("reason") or "paused"))
                resp = {"ok": True, "frozen": True}
            elif op == "unfreeze":
                mon.active_clock.unfreeze()
                resp = {"ok": True, "frozen": False}
            elif op == "status":
                resp = mon.status_summary()
                if val is not None:
                    resp["validator"] = val.status_summary()
            elif op == "checkpoint_now":
                resp = mon.run_checkpoint(str(ev.get("trigger") or "manual"))
            elif op == "validate_send":
                resp = val.on_validate_send(ev) if val is not None else {"decision": "allow"}
            elif op == "validate_subagent_stop":
                resp = val.on_validate_subagent_stop(ev) if val is not None else {}
            elif op == "validator_status":
                resp = val.status_summary() if val is not None else {"enabled": False}
            else:
                resp = {"error": f"unknown op {op!r}"}
        except Exception as e:
            mon.log.emit("service_error", op=op, error=f"{type(e).__name__}: {e}",
                         trace=traceback.format_exc()[-1500:])
            resp = {"error": f"{type(e).__name__}: {e}"}
        self.wfile.write((json.dumps(resp, default=str) + "\n").encode("utf-8"))
        self.wfile.flush()


class MonitorUnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def __init__(self, path: Path, monitor: ExternalMonitor, validator: TaskValidator | None = None):
        self.monitor = monitor
        self.validator = validator
        super().__init__(str(path), MonitorHandler)


def _global_paused() -> bool:
    """True while the shared Antigravity quota gate or a PRISM kube token lapse is active."""
    try:
        g = json.loads((R.RESULTS / "account_gate.json").read_text())
        if float(g.get("until", 0)) > time.time():
            return True
    except Exception:
        pass
    try:
        tl = json.loads((R.RESULTS / "token_lapse.json").read_text())
        if tl and not tl.get("cleared"):
            return True
    except Exception:
        pass
    return False


def background_ticker(monitors: dict[str, ExternalMonitor], tick_s: float) -> None:
    """Periodically advance active clocks and run 30-min scheduled checkpoints even during long CryoSPARC waits."""
    while True:
        time.sleep(tick_s)
        paused = _global_paused()
        for mon in monitors.values():
            try:
                with mon.state.lock:
                    started = mon.state.data.get("last_t") is not None
                if not started or mon.active_clock.is_frozen() or paused:
                    continue
                mon.active_clock.advance()
                if mon.active_clock.scheduled_due():
                    mon.trigger_background_checkpoint("scheduled")
            except Exception as e:
                mon.log.emit("ticker_error", error=str(e)[:300])


def call_monitor(sock_path: Path, op: str, event: dict | None = None, timeout: float = 30.0) -> dict:
    """Host-side client helper (used by launcher.py / status.sh / tests)."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(str(sock_path))
        s.sendall((json.dumps({"op": op, "event": event or {}}) + "\n").encode("utf-8"))
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
        return json.loads(buf.decode("utf-8") or "{}")
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", default=R.ALL_RUNS)
    ap.add_argument("--config", type=Path, default=None)
    ns = ap.parse_args()

    cfg = MonitorConfig.load(ns.config)
    vcfg = ValidatorConfig.load(ns.config)
    R.SOCKDIR.mkdir(mode=0o700, exist_ok=True)
    os.chmod(R.SOCKDIR, 0o700)

    monitors: dict[str, ExternalMonitor] = {}
    for name in ns.runs:
        r = R.run(name)
        sock = r.mon_socket
        if len(str(sock)) > 104:
            raise SystemExit(f"monitor socket path too long ({len(str(sock))} > 104): {sock}")
        if sock.is_socket():
            sock.unlink()
        mdir = r.mon_sock_dir
        mdir.mkdir(mode=0o700, exist_ok=True)
        os.chmod(mdir, 0o700)
        dsock = r.mon_dir_socket
        if len(str(dsock)) > 104:
            raise SystemExit(f"monitor dir socket path too long ({len(str(dsock))} > 104): {dsock}")
        if dsock.is_socket():
            dsock.unlink()
        jobs_prov = make_jobs_provider(r)
        prism_prov = make_prism_provider(r, cfg)
        val = TaskValidator(
            r, vcfg,
            jobs_provider=jobs_prov,
            prism_provider=prism_prov,
        )
        mon = ExternalMonitor(
            r, cfg,
            jobs_provider=jobs_prov,
            prism_provider=prism_prov,
            validator_provider=val.digest_summary,
            escalation_popper=val.pop_undelivered_escalations,
        )
        val.on_escalation = lambda esc, _m=mon: _m.log.emit(
            "validator_escalation_received", id=esc.get("id"), agent=esc.get("agent"),
            severity=esc.get("severity"), categories=esc.get("categories"),
        )
        monitors[name] = mon
        srv = MonitorUnixServer(sock, mon, validator=val)
        os.chmod(sock, 0o600)
        threading.Thread(target=srv.serve_forever, daemon=True, name=f"monsrv-{name}").start()
        dsrv = MonitorUnixServer(dsock, mon, validator=val)
        os.chmod(dsock, 0o600)
        threading.Thread(target=dsrv.serve_forever, daemon=True, name=f"monsrv-dir-{name}").start()

    threading.Thread(target=background_ticker, args=(monitors, cfg.tick_s), daemon=True, name="mon-ticker").start()
    print(
        f"EXPT_HET1 monitor+validator service listening for {ns.runs} in {R.SOCKDIR} "
        f"(mon_cfg={cfg.config_hash()}, val_cfg={vcfg.config_hash()})",
        flush=True,
    )
    threading.Event().wait()


if __name__ == "__main__":
    main()
