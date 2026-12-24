# EXPT_2 Section 6 viewing volumes. PORT of EXPT_1 scripts/s6_view_export.py -- same recipe, same units:
#   4 A low-pass (cosine edge 4.4 -> 4.0 A); Y scaled onto X by least squares over a reference body;
#   D = X - sY; N = [(h1X - h2X) - s(h1Y - h2Y)] / 2; maps written as D / SD(N in the analysis region),
#   i.e. in noise-SD units. Nothing here is a new test -- the scalings and regions are the ones
#   scripts/s6_t1_rep3.py and s6_t1_claimB.py already used, via scripts/s6_regions.py.
#
# WHAT DIFFERS FROM EXPT_1, and why (none of it is taste):
#  1. Claim A is arm 3 (rep3), not arm 1, and it has TWO pools, not three: the arm's own merge is
#     classes (0,1) vs (2,3) -- so row 1 of claimA has two cells where EXPT_1 had three.
#  2. Each class is its OWN job here (J845-J848 claim, J850-J853 control), where EXPT_1 had several
#     classes inside one job's directory. pools() therefore keys on a job uid, not a class index glob.
#  3. arm 3's consensus pose needs no z-flip (poses flip=False); EXPT_1's arm 1 frame did.
#  4. Claim B is TWO arms here (arm 1 intracellular, arm 2 ECL/vestibule), so claimB volumes are
#     written per arm into claimB_arm1/ and claimB_arm2/.
#  5. The analysis region for claim A is arm 3's J724 pocket mask (EXPT_1 used arm 1's J199).
# Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_view_export.py
# Out: eval_rep1/viz/s6_view/{claimA,claimB_arm1,claimB_arm2}/*.mrc, poses.json
import glob, json, os, sys, numpy as np
from scipy import ndimage
from chimerax.core.commands import run
from chimerax.geometry import Place
from chimerax.map_data import ArrayGridData
from chimerax.map import volume_from_grid_data
E = 'eval_rep1'
sys.path.insert(0, f'{E}/scripts')
from s6_regions import TM, GPROT                                   # noqa: E402  (EXPT_1's TM spans, shared)
OUT = f'{E}/viz/s6_view'
for d in ('claimA', 'claimB_arm1', 'claimB_arm2'): os.makedirs(f'{OUT}/{d}', exist_ok=True)
MODEL = '../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif'      # shared read-only, identical in both
POSES = json.load(open(f'{E}/out/s6_poses.json'))
T1A = json.load(open(f'{E}/out/s6_t1_rep3.json'))
CLAIM_JOBS = {0: 'J845', 1: 'J846', 2: 'J847', 3: 'J848'}          # as scripts/s6_t1_rep3.py
CTRL_JOBS  = {0: 'J850', 1: 'J851', 2: 'J852', 3: 'J853'}
POOL_CLAIM = ((0, 1), (2, 3))                                       # the arm's own merge (J773 / J774)
POOL_CTRL  = tuple(tuple(p) for p in T1A['control_best']['pools'])

def one(x): return x[0] if isinstance(x, (list, tuple)) else x

def lowpass_filter(N0, stn):
    fr = np.sqrt(sum(np.meshgrid(np.fft.fftfreq(N0, stn) ** 2, np.fft.fftfreq(N0, stn) ** 2,
                                 np.fft.rfftfreq(N0, stn) ** 2, indexing='ij')))
    lp = np.clip((1 / 4.0 + 1 / 44 - fr) / (1 / 44), 0, 1); return 0.5 - 0.5 * np.cos(np.pi * lp)

def save(arr, G, path):
    g = ArrayGridData(arr.astype(np.float32), origin=G.data.origin, step=G.data.step)
    v = volume_from_grid_data(g, session, show_dialog=False); run(session, f'save {path} models #{v.id_string}'); v.delete()

