# Figure maps with identical processing for every arm (PI 2026-11-27): show each map's real resolution.
#   source  : each map's two half maps, put in the 7S8L frame (correct hand) on the common viz grid
#   filter  : RELION-style post-processing with one recipe for all: masked-half FSC on each map's NATIVE grid (same atom mask,
#             phase-randomisation corrected; resampling would distort high-res shells) ->
#             weight sqrt(2FSC/(1+FSC)) per shell, B = -50 A^2, zero beyond FSC 0.143 (each map keeps its own resolution)
#   FSC mask: 5 A + 6 A cosine edge around the masked atoms (as metrics.py)
#   mask    : one soft mask for all = voxels within 6 A of any 7S8L atom, Gaussian edge sigma 2.5 A
#   level   : atom inclusion: the contour encloses 85% of model heavy atoms (weakest 15% may drop out), same for every map;
#             'level' for the whole complex, 'level_site' for receptor + peptide (/R,/A)
# Sets: 'consensus' (default; mask around the whole model) -> viz/maps/fig_<key>.mrc + viz/figlevels.json;
#       'local' (local refinements; mask around receptor + peptide only) -> viz/maps/figL_<key>.mrc + viz/figlevels_local.json
# Run: chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/make_figmaps.py [consensus|local]"
import json, sys, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage
E = 'eval_rep1'; V = f'{E}/viz'; M = f'{E}/maps'
B, MR, MS, INC = -50.0, 6.0, 2.5, 0.85
poses = json.load(open(f'{E}/out/poses.json')); j189 = json.load(open(f'{E}/out/arm1_J189_pose.json'))['model_pos']
D2 = f'{M}/arm2/deliverables/J264_consensus'; D3 = f'{M}/arm3/deliverables/map1_consensus_J265'
SRC = {  # key: (half A, half B, flip, model_pos)
 'ref':  (f'{E}/ref/emd_24896_half_map_1.map', f'{E}/ref/emd_24896_half_map_2.map', False, None),
 'arm1': (f'{M}/arm1/J189/J189_008_volume_map_half_A.mrc', f'{M}/arm1/J189/J189_008_volume_map_half_B.mrc', True, j189),
 'arm2': (f'{D2}/J264_half_map_A.mrc', f'{D2}/J264_half_map_B.mrc', False, poses['arm2_J264']['model_pos']),
 'arm3': (f'{D3}/J265_008_volume_map_half_A.mrc', f'{D3}/J265_008_volume_map_half_B.mrc', False, poses['arm3_J265']['model_pos']),
}
SET = sys.argv[1] if len(sys.argv) > 1 else 'consensus'
D1 = f'{M}/arm1/deliverables/parent_all_particles_J203'; a1 = json.load(open(f'{E}/out/arm1_axis_flip.json'))['model_pos']
D2L = f'{M}/arm2/deliverables/J285_receptor_local'
if SET == 'local':   # published has no local map: its half maps go through the identical receptor-masked pipeline; arm3's J288 was dropped by arm3 (pulled from PRISM)
    SRC = {'ref': SRC['ref'],
           'arm1': (f'{D1}/J203_local_refine_half_A.mrc', f'{D1}/J203_local_refine_half_B.mrc', True, a1),
           'arm2': (f'{D2L}/J285_half_map_A.mrc', f'{D2L}/J285_half_map_B.mrc', False, poses['arm2_J285']['model_pos']),
           'arm3': (f'{M}/arm3/J288/J288_003_volume_map_half_A.mrc', f'{M}/arm3/J288/J288_003_volume_map_half_B.mrc', False, poses['arm3_J265']['model_pos'])}  # J288: same frame/hand as J265 (CC 0.96)
