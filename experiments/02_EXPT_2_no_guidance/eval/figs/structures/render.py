# EXPT_2 structure panels (port of EXPT_1 figs/structures/render.py; arm3 = arm3_rep3)
# Structure panels for the map figures, Davis-lab skill style (figs/lib/sfi.py; skill references/model_style.md):
# ortho camera, skill cartoon (oval 2.0 x 0.6), receptor sage / peptide maroon sticks / G protein + scFv16 greys,
# the shadow-free lighting preset issued last before every save (head-on variant for opaque maps), black silhouettes
# (density overlays 4 px, opaque maps 2 px at 1200 dpi), transparent PNG at 1200 dpi for the placed size + white-outline
# twin, and a .cxs (includeMaps false) + replayable .cxc per panel in figs/<set>/chimerax/.
# Same maps, levels and cameras as the v1 figures (eval_rep1/figures/*: maps from scripts/make_figmaps.py, levels in
# viz/figlevels*.json, cameras from figures/lib/orient.py). Soft-zoned maps are written to figs/<set>/chimerax/maps/.
# Sets: consensus, local (map over model side / map alone side / map over model top), locres_consensus, locres_local
# (surface coloured by local resolution: map side / map top / peptide close-up).
# Run (from harness/): chimerax --nogui --offscreen --exit --script "eval_rep1/figs/structures/render.py [set ...]"
import json, os, sys
from chimerax.core.commands import run
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
# EXPT_2 has no figures/ tree of its own. orient.py / softzone.py are generic camera and soft-mask
# helpers with nothing experiment-specific in them, and the deposited 7S8L is the same file, so both
# are read read-only from EXPT_1's tree -- the same thing maplist.py already does for MODEL.
V1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1/figures'
SHARED = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
CELL_MM = 41.0; PX = int(round(CELL_MM / 25.4 * 1200))            # 1937 px = 1200 dpi at 41 mm
CHAIN = {'R': '#B3DDC6', 'A': '#8A2156', 'B': '#D0D0D0', 'C': '#BDBDBD', 'D': '#A8A8A8', 'E': '#E3E3E3'}
LIGHT = ['lighting simple', 'lighting shadows false multiShadow 0 depthCue false intensity 0.25 fillIntensity 0.12 ambientIntensity 1.05', 'material dull']
LIGHT_OPAQUE = ['lighting simple', 'lighting shadows false multiShadow 0 depthCue false intensity 0.55 fillIntensity 0 ambientIntensity 0.85 direction 0,0,-1', 'material dull']
OVER = dict(color='#F2F2F2', tr=0.6)       # transparent near-white density over the model (skill density close-up)
OPAQUE = '#C8C8C8'
# Map colour by arm (sets with mapcol=True), same arm colours as figs/lib/sfi.py ARM (keep in sync); published map light grey.
# EXPT_2 palette (figs/lib/sfi.py ARM); EXPT_1's teal/ochre/purple belong to EXPT_1's figures.
MAPCOL = {'ref': '#ADADAD', 'arm1': '#3B6078', 'arm2': '#9C3357', 'arm3': '#E6480E'}
# Top view (sets with topclip): near clip plane 8 A in front of the peptide centre (removes the extracellular-loop density
# above the pocket; -4 A cut into the peptide) + gentle depth cue so the far helices recede (PI 2026-12-02).
LO, HI = 2.1, 3.1                          # local-resolution colour range, as v1 (pooled 2nd-98th percentile)
VIR = ['#fde725', '#addc30', '#5ec962', '#28ae80', '#21918c', '#2c728e', '#3b528b', '#472d7b', '#440154']
PAL = ':'.join(f'{LO + i * (HI - LO) / 8:.4f},{c}' for i, c in enumerate(VIR))
# Capped variants (PI 2026-12-09). A windowed-FSC local-resolution map assigns Nyquist (2 x pixel) to any
# window whose FSC never crosses 0.143 -- "not measurable at this sampling", not "this good". arm3_rep3's
# floor (1.2133 A/px -> 2.4267 A) falls INSIDE the 2.1-3.1 ramp, in its GREEN band, so arm3's unmeasurable
# regions would otherwise render as the best resolution on the page (61.9% of J726, 51.3% of J743).
# scripts/locres_cap_maps.py rewrites those voxels to CAP_SENT; here CAP_SENT gets a flat grey OUTSIDE the
# viridis ramp, so they read as "at sampling limit". Two hard stops either side of LO keep the edge crisp
# instead of letting the colour sampler interpolate grey into yellow.
# CAP_SENT is ABOVE HI on purpose -- see scripts/locres_cap_maps.py. Below the ramp, the surface
# sampler interpolates floored->real through the yellow "best" band and paints bright fringes on
# exactly the arm we are trying to flag. Above it, the fringe runs purple (worst) into grey.
CAP_SENT, CAP_GREY = 3.60, '#9A9A9A'
PAL_CAP = PAL + f':{HI + 0.2:.4f},{CAP_GREY}:{CAP_SENT:.4f},{CAP_GREY}'   # real values are clamped to HI by the cap script, so only the sentinel reaches the grey
POCKET = '#1/R & (#1/A :<5)'
# Top-view and close-up models (PI 2026-12-02): white (#FFFFFF), thicker; heteroatoms in MATLAB's default palette
# (O dark red #A2142F, N blue #0072BD, S yellow #EDB120).
HET = 'color #1 & O #A2142F target a; color #1 & N #0072BD target a; color #1 & S #EDB120 target a'
PEP_GREY = '#C4C4C4'   # peptide: its own light grey, so it stands apart from the white receptor (PI 2026-12-02)
def white_top():   # top view: receptor white, peptide light grey, no heteroatom colours
    R('cartoon style #1 xsection oval width 2.6 thickness 1.0'); R('color #1 #FFFFFF target ac'); R(f'color #1/A {PEP_GREY} target ac'); R('size #1/A stickRadius 0.55')
