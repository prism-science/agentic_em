# Section 6 claim A, tests 1-3 (definitions in out/section6_criteria.md). Works on per-class half maps of a 10-class
# classification of arm1's J203 particles (claim: J231; control: hetero reconstruction of the solvent-focus run) or on
# pool half maps directly (equal-N test). arm1 frame, z-flipped and placed with the J203 pose (as Section A).
#   pool half maps = particle-weighted sums of class half maps; 4 A low-pass (cosine edge 4.4 -> 4.0 A);
#   Y scaled onto X by least squares over TM-core voxels; D = X - sY; N = [(h1X - h2X) - s(h1Y - h2Y)] / 2.
#   site ratio = RMS(D)/RMS(N) over the site; test 2: voxels |D| > 4 SD(N) in the analysis region (J199 > 0.5),
#   fraction in the pocket; site ratio / TM-core ratio.
# Control: best 3/3/4 pooling of the 10 classes (maximises the best pair's site ratio; all 2100 partitions tried).
# Usage (ChimeraX):  "s6_claimA_maps.py classes <name> <dir with *class_XX*half_A/B> <counts.json key>"
#                    "s6_claimA_maps.py pools <name> <A_h1>,<A_h2> <B_h1>,<B_h2> <C_h1>,<C_h2>"
# Out: out/s6_claimA_maps.json[name]
import glob, itertools, json, sys, numpy as np
from scipy import ndimage
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'; exec(open(f'{E}/scripts/maplist.py').read())
mode, name = sys.argv[1], sys.argv[2]
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
mdl = run(session, f'open {E}/viz/model/7S8L_full.cif')[0]
AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
def one(x): return x[0] if isinstance(x, (list, tuple)) else x
def load(path):
    v = one(run(session, f'open {path}')); f = one(run(session, f'volume flip #{v.id_string} axis z')); run(session, f'close #{v.id_string}')
    f.position = Place(matrix=np.array(a1)).inverse(); a = f.full_matrix().astype(np.float64).copy(); g = f; return a, g
ref, G = load(f'{D1}/J203_local_refine_half_A.mrc'); N0 = ref.shape[0]; stn = float(G.data.step[0])
xyz = G.data.xyz_to_ijk(G.scene_position.inverse().transform_points(AT.scene_coords))
def dist(sel):
    ij = np.round(xyz[sel]).astype(int); s = np.zeros(ref.shape, bool); s[ij[:, 2], ij[:, 1], ij[:, 0]] = True
    return ndimage.distance_transform_edt(~s) * stn
ch, rn, nm = AT.chain_ids, AT.residues.numbers, AT.names
pep = ch == 'A'; d_pep = dist(pep)
near = np.zeros(len(AT), bool)                                      # receptor residues within 5 A of the peptide
P = AT.scene_coords[pep]
for r in set(zip(ch[ch == 'R'], rn[ch == 'R'])):
    s = (ch == 'R') & (rn == r[1])
    if np.min(np.linalg.norm(AT.scene_coords[s][:, None] - P[None], axis=2)) <= 5: near |= s
tmbb = (ch == 'R') & np.isin(nm, ['N', 'CA', 'C', 'O']) & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0)
site = d_pep <= 6; pocket = site | (dist(near) <= 2.0); tmcore = (dist(tmbb) <= 3) & (d_pep > 10)
j199, _ = load(f'{M}/arm1/deliverables/masks/mask_refine_and_fsc_TMD_pocket_J199.mrc'); region = j199 > 0.5
j201, _ = load(f'{M}/arm1/deliverables/masks/mask_focus_pocket_J201.mrc'); focus = j201 > 0.5           # diagnostics only
cf, _ = load(f'{E}/work/s6/masks/arm1_focus_solvent_ctrl.mrc'); ctrlfocus = cf > 0.5     # control's moved focus
edge = region & (ndimage.distance_transform_edt(region) * stn <= 3); recv = dist((ch == 'R')) <= 4
keep = region | site | ctrlfocus; idx = np.nonzero(keep.ravel())[0]
sel = {k: v.ravel()[idx] for k, v in (('site', site), ('pocket', pocket), ('tmcore', tmcore), ('region', region), ('focus', focus), ('edge', edge), ('rec4', recv), ('ctrlfocus', ctrlfocus))}
fr = np.sqrt(sum(np.meshgrid(np.fft.fftfreq(N0, stn) ** 2, np.fft.fftfreq(N0, stn) ** 2, np.fft.rfftfreq(N0, stn) ** 2, indexing='ij')))
lp = np.clip((1 / 4.0 + 1 / 44 - fr) / (1 / 44), 0, 1); lp = 0.5 - 0.5 * np.cos(np.pi * lp)
def lpv(a): return np.fft.irfftn(np.fft.rfftn(a) * lp, s=a.shape).ravel()[idx]
def pair(X, Y):
    (x1, x2), (y1, y2) = X, Y; ax, ay = (x1 + x2) / 2, (y1 + y2) / 2; t = sel['tmcore']
    s = float(ax[t] @ ay[t] / (ay[t] @ ay[t])); D = ax - s * ay; Nn = ((x1 - x2) - s * (y1 - y2)) / 2
    rr = lambda m: float(np.sqrt(np.mean(D[m] ** 2) / np.mean(Nn[m] ** 2)))
    sd = float(Nn[sel['region']].std()); big = sel['region'] & (np.abs(D) > 4 * sd)
    return {'scale': s, 'site_ratio': rr(sel['site']), 'tmcore_ratio': rr(sel['tmcore']), 'pocket_ratio': rr(sel['pocket']),
            'n_vox_gt4sd': int(big.sum()), 'frac_gt4sd_in_pocket': float((big & sel['pocket']).sum() / max(big.sum(), 1)),
            **{f'diag_frac_gt4sd_{k}': float((big & sel[k]).sum() / max(big.sum(), 1)) for k in ('focus', 'edge', 'rec4')},
            'diag_frac_gt4sd_pocket_or_focus': float((big & (sel['pocket'] | sel['focus'])).sum() / max(big.sum(), 1)), 'diag_focus_ratio': rr(sel['focus']), 'focus_ratio': rr(sel['focus']), 'ctrlfocus_ratio': rr(sel['ctrlfocus'])}
