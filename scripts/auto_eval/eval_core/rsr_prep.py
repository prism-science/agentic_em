"""Phenix real-space refinement input preparation (bit-identical protocol to EXPT_1 / EXPT_2 / EXPT_1_AG / EXPT_MON)."""
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = os.environ["EVAL_DIR"]
CORE = os.path.dirname(os.path.abspath(__file__))
exec(open(f"{CORE}/maplist.py").read())
ALL = "R,A,B,C,D,E"
RA = "R,A"

RSR_KEYS = {"ref_consensus"} | {k for k, v in _full.items() if v.get("run_rsr")}
L = [(k, h1, h2, flip, pose, RA if s == "local" else ALL)
     for k, s, arm, job, h1, h2, flip, pose in MAPS if k in RSR_KEYS]


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


for key, h1, h2, flip, pose, chains in L:
    wd = f"{E}/work/rsr/{key}"
    os.makedirs(wd, exist_ok=True)
    if os.path.exists(f"{wd}/info.json"):
        print("PREP SKIP", key, flush=True)
        continue
    run(session, "close")
    mdl = one(run(session, f"open {REF7S8L}"))
    v1, v2 = one(run(session, f"open {h1}")), one(run(session, f"open {h2}"))
    if flip:
        f1 = one(run(session, f"volume flip #{v1.id_string} axis z"))
        f2 = one(run(session, f"volume flip #{v2.id_string} axis z"))
        run(session, f"close #{v1.id_string},{v2.id_string}")
        v1, v2 = f1, f2
    vf = one(run(session, f"volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5"))
    for v in (v1, v2, vf):
        v.position = Place()
    run(session, f"delete #{mdl.id_string} & ~/{chains}")
    run(session, f"delete #{mdl.id_string} & H")
    mdl.position = Place(matrix=np.array(pose)) if pose else Place()
    fr = run(session, f"fitmap #{mdl.id_string} inMap #{vf.id_string} resolution 3 moveWholeMolecules true")
    cc = float(fr[0].correlation())
    run(session, f"save {wd}/h1.mrc models #{v1.id_string}")
    run(session, f"save {wd}/h2.mrc models #{v2.id_string}")
    run(session, f"save {wd}/start.pdb models #{mdl.id_string} relModel #{v1.id_string}")
    json.dump({
        "key": key, "h1": h1, "h2": h2, "flipped": bool(flip), "chains": chains, "fit_cc_res3": cc,
        "step_A": float(v1.data.step[0]), "box": [int(x) for x in v1.data.size],
    }, open(f"{wd}/info.json", "w"), indent=1)
    print("PREP", key, chains, round(cc, 3), flush=True)
