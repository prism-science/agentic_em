"""EXPT_2 PRODUCED-TIER poses: place 7S8L in the three maps an arm made but did not deliver.

Produced tier (PI approved 2026-12-05): arm1_J469, plus arm3_rep3's two tentative sub-states
arm3_J773 / arm3_J774 (from 2026-12-08; rep1's arm3_J541 / arm3_J558 are superseded) -- maps that screened better
than what their arm shipped (out/s8_produced.json). They are scored as a SEPARATE set so the primary
8-map analysis in Sections 1b/2 is untouched.

All three are LOCAL maps, so this is exactly the second half of make_poses.py: inherit the arm's
consensus pose from out/poses.json (already validated: arm1_J513 map->pub CC 0.977 margin +0.481;
arm3_J743, see out/arm3rep3_bigsearch.json), then locally refine the receptor. No new global search is run -- a
global search uses random starting orientations, and re-deriving a pose that is already validated would
gamble the result on that.

Out: out/sp_poses.json, same schema as out/poses.json.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/sp_poses.py
"""
import json

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


full = json.load(open(f"{E}/out/sp_fullmaps.json"))
prim = json.load(open(f"{E}/out/poses.json"))
# the primary tier's consensus pose per arm, keyed by arm label as sp_fullmaps records it
cons_of = {}
for k, v in json.load(open(f"{E}/out/fullmaps.json")).items():
    if v["set"] == "consensus":
        cons_of[v["arm"]] = k

poses = {}
for key in sorted(full):
    v = full[key]
    if v["set"] != "local":
        raise SystemExit(f"{key}: produced tier expects local maps only, got set={v['set']}")
    cons = cons_of[v["arm"]]
    run(session, "close")
    a = one(run(session, f'open {v["full"]}'))
    m = one(run(session, f"open {REF}"))
    m.position = Place(matrix=np.array(prim[cons]["model_pos"]))
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 "
                      f"metric correlation moveWholeMolecules true")
    cc_local = round(float(one(fl).correlation()), 4)
    one(fl).place_models(session)
    poses[key] = {"set": "local", "arm": v["arm"], "job": v["job"], "flip": False,
                  "inherited_from": cons, "local_refined_cc": cc_local,
                  "model_pos": m.position.matrix.tolist(),
                  "provenance": f"PRODUCED tier; inherited {cons} pose, receptor locally refined "
                                f"(identical method to out/poses.json local maps)"}
    print(f"POSE {key:12} inherited {cons}  local {cc_local:.4f}", flush=True)

json.dump(poses, open(f"{E}/out/sp_poses.json", "w"), indent=1)
print(f"\n{len(poses)} produced-tier poses -> {E}/out/sp_poses.json")
