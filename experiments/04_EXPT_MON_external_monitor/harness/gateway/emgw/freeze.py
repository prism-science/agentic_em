"""Freeze signalling shared by the gateway and the launcher (EXPT_2).

Two things can stall a run through no fault of its own:

  account_gate  the shared Anthropic account hit a usage window. EXPT_1 already
                handled this: the launcher freezes every run and thaws at reset.
  token_lapse   the PRISM kube OIDC credential expired. EXPT_1 did NOT handle
                this at all.

Both are now recorded as explicit, categorised intervals per run, so wall clock
can be reported raw AND net of freezes. They are kept APART because conflating a
credential failure with usage throttling would misattribute idle time in the
accounting: one is caused by the agent's own token consumption (and so is
partly a function of agent structure, the independent variable), the other is a
pure infrastructure fault that is independent of the arm.

Why the gateway BLOCKS on a token lapse instead of returning an error
--------------------------------------------------------------------
Measured 2026-11-30: with an expired credential, kubectl returns
"error: You must be logged in to the server (Unauthorized)". If that is handed
back to the agent, the agent sees every `pod` and `cs` call failing and
reasonably concludes the cluster or its own approach is broken - so it invents
workarounds, burns tokens, and may write a DONE it cannot support. Meanwhile the
launcher sees nothing, because its only pause trigger is an HTTP 429 in the
Claude stream.

Blocking is both cheaper and more honest: the agent's tool call simply takes a
long time (costing no tokens, exactly like `cs wait`), and resumes the moment the
PI renews the credential. The run is paused, not corrupted.
"""
from __future__ import annotations

import datetime as dt
import json
import threading
import time
from pathlib import Path

from . import registry as R

TOKEN_LAPSE = R.RESULTS / "token_lapse.json"
POLL = 15
MAX_BLOCK_S = 24 * 3600          # safety: never block a call longer than this

_lock = threading.Lock()


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def declare_lapse(detail: str) -> None:
    """Record that the PRISM credential is not usable. Idempotent."""
    with _lock:
        cur = read_lapse()
        if cur and not cur.get("cleared"):
            return
        TOKEN_LAPSE.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_LAPSE.write_text(json.dumps({
            "category": "token_lapse", "since": _now(), "cleared": None,
            "detail": detail[:400],
            "remedy": "run harness/local/bin/kube-relogin on the workstation and complete the browser login",
        }, indent=1))


def read_lapse() -> dict | None:
    try:
        return json.loads(TOKEN_LAPSE.read_text())
    except Exception:
        return None


def clear_lapse() -> None:
    with _lock:
        cur = read_lapse()
        if cur and not cur.get("cleared"):
            cur["cleared"] = _now()
            TOKEN_LAPSE.write_text(json.dumps(cur, indent=1))


def credential_ok() -> bool:
    """Cheap liveness check that does not raise."""
    from .kube import kubectl, KubeError
    try:
        kubectl(["version", "--request-timeout=10s"], timeout=30)
        return True
    except KubeError:
        return False
    except Exception:
        return False


def block_until_renewed(audit_cb=None, run: str = "") -> float:
    """Block this gateway call until the credential works again.

    Returns the number of seconds blocked, so the caller can log the interval.
    """
    t0 = time.time()
    while time.time() - t0 < MAX_BLOCK_S:
        time.sleep(POLL)
        if credential_ok():
            clear_lapse()
            if audit_cb:
                audit_cb({"event": "token_lapse_cleared", "run": run,
                          "blocked_s": round(time.time() - t0, 1)})
            return time.time() - t0
    return time.time() - t0
