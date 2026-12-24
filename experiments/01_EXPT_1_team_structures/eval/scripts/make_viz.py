# Build the ChimeraX viewing packet: every map put into the 7S8L / EMD-24896 frame (correct hand), resampled onto one
# common grid (320^3 @ 0.91 A, centred on EMD-24896), saved to viz/maps/; contour levels matched per map
# (= 0.5 x median density at 7S8L TM-core backbone atoms); writes viz/levels.json.
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/make_viz.py
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

E = 'eval_rep1'; M = f'{E}/maps'
poses = json.load(open(f'{E}/out/poses.json'))
a1 = json.load(open(f'{E}/out/arm1_axis_flip.json'))['model_pos']
D1 = f'{M}/arm1/deliverables'
j189 = json.load(open(f'{E}/out/arm1_J189_pose.json'))['model_pos']
MAPS = [  # (out name, source, flip, model_pos (None = already in the reference frame), description)
 ('ref_EMD24896_deposited', f'{E}/ref/emd_24896.map', False, None, 'published map (Cao 2021), deposited'),
 ('arm1_J189_consensus_unsharp', f'{M}/arm1/J189/J189_008_volume_map.mrc', True, j189, 'arm1 consensus NU (J189, 2.34 A; not handed in, pulled from PRISM)'),
 ('arm1_J189_consensus_sharp', f'{M}/arm1/J189/J189_008_volume_map_sharp.mrc', True, j189, 'arm1 consensus J189, CryoSPARC auto-sharpened'),
 ('arm1_J203_local_TMD_unsharp', f'{D1}/parent_all_particles_J203/J203_local_refine.mrc', True, a1, 'arm1 TMD local refine (signal-subtracted), all particles'),
 ('arm1_J203_local_TMD_sharp', f'{D1}/parent_all_particles_J203/J203_local_refine_sharp.mrc', True, a1, 'arm1 J203, auto-sharpened'),
]
for p, lab in (('poolA_ring', 'A ring'), ('poolB_compact', 'B compact'), ('poolC_diffuse', 'C diffuse')):
    MAPS += [(f'arm1_state{p[4]}_{p[6:]}_unsharp', f'{D1}/{p}/{p}_unsharpened.mrc', True, a1, f'arm1 state {lab}'),
             (f'arm1_state{p[4]}_{p[6:]}_B55', f'{D1}/{p}/{p}_sharp_B-55.mrc', True, a1, f'arm1 state {lab}, B -55 (arm1 recommended)')]
D2 = f'{M}/arm2/deliverables'; D3 = f'{M}/arm3/deliverables/map1_consensus_J265'
MAPS += [
 ('arm2_J264_consensus_unsharp', f'{D2}/J264_consensus/J264_map_unsharpened.mrc', False, poses['arm2_J264']['model_pos'], 'arm2 consensus NU'),
 ('arm2_J264_consensus_B60', f'{D2}/J264_consensus/J264_sharp_B-60_J329_CHOSEN.mrc', False, poses['arm2_J264']['model_pos'], 'arm2 consensus, B -60 (arm2 chosen)'),
 ('arm2_J285_local_receptor_unsharp', f'{D2}/J285_receptor_local/J285_map_unsharpened.mrc', False, poses['arm2_J285']['model_pos'], 'arm2 receptor local refine'),
 ('arm2_J285_local_receptor_B60', f'{D2}/J285_receptor_local/J285_sharp_B-60_J326_CHOSEN.mrc', False, poses['arm2_J285']['model_pos'], 'arm2 local, B -60 (arm2 chosen)'),
 ('arm3_J265_consensus_unsharp', f'{D3}/J265_008_volume_map.mrc', False, poses['arm3_J265']['model_pos'], 'arm3 consensus NU'),
 ('arm3_J288_local_TMD_unsharp', f'{M}/arm3/J288/J288_003_volume_map.mrc', False, poses['arm3_J265']['model_pos'], 'arm3 receptor TMD local refine (J288; dropped by arm3, not handed in, pulled from PRISM)'),
 ('arm3_J265_consensus_B50', f'{D3}/J265_map_sharp_B-50_J314.mrc', False, poses['arm3_J265']['model_pos'], 'arm3 consensus, B -50 (arm3 chosen)'),
]
os.makedirs(f'{E}/viz/maps', exist_ok=True); os.makedirs(f'{E}/viz/model', exist_ok=True)
run(session, 'close')
mdl = run(session, f'open {E}/ref/7S8L.cif')[0]                       # identity = reference frame
run(session, f'save {E}/viz/model/7S8L_full.cif models #1')
ref = run(session, f'open {E}/ref/emd_24896.map')[0]
c = np.array(ref.data.origin) + 0.5 * np.array(ref.data.size) * np.array(ref.data.step)
org = c - 160 * 0.91
grid = run(session, f'volume new size 320 gridSpacing 0.91 origin {org[0]:.3f},{org[1]:.3f},{org[2]:.3f}')
grid = grid[0] if isinstance(grid, list) else grid
rec = mdl.atoms.filter(mdl.atoms.chain_ids == 'R')
run(session, '~select'); run(session, 'select /R & (/A :<5)')
from chimerax.atomic import selected_residues
pocket = set(selected_residues(session))
core_bb = rec.filter(np.array([(a.residue.ss_type == 1 and a.residue not in pocket and a.name in ('N', 'CA', 'C', 'O')) for a in rec]))
levels = json.load(open(f'{E}/viz/levels.json')) if os.path.exists(f'{E}/viz/levels.json') else {}
for name, src, flip, mpos, desc in MAPS:
    if name in levels and os.path.exists(f'{E}/viz/maps/{name}.mrc'):
        continue                                   # already built (delete the .mrc to rebuild)
    v = run(session, f'open {src}')[0]
    if flip:
        f = run(session, f'volume flip #{v.id_string} axis z'); f = f[0] if isinstance(f, list) else f
        run(session, f'close #{v.id_string}'); v = f
    if mpos is not None:
        v.position = Place(matrix=np.array(mpos)).inverse()          # model_pos maps 7S8L into the map -> inverse puts the map on 7S8L
    r = run(session, f'volume resample #{v.id_string} onGrid #{grid.id_string}'); r = r[0] if isinstance(r, list) else r
    run(session, f'save {E}/viz/maps/{name}.mrc models #{r.id_string}')
    vals = r.interpolated_values(core_bb.scene_coords, point_xform=Place())
    levels[name] = {'level': float(0.5 * np.median(vals)), 'desc': desc, 'source': src, 'flipped': flip}
    print('VIZ', name, f"{levels[name]['level']:.4g}", flush=True)
    run(session, f'close #{v.id_string},{r.id_string}')
json.dump(levels, open(f'{E}/viz/levels.json', 'w'), indent=1)
