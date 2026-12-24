# EXPT_2 port of EXPT_1 figs/particles/views_project.py (published map; identical in both).
# 2D projections matched to the representative views of the orientation figure (figs/particles/views_render.py): what a
# particle in each orientation looks like in projection, as in a micrograph / 2D class average.
# Map: published EMD-24896, mean of the two half maps, unmasked (micelle included); 7S8L and the map share one frame
# (map density at the model atoms 11 SD). For each view, the projection axis, image axes, centre and field width are
# those of the surface render's camera (view matrix + ortho field width from its .cxc), so the two images line up.
# Density summed along the view direction (trilinear sampling, 1 A steps), Gaussian blur sigma 2 A (class-average-like),
# shown white on dark grey (percentile contrast). 13 mm at 1200 dpi; the _white file is the same image (photographic panel).
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/particles/views_project.py
import re, shutil, numpy as np, mrcfile
from scipy import ndimage
from PIL import Image
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
# the published half maps are shared read-only from EXPT_1's ref/ (identical files)
SHARED = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
D = f'{E}/figs/particles'
a = sum(mrcfile.open(f'{SHARED}/ref/emd_24896_half_map_{i}.map', permissive=True).data.astype(np.float32) for i in (1, 2)) / 2
vs = 0.91; NB = a.shape[0]                                   # origin 0, nstart 0, mapc 1 2 3 (checked)
PX = int(round(13.0 / 25.4 * 1200)); N = 420
for name in ('view_gprotein', 'view_side', 'view_extracellular'):
    t = open(f'{D}/chimerax/{name}.cxc').read()
    m = np.array([float(v) for v in re.search(r'^view matrix camera (\S+)', t, re.M).group(1).split(',')]).reshape(3, 4)
    fw = float(re.search(r'ortho field width ([0-9.]+)', t).group(1))
    X, Y, Z, O = m[:, 0], m[:, 1], m[:, 2], m[:, 3]
    cen = np.array([NB / 2 * vs] * 3); c = O - np.dot(O - cen, Z) * Z           # image centre, moved to the map's depth
    u = (np.arange(N) + 0.5) / N * fw - fw / 2; w = np.arange(-NB * vs / 2 * 1.75, NB * vs / 2 * 1.75, 1.0)
    img = np.zeros((N, N), np.float32)
    for iv, vv in enumerate(u[::-1]):                         # row 0 = top (+Y)
        P = c[None, None] + u[:, None, None] * X + vv * Y + w[None, :, None] * Z
        ijk = P / vs
        s = ndimage.map_coordinates(a, [ijk[..., 2].ravel(), ijk[..., 1].ravel(), ijk[..., 0].ravel()], order=1, cval=0.0)
        img[iv] = s.reshape(N, len(w)).sum(1)
    img = ndimage.gaussian_filter(img, 2.0 / (fw / N))
    lo, hi = np.percentile(img, 2), np.percentile(img, 99.8)
    g = np.clip((img - lo) / (hi - lo), 0, 1) * 0.85 + 0.12
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((PX, PX), Image.BICUBIC).convert('RGB')
    out = f'{D}/panels/{name}_proj.png'; im.save(out, dpi=(1200, 1200)); shutil.copy(out, out.replace('.png', '_white.png'))
    print('PROJ', name, round(fw, 1), img.shape)
