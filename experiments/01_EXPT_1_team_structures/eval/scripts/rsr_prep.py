# Phenix real-space refinement inputs (claim-A test 7, amendment 2 of out/section6_criteria.md; Section 2 refinement).
# For each map: half maps in the CORRECT hand (arm1 z-flipped) on the native grid, and 7S8L (chains R+A for local
# maps / pools, all chains for consensus maps / J278 classes) rigid-fitted (fitmap, 3 A, from the stored pose) and saved
# in the map's frame. Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/rsr_prep.py
# Out: eval_rep1/work/rsr/<key>/{h1.mrc, h2.mrc, start.pdb, info.json}
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
ALL = 'R,A,B,C,D,E'; RA = 'R,A'
P1 = f'{M}/arm1/deliverables'
L = [(k, h1, h2, flip, pose, RA if s == 'local' else ALL) for k, s, arm, job, h1, h2, flip, pose, fig in MAPS if k != 'ref_local']
L += [(f'arm1_pool{p}', f'{P1}/pool{p}/pool{p}_half_A.mrc', f'{P1}/pool{p}/pool{p}_half_B.mrc', True, a1, RA)
      for p in ('A_ring', 'B_compact', 'C_diffuse')]
L += [(f'arm3_{j}', f'{E}/maps/s6/{j}/{j}_volume_map_half_A.mrc', f'{E}/maps/s6/{j}/{j}_volume_map_half_B.mrc', False,
       poses['arm3_J265']['model_pos'], ALL) for j in ('J403', 'J404')]
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
for key, h1, h2, flip, pose, chains in L:
    wd = f'{E}/work/rsr/{key}'; os.makedirs(wd, exist_ok=True)
    run(session, 'close')
    mdl = one(run(session, f'open {E}/ref/7S8L.cif'))
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if flip:
        f1, f2 = one(run(session, f'volume flip #{v1.id_string} axis z')), one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}'); v1, v2 = f1, f2
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    for v in (v1, v2, vf): v.position = Place()
    run(session, f'delete #{mdl.id_string} & ~/{chains}'); run(session, f'delete #{mdl.id_string} & H')
    mdl.position = Place(matrix=np.array(pose)) if pose else Place()
    fr = run(session, f'fitmap #{mdl.id_string} inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
    cc = float(fr[0].correlation())
    run(session, f'save {wd}/h1.mrc models #{v1.id_string}'); run(session, f'save {wd}/h2.mrc models #{v2.id_string}')
    run(session, f'save {wd}/start.pdb models #{mdl.id_string} relModel #{v1.id_string}')
    json.dump({'key': key, 'h1': h1, 'h2': h2, 'flipped': flip, 'chains': chains, 'fit_cc_res3': cc,
               'step_A': float(v1.data.step[0]), 'box': [int(x) for x in v1.data.size]}, open(f'{wd}/info.json', 'w'), indent=1)
    print('PREP', key, chains, round(cc, 3), flush=True)
