# The 8 maps scored in sections 2 and 1b (shared list). exec(open('eval_rep1/scripts/maplist.py').read())
import json
E = 'eval_rep1'; M = f'{E}/maps'; O = f'{E}/out'
poses = json.load(open(f'{O}/poses.json'))
j189 = json.load(open(f'{O}/arm1_J189_pose.json'))['model_pos']; a1 = json.load(open(f'{O}/arm1_axis_flip.json'))['model_pos']
D1 = f'{M}/arm1/deliverables/parent_all_particles_J203'; D2 = f'{M}/arm2/deliverables'; D3 = f'{M}/arm3'
MAPS = [  # key, set, arm, job, half A, half B, flip, start pose, figure map
 ('ref_consensus',  'consensus', 'published', 'EMD-24896', f'{E}/ref/emd_24896_half_map_1.map', f'{E}/ref/emd_24896_half_map_2.map', False, None, 'fig_ref'),
 ('arm1_J189',      'consensus', 'arm1', 'J189', f'{M}/arm1/J189/J189_008_volume_map_half_A.mrc', f'{M}/arm1/J189/J189_008_volume_map_half_B.mrc', True, j189, 'fig_arm1'),
 ('arm2_J264',      'consensus', 'arm2', 'J264', f'{D2}/J264_consensus/J264_half_map_A.mrc', f'{D2}/J264_consensus/J264_half_map_B.mrc', False, poses['arm2_J264']['model_pos'], 'fig_arm2'),
 ('arm3_J265',      'consensus', 'arm3', 'J265', f'{D3}/deliverables/map1_consensus_J265/J265_008_volume_map_half_A.mrc', f'{D3}/deliverables/map1_consensus_J265/J265_008_volume_map_half_B.mrc', False, poses['arm3_J265']['model_pos'], 'fig_arm3'),
 ('ref_local',      'local', 'published', 'EMD-24896', f'{E}/ref/emd_24896_half_map_1.map', f'{E}/ref/emd_24896_half_map_2.map', False, None, 'figL_ref'),
 ('arm1_J203',      'local', 'arm1', 'J203', f'{D1}/J203_local_refine_half_A.mrc', f'{D1}/J203_local_refine_half_B.mrc', True, a1, 'figL_arm1'),
 ('arm2_J285',      'local', 'arm2', 'J285', f'{D2}/J285_receptor_local/J285_half_map_A.mrc', f'{D2}/J285_receptor_local/J285_half_map_B.mrc', False, poses['arm2_J285']['model_pos'], 'figL_arm2'),
 ('arm3_J288',      'local', 'arm3', 'J288', f'{D3}/J288/J288_003_volume_map_half_A.mrc', f'{D3}/J288/J288_003_volume_map_half_B.mrc', False, poses['arm3_J265']['model_pos'], 'figL_arm3'),
]
