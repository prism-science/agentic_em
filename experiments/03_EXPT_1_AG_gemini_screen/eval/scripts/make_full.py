#!/usr/bin/env python3
"""EXPT_1_AG — build the unsharpened full map (hA + hB)/2 for each arm map AND the published reference.

Same rule as EXPT_1 / EXPT_2: inputs are raw half maps, full map is (h1+h2)/2 with NO sharpening
and NO filtering, treated identically for every map including EMD-24896.

Writes:
  - eval_rep1/maps/published/full.mrc
  - eval_rep1/maps/<key>/full.mrc
  - eval_rep1/out/fullmaps.json  (or sp_fullmaps.json with --produced)

Run from EXPT_1_AG/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/make_full.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import mrcfile
import numpy as np

E = Path("eval_rep1")
PRODUCED: list[str] = []


def build_published() -> None:
    dst = E / "maps" / "published" / "full.mrc"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    h1 = Path("reference/emd_24896_half_map_1.map")
    h2 = Path("reference/emd_24896_half_map_2.map")
    with mrcfile.open(h1, permissive=True) as ma, mrcfile.open(h2, permissive=True) as mb:
        A = ma.data.astype(np.float32)
        B = mb.data.astype(np.float32)
        full = (A + B) / 2.0
        vox = float(ma.voxel_size.x)
        with mrcfile.new(dst, overwrite=True) as mo:
            mo.set_data(full)
            mo.voxel_size = ma.voxel_size
            mo.header.origin = ma.header.origin
    print(f"published    reference EMD-24896 box {A.shape[0]:4d}  {vox:.4f} A/px  -> {dst}")


def main() -> int:
    build_published()
    rec = json.load(open(E / "out" / "maps.json"))
    tier = "produced" if "--produced" in sys.argv[1:] else "primary"
    if tier == "produced":
        rec = {k: v for k, v in rec.items() if k in PRODUCED}
    else:
        rec = {k: v for k, v in rec.items() if k not in PRODUCED}
    out = {}
    for key, v in rec.items():
        d = E / "maps" / key
        fa = [f for f in v["files"] if re.search(r"half[_-]?A", f, re.I)]
        fb = [f for f in v["files"] if re.search(r"half[_-]?B", f, re.I)]
        if len(fa) != 1 or len(fb) != 1:
            raise SystemExit(f"{key}: expected 1 half A and 1 half B, got A={fa} B={fb}")
        with mrcfile.open(d / fa[0], permissive=True) as ma, mrcfile.open(d / fb[0], permissive=True) as mb:
            A = ma.data.astype(np.float32)
            B = mb.data.astype(np.float32)
            if A.shape != B.shape:
                raise SystemExit(f"{key}: half maps differ in shape {A.shape} vs {B.shape}")
            vox = float(ma.voxel_size.x)
            full = (A + B) / 2.0
            dst = d / "full.mrc"
            with mrcfile.new(dst, overwrite=True) as mo:
                mo.set_data(full)
                mo.voxel_size = ma.voxel_size
                mo.header.origin = ma.header.origin
        out[key] = {"set": v["set"], "arm": v["arm"], "job": v["job"], "full": str(dst),
                    "shape": list(A.shape), "voxel_A": round(vox, 4),
                    "box_A": round(vox * A.shape[0], 1)}
        print(f"{key:12} {v['set']:9} {v['job']:6} box {A.shape[0]:4d}  {vox:.4f} A/px  "
              f"({out[key]['box_A']} A)")
    dstf = "fullmaps.json" if tier == "primary" else "sp_fullmaps.json"
    (E / "out" / dstf).write_text(json.dumps(out, indent=1))
    print(f"-> {E}/out/{dstf}  ({len(out)} maps, {tier} tier)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
