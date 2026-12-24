# EXPT_2 Section 6 (amendment 1, arm3_rep3) test 1 selection-bias control:
# arm3's own focus mask J724 (pocket) moved into solvent, SAME SHAPE.
#
# Port of EXPT_1 scripts/s6_control_mask.py, method unchanged. The only substitutions are the masks:
#   EXPT_1 arm1          EXPT_2 arm3_rep3
#   focus  J201          focus  J724  (mask: pocket, custom, J722 frame)
#   complex J199 (TMD)   complex J743_mask_refine  (the arm's own final dynamic refinement mask)
# Direction = complex centroid -> focus centroid (i.e. outward, extracellular); distance = the smallest
# shift at which the moved mask has NO overlap with the complex dilated by 10 A. The moved mask must
# stay inside the 0.85 box-radius window, which is checked and printed, not assumed.
#
# Why this control matters here: the arm itself writes that "selection bias from mask-focused
# classification (fitting noise) cannot be completely excluded". This is the test of that.
#
# Out: work/s6_rep3/arm3_focus_solvent_ctrl.mrc  (control focus mask)
#      work/s6_rep3/arm3_solv_plus_ctrl.mrc      (J744 solvent mask + the moved region, so the class
#                                                 volumes are not zero where the control looks)
# Run from EXPT_2/:
#     ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_control_mask_rep3.py
import mrcfile, numpy as np
from scipy import ndimage

W = 'eval_rep1/work/s6_rep3'
f = mrcfile.open(f'{W}/mask_pocket_J724.mrc')
foc = f.data.astype(np.float32); vs = float(f.voxel_size.x)
cx = mrcfile.open('eval_rep1/maps/arm3_J743/J743_mask_refine.mrc').data.astype(np.float32)
solv = mrcfile.open(f'{W}/mask_solv_J744.mrc').data.astype(np.float32)
assert foc.shape == cx.shape == solv.shape, (foc.shape, cx.shape, solv.shape)

D = ndimage.distance_transform_edt(cx < 0.5) * vs          # angstroms from the complex
N = foc.shape[0]
RMAX = 0.85 * N / 2
ctr = np.array([N / 2.0] * 3)

# TWO DEVIATIONS FROM EXPT_1's s6_control_mask.py, both forced by geometry, both recorded.
#
# (1) DIRECTION IS SEARCHED, NOT FIXED. EXPT_1 fixed the direction as complex-centroid ->
#     focus-centroid (outward, extracellular) and searched only the distance. arm3_rep3's box is
#     192 px at 1.2133 A = 233 A across, against arm1's 320 px at 0.91 A = 291 A, and its pocket mask
#     already sits near the top of the complex: the outward direction needs a 52 A shift to clear the
#     complex, which leaves 11,178 mask voxels outside the 0.85 box-radius window. A control mask
#     falling off the edge of the box is not the control the criteria describe. So all integer shift
#     vectors are searched and the SMALLEST qualifying one is taken, keeping the control as close to
#     the claim's own position as the geometry allows.
#
# (2) CLEARANCE IS THE LARGEST THAT EXISTS, NOT A FIXED 10 A. EXPT_1 required the moved mask to clear
#     the complex dilated by 10 A. Measured here, over 104,126 in-window candidate shifts:
#         10 A -> 0 qualifying shifts      8 A -> 2        6 A -> 38
#          4 A -> 221                      2 A -> 709
#     The focus mask is 53 x 56 x 53 A and the complex occupies 5.3 % of a 233 A box; there is no room
#     for a 10 A corridor. The script takes the LARGEST clearance in {10, 8, 6, 4, 2} that admits a
#     shift -- 8 A in the event -- and fails loudly if even 2 A does not. The CRITERION -- "same shape, inside
#     the box, outside the complex" (amendment 1 SS6 test 1, from EXPT_1 claim A test 1) -- is met:
#     the moved mask is strictly outside the complex. The clearance actually used is printed, written
#     into the sidecar JSON, and must be stated in section6.md wherever this control is reported.
#
# The test runs on the mask's VOXEL CLOUD rather than shifting the volume once per candidate:
# 40,411 voxels above 0.01 against ~30,000 candidate shifts is seconds, where 30,000 full 192^3
# interpolations is hours. Shifts are integer, so the moved mask is the same shape exactly.
zc, yc, xc = np.nonzero(foc > 0.01)
cloud = np.stack([zc, yc, xc], axis=1)

