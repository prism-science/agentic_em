# EXPT_1_AG structure panels — CMYK-safe greens & blues palette (zero yellows, zero pinks).
# Mirrors EXPT_1 / EXPT_2 figs/structures/render.py at 1200 dpi with white-outline twins + .cxs/.cxc.
# Run from EXPT_1_AG/:
#   RENDER_SETS="consensus local" chimerax --nogui --offscreen --exit --script eval_rep1/figs/structures/render.py
import json
import os
import sys
from chimerax.core.commands import run

E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
V1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1/figures'
SHARED = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
CELL_MM = 41.0
PX = int(round(CELL_MM / 25.4 * 1200))

# EXPT_1_AG structure & arm colours (zero yellows/pinks; exact sync with figs/lib/sfi.py)
CHAIN = {'R': '#BFE2D2', 'A': '#174B87', 'B': '#D0D0D0', 'C': '#BDBDBD', 'D': '#A8A8A8', 'E': '#E3E3E3'}
LIGHT = ['lighting simple', 'lighting shadows false multiShadow 0 depthCue false intensity 0.25 fillIntensity 0.12 ambientIntensity 1.05', 'material dull']
LIGHT_OPAQUE = ['lighting simple', 'lighting shadows false multiShadow 0 depthCue false intensity 0.55 fillIntensity 0 ambientIntensity 0.85 direction 0,0,-1', 'material dull']
OVER = dict(color='#F2F2F2', tr=0.6)
OPAQUE = '#C8C8C8'
MAPCOL = {'ref': '#B8B8B8', 'arm1': '#52A868', 'arm2': '#246EB9', 'arm3': '#143642'}

# Local-resolution ramp: 2.0-3.1 A (pooled 2nd-98th pct), CMYK-safe seafoam-mint -> emerald -> teal -> cobalt -> midnight navy
# Strictly monotonic in L* (94 -> 12), zero yellow, zero pink!
LO, HI = 2.0, 3.1
RAMP = ['#D8F6E6', '#9EE3BE', '#62CB9A', '#31B093', '#1E939C', '#1D74A3', '#1E5496', '#183773', '#0D1E42']
PAL = ':'.join(f'{LO + i * (HI - LO) / 8:.4f},{c}' for i, c in enumerate(RAMP))
CAP_SENT, CAP_GREY = 3.60, '#9A9A9A'
PAL_CAP = PAL + f':{HI + 0.2:.4f},{CAP_GREY}:{CAP_SENT:.4f},{CAP_GREY}'

POCKET = '#1/R & (#1/A :<5)'
# Non-yellow/non-pink heteroatoms: O deep rust-crimson #9E2A2B, N cobalt #0072BD, S sage-teal #3C9D74
HET = 'color #1 & O #9E2A2B target a; color #1 & N #0072BD target a; color #1 & S #3C9D74 target a'
PEP_GREY = '#C4C4C4'


def white_top():
    R('cartoon style #1 xsection oval width 2.6 thickness 1.0')
    R('color #1 #FFFFFF target ac')
    R(f'color #1/A {PEP_GREY} target ac')
    R('size #1/A stickRadius 0.55')


def white_zoom():
    R(f'show ({POCKET}) & sidechain atoms')
    R('hide #1 & H')
    R('style #1 stick')
    R('color #1 #FFFFFF target a')
    R(f'color #1/A {PEP_GREY} target a')
    R(HET)
    R('size #1/A stickRadius 0.35')
    R(f'size {POCKET} stickRadius 0.25')


def topclip_extras(S):
    if S.get('topclip') is None:
        return (), ()
    ex = ('surface cap false', f'clip near {S["topclip"]} position #1/A')
    if S.get('topdc') is None:
        return ex, ()
    a, b = S['topdc']
    return (ex + (f'lighting depthCue true depthCueStart {a} depthCueEnd {b} depthCueColor white',),
            ('lighting depthCueColor #282828',))


KEYS = ('ref', 'arm1', 'arm2', 'arm3')
SETS = {
    'consensus': dict(lv=json.load(open(f'{E}/viz/figlevels.json')), lvkey='level_site', fig='fig_{}',
                      chains='R,A,B,C,D,E', side='side 0.03 1.2', top='top 0.05 1.6', mapcol=True,
                      zoom=True, topclip=-8, topdc=(0.4, 1.0)),
    'local': dict(lv=json.load(open(f'{E}/viz/figlevels_local.json')), lvkey='level', fig='figL_{}',
                  chains='R,A', side='sideR 0.05 1.25', top='top 0.05 1.6', mapcol=True, zoom=True,
                  topclip=-8, topdc=(0.4, 1.0)),
}
SETS['locres_consensus'] = dict(SETS['consensus'], topdc=None,
                                locres={'ref': 'ref_consensus', 'arm1': 'arm1_J899', 'arm2': 'arm2_J1034', 'arm3': 'arm3_J1039'})
