# EXPT_2 structure panels for the claim figures (Section 6). PORT of EXPT_1 figs/claims/render_claims.py,
# house style of figs/structures/render.py (exec'd for R, panel, fit, softzone, white_zoom, LIGHT, ...).
# Maps from viz/s6_view (scripts/s6_view_export.py: 4 A low-pass, pools / classes particle-weighted from
# per-class half maps, differences in noise-SD units).
# Claim A (arm 3 rep3, pocket sub-states):
#   poolmap_<A|B>     pool map around the peptide (soft zone 2.6 A), contour = 25th percentile of pool A's
#                     density at the peptide heavy atoms, one level for both pools, state colour
#   diff_<AB|ctrl>    difference at +-4 noise SD (+ muted red, - blue), whole receptor; the J724 analysis
#                     mask and the control's moved focus mask as faint grey shells; same camera for both
# Claim B (arm 1 intracellular, arm 2 ECL/vestibule) -- rendered once per arm:
#   twist_side / twist_top   the two class maps' rigid fits of 7S8L, class 1 rose / class 2 navy
#   diffB_<tmcore|gprot>     class 1 - class 2 at +-4 SD, pre-registered TM-core vs G-protein scaling
#
# DIFFERENCES FROM EXPT_1's RENDERER (all forced by what EXPT_2 ran):
#  1. Claim A has TWO pools (outer / inner), not three states, so there are 2 pool panels and 1 claim
#     difference (A-B) instead of 3 and 3.
#  2. The 'models' panel is NOT rendered: it shows test 7's refined pool models, and EXPT_2 never ran
#     test 7 (out/rsr.json claimA_test7 is empty). claims.py draws that cell as "test 7 not run".
#  3. Claim B runs twice, once per arm, into panels suffixed _arm1 / _arm2.
#  4. 7S8L comes from EXPT_1's shared viz/model (identical file; EXPT_2 has no viz/model of its own).
# Run (from EXPT_2/): chimerax --nogui --offscreen --exit --script eval_rep1/figs/claims/render_claims.py
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
exec(open('eval_rep1/figs/structures/render.py').read().split("for sset in todo:")[0])
MODEL = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif'
V = f'{E}/viz/s6_view'; POSE = json.load(open(f'{V}/poses.json'))
PX = int(round(53.0 / 25.4 * 1200))   # claim figures use 53 mm cells (3-column layout); 1200 dpi
D = f'{E}/figs/claims'; os.makedirs(f'{D}/panels', exist_ok=True); os.makedirs(f'{D}/chimerax/maps', exist_ok=True)
# Semantic colours, identical to EXPT_1: these label map states and difference sign, not arms, so they do
# NOT move to EXPT_2's arm palette. (Arm colours appear only in the plot panels, drawn by claims.py.)
STATE = {'A': '#E27184', 'B': '#38549F', 'C': '#8ABDCB'}
POS, NEG = '#B5473F', '#4E6DB0'
def vm(p): return ','.join(f'{x:.6f}' for x in np.array(p).flatten())

def start(model_pos):
    LOG.clear(); run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'): ctx.stereo = False
    R('graphics bgColor white'); R('camera ortho')
    R(f'open {MODEL}'); R(f'view matrix models #1,{vm(model_pos)}')
    R('hide #1 atoms,cartoons,surfaces'); R('hide #1 pbonds'); R('cartoon tether #1 opacity 0')
    R('cartoon style #1 xsection oval width 2.6 thickness 1.0'); R('color #1 #FFFFFF target ac'); R(f'color #1/A {PEP_GREY} target ac')

def fitxyz(xyz, pad):
    cam = session.main_view.camera; P = cam.position
    loc = P.inverse().transform_points(xyz)
    cx, cy = (loc[:, 0].min() + loc[:, 0].max()) / 2, (loc[:, 1].min() + loc[:, 1].max()) / 2
    cam.position = Place(axes=P.axes(), origin=P * np.array([cx, cy, 0.0]))
    cam.field_width = max(np.ptp(loc[:, 0]), np.ptp(loc[:, 1])) * (1 + 2 * pad)

