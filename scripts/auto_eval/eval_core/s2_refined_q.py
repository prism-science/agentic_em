"""Peptide Q-scores on each map's OWN Phenix-refined model (bit-identical to EXPT_1_AG / EXPT_MON)."""
import json
import os
import numpy as np
from scipy.spatial import cKDTree
from chimerax.geometry import Place
from chimerax.core.commands import run

E = os.environ["EVAL_DIR"]
CORE = os.path.dirname(os.path.abspath(__file__))
src = open(f"{CORE}/s2_fit_q.py").read()
exec(src[src.index("NF = 64"):src.index("def one(x)")])

W = f"{E}/work/rsr"
BB = ["N", "CA", "C", "O"]
keys = sorted(k for k in os.listdir(W) if os.path.exists(f"{W}/{k}/rsr_full.pdb"))


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


out_path = f"{E}/out/s2_refined_q.json"
out = json.load(open(out_path)) if os.path.exists(out_path) else {}

for key in keys:
    if key in out:
        print(f"RQ SKIP {key} (cached)", flush=True)
        continue
    run(session, "close")
    v1, v2 = one(run(session, f"open {W}/{key}/h1.mrc")), one(run(session, f"open {W}/{key}/h2.mrc"))
    vf = one(run(session, f"volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5"))
    mdl = one(run(session, f"open {W}/{key}/rsr_full.pdb"))
    heavy = mdl.atoms.filter(mdl.atoms.element_names != "H")
    pep = heavy.filter(heavy.chain_ids == "A")
    q = qscores(vf, pep.scene_coords, heavy.scene_coords)
    names = pep.names
    resn = np.array([f"{a.residue.name}{a.residue.number}" for a in pep])
    order = []
    for r in resn:
        if r not in order:
            order.append(r)
    prof = {
        r: {
            "all": float(q[resn == r].mean()),
            "bb": float(q[(resn == r) & np.isin(names, BB)].mean()),
            "sc": float(q[(resn == r) & ~np.isin(names, BB)].mean()) if ((resn == r) & ~np.isin(names, BB)).any() else None,
        }
        for r in order
    }
    out[key] = {"model": f"{W}/{key}/rsr_full.pdb", "pep_q_mean": float(q.mean()), "pep_profile": prof}
    print(f"RQ {key:24s} {float(q.mean()):.4f}", flush=True)

json.dump(out, open(out_path, "w"), indent=1)
print("WROTE", out_path)
