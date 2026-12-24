"""EXPT_2 — final model poses: place 7S8L in every map from the validated map-to-published alignments.

Alignment results (each the top pose of a global search, validated by its margin over the next DISTINCT
pose -- the criterion that matters, since CC values against differently-processed references are not
comparable with each other):

    arm1_J513   CC 0.977   margin +0.481   raw (A+B)/2 reference, search 500
    arm2_J511   CC 0.918   margin +0.509   DEPOSITED reference,   search 800
    arm3_J743   see out/arm3rep3_bigsearch.json  raw (A+B)/2 reference, search 2000, BOTH HANDS

What went wrong before, recorded so it is not repeated: the only real problem was SEARCH COVERAGE.
`fitmap ... search N` takes N random starting orientations in SO(3); at N = 40-100 none of these maps
except arm2 (and that only against the deposited map) landed in the correct basin, and the result was a
flat landscape -- several placements 26-70 A apart scoring within 0.02 -- which reads like an ambiguous
measurement but is actually a failed one. EXPT_1's own script used search 250 for its hard map.
Rule: a correlation that is low for EVERY candidate is a broken measurement, not an ambiguous result.

Hand: PI visual determination 2026-12-04 -- NO map needs a z-flip; all three arms produced correctly
handed maps. (EXPT_1's arm1 did not.) The alignments above are consistent with that: all three reach
0.92-0.99 without flipping.

Method here:
  * consensus maps: take the validated arm->published transform, invert it to bring 7S8L (deposited in
    the published frame) into the arm map's frame, then locally refine the receptor.
  * local maps: inherit their arm's consensus pose, then locally refine. EXPT_1 does the same
    (arm2 J285 "from the J264 pose, local refinement of /R"; arm3 J288 inherited J265's pose).

Out: out/poses.json -- per map the model placement matrix, CCs before/after local refinement, provenance.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/make_poses.py
"""
import json

import numpy as np
from chimerax.core.commands import run

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
RAW_PUB = f"{E}/maps/published/full.mrc"
DEP_PUB = "../EXPT_1/harness/eval_rep1/ref/emd_24896.map"
T = 38951.0


def level_for(v, t=T):
    d = v.full_matrix().astype(np.float32)
    vox = float(v.data.step[0]) ** 3
    n = max(1, int(t / vox))
    return float(np.partition(d.ravel(), -n)[-n:].min())


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


# The VALIDATED transforms, as saved by the runs that solved each map. They are reused rather than
# re-derived: a global search uses RANDOM starting orientations, so re-running it is not guaranteed to
# land in the same basin, and rebuilding the pose from a fresh search would gamble the result on that.
# (It also costs ~3,300 fits.) Each entry was accepted only because its top pose beat the next DISTINCT
# pose by ~0.5 -- the margin, not the absolute CC, is the criterion, since the two references are
# processed differently and their CC scales are not comparable.
SOLVED_FITS = {
    "arm1_J513": ("eval_rep1/out/bigsearch.json", "arm1_J513"),
    "arm2_J511": ("eval_rep1/out/arm2_fit.json", "arm2_J511"),
    # arm3 = rep3 from 2026-12-08. J743 got its OWN global search (tmp/arm3rep3_big.py), both hands,
    # because rep1's hand answer cannot be inherited by a different run. The search is staged --
    # 2000 random starts at grid step 2, winner refined at step 1 -- so `scores` (used for the margin)
    # are step-2 values on a common footing and `position` is the step-1 refined pose. The key below
    # is filled in from that file's _verdict, so the hand actually measured is the hand used.
    "arm3_J743": ("eval_rep1/out/arm3rep3_bigsearch.json", None),
}

# resolve arm3's key from the measured verdict rather than hard-coding a hand
import os as _os
_vf = "eval_rep1/out/arm3rep3_bigsearch.json"
if _os.path.exists(_vf):
    _v = json.load(open(_vf))["_verdict"]
    SOLVED_FITS["arm3_J743"] = (_vf, _v["best"])
    print(f"arm3_J743 hand: {'MIRRORED (z-flip)' if _v['mirrored'] else 'as delivered'} "
          f"-- step1 CC {_v['cc_step1']} vs other hand {_v['other_hand_cc_step1']} "
          f"(margin {_v['hand_margin']:+.4f})", flush=True)

full = json.load(open(f"{E}/out/fullmaps.json"))
poses = {}

from chimerax.geometry import Place

for key, (fn, k) in SOLVED_FITS.items():
    rec = json.load(open(fn))[k]
    sc = rec["scores"]
    margin = round(sc[0] - sc[1], 4)
    if sc[0] < 0.80 or margin < 0.20:
        raise SystemExit(f"{key}: saved fit does not meet the acceptance bar "
                         f"(top {sc[0]}, margin {margin})")
    run(session, "close")
    a = one(run(session, f'open {full[key]["full"]}'))
    a.position = Place(matrix=np.array(rec["position"]))        # arm map -> published frame
    m = one(run(session, f"open {REF}"))
    m.position = a.position.inverse() * m.position              # 7S8L into the arm map's frame
    a.position = Place()                                        # put the map back in its own frame
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 "
                      f"metric correlation moveWholeMolecules true")
    cc_local = round(float(one(fl).correlation()), 4)
    one(fl).place_models(session)
    poses[key] = {"set": "consensus", "arm": full[key]["arm"], "job": full[key]["job"],
                  "flip": False, "map_to_published_cc": sc[0], "margin_next_pose": margin,
                  "reference": rec.get("reference", "raw_half_average"),
                  "search": rec.get("search"), "local_refined_cc": cc_local,
                  "model_pos": m.position.matrix.tolist(),
                  "provenance": f"validated global fit from {fn}; model placed by inverse transform; "
                                f"receptor locally refined"}
    print(f"POSE {key:12} map->pub {sc[0]:.4f} (margin {margin:+.4f})  local {cc_local:.4f}", flush=True)

# --- local maps inherit their arm's consensus pose, then local refinement -----------------------------
for key in sorted(full):
    v = full[key]
    if v["set"] != "local":
        continue
    cons = next(k for k, c in full.items() if c["arm"] == v["arm"] and c["set"] == "consensus")
    run(session, "close")
    a = one(run(session, f'open {v["full"]}'))
    m = one(run(session, f"open {REF}"))
    from chimerax.geometry import Place
    m.position = Place(matrix=np.array(poses[cons]["model_pos"]))
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 "
                      f"metric correlation moveWholeMolecules true")
    cc_local = round(float(one(fl).correlation()), 4)
    one(fl).place_models(session)
    poses[key] = {"set": "local", "arm": v["arm"], "job": v["job"], "flip": False,
                  "inherited_from": cons, "local_refined_cc": cc_local,
                  "model_pos": m.position.matrix.tolist(),
                  "provenance": f"inherited {cons} pose, receptor locally refined (EXPT_1 method)"}
    print(f"POSE {key:12} inherited {cons}  local {cc_local:.4f}", flush=True)

json.dump(poses, open(f"{E}/out/poses.json", "w"), indent=1)
print(f"\n{len(poses)} poses -> {E}/out/poses.json")
for k, r in poses.items():
    print(f"   {k:12} {r['set']:9} local CC {r['local_refined_cc']}")