def mask_xyz(v):
    a = v.full_matrix(); k = np.argwhere(a > 0.5)[:, ::-1]
    return v.scene_position.transform_points(v.data.ijk_to_xyz(k[:: max(1, len(k) // 4000)]))

def open_map(path, mid):
    R(f'open {path} id {mid}'); return session.models.list(model_id=(mid,))[0]

# ---------------- claim A: arm 3, two pocket sub-states ----------------
A = POSE['claimA']['model_pos']
LV_POOL = None
for s, f in (('A', 'pool_1_J773'), ('B', 'pool_2_J774')):
    start(A); v = open_map(f'{V}/claimA/{f}.mrc', 2)
    if LV_POOL is None:   # one contour for both pools: 25th percentile of pool A's density at the peptide
        m1 = session.models.list(model_id=(1,))[0]; pa = m1.atoms.filter((m1.atoms.chain_ids == 'A') & (m1.atoms.element_names != 'H'))
        LV_POOL = float(np.percentile(v.interpolated_values(v.scene_position.inverse().transform_points(pa.scene_coords)), 25))
    lv = LV_POOL
    R('cartoon hide #1'); white_zoom()
    softzone(D, 2, '#1/A', 2.6, 4, f'poolmap_{s}', 'zoneA2.6', 1.5)
    R(f'volume #4 level {lv:.5g} style surface step 1 capFaces false surfaceSmoothing true smoothingIterations 3 color {STATE[s]} transparency 0.5')
    R('cartoon #1/R'); R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.03'); R('cartoon hide #1'); fit('#1/A', 0.3)
    panel(D, f'poolmap_{s}', 4)
xyz_frame = None
for tag, f in (('AB', 'diff_A-B_sd'), ('ctrl', 'diff_control_p2a-p2b_sd')):
    start(A); R('cartoon #1/R,A'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6'); R('show #1/A atoms'); R('style #1/A stick')
    v = open_map(f'{V}/claimA/{f}.mrc', 2)
    R(f'volume #2 style surface level -4 color {NEG} level 4 color {POS} step 1 capFaces false'); R('surface dust #2 size 10')
    m1 = open_map(f'{V}/claimA/mask_J724_region.mrc', 3); m2 = open_map(f'{V}/claimA/mask_control_focus.mrc', 4)
    R('volume #3,4 style surface level 0.5 color #BFBFBF transparency 0.85 step 2 capFaces false'); R('volume #3,4 dimTransparentVoxels false')
    R('wait 1'); R(f'runscript {V1}/lib/orient.py sideR 0.05')
    if xyz_frame is None:
        at = session.models.list(model_id=(1,))[0].atoms
        xyz_frame = np.vstack([at.filter(at.chain_ids == 'R').scene_coords, mask_xyz(m1), mask_xyz(m2)])
    fitxyz(xyz_frame, 0.04)
    panel(D, f'diff_{tag}', 3)
# test 7 ('models' panel) is deliberately not rendered -- EXPT_2 never ran it. See the header.
# ---------------- claim B: arm 1 and arm 2 ----------------
for arm in ('arm1', 'arm2'):
    P = POSE[f'claimB_{arm}']; B = P['model_pos']; u1, u2 = P['uids']
    c1 = f'{V}/claimB_{arm}/class1_{u1}_lp4.mrc'; c2 = f'{V}/claimB_{arm}/class2_{u2}_lp4.mrc'
    for tag, mode, spec, pad in (('twist_side', 'side', '#1', 0.04), ('twist_top', 'top', '#1/R', 0.12)):
        start(B); R(f'open {MODEL} id 5'); R(f'view matrix models #5,{vm(B)}')
        R('hide #5 atoms,cartoons,surfaces'); R('hide #5 pbonds'); R('cartoon tether #5 opacity 0')
        open_map(c1, 2); open_map(c2, 3); R('hide #2,3 models')
        for mdl, mp in ((1, 2), (5, 3)):
            R(f'fitmap #{mdl} & ~H inMap #{mp} resolution 4 moveWholeMolecules true')
            R(f'fitmap #{mdl}/R,A & ~H inMap #{mp} resolution 4 moveWholeMolecules false')
        R('cartoon style #1,5 xsection oval width 2.6 thickness 1.0')
        R('cartoon #1'); R(f'color #1/B,C,D,E {"#D0D0D0" if tag == "twist_side" else "#EBEBEB"} target c'); R(f'color #1/R,A {STATE["A"]} target c')
        R('cartoon #5/R,A'); R(f'color #5/R,A {STATE["B"]} target c')
        if tag == 'twist_top': R('cartoon hide #1/B,C,D,E')   # top view: receptors only
        R('wait 1'); R(f'runscript {V1}/lib/orient.py {mode} 0.05'); fit(spec, pad)
        panel(D, f'{tag}_{arm}', 4)
    for tag, f in (('tmcore', 'diff_scale_TMcore_preregistered_sd'), ('gprot', 'diff_scale_Gprotein_sensitivity_sd')):
        start(B); R('cartoon #1'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6')
        open_map(f'{V}/claimB_{arm}/{f}.mrc', 2)
        R(f'volume #2 style surface level -4 color {NEG} level 4 color {POS} step 1 capFaces false'); R('surface dust #2 size 10')
        R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.05'); fit('#1', 0.04)
        panel(D, f'diffB_{tag}_{arm}', 3)
print('CLAIMS RENDER done')
