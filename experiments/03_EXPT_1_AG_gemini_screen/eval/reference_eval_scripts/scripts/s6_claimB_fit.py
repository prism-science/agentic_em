# Section 6 claim B (arm3 continuous TMD twist), tests 2, 5, 6, 7: rigid-body pose of the receptor TMD relative to the
# G protein in each class volume (or half map). Two copies of 7S8L start from the arm's Section A pose: copy 1 is fitted
# on the G protein (chains B, C, D, E heavy atoms), copy 2 on the receptor TM helices (/R TM1-7). TMD rotation relative
# to the G protein = rotation of (G-fit)^-1 (TMD-fit), as a rotation vector in the 7S8L model frame.
# Usage (ChimeraX): "s6_claimB_fit.py <name> <frame> <resolution> <map> [<map> ...]"   frame as in s6_masks.py
# Out: out/s6_claimB_fit.json[name] = {map: {'rotvec_deg': [...], 'angle_deg': ..., 'corr_G': ..., 'corr_TMD': ...}}
import json, sys, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy.spatial.transform import Rotation
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
FR = {'arm1_J189': (True, j189), 'arm2_J264': (False, poses['arm2_J264']['model_pos']), 'arm3_J265': (False, poses['arm3_J265']['model_pos'])}
name, frame, res = sys.argv[1], sys.argv[2], float(sys.argv[3]); maps = sys.argv[4:]
TM = '/R:30-57,64-95,103-133,144-167,177-211,219-245,256-280'
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
out = {}
for mp in maps:
    run(session, 'close')
    flip, pos = FR[frame]
    v = one(run(session, f'open {mp}'))
    if flip:
        f = one(run(session, f'volume flip #{v.id_string} axis z')); run(session, f'close #{v.id_string}'); v = f
    v.position = Place(matrix=np.array(pos)).inverse()                # scene = model frame
    g = one(run(session, f'open {E}/viz/model/7S8L_full.cif')); t = one(run(session, f'open {E}/viz/model/7S8L_full.cif'))
    fg = run(session, f'fitmap #{g.id_string}/B,C,D,E & ~H inMap #{v.id_string} resolution {res} moveWholeMolecules true')
    ft = run(session, f'fitmap #{t.id_string}{TM} & ~H inMap #{v.id_string} resolution {res} moveWholeMolecules true')
    Rg, Rt = g.position.matrix[:, :3], t.position.matrix[:, :3]
    rel = Rotation.from_matrix(Rg.T @ Rt)                              # TMD relative to G, model frame
    rv = rel.as_rotvec(degrees=True)
    out[mp] = {'rotvec_deg': rv.round(4).tolist(), 'angle_deg': float(np.linalg.norm(rv)),
               'G_shift_A': g.position.matrix[:, 3].round(3).tolist(), 'TMD_shift_A': t.position.matrix[:, 3].round(3).tolist(),
               'corr_G': float(fg[0].correlation()) if fg else None, 'corr_TMD': float(ft[0].correlation()) if ft else None}
    print('FIT', name, mp.split('/')[-1], json.dumps({k: out[mp][k] for k in ('rotvec_deg', 'angle_deg', 'corr_G', 'corr_TMD')}), flush=True)
O = f'{E}/out/s6_claimB_fit.json'
try: allr = json.load(open(O))
except FileNotFoundError: allr = {}
allr[name] = out; json.dump(allr, open(O, 'w'), indent=1)
