# Peptide Q-scores on each map's OWN refined model (Phenix RSR full-map model, work/rsr/<key>/rsr_full.pdb; out/rsr.json),
# instead of the deposited 7S8L rigid-fitted into every map (s2_fit_q.py). The deposited model was built into the published
# map, which favours it; a model refined into each map removes that bias (PI 2026-12-03).
# Same Q-score code (s2_fit_q.py qscores: Pintilie et al. 2020) and same map as Section 2: full = (half A + half B)/2,
# unsharpened, native grid (work/rsr/<key>/h1.mrc, h2.mrc: the map's half maps in the correct hand, in the model's frame).
# Reference atoms for the Q point selection = all heavy atoms of the refined model (all chains for consensus maps, R + A
# for local maps, as refined).
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s2_refined_q.py   -> out/s2_refined_q.json
import json, numpy as np
from scipy.spatial import cKDTree
from chimerax.geometry import Place
from chimerax.core.commands import run
src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])                                     # FIB, qscores
E = 'eval_rep1'; W = f'{E}/work/rsr'
BB = ['N', 'CA', 'C', 'O']
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
out = {}
# arm3 = rep3 from 2026-12-08: consensus J743, local J726 (the better of the two local refinements it
# ran and dropped). See runs.py SWAP_NOTE.
for key in ('ref_consensus', 'arm1_J513', 'arm2_J511', 'arm3_J743', 'arm1_J483', 'arm2_J545', 'arm3_J726'):
    run(session, 'close')
    v1, v2 = one(run(session, f'open {W}/{key}/h1.mrc')), one(run(session, f'open {W}/{key}/h2.mrc'))
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    mdl = one(run(session, f'open {W}/{key}/rsr_full.pdb'))
    heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H'); pep = heavy.filter(heavy.chain_ids == 'A')
    q = qscores(vf, pep.scene_coords, heavy.scene_coords)
    names = pep.names; resn = np.array([f'{a.residue.name}{a.residue.number}' for a in pep])
    order = []
    for r in resn:
        if r not in order: order.append(r)
    prof = {r: {'all': float(q[resn == r].mean()), 'bb': float(q[(resn == r) & np.isin(names, BB)].mean()),
                'sc': float(q[(resn == r) & ~np.isin(names, BB)].mean()) if ((resn == r) & ~np.isin(names, BB)).any() else None} for r in order}
    out[key] = {'model': f'{W}/{key}/rsr_full.pdb', 'pep_q_mean': float(q.mean()), 'pep_profile': prof,
                'q_atoms_peptide': [[str(resn[i]), str(names[i]), float(q[i])] for i in range(len(q))]}
    print('RQ', key, round(float(q.mean()), 3), flush=True)
json.dump(out, open(f'{E}/out/s2_refined_q.json', 'w'), indent=1); print('WROTE')