res = {'name': name, 'mode': mode}
if mode == 'classes':
    d, ckey = sys.argv[3], sys.argv[4]
    cnt = json.load(open(f'{E}/work/s6/class_counts.json'))[ckey]
    H = []
    for k in range(10):
        f1 = sorted(glob.glob(f'{d}/*class_{k:02d}*half_A.mrc'))[0]; f2 = f1.replace('half_A', 'half_B')
        H.append((lpv(load(f1)[0]), lpv(load(f2)[0]))); run(session, 'close #2-100')
        print('loaded class', k, flush=True)
    def pool(ks):
        w = np.array([cnt[k] for k in ks], float); w /= w.sum()
        return tuple(sum(wi * H[k][h] for wi, k in zip(w, ks)) for h in (0, 1))
    if len(sys.argv) > 5:                                            # the claimed pooling
        pools = {p.split(':')[1]: [int(x) for x in p.split(':')[0].split(',')] for p in sys.argv[5].split('/')}
        PM = {k: pool(v) for k, v in pools.items()}
        res['pairs'] = {f'{a}-{b}': pair(PM[a], PM[b]) for a, b in itertools.combinations(sorted(PM), 2)}
    else:                                                            # control: best 3/3/4 pooling
        best = {}
        for g1 in itertools.combinations(range(10), 4):
            rest = [k for k in range(10) if k not in g1]
            for g2 in itertools.combinations(rest, 3):
                g3 = tuple(k for k in rest if k not in g2)
                if g2 > g3: continue
                PM = {'p4': pool(g1), 'p3a': pool(g2), 'p3b': pool(g3)}
                pr = {f'{a}-{b}': pair(PM[a], PM[b]) for a, b in itertools.combinations(sorted(PM), 2)}
                for crit in ('site_ratio', 'ctrlfocus_ratio'):
                    m = max(v[crit] for v in pr.values())
                    if crit not in best or m > best[crit][0]: best[crit] = (m, (g1, g2, g3), pr)
        res['best_by'] = {c: {'value': b[0], 'partition': [list(g) for g in b[1]], 'pairs': b[2]} for c, b in best.items()}
        res['pairs'] = best['ctrlfocus_ratio'][2]
    allmean = pool(list(range(10)))
    res['class_vs_all'] = {k: pair(H[k], allmean) for k in range(10)}
elif mode == 'pools':
    PM = {}
    for lab, arg in zip('ABC', sys.argv[3:6]):
        f1, f2 = arg.split(','); PM[lab] = (lpv(load(f1)[0]), lpv(load(f2)[0])); run(session, 'close #2-100')
    res['pairs'] = {f'{a}-{b}': pair(PM[a], PM[b]) for a, b in itertools.combinations('ABC', 2)}
for k, v in res['pairs'].items(): print('PAIR', name, k, json.dumps({a: round(b, 3) for a, b in v.items()}), flush=True)
out = f'{E}/out/s6_claimA_maps.json'
try: allr = json.load(open(out))
except FileNotFoundError: allr = {}
allr[name] = res; json.dump(allr, open(out, 'w'), indent=1)
