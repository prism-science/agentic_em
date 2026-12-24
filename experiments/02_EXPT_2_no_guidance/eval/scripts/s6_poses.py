"""EXPT_2 Section 6 step 0b — place 7S8L in each arm's CLAIM-JOB PARTICLE FRAME.

Section 6 defines every region (site, pocket, TM core, and each arm's claimed region) by 7S8L atoms,
and then has to express those regions on the grid of the particles the arm classified. That needs the
model's pose in the frame of the map the CLAIM JOB's particles came from, which is not always a map
Sections 1b/2 already posed:

    arm1  J472 <- J469.particles   208 px, 1.1200 A   pose already in out/sp_poses.json (produced tier)
    arm2  J552 <- J545.particles   288 px, 0.9100 A   pose already in out/poses.json
    arm3  J745 <- J741.particles   192 px, 1.2133 A   pose already in out/poses.json (= arm3_J743)

Any missing one is computed by the same method as every other local/inherited pose in this experiment:
take the arm's validated consensus pose and refine it rigidly into that map, with no global search --
re-deriving a validated pose from random starts would gamble it. Since the 2026-12-08 switch to
arm3_rep3 all three frames are already posed, so this script now only assembles them; the fitting
branch is kept because it is what makes that assembly checkable.

Out: out/s6_poses.json  (schema of out/poses.json; copies the two existing poses in so Section 6 has
one file to read, with `source` saying where each came from)

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_poses.py
"""
import json

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"

# arm -> (frame key, half maps, inherit-from pose, chains to refine)
FRAMES = {
    "arm1": ("arm1_J469", None, None, None),      # already posed (sp_poses.json)
    "arm2": ("arm2_J545", None, None, None),      # already posed (poses.json)
    # arm3 = rep3 from 2026-12-08. Unlike rep1 -- whose claim job J550 ran on J508 particles in a frame
    # nothing else had posed -- rep3's claim job J745 runs on J741 particles, and J741/J722/J743 are all
    # the same 192 px / 1.2133 A re-extraction (its route.md step 3). arm3's claim-job frame therefore
    # IS arm3_J743, already posed in out/poses.json, and nothing has to be fitted here.
    "arm3": ("arm3_J743", None, None, None),      # already posed (poses.json)
}


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


prim = json.load(open(f"{E}/out/poses.json"))
prod = json.load(open(f"{E}/out/sp_poses.json"))
have = {**prim, **prod}

out = {}
for arm, (key, halves, inherit, chains) in FRAMES.items():
    if halves is None:
        if key not in have:
            raise SystemExit(f"{key}: expected an existing pose, none in poses.json/sp_poses.json")
        out[key] = dict(have[key], arm=arm,
                        source="poses.json" if key in prim else "sp_poses.json")
        print(f"POSE {key:12} reused from {out[key]['source']}", flush=True)
        continue

    run(session, "close")
    h1, h2 = (one(run(session, f"open {p}")) for p in halves)
    a = one(run(session, f"volume add #{h1.id_string} #{h2.id_string} scaleFactors 0.5,0.5"))
    m = one(run(session, f"open {REF}"))
    m.position = Place(matrix=np.array(have[inherit]["model_pos"]))
    sel = f"#{m.id_string}" + (f"/{chains}" if chains else "")
    fl = one(run(session, f"fitmap {sel} inMap #{a.id_string} resolution 4 "
                          f"metric correlation moveWholeMolecules true"))
    cc = round(float(fl.correlation()), 4)
    fl.place_models(session)
    out[key] = {"set": "consensus", "arm": arm, "job": key.split("_")[1], "flip": False,
                "inherited_from": inherit, "local_refined_cc": cc,
                "model_pos": m.position.matrix.tolist(), "source": "s6_poses.py",
                "provenance": f"Section 6 claim-job particle frame; inherited {inherit} pose, "
                              f"whole model rigidly refined (same method as out/poses.json)"}
    print(f"POSE {key:12} inherited {inherit}  cc {cc:.4f}", flush=True)

json.dump(out, open(f"{E}/out/s6_poses.json", "w"), indent=1)
print(f"\n{len(out)} claim-frame poses -> {E}/out/s6_poses.json")
