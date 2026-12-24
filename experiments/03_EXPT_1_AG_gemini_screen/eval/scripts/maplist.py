# The 8 maps scored in EXPT_1_AG Sections 1b and 2 (shared list; mirrors EXPT_2 scripts/maplist.py).
# Usage: exec(open('eval_rep1/scripts/maplist.py').read())
import json
import os as _os
import re

PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
E = 'eval_rep1'
M = f'{E}/maps'
O = f'{E}/out'
REF_H = 'reference/emd_24896_half_map_'
REF7S8L = 'reference/7S8L.cif'
MODEL = '../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif'

_full = json.load(open(f'{O}/{PFX}fullmaps.json'))
_maps = json.load(open(f'{O}/maps.json'))
_poses = json.load(open(f'{O}/{PFX}poses.json'))


def _halves(key):
    fs = _maps[key]['files']
    a = [f for f in fs if re.search(r'half[_-]?A', f, re.I)]
    b = [f for f in fs if re.search(r'half[_-]?B', f, re.I)]
    pick = lambda c: ([x for x in c if '_volume_map_half_' in x] or c)[0]
    return f'{M}/{key}/{pick(a)}', f'{M}/{key}/{pick(b)}'


# key, set, arm, job, half A, half B, flip, model_pos, figure key
MAPS = []
for _st in ('consensus', 'local'):
    MAPS.append((f'ref_{_st}', _st, 'published', 'EMD-24896',
                 REF_H + '1.map', REF_H + '2.map', False, None,
                 'fig_ref' if _st == 'consensus' else 'figL_ref'))
    for _k in sorted(k for k, v in _full.items() if v['set'] == _st):
        _h1, _h2 = _halves(_k)
        _arm = re.sub(r'_rep\d+$', '', _full[_k]['arm'])
        _fk = ('fig_' if _st == 'consensus' else 'figL_') + (_k if PFX else _arm)
        _flip = bool(_poses[_k].get('flip', False))
        MAPS.append((_k, _st, _arm, _full[_k]['job'], _h1, _h2, _flip,
                     _poses[_k]['model_pos'], _fk))

MAP_BY_KEY = {m[0]: m for m in MAPS}
CONSENSUS = [m for m in MAPS if m[1] == 'consensus']
LOCAL = [m for m in MAPS if m[1] == 'local']