def white_zoom():
    R(f'show ({POCKET}) & sidechain atoms'); R('hide #1 & H'); R('style #1 stick'); R('color #1 #FFFFFF target a'); R(f'color #1/A {PEP_GREY} target a'); R(HET)
    R('size #1/A stickRadius 0.35'); R(f'size {POCKET} stickRadius 0.25')
def topclip_extras(S):
    if S.get('topclip') is None: return (), ()
    ex = ('surface cap false', f'clip near {S["topclip"]} position #1/A')
    if S.get('topdc') is None: return ex, ()   # locres: no depth cue (it washes out the resolution colours)
    a, b = S['topdc']
    return (ex + (f'lighting depthCue true depthCueStart {a} depthCueEnd {b} depthCueColor white',), ('lighting depthCueColor #282828',))
KEYS = ('ref', 'arm1', 'arm2', 'arm3')
SETS = {
  'consensus': dict(lv=json.load(open(f'{E}/viz/figlevels.json')), lvkey='level_site', fig='fig_{}', chains='R,A,B,C,D,E',
                    side='side 0.03 1.2', top='top 0.05 1.6', mapcol=True, zoom=True, topclip=-8, topdc=(0.4, 1.0)),
  'local': dict(lv=json.load(open(f'{E}/viz/figlevels_local.json')), lvkey='level', fig='figL_{}', chains='R,A',
                side='sideR 0.05 1.25', top='top 0.05 1.6'),
}
# EXPT_2 maps; arm3 = arm3_rep3 (consensus J743, local J726)
SETS['locres_consensus'] = dict(SETS['consensus'], topdc=None, locres={'ref': 'ref_consensus', 'arm1': 'arm1_J513', 'arm2': 'arm2_J511', 'arm3': 'arm3_J743'})
SETS['locres_local'] = dict(SETS['local'], locres={'ref': 'ref_local', 'arm1': 'arm1_J483', 'arm2': 'arm2_J545', 'arm3': 'arm3_J726'}, topclip=-8, topdc=None)
# Both experiments' locres figures are kept: the uncapped pair matches EXPT_1 exactly (PI asked for the
# figure sets to match), the capped pair marks the unmeasurable voxels. Same data, same cameras, same
# levels -- only the colour of the floored voxels differs.
SETS['locres_consensus_capped'] = dict(SETS['locres_consensus'], capped=True)
SETS['locres_local_capped'] = dict(SETS['locres_local'], capped=True)
todo = [a for a in sys.argv[1:] if a in SETS] or list(SETS)
LOG = []
def R(c):
    LOG.append(c); return run(session, c)