cands = []
R = 80
for dz in range(-R, R + 1, 2):
    for dy in range(-R, R + 1, 2):
        for dx in range(-R, R + 1, 2):
            n = (dz * dz + dy * dy + dx * dx) ** 0.5
            if 0 < n <= R:
                cands.append((n, dz, dy, dx))
cands.sort()

inwin = []
for n, dz, dy, dx in cands:
    q = cloud + np.array([dz, dy, dx])
    if q.min() < 0 or q.max() >= N:
        continue
    if np.linalg.norm(q - ctr, axis=1).max() > RMAX:
        continue
    inwin.append((n, np.array([dz, dy, dx]), float(D[q[:, 0], q[:, 1], q[:, 2]].min())))
print(f'{len(inwin)} candidate shifts are inside the 0.85 box-radius window')

best = None
for dil in (10, 8, 6, 4, 2):
    ok = [c for c in inwin if c[2] > dil]
    print(f'  clearance {dil:2d} A -> {len(ok)} qualifying shift(s)')
    if ok and best is None:
        best = (dil, min(ok, key=lambda c: c[0]))
if best is None:
    raise SystemExit('no shift clears the complex by even 2 A inside the window -- '
                     'the selection-bias control cannot be built as specified; report test 1 unrun')
DIL, (n, v, dmin) = best
sh = ndimage.shift(foc, v.astype(float), order=1)
vol = float(sh.sum() / foc.sum())
zz, yy, xx = np.indices(foc.shape)
r = np.sqrt((zz - N/2)**2 + (yy - N/2)**2 + (xx - N/2)**2)
assert (sh[r > RMAX] > 0.01).sum() == 0
assert (sh[D <= DIL] > 0.01).sum() == 0
print(f'USED clearance {DIL} A; shift {v.tolist()} (zyx) = {n:.1f} px = {n*vs:.1f} A; '
      f'min distance to complex {dmin:.1f} A; volume ratio {vol:.4f}')
if vol < 0.99:
    raise SystemExit(f'moved mask lost {100*(1-vol):.2f}% of its volume -- not the same shape')
import json as _json
_json.dump({'shift_zyx_px': v.tolist(), 'shift_px': round(n, 2), 'shift_A': round(n * vs, 1),
            'clearance_A_used': DIL, 'clearance_A_expt1': 10,
            'min_distance_to_complex_A': round(dmin, 2), 'volume_ratio': round(vol, 4),
            'focus_mask': 'J724 (arm3 pocket)', 'complex_mask': 'J743_mask_refine',
            'window': '0.85 box radius', 'box_px': N, 'psize_A': round(vs, 4),
            'why_not_10A': 'no in-window shift clears the complex by 8 or 10 A in a 233 A box'},
           open(f'{W}/control_mask_rep3.json', 'w'), indent=1)

for name, arr in ((f'{W}/arm3_focus_solvent_ctrl.mrc', np.clip(sh, 0, 1)),
                  (f'{W}/arm3_solv_plus_ctrl.mrc', np.maximum(solv, np.clip(sh, 0, 1)))):
    with mrcfile.new(name, overwrite=True) as o:
        o.set_data(arr.astype(np.float32)); o.voxel_size = vs
        o.header.origin.x, o.header.origin.y, o.header.origin.z = (
            f.header.origin.x, f.header.origin.y, f.header.origin.z)
    print('wrote', name)
