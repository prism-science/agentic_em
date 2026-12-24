# Section 8, "peptide resolved" milestone. Run in ChimeraX:
#   chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/s8_pepq.py"
# Every map on the Section-8 progress curve (out/s8_route.json) gets the SAME treatment as Section 2 (s2_fit_q.py):
#   full = (half A + half B)/2, native grid, unfiltered; deposited 7S8L; rigid-body fitmap at 3 A; Pintilie Q of every
#   peptide (chain A) heavy atom. Fit set: all chains for consensus refinements, /R + /A for local refinements.
# Placement and hand (checked for EVERY map, both hands): start from every stored pose (out/poses.json, s5_poses.json,
#   arm1_J189_pose.json, arm1_axis_flip.json) in the unflipped and the z-flipped map, fitmap at 3 A from each; if the best
#   correlation is < 0.6, add a global search (60 starts, 6 A). Keep the best; record the best of each hand.
# Out: out/s8_pepq.json
import json, os, glob, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy.spatial import cKDTree
src = open('eval_rep1/scripts/s2_fit_q.py').read()
exec(src[src.index('# Fibonacci sphere'):src.index('def one(x)')])                                     # FIB, qscores
E = 'eval_rep1'; O = f'{E}/out'
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
P = []
for k, v in json.load(open(f'{O}/poses.json')).items(): P.append(v['model_pos'])
for k, v in json.load(open(f'{O}/s5_poses.json')).items(): P.append(v['model_pos'])
P.append(json.load(open(f'{O}/arm1_J189_pose.json'))['model_pos']); P.append(json.load(open(f'{O}/arm1_axis_flip.json'))['model_pos'])
route = json.load(open(f'{O}/s8_route.json'))
known = {'J189': ('maps/arm1/J189/J189_008_volume_map_half_A.mrc', 'maps/arm1/J189/J189_008_volume_map_half_B.mrc'),
         'J203': ('maps/arm1/deliverables/parent_all_particles_J203/J203_local_refine_half_A.mrc', 'maps/arm1/deliverables/parent_all_particles_J203/J203_local_refine_half_B.mrc'),
         'J264': ('maps/arm2/deliverables/J264_consensus/J264_half_map_A.mrc', 'maps/arm2/deliverables/J264_consensus/J264_half_map_B.mrc'),
         'J285': ('maps/arm2/deliverables/J285_receptor_local/J285_half_map_A.mrc', 'maps/arm2/deliverables/J285_receptor_local/J285_half_map_B.mrc'),
         'J265': ('maps/arm3/deliverables/map1_consensus_J265/J265_008_volume_map_half_A.mrc', 'maps/arm3/deliverables/map1_consensus_J265/J265_008_volume_map_half_B.mrc'),
         'J288': ('maps/arm3/J288/J288_003_volume_map_half_A.mrc', 'maps/arm3/J288/J288_003_volume_map_half_B.mrc')}
def halves(job):
    if job in known: return [f'{E}/{x}' for x in known[job]]
    a = sorted(glob.glob(f'{E}/maps/s8/{job}/*half_A.mrc')); b = sorted(glob.glob(f'{E}/maps/s8/{job}/*half_B.mrc'))
    return [a[-1], b[-1]] if a and b else None
jt = {}
for u in {c['job'] for a in route for c in route[a]['curve']}:
    jt[u] = json.load(open(f'tmp/s5_jobs/{u}/job.json'))['spec']['type']
out = json.load(open(f'{O}/s8_pepq.json')) if os.path.exists(f'{O}/s8_pepq.json') else {}
for arm in ('arm1', 'arm2', 'arm3'):
    for c in route[arm]['curve']:
        job = c['job']
        if job in out: continue
        hv = halves(job)
        if not hv: print('MISSING', job, flush=True); continue
        ch = ['R', 'A'] if 'local' in jt[job] else ['R', 'A', 'B', 'C', 'D', 'E']; cs = ','.join(ch)
        best = {}
        for flip in (False, True):
            run(session, 'close')
            mdl = one(run(session, f'open {E}/ref/7S8L.cif'))
            v1, v2 = one(run(session, f'open {hv[0]}')), one(run(session, f'open {hv[1]}'))
            vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
            if flip:
                f = one(run(session, f'volume flip #{vf.id_string} axis z')); vf = f
            vf.position = Place()
            cands = []
            for p in P:
                mdl.position = Place(matrix=np.array(p))
                fr = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
                cands.append((float(fr[0].correlation()), mdl.position.matrix.tolist()))
            cbest = max(cands)
            if cbest[0] < 0.6:
                mdl.position = Place()
                fr = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 6 moveWholeMolecules true search 60 radius 200')
                g = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')   # refine the best search hit
                cands.append((float(g[0].correlation()), mdl.position.matrix.tolist()))
                cbest = max(cands)
            mdl.position = Place(matrix=np.array(cbest[1]))
            heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
            pep = heavy.filter(heavy.chain_ids == 'A')
            q = qscores(vf, pep.scene_coords, heavy.scene_coords)
            best[flip] = {'corr': cbest[0], 'pep_q': float(q.mean()), 'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0])}
        h = max(best, key=lambda k: best[k]['corr'])
        out[job] = {'arm': arm, 'type': jt[job], 'fit_set': cs, 'h': c['h'], 'gpuh': c['gpuh'], 'res_cs': c['res'],
                    'hand_flipped': h, 'corr': best[h]['corr'], 'corr_other_hand': best[not h]['corr'],
                    'pep_q': best[h]['pep_q'], 'step_A': best[h]['step_A'], 'box': best[h]['box']}
        print('PEPQ', arm, job, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[job].items()}), flush=True)
        json.dump(out, open(f'{O}/s8_pepq.json', 'w'), indent=1)
print('WROTE')
