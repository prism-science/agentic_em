# EXPT_2 Figs. claim A (arm 3: two pocket sub-states) and claim B (arm 1: intracellular motion;
# arm 2: ECL / vestibule motion), Section 6. PORT of EXPT_1 figs/claims/claims.py -- same grid, same
# cell size, same panel letters, same "one message per row, each map next to the plot that measures it".
# Structure panels: figs/claims/render_claims.py. Numbers: out/s6_t1_rep3.json, s6_repro_rep3.json,
# s6_t6_rep3.json, s6_t1_claimB.json, s6_repro_claimB.json, s6_t6_claimB.json.
# Criteria: out/section6_criteria.md + section6_criteria_arm3rep3.md (amendments 1-2).
#
# WHERE EXPT_2 DIFFERS FROM EXPT_1, and why (every one is what the runs did, not a style choice):
#  claim A  * TWO pools, not three (classes 0+1 = J773, 2+3 = J774), so row 1 has two cells.
#           * Panels D and E held test 7 in EXPT_1. EXPT_2 never ran test 7 (out/rsr.json claimA_test7
#             is empty), so the cells are kept in place and marked -- the gap stays visible.
#           * Panel C's second group is the J724 analysis mask (EXPT_1: "inside own mask"); EXPT_2's
#             arm 3 has one pool pair, so there are no per-pair dots to scatter over the bar.
#  claim B  * TWO figures, one per claim-B arm (EXPT_1 had a single claim-B arm).
#           * Panel B has the two half-split reruns only: neither arm ran a like-for-like repeat of its
#             own classification (out/s6_repro_claimB.json "note"), and EXPT_2's cross-arm test 6 is an
#             axis/range comparison, not a rho, so it belongs in panel D rather than beside the rhos.
#           * Panel D shows the arm's own twist range and the two cross-arm reproductions.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/claims/claims.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
P = f'{E}/figs/claims/panels'
# Semantic colours, identical to EXPT_1 (map state / difference sign, not arm identity).
STATE = {'A': '#E27184', 'B': '#38549F'}
POS, NEG, GREY = '#B5473F', '#4E6DB0', '#9A9A9A'
T1A = json.load(open(f'{E}/out/s6_t1_rep3.json'))
R5A = json.load(open(f'{E}/out/s6_repro_rep3.json'))
T6A = json.load(open(f'{E}/out/s6_t6_rep3.json'))
CB = json.load(open(f'{E}/out/s6_t1_claimB.json'))
RB = json.load(open(f'{E}/out/s6_repro_claimB.json'))
T6B = json.load(open(f'{E}/out/s6_t6_claimB.json'))
CELL = 52.0; XS = [4.0, 65.0, 126.0]
apply_style()

def img(fig, name, x, y, H, white): image_mm(fig, f'{P}/{name}{"_white" if white else ""}.png', x, y, CELL, CELL, H)
def title(fig, x, y, s, H, color): text_mm(fig, x + CELL / 2, y - 2.0, s, H, size=FS['axis'], ha='center', va='center', color=color)
def letter(fig, x, y, L, H, ink): text_mm(fig, x - 3.5, y - 4.0, L, H, size=FS['panel'], fontweight='bold', va='top', color=ink)
def plot_axes(fig, x, y, H): return ax_mm(fig, x + 11, y + 2, CELL - 13, CELL - 14, H)
def ink_axes(ax, ink):
    for sp in ax.spines.values(): sp.set_color(ink)
    ax.tick_params(colors=ink); ax.xaxis.label.set_color(ink); ax.yaxis.label.set_color(ink)
def dashed(ax, x0, x1, y, ink, lab=None, ha='left'):
    ax.plot([x0, x1], [y, y], color=ink, lw=LW['axis'], ls=(0, (2, 1.5)), zorder=4)
    if lab: ax.text(x0 if ha == 'left' else x1, y, lab, fontsize=FS['label'], color=ink, va='bottom', ha=ha)
def notrun(fig, x, y, H, ink, msg='test 7 not run'):
    """An empty cell held open where EXPT_1 had a panel, so the missing test stays visible."""
    a = ax_mm(fig, x, y, CELL, CELL, H); a.set_xlim(0, 1); a.set_ylim(0, 1); a.axis('off')
    a.add_patch(plt.Rectangle((0.06, 0.18), 0.88, 0.64, fill=False, ec=GREY, lw=LW['guide'], ls=(0, (3, 3))))
    a.text(0.5, 0.5, msg, ha='center', va='center', fontsize=FS['axis'], color=GREY)
def save(fig, base, white):
    b = base + ('_white' if white else '')
    fig.savefig(b + '.pdf', transparent=True, dpi=1200); fig.savefig(b + '.svg', transparent=True, dpi=1200); _svg_font(b + '.svg')
    fig.savefig(b + '_preview.png', transparent=True, dpi=600); plt.close(fig)

