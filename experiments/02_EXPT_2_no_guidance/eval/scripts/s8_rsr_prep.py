# EXPT_2 Section 8, refined-model version of the "peptide resolved" milestone (PI 2026-12-03: both a
# fixed-deposited-model and an own-refined-model version). Builds Phenix inputs for every map on the
# progress curve that has no refined model yet; the six final maps already have one in work/rsr/.
#
# Per map, as rsr_prep.py: half maps in the correct hand (hand from out/s8_pepq.json, which checked
# BOTH hands), deposited 7S8L (R+A for local refinements, all chains otherwise) rigid-fitted at 3 A
# from the best stored pose, saved in the half maps' frame.
#
# EXPT_2 differences: DONE is EXPT_2's own six refined finals; the reference model path is EXPT_1's
# shared ref/ copy; no map is expected to be flipped (PI visual check 2026-12-04) but the flag from
# s8_pepq.json is honoured rather than assumed.
#
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s8_rsr_prep.py
#   -> eval_rep1/work/rsr8/<arm>_<job>/
import json, os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = 'eval_rep1'; O = f'{E}/out'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'
src = open(f'{E}/scripts/s8_pepq.py').read()
exec(src[src.index('P = []'):src.index('route = json.load')])        # P, _M, halves()


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


S8 = json.load(open(f'{O}/s8_pepq.json'))
DONE = {'J513', 'J483', 'J511', 'J545', 'J553', 'J593'}              # already refined in work/rsr/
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
    best = None
    for p in P:
        mdl.position = Place(matrix=np.array(p))
        fr = run(session, f'fitmap #{mdl.id_string} inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
        c = float(one(fr).correlation())
        if best is None or c > best[0]:
            best = (c, mdl.position.matrix.copy())
    mdl.position = Place(matrix=best[1])
    run(session, f'save {wd}/h1.mrc models #{v1.id_string}')
    run(session, f'save {wd}/h2.mrc models #{v2.id_string}')
    run(session, f'save {wd}/start.pdb models #{mdl.id_string} relModel #{v1.id_string}')
    json.dump({'job': job, 'arm': r['arm'], 'h1': h1, 'h2': h2, 'flipped': r['hand_flipped'],
               'chains': cs, 'fit_cc_res3': best[0], 's8_fixed_corr': r['corr']},
              open(f'{wd}/info.json', 'w'), indent=1)
    print('PREP8', job, r['arm'], cs, round(best[0], 3), round(r['corr'], 3), flush=True)
print('DONE')
