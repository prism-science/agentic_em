# Section 6, viewing aid for the two open PI decisions (no new test; same definitions as s6_claimA_maps.py / s6_claimB_maps.py):
#   4 A low-pass (cosine edge 4.4 -> 4.0 A); Y scaled onto X by least squares over a region; D = X - sY;
#   N = [(h1X - h2X) - s(h1Y - h2Y)] / 2; maps written as D / SD(N in the analysis region), i.e. in noise-SD units.
# Claim A (arm1 frame: z-flipped, model placed with arm1_axis_flip): J231 pools A ring (0,1,9) / B compact (3,4,5) /
#   C diffuse (2,6,7,8), particle-weighted; control J392 best pooling (p3a = 0,4,8; p3b = 3,5,6); masks J201 and the
#   control's moved focus. Writes pools (averages) and the A-B, A-C, B-C and control p3a-p3b differences.
# Claim B (arm3 frame, model placed with poses['arm3_J265']): J403 / J404 class reconstructions and their difference
#   with the pre-registered TM-core scaling and with the G-protein scaling (sensitivity check).
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_view_export.py
# Out: eval_rep1/viz/s6_view/{claimA,claimB}/*.mrc, poses.json
import glob, json, os, numpy as np
from scipy import ndimage
from chimerax.core.commands import run
from chimerax.geometry import Place
from chimerax.map_data import ArrayGridData
from chimerax.map import volume_from_grid_data
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
OUT = f'{E}/viz/s6_view'; os.makedirs(f'{OUT}/claimA', exist_ok=True); os.makedirs(f'{OUT}/claimB', exist_ok=True)
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
def lowpass_filter(N0, stn):
    fr = np.sqrt(sum(np.meshgrid(np.fft.fftfreq(N0, stn) ** 2, np.fft.fftfreq(N0, stn) ** 2, np.fft.rfftfreq(N0, stn) ** 2, indexing='ij')))
    lp = np.clip((1 / 4.0 + 1 / 44 - fr) / (1 / 44), 0, 1); return 0.5 - 0.5 * np.cos(np.pi * lp)
def save(arr, G, path):
    g = ArrayGridData(arr.astype(np.float32), origin=G.data.origin, step=G.data.step)
    v = volume_from_grid_data(g, session, show_dialog=False); run(session, f'save {path} models #{v.id_string}'); v.delete()
def dist_fn(G, AT, shape):
    stn = float(G.data.step[0]); xyz = G.data.xyz_to_ijk(G.scene_position.inverse().transform_points(AT.scene_coords))
    def dist(sel):
        ij = np.round(xyz[sel]).astype(int); ok = np.all((ij >= 0) & (ij < shape[0]), 1); ij = ij[ok]
        s = np.zeros(shape, bool); s[ij[:, 2], ij[:, 1], ij[:, 0]] = True; return ndimage.distance_transform_edt(~s) * stn
    return dist
def diff(X, Y, fit, region):
    (x1, x2), (y1, y2) = X, Y; ax, ay = (x1 + x2) / 2, (y1 + y2) / 2
    s = float((ax[fit] * ay[fit]).sum() / (ay[fit] ** 2).sum()); D = ax - s * ay; Nn = ((x1 - x2) - s * (y1 - y2)) / 2
    sd = float(Nn[region].std()); return D / sd, s
poses_out = {}
# ---------------- claim A ----------------
run(session, 'close')
mdl = one(run(session, f'open {E}/viz/model/7S8L_full.cif')); AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
def loadA(path):
    v = one(run(session, f'open {path}')); f = one(run(session, f'volume flip #{v.id_string} axis z')); run(session, f'close #{v.id_string}')
    f.position = Place(matrix=np.array(a1)).inverse(); a = f.full_matrix().astype(np.float64).copy(); return a, f
ref, G = loadA(f'{D1}/J203_local_refine_half_A.mrc'); N0 = ref.shape[0]; lp = lowpass_filter(N0, float(G.data.step[0]))
L = lambda a: np.fft.irfftn(np.fft.rfftn(a) * lp, s=a.shape)
dist = dist_fn(G, AT, ref.shape); ch, rn, nm = AT.chain_ids, AT.residues.numbers, AT.names
tmbb = (ch == 'R') & np.isin(nm, ['N', 'CA', 'C', 'O']) & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0)
tmcore = (dist(tmbb) <= 3) & (dist(ch == 'A') > 10)
j199, _ = loadA(f'{M}/arm1/deliverables/masks/mask_refine_and_fsc_TMD_pocket_J199.mrc'); region = j199 > 0.5
for nm_, p in (('mask_J201_focus', f'{M}/arm1/deliverables/masks/mask_focus_pocket_J201.mrc'), ('mask_J199_region', f'{M}/arm1/deliverables/masks/mask_refine_and_fsc_TMD_pocket_J199.mrc'),
               ('mask_control_focus', f'{E}/work/s6/masks/arm1_focus_solvent_ctrl.mrc')):
    a, _ = loadA(p); save(a, G, f'{OUT}/claimA/{nm_}.mrc')
