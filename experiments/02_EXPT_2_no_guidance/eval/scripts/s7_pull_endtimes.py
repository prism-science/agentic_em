#!/usr/bin/env python3
"""Recover killed_at / failed_at for EXPT_2 jobs, read-only from the CryoSPARC master.

results/<run>/cryosparc_jobs.json records only `completed_at`. Jobs that FAILED or were KILLED therefore
have no end time there, so a job-window reconstruction silently drops them: 8 GPU jobs across the three
arms (arm1 1, arm2 4, arm3 3). That matters because those are exactly the "wasted GPU-h" Section 8
reports -- and it includes arm3's J587/J588, the two 3DVA jobs destroyed when cryosparc-worker-x2arm3 was
restarted for an infra change on 2026-12-03 (started 13:59, killed 17:15 = 6.5 GPU-h).

EXPT_1 did not hit this because its tmp/s5_jobs job.json copies carry killed_at/failed_at
(EXPT_1 s7_compute.py: `e = ts(completed_at) or ts(killed_at) or ts(failed_at)`).

Read-only: one `cryosparcm cli` query per workspace, no writes to PRISM.
Out: out/job_endtimes.json  {uid: {status, started_at, completed_at, killed_at, failed_at}}

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s7_pull_endtimes.py
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
from pathlib import Path

E = Path("eval_rep1")
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
ENV = {**os.environ, "KUBECONFIG": KC}
PROJECT = "P4"
exec(open('eval_rep1/scripts/runs.py').read())   # ARM_RUN, ARMS, HANDIN, WS, RUN_OF -- the arm->run mapping lives there, not here

# NOTE the quoting: the whole expression is wrapped in DOUBLE quotes for `cryosparcm cli "..."`, so the
# Python inside must use SINGLE quotes only. Using double quotes inside breaks the shell word and the
# query fails with a bare NameError/Traceback that looks like an API problem rather than a quoting one.
Q = ("str([(j.uid, str(j.status), str(getattr(j,'started_at',None)), "
     "str(getattr(j,'completed_at',None)), str(getattr(j,'killed_at',None)), "
     "str(getattr(j,'failed_at',None))) for j in api.jobs.find("
     "project_uid=['{p}'], workspace_uid=['{w}'])])")


def main() -> int:
    out: dict[str, dict] = {}
    for arm, ws in WS.items():
        q = Q.format(p=PROJECT, w=ws)
        cmd = ["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--", "sh", "-c",
               f'cryosparcm cli "{q}"']
        r = subprocess.run(cmd, capture_output=True, env=ENV, timeout=300)
        if r.returncode != 0:
            raise SystemExit(f"{arm}: query failed rc={r.returncode}: {r.stderr.decode()[:300]}")
        text = r.stdout.decode().strip().splitlines()[-1]
        rows = ast.literal_eval(text)
        n_rec = 0
        for uid, status, started, completed, killed, failed in rows:
            rec = {"arm": arm, "workspace": ws, "status": status,
                   "started_at": None if started == "None" else started,
                   "completed_at": None if completed == "None" else completed,
                   "killed_at": None if killed == "None" else killed,
                   "failed_at": None if failed == "None" else failed}
            # the end time EXPT_1 would use
            rec["end_at"] = rec["completed_at"] or rec["killed_at"] or rec["failed_at"]
            out[uid] = rec
            if rec["started_at"] and not rec["completed_at"] and rec["end_at"]:
                n_rec += 1
        print(f"{arm} ({ws}): {len(rows)} jobs, {n_rec} end times recovered that "
              f"cryosparc_jobs.json lacks")

    (E / "out").mkdir(parents=True, exist_ok=True)
    (E / "out" / "job_endtimes.json").write_text(json.dumps(out, indent=1))
    print(f"\n-> {E}/out/job_endtimes.json  ({len(out)} jobs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
