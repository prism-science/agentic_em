# EXPT_2 Section 8 refined-model milestone: peptide mean Q of every progress-curve map on ITS OWN
# Phenix-refined model (work/rsr8/<arm>_<job>/rsr_full.pdb; the six finals from work/rsr/<key>/).
# Same Q code and same map as Section 2: full = (h1+h2)/2, unsharpened, native grid, model's frame.
# EXPT_2 difference: FINAL maps job -> work/rsr key are EXPT_2's own six.
# Out: out/s8_pepq_refined.json (fields of out/s8_pepq.json; pep_q = refined value, pep_q_fixed kept)
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s8_refined_q.py
import json, os
import numpy as np                  # used by FIB/RAD and qscores(), exec'd in from s2_fit_q.py
from chimerax.core.commands import run
from chimerax.geometry import Place # used by qscores()'s interpolated_values call
from scipy.spatial import cKDTree   # used by qscores(), exec'd in from s2_fit_q.py

src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])        # FIB, qscores
E = 'eval_rep1'; O = f'{E}/out'


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


S8 = json.load(open(f'{O}/s8_pepq.json'))
# Progress-curve maps get their own refinement in work/rsr8/; only the six FINALS reuse the
# refinements already made in work/rsr/. arm3 = rep3 from 2026-12-08.
FINAL = {'J513': 'arm1_J513', 'J483': 'arm1_J483', 'J511': 'arm2_J511',
         'J545': 'arm2_J545', 'J743': 'arm3_J743', 'J726': 'arm3_J726'}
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
    out[job] = dict(r, pep_q=float(q.mean()), pep_q_fixed=r['pep_q'], model=f'{wd}/rsr_full.pdb',
                    d_fsc_phenix=float(open(f'{wd}/d_fsc.txt').read()))
    print('RQ8', r['arm'], job, round(r['pep_q'], 3), '->', round(float(q.mean()), 3), flush=True)
    json.dump(out, open(f'{O}/s8_pepq_refined.json', 'w'), indent=1)
print('WROTE', len(out))
