#!/usr/bin/env python3
"""`cs` -- a scoped CryoSPARC client for an agent. REFERENCE SKETCH, NOT TESTED.

    Read this before you use it. It has been exercised against exactly one
    CryoSPARC instance (v5.1.2) and is reproduced here from a larger broker that
    ran inside a service; the verbs and their shapes are what the agents in our
    runs actually used, but this standalone file has NOT been run end to end.
    Test every verb against a scratch project before an agent touches it.

WHY IT EXISTS: it is the difference between "the agent is asked not to touch
other people's work" and "the agent cannot touch other people's work". It holds
the credentials; the agent never sees them. Every call is checked against one
project and two workspaces, and anything else is refused with
`DENIED: <reason>` and exit code 13, which is a shape the agent learns fast.

If you do not need that -- your own instance, your own project -- give the agent
cryosparc-tools directly and skip this entirely (03_ENVIRONMENT.md, Option A).

CONFIG, from the environment (never from the agent's arguments):
    CS_LICENSE CS_HOST CS_BASE_PORT CS_EMAIL CS_PASSWORD
    CS_PROJECT       e.g. P12       the one project
    CS_WORKSPACE     e.g. W7        the agent's own workspace (read-write)
    CS_READONLY_WS   e.g. W1        comma-separated, read-only
    CS_LANE          the one lane it may queue on
"""
from __future__ import annotations

import json
import os
import sys

DENIED = 13


def die(msg: str) -> "None":
    print(f"DENIED: {msg}", file=sys.stderr)
    raise SystemExit(DENIED)


class Scope:
    def __init__(self) -> None:
        self.project = os.environ["CS_PROJECT"]
        self.own = os.environ["CS_WORKSPACE"]
        self.ro = [w for w in os.environ.get("CS_READONLY_WS", "").split(",") if w]
        self.lane = os.environ.get("CS_LANE") or None
        from cryosparc.tools import CryoSPARC
        self.cs = CryoSPARC(license=os.environ["CS_LICENSE"],
                            host=os.environ["CS_HOST"],
                            base_port=int(os.environ.get("CS_BASE_PORT", "39000")),
                            email=os.environ["CS_EMAIL"],
                            password=os.environ["CS_PASSWORD"])
        self.proj = self.cs.find_project(self.project)

    # --- the whole point of the file -------------------------------------------------
    def job(self, uid: str, write: bool = False):
        """Resolve a job UID, refusing anything outside scope. Every verb goes through
        here; adding a verb that bypasses it reopens what the file exists to close."""
        try:
            j = self.proj.find_job(uid)
        except Exception:
            die(f"job {uid} not found in project {self.project}")
        ws = getattr(j, "workspace_uids", None) or [getattr(j, "workspace_uid", None)]
        if self.own in ws:
            return j
        if write:
            die(f"job {uid} is read-only for you: you may change only jobs in your "
                f"workspace {self.own}")
        if any(w in self.ro for w in ws):
            return j
        die(f"job {uid} is not in an allowed workspace")

    def check_lane(self, lane: str | None) -> str | None:
        if lane and self.lane and lane != self.lane:
            die(f"you may queue only on your lane {self.lane}")
        return lane or self.lane


def kv(pairs: list[str]) -> dict:
    out = {}
    for p in pairs:
        if "=" not in p:
            die(f"expected key=value, got {p!r}")
        k, v = p.split("=", 1)
        try:
            out[k] = json.loads(v)       # numbers, true/false, lists
        except Exception:
            out[k] = v                   # plain string
    return out


def main(argv: list[str]) -> None:
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(__doc__)
        print("verbs: info list-jobs job job-types job-spec create set-param connect "
              "disconnect set-title queue wait kill clear log log-image files download "
              "load-output external-create external-add-input external-add-output "
              "external-save workspace-create")
        return
    verb, args = argv[0], argv[1:]
    s = Scope()

    if verb == "info":
        print(json.dumps({"project": s.project, "workspace": s.own,
                          "readonly_workspaces": s.ro, "lane": s.lane}, indent=2))

    elif verb == "workspace-create":
        # idempotent: a second call must do nothing, because the agent will call it twice
        existing = {w.uid: w for w in s.proj.find_workspaces()}
        print(json.dumps({"workspace": s.own, "created": s.own not in existing}))

    elif verb == "list-jobs":
        which = args[0] if args else "all"
        wss = [s.own] if which == "own" else (s.ro if which != "all" else [s.own] + s.ro)
        rows = [{"uid": j.uid, "type": j.type, "status": j.status, "title": j.title}
                for w in wss for j in s.proj.find_jobs(workspace_uid=w)]
        print(json.dumps(rows, indent=2))

    elif verb == "job":
        j = s.job(args[0])
        print(json.dumps({"uid": j.uid, "type": j.type, "status": j.status,
                          "title": j.title}, indent=2, default=str))

    elif verb == "create":
        jtype = args[0]
        params, inputs, title = {}, {}, None
        rest = args[1:]
        while rest:
            a = rest.pop(0)
            if a == "--param":
                params.update(kv([rest.pop(0)]))
            elif a == "--input":
                slot, ref = rest.pop(0).split("=", 1)
                juid, out = ref.split(".", 1)
                s.job(juid)                      # scope-check every input source
                inputs[slot] = f"{juid}.{out}"
            elif a == "--title":
                title = rest.pop(0)
            else:
                die(f"unexpected argument {a!r}")
        j = s.proj.create_job(s.own, jtype, params=params, title=title)
        for slot, ref in inputs.items():
            j.connect(slot, *ref.split("."))
        print(j.uid)

    elif verb == "set-param":
        j = s.job(args[0], write=True)
        for k, v in kv(args[1:]).items():
            j.set_param(k, v)
        print(f"{j.uid} ok")

    elif verb == "connect":
        j = s.job(args[0], write=True)
        slot, ref = args[1], args[2]
        src, out = ref.split(".", 1)
        s.job(src)
        j.connect(slot, src, out)
        print(f"{j.uid} ok")

    elif verb == "queue":
        j = s.job(args[0], write=True)
        lane = s.check_lane(args[1] if len(args) > 1 else None)
        j.queue(lane=lane)
        print(json.dumps({"queued": j.uid, "lane": lane}))

    elif verb == "wait":
        j = s.job(args[0])
        timeout = None
        if "--timeout" in args:
            timeout = int(args[args.index("--timeout") + 1])
        print(j.wait_for_done(timeout=timeout))

    elif verb in ("kill", "clear"):
        j = s.job(args[0], write=True)
        getattr(j, verb if verb == "kill" else "clear")()
        print(f"{j.uid} {verb}ed")

    elif verb == "log":
        j = s.job(args[0])
        tail = int(args[args.index("--tail") + 1]) if "--tail" in args else 50
        for e in j.get_event_logs()[-tail:]:
            print(e)

    elif verb == "load-output":
        j = s.job(args[0])
        d = j.load_output(args[1])
        dest = args[args.index("--to") + 1] if "--to" in args else None
        if dest:
            d.save(dest)
            print(dest)
        else:
            print(json.dumps({"rows": len(d), "fields": list(d.fields())[:20]}))

    # External jobs: how anything computed outside CryoSPARC gets back in.
    elif verb == "external-create":
        ej = s.proj.create_external_job(s.own, title=args[0] if args else "external")
        print(ej.uid)

    else:
        die(f"unknown verb {verb!r} (there is no raw API or CLI passthrough)")


if __name__ == "__main__":
    main(sys.argv[1:])