SETS['locres_local'] = dict(SETS['local'], topdc=None,
                            locres={'ref': 'ref_local', 'arm1': 'arm1_J924', 'arm2': 'arm2_J1038', 'arm3': 'arm3_J1047'})
SETS['locres_consensus_capped'] = dict(SETS['locres_consensus'], capped=True)
SETS['locres_local_capped'] = dict(SETS['locres_local'], capped=True)

env_sets = os.environ.get('RENDER_SETS', '').split()
todo = [a for a in (env_sets or sys.argv[1:]) if a in SETS] or list(SETS)
LOG = []


def R(c):
    LOG.append(c)
    return run(session, c)


def panel(D, name, sil, opaque=False, extra=(), extra_white=()):
    for c in (LIGHT_OPAQUE if opaque else LIGHT):
        R(c)
    for c in extra:
        R(c)
    R(f'graphics silhouettes true width {sil} color black depthJump 0.01')
    png = f'{D}/panels/{name}.png'
    run(session, f'save "{png}" width {PX} height {PX} supersample 3 transparentBackground true')
    run(session, f'graphics silhouettes true width {sil} color white depthJump 0.01')
    for c in extra_white:
        run(session, c)
    run(session, f'save "{D}/panels/{name}_white.png" width {PX} height {PX} supersample 3 transparentBackground true')
    run(session, f'graphics silhouettes true width {sil} color black depthJump 0.01')
    for c in extra:
        run(session, c)
    run(session, f'save "{D}/chimerax/{name}.cxs" includeMaps false')
    cam = session.main_view.camera
    m = cam.position.matrix
    vm = ','.join(f'{x:.6g}' for x in m.flatten())
    with open(f'{D}/chimerax/{name}.cxc', 'w') as f:
        f.write(f'# {name}: replays the panel (figs/structures/render.py). Window aspect 1:1.\n')
        f.write('\n'.join(LOG) + '\n')
        f.write(f'view matrix camera {vm}\n')
        f.write(f'# ortho field width {cam.field_width:.4f} A: set in Python with session.main_view.camera.field_width = {cam.field_width:.4f}\n')
        f.write(f'save "{png}" width {PX} height {PX} supersample 3 transparentBackground true\n')
    print('PANEL', name, flush=True)


def fit(spec, pad):
    import numpy as np
    from chimerax.atomic import selected_atoms
    from chimerax.geometry import Place
    run(session, f'select {spec}')
    at = selected_atoms(session)
    run(session, '~select')
    cam = session.main_view.camera
    P = cam.position
    loc = P.inverse().transform_points(at.scene_coords)
    cx, cy = (loc[:, 0].min() + loc[:, 0].max()) / 2, (loc[:, 1].min() + loc[:, 1].max()) / 2
    cam.position = Place(axes=P.axes(), origin=P * np.array([cx, cy, 0.0]))
    cam.field_width = max(np.ptp(loc[:, 0]), np.ptp(loc[:, 1])) * (1 + 2 * pad)
    session.main_view.redraw_needed = True


def scene(S, key, sset):
    LOG.clear()
    run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'):
        ctx.stereo = False
    R('graphics bgColor white')
    R('camera ortho')
    R(f'open {SHARED}/viz/model/7S8L_full.cif')
    R(f'open {E}/viz/maps/{S["fig"].format(key)}.mrc')
    if 'locres' in S:
        _cap = '_capped' if S.get('capped') else ''
        R(f'open {E}/viz/maps/locres_{S["locres"][key]}{_cap}.mrc')
        R('rename #3 id #9')
        R('hide #9 models')
    R('hide #1 atoms,cartoons,surfaces')
    R('cartoon style #1 xsection oval width 2.0 thickness 0.6')
    R('cartoon style #1 modeHelix default')
    R(f'cartoon #1/{S["chains"]}')
    for ch, col in CHAIN.items():
        R(f'color #1/{ch} {col} target ac')
    R('show #1/A atoms')
    R('hide #1/A & H')
    R('style #1/A stick')
    R('size #1/A stickRadius 0.4')
    R('color #1/A byhetero')
    R('hide #1 pbonds')
    R('cartoon tether #1 opacity 0')