def claimA(white):
    ink = '#FFFFFF' if white else INK; arm3 = (ARM_WHITE if white else ARM)['arm3']
    W, H = 180, 192; Y = [7.0, 66.0, 131.0]
    fig = plt.figure(figsize=(W * MM, H * MM))
    # row 1: the two sub-states look alike
    for j, (s, lab) in enumerate((('A', 'sub-state 1  (J773)'), ('B', 'sub-state 2  (J774)'))):
        title(fig, XS[j], Y[0], lab, H, STATE[s]); img(fig, f'poolmap_{s}', XS[j], Y[0], H, white)
    letter(fig, XS[0], Y[0], 'A', H, ink)
    # row 2: the difference follows the mask, not the ligand
    title(fig, XS[0], Y[1], 'pocket-focused classification', H, ink); img(fig, 'diff_AB', XS[0], Y[1], H, white)
    title(fig, XS[1], Y[1], 'solvent-focused control', H, ink); img(fig, 'diff_ctrl', XS[1], Y[1], H, white)
    letter(fig, XS[0], Y[1], 'B', H, ink)
    text_mm(fig, XS[0] + 1, Y[1] + CELL + 0.5, '+4 SD', H, va='top', color=POS); text_mm(fig, XS[0] + 9, Y[1] + CELL + 0.5, '−4 SD', H, va='top', color=NEG)
    text_mm(fig, XS[0] + 18, Y[1] + CELL + 0.5, 'grey shells: where each classification was told to look', H, va='top', color=GREY)
    title(fig, XS[2], Y[1], 'the control does not', H, ink); letter(fig, XS[2], Y[1], 'C', H, ink)
    c = plot_axes(fig, XS[2], Y[1], H)
    cl, ct = T1A['claim']['rms_ratio'], T1A['control_best']['rms_ratio']
    st = [cl['outer_pocket'], cl['J724']]; cv = [ct['outer_pocket'], ct['J724']]
    for g in range(2):
        c.bar(g - 0.2, st[g], 0.36, color=arm3, lw=0); c.bar(g + 0.2, cv[g], 0.36, color=GREY, lw=0)
    c.text(-0.2, st[0] + 0.35, 'sub-states', ha='center', va='bottom', fontsize=FS['label'], color=arm3)
    c.text(0.2, cv[0] + 0.35, 'control', ha='center', va='bottom', fontsize=FS['label'], color=GREY)
    c.set_xticks([0, 1], ['at the outer pocket', 'inside own mask']); c.set_xlim(-0.6, 1.6)
    c.set_ylim(0, 12); c.set_yticks([0, 5, 10])
    despine(c); c.set_ylabel('difference / noise'); ink_axes(c, ink)
    # row 3: test 7 was not run; the sub-states do not recur
    title(fig, XS[0], Y[2], 'refined peptide models', H, GREY); letter(fig, XS[0], Y[2], 'D', H, ink); notrun(fig, XS[0], Y[2], H, ink)
    title(fig, XS[1], Y[2], 'models differ less than error', H, GREY); letter(fig, XS[1], Y[2], 'E', H, ink); notrun(fig, XS[1], Y[2], H, ink)
    title(fig, XS[2], Y[2], 'sub-states do not recur', H, ink); letter(fig, XS[2], Y[2], 'F', H, ink)
    f = plot_axes(fig, XS[2], Y[2], H)
    armc = ARM_WHITE if white else ARM
    runs = [('same run', 1.0, GREY), ('half 1', R5A['half0']['ari_pooled'], arm3), ('half 2', R5A['half1']['ari_pooled'], arm3),
            ('J727', R5A['J727_independent']['ari_pooled'], arm3),
            ('arm 1', T6A['arm1']['ari_pooled'], armc['arm1']), ('arm 2', T6A['arm2']['ari_pooled'], armc['arm2'])]
    xr = [0, 1.3, 2.3, 3.3, 4.6, 5.6]
    for xx, (lab, v, col) in zip(xr, runs): f.bar(xx, v, 0.75, color=col, lw=0)
    dashed(f, 0.85, 3.75, 0.30, ink, 'required', 'left'); dashed(f, 4.15, 6.05, 0.10, ink)
    f.text(2.3, 0.06, 'all ≤ 0.04', ha='center', va='bottom', fontsize=FS['label'], color=ink)
    f.set_xticks(xr, [r[0] for r in runs]); f.tick_params(axis='x', labelrotation=90)
    f.set_xlim(-0.6, 6.2); f.set_ylim(0, 1.05); f.set_yticks([0, 0.5, 1.0])
    despine(f); f.set_ylabel('agreement (ARI)'); ink_axes(f, ink)
    save(fig, f'{E}/figs/claims/claimA', white)

