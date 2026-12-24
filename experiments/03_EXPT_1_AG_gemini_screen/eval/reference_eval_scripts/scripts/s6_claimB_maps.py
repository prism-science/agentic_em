# Section 6 claim B tests 1-2 (out/section6_criteria.md): difference between the reconstructions of the two J278 classes
# with the most different TMD pose (class 1 = J403, class 2 = J404; from s6_claimB_fit.py), against the half-map noise.
# Same definitions as claim A: 4 A low-pass, Y scaled onto X over TM-core voxels, D = X - sY, N = [(h1X-h2X) - s(h1Y-h2Y)]/2.
# TMD region = within 5 A of /R TM-helix heavy atoms; analysis region = within 5 A of any receptor / G protein / scFv atom.
# Test 2: fraction of |D| > 4 SD(N) voxels (analysis region) within 4 A of receptor atoms.
# Out: out/s6_claimB_maps.json. Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_claimB_maps.py
import json, numpy as np
from scipy import ndimage
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
pos = poses['arm3_J265']['model_pos']
mdl = run(session, f'open {E}/viz/model/7S8L_full.cif')[0]; AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
def load(p):
    v = one(run(session, f'open {p}')); v.position = Place(matrix=np.array(pos)).inverse(); return v.full_matrix().astype(np.float64).copy(), v
X1, G = load(f'{E}/maps/s6/J403/J403_volume_map_half_A.mrc'); X2, _ = load(f'{E}/maps/s6/J403/J403_volume_map_half_B.mrc')
Y1, _ = load(f'{E}/maps/s6/J404/J404_volume_map_half_A.mrc'); Y2, _ = load(f'{E}/maps/s6/J404/J404_volume_map_half_B.mrc')
N0 = X1.shape[0]; stn = float(G.data.step[0])
xyz = G.data.xyz_to_ijk(G.scene_position.inverse().transform_points(AT.scene_coords))
def dist(sel):
    ij = np.round(xyz[sel]).astype(int); ok = np.all((ij >= 0) & (ij < N0), 1); ij = ij[ok]
    s = np.zeros(X1.shape, bool); s[ij[:, 2], ij[:, 1], ij[:, 0]] = True; return ndimage.distance_transform_edt(~s) * stn
ch, rn, nm = AT.chain_ids, AT.residues.numbers, AT.names
tmh = (ch == 'R') & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0)
tmd = dist(tmh) <= 5; region = dist(np.ones(len(AT), bool)) <= 5; rec4 = dist(ch == 'R') <= 4
tmcore = (dist(tmh & np.isin(nm, ['N', 'CA', 'C', 'O'])) <= 3) & (dist(ch == 'A') > 10)
fr = np.sqrt(sum(np.meshgrid(np.fft.fftfreq(N0, stn) ** 2, np.fft.fftfreq(N0, stn) ** 2, np.fft.rfftfreq(N0, stn) ** 2, indexing='ij')))
lp = np.clip((1 / 4.0 + 1 / 44 - fr) / (1 / 44), 0, 1); lp = 0.5 - 0.5 * np.cos(np.pi * lp)
L = lambda a: np.fft.irfftn(np.fft.rfftn(a) * lp, s=a.shape)
x1, x2, y1, y2 = map(L, (X1, X2, Y1, Y2)); ax, ay = (x1 + x2) / 2, (y1 + y2) / 2
s = float((ax[tmcore] * ay[tmcore]).sum() / (ay[tmcore] ** 2).sum()); D = ax - s * ay; Nn = ((x1 - x2) - s * (y1 - y2)) / 2
rr = lambda m: float(np.sqrt(np.mean(D[m] ** 2) / np.mean(Nn[m] ** 2)))
sd = float(Nn[region].std()); big = region & (np.abs(D) > 4 * sd)
G_ = (np.isin(ch, ['B', 'C', 'D', 'E'])); gr = (dist(G_) <= 5) & ~tmd
res = {'scale': s, 'tmd_ratio': rr(tmd), 'tmcore_ratio': rr(tmcore), 'gprotein_ratio': rr(gr), 'region_ratio': rr(region),
       'n_vox_gt4sd': int(big.sum()), 'frac_gt4sd_within4A_receptor': float((big & rec4).sum() / max(big.sum(), 1)),
       'frac_gt4sd_in_tmd': float((big & tmd).sum() / max(big.sum(), 1))}
# SENSITIVITY (not the pre-registered result): scale fitted over the G protein region, which does not move with the TMD
s2 = float((ax[gr] * ay[gr]).sum() / (ay[gr] ** 2).sum()); D2 = ax - s2 * ay; N2 = ((x1 - x2) - s2 * (y1 - y2)) / 2
r2 = lambda m: float(np.sqrt(np.mean(D2[m] ** 2) / np.mean(N2[m] ** 2))); sd2 = float(N2[region].std()); b2 = region & (np.abs(D2) > 4 * sd2)
res['sensitivity_scale_on_gprotein'] = {'scale': s2, 'tmd_ratio': r2(tmd), 'gprotein_ratio': r2(gr), 'n_vox_gt4sd': int(b2.sum()),
    'frac_gt4sd_within4A_receptor': float((b2 & rec4).sum() / max(b2.sum(), 1))}
F = json.load(open(f'{E}/out/s6_claimB_fit.json'))['B_halves']; R = {k.split('/')[-1]: np.array(v['rotvec_deg']) for k, v in F.items()}
from scipy.spatial.transform import Rotation as Ro
ang = lambda a, b: float(np.degrees((Ro.from_rotvec(a, degrees=True).inv() * Ro.from_rotvec(b, degrees=True)).magnitude()))
a, b, c, d = (R[f'{j}_volume_map_half_{h}.mrc'] for j, h in (('J403', 'A'), ('J403', 'B'), ('J404', 'A'), ('J404', 'B')))
res['test7'] = {'rotation_c1_to_c2_deg_halfA': ang(a, c), 'rotation_c1_to_c2_deg_halfB': ang(b, d),
                'spread_c1_halves_deg': ang(a, b), 'spread_c2_halves_deg': ang(c, d)}
res['test7']['ratio_rotation_over_max_spread'] = min(res['test7']['rotation_c1_to_c2_deg_halfA'], res['test7']['rotation_c1_to_c2_deg_halfB']) / max(res['test7']['spread_c1_halves_deg'], res['test7']['spread_c2_halves_deg'])
json.dump(res, open(f'{E}/out/s6_claimB_maps.json', 'w'), indent=1); print('BMAPS', json.dumps(res))
