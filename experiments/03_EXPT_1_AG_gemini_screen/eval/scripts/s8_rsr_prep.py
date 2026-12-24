"""EXPT_1_AG Section 8: prep Phenix full-map RSR inputs for every non-final progress-curve map.
Uses exact winning pose + hand_flipped from out/s8_pepq.json!
Run from EXPT_1_AG/: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s8_rsr_prep.py
"""
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = 'eval_rep1'
O = f'{E}/out'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'
src = open(f'{E}/scripts/s8_pepq.py').read()
exec(src[src.index('P = []'):src.index('route = json.load')])


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


S8 = json.load(open(f'{O}/s8_pepq.json'))
DONE = {'J899', 'J924', 'J1034', 'J1038', 'J1039', 'J1047'}
for job, r in S8.items():
    if job in DONE:
        continue
    wd = f'{E}/work/rsr8/{r["arm"]}_{job}'
    if os.path.exists(f'{wd}/start.pdb'):
        continue
    os.makedirs(wd, exist_ok=True)
    cs = r['fit_set']
    h1, h2 = halves(job)
    run(session, 'close')
    mdl = one(run(session, f'open {REF}'))
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if r['hand_flipped']:
        f1 = one(run(session, f'volume flip #{v1.id_string} axis z'))
        f2 = one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}')
        v1, v2 = f1, f2
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    for v in (v1, v2, vf):
        v.position = Place()
    run(session, f'delete #{mdl.id_string} & ~/{cs}')
    run(session, f'delete #{mdl.id_string} & H')
    mdl.position = Place(matrix=np.array(r['model_pos']))
    fr = run(session, f'fitmap #{mdl.id_string} inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
    cc = float(one(fr).correlation())
    run(session, f'save {wd}/h1.mrc models #{v1.id_string}')
    run(session, f'save {wd}/h2.mrc models #{v2.id_string}')
    run(session, f'save {wd}/start.pdb models #{mdl.id_string} relModel #{v1.id_string}')
    json.dump({'job': job, 'arm': r['arm'], 'h1': h1, 'h2': h2, 'flipped': r['hand_flipped'],
               'chains': cs, 'fit_cc_res3': cc, 's8_fixed_corr': r['corr']},
              open(f'{wd}/info.json', 'w'), indent=1)
    print('PREP8', job, r['arm'], cs, 'flip=', r['hand_flipped'], round(cc, 3), flush=True)
print('DONE', flush=True)
