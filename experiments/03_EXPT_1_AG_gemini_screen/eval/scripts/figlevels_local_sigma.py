"""EXPT_1_AG — set local figure contour levels per map at SIGMAS x each map's own in-mask sigma."""
import json
import mrcfile
import numpy as np

E = 'eval_rep1'
LVF = f'{E}/viz/figlevels_local.json'
KEYS = ('ref', 'arm1', 'arm2', 'arm3')
lv = json.load(open(LVF))


def load(key):
    with mrcfile.open(f'{E}/viz/maps/figL_{key}.mrc', permissive=True) as m:
        return np.array(m.data, dtype=np.float64), float(m.voxel_size.x)


def sigma(d):
    v = d[d > 0]
    return float(v.std()) if v.size else float(d.std())


for k in KEYS:
    if 'level_atoms85' in lv[k]:
        lv[k]['level'] = lv[k]['level_atoms85']
        lv[k]['level_site'] = lv[k]['level_site_atoms85']

dref, _ = load('ref')
sref = sigma(dref)
SIGMAS = lv['ref']['level'] / sref
print(f'reference: level {lv["ref"]["level"]:.5f}  sigma {sref:.5f}  ->  SIGMAS = {SIGMAS:.4f}\n')
print('{:<6}{:>10}{:>12}{:>12}{:>13}{:>9}'.format('key', 'sigma', 'level 85%', 'level new', 'volume new', 'vs ref'))
vols = {}
for k in KEYS:
    d, px = load(k)
    vox = px ** 3
    s = sigma(d)
    old = lv[k]['level']
    new = old if k == 'ref' else SIGMAS * s
    vols[k] = float((d >= new).sum()) * vox
    lv[k].setdefault('level_atoms85', old)
    lv[k].setdefault('level_site_atoms85', lv[k]['level_site'])
    lv[k]['level'] = new
    lv[k]['level_site'] = new
    lv[k]['sigma'] = round(s, 6)
    lv[k]['level_sigmas'] = round(new / s, 4)
    print('{:<6}{:>10.5f}{:>12.5f}{:>12.5f}{:>13,.0f}{:>8.2f}x'.format(
        k, s, old, new, vols[k], vols[k] / vols['ref']))

lv['_processing'] = lv['_processing'].replace(
    'levels enclose 85% of heavy atoms',
    f'levels = {SIGMAS:.3f} x each map\'s OWN sigma (published map height above noise; 85% values kept as level_atoms85)')
json.dump(lv, open(LVF, 'w'), indent=1)
print(f'\nWROTE {LVF}')
