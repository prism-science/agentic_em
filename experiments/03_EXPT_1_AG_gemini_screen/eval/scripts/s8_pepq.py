"""EXPT_1_AG Section 8: fixed-model peptide Q-score on EVERY map of each arm's progress curve.
Checks BOTH hands on every map (records hand_flipped; honours arm2 z-flip and catches arm3 J953 pre-flip!).
Out: eval_rep1/out/s8_pepq.json
Run from EXPT_1_AG/: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s8_pepq.py
"""
import glob
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy.spatial import cKDTree  # noqa: F401 (used by exec'd qscores)

src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])

E = 'eval_rep1'
O = f'{E}/out'
REF = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


P = []
for fn in ('poses.json', 's5_poses.json'):
    p = f'{O}/{fn}'
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    d = d.get('poses', d)
    for v in d.values():
        if isinstance(v, dict) and v.get('model_pos'):
            P.append(v['model_pos'])
print(f'{len(P)} pose candidates', flush=True)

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
for arm in ('arm1', 'arm2', 'arm3'):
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
                fr = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
                cands.append((float(one(fr).correlation()), mdl.position.matrix.tolist()))
            cbest = max(cands)
            mdl.position = Place(matrix=np.array(cbest[1]))
            heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
            pep = heavy.filter(heavy.chain_ids == 'A')
            q = qscores(vf, pep.scene_coords, heavy.scene_coords)
            best[flip] = {'corr': cbest[0], 'pep_q': float(q.mean()),
                          'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0]),
                          'model_pos': cbest[1]}
        if max(best[False]['corr'], best[True]['corr']) < 0.65:
            # Neither hand matched stored poses (e.g., pre-flip / shifted frame): COM-centered global fallback
            for flip in (False, True):
                run(session, 'close')
                mdl = one(run(session, f'open {REF}'))
                v1, v2 = one(run(session, f'open {hv[0]}')), one(run(session, f'open {hv[1]}'))
                vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
                if flip:
                    vf = one(run(session, f'volume flip #{vf.id_string} axis z'))
                vf.position = Place()
                arr = vf.full_matrix()
                thr = np.percentile(arr[arr > 0], 98) if (arr > 0).any() else 0.0
                idx = np.argwhere(arr > thr)
                com_map = idx.mean(0)[::-1] * vf.data.step + vf.data.origin if len(idx) else np.array(vf.data.size) * vf.data.step / 2.0
                mdl.position = Place()
                heavy0 = mdl.atoms.filter(mdl.atoms.element_names != 'H')
                if 'local' in jt[job]:
                    heavy0 = heavy0.filter((heavy0.chain_ids == 'R') | (heavy0.chain_ids == 'A'))
                com_mdl = heavy0.scene_coords.mean(0)
                M = np.eye(4); M[:3, 3] = com_map - com_mdl
                mdl.position = Place(matrix=M[:3, :])
                run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 6 moveWholeMolecules true search 100 radius 25')
                g = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
                cc = float(one(g).correlation())
                if cc > best[flip]['corr']:
                    heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
                    pep = heavy.filter(heavy.chain_ids == 'A')
                    q = qscores(vf, pep.scene_coords, heavy.scene_coords)
                    best[flip] = {'corr': cc, 'pep_q': float(q.mean()),
                                  'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0]),
                                  'model_pos': mdl.position.matrix.tolist()}
        h = max(best, key=lambda k: best[k]['corr'])
        out[job] = {'arm': arm, 'type': jt[job], 'fit_set': cs, 'h': c['h'], 'gpuh': c['gpuh'],
                    'res_cs': c['res'], 'hand_flipped': h, 'corr': best[h]['corr'],
                    'corr_other_hand': best[not h]['corr'], 'pep_q': best[h]['pep_q'],
                    'step_A': best[h]['step_A'], 'box': best[h]['box'],
                    'model_pos': best[h]['model_pos']}
        print('PEPQ', arm, job, {k: (round(v, 3) if isinstance(v, float) else v)
                                 for k, v in out[job].items() if k != 'model_pos'}, flush=True)
        json.dump(out, open(f'{O}/s8_pepq.json', 'w'), indent=1)
print('WROTE', f'{O}/s8_pepq.json', flush=True)
