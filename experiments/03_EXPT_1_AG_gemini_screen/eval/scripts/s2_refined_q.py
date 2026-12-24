# EXPT_1_AG Peptide Q-scores on each map's OWN Phenix-refined model (work/rsr/<key>/rsr_full.pdb).
# Run from EXPT_1_AG/: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s2_refined_q.py
import json
import os
import numpy as np
from scipy.spatial import cKDTree
from chimerax.geometry import Place
from chimerax.core.commands import run

src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])

E = 'eval_rep1'
W = f'{E}/work/rsr'
BB = ['N', 'CA', 'C', 'O']
full = json.load(open(f'{E}/out/fullmaps.json'))
keys = ['ref_consensus'] + sorted(k for k in full if full[k]['set'] == 'consensus') + sorted(k for k in full if full[k]['set'] == 'local')


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


out = {}
for key in keys:
    if not os.path.exists(f'{W}/{key}/rsr_full.pdb'):
        print('MISSING', key, flush=True)
        continue
    run(session, 'close')
    v1, v2 = one(run(session, f'open {W}/{key}/h1.mrc')), one(run(session, f'open {W}/{key}/h2.mrc'))
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    mdl = one(run(session, f'open {W}/{key}/rsr_full.pdb'))
    heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
    pep = heavy.filter(heavy.chain_ids == 'A')
    q = qscores(vf, pep.scene_coords, heavy.scene_coords)
    names = pep.names
    resn = np.array([f'{a.residue.name}{a.residue.number}' for a in pep])
    order = []
    for r in resn:
        if r not in order:
            order.append(r)
    prof = {
        r: {
            'all': float(q[resn == r].mean()),
            'bb': float(q[(resn == r) & np.isin(names, BB)].mean()),
            'sc': float(q[(resn == r) & ~np.isin(names, BB)].mean()) if ((resn == r) & ~np.isin(names, BB)).any() else None,
        }
        for r in order
    }
    out[key] = {'model': f'{W}/{key}/rsr_full.pdb', 'pep_q_mean': float(q.mean()), 'pep_profile': prof,
                'q_atoms_peptide': [[str(resn[i]), str(names[i]), float(q[i])] for i in range(len(q))]}
    print('RQ', key, round(float(q.mean()), 4), flush=True)

json.dump(out, open(f'{E}/out/s2_refined_q.json', 'w'), indent=1)
print('WROTE', f'{E}/out/s2_refined_q.json')
