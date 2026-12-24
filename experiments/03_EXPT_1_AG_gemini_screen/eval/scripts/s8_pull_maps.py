#!/usr/bin/env python3
"""EXPT_1_AG Section 8 — pull remaining progress-curve intermediate half maps via CryoSPARC API."""
from __future__ import annotations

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


def main() -> int:
    d_all = json.loads((E / "out/s8_produced.json").read_text())
    f_idx = E / "out/s8_maps.json"
    rec = json.loads(f_idx.read_text()) if f_idx.exists() else {}

    todo = []
    for arm in ("arm1", "arm2", "arm3"):
        for x in d_all[arm]["all"]:
            uid = x["uid"]
            k = f"{arm}_{uid}"
            dst = E / "maps" / k
            mrc = sorted(q.name for q in dst.glob("*half_*.mrc")) if dst.is_dir() else []
            if len(mrc) >= 2:
                rec[k] = {"arm": arm, "job": uid, "files": mrc, "source": "local/prism"}
            else:
                todo.append((k, arm, uid))

    print(f"{len(todo)} Section 8 curve map(s) to pull: {[t[0] for t in todo]}", flush=True)
    if todo:
        cs = Broker(R.run("arm1_rep1")).cs
        for key, arm, uid in todo:
            files = sorted(os.path.basename(f) for f in cs.list_files(R.PROJECT_UID, prefix=uid))
            halves = [f for f in files if re.search(r"half_[AB]\.mrc$", f)]
            pref = [f for f in halves if "_volume_map_half_" in f] or halves
            if len(pref) < 2:
                print(f"  {key}: no half maps in {uid} (files={len(files)}), skipped", flush=True)
                rec[key] = {"arm": arm, "job": uid, "files": [], "error": "no half maps"}
                continue
            pick = pref[-2:]
            dst = E / "maps" / key
            dst.mkdir(parents=True, exist_ok=True)
            got = []
            for f in pick:
                out = dst / f
                if out.exists() and out.stat().st_size > 1_000_000:
                    print(f"  {key}/{f}: already present ({out.stat().st_size / 1e6:.1f} MB)", flush=True)
                    got.append(f)
                    continue
                for attempt in range(3):
                    try:
                        cs.download_file(R.PROJECT_UID, f"{uid}/{f}", out)
                        if out.stat().st_size > 1_000_000:
                            print(f"  {key}/{f}: {out.stat().st_size / 1e6:.1f} MB OK", flush=True)
                            got.append(f)
                            break
                    except Exception as exc:
                        print(f"  {key}/{f}: attempt {attempt + 1} error ({exc}), retrying", flush=True)
                else:
                    raise SystemExit(f"{key}/{f}: download failed")
            rec[key] = {"arm": arm, "job": uid, "files": got, "source": "prism api (read-only)"}
            f_idx.write_text(json.dumps(rec, indent=1))

    f_idx.write_text(json.dumps(rec, indent=1))
    print(f"WROTE {f_idx} ({len(rec)} entries)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
