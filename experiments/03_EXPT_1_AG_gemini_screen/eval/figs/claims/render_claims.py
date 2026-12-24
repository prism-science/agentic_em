# EXPT_1_AG Section 6 structure panels for figs/claims/claims.py (ChimeraX 1.11.1).
# CMYK-safe greens/blues palette (ZERO yellows, ZERO pinks!):
#   +4 SD = #2A9D8F (emerald-teal), -4 SD = #1D4E89 (deep cobalt)
#   State 1 (Cyclic) refined model = #2A9D8F, State 2 (Linear) refined model = #1D4E89
# Renders:
#   diff_arm1, diff_arm2, diff_arm3               (S1 - S2 at +-4 SD + arm focus mask shell)
#   diff_ctrl_arm1, diff_ctrl_arm2, diff_ctrl_arm3 (solvent control at +-4 SD + focus & ctrl shells; if exported)
#   models_arm3                                   (superposed Phenix-refined S1 & S2 peptide models in arm3)
# Run from EXPT_1_AG/: chimerax --nogui --offscreen --exit --script eval_rep1/figs/claims/render_claims.py
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

exec(open('eval_rep1/figs/structures/render.py').read().split("for sset in todo:")[0])
MODEL = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif'
V = f'{E}/viz/s6_view'
POSE = json.load(open(f'{V}/poses.json'))
PX = int(round(52.0 / 25.4 * 1200))
D = f'{E}/figs/claims'
os.makedirs(f'{D}/panels', exist_ok=True)
os.makedirs(f'{D}/chimerax/maps', exist_ok=True)

# Strictly greens & blues (no pinks/reds/yellows)
POS, NEG = '#2A9D8F', '#1D4E89'
STATE = {'S1': '#2A9D8F', 'S2': '#1D4E89'}


def vm(p):
    return ','.join(f'{x:.6f}' for x in np.array(p).flatten())


def start(model_pos):
    LOG.clear(); run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'):
        ctx.stereo = False
    R('graphics bgColor white'); R('camera ortho')
    R(f'open {MODEL}'); R(f'view matrix models #1,{vm(model_pos)}')
    R('hide #1 atoms,cartoons,surfaces'); R('hide #1 pbonds'); R('cartoon tether #1 opacity 0')
    R('cartoon style #1 xsection oval width 2.2 thickness 0.8'); R('color #1 #FFFFFF target ac')
    R(f'color #1/A {PEP_GREY} target ac')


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


# 1. S1 - S2 difference maps (+-4 SD) for all 3 arms, AND solvent controls where exported
for arm in ('arm1', 'arm2', 'arm3'):
    mpos = POSE[arm]['model_pos']
    # Compute a shared framing bounding box including receptor + focus + ctrl masks for this arm
    start(mpos)
    m_foc = open_map(f'{V}/{arm}/mask_focus.mrc', 3)
    m_ctr = open_map(f'{V}/{arm}/mask_ctrl.mrc', 4)
    at = session.models.list(model_id=(1,))[0].atoms
    xyz_rec_foc = np.vstack([at.filter(at.chain_ids == 'R').scene_coords, mask_xyz(m_foc)])
    xyz_with_ctrl = np.vstack([xyz_rec_foc, mask_xyz(m_ctr)])

    # Render S1 - S2
    if not os.path.exists(f'{D}/panels/diff_{arm}.png'):
        start(mpos)
        R('cartoon #1/R,A'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6')
        R('show #1/A atoms'); R('style #1/A stick')
        open_map(f'{V}/{arm}/diff_S1_S2_sd.mrc', 2)
        R(f'volume #2 style surface level -4 color {NEG} level 4 color {POS} step 1 capFaces false')
        R('surface dust #2 size 10')
        open_map(f'{V}/{arm}/mask_focus.mrc', 3)
        R('volume #3 style surface level 0.5 color #BFBFBF transparency 0.82 step 2 capFaces false')
        R('volume #3 dimTransparentVoxels false')
        R('wait 1'); R(f'runscript {V1}/lib/orient.py sideR 0.05')
        fitxyz(xyz_rec_foc, 0.05)
        panel(D, f'diff_{arm}', 3)

    # Render solvent control if exported
    cpath = f'{V}/{arm}/diff_ctrl_sd.mrc'
    if os.path.exists(cpath) and not os.path.exists(f'{D}/panels/diff_ctrl_{arm}.png'):
        start(mpos)
        R('cartoon #1/R,A'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6')
        R('show #1/A atoms'); R('style #1/A stick')
        open_map(cpath, 2)
        R(f'volume #2 style surface level -4 color {NEG} level 4 color {POS} step 1 capFaces false')
        R('surface dust #2 size 10')
        open_map(f'{V}/{arm}/mask_focus.mrc', 3)
        open_map(f'{V}/{arm}/mask_ctrl.mrc', 4)
        R('volume #3,4 style surface level 0.5 color #BFBFBF transparency 0.85 step 2 capFaces false')
        R('volume #3,4 dimTransparentVoxels false')
        R('wait 1'); R(f'runscript {V1}/lib/orient.py sideR 0.05')
        fitxyz(xyz_with_ctrl, 0.04)
        panel(D, f'diff_ctrl_{arm}', 3)

# 2. Panel D: Superposed Phenix-refined peptide models (arm3 S1 Cyclic vs S2 Linear)
if not os.path.exists(f'{D}/panels/models_arm3.png'):
    LOG.clear(); run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'):
        ctx.stereo = False
    R('graphics bgColor white'); R('camera ortho')
    R(f'open {E}/work/rsr_s6/arm3_S1_J1105/rsr_full.pdb id 1')
    R(f'open {E}/work/rsr_s6/arm3_S2_J1104/rsr_full.pdb id 2')
    # Superpose on receptor TM-helix Calpha
    R('matchmaker #2/R:30-57,64-95,103-133,144-167,177-211,219-245,256-280 to #1/R:30-57,64-95,103-133,144-167,177-211,219-245,256-280 pairing ss')
    R('hide #1,2 atoms,cartoons,surfaces'); R('hide #1,2 pbonds')
    R('cartoon #1/R'); R('cartoon style #1/R xsection oval width 1.6 thickness 0.5'); R('color #1/R #E0E0E0 target c')
    R('show #1/A atoms'); R('style #1/A stick'); R(f'color #1/A {STATE["S1"]} target a'); R('size #1/A stickRadius 0.24')
    R('show #2/A atoms'); R('style #2/A stick'); R(f'color #2/A {STATE["S2"]} target a'); R('size #2/A stickRadius 0.24')
    # Align orientation with standard peptide zoom view
    R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.03')
    R('cartoon hide #1/R'); R('show #1/R:85,102,105,106,164,168,170,184,243,248,257,261 atoms')
    R('style #1/R:85,102,105,106,164,168,170,184,243,248,257,261 stick')
    R('color #1/R #DCDCDC target a'); R('size #1/R stickRadius 0.14')
    fit('#1/A', 0.35)
    panel(D, 'models_arm3', 4)

print('CLAIMS RENDER PASS DONE', flush=True)
