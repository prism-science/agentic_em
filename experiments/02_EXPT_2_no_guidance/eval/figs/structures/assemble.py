# EXPT_2 port of EXPT_1 figs/structures/assemble.py.
# Page assembly for the map figures (Davis-lab skill style, figs/lib/sfi.py), from the panels of figs/structures/render.py.
# 180 mm wide; columns = published (EMD-24896) / arm 1 / arm 2 / arm 3; panel letters per row; one 20 A scale bar per row
# (all maps in a row share one camera and field width, read from the panel .cxc files).
#   consensus, local:   A map over model (side)   B map alone (side)   C map over model (top, receptor + peptide)
#   locres_consensus, locres_local: A side   B top   C peptide close-up; surfaces coloured by local resolution (colour bar)
# EXPT_2 maps: consensus = arm 1 J513, arm 2 J511, arm 3 J743; local = arm 1 J483, arm 2 J545, arm 3 J726
# (arm3 = arm3_rep3; arm1's and arm3's local maps are ones they ran and DROPPED). (published: its consensus
# half maps through the receptor-mask pipeline). Processing and levels as in scripts/make_figmaps.py (see the v1 figures).
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/structures/assemble.py [set ...]
import json, re, sys
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
from matplotlib import cm, colors
KEYS = ('ref', 'arm1', 'arm2', 'arm3'); AK = {'ref': 'published', 'arm1': 'arm1', 'arm2': 'arm2', 'arm3': 'arm3'}
ROWS = {'consensus': [('side_map', 'map'), ('side_over', 'map over model'), ('top_over', 'top view'), ('zoom', 'peptide')],
        'local': [('side_over', 'map over model'), ('side_map', 'map'), ('top_over', 'top view')],
        'locres_consensus': [('side_map', 'side view'), ('top_map', 'top view'), ('top_over', 'pocket'), ('zoom', 'peptide')],
        'locres_local': [('side_map', 'side view'), ('top_map', 'top view'), ('top_over', 'pocket'), ('zoom', 'peptide')]}
# Capped variants (PI 2026-12-09): identical rows, but voxels at the map's own Nyquist are grey rather
# than coloured as good resolution. See render.py CAP_SENT and scripts/locres_cap_maps.py.
ROWS['locres_consensus_capped'] = list(ROWS['locres_consensus'])
ROWS['locres_local_capped'] = list(ROWS['locres_local'])
CELL0, X0, TOP, RG = 40.0, 10.0, 7.0, 3.0
CELLS = {'consensus': 36.0, 'locres_consensus': 38.0, 'locres_local': 38.0,
         'locres_consensus_capped': 38.0, 'locres_local_capped': 38.0}   # keep every page within 200 mm
FSC_SET = {'consensus': 'consensus'}  # sets with an FSC row (E): corrected masked FSC from out/fsc_check.json (Section A)
RENDER_MM = 41.0

def field_width(sset, panel):
    t = open(f'{E}/figs/{sset}/chimerax/{panel}.cxc').read()
    return float(re.search(r'ortho field width ([0-9.]+) A', t).group(1))

