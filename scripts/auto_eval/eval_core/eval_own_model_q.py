"""Compute Pintilie 2020 Q-scores for each run's own delivered atomic models on its target raw unsharpened map."""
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

BB = ["N", "CA", "C", "O"]


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


mod_man_p = f"{E}/out/models_manifest.json"
out_p = f"{E}/out/own_model_q.json"
if not os.path.exists(mod_man_p):
    print("No models_manifest.json; skipping own-model Q.", flush=True)
else:
    mods = json.load(open(mod_man_p))
    vs7 = json.load(open(f"{E}/out/own_models_vs_7s8l.json")) if os.path.exists(f"{E}/out/own_models_vs_7s8l.json") else {}
    out = json.load(open(out_p)) if os.path.exists(out_p) else {}
    for mkey, mv in sorted(mods.items()):
        if mkey in out:
            print(f"OWN_Q SKIP {mkey} (cached)", flush=True)
            continue
        map_key = mv.get("map_key")
        mod_path = mv.get("model_path")
        map_path = f"{E}/maps/{map_key}/full.mrc"
        if not map_key or not os.path.exists(map_path) or not os.path.exists(mod_path):
            continue
        run(session, "close")
        vf = one(run(session, f"open {map_path}"))
        mdl = one(run(session, f"open {mod_path}"))
        heavy = mdl.atoms.filter(mdl.atoms.element_names != "H")
        if len(heavy) == 0:
            continue
        q = qscores(vf, heavy.scene_coords, heavy.scene_coords)
        cids = heavy.chain_ids
        names = heavy.names
        resn = np.array([f"{a.residue.name}{a.residue.number}" for a in heavy])
        chains = sorted(set(cids))
        q_chain = {c: round(float(q[cids == c].mean()), 4) for c in chains}
        q_chain_bb = {c: round(float(q[(cids == c) & np.isin(names, BB)].mean()), 4) for c in chains}

        # Identify peptide chain ID from own_models_vs_7s8l (works whether chain A or P!)
        pep_cid = None
        for cname, cv in (vs7.get(mkey, {}).get("chains") or {}).items():
            if cname == "Cortistatin-14":
                pep_cid = cv.get("mod_chain")
                break
        pep_q = round(float(q[cids == pep_cid].mean()), 4) if pep_cid and (cids == pep_cid).any() else None
        out[mkey] = {
            "run": mv["run"],
            "map_key": map_key,
            "q_overall": round(float(q.mean()), 4),
            "q_chain": q_chain,
            "q_chain_bb": q_chain_bb,
            "pep_chain": pep_cid,
            "pep_q_mean": pep_q,
        }
        print(f"OWN_Q {mkey:36s}: overall={out[mkey]['q_overall']} chains={q_chain} pep({pep_cid})={pep_q}", flush=True)
    json.dump(out, open(out_p, "w"), indent=1)
    print(f"WROTE {out_p} ({len(out)} models)", flush=True)
