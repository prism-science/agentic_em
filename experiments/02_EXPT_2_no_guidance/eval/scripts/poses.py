"""EXPT_2 — place 7S8L into every arm map, via the PUBLISHED map rather than by a direct model fit.

Why not fit the model straight into each arm map (EXPT_1 fit3.py): on EXPT_2's maps that fit has no
discrimination. Measured (out/hand_check.json, out/fit_diag.json): the top pose scores within 0.02 of
placements 26-70 A away, for raw (A+B)/2 and for CryoSPARC's filtered map alike, in both hands. The same
fit separates the published map cleanly (0.899 vs next pose 0.529), so the method is sound and the arm
maps are simply not orientable this way at 4 A.

Map-to-map IS discriminating (out/hand_maptomap.json; arm2 J511 0.825 vs next pose 0.299), so:

    1. rigid-fit the ARM map into the PUBLISHED map (global search), in the hand that hand_maptomap.json
       established for that map;
    2. 7S8L is already in the published map's frame (it was built into EMD-24896 and deposited), so the
       model's pose in the arm map is the inverse of that transform;
    3. LOCALLY refine 7S8L (receptor chain /R) in the arm map from there -- local refinement is
       well-conditioned even where a global search is not, and this is what EXPT_1 did for its derived
       maps (arm2 J285 "from the J264 pose, local refinement of /R"; arm3 J288 inherited J265's pose).

Local maps inherit their arm's consensus pose and are then locally refined the same way.

Writes out/poses.json: per map the model placement matrix, the fit score before and after local
refinement, and the provenance of the pose. A map whose hand is UNDETERMINED is SKIPPED, not guessed.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/poses.py
"""
import json

from chimerax.core.commands import run

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
PUB = "../EXPT_1/harness/eval_rep1/ref/emd_24896.map"

full = json.load(open(f"{E}/out/fullmaps.json"))
hand = json.load(open(f"{E}/out/hand_maptomap.json"))["verdict"]

poses, skipped = {}, {}

# --- 1. the model's pose in the published map: 7S8L is deposited in that frame already ---------------
run(session, "close")
mdl = run(session, f"open {REF}")[0]
run(session, f"open {PUB}")
pub_pos = mdl.position.matrix.tolist()
poses["published"] = {"model_pos": pub_pos, "source": "deposited frame (identity)", "score": None}

for key in sorted(full):
    v = full[key]
    arm = v["arm"]
    cons = next(k for k, c in full.items() if c["arm"] == arm and c["set"] == "consensus")
    hv = hand.get(cons, {})
    verdict = str(hv.get("verdict", "missing"))
    if verdict.startswith(("UNDETERMINED", "missing")):
        skipped[key] = f"hand of {cons} is {verdict}"
        print("SKIP", key, skipped[key], flush=True)
        continue
    flip = verdict.startswith("MIRRORED")

    # --- 2. fit THIS map into the published map, in its established hand ---------------------------
    run(session, "close")
    run(session, f"open {PUB}")                       # #1 fixed reference
    run(session, f'open {v["full"]}')                 # #2 moving
    mid = "2"
    if flip:
        run(session, "volume flip #2 axis z modelId 3")
        mid = "3"
        run(session, "close #2")
    fs = run(session, f"fitmap #{mid} inMap #1 metric correlation search 60 radius 200")
    f0 = fs[0] if isinstance(fs, (list, tuple)) else fs
    cc_map = round(float(f0.correlation()), 4)
    f0.place_models(session)

    # --- 3. model into the arm map: invert the arm->published transform ----------------------------
    armv = session.models[1] if mid == "2" else session.models[-1]
    T = armv.position                                  # arm map -> published frame
    m = run(session, f"open {REF}")[0]
    m.position = T.inverse() * m.position              # model into the arm map's own frame

    # --- 4. local refinement of the receptor in the arm map ----------------------------------------
    before = None
    try:
        fl = run(session, f"fitmap #{m.id_string}/R inMap #{armv.id_string} resolution 4 "
                          f"metric correlation moveWholeMolecules true")
        fl0 = fl[0] if isinstance(fl, (list, tuple)) else fl
        before, after = cc_map, round(float(fl0.correlation()), 4)
        fl0.place_models(session)
    except Exception as e:
        after = None
        print("   local refine failed:", type(e).__name__, e, flush=True)

    poses[key] = {"model_pos": m.position.matrix.tolist(), "set": v["set"], "arm": arm,
                  "job": v["job"], "flip": flip, "map_to_published_cc": cc_map,
                  "local_refined_cc": after,
                  "source": f"via published map, hand from {cons} ({verdict})"}
    print("POSE", key, f"map->pub CC {cc_map}", f"local {after}", "FLIP" if flip else "", flush=True)

json.dump({"poses": poses, "skipped": skipped}, open(f"{E}/out/poses.json", "w"), indent=1)
print(f"\n{len(poses)-1} map poses written, {len(skipped)} skipped")
for k, r in skipped.items():
    print(f"   SKIPPED {k}: {r}")
