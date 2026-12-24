"""EXPT_2 Section 5: Section-A FSC for every copied evaluator NU map.

Port of EXPT_1 scripts/s5_fsc.py. Method identical: the FSC core is not re-implemented here, it is the
text of this experiment's own Section A script (scripts/fsc_check.py) exec'd verbatim -- whole-model
7S8L mask, 5 A dilation + 6 A cosine edge, phase randomisation beyond the shell where the unmasked FSC
first drops below 0.8, correction applied from k0+2, native grid, linear interpolation of crossings.

Pose per map: start from the arm's own consensus pose (out/poses.json: arm1 J513, arm2 J511, arm3 J553)
and rigid-`fitmap` the whole 7S8L model (resolution 3 A) into (half_A + half_B)/2 of the new map. The
evaluator maps come out of the arm's own particle stack and reference volume, so they sit in the arm's
own frame; the fit only absorbs the sub-Angstrom drift of each refinement.

EXPT_2 difference from EXPT_1, recorded: NO map is z-flipped (EXPT_1 had to flip arm1). PI visual
determination 2026-12-04 found all three arms correctly handed.

In:  maps/s5/<key>/ (scripts/s5_pull_maps.py), out/poses.json, out/s5_jobs.json
Out: out/s5_fsc.json, out/s5_poses.json.  Rows are written by scripts/s5_rows.py, not here.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s5_fsc.py
"""
import glob
import json
import os

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage                                     # noqa: F401  (used by the exec'd core)

E = 'eval_rep1'
MODEL = '../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif'

poses = json.load(open(f'{E}/out/poses.json'))
# each arm's own final consensus pose; no flips in EXPT_2
START = {'arm1': poses['arm1_J513']['model_pos'],
         'arm2': poses['arm2_J511']['model_pos'],
         'arm3': poses['arm3_J743']['model_pos']}


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


PS = {}
MAPS = []
for d in sorted(glob.glob(f'{E}/maps/s5/*/DONE')):
    d = os.path.dirname(d)
    key = os.path.basename(d)
    arm = key.split('_')[0]
    h1 = glob.glob(f'{d}/*_volume_map_half_A.mrc')[0]
    h2 = h1.replace('half_A', 'half_B')
    p0 = START[arm]
    run(session, 'close')                                     # noqa: F821
    mdl = one(run(session, f'open {MODEL}'))                   # noqa: F821
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))   # noqa: F821
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} '        # noqa: F821
                          f'scaleFactors 0.5,0.5'))
    vf.position = Place()
    mdl.position = Place(matrix=np.array(p0))
    x0 = mdl.atoms.scene_coords.copy()
    fr = run(session, f'fitmap #{mdl.id_string} & ~H inMap #{vf.id_string} '    # noqa: F821
                      f'resolution 3 moveWholeMolecules true')
    PS[key] = {'model_pos': mdl.position.matrix.tolist(),
               'moved_rmsd_A': float(np.sqrt(((mdl.atoms.scene_coords - x0) ** 2).sum(1).mean())),
               'corr': float(fr[0].correlation()) if fr and hasattr(fr[0], 'correlation') else None,
               'h1': h1, 'h2': h2, 'flip': False,
               'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0])}
    print('POSE', key, round(PS[key]['moved_rmsd_A'], 2), PS[key]['corr'], flush=True)
    MAPS.append(('consensus', arm, key, h1, h2, PS[key]['model_pos']))

json.dump(PS, open(f'{E}/out/s5_poses.json', 'w'), indent=1)
run(session, 'close')                                         # noqa: F821

src = open(f'{E}/scripts/fsc_check.py').read()
# identical FSC code, run on MAPS above; fills `res` (and `rows`, unused here)
exec(src[src.index('mdl = run(session'):src.index('json.dump(res')])
json.dump(res, open(f'{E}/out/s5_fsc.json', 'w'), indent=0)   # noqa: F821
print('WROTE out/s5_fsc.json', len(res))                      # noqa: F821
