# Section 6 claim A, test 1 selection-bias control: arm1's focus mask J201 (pocket cylinder) moved into solvent, same
# shape. Direction = from the J199 (TMD) mask centroid to the J201 centroid (extracellular); distance = smallest shift with
# no overlap with J199 dilated by 10 A, plus 0. Stays inside the 0.85 box-radius window. Native arm1 frame (as the
# particles), 320 px, 0.91 A. Out: work/s6/masks/arm1_focus_solvent_ctrl.mrc. Plain python (cctbx env, mrcfile).
import mrcfile, numpy as np
from scipy import ndimage
M = 'eval_rep1/maps/arm1/deliverables/masks'
f = mrcfile.open(f'{M}/mask_focus_pocket_J201.mrc'); foc = f.data.astype(np.float32); vs = float(f.voxel_size.x)
tmd = mrcfile.open(f'{M}/mask_refine_and_fsc_TMD_pocket_J199.mrc').data.astype(np.float32)
c = lambda m: np.array(ndimage.center_of_mass(m > 0.5))
u = c(foc) - c(tmd); u /= np.linalg.norm(u)
excl = ndimage.distance_transform_edt(tmd < 0.5) * vs <= 10
N = foc.shape[0]; zz, yy, xx = np.indices(foc.shape); r = np.sqrt((zz - N / 2) ** 2 + (yy - N / 2) ** 2 + (xx - N / 2) ** 2)
for s in range(0, 200):
    sh = ndimage.shift(foc, u * s, order=1)
    if (sh[excl] > 0.01).sum() == 0: break
print('shift_px', s, 'dir(zyx)', u.round(3), 'outside 0.85R', float((sh[r > 0.85 * N / 2] > 0.01).sum()), 'vol ratio', float(sh.sum() / foc.sum()))
with mrcfile.new('eval_rep1/work/s6/masks/arm1_focus_solvent_ctrl.mrc', overwrite=True) as o:
    o.set_data(np.clip(sh, 0, 1).astype(np.float32)); o.voxel_size = vs; o.header.origin = f.header.origin
# solvent mask for the control run: J199 plus the moved focus region (otherwise the class volumes are zero there)
with mrcfile.new('eval_rep1/work/s6/masks/arm1_mask_J199_plus_ctrl.mrc', overwrite=True) as o:
    o.set_data(np.maximum(tmd, np.clip(sh, 0, 1)).astype(np.float32)); o.voxel_size = vs; o.header.origin = f.header.origin