PFX, LVF = ('figL_', 'figlevels_local.json') if SET == 'local' else ('fig_', 'figlevels.json')
run(session, 'close')
mdl = run(session, f'open {V}/model/7S8L_full.cif')[0]
grid = run(session, f'open {V}/maps/arm2_J264_consensus_unsharp.mrc')[0]
st = float(grid.data.step[0]); n = grid.full_matrix().shape
at = mdl.atoms; at = at.filter(at.element_names != 'H')
if SET == 'local': at = at.filter((at.chain_ids == 'R') | (at.chain_ids == 'A'))     # mask = receptor + peptide
def ijk(a): return np.round(grid.data.xyz_to_ijk(grid.scene_position.inverse().transform_points(a.scene_coords))).astype(int)
I_all = ijk(at); sa = at.filter((at.chain_ids == 'R') | (at.chain_ids == 'A')); I_site = ijk(sa)
seed = np.zeros(n, bool); seed[I_all[:, 2], I_all[:, 1], I_all[:, 0]] = True
dist = ndimage.distance_transform_edt(~seed) * st
mask = ndimage.gaussian_filter((dist <= MR).astype(np.float32), MS / st)                   # display mask
fmask = np.where(dist <= 5, 1.0, np.where(dist >= 11, 0.0, 0.5 * (1 + np.cos(np.pi * (dist - 5) / 6))))  # FSC mask = metrics.py (5 A + 6 A cosine)
f = [np.fft.fftfreq(k, st) for k in n[:2]] + [np.fft.rfftfreq(n[2], st)]
s = np.sqrt(f[0][:, None, None]**2 + f[1][None, :, None]**2 + f[2][None, None, :]**2)
sh = np.minimum((s * n[0] * st).round().astype(int), n[0] // 2); nsh = n[0] // 2 + 1
def load_half(path, flip, mpos):
    """-> (array on the common grid, native array, native step, native FSC mask). The FSC is computed on the native grid:
    resampling onto the 0.91 A grid distorts the high-resolution shells (masked FSC stays high up to the source Nyquist)."""
    v = run(session, f'open {path}')[0]
    if flip:
        fv = run(session, f'volume flip #{v.id_string} axis z'); fv = fv[0] if isinstance(fv, list) else fv
        run(session, f'close #{v.id_string}'); v = fv
    if mpos is not None: v.position = Place(matrix=np.array(mpos)).inverse()
    nat = v.full_matrix().astype(np.float64); stn = float(v.data.step[0])
    ij = np.round(v.data.xyz_to_ijk(v.scene_position.inverse().transform_points(at.scene_coords))).astype(int)
    ok = np.all((ij >= 0) & (ij < np.array(nat.shape[::-1])), 1); ij = ij[ok]
    sd = np.zeros(nat.shape, bool); sd[ij[:, 2], ij[:, 1], ij[:, 0]] = True
    d = ndimage.distance_transform_edt(~sd) * stn
    fm = np.where(d <= 5, 1.0, np.where(d >= 11, 0.0, 0.5 * (1 + np.cos(np.pi * (d - 5) / 6))))
    r = run(session, f'volume resample #{v.id_string} onGrid #{grid.id_string}'); r = r[0] if isinstance(r, list) else r
    a = r.full_matrix().astype(np.float64); run(session, f'close #{v.id_string},{r.id_string}'); return a, nat, stn, fm

def native_fsc(n1, n2, stn, fm):
    """Masked, phase-randomisation-corrected FSC on the native grid (as metrics.py). -> (shell freqs 1/A, corrected FSC, k0)."""
    N = n1.shape[0]; fr = [np.fft.fftfreq(N, stn), np.fft.fftfreq(N, stn), np.fft.rfftfreq(N, stn)]
    r = np.sqrt(fr[0][:, None, None]**2 + fr[1][None, :, None]**2 + fr[2][None, None, :]**2)
    shn = np.minimum(np.round(r * N * stn).astype(int), N // 2); ns = N // 2 + 1
    def f(x, y):
        X, Y = np.fft.rfftn(x), np.fft.rfftn(y)
        num = np.bincount(shn.ravel(), (X * Y.conj()).real.ravel(), ns)
        den = np.sqrt(np.bincount(shn.ravel(), (abs(X)**2).ravel(), ns) * np.bincount(shn.ravel(), (abs(Y)**2).ravel(), ns))
        q = num / np.maximum(den, 1e-30); q[0] = 1; return q
    fu = f(n1, n2); k0 = int(np.argmax(fu[1:] < 0.8)) + 1
    rng = np.random.default_rng(0)
    def rp(x):
        X = np.fft.rfftn(x); hi = shn >= k0
        X[hi] = abs(X[hi]) * np.exp(2j * np.pi * rng.random(int(hi.sum()))); return np.fft.irfftn(X, s=x.shape)
    ft = f(n1 * fm, n2 * fm); fn = f(rp(n1) * fm, rp(n2) * fm)
    c = ft.copy(); c[k0 + 2:] = (ft[k0 + 2:] - fn[k0 + 2:]) / np.maximum(1 - fn[k0 + 2:], 1e-6)
    return np.arange(ns) / (N * stn), np.clip(c, 0, 1), k0

out = {}
for key, (h1, h2, flip, mpos) in SRC.items():
    (A1, N1, stn, fm), (A2, N2, _, _) = load_half(h1, flip, mpos), load_half(h2, flip, mpos)
    U1, U2 = np.fft.rfftn(A1), np.fft.rfftn(A2); px = stn
    fq, fsc, k0 = native_fsc(N1, N2, stn, fm)
    ks = k0 + 6                                            # skip the narrow dip at the start of the correction (edge-shell artefact)
    kc = ks + int(np.argmax(fsc[ks:] < 0.143)) if (fsc[ks:] < 0.143).any() else len(fsc) - 1
    res = 1 / fq[kc]
    wn = np.sqrt(2 * fsc / (1 + fsc)); wn[kc:] = 0
    wgrid = np.interp(s, fq, wn, right=0.0)                 # weight as a function of resolution, on the common grid
    filt = wgrid * np.exp(-B * s**2 / 4)
    m = np.fft.irfftn((U1 + U2) / 2 * filt, s=n) * mask
    lev = float(np.quantile(m[I_all[:, 2], I_all[:, 1], I_all[:, 0]], 1 - INC))
    lev_site = float(np.quantile(m[I_site[:, 2], I_site[:, 1], I_site[:, 0]], 1 - INC))
    c = run(session, f'volume copy #{grid.id_string}'); c = c[0] if isinstance(c, list) else c
    c.full_matrix()[:] = m.astype(np.float32); c.data.values_changed()
    run(session, f'save {V}/maps/{PFX}{key}.mrc models #{c.id_string}'); run(session, f'close #{c.id_string}')
    out[key] = {'level': lev, 'level_site': lev_site, 'fsc0143_A': round(res, 2), 'px_A': px, 'halves': [h1, h2], 'flipped': flip}
    print('FIGMAP', key, f'res {res:.2f} A  level {lev:.4g}  site {lev_site:.4g}', flush=True)
out['_processing'] = f'set {SET}: masked-half FSC weighting, B {B}, cut at FSC 0.143; mask {MR} A + sigma {MS} A around 7S8L; levels enclose {INC:.0%} of heavy atoms'
json.dump(out, open(f'{V}/{LVF}', 'w'), indent=1)
