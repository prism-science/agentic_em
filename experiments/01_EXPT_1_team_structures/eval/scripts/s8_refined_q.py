# Section 8 refined-model milestone: peptide mean Q of every progress-curve map on its own Phenix-refined model
# (work/rsr8/<arm>_<job>/rsr_full.pdb from scripts/s8_rsr_run.sh; the 6 final maps from work/rsr/<key>/rsr_full.pdb).
# Same Q code and map as Section 2 / s2_refined_q.py: full = (h1 + h2)/2, unsharpened, native grid, in the model's frame.
# Out: out/s8_pepq_refined.json (same fields as out/s8_pepq.json, pep_q = refined-model value; pep_q_fixed kept).
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s8_refined_q.py
import json, os, numpy as np
from scipy.spatial import cKDTree
from chimerax.core.commands import run
from chimerax.geometry import Place
src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])                                     # FIB, qscores
E = 'eval_rep1'; O = f'{E}/out'
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
S8 = json.load(open(f'{O}/s8_pepq.json'))
FINAL = {'J189': 'arm1_J189', 'J264': 'arm2_J264', 'J265': 'arm3_J265', 'J203': 'arm1_J203', 'J285': 'arm2_J285', 'J288': 'arm3_J288'}
out = json.load(open(f'{O}/s8_pepq_refined.json')) if os.path.exists(f'{O}/s8_pepq_refined.json') else {}
for job, r in S8.items():
    if job in out: continue
    wd = f'{E}/work/rsr/{FINAL[job]}' if job in FINAL else f'{E}/work/rsr8/{r["arm"]}_{job}'
    if not os.path.exists(f'{wd}/rsr_full.pdb'): print('MISSING', job, flush=True); continue
    run(session, 'close')
    v1, v2 = one(run(session, f'open {wd}/h1.mrc')), one(run(session, f'open {wd}/h2.mrc'))
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    mdl = one(run(session, f'open {wd}/rsr_full.pdb'))
    heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H'); pep = heavy.filter(heavy.chain_ids == 'A')
    q = qscores(vf, pep.scene_coords, heavy.scene_coords)
    out[job] = dict(r, pep_q=float(q.mean()), pep_q_fixed=r['pep_q'], model=f'{wd}/rsr_full.pdb',
                    d_fsc_phenix=float(open(f'{wd}/d_fsc.txt').read()))
    print('RQ8', r['arm'], job, round(r['pep_q'], 3), '->', round(float(q.mean()), 3), flush=True)
    json.dump(out, open(f'{O}/s8_pepq_refined.json', 'w'), indent=1)
print('WROTE', len(out))
