"""EXPT_2 — mark the Nyquist-floored voxels of each local-resolution map.

WHY. A windowed-FSC local-resolution map assigns Nyquist (2 x pixel) to any window whose FSC never
crosses 0.143. That value means "not measurable at this sampling", NOT "this good". The figures colour
local resolution on a fixed 2.1-3.1 A ramp inherited from EXPT_1, and arm3_rep3's floor (1.2133 A/px ->
2.4267 A) falls INSIDE that ramp, in its green band -- so arm3's unmeasurable regions render as the best
resolution on the page. 61.9 % of J726 and 51.3 % of J743 are floored (out/section1b.md `cap` column).

WHAT THIS DOES. Writes viz/maps/locres_<key>_capped.mrc, identical to the input except that every voxel
at or below its own map's Nyquist (within 0.1 %) is set to SENTINEL = 3.60
HI_A = 3.10          # top of the figures' colour ramp (render.py HI) A. render.py's capped sets
give SENTINEL a flat grey outside the viridis ramp, so floored voxels read as "at sampling limit".
Nothing else changes, and the uncapped maps are untouched -- the EXPT_1-matched figures still use them.

Each map is capped against ITS OWN Nyquist, read from out/s1b_locres_all.json (px per map), because the
arms chose different pixel sizes: arm1 1.12 (2.24 A), arm2 0.91 (1.82), arm3 1.2133 (2.43), ref 0.91.

Run: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/locres_cap_maps.py
"""
import json
import mrcfile
import numpy as np

E = 'eval_rep1'
SENTINEL = 3.60
HI_A = 3.10          # top of the figures' colour ramp (render.py HI)
KEYS = ['ref_consensus', 'arm1_J513', 'arm2_J511', 'arm3_J743',
        'ref_local', 'arm1_J483', 'arm2_J545', 'arm3_J726']

meta = json.load(open(f'{E}/out/s1b_locres_all.json'))
rows = []
for k in KEYS:
    px = meta[k]['px']
    nyq = 2.0 * px
    src = f'{E}/viz/maps/locres_{k}.mrc'
    dst = f'{E}/viz/maps/locres_{k}_capped.mrc'
    with mrcfile.open(src, permissive=True) as m:
        a = np.array(m.data, dtype=np.float32)
        vs, org = m.voxel_size, m.header.origin
    # Only voxels that actually carry a resolution value are eligible; 0 marks "outside the mask".
    valid = a > 0
    floored = valid & (a <= nyq * 1.001)
    # Clamp real values to the ramp top before inserting the sentinel, so SENTINEL is the ONLY value
    # above HI. Without this, the 48-73 % of genuine voxels worse than 3.1 A land in the sentinel's grey
    # plateau and are mislabelled "not measurable" -- which is how the second attempt painted `published`
    # and arm1 mostly grey. The uncapped figures already clamp at 3.1 via the colour range, so clamping
    # the data here changes nothing that was visible before.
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