def dist_fn(G, AT, shape):
    stn = float(G.data.step[0]); xyz = G.data.xyz_to_ijk(G.scene_position.inverse().transform_points(AT.scene_coords))
    def dist(sel):
        ij = np.round(xyz[sel]).astype(int); ok = np.all((ij >= 0) & (ij < shape[0]), 1); ij = ij[ok]
        s = np.zeros(shape, bool); s[ij[:, 2], ij[:, 1], ij[:, 0]] = True
        return ndimage.distance_transform_edt(~s) * stn
    return dist

def diff(X, Y, fit, region):
    (x1, x2), (y1, y2) = X, Y; ax, ay = (x1 + x2) / 2, (y1 + y2) / 2
    s = float((ax[fit] * ay[fit]).sum() / (ay[fit] ** 2).sum()); D = ax - s * ay
    Nn = ((x1 - x2) - s * (y1 - y2)) / 2
    sd = float(Nn[region].std()); return D / sd, s

poses_out = {}

def frame(pose_key):
    """Open the model in one arm's map frame; return (model, atoms, place, flip)."""
    p = POSES[pose_key]
    mdl = one(run(session, f'open {MODEL}'))
    AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
    return mdl, AT, Place(matrix=np.array(p['model_pos'])).inverse(), bool(p.get('flip'))

def loader(place, flip):
    def load(path):
        v = one(run(session, f'open {path}'))
        if flip:
            f = one(run(session, f'volume flip #{v.id_string} axis z'))   # returns a Volume, not a list
            run(session, f'close #{v.id_string}'); v = f
        v.position = place
        return v.full_matrix().astype(np.float64).copy(), v
    return load

def bodies(G, AT, shape):
    """TM core and G-protein shell on this grid -- EXPT_1's construction exactly."""
    dist = dist_fn(G, AT, shape); ch, rn, nm = AT.chain_ids, AT.residues.numbers, AT.names
    tmh = (ch == 'R') & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0)
    tmbb = tmh & np.isin(nm, ['N', 'CA', 'C', 'O'])
    tmcore = (dist(tmbb) <= 3) & (dist(ch == 'A') > 10)
    gr = (dist(np.isin(ch, list(GPROT))) <= 5) & ~(dist(tmh) <= 5)
    allat = dist(np.ones(len(AT), bool)) <= 5
    return tmcore, gr, allat

# ================= claim A: arm 3 (rep3), pocket sub-states =================
run(session, 'close')
mdl, AT, place, flip = frame('arm3_J743')
load = loader(place, flip)
M3 = f'{E}/maps/s6_rep3'
ref, G = load(f'{E}/maps/arm3_J726/J726_008_volume_map_half_A.mrc')   # arm 3's local map, the claimA backdrop
N0 = ref.shape[0]; lp = lowpass_filter(N0, float(G.data.step[0]))
L = lambda a: np.fft.irfftn(np.fft.rfftn(a) * lp, s=a.shape)
tmcore, _gr, _all = bodies(G, AT, ref.shape)
with_mask = lambda p: load(p)[0]
region = with_mask(f'{E}/work/s6_rep3/mask_pocket_J724.mrc') > 0.5   # analysis region (J724)
for nm_, p in (('mask_J724_region', f'{E}/work/s6_rep3/mask_pocket_J724.mrc'),
               ('mask_control_focus', f'{E}/work/s6_rep3/arm3_focus_solvent_ctrl.mrc')):
    save(with_mask(p), G, f'{OUT}/claimA/{nm_}.mrc')

def pools(jobs, counts, groups, tag):
    P = {}
    for lab, ks in groups.items():
        w = np.array([counts[str(k)] for k in ks], float); w /= w.sum(); h = [0, 0]
        for wi, k in zip(w, ks):
            fA = f'{M3}/{jobs[k]}_volume_map_half_A.mrc'
            for i, f in enumerate((fA, fA.replace('half_A', 'half_B'))):
                a, v = load(f); h[i] = h[i] + wi * L(a); v.delete()
        P[lab] = tuple(h); print('pool', tag, lab, ks, flush=True)
    return P

