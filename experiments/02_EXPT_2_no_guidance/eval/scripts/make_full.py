#!/usr/bin/env python3
"""EXPT_2 — build the unsharpened full map (hA + hB)/2 for each of the 6 arm maps.

Same rule as EXPT_1 (eval_rep1/NOTES.md "Metrics"): inputs are the half maps, the full map is (h1+h2)/2 with
NO sharpening and NO filtering, treated identically for every map. Some arms also delivered their own
post-processed full maps; those are deliberately NOT used for scoring, because the arms sharpened them
differently (B -60 / -90 / -120, DeepEMhancer, LocScale) and that would confound map quality with the arm's
choice of post-processing.

Writes eval_rep1/maps/<key>/full.mrc. Read-only on everything else.

Run from EXPT_2/:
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


# PRODUCED-TIER keys (PI approved 2026-12-05): maps an arm MADE but did not deliver, which screened
# better than what it did deliver (out/s8_produced.json). They are scored as a SEPARATE set so the
# primary 8-map analysis in Sections 1b/2 stays exactly as reported -- adding them to fullmaps.json
# would silently widen maplist.MAPS from 8 to 11 and re-define every section that reads it.
# arm3 moved rep1 -> rep3 on 2026-12-08: rep1's produced-tier candidates J541/J558 are gone and
# rep3's two tentative sub-states J773/J774 take their place (runs.py SWAP_NOTE 2). arm1_J469 is
# unchanged.
PRODUCED = ["arm3_J773", "arm3_J774", "arm1_J469"]


def main() -> int:
    rec = json.load(open(E / "out" / "maps.json"))
    tier = "produced" if "--produced" in sys.argv[1:] else "primary"
    if tier == "produced":
        rec = {k: v for k, v in rec.items() if k in PRODUCED}
        missing = [k for k in PRODUCED if k not in rec]
        if missing:
            raise SystemExit(f"produced tier: not pulled yet: {missing}")
    else:
        rec = {k: v for k, v in rec.items() if k not in PRODUCED}
    out = {}
    for key, v in rec.items():
        d = E / "maps" / key
        fa = [f for f in v["files"] if re.search(r"half[_-]?A", f, re.I)]
        fb = [f for f in v["files"] if re.search(r"half[_-]?B", f, re.I)]
        # arm3 delivered its J553 halves TWICE, under two names, with different sha256 -- the bytes differ
        # only in the MRC header (verified: max abs diff 0.0, corr 1.0, same shape/voxel). Prefer the
        # CryoSPARC-native name so all three arms are scored on the same kind of file, but VERIFY the
        # duplicates really are the same data instead of assuming it.
        def pick(cands: list[str], which: str) -> str:
            if len(cands) == 1:
                return cands[0]
            native = [c for c in cands if "_volume_map_half_" in c]
            if len(native) != 1:
                raise SystemExit(f"{key}: cannot choose half {which} among {cands}")
            ref = None
            for c in cands:
                with mrcfile.open(d / c, permissive=True) as m:
                    arr = m.data.astype(np.float32)
                if ref is None:
                    ref = arr
                elif arr.shape != ref.shape or not np.array_equal(arr, ref):
                    raise SystemExit(f"{key}: duplicate half {which} files are NOT the same data: {cands}")
            print(f"   {key}: {len(cands)} copies of half {which}, data identical -> {native[0]}")
            return native[0]

        if not fa or not fb:
            raise SystemExit(f"{key}: missing a half map, got A={fa} B={fb}")
        fa = [pick(fa, "A")]
        fb = [pick(fb, "B")]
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
