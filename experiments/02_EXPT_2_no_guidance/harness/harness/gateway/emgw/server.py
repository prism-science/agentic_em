"""Gateway server: one Unix socket PER RUN (harness/run/gw-<run>.sock); a run's sandbox has only its own socket
bound in, so the socket a call arrives on is the caller's identity, by construction. Every call is logged (R4).

Wire format (both directions): 1 byte type + 4 byte big-endian length + payload.
  client -> server: H (JSON header), I (stdin bytes)..., E (stdin end)
  server -> client: O (stdout bytes), R (stderr bytes), X (JSON {"code": int}) last.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shlex
import socket
import socketserver
import struct
import sys
import threading
import time
import traceback
from pathlib import Path

from . import registry as R
from . import podops
from .broker import Broker, Denied
from .kube import TokenLapsed
from .podops import PodDenied

LOGDIR = Path(os.environ.get("EMGW_LOGDIR", str(R.LOGS / "gateway")))
STATE = Path(os.environ.get("EMGW_STATE", str(R.RESULTS)))
_log_lock = threading.Lock()
_brokers: dict[str, Broker] = {}
_broker_lock = threading.Lock()


# ── framing ──────────────────────────────────────────────────────────────────
def send(sock, t: bytes, data: bytes):
    sock.sendall(t + struct.pack("!I", len(data)) + data)


def recv(sock) -> tuple[bytes, bytes] | None:
    hdr = _readn(sock, 5)
    if not hdr:
        return None
    n = struct.unpack("!I", hdr[1:])[0]
    return hdr[:1], _readn(sock, n) if n else b""


def _readn(sock, n):
    buf = b""
    while len(buf) < n:
        c = sock.recv(n - len(buf))
        if not c:
            return buf if buf else None
        buf += c
    return buf


# ── run binding and logging ──────────────────────────────────────────────────
def test_arms() -> dict:
    f = STATE / "test_arms.json"
    try:
        return json.loads(f.read_text())
    except Exception:
        return {}


def run_named(name: str) -> R.Run:
    return R.run(name, test_arms().get(name, "arm1"))


def broker_for(run: R.Run) -> Broker:
    with _broker_lock:
        b = _brokers.get(run.name)
        if b is None or b.run != run:
            b = _brokers[run.name] = Broker(run)
        return b


def audit(run_name: str, rec: dict):
    rec = {"ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"), "run": run_name, **rec}
    d = LOGDIR / run_name
    with _log_lock:
        d.mkdir(parents=True, exist_ok=True, mode=0o750)
        with open(d / "gateway.jsonl", "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        with open(LOGDIR / "all.jsonl", "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")


# ── handler ──────────────────────────────────────────────────────────────────
class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        s = self.request
        pid, uid, gid = struct.unpack("3i", s.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
        run = run_named(self.server.run_name)
        msg = recv(s)
        if not msg or msg[0] != b"H":
            return
        try:
            hdr = json.loads(msg[1])
        except Exception:
            return
        tool, argv = hdr.get("tool"), [str(a) for a in hdr.get("argv", [])]
        agent, agent_id = hdr.get("agent") or "lead", hdr.get("agent_id")
        t0 = time.time()
        rec = {"tool": tool, "argv": argv, "agent": agent, "agent_id": agent_id, "peer_uid": uid, "peer_pid": pid}
        out = Out(s)
        code, decision, summary = 0, "allow", ""
        try:
            if tool == "cs":
                summary = do_cs(run, argv, agent, s, out)
            elif tool == "pod":
                code, summary = do_pod(run, argv, s, out, bool(hdr.get("stdin")))
            else:
                raise Denied(f"unknown tool {tool!r}")
        except TokenLapsed as e:
            # EXPT_2: the PRISM credential expired. This is an infrastructure fault,
            # never the agent's problem, and must not be handed to it as an error:
            # see emgw/freeze.py. Block (at no token cost) until the PI renews, then
            # tell the agent plainly to retry. The interval is logged as its own
            # category so the idle accounting does not confuse it with throttling.
            from . import freeze
            freeze.declare_lapse(str(e))
            audit(run.name, {"tool": tool, "argv": argv, "decision": "freeze",
                             "category": "token_lapse", "phase": "begin", "result": str(e)[:300]})
            blocked = freeze.block_until_renewed(lambda rec: audit(run.name, rec), run.name)
            code, decision, summary = 75, "freeze", f"token_lapse blocked {blocked:.0f}s"
            out.err("The platform was briefly unavailable (a credential on the operator's side "
                    "expired and has been renewed). Nothing is wrong with your work or your "
                    "command. Please run it again.\n")
        except (Denied, PodDenied) as e:
            code, decision, summary = 13, "deny", str(e)
            out.err(f"DENIED: {e}\n")
        except UsageError as e:
            code, decision, summary = 2, "usage", str(e)
            out.err(f"{e}\n")
        except Exception as e:
            code, decision, summary = 1, "error", f"{type(e).__name__}: {e}"
            out.err(f"error: {type(e).__name__}: {e}\n")
            traceback.print_exc()
        rec.update(decision=decision, code=code, result=str(summary)[:2000], secs=round(time.time() - t0, 3),
                   bytes_in=out.bytes_in, bytes_out=out.bytes_out)
        # De-identification leak detector (added 2026-12-04 after the rep1 finding). deident aliases what
        # the gateway SENDS; this watches what the agent SENDS BACK. If a de-identified token appears in
        # the agent's own command, it learned the real name somewhere and the alias layer has a hole --
        # in rep1 that was the pod mounting the project only at its real path, so /project did not exist
        # and agents substituted the real path (arm2 65 times, arm3 once, arm1 never). The call is NOT
        # blocked: blocking would change what the arm can do mid-run and corrupt the experiment. It is
        # recorded so the hole is found during the run instead of months later in analysis.
        # NOTE: `deident` is imported LOCALLY elsewhere in this module, so it must be imported here too.
        # Relying on it being in scope would raise NameError, and a bare `except: pass` would then turn
        # this detector into a silent no-op -- the exact failure it exists to catch. The import is inside
        # the try so a broken detector can never take down a run, but a failure is RECORDED, not hidden.
        try:
            from . import deident as _dd
            _hits = _dd.scan(" ".join(str(a) for a in (argv or [])))
            if _hits:
                rec["deident_leak"] = _hits
        except Exception as _e:
            rec["deident_leak_error"] = f"{type(_e).__name__}: {_e}"
        audit(run.name, rec)
        try:
            send(s, b"X", json.dumps({"code": code}).encode())
        except OSError:
            pass


class Out:
    """Writer to the agent.

    EXPT_2 de-identification: structured responses and error text are rewritten
    real -> neutral on the way out (deident.outbound). Raw payloads are NOT:
    rewriting arbitrary bytes would corrupt a .cs dataset or a PNG, and a chunk
    boundary could split a token mid-rewrite anyway. That is safe here because
    raw payloads are file contents, and the pod sandbox binds the data at the
    neutral paths to begin with, so real paths are absent from the agent's
    namespace rather than merely filtered. The acceptance grep is what proves it.
    """

    def __init__(self, s):
        self.s, self.bytes_out, self.bytes_in = s, 0, 0

    def write(self, b: bytes | str, raw: bool = False):
        if isinstance(b, str):
            from . import deident
            b = (b if raw else deident.outbound(b)).encode()
        self.bytes_out += len(b)
        for i in range(0, len(b), 1 << 20):
            send(self.s, b"O", b[i:i + (1 << 20)])

    def err(self, t: str):
        from . import deident
        send(self.s, b"R", deident.outbound(t).encode())

    def json(self, obj):
        from . import deident
        self.write(json.dumps(deident.outbound_obj(obj), indent=1, default=str) + "\n", raw=True)


class UsageError(Exception):
    pass


def read_stdin(s, out: Out, limit: int = 4 << 30) -> bytes:
    buf = bytearray()
    while True:
        m = recv(s)
        if not m or m[0] == b"E":
            break
        if m[0] == b"I":
            buf += m[1]
            out.bytes_in += len(m[1])
            if len(buf) > limit:
                raise Denied("input too large")
    return bytes(buf)


# ── cs ───────────────────────────────────────────────────────────────────────
CS_HELP = """cs: scoped CryoSPARC client. Commands:
  info | workspace-create | list-jobs [preprocessing|own] | job J | job-types | job-spec TYPE
  create TYPE [--title T] [--param k=v]... [--input name=J.output]...      -> prints the new job UID
  set-param J k=v... | connect J input J2.output | disconnect J input [idx] | set-title J TITLE
  queue J | wait J [--timeout S] | kill J | clear J
  log J [--tail N] | log-image J EVENT_ID > f.png | files J [subdir]
  download J relpath [--to-pod PATH] | load-output J output [--slots a,b] [--to-pod PATH.cs]   (default: to stdout)
  external-create [--title T] | external-add-input J TYPE NAME J2.output [--slots a,b]
  external-add-output J TYPE NAME --slots a,b [--passthrough INPUT] | external-save J OUTPUT (--from-pod PATH.cs | < file.cs)
  interact J ACTION [JSON]
