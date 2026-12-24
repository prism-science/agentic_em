# Section 6 tests 6 (cross-arm): resample one arm's classification masks into another arm's particle frame, via the 7S8L
# model frame (each map placed with its Section A pose; arm1 maps are z-flipped first, and the result is flipped back so
# it matches arm1's own particles). Check: fraction of peptide / receptor heavy atoms inside the mask (> 0.5) in the source
# and in the target frame must agree. Out: work/s6/masks/<name>_in_<target>.mrc, out/s6_masks.json.
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_masks.py
import json, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
M1 = f'{M}/arm1/deliverables/masks'; W = f'{E}/work/s6/masks'
FR = {  # frame: (reference map defining the particle grid, flip, model pose)
 'arm1_J203': (f'{D1}/J203_local_refine_half_A.mrc', True, a1),
 'arm1_J189': (f'{M}/arm1/J189/J189_008_volume_map_half_A.mrc', True, j189),
 'arm2_J285': (f'{D2}/J285_receptor_local/J285_half_map_A.mrc', False, poses['arm2_J285']['model_pos']),
 'arm2_J264': (f'{D2}/J264_consensus/J264_half_map_A.mrc', False, poses['arm2_J264']['model_pos']),
 'arm3_J265': (f'{D3}/deliverables/map1_consensus_J265/J265_008_volume_map_half_A.mrc', False, poses['arm3_J265']['model_pos'])}
JOBS = [('J201_focus', f'{M1}/mask_focus_pocket_J201.mrc', 'arm1_J203', ['arm2_J285', 'arm3_J265']),
        ('J199_mask', f'{M1}/mask_refine_and_fsc_TMD_pocket_J199.mrc', 'arm1_J203', ['arm2_J285', 'arm3_J265']),
        ('J168_focus', f'{E}/maps/s6/J278/mask_receptor_ligand_soft_d3e6.mrc', 'arm3_J265', ['arm1_J189', 'arm2_J264'])]
mdl = run(session, f'open {E}/viz/model/7S8L_full.cif')[0]
AT = mdl.atoms.filter(mdl.atoms.element_names != 'H'); PEP = AT.filter(AT.chain_ids == 'A'); REC = AT.filter(AT.chain_ids == 'R')
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
def place(path, frame):
    _, flip, pos = FR[frame]; v = one(run(session, f'open {path}'))
    if flip:
        f = one(run(session, f'volume flip #{v.id_string} axis z')); run(session, f'close #{v.id_string}'); v = f
    v.position = Place(matrix=np.array(pos)).inverse(); return v
from scipy import ndimage
def cover(v):                                                    # trilinear lookup on the full matrix (as Section A)
    m = v.full_matrix(); o = {}
    for n, at in (('peptide', PEP), ('receptor', REC)):
        ijk = v.data.xyz_to_ijk(v.scene_position.inverse().transform_points(at.scene_coords))
        o[n] = float(np.mean(ndimage.map_coordinates(m, ijk[:, ::-1].T, order=1) > 0.5))
    return o
out = {}
for name, path, src, targets in JOBS:
    s = place(path, src); out[f'{name}@{src}'] = cover(s)
    for t in targets:
        g = place(FR[t][0], t)
        r = one(run(session, f'volume resample #{s.id_string} onGrid #{g.id_string}'))
        if FR[t][1]:                                                     # back to arm1's unflipped particle frame
            u = one(run(session, f'volume flip #{r.id_string} axis z')); run(session, f'close #{r.id_string}'); r = u
        fn = f'{W}/{name}_in_{t}.mrc'
        run(session, f'save {fn} models #{r.id_string}')
        run(session, f'close #{r.id_string},{g.id_string}')
        chk = place(fn, t); out[f'{name}@{t}'] = cover(chk)
        out[f'{name}@{t}']['grid'] = [int(x) for x in chk.data.size] + [float(chk.data.step[0])]; run(session, f'close #{chk.id_string}')
        print('MASK', name, src, '->', t, out[f'{name}@{src}'], out[f'{name}@{t}'], flush=True)
    run(session, f'close #{s.id_string}')
json.dump(out, open(f'{E}/out/s6_masks.json', 'w'), indent=1)
