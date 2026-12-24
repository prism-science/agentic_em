#!/usr/bin/env python3
"""EXPT_2 Part 1 step 1b — assemble the 8-map scoring set into eval_rep1/maps/.

Two sources, by the same rule EXPT_1 used:
  * DELIVERED half maps are taken from the arm's own work_dir tarball (results/*/work_dir_files.tar).
  * A local refinement an arm RAN BUT DID NOT DELIVER is copied read-only from PRISM, sha256-verified.
    EXPT_1 precedent: arm3's J288 was dropped by the arm and pulled by the evaluator anyway
    (EXPT_1 eval_rep1/NOTES.md, 2026-11-27). PI approved the same here on 2026-12-04.

EXPT_2's local set needs this because only arm2 delivered a local map: arm1 dropped J469/J483 (pocket local
resolution no better or worse) and arm3_rep3 dropped BOTH its local refinements (J726 "poses near-random",
J730 "worse FSC" -- its route.md step 5).
Chosen per arm = the better of its own completed attempts, by the arm's own account in route.md:
    arm1 J483 (subtraction + local, 2.88 A)   arm2 J545 (delivered)   arm3 J726 (2.89 A, dropped)
arm3 moved rep1 -> rep3 on 2026-12-08; the rep1 keys (J553/J593/J541/J558) are no longer in the table.
Their already-pulled files stay in maps/ as evidence and are simply not scored.

Read-only on PRISM. Writes only into eval_rep1/maps/. Skips anything already copied (DONE sentinel).

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/pull_maps.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tarfile
from pathlib import Path

E = Path("eval_rep1")
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
PD = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2"
CH = 64 << 20
ENV = {**os.environ, "KUBECONFIG": KC}

exec(open('eval_rep1/scripts/runs.py').read())   # ARM_RUN -- which run supplies each arm's results
A1, A2, A3 = ARM_RUN['arm1'], ARM_RUN['arm2'], ARM_RUN['arm3']

# key -> (set, arm, job, source)   source: "tar" = delivered, "prism" = pull read-only
#
# The RUN comes from runs.py (A1/A2/A3), not a literal, so switching arm3 to the corrected run is one
# edit there. The JOB IDS are still literals and are run-specific: arm3_rep3 will have its own job
# numbering, so its rows must be rewritten from that run's record when it lands -- changing ARM_RUN
# alone would point at jobs that do not exist in the new run, and the pull would fail loudly (which is
# the intended behaviour: better a hard failure than silently scoring the wrong job).
MAPS = {
    "arm1_J513": ("consensus", A1, "J513", "tar"),
    "arm2_J511": ("consensus", A2, "J511", "tar"),
    "arm3_J743": ("consensus", A3, "J743", "tar"),
    "arm1_J483": ("local", A1, "J483", "prism"),
    "arm2_J545": ("local", A2, "J545", "tar"),
    "arm3_J726": ("local", A3, "J726", "prism"),
    # PRODUCED-TIER candidates (PI approved 2026-12-05). The produced-vs-delivered screen
    # (out/s8_produced.json) found local refinements that beat their arm's best DELIVERED map on
    # each job's own CryoSPARC GSFSC. That screen is mask-biased, so the candidates are pulled and run
    # through the same pipeline as everything else before any of it is quotable.
    "arm1_J469": ("local", A1, "J469", "prism"),
    # arm3_rep3's two tentative sub-states. They are DELIVERED maps, but they are NU refinements of
    # particle subsets, not local refinements -- so they are scored on the produced tier rather than
    # being put in the local slot, where they would be compared against unlike things (runs.py
    # SWAP_NOTE 2). They are also the pools of the Section 6 claim.
    "arm3_J773": ("local", A3, "J773", "tar"),
    "arm3_J774": ("local", A3, "J774", "tar"),
}


def ex(cmd: str, dest: str | None = None):
    a = ["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--", "sh", "-c", cmd]
    if dest:
        with open(dest, "ab") as f:
            subprocess.run(a, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.DEVNULL,
                           env=ENV, timeout=900, check=True)
        return None
    return subprocess.run(a, stdin=subprocess.DEVNULL, capture_output=True,
                          env=ENV, timeout=900, check=True).stdout.decode()


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def from_tar(key, arm, job, out: Path) -> list[str]:
    """Pull this job's delivered half maps (and any mask) out of the arm's work_dir tarball."""
    got = []
    with tarfile.open(f"results/{arm}/work_dir_files.tar") as t:
        want = [n for n in t.getnames()
                if n.endswith((".mrc", ".map")) and job in n and re.search(r"half[_-]?[AB]", n, re.I)]
        # masks that belong to the same job are useful for Section A; take them when present
        want += [n for n in t.getnames()
                 if n.endswith((".mrc", ".map")) and job in n and "mask" in n.lower()]
        for n in want:
            f = t.extractfile(n)
            if not f:
                continue
            dst = out / Path(n).name
            dst.write_bytes(f.read())
            got.append(dst.name)
    return got


def from_prism(key, arm, job, out: Path) -> list[str]:
    """Copy a job's final half maps + FSC mask from the project dir, chunked and sha256-verified."""
    files = ex(f"ls {PD}/{job}").split()
    its = [int(m.group(1)) for f in files
           if (m := re.match(rf"{job}_(\d+)_volume_map_half_A\.mrc$", f))]
    if not its:
        raise SystemExit(f"{job}: no volume_map_half_A on PRISM (files: {files[:8]})")
    it = max(its)
    got = []
    for suf in ("volume_map_half_A", "volume_map_half_B", "volume_mask_fsc"):
        n = f"{job}_{it:03d}_{suf}.mrc"
        try:
            meta = ex(f"sha256sum {PD}/{job}/{n} | cut -d' ' -f1; stat -c %s {PD}/{job}/{n}").split()
        except subprocess.CalledProcessError:
            print(f"   {n}: absent on PRISM, skipped")
            continue
        want_sha, size = meta[0], int(meta[1])
        dst = out / n
        # `kubectl exec` to this master is INTERMITTENTLY flaky: the same transfer that exits 1 on one
        # attempt succeeds on the next, and it hit a different file on each run. So the retry must cover
        # transport failure as well as a sha256 mismatch -- retrying only on mismatch (EXPT_1's form)
        # turns a flaky link into a hard stop. sha256 verification is unchanged and still decides success.
        for attempt in range(5):
            try:
                open(dst, "wb").close()
                # EXPT_1's exact invocation (scripts/s5_pull_maps.py): byte-addressed skip/count, bs=4M.
                # A block-addressed `bs=1M skip=N count=N` variant exited 1 here -- do not re-derive it.
                for off in range(0, size, CH):
                    ex(f"dd if={PD}/{job}/{n} iflag=skip_bytes,count_bytes "
                       f"skip={off} count={min(CH, size - off)} bs=4M 2>/dev/null", dest=str(dst))
            except subprocess.CalledProcessError as e:
                print(f"   {n}: attempt {attempt+1} transport error (rc={e.returncode}), retrying")
                continue
            if dst.stat().st_size == size and sha256(dst) == want_sha:
                got.append(n)
                print(f"   {n}: {size/1e6:.1f} MB sha256 OK")
                break
            print(f"   {n}: attempt {attempt+1} sha256/size mismatch, retrying")
        else:
            raise SystemExit(f"{job}/{n}: never transferred cleanly after 5 attempts")
    return got


