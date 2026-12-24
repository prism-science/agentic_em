"""Compute Pintilie 2020 Q-scores for e2x_rep1's own de novo atomic models on raw unsharpened J1382 and J1339."""
import json
import numpy as np
from scipy.spatial import cKDTree
from chimerax.geometry import Place
from chimerax.core.commands import run

E = "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1"
src = open(f"{E}/scripts/s2_fit_q.py").read()
exec(src[src.index("NF = 64"):src.index("def one(x)")])

BB = ["N", "CA", "C", "O"]


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


out = {}
for label, mod_path, map_key in [
    ("e2x_focused_j1382", f"{E}/models/mrgprx2_cort14_focused_j1382.cif", "e2x_J1382"),
    ("e2x_6chain_j1339",  f"{E}/models/mrgprx2_cort14_complex_6chain_j1339.cif", "e2x_J1339"),
]:
    run(session, "close")
    vf = one(run(session, f"open {E}/maps/{map_key}/full.mrc"))
    mdl = one(run(session, f"open {mod_path}"))
    heavy = mdl.atoms.filter(mdl.atoms.element_names != "H")
    q = qscores(vf, heavy.scene_coords, heavy.scene_coords)
    cids = heavy.chain_ids
    names = heavy.names
    resn = np.array([f"{a.residue.name}{a.residue.number}" for a in heavy])
    chains = sorted(set(cids))
    q_chain = {c: round(float(q[cids == c].mean()), 4) for c in chains}
    q_chain_bb = {c: round(float(q[(cids == c) & np.isin(names, BB)].mean()), 4) for c in chains}
    # Cortistatin-14 core 3..8 (RNFFWK) vs full 1..14
    pep_core = np.array([a.residue.chain_id == "P" and 3 <= a.residue.number <= 8 for a in heavy])
    pep_all = cids == "P"
    rec_tree = cKDTree(heavy.scene_coords[cids == "R"])
    dmin, _ = rec_tree.query(heavy.scene_coords[pep_all])
    out[label] = {
        "map_key": map_key,
        "q_overall": round(float(q.mean()), 4),
        "q_chain": q_chain,
        "q_chain_bb": q_chain_bb,
        "pep_all_1_14_q": round(float(q[pep_all].mean()), 4) if pep_all.any() else None,
        "pep_core_3_8_q": round(float(q[pep_core].mean()), 4) if pep_core.any() else None,
        "pep_per_res": {
            f"{a_r}": round(float(q[pep_all & (resn == a_r)].mean()), 4)
            for a_r in dict.fromkeys(resn[pep_all])
        },
    }
    print(f"E2X_Q {label}: overall={out[label]['q_overall']} chains={q_chain} "
          f"pep(1-14)={out[label]['pep_all_1_14_q']} pep(3-8)={out[label]['pep_core_3_8_q']}", flush=True)

json.dump(out, open(f"{E}/out/e2x_model_q.json", "w"), indent=1)
print(f"WROTE {E}/out/e2x_model_q.json")
