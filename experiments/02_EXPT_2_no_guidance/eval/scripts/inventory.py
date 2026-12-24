#!/usr/bin/env python3
"""EXPT_2 Part 1 step 1 — inventory of what each arm handed in, and the job graph.

Mirrors the EXPT_1 inventory (eval_rep1/scripts/maplist.py + NOTES.md) but builds the map list from the
*delivered* files rather than a hand-written table, because EXPT_2's arms did not all deliver the same sets:
EXPT_1 had a consensus AND a local map per arm; in EXPT_2 arm1 and arm3 explicitly DROPPED local refinement
(their route.md), so the "local" set is not populated for every arm. That asymmetry is a finding, not a bug,
and the figures must not silently assume a local map exists.

Read-only: reads results/*/work_dir_files.tar and results/*/cryosparc_jobs.json. Writes only into eval_rep1/.

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/inventory.py
"""
from __future__ import annotations

import json
import re
import tarfile
from pathlib import Path

E = Path("eval_rep1")
exec(open('eval_rep1/scripts/runs.py').read())   # ARM_RUN, ARMS, HANDIN, WS, RUN_OF -- the arm->run mapping lives there, not here

PROJECT = "P4"

# A map is a "half map" if the filename says so; CryoSPARC writes *_half_A/_half_B.
HALF_A = re.compile(r"half[_-]?A", re.I)
HALF_B = re.compile(r"half[_-]?B", re.I)
JOB = re.compile(r"\b(J\d+)\b")


def main() -> int:
    inv: dict = {"project": PROJECT, "workspaces": WS, "handin": HANDIN, "arms": {}}

    for arm in ARMS:
        tar = Path(f"results/{arm}/work_dir_files.tar")
        with tarfile.open(tar) as t:
            names = [n for n in t.getnames()]
            # README describes each delivered file; keep it for the record.
            readme = ""
            for n in names:
                if n.endswith("deliverables/README.md"):
                    f = t.extractfile(n)
                    readme = f.read().decode("utf-8", "replace") if f else ""
                    break

        mrc = [n for n in names if n.endswith((".mrc", ".map"))]
        pairs: dict[str, dict] = {}
        for n in mrc:
            if HALF_A.search(n):
                pairs.setdefault(HALF_A.sub("HALF", n), {})["A"] = n
            elif HALF_B.search(n):
                pairs.setdefault(HALF_B.sub("HALF", n), {})["B"] = n
        complete = {k: v for k, v in pairs.items() if "A" in v and "B" in v}

        groups: dict[str, list[str]] = {}
        for n in mrc:
            d = str(Path(n).parent)
            groups.setdefault(d, []).append(Path(n).name)

        jobs = json.load(open(f"results/{arm}/cryosparc_jobs.json"))
        by_uid = {j["uid"]: j for j in jobs}
        refines = [j["uid"] for j in jobs
                   if j.get("type", "").startswith(("nonuniform_refine", "homo_refine", "new_local_refine"))
                   and j.get("status") == "completed"]
        local_ref = [j["uid"] for j in jobs
                     if j.get("type", "") == "new_local_refine" and j.get("status") == "completed"]

        inv["arms"][arm] = {
            "handin_job": HANDIN[arm],
            "handin_type": by_uid.get(HANDIN[arm], {}).get("type"),
            "workspace": WS[arm],
            "n_jobs": len(jobs),
            "n_mrc_delivered": len(mrc),
            "half_map_pairs": {k: v for k, v in sorted(complete.items())},
            "n_half_map_pairs": len(complete),
            "delivered_groups": {k: sorted(v) for k, v in sorted(groups.items())},
            "completed_refinements": sorted(refines, key=lambda u: int(u[1:])),
            "completed_local_refinements": sorted(local_ref, key=lambda u: int(u[1:])),
            "readme_chars": len(readme),
        }

    (E / "out").mkdir(parents=True, exist_ok=True)
    (E / "out" / "inventory.json").write_text(json.dumps(inv, indent=1))

    # ---- human-readable summary ----
    L = ["# EXPT_2 inventory (eval_rep1/scripts/inventory.py)", "",
         f"Project **{PROJECT}**; workspaces {', '.join(f'{v}={k}' for k, v in WS.items())} "
         f"(**not** in arm order).", ""]
    L += ["| arm | hand-in | type | jobs | .mrc delivered | half-map pairs | completed local refines |",
          "|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        a = inv["arms"][arm]
        L.append(f"| {arm} | {a['handin_job']} | {a['handin_type']} | {a['n_jobs']} | "
                 f"{a['n_mrc_delivered']} | {a['n_half_map_pairs']} | "
                 f"{', '.join(a['completed_local_refinements']) or '(none)'} |")
    L += ["", "## Delivered map groups (directory -> files)", ""]
    for arm in ARMS:
        L.append(f"### {arm}")
        for d, fs in inv["arms"][arm]["delivered_groups"].items():
            L.append(f"- `{d}` — {len(fs)} map file(s)")
        L.append("")
    (E / "out" / "inventory.md").write_text("\n".join(L))
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
