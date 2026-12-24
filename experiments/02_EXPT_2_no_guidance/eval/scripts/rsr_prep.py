# EXPT_2 Phenix real-space refinement inputs (Section 2 refinement; same protocol EXPT_1 used for
# claim-A test 7 / Section 2). Port of EXPT_1 eval_rep1/scripts/rsr_prep.py.
#
# For each map: half maps on the NATIVE grid, and 7S8L (chains R+A for local maps, all chains for
# consensus maps) rigid-fitted (fitmap, 3 A, from the stored pose) and saved in the map's frame.
#
# EXPT_2 differences from EXPT_1's list, all structural rather than methodological:
#   * NO map is z-flipped (PI visual determination 2026-12-04; EXPT_1 flipped arm1's). The flip branch
#     is kept so the code stays a line-for-line port, but no entry sets it.
#   * no arm1 pool maps: EXPT_1's arm1 delivered pool{A_ring,B_compact,C_diffuse}; EXPT_2's arm1
#     delivered a single consensus + local pair, so there is nothing to add.
#   * no arm3 J403/J404: those were EXPT_1 Section-6 hetero classes with no EXPT_2 counterpart.
#   * ref_local is excluded exactly as in EXPT_1 -- it shares EMD-24896's half maps with ref_consensus,
#     so refining it again would duplicate the reference arm.
#
# Run from EXPT_2/:
#   chimerax --nogui --offscreen --exit --script eval_rep1/scripts/rsr_prep.py
# Out: eval_rep1/work/rsr/<key>/{h1.mrc, h2.mrc, start.pdb, info.json}
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
REF7S8L = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'
ALL = 'R,A,B,C,D,E'; RA = 'R,A'
L = [(k, h1, h2, flip, pose, RA if s == 'local' else ALL)
     for k, s, arm, job, h1, h2, flip, pose, fig in MAPS if k != 'ref_local']
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
for key, h1, h2, flip, pose, chains in L:
    wd = f'{E}/work/rsr/{key}'; os.makedirs(wd, exist_ok=True)
    if os.path.exists(f'{wd}/info.json'):
        print('SKIP', key, flush=True); continue
    run(session, 'close')
    mdl = one(run(session, f'open {REF7S8L}'))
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
