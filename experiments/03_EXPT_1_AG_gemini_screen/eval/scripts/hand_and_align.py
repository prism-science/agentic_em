"""EXPT_1_AG Part 1 step 2 — COM-centered, staged both-hands global fit to published/full.mrc.

Aligns the density center-of-mass (above equal-volume threshold T = 38951 A^3) of the arm map onto
the published map's density center-of-mass BEFORE running ChimeraX fitmap, eliminating box-size /
z-offset misses (arm maps are 291.2 A boxes vs published 233.0 A, up to 79 A COM offset).

Then runs:
  - stage 1: 1000 random starts at grid step 2, radius 25 A, BOTH hands (as-delivered & z-flipped)
  - stage 2: refine the top pose of each hand at grid step 1 (no search)
  - verdict: requires top step-1 CC >= 0.85, step-2 margin over next distinct pose >= 0.20,
    and hand margin >= 0.15; otherwise flags AMBIGUOUS.

Run from EXPT_1_AG/:
    MAP_KEY=arm1_J899 chimerax --nogui --offscreen --exit --script eval_rep1/scripts/hand_and_align.py
"""
import json
import os
import sys
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = "eval_rep1"
PUB = f"{E}/maps/published/full.mrc"
T = 38951.0

key = os.environ.get("MAP_KEY") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not key:
    raise SystemExit("Set MAP_KEY=arm1_J899 (or arm2_J1034 / arm3_J1039)")

full = json.load(open(f"{E}/out/fullmaps.json"))
if key not in full:
    raise SystemExit(f"Unknown MAP_KEY: {key}")
SRC = full[key]["full"]
OUT = f"{E}/out/align_{key}.json"


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


def level_and_com(v, t=T):
    d = v.full_matrix().astype(np.float32)
    vox = float(v.data.step[0]) ** 3
    n = max(1, int(t / vox))
    thr = float(np.partition(d.ravel(), -n)[-n:].min())
    zz, yy, xx = np.nonzero(d >= thr)
    ijk_com = np.array([[xx.mean(), yy.mean(), zz.mean()]], dtype=np.float64)
    xyz_com = v.data.ijk_to_xyz(ijk_com)[0]
    return thr, xyz_com


out = {"key": key, "src": SRC, "pub": PUB}
for tag, flip in (("s1000_r25", False), ("s1000_r25_zflip", True)):
    run(session, "close")
    p = one(run(session, f"open {PUB}"))
    a = one(run(session, f"open {SRC}"))
    if flip:
        af = one(run(session, f"volume flip #{a.id_string} axis z"))
        run(session, f"close #{a.id_string}")
        a = af
    lp, com_p = level_and_com(p, T)
    la, com_a = level_and_com(a, T)
    shift = com_p - com_a
    M = np.eye(4)[:3, :]
    M[:, 3] = shift
    a.position = Place(matrix=M)
    print(f"PREALIGN {key} {tag}: com_p={np.round(com_p,1).tolist()} com_a={np.round(com_a,1).tolist()} "
          f"shift={np.round(shift,1).tolist()} (dist={np.linalg.norm(shift):.1f} A)", flush=True)

    # stage 1: 1000-start global search around COM at grid step 2
    run(session, f"volume #{p.id_string} level {lp} step 2")
    run(session, f"volume #{a.id_string} level {la} step 2")
    fs = run(session, f"fitmap #{a.id_string} inMap #{p.id_string} metric correlation search 1000 radius 25")
    fs = list(fs) if isinstance(fs, (list, tuple)) else [fs]
    if not fs:
        raise SystemExit(f"{key} {tag}: fitmap returned 0 fits even after COM pre-alignment!")
    sc2 = [round(float(f.correlation()), 4) for f in fs[:5]]
    fs[0].place_models(session)

    # stage 2: refine winner at step 1, no search
    run(session, f"volume #{p.id_string} level {lp} step 1")
    run(session, f"volume #{a.id_string} level {la} step 1")
    f1 = one(run(session, f"fitmap #{a.id_string} inMap #{p.id_string} metric correlation"))
    cc1 = round(float(f1.correlation()), 4)
    f1.place_models(session)

    out[tag] = {
        "scores": sc2,
        "scores_grid_step": 2,
        "cc_step1_refined": cc1,
        "position": a.position.matrix.tolist(),
        "reference": "raw_half_average",
        "search": 1000,
        "radius": 25,
        "zflip": flip,
    }
    print(f"ALIGN {key} {tag} -> step2 {sc2}  step1-refined {cc1}", flush=True)
    json.dump(out, open(OUT, "w"), indent=1)

best = max(("s1000_r25", "s1000_r25_zflip"), key=lambda k: out[k]["cc_step1_refined"])
other = "s1000_r25_zflip" if best == "s1000_r25" else "s1000_r25"
margin2 = round(out[best]["scores"][0] - (out[best]["scores"][1] if len(out[best]["scores"]) > 1 else 0.0), 4)
hand_margin = round(out[best]["cc_step1_refined"] - out[other]["cc_step1_refined"], 4)
out["_verdict"] = {
    "best": best,
    "cc_step1": out[best]["cc_step1_refined"],
    "top_step2": out[best]["scores"][0],
    "margin_next_distinct_step2": margin2,
    "mirrored": best.endswith("zflip"),
    "other_hand_cc_step1": out[other]["cc_step1_refined"],
    "hand_margin": hand_margin,
    "passed": (out[best]["cc_step1_refined"] >= 0.85 and margin2 >= 0.20 and hand_margin >= 0.15),
}
json.dump(out, open(OUT, "w"), indent=1)
print(f"VERDICT {key}: {json.dumps(out['_verdict'])}", flush=True)