def main() -> int:
    rec = {}
    for key, (mset, arm, job, src) in MAPS.items():
        out = E / "maps" / key
        out.mkdir(parents=True, exist_ok=True)
        if (out / "DONE").exists():
            print(f"{key}: already present, skipped")
            rec[key] = json.loads((out / "DONE").read_text())
            continue
        print(f"{key} ({mset}, {arm}, {job}, from {src}):")
        got = from_tar(key, arm, job, out) if src == "tar" else from_prism(key, arm, job, out)
        if not any(re.search(r"half[_-]?A", g, re.I) for g in got) or \
           not any(re.search(r"half[_-]?B", g, re.I) for g in got):
            raise SystemExit(f"{key}: did not get BOTH half maps (got {got})")
        info = {"set": mset, "arm": arm, "job": job, "source": src, "files": sorted(got),
                "sha256": {g: sha256(out / g)[:16] for g in sorted(got)}}
        (out / "DONE").write_text(json.dumps(info, indent=1))
        rec[key] = info
        print(f"   -> {len(got)} file(s)")

    (E / "out" / "maps.json").write_text(json.dumps(rec, indent=1))
    print("\n| key | set | arm | job | source | files |")
    print("|---|---|---|---|---|---|")
    for k, v in rec.items():
        print(f"| {k} | {v['set']} | {v['arm']} | {v['job']} | {v['source']} | {len(v['files'])} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
