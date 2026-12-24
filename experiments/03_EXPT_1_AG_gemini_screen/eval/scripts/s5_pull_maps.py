#!/usr/bin/env python3
"""EXPT_1_AG Section 5 — download completed W21 evaluator NU half maps via CryoSPARC API (no kubectl)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "harness/gateway"))
from emgw import registry as R  # noqa: E402
from emgw.broker import Broker  # noqa: E402

E = ROOT / "eval_rep1"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pull(cs, uid: str, out: Path) -> list[str]:
    files = [os.path.basename(f) for f in cs.list_files(R.PROJECT_UID, prefix=uid)]
    its = [int(m.group(1)) for f in files if (m := re.match(rf"{uid}_(\d+)_volume_map_half_A\.mrc$", f))]
    if not its:
        raise SystemExit(f"{uid}: no volume_map_half_A found in {len(files)} files")
    it = max(its)
    got = []
    for suf in ("volume_map_half_A", "volume_map_half_B", "volume_mask_fsc"):
        n = f"{uid}_{it:03d}_{suf}.mrc"
        if n not in files:
            print(f"   {n}: absent, skipped", flush=True)
            continue
        dst = out / n
        for attempt in range(3):
            try:
                cs.download_file(R.PROJECT_UID, f"{uid}/{n}", dst)
                if dst.stat().st_size > 1_000_000:
                    got.append(n)
                    print(f"   {n}: {dst.stat().st_size / 1e6:.1f} MB OK", flush=True)
                    break
            except Exception as exc:
                print(f"   {n}: attempt {attempt + 1} error ({exc}), retrying", flush=True)
        else:
            raise SystemExit(f"{uid}/{n}: failed after 3 attempts")
    return got


def main() -> int:
    st = json.loads((E / "out/s5_jobs.json").read_text())
    cs = Broker(R.run("arm1_rep1")).cs
    api = cs.api
    status = {j.uid: j.status for j in api.jobs.find(project_uid=[R.PROJECT_UID],
                                                     workspace_uid=[st["workspace"]], limit=500)}
    nus = {k[:-3]: v for k, v in st["jobs"].items() if k.endswith("_nu")}
    rec = {}
    pending = []
    for key, j in sorted(nus.items()):
        uid = j["uid"]
        out = E / "maps/s5" / key
        if status.get(uid) != "completed":
            print(f"{key} ({uid}): {status.get(uid)}, skipped", flush=True)
            pending.append((key, uid, status.get(uid)))
            continue
        out.mkdir(parents=True, exist_ok=True)
        if (out / "DONE").exists():
            print(f"{key}: already present", flush=True)
            rec[key] = json.loads((out / "DONE").read_text())
            continue
        print(f"{key} ({uid}, {j.get('n'):,} particles, {j.get('arm')}):", flush=True)
        got = pull(cs, uid, out)
        info = {"uid": uid, "arm": j.get("arm"), "n": j.get("n"), "files": sorted(got),
                "sha256": {g: sha256(out / g)[:16] for g in sorted(got)}}
        (out / "DONE").write_text(json.dumps(info, indent=1))
        rec[key] = info
    (E / "out/s5_maps.json").write_text(json.dumps(rec, indent=1))
    print(f"\n{len(rec)}/{len(nus)} Section 5 map sets ready; pending: {pending}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
