# EXPT_1_AG port of EXPT_2 figs/particles/views_render.py.
# Representative views for the orientation figure (panel B): 7S8L complex seen from the G protein side (bottom),
# side (membrane plane horizontal, extracellular up), and extracellular side (top), coloured in EXPT_1_AG CHAIN colours.
import os
from chimerax.core.commands import run
exec(open('eval_rep1/figs/structures/render.py').read().split("for sset in todo:")[0])
D = f'{E}/figs/particles'; os.makedirs(f'{D}/panels', exist_ok=True); os.makedirs(f'{D}/chimerax', exist_ok=True)
MM_V = 13.0; PXV = int(round(MM_V / 25.4 * 1200))
for name, mode in (('view_gprotein', 'bottom'), ('view_side', 'side'), ('view_extracellular', 'top')):
    LOG.clear(); run(session, 'close session')
    ctx = session.main_view.render.opengl_context
    if not hasattr(ctx, 'stereo'): ctx.stereo = False
    R('graphics bgColor white'); R('camera ortho')
    R(f'open {SHARED}/viz/model/7S8L_full.cif'); R('hide #1 atoms,cartoons,surfaces'); R('hide #1 pbonds')
    for ch, col in CHAIN.items(): R(f'color #1/{ch} {col} target a')
    R('molmap #1 8 gridSpacing 1.5'); R('volume #2 step 1'); R('color zone #2 near #1 distance 5')
    R('cartoon #1'); R('wait 1'); R(f'runscript {V1}/lib/orient.py {mode} 0.05'); fit('#1', 0.04); R('hide #1 cartoons'); R('clip off'); R('wait 1')
    for c in LIGHT: R(c)
    R('graphics silhouettes true width 3 color black depthJump 0.03')
    png = f'{D}/panels/{name}.png'
    run(session, f'save "{png}" width {PXV} height {PXV} supersample 3 transparentBackground true')
    run(session, 'graphics silhouettes true width 3 color white depthJump 0.03')
    run(session, f'save "{D}/panels/{name}_white.png" width {PXV} height {PXV} supersample 3 transparentBackground true')
    run(session, 'graphics silhouettes true width 3 color black depthJump 0.03')
    run(session, f'save "{D}/chimerax/{name}.cxs" includeMaps true')
    cam = session.main_view.camera; vm = ','.join(f'{x:.6g}' for x in cam.position.matrix.flatten())
    with open(f'{D}/chimerax/{name}.cxc', 'w') as f:
        f.write(f'# {name}: replays the view (figs/particles/views_render.py)\n' + '\n'.join(LOG) + '\n')
        f.write(f'view matrix camera {vm}\n# ortho field width {cam.field_width:.4f} A (set in Python)\n')
        f.write(f'save "{png}" width {PXV} height {PXV} supersample 3 transparentBackground true\n')
    print('VIEW', name, flush=True)
