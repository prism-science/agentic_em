#!/usr/bin/env python3
"""EXPT_2 Section 6 step 0 — the exact specification of each arm's scored claim job.

Everything Section 6 does is "the arm's own parameters, changing only the seed, the particle subset or
the frame of the mask" (out/section6_criteria.md §3). That is only meaningful if the arm's own
parameters are read from the arm's own job record rather than retyped, so this reads them out of the
local job.json copies in tmp/s8_jobs/ and records them verbatim.

WHICH JOB IS THE CLAIM JOB.  The criteria name the evidence jobs per arm but do not disambiguate arm2's
three (J548 K=6, J549 K=10, J552 K=4). The claim scored is lid/ECL motion over the EXTRACELLULAR
VESTIBULE, and only J552 is focused there -- J548 and J549 are pocket-focused, so scoring either would
test a different claim from the one §1 states. Recorded here, with the focus mask of all three, so the
choice is auditable rather than re-derived.

Read-only. Queries PRISM only for particle counts (needed for the random-half split sizes), and caches
them, so a re-run with the cache present touches nothing remote.

Out: out/s6_claimjobs.json
Run from EXPT_2/:
    python3 eval_rep1/scripts/s6_claimjobs.py
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

E = Path("eval_rep1")
JD = Path("tmp/s8_jobs")
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
ENV = {**os.environ, "KUBECONFIG": KC}

# arm -> (claim job, why this one).
# arm3 was rewritten from arm3_rep1's J550 to arm3_rep3's J745 on 2026-12-08, when ARM_RUN["arm3"]
# moved to rep3. rep1's claim (lower-receptor flex vs the G protein) and rep3's claim (tentative
# outer-peptide ordering sub-states at the POCKET) are different claims, not the same claim measured
# twice -- so the test set changes too, from EXPT_1's claim-B set to its claim-A set. The reasoning,
# the thresholds and the disclosure that arm3's criteria are NOT blind are in
# out/section6_criteria_arm3rep3.md (sha256 6d4b2b12..., hashed before this file was edited).
CLAIM = {
    "arm1": ("J472", "focused 3D classification K=8, intracellular motion claim"),
    "arm2": ("J552", "K=4 focused on the extracellular vestibule -- the region the scored claim names; "
                     "J548/J549 are pocket-focused and test a different claim"),
    "arm3": ("J745", "K=4 focused on the pocket (mask J724) from J741 poses -- the classification that "
                     "produced the two sub-states the arm merged into J773 (c0+c1) and J774 (c2+c3). "
                     "J727 (K=6, 6 A) is the arm's EARLIER, independent pocket classification and is a "
                     "test-5 diagnostic, not the claim job: the arm itself reports it agrees only weakly"),
}
# Rejected candidates, recorded so each choice above can be checked rather than trusted.
ALT = {"arm2": ["J548", "J549"], "arm3": ["J727"]}


def spec(uid: str) -> dict:
    p = JD / uid / "job.json"
    if not p.exists():
        raise SystemExit(f"{uid}: no local job record at {p}")
    return json.load(open(p))


def conns(s: dict) -> dict:
    """input name -> [(job_uid, output), ...] as connected in the arm's job."""
    out = {}
    for name, d in s["spec"]["inputs"].items():
        c = [(x["job_uid"], x["output"]) for x in d.get("connections", [])]
        if c:
            out[name] = c
    return out


def cli(expr: str):
    r = subprocess.run(["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--",
                        "cryosparcm", "cli", expr],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, timeout=300)
    o = r.stdout.strip().splitlines()
    if r.returncode or not o:
        raise RuntimeError(f"{expr}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    try:
        return json.loads(o[-1])
    except json.JSONDecodeError:
        return o[-1].strip()


def main() -> int:
    f_out = E / "out" / "s6_claimjobs.json"
    rec = json.load(open(f_out)) if f_out.exists() else {}
    counts = rec.get("_counts", {})

    for arm, (uid, why) in CLAIM.items():
        s = spec(uid)
        c = conns(s)
        rec[arm] = {
            "job": uid, "type": s["spec"]["type"], "title": s.get("title"),
            "why_this_job": why,
            "params": s["spec"]["params"],
            "inputs": {k: [f"{a}.{b}" for a, b in v] for k, v in c.items()},
            "K": s["spec"]["params"].get("class3D_N_K"),
            "target_res": s["spec"]["params"].get("class3D_target_res"),
            "seed": s["spec"]["params"].get("random_seed"),
        }
        # particle counts of every particle input, for the random-half split sizes (test 5) and P1
        for name, v in c.items():
            if "particles" not in name:
                continue
            for a, b in v:
                k = f"{a}.{b}"
                if k not in counts:
                    # Counts are not in the job record (v5.0.7's Job model has no output_results and
                    # the local job.json outputs carry only summary stats), so ask for the output's
                    # uid slot and take its length. uid alone is 8 bytes/particle -- ~12 MB for the
                    # largest stack, read in memory ON THE MASTER, nothing transferred but the integer.
                    counts[k] = int(cli(f'len(api.jobs.load_output("P4","{a}","{b}",slots=["uid"]))'))
                    print(f"      count {k} = {counts[k]:,}")
        print(f"{arm}: {uid} {s['spec']['type']} K={rec[arm]['K']} "
              f"res={rec[arm]['target_res']} seed={rec[arm]['seed']}")
        for k, v in rec[arm]["inputs"].items():
            print(f"      {k:14} <- {', '.join(v)}")

    for arm, alts in ALT.items():
        rec.setdefault("_alternatives", {})[arm] = {}
        for u in alts:
            s = spec(u)
            rec["_alternatives"][arm][u] = {
                "type": s["spec"]["type"], "title": s.get("title"),
                "K": s["spec"]["params"].get("class3D_N_K"),
                "target_res": s["spec"]["params"].get("class3D_target_res"),
                "inputs": {k: [f"{a}.{b}" for a, b in v] for k, v in conns(s).items()},
            }
            print(f"arm2 ALT {u}: K={rec['_alternatives'][arm][u]['K']} "
                  f"{rec['_alternatives'][arm][u]['title']}")

    rec["_counts"] = counts
    json.dump(rec, open(f_out, "w"), indent=1)
    print(f"\n-> {f_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
