# Section A (PI 2026-11-28): mask check + dip rule. For every map (published included), on its NATIVE grid, with one fixed
# soft mask from the model (5 A dilation + 6 A cosine edge; whole model for the consensus set, receptor+peptide for the local
# set): unmasked FSC, masked (uncorrected) FSC, phase-randomised masked FSC (noise substitution), corrected FSC.
# Phase randomisation beyond the shell where the UNMASKED FSC first drops below 0.8 (k0), independent random phases per half;
# correction applied from k0+2 (RELION). Crossings linearly interpolated between shells.
# Dip rule: search the corrected curve for its first 0.143 crossing starting at shell k0+6 ("with") or k0+2 ("without").
# Out: out/fsc_check.json, rows appended to out/scores_long.tsv.  Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/fsc_check.py
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage
E = 'eval_rep1'; M = f'{E}/maps'
poses = json.load(open(f'{E}/out/poses.json')); j189 = json.load(open(f'{E}/out/arm1_J189_pose.json'))['model_pos']
a1 = json.load(open(f'{E}/out/arm1_axis_flip.json'))['model_pos']
R = f'{E}/ref/emd_24896_half_map_'; D1 = f'{M}/arm1/deliverables/parent_all_particles_J203'
D2 = f'{M}/arm2/deliverables'; D3 = f'{M}/arm3/deliverables/map1_consensus_J265'
MAPS = [  # (set, arm, job, h1, h2, flip, model_pos)
 ('consensus', 'published', 'EMD-24896', R + '1.map', R + '2.map', False, None),
 ('consensus', 'arm1', 'J189', f'{M}/arm1/J189/J189_008_volume_map_half_A.mrc', f'{M}/arm1/J189/J189_008_volume_map_half_B.mrc', True, j189),
 ('consensus', 'arm2', 'J264', f'{D2}/J264_consensus/J264_half_map_A.mrc', f'{D2}/J264_consensus/J264_half_map_B.mrc', False, poses['arm2_J264']['model_pos']),
 ('consensus', 'arm3', 'J265', f'{D3}/J265_008_volume_map_half_A.mrc', f'{D3}/J265_008_volume_map_half_B.mrc', False, poses['arm3_J265']['model_pos']),
 ('local', 'published', 'EMD-24896', R + '1.map', R + '2.map', False, None),
 ('local', 'arm1', 'J203', f'{D1}/J203_local_refine_half_A.mrc', f'{D1}/J203_local_refine_half_B.mrc', True, a1),
 ('local', 'arm2', 'J285', f'{D2}/J285_receptor_local/J285_half_map_A.mrc', f'{D2}/J285_receptor_local/J285_half_map_B.mrc', False, poses['arm2_J285']['model_pos']),
 ('local', 'arm3', 'J288', f'{M}/arm3/J288/J288_003_volume_map_half_A.mrc', f'{M}/arm3/J288/J288_003_volume_map_half_B.mrc', False, poses['arm3_J265']['model_pos']),
]
mdl = run(session, f'open {E}/viz/model/7S8L_full.cif')[0]
AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
def load(path, flip, mpos):
    v = run(session, f'open {path}')[0]
    if flip:
        f = run(session, f'volume flip #{v.id_string} axis z'); f = f[0] if isinstance(f, list) else f
        run(session, f'close #{v.id_string}'); v = f
    if mpos is not None: v.position = Place(matrix=np.array(mpos)).inverse()
    return v
def cross(fq, c, thr, start):
    for k in range(max(start, 1), len(c)):
        if c[k] < thr:
            t = (c[k - 1] - thr) / (c[k - 1] - c[k] + 1e-12); return float(1 / (fq[k - 1] + t * (fq[k] - fq[k - 1])))
    return float(1 / fq[-1])                         # never crossed: Nyquist
