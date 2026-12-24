"""EXPT_2 — set the LOCAL figure contour levels per map, at a fixed height above each map's OWN noise.

THE PROBLEM. scripts/make_figmaps.py set every figure level to the contour enclosing 85 % of the model's
heavy atoms (INC = 0.85). On a blurrier or coarser-sampled map, density is smeared, so recapturing 85 %
of the atoms forces a LOWER threshold. Expressed in each map's own noise sigma, the 85 % rule cut the
four local maps at quite different heights:

    published 1.74 sigma   arm1 1.48   arm2 1.52   arm3 1.25

so arm1 and arm3 were being shown at a lower height above their own noise than the reference, and
enclosed 1.29x and 1.63x the reference's volume. That reads as "more density", when the cause is the
opposite: the threshold had to drop because the map is worse.

THE FIX (PI 2026-12-09). Raw map values are arbitrary and not comparable between maps, so each level is
set from that map's OWN statistics: level = SIGMAS x sigma(map). SIGMAS is taken from the published map,
which keeps the reference panel byte-identical to before and leaves every arm's level derived from its
own noise. Volumes are deliberately NOT equalised -- a worse map encloses less at the same height above
its noise, and that is the honest result rather than something to normalise away.

sigma is the standard deviation over the map's in-mask voxels (d > 0); the figL maps are masked around
the model and zero outside, so including the zeros would just rescale every sigma by the same mask
fraction and change nothing but the constant.

The CONSENSUS set is left alone: its 85 % levels already land within 0.94-1.01x of each other because
those four maps are far closer in quality. Only the local refinements diverge enough for the rule to
bite. The 85 % values are preserved as `level_atoms85` / `level_site_atoms85`, so the change is
auditable and reversible. Only viz/figlevels_local.json is rewritten; no map is modified.

Run: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/figlevels_local_sigma.py
Then re-render + re-assemble: local, locres_local, locres_local_capped.
"""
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


# Restore the original 85 % levels if an earlier pass overwrote them, so this script is idempotent
# and always derives from the same starting point.
for k in KEYS:
    if 'level_atoms85' in lv[k]:
        lv[k]['level'] = lv[k]['level_atoms85']
        lv[k]['level_site'] = lv[k]['level_site_atoms85']

dref, _ = load('ref')
sref = sigma(dref)
SIGMAS = lv['ref']['level'] / sref          # the published map's own height above its noise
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
    f'levels = {SIGMAS:.3f} x each map\'s OWN sigma (the published map\'s height above its own noise; '
    f'see scripts/figlevels_local_sigma.py -- the former 85%-of-heavy-atoms rule cut arm1 at 1.48 sigma '
    f'and arm3 at 1.25 sigma against the reference\'s 1.74, showing 1.29x and 1.63x its volume); '
    f'85% values kept as `level_atoms85`')
json.dump(lv, open(LVF, 'w'), indent=1)
print(f'\nWROTE {LVF}')
