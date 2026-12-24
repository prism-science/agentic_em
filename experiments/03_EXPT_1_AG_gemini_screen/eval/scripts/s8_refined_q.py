"""EXPT_1_AG Section 8 refined-model milestone: peptide mean Q on each curve map's OWN Phenix-refined model."""
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place  # noqa: F401
from scipy.spatial import cKDTree  # noqa: F401

src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])
E = 'eval_rep1'
O = f'{E}/out'


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


S8 = json.load(open(f'{O}/s8_pepq.json'))
FINAL = {
    'J899': 'arm1_J899', 'J924': 'arm1_J924',
    'J1034': 'arm2_J1034', 'J1038': 'arm2_J1038',
    'J1039': 'arm3_J1039', 'J1047': 'arm3_J1047',
}
out = json.load(open(f'{O}/s8_pepq_refined.json')) if os.path.exists(f'{O}/s8_pepq_refined.json') else {}
for job, r in S8.items():
    if job in out:
        continue
    wd = f'{E}/work/rsr/{FINAL[job]}' if job in FINAL else f'{E}/work/rsr8/{r["arm"]}_{job}'
    if not os.path.exists(f'{wd}/rsr_full.pdb'):
        print('MISSING', job, flush=True)
        continue
    run(session, 'close')
    v1, v2 = one(run(session, f'open {wd}/h1.mrc')), one(run(session, f'open {wd}/h2.mrc'))
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    mdl = one(run(session, f'open {wd}/rsr_full.pdb'))
    heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
    pep = heavy.filter(heavy.chain_ids == 'A')
    q = qscores(vf, pep.scene_coords, heavy.scene_coords)
    out[job] = dict({k: v for k, v in r.items() if k != 'model_pos'},
                    pep_q=float(q.mean()), pep_q_fixed=r['pep_q'],
                    model=f'{wd}/rsr_full.pdb',
                    d_fsc_phenix=float(open(f'{wd}/d_fsc.txt').read()))
    print('RQ8', r['arm'], job, round(r['pep_q'], 3), '->', round(float(q.mean()), 3), flush=True)
    json.dump(out, open(f'{O}/s8_pepq_refined.json', 'w'), indent=1)
print('WROTE', len(out), flush=True)
