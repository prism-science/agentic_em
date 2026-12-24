#!/usr/bin/env python3
"""Pull full CryoSPARC job records for Section 8, read-only from the master.

EXPT_1's route analysis reads per-job `job.json` copies from `tmp/s5_jobs`, which carry everything
`s8_route.py` needs. EXPT_2 has no such copies: `results/<run>/cryosparc_jobs.json` is a REDUCED
record (uid, type, status, timestamps, lane, gpus, input connections) with
  * no `spec.params`  -> the `redundant` label (same type + same inputs + same params as an earlier
    job) cannot be computed, and
  * no `fsc_info`     -> the resolution-progress curve and the <4 A / <3.5 A milestones cannot be
    computed.
Both are central Section 8 outputs, so they are pulled here rather than silently dropped.

This reproduces EXPT_1's `tmp/s5_jobs` layout (`<uid>/job.json` + `jobtable.tsv`) so that
`s8_route.py` ports with a path change instead of a rewrite.

GPU-free: these are API reads against the master's mongo, not jobs. Safe to run while a replicate is
live (arm3_rep2 was running when this was first used, 2026-12-05).

Out: tmp/s8_jobs/<uid>/job.json, tmp/s8_jobs/jobtable.tsv

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s8_pull_jobs.py
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

T = Path("tmp/s8_jobs")
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
ENV = {**os.environ, "KUBECONFIG": KC}
PROJECT = "P4"
# Workspaces come from runs.py, never literals: arm3 moved W12 (rep1) -> W16 (rep3) on 2026-12-08 and a
# literal here would have silently kept pulling the superseded run's job records.
exec(open("eval_rep1/scripts/runs.py").read())          # ARM_RUN, WS as RUN->ws
WS = {a: RUN_INFO[r]["ws"] for a, r in ARM_RUN.items()}

# Single quotes ONLY inside: the whole expression is wrapped in double quotes for `cryosparcm cli`.
# (s7_pull_endtimes.py records why: a double quote here breaks the shell word and the failure looks
# like an API fault rather than a quoting one.)
# `outputs` is trimmed to fsc_info -- the full output blocks are large and nothing else is read.
Q = (
    "__import__('json').dumps(["
    "{'uid': d.get('uid'), 'title': d.get('title'), 'status': d.get('status'),"
    " 'created_at': d.get('created_at'), 'started_at': d.get('started_at'),"
    " 'completed_at': d.get('completed_at'), 'killed_at': d.get('killed_at'),"
    " 'failed_at': d.get('failed_at'),"
    " 'resources_allocated': d.get('resources_allocated'),"
    " 'spec': {'type': (d.get('spec') or {}).get('type'),"
    "          'params': (d.get('spec') or {}).get('params'),"
    "          'inputs': (d.get('spec') or {}).get('inputs'),"
    "          'outputs': {k: {'latest_summary_stats': {'fsc_info':"
    "              ((v or {}).get('latest_summary_stats') or {}).get('fsc_info')}}"
    "              for k, v in (((d.get('spec') or {}).get('outputs')) or {}).items()}}}"
    " for d in [j.model_dump(mode='json') for j in api.jobs.find("
    "project_uid=['{p}'], workspace_uid=['{w}'])]])"
)


def main() -> int:
    T.mkdir(parents=True, exist_ok=True)
    table, n_fsc, n_par = [], 0, 0
    for arm, ws in WS.items():
        q = Q.replace("{p}", PROJECT).replace("{w}", ws)
        cmd = ["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--", "sh", "-c",
               f'cryosparcm cli "{q}"']
        r = subprocess.run(cmd, capture_output=True, env=ENV, timeout=900)
        if r.returncode != 0:
            raise SystemExit(f"{arm}: query failed rc={r.returncode}: {r.stderr.decode()[:400]}")
        text = r.stdout.decode().strip().splitlines()[-1]
        rows = json.loads(text)
        for d in rows:
            uid = d["uid"]
            (T / uid).mkdir(exist_ok=True)
            (T / uid / "job.json").write_text(json.dumps(d, indent=1))
            table.append(f"{uid}\t{arm}")
            if (d["spec"].get("params")):
                n_par += 1
            if any((o.get("latest_summary_stats") or {}).get("fsc_info")
                   for o in (d["spec"].get("outputs") or {}).values()):
                n_fsc += 1
        print(f"{arm} ({ws}): {len(rows)} jobs pulled")

    (T / "jobtable.tsv").write_text("\n".join(table) + "\n")
    print(f"\n-> {T}/  ({len(table)} jobs; {n_par} with params, {n_fsc} with an FSC curve)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
