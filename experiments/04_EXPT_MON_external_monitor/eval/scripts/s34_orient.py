#!/usr/bin/env python3
"""Orientation distribution diagnostics (SCF, side/oblique/top fractions, max-bin/uniform)
matching EXPT_1_AG/eval_rep1/scripts/s34_orient.py exactly."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree

E = "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1"
n_mem = np.array(json.load(open(
    "<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1/out/s34_frame.json"
))["normal_model_frame"])
full = json.load(open(f"{E}/out/fullmaps.json"))
poses = json.load(open(f"{E}/out/poses.json"))


def fib(n):
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    r = np.sqrt(1 - z * z)
    p = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(p), r * np.sin(p), z], 1)


B = fib(6144)
AX = B[B[:, 2] > 0]
BAND = (np.abs(AX @ B.T) < np.sin(np.radians(5))).astype(np.float64)

out = {}
for key in sorted(full):
    v = full[key]
    if v["arm"] == "e2x_relion":
        continue
    job = v["job"]
    p = poses[key]
    flip = bool(p["flip"])
    Rm = np.array(p["model_pos"])[:3, :3]
    F = np.diag([1.0, 1.0, -1.0 if flip else 1.0])
    z = np.load(f"{E}/work/s34/pose_{job}.npz")
    R = Rotation.from_rotvec(z["pose"].astype(np.float64)).as_matrix()
    # EXPT_1_AG data-checked convention: col 3 (R[:, :, 2])
    d = R[:, :, 2]
    dm = (d @ F) @ Rm
    dm /= np.linalg.norm(dm, axis=1, keepdims=True)
    H = np.bincount(cKDTree(B).query(dm, workers=-1)[1], minlength=6144).astype(float)
    S = BAND @ H
    scf = float(1 / (S.mean() * np.mean(1 / np.maximum(S, 1e-9))))
    el = np.degrees(np.arcsin(np.clip(np.abs(dm @ n_mem), 0, 1)))
    o = {
        "arm": v["arm"], "set": v["set"], "job": job, "n_particles": int(len(R)),
        "scf": round(scf, 4),
        "S_min_over_mean": round(float(S.min() / S.mean()), 4),
        "frac_side_lt30": round(float(np.mean(el < 30)), 4),
        "frac_oblique_30_60": round(float(np.mean((el >= 30) & (el < 60))), 4),
        "frac_top_ge60": round(float(np.mean(el >= 60)), 4),
        "max_bin_over_uniform": round(float(H.max() / H.mean()), 2),
        "frac_bins_below_quarter_uniform": round(float(np.mean(H < 0.25 * H.mean())), 4),
    }
    out[key] = o
    print(f"ORIENT {key:16s} N={o['n_particles']:,} SCF={o['scf']:.3f} "
          f"side={100*o['frac_side_lt30']:.1f}% obl={100*o['frac_oblique_30_60']:.1f}% "
          f"top={100*o['frac_top_ge60']:.1f}% maxBin={o['max_bin_over_uniform']:.2f}x "
          f"lowBins={100*o['frac_bins_below_quarter_uniform']:.1f}%", flush=True)

json.dump(out, open(f"{E}/out/s34_orient.json", "w"), indent=1)
print(f"WROTE {E}/out/s34_orient.json")
