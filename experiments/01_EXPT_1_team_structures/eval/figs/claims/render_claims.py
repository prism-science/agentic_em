# Structure panels for the claim figures (Section 6), house style of figs/structures/render.py (exec'd for its helpers:
# R, panel, fit, softzone, white_zoom, LIGHT, ...). Maps from viz/s6_view (scripts/s6_view_export.py: 4 A low-pass, pools /
# classes particle-weighted from per-class half maps, differences in noise-SD units), placed as chimerax/claimA_view.cxc /
# claimB_view.cxc: maps at identity, deposited 7S8L at the stored pose (viz/s6_view/poses.json).
# Claim A (arm 1, three ligand states):
#   poolmap_<A|B|C>   pool map around the peptide (soft zone 2.6 A), contour mean + 4 SD of the unzoned pool map, state colour
#   diff_<AB|AC|BC|ctrl>  difference map at +-4 noise SD (+ muted red, - blue), whole receptor, side view; claim focus mask
#                     J201 and the control's focus mask (moved into solvent) as grey mesh outlines; same camera for all four
#   models            peptide of the three pool models refined into the pool maps (Phenix RSR, work/rsr/arm1_pool*),
#                     superposed on the receptor (matchmaker on chain R), state colours; pocket side chains of pool A white
# Claim B (arm 3, TMD twist):
#   classes_side / classes_tmd  class 1 (J403) and class 2 (J404) maps overlaid (sdLevel 4, transparent), whole complex /
#                     receptor side view
#   diffB_<tmcore|gprot>  class 1 - class 2 at +-4 noise SD, pre-registered TM-core scaling / G-protein scaling (sensitivity)
# Run (from harness/): chimerax --nogui --offscreen --exit --script eval_rep1/figs/claims/render_claims.py
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
exec(open('eval_rep1/figs/structures/render.py').read().split("for sset in todo:")[0])
V = f'{E}/viz/s6_view'; POSE = json.load(open(f'{V}/poses.json'))
PX = int(round(53.0 / 25.4 * 1200))   # claim figures use 53 mm cells (3-column layout); 1200 dpi
D = f'{E}/figs/claims'; os.makedirs(f'{D}/panels', exist_ok=True); os.makedirs(f'{D}/chimerax/maps', exist_ok=True)
STATE = {'A': '#E27184', 'B': '#38549F', 'C': '#8ABDCB'}          # ring / compact / diffuse (also claim B class 1 / 2: A / B)
POS, NEG = '#B5473F', '#4E6DB0'
def vm(p): return ','.join(f'{x:.6f}' for x in np.array(p).flatten())

def start(model_pos):
    LOG.clear(); run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'): ctx.stereo = False
    R('graphics bgColor white'); R('camera ortho')
    R(f'open {E}/viz/model/7S8L_full.cif'); R(f'view matrix models #1,{vm(model_pos)}')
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

# ---------------- claim A ----------------
A = POSE['claimA']['model_pos']
LV_POOL = None
for s, f in (('A', 'pool_A_ring'), ('B', 'pool_B_compact'), ('C', 'pool_C_diffuse')):
    start(A); v = open_map(f'{V}/claimA/{f}.mrc', 2)
    if LV_POOL is None:   # one contour for all three pools: 25th percentile of pool A's density at the peptide heavy atoms
        m1 = session.models.list(model_id=(1,))[0]; pa = m1.atoms.filter((m1.atoms.chain_ids == 'A') & (m1.atoms.element_names != 'H'))
        LV_POOL = float(np.percentile(v.interpolated_values(v.scene_position.inverse().transform_points(pa.scene_coords)), 25))
    lv = LV_POOL
    R('cartoon hide #1'); white_zoom()
    softzone(D, 2, '#1/A', 2.6, 4, f'poolmap_{s}', 'zoneA2.6', 1.5)
    R(f'volume #4 level {lv:.5g} style surface step 1 capFaces false surfaceSmoothing true smoothingIterations 3 color {STATE[s]} transparency 0.5')
    R('cartoon #1/R'); R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.03'); R('cartoon hide #1'); fit('#1/A', 0.3)
    panel(D, f'poolmap_{s}', 4)