def surf(S, vid, key, tr, color):
    lv = S['lv'][key][S['lvkey']]
    R(f'volume #{vid} level {lv:.4g} style surface step 1 capFaces false surfaceSmoothing true smoothingIterations 3')
    R(f'volume #{vid} dimTransparentVoxels false')
    R(f'surface dust #{vid} size 12')
    if 'locres' in S:
        _p, _hi = (PAL_CAP, CAP_SENT) if S.get('capped') else (PAL, HI)
        R(f'color sample #{vid} map #9 palette {_p} range {LO},{_hi} transparency {int(tr * 100)}')
    else:
        R(f'volume #{vid} color {color} transparency {tr}')


def softzone(D, src, spec, rad, oid, key, tag, sig=None):
    run(session, f'runscript {V1}/lib/softzone.py #{src} "{spec}" {rad} #{oid}' + (f' {sig}' if sig else ''))
    p = f'{D}/chimerax/maps/{key}_{tag}.mrc'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    run(session, f'save {p} models #{oid}')
    run(session, f'close #{oid}')
    R(f'open {p} id {oid}')
    R(f'hide #{src} models')


for sset in todo:
    S = SETS[sset]
    D = f'{E}/figs/{sset}'
    os.makedirs(f'{D}/panels', exist_ok=True)
    os.makedirs(f'{D}/chimerax', exist_ok=True)
    for key in KEYS:
        scene(S, key, sset)
        if 'locres' not in S:
            oc = MAPCOL[key] if S.get('mapcol') else OVER['color']
            pc = MAPCOL[key] if S.get('mapcol') else OPAQUE
            surf(S, 2, key, OVER['tr'], oc)
            R('wait 1')
            R(f'runscript {V1}/lib/orient.py {S["side"]}')
            fit(f'#1/{S["chains"]}', 0.04)
            panel(D, f'side_over_{key}', 4)
            R('hide #1 models')
            surf(S, 2, key, 0, pc)
            panel(D, f'side_map_{key}', 2, opaque=True)
            R('show #1 models')
            R('cartoon hide #1/B,C,D,E')
            softzone(D, 2, '#1/R,A', 5, 3, key, 'zoneRA5')
            surf(S, 3, key, OVER['tr'], oc)
            R('wait 1')
            R(f'runscript {V1}/lib/orient.py {S["top"]}')
            fit('#1/R,A', 0.08)
            if S.get('zoom'):
                white_top()
            ex, exw = topclip_extras(S)
            panel(D, f'top_over_{key}', 4, extra=ex, extra_white=exw)
            if S.get('zoom'):
                R('clip off')
                R('lighting depthCue false')
                R('hide #3 models')
                R('cartoon hide #1')
                white_zoom()
                softzone(D, 2, '#1/A', 2.6, 4, key, 'zoneA2.6', 1.5)
                surf(S, 4, key, 0.5, pc)
                R('wait 1')
                R(f'runscript {V1}/lib/orient.py side 0.03')
                fit('#1/A', 0.3)
                panel(D, f'zoom_{key}', 4)
        else:
            surf(S, 2, key, 0, None)
            R('wait 1')
            R(f'runscript {V1}/lib/orient.py {S["side"]}')
            fit(f'#1/{S["chains"]}', 0.04)
            R('hide #1 models')
            panel(D, f'side_map_{key}', 2, opaque=True)
            R('show #1 models')
            R('cartoon hide #1/B,C,D,E')
            softzone(D, 2, '#1/R,A', 5, 3, key, 'zoneRA5')
            surf(S, 3, key, 0, None)
            R('wait 1')
            R(f'runscript {V1}/lib/orient.py {S["top"]}')
            fit('#1/R,A', 0.08)
            R('hide #1 models')
            panel(D, f'top_map_{key}', 2, opaque=True)
            R('show #1 models')
            white_top()
            surf(S, 3, key, 0.3, None)
            ex, exw = topclip_extras(S)
            panel(D, f'top_over_{key}', 4, extra=ex, extra_white=exw)
            R('clip off')
            R('lighting depthCue false')
            R('hide #3 models')
            R('cartoon hide #1')
            white_zoom()
            softzone(D, 2, '#1/A', 2.6, 4, key, 'zoneA2.6', 1.5)
            surf(S, 4, key, 0.5, None)
            R('wait 1')
            R(f'runscript {V1}/lib/orient.py side 0.03')
            fit('#1/A', 0.3)
            panel(D, f'zoom_{key}', 4)
print('RENDER done', todo)
