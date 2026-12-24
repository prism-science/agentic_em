#!/usr/bin/env python3
"""Build unsharpened full maps (h1 + h2)/2 for published EMD-24896 and all EXPT_MON/e2x maps."""
from __future__ import annotations

import json
from pathlib import Path
import mrcfile
import numpy as np

E = Path("<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1")
REF = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG/reference")


def make_avg(h1: Path, h2: Path, dst: Path) -> tuple[list[int], float]:
    with mrcfile.open(h1, permissive=True) as ma, mrcfile.open(h2, permissive=True) as mb:
        A = ma.data.astype(np.float32)
        B = mb.data.astype(np.float32)
        if A.shape != B.shape:
            raise SystemExit(f"Shape mismatch: {h1} {A.shape} vs {h2} {B.shape}")
        vox = float(ma.voxel_size.x)
        if not dst.exists():
            with mrcfile.new(dst, overwrite=True) as mo:
                mo.set_data((A + B) / 2.0)
                mo.voxel_size = ma.voxel_size
                mo.header.origin = ma.header.origin
        return list(A.shape), vox


def main():
    pub_dst = E / "maps/published/full.mrc"
    sh, vox = make_avg(REF / "emd_24896_half_map_1.map", REF / "emd_24896_half_map_2.map", pub_dst)
    print(f"published        box {sh[0]:4d} {vox:.4f} A/px -> {pub_dst}", flush=True)

    man = json.loads((E / "out/maps_manifest.json").read_text())
    out = {}
    for key, v in man.items():
        sh, vox = make_avg(Path(v["h1"]), Path(v["h2"]), Path(v["full"]))
        out[key] = {
            "set": v["set"],
            "arm": v["arm"],
            "job": v["job"],
            "h1": v["h1"],
            "h2": v["h2"],
            "full": v["full"],
            "shape": sh,
            "voxel_A": round(vox, 4),
            "box_A": round(vox * sh[0], 1),
        }
        print(f"{key:16s} {v['set']:9s} {v['job']:16s} box {sh[0]:4d} {vox:.4f} A/px ({out[key]['box_A']} A)", flush=True)
    (E / "out/fullmaps.json").write_text(json.dumps(out, indent=1))
    print(f"WROTE {E/'out/fullmaps.json'} ({len(out)} maps)")


if __name__ == "__main__":
    main()