def build(sset, white):
    rows = ROWS[sset]; lr = sset.startswith('locres')
    global CELL, GAP
    CELL = CELLS.get(sset, CELL0); GAP = (180 - X0 - 2 - 4 * CELL) / 3
    fh = 36 if sset in FSC_SET else 0
    H = TOP + len(rows) * CELL + (len(rows) - 1) * RG + (11 if lr else 2) + fh
    fig = plt.figure(figsize=(180 * MM, H * MM))
    sfx = '_white' if white else ''; ink = '#FFFFFF' if white else INK; arm_col = ARM_WHITE if white else ARM
    for j, k in enumerate(KEYS):
        text_mm(fig, X0 + j * (CELL + GAP) + CELL / 2, 2.5, NAME[AK[k]], H, size=FS['axis'], ha='center', va='center', color=arm_col[AK[k]])
    for i, (p, lab) in enumerate(rows):
        y = TOP + i * (CELL + RG)
        for j, k in enumerate(KEYS):
            image_mm(fig, f'{E}/figs/{sset}/panels/{p}_{k}{sfx}.png', X0 + j * (CELL + GAP), y, CELL, CELL, H)
            if sset == 'locres_consensus' and i == 0: region_box(fig, sset, f'{p}_{k}', X0 + j * (CELL + GAP), y, H, ink)
        text_mm(fig, 0.2, y, 'ABCD'[i], H, size=FS['panel'], fontweight='bold', va='top', color=ink)
        text_mm(fig, 5.5, y + CELL / 2, lab, H, size=FS['axis'], rotation=90, ha='center', va='center', color=ink)
        # 20 A scale bar, bottom right of the last cell (field width of the rendered square -> mm per A at the placed size)
        mm_per_A = CELL / field_width(sset, f'{p}_arm3'); L = (5 if p == 'zoom' else 20) * mm_per_A
        xb, yb = X0 + 3 * (CELL + GAP) + CELL - L - 0.5, y + CELL - 1.0
        a = ax_mm(fig, 0, 0, 180, H, H); a.set_xlim(0, 180); a.set_ylim(H, 0); a.axis('off')
        a.plot([xb, xb + L], [yb, yb], color=ink, lw=LW['emphasis'], solid_capstyle='butt')
        text_mm(fig, xb + L / 2, yb - 0.8, f"{5 if p == 'zoom' else 20} Å", H, ha='center', va='bottom', color=ink)
    if lr:   # colour bar: 2 mm tall, 6 pt ticks, 8 pt title; viridis reversed, best (2.1 A) = yellow
        cax = ax_mm(fig, 70, H - 7.5, 40, 2, H)
        cb = fig.colorbar(cm.ScalarMappable(norm=colors.Normalize(2.1, 3.1), cmap='viridis_r'), cax=cax, orientation='horizontal')
        cb.outline.set_linewidth(LW['axis']); cb.outline.set_edgecolor(ink); cb.set_ticks([2.1, 2.6, 3.1])
        cax.tick_params(width=LW['tick'], length=2, colors=ink, labelsize=FS['tick'])
        text_mm(fig, 68, H - 6.5, 'local resolution (Å)', H, size=FS['axis'], ha='right', va='center', color=ink)
        if sset.endswith('_capped'):   # grey swatch for the Nyquist-floored voxels, right of the bar
            sw = ax_mm(fig, 114, H - 7.5, 4, 2, H); sw.axis('off'); sw.set_xlim(0, 1); sw.set_ylim(0, 1)
            sw.add_patch(plt.Rectangle((0, 0), 1, 1, fc='#9A9A9A', ec=ink, lw=LW['guide']))
            text_mm(fig, 119, H - 6.5, 'at sampling limit (not measurable)', H, size=FS['label'],
                    ha='left', va='center', color=ink)
    if fh: fsc_row(fig, sset, H, TOP + len(rows) * CELL + (len(rows) - 1) * RG + 6, len(rows), ink, arm_col)
    base = f'{E}/figs/{sset}/{sset}{sfx}'
    fig.savefig(base + '.pdf', transparent=True, dpi=1200); fig.savefig(base + '.svg', transparent=True, dpi=1200); _svg_font(base + '.svg')
    fig.savefig(base + '_preview.png', transparent=True, dpi=600); plt.close(fig)
    return H

_RA = None
def region_box(fig, sset, panel, x, y, H, ink, pad_A=5.0):
    """Dashed box on a side-view panel around the region shown in the top views (B/C): 7S8L chains R + A heavy atoms
    (the soft zone of B/C, 5 A margin), projected with the panel's own camera (view matrix + ortho field width from its .cxc).
    Drawn as one separate vector rectangle (gid 'region_box') so it can be deleted in Illustrator."""
    global _RA
    if _RA is None:
        import iotbx.pdb
        # EXPT_2 has no viz/model; the deposited model is shared read-only from EXPT_1's tree
        h = iotbx.pdb.input(file_name='<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif').construct_hierarchy()
        _RA = np.array([a.xyz for c in h.chains() if c.id in ('R', 'A') for a in c.atoms() if a.element.strip() != 'H'])
    t = open(f'{E}/figs/{sset}/chimerax/{panel}.cxc').read()
    m = np.array([float(v) for v in re.search(r'^view matrix camera (\S+)', t, re.M).group(1).split(',')]).reshape(3, 4)
    loc = (_RA - m[:, 3]) @ m[:, :3]                      # camera-local coordinates (columns of m = camera axes)
    fw = field_width(sset, panel); mmA = CELL / fw
    x0, x1 = (loc[:, 0].min() - pad_A) * mmA + CELL / 2, (loc[:, 0].max() + pad_A) * mmA + CELL / 2
    y0, y1 = CELL / 2 - (loc[:, 1].max() + pad_A) * mmA, CELL / 2 - (loc[:, 1].min() - pad_A) * mmA
    x0, y0 = max(x0, 0.2), max(y0, 0.2); x1, y1 = min(x1, CELL - 0.2), min(y1, CELL - 0.2)
    a = ax_mm(fig, 0, 0, 180, H, H); a.set_xlim(0, 180); a.set_ylim(H, 0); a.axis('off')
    r = plt.Rectangle((x + x0, y + y0), x1 - x0, y1 - y0, fill=False, ec=ink, lw=LW['axis'], ls=(0, (3, 2)))
    r.set_gid('region_box'); a.add_patch(r)