xyz_frame = None
for tag, f in (('AB', 'diff_A-B_sd'), ('AC', 'diff_A-C_sd'), ('BC', 'diff_B-C_sd'), ('ctrl', 'diff_control_p3a-p3b_sd')):
    start(A); R('cartoon #1/R,A'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6'); R('show #1/A atoms'); R('style #1/A stick')
    v = open_map(f'{V}/claimA/{f}.mrc', 2)
    R(f'volume #2 style surface level -4 color {NEG} level 4 color {POS} step 1 capFaces false'); R('surface dust #2 size 10')
    m1 = open_map(f'{V}/claimA/mask_J201_focus.mrc', 3); m2 = open_map(f'{V}/claimA/mask_control_focus.mrc', 4)
    R('volume #3,4 style surface level 0.5 color #BFBFBF transparency 0.85 step 2 capFaces false'); R('volume #3,4 dimTransparentVoxels false')   # focus masks: faint shells
    R('wait 1'); R(f'runscript {V1}/lib/orient.py sideR 0.05')
    if xyz_frame is None:
        xyz_frame = np.vstack([session.models.list(model_id=(1,))[0].atoms.filter(session.models.list(model_id=(1,))[0].atoms.chain_ids == 'R').scene_coords, mask_xyz(m1), mask_xyz(m2)])
    fitxyz(xyz_frame, 0.04)
    panel(D, f'diff_{tag}', 3)
# refined pool models (test 7)
LOG.clear(); run(session, 'close session')
ctx = session.main_view.render.opengl_context
if not hasattr(ctx, 'stereo'): ctx.stereo = False
R('graphics bgColor white'); R('camera ortho'); R(f'open {E}/viz/model/7S8L_full.cif')
for i, p in enumerate(('A_ring', 'B_compact', 'C_diffuse')):
    R(f'open {E}/work/rsr/arm1_pool{p}/rsr_full.pdb id {i + 2}')
R('matchmaker #2-4/R to #1/R'); R('hide #1-4 atoms,cartoons,surfaces'); R('hide #1-4 pbonds')
R('cartoon #1'); R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.03'); R('hide #1 cartoons')
R('show #2-4/A & ~H atoms'); R('style #2-4 stick'); R('size #2-4/A stickRadius 0.3')
for i, s in enumerate('ABC'): R(f'color #{i + 2}/A {STATE[s]} target a')
R('show (#2/R & (#2/A :<5)) & sidechain & ~H atoms'); R('color #2/R #FFFFFF target a'); R('size #2/R stickRadius 0.18')
R('color #2/R & O #A2142F target a; color #2/R & N #0072BD target a; color #2/R & S #EDB120 target a')   # peptides: one solid state colour each
fit('#2/A', 0.3); panel(D, 'models', 4)
# ---------------- claim B ----------------
B = POSE['claimB']['model_pos']
# A: the twist itself. Two copies of 7S8L at the stored pose; each fitted as a whole into its class map (4 A), then its
# receptor + peptide (R, A) fitted again as a rigid body (moveWholeMolecules false) = the test's rigid-fit approach.
# Class 1 receptor rose, class 2 navy; G protein / scFv16 of class 1 grey (the class 2 copy's G protein hidden).
for tag, mode, spec, pad in (('twist_side', 'side', '#1', 0.04), ('twist_top', 'top', '#1/R', 0.12)):
    start(B); R(f'open {E}/viz/model/7S8L_full.cif id 5'); R(f'view matrix models #5,{vm(B)}')
    R('hide #5 atoms,cartoons,surfaces'); R('hide #5 pbonds'); R('cartoon tether #5 opacity 0')
    open_map(f'{V}/claimB/class1_J403_lp4.mrc', 2); open_map(f'{V}/claimB/class2_J404_lp4.mrc', 3); R('hide #2,3 models')
    for mdl, mp in ((1, 2), (5, 3)):
        R(f'fitmap #{mdl} & ~H inMap #{mp} resolution 4 moveWholeMolecules true')
        R(f'fitmap #{mdl}/R,A & ~H inMap #{mp} resolution 4 moveWholeMolecules false')
    R('cartoon style #1,5 xsection oval width 2.6 thickness 1.0')
    R('cartoon #1'); R(f'color #1/B,C,D,E {"#D0D0D0" if tag == "twist_side" else "#EBEBEB"} target c'); R(f'color #1/R,A {STATE["A"]} target c')
    R('cartoon #5/R,A'); R(f'color #5/R,A {STATE["B"]} target c')
    if tag == 'twist_top': R('cartoon hide #1/B,C,D,E')   # top view: receptors only
    R('wait 1'); R(f'runscript {V1}/lib/orient.py {mode} 0.05'); fit(spec, pad)
    panel(D, tag, 4)
for tag, f in (('tmcore', 'diff_scale_TMcore_preregistered_sd'), ('gprot', 'diff_scale_Gprotein_sensitivity_sd')):
    start(B); R('cartoon #1'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6')
    open_map(f'{V}/claimB/{f}.mrc', 2)
    R(f'volume #2 style surface level -4 color {NEG} level 4 color {POS} step 1 capFaces false'); R('surface dust #2 size 10')
    R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.05'); fit('#1', 0.04)
    panel(D, f'diffB_{tag}', 3)
print('CLAIMS RENDER done')
