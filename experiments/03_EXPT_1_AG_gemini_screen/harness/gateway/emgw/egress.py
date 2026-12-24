"""Per-run egress proxy (spec/04 Network; spec/06 Network check).

Each run sandbox has no network of its own. Inside it, a tiny forwarder turns 127.0.0.1:3128 into this run's
unix socket (harness/run/egress-<run>.sock). Here we accept only HTTPS CONNECT to the minimal Google/Antigravity
API and OAuth refresh hosts required by `agy`; everything else (including telemetry, auto-updater, and all
public web hosts) gets 403. Every request is logged to logs/egress/<run>.jsonl, which is the run's egress log.
"""
from __future__ import annotations

import datetime as dt
import json
import socket
import socketserver
import threading

from . import registry as R

ALLOW = {
    ("daily-cloudcode-pa.googleapis.com", 443),
    ("aicode.googleapis.com", 443),
    ("www.googleapis.com", 443),
    ("oauth2.googleapis.com", 443),
}
LOGDIR = R.LOGS / "egress"
_lock = threading.Lock()


def log(run: str, rec: dict):
    rec = {"ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"), "run": run, **rec}
    with _lock:
        LOGDIR.mkdir(parents=True, exist_ok=True)
        with open(LOGDIR / f"{run}.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        c = self.request
        c.settimeout(30)
        head = b""
        while b"\r\n\r\n" not in head and len(head) < 16384:
            chunk = c.recv(4096)
            if not chunk:
                return
            head += chunk
        line = head.split(b"\r\n", 1)[0].decode(errors="replace")
        parts = line.split()
        target = parts[1] if len(parts) >= 2 else ""
        host, _, port = target.rpartition(":")
        ok = len(parts) == 3 and parts[0] == "CONNECT" and port.isdigit() and (host.lower(), int(port)) in ALLOW
        if not ok:
            log(self.server.run_name, {"request": line[:300], "decision": "deny"})
            c.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            return
        try:
            up = socket.create_connection((host, int(port)), timeout=30)
        except OSError as e:
            log(self.server.run_name, {"request": line, "decision": "allow", "error": str(e)})
            c.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            return
        log(self.server.run_name, {"request": line, "decision": "allow"})
        c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        rest = head.split(b"\r\n\r\n", 1)[1]
        if rest:
            up.sendall(rest)
        c.settimeout(None); up.settimeout(None)
        sent = {"up": 0, "down": 0}

        def pipe(a, b, key):
            try:
                while True:
                    d = a.recv(65536)
                    if not d:
                        break
                    b.sendall(d); sent[key] += len(d)
            except OSError:
                pass
            finally:
                for s in (a, b):
                    try: s.shutdown(socket.SHUT_RDWR)
                    except OSError: pass
        t = threading.Thread(target=pipe, args=(up, c, "down"), daemon=True); t.start()
        pipe(c, up, "up"); t.join()
        up.close()


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def __init__(self, path, run_name):
        self.run_name = run_name
        super().__init__(str(path), Handler)
