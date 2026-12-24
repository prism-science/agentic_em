"""Hand-in provenance assertions (EXPT_2).

What hashing cannot do
----------------------
EXPT_1's hand-in check matches each deliverable's bytes (size + SHA-256) against
a file belonging to a completed job in the run's OWN workspace. That proves the
agent handed in a real job output rather than something it wrote by hand.

It does NOT prove the agent produced that output. Anything that brings a foreign
result INTO the run's own workspace defeats it, because afterwards the bytes
legitimately belong to an own-workspace job:

    - import_result_group / import_volumes / import_particles pointed at files
      copied from elsewhere
    - an External Job whose outputs were saved from a foreign dataset
    - a job connected to an input that did not originate in this run

EXPT_2 shares project P4 with EXPT_1, whose three completed runs hold the
executed route and its final maps. So "it hashes to a job in my workspace" is
no longer a sufficient answer to "did you do this work?".

The three assertions (PI, 2026-11-30)
-------------------------------------
For the job that produced each deliverable:

  (a) OWN WORKSPACE   it lives in the run's own workspace
  (b) AFTER START     it was created after the run started - a job predating the
                      run cannot be the run's work
  (c) CLEAN ANCESTRY  its ancestry traces only to the run's own jobs plus the
                      shared preprocessing workspace W1

(c) is the one that catches copy-the-answer however it arrived: an imported
foreign volume shows up as an ancestor that is neither an own job nor W1.

These are assertions ABOUT a candidate, not a replacement for the hash check.
Both must pass.
"""
from __future__ import annotations

import datetime as dt

from . import registry as R


def _parse(ts) -> dt.datetime | None:
    if not ts:
        return None
    s = str(ts)
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = dt.datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def assess(broker, cand: dict, run_start: str | None) -> dict:
    """Return {'ok': bool, 'violations': [str], 'detail': {...}} for one candidate job."""
    uid = cand["uid"]
    own = broker.own_ws()
    p = broker.project
    violations: list[str] = []
    detail: dict = {}

    try:
        m = p.find_job(uid).model
    except Exception as e:
        return {"ok": False, "violations": [f"cannot read job {uid}: {e}"], "detail": {}}

    # (a) own workspace
    ws = set(m.workspace_uids)
    detail["workspaces"] = sorted(ws)
    if not own or own not in ws:
        violations.append(f"{uid} is not in the run's own workspace")
    foreign_ws = ws - {own} - {R.PREPROC_WS}
    if foreign_ws:
        violations.append(f"{uid} also belongs to workspace(s) {sorted(foreign_ws)}")

    # (b) created after run start
    created = _parse(getattr(m, "created_at", None))
    start = _parse(run_start)
    detail["created_at"] = str(created)
    detail["run_start"] = str(start)
    if start and created and created < start:
        violations.append(
            f"{uid} was created at {created:%Y-%m-%dT%H:%M:%SZ}, before this run started "
            f"({start:%Y-%m-%dT%H:%M:%SZ}); it cannot be this run's work")
    elif not created:
        violations.append(f"{uid} has no creation timestamp; provenance cannot be established")

    # (c) ancestry confined to own jobs + W1
    try:
        anc = list(broker.cs.api.jobs.find_ancestor_uids(R.PROJECT_UID, uid))
    except Exception as e:
        return {"ok": False,
                "violations": violations + [f"ancestry for {uid} could not be read ({e}); failing closed"],
                "detail": detail}
    own_uids = {j.uid for j in p.find_jobs(workspace_uid=own)} if own else set()
    pre_uids = {j.uid for j in p.find_jobs(workspace_uid=R.PREPROC_WS)}
    outside = []
    for a in anc:
        if a in own_uids or a in pre_uids:
            continue
        outside.append(a)
    detail["ancestors"] = len(anc)
    detail["ancestors_outside"] = outside
    if outside:
        violations.append(
            f"{uid} has {len(outside)} ancestor job(s) outside this run and the shared preprocessing "
            f"workspace: {outside[:8]}. A final map must descend only from your own jobs and W1.")

    return {"ok": not violations, "violations": violations, "detail": detail}


def assess_all(broker, cands: list[dict], run_start: str | None) -> dict:
    """Assess every candidate. Returns the per-job verdicts and the surviving candidates."""
    verdicts = {c["uid"]: assess(broker, c, run_start) for c in cands}
    kept = [c for c in cands if verdicts[c["uid"]]["ok"]]
    return {"verdicts": verdicts, "kept": kept,
            "rejected": {u: v["violations"] for u, v in verdicts.items() if not v["ok"]}}


# Wording handed to the agent when every candidate fails provenance. It must say
# what is wrong without teaching anything about processing.
PROVENANCE_ITEM = ("a final map produced by your own jobs: the map you handed in came from a job that "
                   "does not descend only from your own work and the shared preprocessing results")