res = []; rows = []
for st_, arm, job, h1, h2, flip, mpos in MAPS:
    v1, v2 = load(h1, flip, mpos), load(h2, flip, mpos)
    a, b = v1.full_matrix().astype(np.float64), v2.full_matrix().astype(np.float64); stn = float(v1.data.step[0]); N = a.shape[0]
    at = AT if st_ == 'consensus' else AT.filter((AT.chain_ids == 'R') | (AT.chain_ids == 'A'))
    ij = np.round(v1.data.xyz_to_ijk(v1.scene_position.inverse().transform_points(at.scene_coords))).astype(int)
    ok = np.all((ij >= 0) & (ij < N), 1); ij = ij[ok]
    sd = np.zeros(a.shape, bool); sd[ij[:, 2], ij[:, 1], ij[:, 0]] = True
    d = ndimage.distance_transform_edt(~sd) * stn
    fm = np.where(d <= 5, 1.0, np.where(d >= 11, 0.0, 0.5 * (1 + np.cos(np.pi * (d - 5) / 6))))
    fr = [np.fft.fftfreq(N, stn), np.fft.fftfreq(N, stn), np.fft.rfftfreq(N, stn)]
    shn = np.minimum(np.round(np.sqrt(fr[0][:, None, None]**2 + fr[1][None, :, None]**2 + fr[2][None, None, :]**2) * N * stn).astype(int), N // 2)
    ns = N // 2 + 1; fq = np.arange(ns) / (N * stn)
    def fsc(x, y):
        X, Y = np.fft.rfftn(x), np.fft.rfftn(y)
        num = np.bincount(shn.ravel(), (X * Y.conj()).real.ravel(), ns)
        den = np.sqrt(np.bincount(shn.ravel(), (abs(X)**2).ravel(), ns) * np.bincount(shn.ravel(), (abs(Y)**2).ravel(), ns))
        q = num / np.maximum(den, 1e-30); q[0] = 1; return q
    fu = fsc(a, b); k0 = int(np.argmax(fu[1:] < 0.8)) + 1
    rng = np.random.default_rng(0)
    def rp(x):
        X = np.fft.rfftn(x); hi = shn >= k0
        X[hi] = abs(X[hi]) * np.exp(2j * np.pi * rng.random(int(hi.sum()))); return np.fft.irfftn(X, s=x.shape)
    ft = fsc(a * fm, b * fm); fn = fsc(rp(a) * fm, rp(b) * fm)
    fc = ft.copy(); fc[k0 + 2:] = (ft[k0 + 2:] - fn[k0 + 2:]) / np.maximum(1 - fn[k0 + 2:], 1e-6)
    r = {'set': st_, 'arm': arm, 'job': job, 'px_A': stn, 'box': N, 'nyquist_A': 2 * stn, 'mask_voxels_eq': float(fm.sum()),
         'k0_shell': k0, 'k0_A': float(1 / fq[k0]),
         'unmasked_0143': cross(fq, fu, 0.143, 1), 'masked_uncorr_0143': cross(fq, ft, 0.143, 1), 'masked_uncorr_05': cross(fq, ft, 0.5, 1),
         'corrected_0143_dip_rule': cross(fq, fc, 0.143, k0 + 6), 'corrected_0143_no_dip_rule': cross(fq, fc, 0.143, k0 + 2),
         'corrected_05': cross(fq, fc, 0.5, 1)}
    kc = int(np.argmin(abs(1 / np.maximum(fq, 1e-9) - r['corrected_0143_dip_rule'])))
    r['noise_fsc_at_corrected_0143'] = float(fn[kc])
    r['curves'] = {'freq': fq.round(5).tolist(), 'unmasked': fu.round(4).tolist(), 'masked': ft.round(4).tolist(), 'phase_rand': fn.round(4).tolist(), 'corrected': fc.round(4).tolist()}
    res.append(r)
    print('FSCCHK', st_, arm, job, ' '.join(f"{k}={r[k]:.3f}" for k in ('unmasked_0143', 'masked_uncorr_0143', 'corrected_0143_dip_rule', 'corrected_0143_no_dip_rule', 'noise_fsc_at_corrected_0143')), flush=True)
    meth = f'native grid {stn:.4f} A/px; mask 7S8L {"whole model" if st_ == "consensus" else "/R+/A"} 5 A + 6 A cosine; phase rand beyond unmasked FSC<0.8 (k0={k0}), correction from k0+2'
    for k in ('unmasked_0143', 'masked_uncorr_0143', 'masked_uncorr_05', 'corrected_0143_dip_rule', 'corrected_0143_no_dip_rule', 'corrected_05', 'noise_fsc_at_corrected_0143'):
        rows.append([arm, '1', f'{job} ({st_})', f'fsc_{k}', f'{r[k]:.4f}', meth + ('; 0.143 search from k0+6' if k.endswith('dip_rule') and 'no_' not in k else '; 0.143 search from k0+2' if 'no_dip' in k else ''), f'{h1} ; {h2}'])
    run(session, f'close #{v1.id_string},{v2.id_string}')
json.dump(res, open(f'{E}/out/fsc_check.json', 'w'), indent=0)
L = f'{E}/out/scores_long.tsv'; new = not os.path.exists(L)
old = [] if new else [l for l in open(L).read().splitlines()[1:] if '\tfsc_' not in l]
with open(L, 'w') as f:
    f.write('arm\treplicate\tmap_job\tmetric\tvalue\tmethod\tsource_file\n')
    for l in old: f.write(l + '\n')
    for r_ in rows: f.write('\t'.join(r_) + '\n')
