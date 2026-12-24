"""EXPT_1_AG Section 5: Section-A FSC for every copied evaluator NU map.

Port of EXPT_2 scripts/s5_fsc.py, respecting arm2 z-flip (out/hand_verdict.json).
Execs this experiment's own Section A script (scripts/fsc_check.py) verbatim.

Run from EXPT_1_AG/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s5_fsc.py
"""
import glob
import json
import os

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage  # noqa: F401 (used by exec'd fsc_check.py)

E = 'eval_rep1'
MODEL = '../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif'

poses = json.load(open(f'{E}/out/poses.json'))
START = {
    'arm1': (poses['arm1_J899']['model_pos'], bool(poses['arm1_J899']['flip'])),
    'arm2': (poses['arm2_J1034']['model_pos'], bool(poses['arm2_J1034']['flip'])),
    'arm3': (poses['arm3_J1039']['model_pos'], bool(poses['arm3_J1039']['flip'])),
}


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


PS = {}
MAPS = []
for d in sorted(glob.glob(f'{E}/maps/s5/*/DONE')):
    d = os.path.dirname(d)
    key = os.path.basename(d)
    arm = key.split('_')[0]
    h1 = sorted(glob.glob(f'{d}/*_volume_map_half_A.mrc'))[-1]
    h2 = h1.replace('half_A', 'half_B')
    p0, flip = START[arm]
    run(session, 'close')
    mdl = one(run(session, f'open {MODEL}'))
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if flip:
        f1 = one(run(session, f'volume flip #{v1.id_string} axis z'))
        f2 = one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}')
        v1, v2 = f1, f2
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    vf.position = Place()
    mdl.position = Place(matrix=np.array(p0))
    x0 = mdl.atoms.scene_coords.copy()
    fr = run(session, f'fitmap #{mdl.id_string} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
    PS[key] = {
        'model_pos': mdl.position.matrix.tolist(),
        'moved_rmsd_A': float(np.sqrt(((mdl.atoms.scene_coords - x0) ** 2).sum(1).mean())),
        'corr': float(fr[0].correlation()) if fr and hasattr(fr[0], 'correlation') else None,
        'h1': h1, 'h2': h2, 'flip': flip,
        'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0]),
    }
    print('POSE', key, 'flip=', flip, 'rmsd=', round(PS[key]['moved_rmsd_A'], 2), 'corr=', round(PS[key]['corr'] or 0, 4), flush=True)
    # Matches EXPT_1_AG fsc_check.py MAPS tuple: (key, st_, arm, job, h1, h2, flip, mpos, _fk)
    MAPS.append((key, 'consensus', arm, key, h1, h2, flip, PS[key]['model_pos'], None))

json.dump(PS, open(f'{E}/out/s5_poses.json', 'w'), indent=1)
run(session, 'close')

src = open(f'{E}/scripts/fsc_check.py').read()
exec(src[src.index('mdl = one(run(session'):src.index('json.dump(res')])
json.dump(res, open(f'{E}/out/s5_fsc.json', 'w'), indent=0)
print('WROTE out/s5_fsc.json', len(res))