cnt = json.load(open(f'{E}/work/s6/class_counts.json'))
def pools(d, key, groups):
    P = {}
    for lab, ks in groups.items():
        w = np.array([cnt[key][k] for k in ks], float); w /= w.sum(); h = [0, 0]
        for wi, k in zip(w, ks):
            f1 = sorted(glob.glob(f'{d}/*class_{k:02d}*half_A.mrc'))[0]
            for i, f in enumerate((f1, f1.replace('half_A', 'half_B'))):
                a, v = loadA(f); h[i] = h[i] + wi * L(a); v.delete()
        P[lab] = tuple(h); print('pool', d, lab, flush=True)
    return P
PA = pools(f'{E}/maps/s6/J231', 'J225', {'A_ring': [0, 1, 9], 'B_compact': [3, 4, 5], 'C_diffuse': [2, 6, 7, 8]})
for k, (h1, h2) in PA.items(): save((h1 + h2) / 2, G, f'{OUT}/claimA/pool_{k}.mrc')
scales = {}
for a, b in (('A_ring', 'B_compact'), ('A_ring', 'C_diffuse'), ('B_compact', 'C_diffuse')):
    D, s = diff(PA[a], PA[b], tmcore, region); scales[f'{a}-{b}'] = s; save(D, G, f'{OUT}/claimA/diff_{a[0]}-{b[0]}_sd.mrc')
del PA
PC = pools(f'{E}/maps/s6/J392', 'J391', {'p3a': [0, 4, 8], 'p3b': [3, 5, 6]})
for k, (h1, h2) in PC.items(): save((h1 + h2) / 2, G, f'{OUT}/claimA/control_{k}.mrc')
D, s = diff(PC['p3a'], PC['p3b'], tmcore, region); scales['control p3a-p3b'] = s; save(D, G, f'{OUT}/claimA/diff_control_p3a-p3b_sd.mrc')
del PC
save(L(ref), G, f'{OUT}/claimA/J203_halfA_lp4.mrc')
poses_out['claimA'] = {'model_pos': a1, 'scales': scales}
# ---------------- claim B ----------------
run(session, 'close')
pos = poses['arm3_J265']['model_pos']
mdl = one(run(session, f'open {E}/viz/model/7S8L_full.cif')); AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
def loadB(p):
    v = one(run(session, f'open {p}')); v.position = Place(matrix=np.array(pos)).inverse(); return v.full_matrix().astype(np.float64).copy(), v
X1, G = loadB(f'{E}/maps/s6/J403/J403_volume_map_half_A.mrc'); X2, _ = loadB(f'{E}/maps/s6/J403/J403_volume_map_half_B.mrc')
Y1, _ = loadB(f'{E}/maps/s6/J404/J404_volume_map_half_A.mrc'); Y2, _ = loadB(f'{E}/maps/s6/J404/J404_volume_map_half_B.mrc')
lp = lowpass_filter(X1.shape[0], float(G.data.step[0])); L = lambda a: np.fft.irfftn(np.fft.rfftn(a) * lp, s=a.shape)
x1, x2, y1, y2 = map(L, (X1, X2, Y1, Y2)); del X1, X2, Y1, Y2
dist = dist_fn(G, AT, x1.shape); ch, rn, nm = AT.chain_ids, AT.residues.numbers, AT.names
tmh = (ch == 'R') & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0); tmd = dist(tmh) <= 5
region = dist(np.ones(len(AT), bool)) <= 5
tmcore = (dist(tmh & np.isin(nm, ['N', 'CA', 'C', 'O'])) <= 3) & (dist(ch == 'A') > 10)
gr = (dist(np.isin(ch, ['B', 'C', 'D', 'E'])) <= 5) & ~tmd
save((x1 + x2) / 2, G, f'{OUT}/claimB/class1_J403_lp4.mrc'); save((y1 + y2) / 2, G, f'{OUT}/claimB/class2_J404_lp4.mrc')
D, s1 = diff((x1, x2), (y1, y2), tmcore, region); save(D, G, f'{OUT}/claimB/diff_scale_TMcore_preregistered_sd.mrc')
D, s2 = diff((x1, x2), (y1, y2), gr, region); save(D, G, f'{OUT}/claimB/diff_scale_Gprotein_sensitivity_sd.mrc')
poses_out['claimB'] = {'model_pos': pos, 'scale_tmcore': s1, 'scale_gprotein': s2}
json.dump(poses_out, open(f'{OUT}/poses.json', 'w'), indent=1); print('DONE', json.dumps(poses_out)[:400])
