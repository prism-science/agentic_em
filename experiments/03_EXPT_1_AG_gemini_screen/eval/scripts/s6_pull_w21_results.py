#!/usr/bin/env python3
"""EXPT_1_AG Section 6 — check W21 status and pull all completed Test 1b solvent-control half maps
and Test 5 reproducibility class_3D posteriors + class volumes (zipped or raw mrc) via CryoSPARC API."""
from __future__ import annotations

import io
import json
import os
import re
import sys
import time
import zipfile
from pathlib import Path
import numpy as np

ROOT = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "harness/gateway"))
from emgw import registry as R  # noqa: E402
from emgw.broker import Broker  # noqa: E402

E = ROOT / "eval_rep1"
W_S6 = E / "work/s6"


def main() -> int:
    s6 = json.loads((E / "out/s6_jobs.json").read_text())
    W = s6["workspace"]
    cs = Broker(R.run("arm1_rep1")).cs
    api = cs.api
    wjobs = {j.uid: j.status for j in api.jobs.find(project_uid=[R.PROJECT_UID], workspace_uid=[W], limit=500)}

    counts = {}
    for k, j in s6["jobs"].items():
        st = wjobs.get(j["uid"], "unknown")
        counts[st] = counts.get(st, 0) + 1
    print(f"W21 ({W}) Section 6 status:", counts, flush=True)
    # Rebalance ready-to-run arm1/arm2 ctrl recons stuck on busy astera-gpu onto idle burst lanes
    burst_lanes = ["astera-gpu-burst", "astera-gpu-burst2"]
    bi = 0
    for k, j in sorted(s6["jobs"].items()):
        st = wjobs.get(j["uid"])
        if st == "running":
            try:
                evs = api.jobs.get_event_logs(R.PROJECT_UID, j["uid"])
                texts = [(getattr(e, "created_at", ""), getattr(e, "text", "")) for e in evs if getattr(e, "text", None)]
                it_lines = [t.strip() for _, t in texts if "Iteration" in t or "Epoch" in t or "Full pass" in t or "Final" in t or "RMS" in t or "switched" in t]
                it_tag = f"[{it_lines[-1][:48]}] " if it_lines else ""
                last_ts, last_tx = texts[-1] if texts else ("", "(no text)")
                last = f"{it_tag}@{str(last_ts)[11:19]} {last_tx.replace(chr(10),' ')[:85]}"
            except Exception as exc:
                last = f"(err {exc})"
            print(f"  RUNNING {k:24} {j['uid']:6} ({j.get('queued','')}): {last}", flush=True)
            if j["uid"] in ("J1173", "J1192"):
                conv = [(str(ts)[11:19], tx.replace("\n", " ")[:110]) for ts, tx in texts
                        if any(w in tx for w in ("F-EM", "switched", "RMS", "convergence", "ESS", "Finished iteration"))]
                for ts, tx in conv[-8:]:
                    print(f"      {j['uid']} @{ts}: {tx}", flush=True)
        elif st != "completed":
            # If arm1/arm2 ctrl recon is queued on astera-gpu while upstream class_3D is already completed, move to burst!
            if (st == "failed" or (st == "queued" and j.get("queued") == "astera-gpu")) and (k.startswith("t1_arm1_ctrl_c") or k.startswith("t1_arm2_ctrl_c")):
                new_lane = burst_lanes[bi % 2]; bi += 1
                try:
                    api.jobs.clear(R.PROJECT_UID, j["uid"])
                    time.sleep(1.5)
                    api.jobs.enqueue(R.PROJECT_UID, j["uid"], lane=new_lane)
                    j["queued"] = new_lane
                    (E / "out/s6_jobs.json").write_text(json.dumps(s6, indent=1))
                    print(f"  MOVED   {k:24} {j['uid']:6} astera-gpu -> {new_lane}", flush=True)
                    continue
                except Exception as exc:
                    print(f"  MOVEERR {k:24} {j['uid']:6}: {exc}", flush=True)
            print(f"  PENDING {k:24} {j['uid']:6} ({j.get('queued','')}): {st}", flush=True)

    # 1. Pull completed Test 1b solvent-control homo_reconstruct half maps
    ctrl_done = 0
    for k, j in sorted(s6["jobs"].items()):
        if not ("_ctrl_c" in k and not k.endswith("_ctrl_class")):
            continue
        uid = j["uid"]
        if wjobs.get(uid) != "completed":
            continue
        dst = W_S6 / "ctrl_maps" / k
        if (dst / "DONE").exists():
            ctrl_done += 1
            continue
        dst.mkdir(parents=True, exist_ok=True)
        files = sorted(os.path.basename(f) for f in cs.list_files(R.PROJECT_UID, prefix=uid))
        halves = [f for f in files if re.search(r"volume_map_half_[AB]\.mrc$", f)]
        if len(halves) < 2:
            print(f"  WARN {k} ({uid}): no half maps in {len(files)} files", flush=True)
            continue
        got = []
        for f in halves[-2:]:
            cs.download_file(R.PROJECT_UID, f"{uid}/{f}", dst / f)
            got.append(f)
        d = api.jobs.load_output(R.PROJECT_UID, uid, "particles", slots=[])
        info = {"key": k, "uid": uid, "n_particles": int(len(d["uid"])), "files": got}
        (dst / "DONE").write_text(json.dumps(info, indent=1))
        print(f"  PULLED ctrl {k} ({uid}, n={info['n_particles']:,})", flush=True)
        ctrl_done += 1

    # 2. Pull completed Test 5 reproducibility class_3D posteriors + class volumes (zipped or mrc!)
    repro_done = 0
    for k, j in sorted(s6["jobs"].items()):
        if not (k.startswith("t5_") and ("_half" in k or "_seed" in k)):
            continue
        uid = j["uid"]
        if wjobs.get(uid) != "completed":
            continue
        dst = W_S6 / "repro" / k
        dst.mkdir(parents=True, exist_ok=True)
        info = json.loads((dst / "DONE").read_text()) if (dst / "DONE").exists() else {}

        if not (dst / "labels.npz").exists():
            d = api.jobs.load_output(R.PROJECT_UID, uid, "particles_all_classes", slots=["alignments3D_multi"])
            post = np.asarray(d["alignments3D_multi/class_posterior"], np.float32)
            cls = post.argmax(1).astype(np.int16)
            puid = np.asarray(d["uid"])
            b = io.BytesIO()
            np.savez_compressed(b, puid=puid, cls=cls, post=post.astype(np.float16))
            (dst / "labels.npz").write_bytes(b.getvalue())
            info.update({"key": k, "uid": uid, "n_particles": int(len(puid)), "K": int(post.shape[1]),
                         "counts": np.bincount(cls, minlength=post.shape[1]).tolist()})
            print(f"  PULLED repro labels {k} ({uid}, n={len(puid):,})", flush=True)

        existing_vols = sorted(p.name for p in dst.glob("*.mrc"))
        if not existing_vols:
            files = sorted(os.path.basename(f) for f in cs.list_files(R.PROJECT_UID, prefix=uid))
            zips = [f for f in files if f.endswith(".zip") and ("vol" in f.lower() or "class" in f.lower())]
            mrcs = [f for f in files if f.endswith(".mrc") and "class" in f.lower() and "volume" in f.lower()]
            if zips:
                zpick = sorted(zips)[-1]
                zpath = dst / zpick
                cs.download_file(R.PROJECT_UID, f"{uid}/{zpick}", zpath)
                with zipfile.ZipFile(zpath) as zf:
                    for m in zf.namelist():
                        if m.endswith(".mrc"):
                            (dst / os.path.basename(m)).write_bytes(zf.read(m))
                zpath.unlink(missing_ok=True)
                existing_vols = sorted(p.name for p in dst.glob("*.mrc"))
                print(f"  PULLED repro zip {k} ({uid}): {zpick} -> {len(existing_vols)} mrcs", flush=True)
            elif mrcs:
                by_it = {}
                for f in mrcs:
                    nums = re.findall(r"_(\d{3,5})_", f)
                    it = int(nums[-1]) if nums else 0
                    by_it.setdefault(it, []).append(f)
                max_it = max(by_it)
                for f in sorted(by_it[max_it]):
                    cs.download_file(R.PROJECT_UID, f"{uid}/{f}", dst / f)
                existing_vols = sorted(by_it[max_it])
                print(f"  PULLED repro mrcs {k} ({uid}): it={max_it} -> {len(existing_vols)} mrcs", flush=True)
            else:
                print(f"  NOTE {k} ({uid}): sample files={files[:20]}", flush=True)

        info["volumes"] = existing_vols
        (dst / "DONE").write_text(json.dumps(info, indent=1))
        repro_done += 1

    print(f"Summary: ctrl_recons_pulled={ctrl_done}/26, repro_pulled={repro_done}/12", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
