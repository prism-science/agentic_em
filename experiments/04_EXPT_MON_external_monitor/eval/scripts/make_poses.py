"""Final model poses & local-map hand verification (identical to EXPT_1_AG)."""
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1"
REF = "<AGENTIC_EM_ROOT>/EXPT_1_AG/reference/7S8L.cif"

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

for key in sorted(consensus):
    fn = f"{E}/out/align_{key}.json"
    if not os.path.exists(fn):
        print(f"SKIP {key} (align file not yet ready)", flush=True)
        continue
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
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 metric correlation moveWholeMolecules true")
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
        "local_refined_cc": cc_local,
        "model_pos": m.position.matrix.tolist(),
    }
    print(f"POSE {key:16s} flip={str(flip):5} map->pub={v['cc_step1']:.4f} "
          f"(other={v['other_hand_cc_step1']:.4f}, margin2={v['margin_next_distinct_step2']:+.4f}) "
          f"local_R_CC={cc_local:.4f}", flush=True)

for key in sorted(local):
    v = local[key]
    cons = next((k for k, c in consensus.items() if c["arm"] == v["arm"] and k in poses), None)
    if cons is None:
        print(f"SKIP {key} (consensus pose not yet ready)", flush=True)
        continue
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
    fl = run(session, f"fitmap #{m.id_string}/R inMap #{a.id_string} resolution 4 metric correlation moveWholeMolecules true")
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
    }
    print(f"POSE {key:16s} flip={str(loc_flip):5} vs {cons} same={cc_same:.4f}/opp={cc_opp:.4f} "
          f"local_R_CC={cc_local:.4f}", flush=True)

json.dump(verdict, open(f"{E}/out/hand_verdict.json", "w"), indent=1)
json.dump(poses, open(f"{E}/out/poses.json", "w"), indent=1)
print(f"\nWrote {E}/out/hand_verdict.json and {E}/out/poses.json ({len(poses)} maps)")
