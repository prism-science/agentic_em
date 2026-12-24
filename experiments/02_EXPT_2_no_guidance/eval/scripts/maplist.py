# The 8 maps scored in EXPT_2 sections 2 and 1b (shared list; EXPT_1 equivalent: scripts/maplist.py).
#     exec(open('eval_rep1/scripts/maplist.py').read())
#
# Unlike EXPT_1's hand-written table this is built from out/fullmaps.json + out/maps.json + out/poses.json,
# because EXPT_2's map set is not symmetric: only arm2 DELIVERED a local map, so arm1's J483 and arm3's
# J593 were pulled read-only from PRISM (PI-approved 2026-12-04, following EXPT_1's own J288 precedent).
#
# NO map is z-flipped. For arm1/arm2 that is the PI's visual determination of 2026-12-04; for arm3_rep3
# it is measured -- J743 fits the published map at CC 0.9836 as delivered against 0.4838 z-flipped
# (out/arm3rep3_bigsearch.json).
import json
import re

import os as _os
# EXPT_2 PRODUCED-TIER switch (PI 2026-12-05). EVAL_TIER=produced scores the three maps an arm
# MADE but did not deliver, reading/writing sp_*.json. Unset (the default) is byte-for-byte the
# primary behaviour: same inputs, same outputs, same numbers.
PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
E = 'eval_rep1'
M = f'{E}/maps'
O = f'{E}/out'
REF_H = '../EXPT_1/harness/eval_rep1/ref/emd_24896_half_map_'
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
        # strip ANY replicate suffix, not just _rep1: arm3 became arm3_rep3 on 2026-12-08 and a
        # literal '_rep1' left the arm labelled 'arm3_rep3' everywhere downstream -- which split
        # arm3 off from itself in every group-by and pointed its figure key at a map that does
        # not exist (viz/maps/fig_arm3_rep3.mrc).
        _arm = re.sub(r'_rep\d+$', '', _full[_k]['arm'])
        # figure-map key: by ARM in the primary tier (one map per arm per set, as EXPT_1), but by MAP KEY
        # in the produced tier, where one arm has SEVERAL maps in the same set and keying by arm would
        # silently point them all at the delivered map's figure.
        _fk = ('fig_' if _st == 'consensus' else 'figL_') + (_k if PFX else _arm)
        MAPS.append((_k, _st, _arm, _full[_k]['job'], _h1, _h2, False,
                     _poses[_k]['model_pos'], _fk))

# convenience lookups
MAP_BY_KEY = {m[0]: m for m in MAPS}
CONSENSUS = [m for m in MAPS if m[1] == 'consensus']
LOCAL = [m for m in MAPS if m[1] == 'local']
