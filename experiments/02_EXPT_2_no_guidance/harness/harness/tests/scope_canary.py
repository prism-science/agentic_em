"""Canary for the specialist-scope first-use binding (spec/08, fix dated 2026-12-04).

WHY: the fix was written into emgw/scope.py on 2026-12-04 20:24, but the EXPT_2 gateway had been running
since 2026-12-01 13:32 and Python imports at startup, so the fix was NEVER LOADED. arm3_rep1 AND
arm3_rep2 both ran the pre-fix code: a numbered roster slot (job-expert-NN) was refused as "unknown job
expert", and arm3 routed 93 % / 89 % of its job creates through the exempt `new-job-expert`.

This canary is pure logic -- it touches no pod, no CryoSPARC, no network. Run it against the code on
disk before restarting the gateway, and again after, so "the fix is live" is a check and not a belief.

Run from EXPT_2/:
    harness/.venv/bin/python harness/tests/scope_canary.py      (or EXPT_1's venv; same deps)
Exit 0 = all checks pass.
"""
from __future__ import annotations

import pathlib
import sys
import tempfile
import types

HERE = pathlib.Path(__file__).resolve().parents[1] / "gateway"
sys.path.insert(0, str(HERE))

from emgw import registry as R  # noqa: E402

# keep every binding this canary writes out of the real logs/ tree
_TMP = tempfile.mkdtemp(prefix="scope_canary_")
R.LOGS = pathlib.Path(_TMP)

from emgw import scope  # noqa: E402
from emgw.broker import Denied  # noqa: E402

RUN = types.SimpleNamespace(name="scope_canary", arm="arm3")
fails: list[str] = []


def ok(label: str, caller: str, jtype: str) -> None:
    try:
        scope.check_create(RUN, caller, jtype)
        print(f"  PASS  {label}")
    except Denied as e:
        fails.append(label)
        print(f"  FAIL  {label}: unexpectedly DENIED -- {e}")


def denied(label: str, caller: str, jtype: str) -> None:
    try:
        scope.check_create(RUN, caller, jtype)
        fails.append(label)
        print(f"  FAIL  {label}: unexpectedly ALLOWED")
    except Denied:
        print(f"  PASS  {label}")


print("pre-fix code refuses a numbered slot outright; the fix binds it on first use.\n")
print("neutral roster slot (the behaviour that was broken):")
ok("job-expert-07 first create (class_3D) binds the slot", "job-expert-07", "class_3D")
ok("job-expert-07 may create its bound type again", "job-expert-07", "class_3D")
denied("job-expert-07 may NOT create another specialist's type", "job-expert-07", "nonuniform_refine_new")
ok("job-expert-07 may always create helpers (import_volumes)", "job-expert-07", "import_volumes")
ok("a DIFFERENT slot binds its own type independently", "job-expert-08", "new_local_refine")
denied("job-expert-08 is held to ITS binding, not 07's", "job-expert-08", "class_3D")

print("\nnamed roster slot (EXPT_1 style, must be unchanged):")
ok("job-local-refinement may create new_local_refine", "job-local-refinement", "new_local_refine")
denied("job-local-refinement may NOT create class_3D", "job-local-refinement", "class_3D")

print("\nexempt callers (deliberately left open, PI 2026-12-05 -- measured, not closed):")
ok("new-job-expert is exempt", "new-job-expert", "class_3D")
ok("the lead is exempt", None, "class_3D")

print("\ninstrumentation:")
u = pathlib.Path(_TMP) / "unscoped_creates" / "scope_canary.jsonl"
n = len(u.read_text().splitlines()) if u.exists() else 0
if n >= 2:
    print(f"  PASS  unscoped creates recorded ({n} lines)")
else:
    fails.append("unscoped_creates")
    print(f"  FAIL  unscoped creates not recorded (got {n} lines)")

b = pathlib.Path(_TMP) / "scope_bindings" / "scope_canary.json"
if b.exists() and "job-expert-07" in b.read_text():
    print("  PASS  slot bindings persisted")
else:
    fails.append("scope_bindings")
    print("  FAIL  slot bindings not persisted")

print()
if fails:
    print(f"CANARY FAILED: {len(fails)} check(s) -- {', '.join(fails)}")
    print("The gateway is running PRE-FIX scope code, or the fix regressed.")
    sys.exit(1)
print("CANARY PASSED: first-use binding is in the code on disk.")
sys.exit(0)
