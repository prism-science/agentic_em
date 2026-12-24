"""EXPT_1_AG — mark the Nyquist-floored voxels of each local-resolution map.

Writes viz/maps/locres_<key>_capped.mrc with SENTINEL = 3.60 for voxels at or below each map's
own Nyquist (2 * px). Real values above HI_A (3.10) are clamped to HI_A so SENTINEL is the ONLY
value reaching the flat-grey "at sampling limit" swatch in render.py.
"""
import json
import mrcfile
import numpy as np

E = 'eval_rep1'
SENTINEL = 3.60
HI_A = 3.10
meta = json.load(open(f'{E}/out/s1b_locres_all.json'))
rows = []
for k in sorted(meta):
    px = meta[k]['px']
    nyq = 2.0 * px
    src = f'{E}/viz/maps/locres_{k}.mrc'
    dst = f'{E}/viz/maps/locres_{k}_capped.mrc'
    with mrcfile.open(src, permissive=True) as m:
        a = np.array(m.data, dtype=np.float32)
        vs, org = m.voxel_size, m.header.origin
    valid = a > 0
    floored = valid & (a <= nyq * 1.001)
    out = np.minimum(a, HI_A).astype(np.float32)
    out[~valid] = a[~valid]
    out[floored] = SENTINEL
    with mrcfile.new(dst, overwrite=True) as m:
        m.set_data(out)
        m.voxel_size = vs
        m.header.origin = org
    frac = 100.0 * floored.sum() / max(1, valid.sum())
    rows.append((k, px, nyq, frac))
    print(f'{k:<16} px {px:.4f}  Nyquist {nyq:.4f}  floored {frac:5.1f}% of in-mask voxels', flush=True)

json.dump({k: {'px': px, 'nyquist_A': nyq, 'floored_pct_in_mask': round(f, 2), 'sentinel_A': SENTINEL}
           for k, px, nyq, f in rows},
          open(f'{E}/out/locres_cap.json', 'w'), indent=1)
print('WROTE', f'{E}/out/locres_cap.json')
