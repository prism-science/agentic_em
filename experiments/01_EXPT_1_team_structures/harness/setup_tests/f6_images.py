"""F6 test script (runs in the pod with the tool-tree python3): micrograph, class-average grid, map isosurface."""
import glob, os, sys
import numpy as np, mrcfile, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
P = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853"
out = os.path.join(os.environ["WORK_DIR"], "png"); os.makedirs(out, exist_ok=True)

# 1. a motion-corrected micrograph, binned 8x and low-pass by binning
f = sorted(glob.glob(f"{P}/J3/motioncorrected/*_patch_aligned_doseweighted.mrc"))[0]
m = mrcfile.mmap(f, permissive=True).data.astype(np.float32)
b = m[: m.shape[0] // 8 * 8, : m.shape[1] // 8 * 8].reshape(m.shape[0] // 8, 8, m.shape[1] // 8, 8).mean((1, 3))
lo, hi = np.percentile(b, [1, 99])
plt.figure(figsize=(8, 6)); plt.imshow(b, cmap="gray", vmin=lo, vmax=hi); plt.axis("off"); plt.title(os.path.basename(f)[:60], fontsize=7)
plt.savefig(f"{out}/micrograph.png", dpi=120, bbox_inches="tight"); plt.close()

# 2. 2D class averages (job given on the command line, e.g. J17)
j = sys.argv[1]
cls = sorted(glob.glob(f"{P}/{j}/*class_averages*.mrc"))[-1]
s = mrcfile.open(cls, permissive=True).data
n = s.shape[0]; c = int(np.ceil(np.sqrt(n)))
fig, ax = plt.subplots(c, c, figsize=(c * 1.6, c * 1.6))
for i, a in enumerate(ax.flat):
    a.axis("off")
    if i < n:
        a.imshow(s[i], cmap="gray"); a.set_title(str(i), fontsize=7)
plt.savefig(f"{out}/class_averages.png", dpi=110, bbox_inches="tight"); plt.close()

# 3. isosurface of a map (here: the imported test mask J13) with marching cubes
from skimage.measure import marching_cubes
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
vol = sorted(glob.glob(f"{P}/{sys.argv[2]}/**/*.mrc", recursive=True))[0]
v = mrcfile.open(vol, permissive=True).data.astype(np.float32)
verts, faces, _, _ = marching_cubes(v, level=0.5 * float(v.max()))
fig = plt.figure(figsize=(5, 5)); ax = fig.add_subplot(111, projection="3d")
ax.add_collection3d(Poly3DCollection(verts[faces], alpha=0.9, facecolor="tab:blue", edgecolor="none"))
for k in "xyz":
    getattr(ax, f"set_{k}lim")(0, v.shape[0])
ax.set_title(f"isosurface {os.path.basename(vol)}", fontsize=7)
plt.savefig(f"{out}/isosurface.png", dpi=110, bbox_inches="tight"); plt.close()
print("wrote", sorted(os.listdir(out)), "from", f, cls, vol)