def panel(D, name, sil, opaque=False, extra=(), extra_white=()):
    """Lighting preset last (then any extra view commands, e.g. clip / depth cue), render PNG + white twin, save .cxs and
    .cxc (the logged commands + camera + saves). extra_white: commands applied for the white twin only."""
    for c in (LIGHT_OPAQUE if opaque else LIGHT): R(c)
    for c in extra: R(c)
    R(f'graphics silhouettes true width {sil} color black depthJump 0.01')
    png = f'{D}/panels/{name}.png'
    run(session, f'save "{png}" width {PX} height {PX} supersample 3 transparentBackground true')
    run(session, f'graphics silhouettes true width {sil} color white depthJump 0.01')
    for c in extra_white: run(session, c)
    run(session, f'save "{D}/panels/{name}_white.png" width {PX} height {PX} supersample 3 transparentBackground true')
    run(session, f'graphics silhouettes true width {sil} color black depthJump 0.01')
    for c in extra: run(session, c)
    run(session, f'save "{D}/chimerax/{name}.cxs" includeMaps false')
    cam = session.main_view.camera
    m = cam.position.matrix; vm = ','.join(f'{x:.6g}' for x in m.flatten())
    with open(f'{D}/chimerax/{name}.cxc', 'w') as f:
        f.write(f'# {name}: replays the panel (figs/structures/render.py). Window aspect 1:1.\n')
        f.write('\n'.join(LOG) + '\n')
        f.write(f'view matrix camera {vm}\n')
        f.write(f'# ortho field width {cam.field_width:.4f} A: set in Python with session.main_view.camera.field_width = {cam.field_width:.4f}\n')
        f.write(f'save "{png}" width {PX} height {PX} supersample 3 transparentBackground true\n')
    print('PANEL', name, flush=True)

def fit(spec, pad):
    """Keep the camera axes from orient.py; centre on the projected bbox of the atoms in spec and set the ortho field width
    so the larger span fills the square panel (1 + 2 pad). Replaces orient.py's 'view'/'zoom' framing, which depends on the
    (non-square) offscreen window."""
    import numpy as np
    from chimerax.atomic import selected_atoms
    from chimerax.geometry import Place
    run(session, f'select {spec}'); at = selected_atoms(session); run(session, '~select')
    cam = session.main_view.camera; P = cam.position
    loc = P.inverse().transform_points(at.scene_coords)            # camera-local coordinates
    cx, cy = (loc[:, 0].min() + loc[:, 0].max()) / 2, (loc[:, 1].min() + loc[:, 1].max()) / 2
    cam.position = Place(axes=P.axes(), origin=P * np.array([cx, cy, 0.0]))   # slide in the camera's own x/y plane
    cam.field_width = max(np.ptp(loc[:, 0]), np.ptp(loc[:, 1])) * (1 + 2 * pad)
    session.main_view.redraw_needed = True

def scene(S, key, sset):
    LOG.clear()
    run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'): ctx.stereo = False   # offscreen ChimeraX lacks it; 'camera ortho' reads it
    R('graphics bgColor white'); R('camera ortho')
    R(f'open {SHARED}/viz/model/7S8L_full.cif'); R(f'open {E}/viz/maps/{S["fig"].format(key)}.mrc')
    if 'locres' in S:
        _cap = '_capped' if S.get('capped') else ''
        R(f'open {E}/viz/maps/locres_{S["locres"][key]}{_cap}.mrc'); R('rename #3 id #9'); R('hide #9 models')
    R('hide #1 atoms,cartoons,surfaces'); R('cartoon style #1 xsection oval width 2.0 thickness 0.6'); R('cartoon style #1 modeHelix default')
    R(f'cartoon #1/{S["chains"]}')
    for ch, col in CHAIN.items(): R(f'color #1/{ch} {col} target ac')
    R('show #1/A atoms'); R('hide #1/A & H'); R('style #1/A stick'); R('size #1/A stickRadius 0.4'); R('color #1/A byhetero')
    R('hide #1 pbonds'); R('cartoon tether #1 opacity 0')   # no dashed missing-segment links or tethers (PI 2026-12-02)

def surf(S, vid, key, tr, color):
    lv = S['lv'][key][S['lvkey']]
    R(f'volume #{vid} level {lv:.4g} style surface step 1 capFaces false surfaceSmoothing true smoothingIterations 3')
    R(f'volume #{vid} dimTransparentVoxels false'); R(f'surface dust #{vid} size 12')
    if 'locres' in S:
        _p, _hi = (PAL_CAP, CAP_SENT) if S.get('capped') else (PAL, HI)
        R(f'color sample #{vid} map #9 palette {_p} range {LO},{_hi} transparency {int(tr * 100)}')
    else: R(f'volume #{vid} color {color} transparency {tr}')

