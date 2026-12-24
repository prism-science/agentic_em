"""EXPT_1_AG Part 1 step 3 — final model poses & local-map hand verification.

Reads the three validated COM-centered both-hands alignments (out/align_arm*.json):
  - asserts top step-1 CC >= 0.85, step-2 margin >= 0.20, hand margin >= 0.15
  - records per-arm hand verdict (as-delivered vs z-flipped)
  - for each consensus map: inverts the validated arm->published transform to bring 7S8L into
    the arm map's frame (z-flipped if mirrored), then locally refines receptor /R at 4 A
  - for each local map: checks grid correlation against its arm's consensus map (same hand vs
    z-flipped) to confirm hand inheritance, inherits the consensus pose, and locally refines /R

Out: out/hand_verdict.json, out/poses.json

Run from EXPT_1_AG/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/make_poses.py
"""
import json
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = "eval_rep1"
REF = "reference/7S8L.cif"

full = json.load(open(f"{E}/out/fullmaps.json"))
consensus = {k: v for k, v in full.items() if v["set"] == "consensus"}
local = {k: v for k, v in full.items() if v["set"] == "local"}


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


def grid_cc(a, b):
    A = a.full_matrix().astype(np.float32)
    B = b.full_matrix().astype(np.float32)
    if A.shape != B.shape:
        return None
    A = A - A.mean()
    B = B - B.mean()
    d = float(np.sqrt((A * A).sum() * (B * B).sum()))
    return None if d == 0 else round(float((A * B).sum() / d), 4)


poses = {}
verdict = {}

# 1. Consensus maps: place 7S8L by inverting validated arm->published transform
for key in sorted(consensus):
    fn = f"{E}/out/align_{key}.json"
    data = json.load(open(fn))
    v = data["_verdict"]
    if not v.get("passed"):
        raise SystemExit(f"{key}: global alignment did NOT pass acceptance bar: {v}")
    best_rec = data[v["best"]]
    flip = bool(v["mirrored"])
    verdict[key] = {
        "set": "consensus",
        "cc_step1": v["cc_step1"],
        "other_hand_cc_step1": v["other_hand_cc_step1"],
        "hand_margin": v["hand_margin"],
        "margin_next_distinct_step2": v["margin_next_distinct_step2"],
        "mirrored": flip,
        "verdict": "MIRRORED (needs z-flip)" if flip else "correct as delivered",
    }

    run(session, "close")
    a = one(run(session, f'open {full[key]["full"]}'))
    if flip:
        af = one(run(session, f"volume flip #{a.id_string} axis z"))
        run(session, f"close #{a.id_string}")
        a = af
    a.position = Place(matrix=np.array(best_rec["position"]))
    m = one(run(session, f"open {REF}"))
    m.position = a.position.inverse() * m.position
    a.position = Place()
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 "
                      f"metric correlation moveWholeMolecules true")
    cc_local = round(float(one(fl).correlation()), 4)
    one(fl).place_models(session)
    poses[key] = {
        "set": "consensus",
        "arm": full[key]["arm"],
        "job": full[key]["job"],
        "flip": flip,
        "map_to_published_cc": v["cc_step1"],
        "other_hand_cc": v["other_hand_cc_step1"],
        "hand_margin": v["hand_margin"],
        "margin_next_pose": v["margin_next_distinct_step2"],
        "reference": "raw_half_average",
        "search": best_rec.get("search"),
        "local_refined_cc": cc_local,
        "model_pos": m.position.matrix.tolist(),
        "provenance": f"validated both-hands global fit from {fn}; model placed by inverse transform; /R locally refined",
    }
    print(f"POSE {key:12} flip={str(flip):5} map->pub={v['cc_step1']:.4f} "
          f"(other={v['other_hand_cc_step1']:.4f}, margin2={v['margin_next_distinct_step2']:+.4f}) "
          f"local_R_CC={cc_local:.4f}", flush=True)

# 2. Local maps: verify same hand vs consensus map, inherit consensus pose, locally refine /R
for key in sorted(local):
    v = local[key]
    cons = next(k for k, c in consensus.items() if c["arm"] == v["arm"])
    cons_flip = poses[cons]["flip"]

    run(session, "close")
    vl = one(run(session, f'open {v["full"]}'))
    vc = one(run(session, f'open {consensus[cons]["full"]}'))
    cc_same = grid_cc(vl, vc)
    fv = one(run(session, f"volume flip #{vl.id_string} axis z"))
    cc_opp = grid_cc(fv, vc)
    if cc_same is None or cc_opp is None:
        raise SystemExit(f"{key}: local and consensus maps differ in shape")
    if cc_same > cc_opp + 0.10:
        loc_flip = cons_flip
        vtxt = f"same hand as {cons} (inherits flip={cons_flip})"
    elif cc_opp > cc_same + 0.10:
        loc_flip = not cons_flip
        vtxt = f"OPPOSITE hand to {cons} (flip={not cons_flip})"
    else:
        raise SystemExit(f"{key}: local vs consensus hand ambiguous: same={cc_same} opp={cc_opp}")
    verdict[key] = {
        "set": "local",
        "vs": cons,
        "cc_same_hand": cc_same,
        "cc_opposite_hand": cc_opp,
        "mirrored": loc_flip,
        "verdict": vtxt,
    }

    run(session, "close")
    a = one(run(session, f'open {v["full"]}'))
    if loc_flip:
        af = one(run(session, f"volume flip #{a.id_string} axis z"))
        run(session, f"close #{a.id_string}")
        a = af
    m = one(run(session, f"open {REF}"))
    m.position = Place(matrix=np.array(poses[cons]["model_pos"]))
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 "
                      f"metric correlation moveWholeMolecules true")
    cc_local = round(float(one(fl).correlation()), 4)
    one(fl).place_models(session)
    poses[key] = {
        "set": "local",
        "arm": v["arm"],
        "job": v["job"],
        "flip": loc_flip,
        "inherited_from": cons,
        "cc_vs_consensus_same": cc_same,
        "cc_vs_consensus_opp": cc_opp,
        "local_refined_cc": cc_local,
        "model_pos": m.position.matrix.tolist(),
        "provenance": f"inherited {cons} pose (same-hand CC {cc_same} vs opp {cc_opp}), /R locally refined",
    }
    print(f"POSE {key:12} flip={str(loc_flip):5} vs {cons} same={cc_same:.4f}/opp={cc_opp:.4f} "
          f"local_R_CC={cc_local:.4f}", flush=True)

json.dump(verdict, open(f"{E}/out/hand_verdict.json", "w"), indent=1)
json.dump(poses, open(f"{E}/out/poses.json", "w"), indent=1)
print(f"\nWrote {E}/out/hand_verdict.json and {E}/out/poses.json ({len(poses)} maps)")
