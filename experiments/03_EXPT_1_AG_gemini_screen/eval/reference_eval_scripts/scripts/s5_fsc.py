# Section 5: Section-A FSC (same code: fsc_check.py core; whole-model 5 A + 6 A cosine mask, phase-randomisation corrected)
# for every copied evaluation NU map (maps/s5/<key>/, scripts/s5_pull_maps.py). Pose per map: start from the arm's existing
# pose (arm1: J189 pose, z-flipped map; arm2: J264; arm3: J265), then rigid `fitmap` of the whole 7S8L model (res 3 A) into
# (h1+h2)/2. Out: out/s5_fsc.json (+ poses in out/s5_poses.json). Not appended to scores_long here (s5_rows.py does that).
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s5_fsc.py
import glob, json, os, numpy as np
from scipy import ndimage
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'
poses = json.load(open(f'{E}/out/poses.json')); j189 = json.load(open(f'{E}/out/arm1_J189_pose.json'))['model_pos']
START = {'arm1': (True, j189), 'arm2': (False, poses['arm2_J264']['model_pos']), 'arm3': (False, poses['arm3_J265']['model_pos'])}
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
PS = {}
MAPS = []
for d in sorted(glob.glob(f'{E}/maps/s5/*/DONE')):
    d = os.path.dirname(d); key = os.path.basename(d); arm = key.split('_')[0]
    h1 = glob.glob(f'{d}/*_volume_map_half_A.mrc')[0]; h2 = h1.replace('half_A', 'half_B')
    flip, p0 = START[arm]
    run(session, 'close')
    mdl = one(run(session, f'open {E}/viz/model/7S8L_full.cif'))
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if flip:
        f1, f2 = one(run(session, f'volume flip #{v1.id_string} axis z')), one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}'); v1, v2 = f1, f2
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5')); vf.position = Place()
    mdl.position = Place(matrix=np.array(p0))
    x0 = mdl.atoms.scene_coords.copy()
    fr = run(session, f'fitmap #{mdl.id_string} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
    PS[key] = {'model_pos': mdl.position.matrix.tolist(), 'moved_rmsd_A': float(np.sqrt(((mdl.atoms.scene_coords - x0) ** 2).sum(1).mean())),
               'corr': float(fr[0].correlation()) if fr and hasattr(fr[0], 'correlation') else None,
               'h1': h1, 'h2': h2, 'flip': flip, 'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0])}
    print('POSE', key, round(PS[key]['moved_rmsd_A'], 2), PS[key]['corr'], flush=True)
    MAPS.append(('consensus', arm, key, h1, h2, flip, PS[key]['model_pos']))
json.dump(PS, open(f'{E}/out/s5_poses.json', 'w'), indent=1)
run(session, 'close')
src = open(f'{E}/scripts/fsc_check.py').read()
exec(src[src.index('mdl = run(session'):src.index('json.dump(res')])     # identical FSC code; fills `res`
json.dump(res, open(f'{E}/out/s5_fsc.json', 'w'), indent=0)
print('WROTE out/s5_fsc.json', len(res))
