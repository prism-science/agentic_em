"""Section 8 "peptide resolved" milestone: peptide Q-score on EVERY map of each arm's progress curve.

Port of EXPT_1 scripts/s8_pepq.py. The scoring is identical to Section 2 (s2_fit_q.py), so a curve
point and a headline map are on one scale:
    full = (half A + half B)/2, native grid, unfiltered; deposited 7S8L; rigid fitmap at 3 A;
    Pintilie Q over every peptide (chain A) heavy atom.
Fit set: /R + /A for local refinements, all chains otherwise (from the job's CryoSPARC type).

EXPT_2 differences, all deliberate:
  * HALF MAPS come from out/maps.json (Sections 1b/2), out/sp_fullmaps.json (produced tier) and
    out/s8_maps.json (scripts/s8_pull_maps.py), not EXPT_1's hand-written `known` table.
  * POSE CANDIDATES come from out/poses.json + out/sp_poses.json + out/s5_poses.json. EXPT_1 also
    seeded arm1_J189_pose.json and arm1_axis_flip.json; neither exists here, because EXPT_2's arm1 is
    not mirrored.
  * JOB TYPES come from tmp/s8_jobs/<uid>/job.json (scripts/s8_pull_jobs.py), not tmp/s5_jobs.
  * BOTH HANDS are still scored. The PI's visual check (2026-12-04) found every EXPT_2 arm correctly
    handed, and no map in Sections 1b/2 needed a z-flip -- so the flipped hand is expected to lose
    everywhere. It is kept as a CHECK, not an assumption: if a curve map ever won flipped, that would
    be a real finding about that job, and asserting handedness instead of measuring it would hide it.

Resumable: already-scored jobs in out/s8_pepq.json are skipped, and the file is rewritten after each.

Out: out/s8_pepq.json

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s8_pepq.py
"""
import glob
import json
import os

import numpy as np
from chimerax.core.commands import run
from scipy.spatial import cKDTree   # used by qscores(), exec'd in from s2_fit_q.py
from chimerax.geometry import Place

# reuse Section 2's Q-score implementation verbatim -- same function, not a copy
src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])          # FIB, qscores

E = 'eval_rep1'
O = f'{E}/out'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


# ---- pose candidates: every validated placement we already have -------------------------------
P = []
for fn in ('poses.json', 'sp_poses.json', 's5_poses.json'):
    p = f'{O}/{fn}'
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    d = d.get('poses', d)
    for v in d.values():
        if isinstance(v, dict) and v.get('model_pos'):
            P.append(v['model_pos'])
print(f'{len(P)} pose candidates')

# ---- where each job's half maps live ------------------------------------------------------------
_M = {}
for fn in ('maps.json', 's8_maps.json'):
    p = f'{O}/{fn}'
    if os.path.exists(p):
        for k, v in json.load(open(p)).items():
            if v.get('files'):
                _M[v['job']] = (k, v['files'])


def halves(job):
    if job in _M:
        key, fs = _M[job]
        a = sorted(f for f in fs if 'half_A' in f or 'half-A' in f)
        b = sorted(f for f in fs if 'half_B' in f or 'half-B' in f)
        pick = lambda c: ([x for x in c if '_volume_map_half_' in x] or c)
        a, b = pick(a), pick(b)
        if a and b:
            return [f'{E}/maps/{key}/{a[-1]}', f'{E}/maps/{key}/{b[-1]}']
    g = lambda s: sorted(glob.glob(f'{E}/maps/*_{job}/*half_{s}.mrc'))
    a, b = g('A'), g('B')
    return [a[-1], b[-1]] if a and b else None


route = json.load(open(f'{O}/s8_route.json'))
jt = {}
for arm in route:
    for c in route[arm]['curve']:
        u = c['job']
        jt[u] = json.load(open(f'tmp/s8_jobs/{u}/job.json'))['spec']['type']

out = json.load(open(f'{O}/s8_pepq.json')) if os.path.exists(f'{O}/s8_pepq.json') else {}
for arm in ('arm1', 'arm2', 'arm3'):
    for c in route[arm]['curve']:
        job = c['job']
        if job in out:
            continue
        hv = halves(job)
        if not hv:
            print('MISSING', job, flush=True)
            continue
        ch = ['R', 'A'] if 'local' in jt[job] else ['R', 'A', 'B', 'C', 'D', 'E']
        cs = ','.join(ch)
        best = {}
        for flip in (False, True):
            run(session, 'close')
            mdl = one(run(session, f'open {REF}'))
            v1, v2 = one(run(session, f'open {hv[0]}')), one(run(session, f'open {hv[1]}'))
            vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
            if flip:
                vf = one(run(session, f'volume flip #{vf.id_string} axis z'))
            vf.position = Place()
            cands = []
            for p in P:
                mdl.position = Place(matrix=np.array(p))
                fr = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} '
                                  f'resolution 3 moveWholeMolecules true')
                cands.append((float(one(fr).correlation()), mdl.position.matrix.tolist()))
            cbest = max(cands)
            if cbest[0] < 0.6:                       # no stored pose fits: fall back to a global search
                mdl.position = Place()
                run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 6 '
                             f'moveWholeMolecules true search 60 radius 200')
                g = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} '
                                 f'resolution 3 moveWholeMolecules true')
                cands.append((float(one(g).correlation()), mdl.position.matrix.tolist()))
                cbest = max(cands)
            mdl.position = Place(matrix=np.array(cbest[1]))
            heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
            pep = heavy.filter(heavy.chain_ids == 'A')
            q = qscores(vf, pep.scene_coords, heavy.scene_coords)
            best[flip] = {'corr': cbest[0], 'pep_q': float(q.mean()),
                          'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0])}
        h = max(best, key=lambda k: best[k]['corr'])
        out[job] = {'arm': arm, 'type': jt[job], 'fit_set': cs, 'h': c['h'], 'gpuh': c['gpuh'],
                    'res_cs': c['res'], 'hand_flipped': h, 'corr': best[h]['corr'],
                    'corr_other_hand': best[not h]['corr'], 'pep_q': best[h]['pep_q'],
                    'step_A': best[h]['step_A'], 'box': best[h]['box']}
        print('PEPQ', arm, job, json.dumps({k: (round(v, 3) if isinstance(v, float) else v)
                                            for k, v in out[job].items()}), flush=True)
        json.dump(out, open(f'{O}/s8_pepq.json', 'w'), indent=1)
print('WROTE', f'{O}/s8_pepq.json')