CNT = T1A['counts']
# Pool names are the arm's OWN labels for its two merged sub-states (J773 = classes 0+1,
# J774 = classes 2+3). They are deliberately NOT called outer/inner: "outer_pocket" and
# "inner_pocket" are the REGIONS the difference is measured in, not what either pool is.
PA = pools(CLAIM_JOBS, CNT['claim'], {'1_J773': POOL_CLAIM[0], '2_J774': POOL_CLAIM[1]}, 'claim')
for k, (h1, h2) in PA.items(): save((h1 + h2) / 2, G, f'{OUT}/claimA/pool_{k}.mrc')
scales = {}
D, s = diff(PA['1_J773'], PA['2_J774'], tmcore, region); scales['A-B'] = s
save(D, G, f'{OUT}/claimA/diff_A-B_sd.mrc'); del PA
PC = pools(CTRL_JOBS, CNT['control'], {'p2a': POOL_CTRL[0], 'p2b': POOL_CTRL[1]}, 'control')
for k, (h1, h2) in PC.items(): save((h1 + h2) / 2, G, f'{OUT}/claimA/control_{k}.mrc')
D, s = diff(PC['p2a'], PC['p2b'], tmcore, region); scales['control p2a-p2b'] = s
save(D, G, f'{OUT}/claimA/diff_control_p2a-p2b_sd.mrc'); del PC
save(L(ref), G, f'{OUT}/claimA/J726_halfA_lp4.mrc')
poses_out['claimA'] = {'arm': 'arm3', 'pose': 'arm3_J743', 'model_pos': POSES['arm3_J743']['model_pos'],
                       'pools_claim': [list(p) for p in POOL_CLAIM], 'pools_control': [list(p) for p in POOL_CTRL],
                       'scales': scales}
print('CLAIM A SCALES', scales, flush=True)

# ================= claim B: arm 1 and arm 2 =================
CB = json.load(open(f'{E}/out/s6_t1_claimB.json'))
for arm, pose_key in (('arm1', 'arm1_J469'), ('arm2', 'arm2_J545')):
    run(session, 'close')
    mdl, AT, place, flip = frame(pose_key); load = loader(place, flip)
    u1, u2 = CB[arm]['uids']; c1, c2 = CB[arm]['classes']
    X1, G = load(f'{E}/maps/s6_claimB/{u1}_volume_map_half_A.mrc')
    X2, _ = load(f'{E}/maps/s6_claimB/{u1}_volume_map_half_B.mrc')
    Y1, _ = load(f'{E}/maps/s6_claimB/{u2}_volume_map_half_A.mrc')
    Y2, _ = load(f'{E}/maps/s6_claimB/{u2}_volume_map_half_B.mrc')
    lpB = lowpass_filter(X1.shape[0], float(G.data.step[0]))
    LB = lambda a: np.fft.irfftn(np.fft.rfftn(a) * lpB, s=a.shape)
    x1, x2, y1, y2 = map(LB, (X1, X2, Y1, Y2)); del X1, X2, Y1, Y2
    tmcoreB, grB, regionB = bodies(G, AT, x1.shape)
    d = f'{OUT}/claimB_{arm}'
    save((x1 + x2) / 2, G, f'{d}/class1_{u1}_lp4.mrc'); save((y1 + y2) / 2, G, f'{d}/class2_{u2}_lp4.mrc')
    D, s1 = diff((x1, x2), (y1, y2), tmcoreB, regionB); save(D, G, f'{d}/diff_scale_TMcore_preregistered_sd.mrc')
    D, s2 = diff((x1, x2), (y1, y2), grB, regionB); save(D, G, f'{d}/diff_scale_Gprotein_sensitivity_sd.mrc')
    poses_out[f'claimB_{arm}'] = {'arm': arm, 'pose': pose_key, 'model_pos': POSES[pose_key]['model_pos'],
                                  'classes': [c1, c2], 'uids': [u1, u2],
                                  'scale_tmcore': s1, 'scale_gprotein': s2}
    print('CLAIM B', arm, u1, u2, 'scales', s1, s2, flush=True)
json.dump(poses_out, open(f'{OUT}/poses.json', 'w'), indent=1)
print('DONE')