"""


def kv(items):
    d = {}
    for it in items or []:
        if "=" not in it:
            raise UsageError(f"expected key=value, got {it!r}")
        k, v = it.split("=", 1)
        try:
            d[k] = json.loads(v)
        except Exception:
            d[k] = v
    return d


def do_cs(run, argv, agent, s, out: Out) -> str:
    if not argv or argv[0] in ("-h", "--help", "help"):
        out.write(CS_HELP)
        return "help"
    op, a = argv[0], argv[1:]
    b = broker_for(run)
    need = lambda n: (_ for _ in ()).throw(UsageError(f"cs {op}: needs {n} argument(s); see cs help")) if len(a) < n else None
    if op == "info":
        out.json(b.info())
    elif op == "workspace-create":
        out.json(b.workspace_create())
    elif op == "list-jobs":
        out.json(b.list_jobs(a[0] if a else None))
    elif op == "job":
        need(1); out.json(b.job(a[0]))
    elif op == "job-types":
        out.json(b.job_types())
    elif op == "job-spec":
        need(1); out.json(b.job_spec(a[0]))
    elif op == "create":
        need(1)
        p = argparse.ArgumentParser(prog="cs create", exit_on_error=False, add_help=False)
        p.add_argument("type"); p.add_argument("--title", default="")
        p.add_argument("--param", action="append"); p.add_argument("--input", action="append")
        try:
            ns = p.parse_args(a)
        except (argparse.ArgumentError, SystemExit) as e:
            raise UsageError(f"cs create: {e}")
        inputs: dict[str, list[str]] = {}
        for it in ns.input or []:
            if "=" not in it:
                raise UsageError("--input expects name=J12.output")
            k, v = it.split("=", 1)
            inputs.setdefault(k, []).append(v)
        uid = b.create_job(ns.type, kv(ns.param), inputs, ns.title, caller=agent)
        out.write(uid + "\n")
        return uid
    elif op == "set-param":
        need(2); [b.set_param(a[0], k, v) for k, v in kv(a[1:]).items()]; out.write("ok\n")
    elif op == "connect":
        need(3); b.connect(a[0], a[1], a[2]); out.write("ok\n")
    elif op == "disconnect":
        need(2); b.disconnect(a[0], a[1], int(a[2]) if len(a) > 2 else None); out.write("ok\n")
    elif op == "set-title":
        need(2); b.set_title(a[0], " ".join(a[1:])); out.write("ok\n")
    elif op == "queue":
        need(1); out.json(b.queue(a[0], a[1] if len(a) > 1 else None))
    elif op == "wait":
        need(1)
        t = int(a[a.index("--timeout") + 1]) if "--timeout" in a else None
        out.write(b.wait(a[0], t) + "\n")
    elif op == "kill":
        need(1); b.kill(a[0]); out.write("ok\n")
    elif op == "clear":
        need(1); b.clear(a[0]); out.write("ok\n")
    elif op == "log":
        need(1); out.write(b.events(a[0], int(a[a.index("--tail") + 1]) if "--tail" in a else 200) + "\n")
    elif op == "log-image":
        need(2); data = b.event_image(a[0], a[1]); out.write(data); return f"{len(data)} bytes"
    elif op == "files":
        need(1); out.write("\n".join(b.list_files(a[0], a[1] if len(a) > 1 else "")) + "\n")
    elif op == "download":
        need(2); data = b.download(a[0], a[1])
        return deliver(run, a, data, out)
    elif op == "load-output":
        need(2)
        slots = a[a.index("--slots") + 1].split(",") if "--slots" in a else None
        data = b.load_output(a[0], a[1], slots)
        return deliver(run, a, data, out)
    elif op == "external-create":
        t = a[a.index("--title") + 1] if "--title" in a else ""
        uid = b.external_create(t, caller=agent); out.write(uid + "\n"); return uid
    elif op == "external-add-input":
        need(4)
        slots = a[a.index("--slots") + 1].split(",") if "--slots" in a else None
        b.external_add_input(a[0], a[1], a[2], a[3], slots); out.write("ok\n")
    elif op == "external-add-output":
        need(3)
        slots = a[a.index("--slots") + 1].split(",") if "--slots" in a else []
        pt = a[a.index("--passthrough") + 1] if "--passthrough" in a else None
        b.external_add_output(a[0], a[1], a[2], slots, pt); out.write("ok\n")
    elif op == "external-save":
        need(2)
        data = from_pod(run, a[a.index("--from-pod") + 1]) if "--from-pod" in a else read_stdin(s, out)
        out.json(b.external_save(a[0], a[1], data))
    elif op == "interact":
        need(2); out.json(b.interact(a[0], a[1], json.loads(a[2]) if len(a) > 2 else {}))
    else:
        raise UsageError(f"cs: unknown command {op!r}\n" + CS_HELP)
    return op


def deliver(run, a, data: bytes, out: Out) -> str:
    """Write bytes to the caller's stdout, or with --to-pod PATH into the run's pod (as the run's own UID)."""
    if "--to-pod" not in a:
        out.write(data); return f"{len(data)} bytes"
    dest = podops.push_dest_ok(run, a[a.index("--to-pod") + 1])
    p = podops.start(run, "fg", [], f"mkdir -p {podops.q(os.path.dirname(dest))} && cat > {podops.q(dest)}", stdin=True)
    _, err = p.communicate(data, timeout=3600)
    if p.returncode:
        raise UsageError(f"could not write {dest} in your pod: {err.decode(errors='replace')[-300:]}")
    out.write(f"wrote {len(data)} bytes to {dest} in your pod\n"); return f"{len(data)} bytes -> pod:{dest}"


def from_pod(run, path: str) -> bytes:
    src = path if path.startswith("/") else os.path.join(run.work_dir, path)
    p = podops.start(run, "fg", broker_for(run).own_job_dirs(), f"cat {podops.q(os.path.normpath(src))}")
    data, err = p.communicate(timeout=3600)
    if p.returncode:
        raise UsageError(f"could not read {src} in your pod: {err.decode(errors='replace')[-300:]}")
    return data


# ── pod ──────────────────────────────────────────────────────────────────────
POD_HELP = """pod: run commands in your pod. Commands:
  pod run 'COMMAND'               run and wait (stdin/stdout pass through); ends if the connection drops
  pod bg NAME 'COMMAND'           start in the background; survives disconnects; log in $WORK_DIR/.pod/jobs/NAME.log
  pod status NAME | pod wait NAME | pod jobs | pod kill NAME
  pod push LOCAL... REMOTE_DIR    copy local files/dirs into your work dir (or /scratch) in the pod
  pod pull REMOTE... LOCAL_DIR    copy files from the pod (anything you can read there) into the run directory
  pod info                        what your pod can see
"""


def do_pod(run, argv, s, out: Out, has_stdin: bool = False) -> tuple[int, str]:
    if not argv or argv[0] in ("-h", "--help", "help"):
        out.write(POD_HELP)
        return 0, "help"
    op, a = argv[0], argv[1:]
    own = broker_for(run).own_job_dirs()
    if op == "info":
        out.json({"pod": "your pod (chosen by the gateway)", "work_dir": run.work_dir, "scratch": "/scratch",
                  "read_only": [f"{R.PROJECT_DIR}/{j}" for j in R.PREPROC_JOBS] + own + [R.RAW_DIR, R.TOOLS_DIR],
                  "gpus": R.GPUS, "network": "none"})
        return 0, "info"
    if op == "run":
        if not a:
            raise UsageError("pod run 'COMMAND'")
        return stream(podops.start(run, "fg", own, " ".join(a), stdin=has_stdin), s, out, pass_stdin=has_stdin)
    if op == "bg":
        if len(a) < 2:
            raise UsageError("pod bg NAME 'COMMAND'")
        return stream(podops.start(run, "bg", own, " ".join(a[1:]), name=a[0]), s, out)
    if op in ("status", "kill"):
        if len(a) != 1:
            raise UsageError(f"pod {op} NAME")
        return stream(podops.start(run, op, own, name=a[0]), s, out)
    if op == "wait":
        # Block (in the gateway, costing the agent nothing) until a `pod bg` job has exited; then exit code + log tail.
        if len(a) != 1 or not podops.NAME_RE.match(a[0]):
            raise UsageError("pod wait NAME")
        while True:
            p = podops.start(run, "status", own, name=a[0])
            o, _ = p.communicate(timeout=300)
            st = o.decode().strip()
            if "running" not in st:
                break
            time.sleep(30)
        logd = f"{run.work_dir}/.pod/jobs"
        cmd = (f"echo '{a[0]}: {st}'; echo -n 'exit code: '; cat {podops.q(logd + '/' + a[0] + '.exit')} 2>/dev/null || echo unknown; "
               f"echo '--- last 20 lines of the log ---'; tail -n 20 {podops.q(logd + '/' + a[0] + '.log')} 2>/dev/null")
        return stream(podops.start(run, "fg", own, cmd), s, out)
    if op == "jobs":
        return stream(podops.start(run, "list", own), s, out)
    if op == "push":
        # client sends a tar stream on stdin; argv = [..., REMOTE_DIR]
        if len(a) < 2:
            raise UsageError("pod push LOCAL... REMOTE_DIR")
        dest = podops.push_dest_ok(run, a[-1])
        cmd = f"mkdir -p {podops.q(dest)} && tar -x --no-same-owner --no-same-permissions -C {podops.q(dest)} -f -"
        return stream(podops.start(run, "fg", own, cmd, stdin=True), s, out, pass_stdin=True)
    if op == "pull":
        if len(a) < 2:
            raise UsageError("pod pull REMOTE... LOCAL_DIR")
        parts = []
        for p in a[:-1]:
            p = os.path.normpath(p if p.startswith("/") else os.path.join(run.work_dir, p))
            parts.append(f"-C {podops.q(os.path.dirname(p) or '/')} {podops.q(os.path.basename(p))}")
        return stream(podops.start(run, "fg", own, f"tar -c -f - {' '.join(parts)}"), s, out)
    raise UsageError(f"pod: unknown command {op!r}\n" + POD_HELP)


def stream(p, s, out: Out, pass_stdin: bool = False) -> tuple[int, str]:
    def pump_err():
        for chunk in iter(lambda: p.stderr.read1(65536), b""):
            out.err(chunk.decode(errors="replace"))
    t = threading.Thread(target=pump_err, daemon=True); t.start()
    if pass_stdin:
        def pump_in():
            try:
                while True:
                    m = recv(s)
                    if not m or m[0] == b"E":
                        break
                    if m[0] == b"I":
                        out.bytes_in += len(m[1]); p.stdin.write(m[1])
            except (BrokenPipeError, OSError):
                pass
            finally:
                try: p.stdin.close()
                except OSError: pass
        ti = threading.Thread(target=pump_in, daemon=True); ti.start()
    elif p.stdin:
        p.stdin.close()
    for chunk in iter(lambda: p.stdout.read1(1 << 20), b""):
        out.write(chunk)
    code = p.wait(); t.join(5)
    return code, f"exit {code}"


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def __init__(self, path, handler, run_name):
        self.run_name = run_name
        super().__init__(str(path), handler)


def serve(path: Path, factory):
    if len(str(path)) > 107:
        raise SystemExit(f"socket path too long: {path}")
    if path.is_socket():
        path.unlink()                    # our own stale socket from a previous gateway process
    srv = factory()
    os.chmod(path, 0o600)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    from . import egress
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", default=R.ALL_RUNS)
    ns = ap.parse_args()
    R.SOCKDIR.mkdir(mode=0o700, exist_ok=True)
    os.chmod(R.SOCKDIR, 0o700)
    for name in ns.runs:
        r = R.run(name)
        serve(r.gw_socket, lambda r=r: Server(r.gw_socket, Handler, r.name))
        serve(r.egress_socket, lambda r=r: egress.Server(r.egress_socket, r.name))
    print(f"gateway listening for {ns.runs} in {R.SOCKDIR}", flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()