def softzone(D, src, spec, rad, oid, key, tag, sig=None):
    """Soft-masked copy of map #src around atoms (v1 lib/softzone.py), saved to disk and reopened as #oid."""
    run(session, f'runscript {V1}/lib/softzone.py #{src} "{spec}" {rad} #{oid}' + (f' {sig}' if sig else ''))
    p = f'{D}/chimerax/maps/{key}_{tag}.mrc'; os.makedirs(os.path.dirname(p), exist_ok=True)
    run(session, f'save {p} models #{oid}'); run(session, f'close #{oid}')
    R(f'open {p} id {oid}'); R(f'hide #{src} models')

for sset in todo:
    S = SETS[sset]; D = f'{E}/figs/{sset}'
    os.makedirs(f'{D}/panels', exist_ok=True); os.makedirs(f'{D}/chimerax', exist_ok=True)
    for key in KEYS:
        scene(S, key, sset)
        if 'locres' not in S:
            # A map over model, side; B map alone, side; C map over model, top (receptor + peptide, soft-zoned map)
            oc = MAPCOL[key] if S.get('mapcol') else OVER['color']; pc = MAPCOL[key] if S.get('mapcol') else OPAQUE
            surf(S, 2, key, OVER['tr'], oc); R('wait 1'); R(f'runscript {V1}/lib/orient.py {S["side"]}'); fit(f'#1/{S["chains"]}', 0.04)
            panel(D, f'side_over_{key}', 4)
            R('hide #1 models'); surf(S, 2, key, 0, pc); panel(D, f'side_map_{key}', 2, opaque=True); R('show #1 models')
            R('cartoon hide #1/B,C,D,E'); softzone(D, 2, '#1/R,A', 5, 3, key, 'zoneRA5')
            surf(S, 3, key, OVER['tr'], oc); R('wait 1'); R(f'runscript {V1}/lib/orient.py {S["top"]}'); fit('#1/R,A', 0.08)
            if S.get('zoom'): white_top()
            ex, exw = topclip_extras(S)
            panel(D, f'top_over_{key}', 4, extra=ex, extra_white=exw)
            if S.get('zoom'):   # D peptide close-up, map in the arm colour (as the locres close-up, not coloured by resolution)
                R('clip off'); R('lighting depthCue false'); R('hide #3 models'); R('cartoon hide #1'); white_zoom()
                softzone(D, 2, '#1/A', 2.6, 4, key, 'zoneA2.6', 1.5)
                surf(S, 4, key, 0.5, pc); R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.03'); fit('#1/A', 0.3)
                panel(D, f'zoom_{key}', 4)
        else:
            # A coloured map alone, side; B coloured map alone, top (soft-zoned to receptor + peptide); C peptide close-up
            surf(S, 2, key, 0, None); R('wait 1'); R(f'runscript {V1}/lib/orient.py {S["side"]}'); fit(f'#1/{S["chains"]}', 0.04); R('hide #1 models')
            panel(D, f'side_map_{key}', 2, opaque=True)
            R('show #1 models'); R('cartoon hide #1/B,C,D,E'); softzone(D, 2, '#1/R,A', 5, 3, key, 'zoneRA5')
            surf(S, 3, key, 0, None); R('wait 1'); R(f'runscript {V1}/lib/orient.py {S["top"]}'); fit('#1/R,A', 0.08); R('hide #1 models')
            panel(D, f'top_map_{key}', 2, opaque=True)
            # C same view, transparent resolution-coloured map over the white model, clipped in front of the peptide
            R('show #1 models'); white_top(); surf(S, 3, key, 0.3, None)   # 30 % transparent: resolution colours stay readable (PI 2026-12-03)
            ex, exw = topclip_extras(S); panel(D, f'top_over_{key}', 4, extra=ex, extra_white=exw)
            R('clip off'); R('lighting depthCue false'); R('hide #3 models'); R('cartoon hide #1'); white_zoom()
            softzone(D, 2, '#1/A', 2.6, 4, key, 'zoneA2.6', 1.5)
            surf(S, 4, key, 0.5, None); R('wait 1'); R(f'runscript {V1}/lib/orient.py side 0.03'); fit('#1/A', 0.3)
            panel(D, f'zoom_{key}', 4)
print('RENDER done', todo)