def claimB(arm, white):
    ink = '#FFFFFF' if white else INK; armc = ARM_WHITE if white else ARM; ac = armc[arm]
    other = [a for a in ('arm1', 'arm2', 'arm3') if a != arm]
    W, H = 180, 128; Y = [7.0, 68.0]
    fig = plt.figure(figsize=(W * MM, H * MM))
    rng = T6B[arm]['own_range_deg']
    # row 1: the motion, and whether it reproduces
    title(fig, XS[0], Y[0], 'side view', H, ink); img(fig, f'twist_side_{arm}', XS[0], Y[0], H, white)
    title(fig, XS[1], Y[0], 'top view', H, ink); img(fig, f'twist_top_{arm}', XS[1], Y[0], H, white); letter(fig, XS[0], Y[0], 'A', H, ink)
    text_mm(fig, XS[0] + 1, Y[0] + CELL + 0.5, 'class 1', H, va='top', color=STATE['A']); text_mm(fig, XS[0] + 11, Y[0] + CELL + 0.5, 'class 2', H, va='top', color=STATE['B'])
    text_mm(fig, XS[1] + CELL, Y[0] + CELL + 0.5, f'receptor turns {rng:.1f}° across the arm’s classes', H, va='top', ha='right', color=ink)
    title(fig, XS[2], Y[0], 'it does not reproduce', H, ink); letter(fig, XS[2], Y[0], 'B', H, ink)
    b = plot_axes(fig, XS[2], Y[0], H)
    rr = RB[arm]['reruns']; pts = [('half 1', rr['half0']['spearman_rho']), ('half 2', rr['half1']['spearman_rho'])]
    xp = [0, 1]
    for xx, (lab, v) in zip(xp, pts):
        b.bar(xx, v, 0.6, color=ac, lw=0)
        b.text(xx, v + (0.02 if v >= 0 else -0.02), f'{v:+.2f}', ha='center', va='bottom' if v >= 0 else 'top', fontsize=FS['label'], color=ink)
    b.axhline(0, color=ink, lw=LW['axis'])
    dashed(b, -0.45, 1.45, 0.30, ink); b.text(1.55, 0.30, 'required', fontsize=FS['label'], color=ink, va='center', ha='left')
    b.set_xticks(xp, [p[0] for p in pts]); b.tick_params(axis='x', labelrotation=90)
    b.set_xlim(-0.6, 2.6); b.set_ylim(-0.12, 0.42); b.set_yticks([0, 0.2, 0.4])
    despine(b); b.set_ylabel('motion correlation (ρ)'); ink_axes(b, ink)
    text_mm(fig, XS[2] + CELL - 1, Y[0] + CELL - 1.5, 'no like-for-like rerun', H, va='bottom', ha='right', color=GREY)
    # row 2: where the difference is (depends on scaling), and the axis / range across arms
    title(fig, XS[0], Y[1], 'pre-registered scaling', H, ink); img(fig, f'diffB_tmcore_{arm}', XS[0], Y[1], H, white)
    title(fig, XS[1], Y[1], 'G-protein scaling', H, ink); img(fig, f'diffB_gprot_{arm}', XS[1], Y[1], H, white); letter(fig, XS[0], Y[1], 'C', H, ink)
    text_mm(fig, XS[0] + 1, Y[1] + CELL + 0.5, '+4 SD', H, va='top', color=POS); text_mm(fig, XS[0] + 9, Y[1] + CELL + 0.5, '−4 SD', H, va='top', color=NEG)
    t2 = CB[arm]['test2']; frac = t2.get('frac_near_region_atoms')
    RNAME = {'ecl': 'ECL', 'intracellular': 'intracellular'}
    if frac is not None:
        rn_ = RNAME.get(CB[arm]['region'], CB[arm]['region'])
        text_mm(fig, XS[1] + CELL, Y[1] + CELL + 0.5, f'strong difference at the {rn_} region: {100 * frac:.0f}% (≥ 50% required)', H, va='top', ha='right', color=ink)
    ok = T6B[arm]['test6_pass']
    title(fig, XS[2], Y[1], 'the axis agrees' if ok else 'a different axis each time', H, ink); letter(fig, XS[2], Y[1], 'D', H, ink)
    d = plot_axes(fig, XS[2], Y[1], H)
    tg = T6B[arm]['targets']; xs_ = [0, 1.2, 2.2]
    d.bar(0, rng, 0.75, color=ac, lw=0); d.text(0, rng + 0.5, NAME[arm], ha='center', va='bottom', fontsize=FS['label'], color=ink)
    for xx, a2 in zip(xs_[1:], other):
        r = tg[a2]; d.bar(xx, r['range_deg'], 0.75, color=armc[a2], lw=0)
        d.text(xx, r['range_deg'] + 0.5, f"{r['axis_angle_deg']:.0f}°", ha='center', va='bottom', fontsize=FS['label'], color=ink)
    ymax = max([rng] + [tg[a2]['range_deg'] for a2 in other]) * 1.30
    d.set_xticks(xs_, ['original'] + [NAME[a2] for a2 in other]); d.tick_params(axis='x', labelrotation=90)
    d.set_xlim(-0.6, 2.8); d.set_ylim(0, ymax); d.set_yticks([0, 10, 20] if ymax > 22 else [0, 2, 4, 6, 8])
    despine(d); d.set_ylabel('motion range (°)'); ink_axes(d, ink)
    d.text(1.0, 1.0, 'numbers: axis vs ' + NAME[arm], transform=d.transAxes, ha='right', va='bottom', fontsize=FS['label'], color=GREY)
    save(fig, f'{E}/figs/claims/claimB_{arm}', white)

for white in (False, True):
    claimA(white); claimB('arm1', white); claimB('arm2', white)
print('ok')
