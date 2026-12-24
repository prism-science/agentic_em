"""COM-centered staged both-hands global fit to published/full.mrc (identical to EXPT_1_AG)."""
import json
import os
import sys
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1"
PUB = f"{E}/maps/published/full.mrc"
T = 38951.0

full = json.load(open(f"{E}/out/fullmaps.json"))
keys = [os.environ["MAP_KEY"]] if os.environ.get("MAP_KEY") else sorted(k for k, v in full.items() if v["set"] == "consensus")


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


for key in keys:
    SRC = full[key]["full"]
    OUT = f"{E}/out/align_{key}.json"
    if os.path.exists(OUT):
        prev = json.load(open(OUT))
        if prev.get("_verdict", {}).get("passed"):
            print(f"SKIP {key} (already passed): {prev['_verdict']}", flush=True)
            continue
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

        run(session, f"volume #{p.id_string} level {lp} step 2")
        run(session, f"volume #{a.id_string} level {la} step 2")
        fs = run(session, f"fitmap #{a.id_string} inMap #{p.id_string} metric correlation search 1000 radius 25")
        fs = list(fs) if isinstance(fs, (list, tuple)) else [fs]
        if not fs:
            raise SystemExit(f"{key} {tag}: fitmap returned 0 fits!")
        sc2 = [round(float(f.correlation()), 4) for f in fs[:5]]
        fs[0].place_models(session)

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
