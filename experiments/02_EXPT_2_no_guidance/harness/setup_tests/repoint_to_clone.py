#!/usr/bin/env python3
"""Repoint EXPT_2 at the cloned project (PI condition 4, 2026-12-01).

Run ONLY after setup_tests/attach_and_verify.py reports the clone identical to
the source. If it reported DRIFT, do not run this: the pre-approved branch is to
stay on P4 with the hardened broker scope.

Changes, all inside EXPT_2/ (EXPT_1 and P4 are never touched):
  config/site.yaml            cryosparc.project_uid, cryosparc.project_dir
  harness/.../deident.py      alias map gains the new project dir
  harness/k8s/pod-scripts/agent-exec   bind whitelist -> new project dir

W1 keeps its uid in the clone, so PREPROC_WS ("W1") and the provenance
reference to it need no change - verified by attach_and_verify, which asserts
the clone contains exactly W1.

Usage:  python3 setup_tests/repoint_to_clone.py P5 [--apply]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEW_DIR = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-x2-c14"
OLD_DIR = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2"


def edits(new_uid: str) -> list[tuple[Path, str, str]]:
    out = []
    site = ROOT / "config" / "site.yaml"
    s = site.read_text()
    s2 = re.sub(r"(^\s*project_uid:\s*)\S+", rf"\g<1>{new_uid}", s, count=1, flags=re.M)
    s2 = s2.replace(OLD_DIR, NEW_DIR)
    out.append((site, s, s2))

    dei = ROOT / "harness" / "gateway" / "emgw" / "deident.py"
    d = dei.read_text()
    if NEW_DIR not in d:
        # Map the new dir to the same neutral alias. The OLD (P4) mapping is kept
        # deliberately: EXPT_2 no longer references P4, but if a P4 path ever did
        # surface it carries the accession, so it must still be masked.
        d2 = d.replace(
            f'    ("{OLD_DIR}", "/project"),',
            f'    ("{NEW_DIR}", "/project"),\n    ("{OLD_DIR}", "/project"),')
        out.append((dei, d, d2))

    ae = ROOT / "harness" / "k8s" / "pod-scripts" / "agent-exec"
    a = ae.read_text()
    out.append((ae, a, a.replace(OLD_DIR, NEW_DIR)))
    return out


def main() -> int:
    if len(sys.argv) < 2 or not re.fullmatch(r"P\d+", sys.argv[1]):
        sys.exit("usage: repoint_to_clone.py <NEW_PROJECT_UID e.g. P5> [--apply]")
    new_uid = sys.argv[1]
    apply = "--apply" in sys.argv
    for path, before, after in edits(new_uid):
        rel = path.relative_to(ROOT)
        if before == after:
            print(f"  (no change) {rel}")
            continue
        n = sum(1 for a, b in zip(before.splitlines(), after.splitlines()) if a != b)
        print(f"  {'APPLY' if apply else 'would change'} {rel}: ~{n} line(s)")
        if apply:
            path.write_text(after)
    if not apply:
        print("\ndry run; re-run with --apply")
    else:
        print(f"\nrepointed to {new_uid} at {NEW_DIR}")
        print("Now re-run: render_runs.py, scope_enumeration.py, and both leakage greps.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
