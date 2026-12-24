#!/usr/bin/env python3
"""EXPT_1_AG Part 1 step 1b — assemble the primary 6-arm-map scoring set into eval_rep1/maps/.

All six primary maps (consensus whole-complex + receptor-local for arm1, arm2, arm3) were DELIVERED
directly inside each arm's work_dir_files.tar. No PRISM download is needed for the primary set.
If PRODUCED-tier candidates are identified later by s8_produced_vs_delivered.py, they can be added
to MAPS with source="prism" or "tar" as in EXPT_2.

Run from EXPT_1_AG/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/pull_maps.py
"""
from __future__ import annotations

import hashlib
import json
import re
import tarfile
from pathlib import Path

E = Path("eval_rep1")
exec(open("eval_rep1/scripts/runs.py").read())
A1, A2, A3 = ARM_RUN["arm1"], ARM_RUN["arm2"], ARM_RUN["arm3"]

# key -> (set, arm_run, job, source, tar_dir_prefix)
MAPS = {
    "arm1_J899": ("consensus", A1, "J899", "tar", "deliverables/consensus_whole_complex_J899/"),
    "arm2_J1034": ("consensus", A2, "J1034", "tar", "deliverables/consensus_whole_complex/"),
    "arm3_J1039": ("consensus", A3, "J1039", "tar", "deliverables/consensus_whole_complex/"),
    "arm1_J924": ("local", A1, "J924", "tar", "deliverables/receptor_local_consensus_J924/"),
    "arm2_J1038": ("local", A2, "J1038", "tar", "deliverables/receptor_local_consensus/"),
    "arm3_J1047": ("local", A3, "J1047", "tar", "deliverables/consensus_receptor_local/"),
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def from_tar(key: str, arm: str, job: str, prefix: str, out: Path) -> list[str]:
    got = []
    with tarfile.open(RESULTS_DIR / arm / "work_dir_files.tar") as t:
        members = [n for n in t.getnames() if n.startswith(prefix) and n.endswith((".mrc", ".map"))]
        want = [n for n in members if re.search(r"half[_-]?[AB]", n, re.I)]
        want += [n for n in members if "mask" in Path(n).name.lower() and n not in want]
        for n in want:
            f = t.extractfile(n)
            if not f:
                continue
            dst = out / Path(n).name
            dst.write_bytes(f.read())
            got.append(dst.name)
    return got


def main() -> int:
    rec = {}
    for key, (mset, arm, job, src, prefix) in MAPS.items():
        out = E / "maps" / key
        out.mkdir(parents=True, exist_ok=True)
        if (out / "DONE").exists():
            print(f"{key}: already present, skipped")
            rec[key] = json.loads((out / "DONE").read_text())
            continue
        print(f"{key} ({mset}, {arm}, {job}, from {src}:{prefix}):")
        got = from_tar(key, arm, job, prefix, out)
        if not any(re.search(r"half[_-]?A", g, re.I) for g in got) or \
           not any(re.search(r"half[_-]?B", g, re.I) for g in got):
            raise SystemExit(f"{key}: did not get BOTH half maps (got {got})")
        info = {"set": mset, "arm": arm, "job": job, "source": src, "tar_prefix": prefix,
                "files": sorted(got), "sha256": {g: sha256(out / g)[:16] for g in sorted(got)}}
        (out / "DONE").write_text(json.dumps(info, indent=1))
        rec[key] = info
        print(f"   -> {len(got)} file(s): {sorted(got)}")

    (E / "out" / "maps.json").write_text(json.dumps(rec, indent=1))
    print("\n| key | set | arm | job | source | files |")
    print("|---|---|---|---|---|---|")
    for k, v in rec.items():
        print(f"| {k} | {v['set']} | {v['arm']} | {v['job']} | {v['source']} | {len(v['files'])} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
