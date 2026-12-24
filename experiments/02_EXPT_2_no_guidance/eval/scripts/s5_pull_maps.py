#!/usr/bin/env python3
"""EXPT_2 Section 5 — copy the half maps of every completed evaluator NU job from PRISM, read-only.

Port of EXPT_1 scripts/s5_pull_maps.py, with its transport bug fixed: EXPT_1 retries only on a sha256
mismatch, so an intermittent `kubectl exec` failure (which this master does produce -- the same transfer
exits 1 on one attempt and succeeds on the next) propagates as a hard stop. Here the retry covers
transport failure too; sha256 still decides success, so a flaky link cannot pass as a corrupt file or
vice versa. Uses EXPT_1's byte-addressed dd invocation verbatim -- a block-addressed variant exits 1 here.

Source: out/s5_jobs.json (25 jobs in W14, all completed 2026-12-04).
Out: maps/s5/<key>/ with each job's final half maps + FSC mask, and a DONE sentinel carrying sha256s.

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s5_pull_maps.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "harness/gateway")
from emgw import registry as R          # noqa: E402
from emgw.broker import Broker          # noqa: E402

E = Path("eval_rep1")
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
PD = R.PROJECT_DIR
CH = 64 << 20
ENV = {**os.environ, "KUBECONFIG": KC}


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


def pull(uid: str, out: Path) -> list[str]:
    files = ex(f"ls {PD}/{uid}").split()
    its = [int(m.group(1)) for f in files
           if (m := re.match(rf"{uid}_(\d+)_volume_map_half_A\.mrc$", f))]
    if not its:
        raise SystemExit(f"{uid}: no volume_map_half_A on PRISM")
    it = max(its)
    got = []
    for suf in ("volume_map_half_A", "volume_map_half_B", "volume_mask_fsc"):
        n = f"{uid}_{it:03d}_{suf}.mrc"
        try:
            meta = ex(f"sha256sum {PD}/{uid}/{n} | cut -d' ' -f1; stat -c %s {PD}/{uid}/{n}").split()
        except subprocess.CalledProcessError:
            print(f"   {n}: absent, skipped")
            continue
        want, size = meta[0], int(meta[1])
        dst = out / n
        for attempt in range(5):
            try:
                open(dst, "wb").close()
                for off in range(0, size, CH):
                    ex(f"dd if={PD}/{uid}/{n} iflag=skip_bytes,count_bytes "
                       f"skip={off} count={min(CH, size - off)} bs=4M 2>/dev/null", dest=str(dst))
            except subprocess.CalledProcessError as e:
                print(f"   {n}: attempt {attempt+1} transport error (rc={e.returncode}), retrying")
                continue
            if dst.stat().st_size == size and sha256(dst) == want:
                got.append(n)
                print(f"   {n}: {size/1e6:.1f} MB OK")
                break
            print(f"   {n}: attempt {attempt+1} sha256/size mismatch, retrying")
        else:
            raise SystemExit(f"{uid}/{n}: never transferred cleanly after 5 attempts")
    return got


def main() -> int:
    st = json.loads((E / "out" / "s5_jobs.json").read_text())
    api = Broker(R.run("arm1_rep1")).cs.api
    status = {j.uid: j.status for j in api.jobs.find(project_uid=[R.PROJECT_UID],
                                                     workspace_uid=[st["workspace"]])}
    nus = {k[:-3]: v for k, v in st["jobs"].items() if k.endswith("_nu")}
    rec = {}
    for key, j in sorted(nus.items()):
        uid = j["uid"]
        out = E / "maps" / "s5" / key
        if status.get(uid) != "completed":
            print(f"{key}: {status.get(uid)}, skipped")
            continue
        out.mkdir(parents=True, exist_ok=True)
        if (out / "DONE").exists():
            print(f"{key}: already present")
            rec[key] = json.loads((out / "DONE").read_text())
            continue
        print(f"{key} ({uid}, {j.get('n'):,} particles, {j.get('arm')}):")
        got = pull(uid, out)
        info = {"uid": uid, "arm": j.get("arm"), "n": j.get("n"), "files": sorted(got),
                "sha256": {g: sha256(out / g)[:16] for g in sorted(got)}}
        (out / "DONE").write_text(json.dumps(info, indent=1))
        rec[key] = info
    (E / "out" / "s5_maps.json").write_text(json.dumps(rec, indent=1))
    print(f"\n{len(rec)} job map sets in {E}/maps/s5/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