def fsc_row(fig, sset, H, y, nrows, ink, arm_col):
    """E: FSC of each map, drawn as CryoSPARC draws its GSFSC plot: masked FSC solid (arm colour), noise-substitution-
    corrected FSC dotted (same colour), from our Section A calculation (out/fsc_check.json; one fixed mask for every map).
    The step in the dotted curve near 3.5 A is where phase randomisation starts (CryoSPARC's own J265 plot has the same).
    The last (Nyquist) shell is dropped (partly filled; its noise estimate jumps). Dotted grey vertical line = Nyquist
    (1.82 A published / arm 1; 2.28 A arm 2 / arm 3, which end there before reaching zero, as in CryoSPARC). Axes from
    the origin (FSC 0-1, as CryoSPARC). Dashed line = 0.143; number = corrected 0.143 resolution."""
    # EXPT_2's fsc_check.json records the RUN name ('arm3_rep3'); strip the replicate suffix so the
    # FSC row keys on the arm label the rest of the figure uses.
    import re as _re
    F = {_re.sub(r'_rep\d+$', '', r['arm']): r
         for r in json.load(open(f'{E}/out/fsc_check.json')) if r['set'] == FSC_SET[sset]}
    for j, k in enumerate(KEYS):
        r = F[AK[k]]; c = arm_col[AK[k]]; cv = r['curves']; f = np.array(cv['freq'])[:-1]
        ax = ax_mm(fig, X0 + j * (CELL + GAP) + 4, y, CELL - 5, 21, H)
        ax.axhline(0.143, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
        ax.axvline(1 / r['nyquist_A'], color='#808080', lw=LW['guide'], ls=(0, (1, 1.5)), zorder=1)
        ax.text(1 / r['nyquist_A'] - 0.008, 0.78, 'Nyquist', rotation=90, fontsize=FS['label'], color='#808080', va='center', ha='right')
        ax.plot(f, np.array(cv['masked'])[:-1], color=c, lw=LW['data'], zorder=3)
        ax.plot(f, np.array(cv['corrected'])[:-1], color=c, lw=LW['axis'], ls=(0, (1, 1.2)), zorder=4)
        ax.text(0.05, 0.60, f"{r['corrected_0143_dip_rule']:.2f} Å", transform=ax.transAxes, ha='left', va='center', fontsize=FS['label'], color=c)
        ax.set_xlim(0, 1 / 1.8); ax.set_ylim(0, 1.02); ax.set_yticks([0, 0.5, 1])
        ax.set_xticks([0.1, 0.2, 1 / 3, 0.5], ['10', '5', '3', '2']); despine(ax, offset_pt=0)
        for sp in ax.spines.values(): sp.set_color(ink)
        ax.tick_params(colors=ink)
        if j == 0:
            ax.set_ylabel('FSC', color=ink)
            ax.plot([0.03, 0.09], [0.36, 0.36], color=ink, lw=LW['data']); ax.text(0.10, 0.36, 'masked', fontsize=FS['label'], va='center', color=ink)
            ax.plot([0.03, 0.09], [0.24, 0.24], color=ink, lw=LW['axis'], ls=(0, (1, 1.2))); ax.text(0.10, 0.24, 'corrected', fontsize=FS['label'], va='center', color=ink)
        else: ax.set_yticklabels([])
    text_mm(fig, 90, y + 21 + 6.5, 'resolution (Å)', H, size=FS['axis'], ha='center', va='center', color=ink)
    text_mm(fig, 0.2, y - 2, 'ABCDE'[nrows], H, size=FS['panel'], fontweight='bold', va='top', color=ink)
EDGE_GREY = '#BFBFBF'

apply_style()
for sset in [a for a in sys.argv[1:] if a in ROWS] or list(ROWS):
    for white in (False, True): H = build(sset, white)
    print(sset, f'180 x {H:.0f} mm')
