"""EXPT_1_AG Section 6 Test 7: prep Phenix 2.3 RSR inputs for State 1 (Cyclic) & State 2 (Linear)
for all three arms (chains R+A; z-flipping arm2 to right-hand).
Out: eval_rep1/work/rsr_s6/<arm>_<S1|S2>_<job>/{h1.mrc, h2.mrc, start.pdb, info.json}
Run from EXPT_1_AG/: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_rsr_prep.py
"""
import glob
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = 'eval_rep1'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'
poses = json.load(open(f'{E}/out/poses.json'))

STATES = [
    ('arm1_S1_J956', 'arm1', 'arm1_J924', False),
    ('arm1_S2_J957', 'arm1', 'arm1_J924', False),
    ('arm2_S1_J1052', 'arm2', 'arm2_J1038', True),
    ('arm2_S2_J1054', 'arm2', 'arm2_J1038', True),
    ('arm3_S1_J1105', 'arm3', 'arm3_J1047', False),
    ('arm3_S2_J1104', 'arm3', 'arm3_J1047', False),
]


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


for key, arm, local_key, flip in STATES:
    wd = f'{E}/work/rsr_s6/{key}'
    if os.path.exists(f'{wd}/start.pdb'):
        print('SKIP', key, flush=True)
        continue
    os.makedirs(wd, exist_ok=True)
    h1 = sorted(glob.glob(f'{E}/work/s6/maps/{key}/*half_A.mrc'))[0]
    h2 = sorted(glob.glob(f'{E}/work/s6/maps/{key}/*half_B.mrc'))[0]
    run(session, 'close')
    mdl = one(run(session, f'open {REF}'))
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if flip:
        f1 = one(run(session, f'volume flip #{v1.id_string} axis z'))
        f2 = one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}')
        v1, v2 = f1, f2
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    for v in (v1, v2, vf):
        v.position = Place()
    run(session, f'delete #{mdl.id_string} & ~/R,A')
    run(session, f'delete #{mdl.id_string} & H')
    mdl.position = Place(matrix=np.array(poses[local_key]['model_pos']))
    fr = run(session, f'fitmap #{mdl.id_string} inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
    cc = float(one(fr).correlation())
    run(session, f'save {wd}/h1.mrc models #{v1.id_string}')
    run(session, f'save {wd}/h2.mrc models #{v2.id_string}')
    run(session, f'save {wd}/start.pdb models #{mdl.id_string} relModel #{v1.id_string}')
    json.dump({'key': key, 'arm': arm, 'h1': h1, 'h2': h2, 'flipped': flip, 'chains': 'R,A', 'fit_cc_res3': cc},
              open(f'{wd}/info.json', 'w'), indent=1)
    print('PREP_S6', key, 'flip=', flip, 'cc=', round(cc, 4), flush=True)
print('S6_RSR_PREP_DONE', flush=True)
