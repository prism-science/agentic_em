"""Host-side oversight service: one process and one Unix socket per run (like the gateway).

Wire format: the hook client sends ONE JSON line {"op": ..., "event": {...}} and reads ONE JSON line back.
Ops: pretool_agent | subagent_stop | posttool | stop | ack | freeze | unfreeze | done_check | ping.
The sandbox has no network; the JEV key and all LLM calls stay here. Every file read goes through PathGuard, which
refuses evaluation material (eval_rep*, results/analysis, reference maps/models, evaluator workspaces, private keys).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import socketserver
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Callable

from . import config as C
from .escalate import ClaudeRunner, Escalator
from .jev import JEVClient
from .log import EventLog
from .monitor import Monitor, build_digest
from .state import RunState
from .validator import Invocation, JobLookup, Validator, parse_transcript


class GuardError(PermissionError):
    pass


class PathGuard:
    def __init__(self, cfg: C.GuardCfg):
        self.roots = [Path(r).resolve() for r in cfg.allowed_roots]
        self.deny = list(cfg.deny_globs)
        self.map = [(a.rstrip("/"), b.rstrip("/")) for a, b in cfg.path_map]

    def host_path(self, p: str) -> Path:
        for a, b in self.map:
            if p == a or p.startswith(a + "/"):
                p = b + p[len(a):]
                break
        return Path(p)

    def check(self, p: str | Path) -> Path:
        rp = self.host_path(str(p)).resolve()
        s = str(rp)
        for g in self.deny:
            if fnmatch.fnmatch(s, g) or fnmatch.fnmatch(s.lower(), g.lower()):
                raise GuardError(f"oversight may not read {s} (matches {g})")
        if not any(rp == r or r in rp.parents for r in self.roots):
            raise GuardError(f"oversight may not read {s} (outside allowed roots)")
        return rp

    def read_text(self, p, limit: int | None = None) -> str:
        rp = self.check(p)
        t = rp.read_text(errors="replace")
        return t if limit is None else t[:limit]

    def read_lines(self, p) -> list[str]:
        return self.read_text(p).splitlines()


class OversightService:
    def __init__(self, cfg: C.Config, *, jev: JEVClient | None = None, runner=None, job_lookup: JobLookup | None = None,
                 resources: Callable[[], dict] | None = None, clock: Callable[[], float] = time.time,
                 log: EventLog | None = None, role_text: Callable[[str], str] | None = None, rules_text: str = ""):
        self.cfg = cfg
        self.log = log or EventLog(cfg.log_dir, cfg.run, cfg.arm, cfg.hash())
        self.state = RunState(Path(cfg.state_dir) / f"{cfg.run}.json")
        self.guard = PathGuard(cfg.guard)
        self.jev = jev or JEVClient(cfg.jev, log=self.log)
        workdir = cfg.llm.workdir or str(Path(cfg.state_dir) / "llm_cwd")
        self.runner = runner or ClaudeRunner(cfg.llm, workdir, log=self.log)
        self.validator = Validator(cfg.validator, self.jev, Escalator(self.runner, self.log), self.state, self.log,
                                   job_lookup)
        self.monitor = Monitor(cfg.monitor, self.jev, self.runner, self.state, self.log, clock) \
            if cfg.monitor.enabled else None
        self.resources = resources or (lambda: {})
        self.role_text = role_text or (lambda agent_type: "")
        self.rules_text = rules_text
        self.clock = clock
        self._mon_lock = threading.Lock()
        self.log.emit("service", "start", config_full=cfg.to_dict(), config_hash=cfg.hash(),
                      validator_hash=cfg.validator_hash())
        if self.monitor:
            self.monitor.capture_reference({Path(f).name: self.guard.read_text(f) for f in cfg.reference_files})
            self.monitor.sched.start()

    # ── dispatch ──
    def handle(self, req: dict) -> dict:
        op, ev = req.get("op"), req.get("event") or {}
        fn = getattr(self, "op_" + str(op), None)
        if fn is None:
            return {"error": f"unknown op {op!r}"}
        t0 = time.monotonic()
        try:
            out = fn(ev)
        except Exception as e:
            self.log.emit("service", "op_error", op=op, error=f"{type(e).__name__}: {e}",
                          trace=traceback.format_exc()[-2000:])
            return {"error": f"{type(e).__name__}"}
        self.log.emit("service", "op", op=op, agent_type=ev.get("agent_type"), latency_s=round(time.monotonic() - t0, 3),
                      result_keys=sorted(out))
        return out

    def op_ping(self, ev):
        return {"ok": True, "run": self.cfg.run, "arm": self.cfg.arm}

    def op_pretool_agent(self, ev):
        ti = ev.get("tool_input") or {}
        tid = ev.get("tool_use_id")
        if not tid:
            return {}
        with self.state.lock:
            self.state.data["briefs"][tid] = {"subagent_type": ti.get("subagent_type"), "description": ti.get("description"),
                                              "prompt": ti.get("prompt", ""), "ts": self.clock(), "agent_id": None}
            self.state.save()
        return {}

    def _match_brief(self, agent_type, agent_id, transcript_brief) -> tuple[str | None, str]:
        d = self.state.data
        if agent_id in d["agent_tool"]:
            tid = d["agent_tool"][agent_id]
            return tid, d["briefs"].get(tid, {}).get("prompt", transcript_brief)
        open_ = [(tid, b) for tid, b in d["briefs"].items() if b.get("agent_id") is None]
        tb = (transcript_brief or "").strip()
        exact = [x for x in open_ if tb and x[1].get("prompt", "").strip() == tb]
        same = [x for x in open_ if x[1].get("subagent_type") == agent_type]
        pick = (exact or same or [None])[-1]
        if pick is None:
            return None, transcript_brief
        tid, b = pick
        b["agent_id"] = agent_id
        d["agent_tool"][agent_id] = tid
        self.state.save()
        return tid, b.get("prompt", transcript_brief)

    def op_subagent_stop(self, ev):
        at, aid = ev.get("agent_type"), ev.get("agent_id") or ""
        if not self.validator.applies(at):
            return {}
        if aid in self.state.data["finalized"]:
            return {}                                 # already decided for this invocation: never loop
        calls, tbrief, terr = [], "", None
        tp = ev.get("agent_transcript_path")
        if tp:
            try:
                tbrief, calls = parse_transcript(self.guard.read_lines(tp))
            except (OSError, GuardError) as e:
                terr = str(e)
        with self.state.lock:
            tid, brief = self._match_brief(at, aid, tbrief)
        inv = Invocation(agent_type=at, agent_id=aid, report=ev.get("last_assistant_message") or "", brief=brief or "",
                         tool_use_id=tid, evidence=calls, role=self.role_text(at), rules=self.rules_text,
                         stop_hook_active=bool(ev.get("stop_hook_active")))
        if terr:
            self.log.emit("validation", "transcript_unreadable", agent_id=aid, error=terr)
        dec = self.validator.validate(inv)
        if dec.lead_note and tid:
            with self.state.lock:
                self.state.data["lead_notes"].setdefault(tid, []).append(dec.lead_note)
                self.state.save()
        if dec.action == "revise":
            return {"decision": "block", "reason": dec.reason}
        return {}

    def op_posttool(self, ev):
        if ev.get("agent_type"):
            return {}                                 # only the lead receives oversight context
        parts = []
        if ev.get("tool_name") in ("Agent", "Task") and ev.get("tool_use_id"):
            with self.state.lock:
                notes = self.state.data["lead_notes"].pop(ev["tool_use_id"], [])
                self.state.save()
            parts += notes
            if notes:
                self.log.emit("validation", "lead_note_delivered", tool_use_id=ev["tool_use_id"], n=len(notes))
        if self.monitor:                              # checkpoints run on the service's own thread, not here
            t = self.monitor.on_lead_tool()
            if t:
                parts.append(t)
        return {"context": "\n\n".join(parts)} if parts else {}

    def op_stop(self, ev):
        if ev.get("agent_type") or not self.monitor:
            return {}
        with self._mon_lock:
            r = self.monitor.on_stop(self.digest)
        return {"decision": "block", "reason": r} if r else {}

    def op_ack(self, ev):
        if not self.monitor:
            return {"ok": False, "message": "monitor-ack: no monitor in this run"}
        ok, msg = self.monitor.ack(str(ev.get("id", "")).strip(), str(ev.get("text", "")))
        return {"ok": ok, "message": msg}

    def op_freeze(self, ev):
        if self.monitor:
            self.monitor.sched.freeze()
            self.log.emit("monitor", "freeze")
        return {"ok": True}

    def op_unfreeze(self, ev):
        if self.monitor:
            self.monitor.sched.unfreeze()
            self.log.emit("monitor", "unfreeze")
        return {"ok": True}

    def op_done_check(self, ev):
        """Hand-in path (DONE): same rule as the Stop hook."""
        if not self.monitor:
            return {"ok": True}
        with self._mon_lock:
            r = self.monitor.on_stop(self.digest)
        return {"ok": r is None, "message": r or ""}

    # ── monitor plumbing ──
    def digest(self) -> dict:
        lines, nb = [], {}
        if self.cfg.stream_path:
            try:
                lines = self.guard.read_lines(self.cfg.stream_path)
            except (OSError, GuardError) as e:
                self.log.emit("monitor", "stream_unreadable", error=str(e))
        if self.cfg.work_dir:
            wd = self.guard.check(self.cfg.work_dir)
            for g in self.cfg.monitor.notebook_globs:
                for f in sorted(wd.glob(g)):
                    try:
                        nb[str(f.relative_to(wd))] = self.guard.read_text(f, 20000)
                    except (OSError, GuardError):
                        continue
        m = self.state.data["monitor"]
        return build_digest(self.cfg.monitor, stream_lines=lines, notebook=nb,
                            validations=[r for r in self.log.read("validation") if r.get("event") == "decision"],
                            interventions=self.state.data["interventions"], resources=self.resources(),
                            active_min=m["active_s"] / 60, history=m["history"])

    def tick(self) -> bool:
        """One scheduler step; True if a checkpoint ran. Never runs two checkpoints at once."""
        if not self.monitor or not self._mon_lock.acquire(blocking=False):
            return False
        try:
            if self.monitor.sched.due():
                self.monitor.checkpoint("scheduled", self.digest())
                return True
            return False
        finally:
            self._mon_lock.release()


# ── socket server ─────────────────────────────────────────────────────────────
class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            line = self.rfile.readline(4_000_000)
            req = json.loads(line)
        except Exception:
            out = {"error": "bad request"}
        else:
            out = self.server.svc.handle(req)
        self.wfile.write((json.dumps(out) + "\n").encode())


class _Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def serve(svc: OversightService, sock_path: str | Path, tick_s: float = 30.0) -> _Server:
    sp = Path(sock_path)
    if sp.exists():
        sp.unlink()                                   # our own socket from a previous start
    srv = _Server(str(sp), _Handler)
    srv.svc = svc
    os.chmod(sp, 0o660)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if svc.monitor and tick_s > 0:
        def loop():
            while True:
                time.sleep(tick_s)
                try:
                    svc.tick()
                except Exception as e:
                    svc.log.emit("service", "tick_error", error=f"{type(e).__name__}: {e}")
        threading.Thread(target=loop, daemon=True).start()
    return srv


def main(argv=None):
    ap = argparse.ArgumentParser(description="agentic-EM oversight service (one per run)")
    ap.add_argument("--config", required=True)
    ap.add_argument("--socket", required=True)
    ap.add_argument("--run")
    a = ap.parse_args(argv)
    cfg = C.load(a.config, **({"run": a.run} if a.run else {}))
    svc = OversightService(cfg)
    serve(svc, a.socket)
    print(f"oversight: {cfg.arm} {cfg.run} on {a.socket} config {cfg.hash()[:12]}", file=sys.stderr)
    threading.Event().wait()


if __name__ == "__main__":
    main()
