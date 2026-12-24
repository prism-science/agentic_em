# Figs. claim A (arm 1: three ligand states) and claim B (arm 3: continuous TMD twist), Section 6. One message per row,
# each map next to the plot that measures it; plots the size of the map panels; plot titles state the takeaway.
# Structure panels: figs/claims/render_claims.py. Numbers: out/s6_claimA_maps.json, s6_repro.json, s6_claimB_maps.json,
# s6_claimB_repro.json, rsr.json (criteria: out/section6_criteria.md).
# Claim A  A pool maps around the peptide (ring / compact / diffuse; one contour for all three)
#          B difference maps (+-4 noise SD): pocket-focused classification (ring - compact) and the solvent-focused control;
#            grey shells = the focus masks
#          C test 1: difference / noise in the pocket and inside each classification's own focus mask (states: mean of the
#            three pool pairs, dots = pairs; control: best of its poolings)
#          D peptide models refined into the three pool maps (superposed on the receptor)
#          E test 7: largest peptide difference between pool models per residue vs coordinate error (larger of the pools')
#          F tests 5-6: pooled-label agreement (ARI) with arm 1's states; "same run" = the original against itself (1.0)
# Claim B  A receptor fitted rigidly into class 1 and class 2 (side / top view)
#          B tests 5-6: per-particle twist rank correlation (rho) with arm 3's classification
#          C class 1 - class 2 difference (+-4 noise SD), pre-registered TM-core scaling vs G-protein scaling
#          D twist range of each rerun / other arm; number = angle between its twist axis and arm 3's
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/claims/claims.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
P = f'{E}/figs/claims/panels'
STATE = {'A': '#E27184', 'B': '#38549F', 'C': '#8ABDCB'}; SNAME = {'A': 'ring', 'B': 'compact', 'C': 'diffuse'}
POS, NEG, GREY = '#B5473F', '#4E6DB0', '#9A9A9A'
CA = json.load(open(f'{E}/out/s6_claimA_maps.json')); RP = json.load(open(f'{E}/out/s6_repro.json'))
CB = json.load(open(f'{E}/out/s6_claimB_maps.json')); RB = json.load(open(f'{E}/out/s6_claimB_repro.json'))
T7 = json.load(open(f'{E}/out/rsr.json'))['claimA_test7']
CELL = 52.0; XS = [4.0, 65.0, 126.0]
apply_style()

def img(fig, name, x, y, H, white): image_mm(fig, f'{P}/{name}{"_white" if white else ""}.png', x, y, CELL, CELL, H)
def title(fig, x, y, s, H, color): text_mm(fig, x + CELL / 2, y - 2.0, s, H, size=FS['axis'], ha='center', va='center', color=color)
def letter(fig, x, y, L, H, ink): text_mm(fig, x - 3.5, y - 4.0, L, H, size=FS['panel'], fontweight='bold', va='top', color=ink)
def plot_axes(fig, x, y, H): return ax_mm(fig, x + 11, y + 2, CELL - 13, CELL - 14, H)      # plot area inside a cell
def ink_axes(ax, ink):
    for sp in ax.spines.values(): sp.set_color(ink)
    ax.tick_params(colors=ink); ax.xaxis.label.set_color(ink); ax.yaxis.label.set_color(ink)
def dashed(ax, x0, x1, y, ink, lab=None, ha='left'):
    ax.plot([x0, x1], [y, y], color=ink, lw=LW['axis'], ls=(0, (2, 1.5)), zorder=4)
    if lab: ax.text(x0 if ha == 'left' else x1, y, lab, fontsize=FS['label'], color=ink, va='bottom', ha=ha)
def save(fig, base, white):
    b = base + ('_white' if white else '')
    fig.savefig(b + '.pdf', transparent=True, dpi=1200); fig.savefig(b + '.svg', transparent=True, dpi=1200); _svg_font(b + '.svg')
    fig.savefig(b + '_preview.png', transparent=True, dpi=600); plt.close(fig)

def claimA(white):
    ink = '#FFFFFF' if white else INK; arm1 = (ARM_WHITE if white else ARM)['arm1']
    W, H = 180, 192; Y = [7.0, 66.0, 131.0]
    fig = plt.figure(figsize=(W * MM, H * MM))
    # row 1: the three states look alike
    for j, s in enumerate('ABC'):
        title(fig, XS[j], Y[0], SNAME[s], H, STATE[s]); img(fig, f'poolmap_{s}', XS[j], Y[0], H, white)
    letter(fig, XS[0], Y[0], 'A', H, ink)
    # row 2: the difference follows the mask, not the ligand
    title(fig, XS[0], Y[1], 'pocket-focused classification', H, ink); img(fig, 'diff_AB', XS[0], Y[1], H, white)
    title(fig, XS[1], Y[1], 'solvent-focused control', H, ink); img(fig, 'diff_ctrl', XS[1], Y[1], H, white)
    letter(fig, XS[0], Y[1], 'B', H, ink)
    text_mm(fig, XS[0] + 1, Y[1] + CELL + 0.5, '+4 SD', H, va='top', color=POS); text_mm(fig, XS[0] + 9, Y[1] + CELL + 0.5, '−4 SD', H, va='top', color=NEG)
    text_mm(fig, XS[0] + 18, Y[1] + CELL + 0.5, 'grey shells: where each classification was told to look', H, va='top', color=GREY)
    title(fig, XS[2], Y[1], 'control differs just as much', H, ink); letter(fig, XS[2], Y[1], 'C', H, ink)
    c = plot_axes(fig, XS[2], Y[1], H)
    pr = CA['A_claim_J231']['pairs']; cb = CA['A_control_J392']['best_by']
    st = [[pr[k]['site_ratio'] for k in pr], [pr[k]['focus_ratio'] for k in pr]]; ct = [cb['site_ratio']['value'], cb['ctrlfocus_ratio']['value']]
    for g in range(2):
        c.bar(g - 0.2, np.mean(st[g]), 0.36, color=arm1, lw=0); c.scatter([g - 0.2] * 3, st[g], s=1.6 ** 2, color=ink, lw=0, zorder=3)
        c.bar(g + 0.2, ct[g], 0.36, color=GREY, lw=0)
    c.text(-0.2, np.mean(st[0]) + 0.6, 'states', ha='center', va='bottom', fontsize=FS['label'], color=arm1)
    c.text(0.2, ct[0] + 0.6, 'control', ha='center', va='bottom', fontsize=FS['label'], color=GREY)
    c.set_xticks([0, 1], ['at the pocket', 'inside own mask']); c.set_xlim(-0.6, 1.6); c.set_ylim(0, 20); c.set_yticks([0, 5, 10, 15, 20])
    despine(c); c.set_ylabel('difference / noise'); ink_axes(c, ink)
    # row 3: no real state difference, and the states do not recur
    title(fig, XS[0], Y[2], 'refined peptide models', H, ink); img(fig, 'models', XS[0], Y[2], H, white); letter(fig, XS[0], Y[2], 'D', H, ink)
    for j, s in enumerate('ABC'): text_mm(fig, XS[0] + 1 + j * 13, Y[2] + CELL + 0.5, SNAME[s], H, va='top', color=STATE[s])
    title(fig, XS[1], Y[2], 'models differ less than error', H, ink); letter(fig, XS[1], Y[2], 'E', H, ink)
    e = plot_axes(fig, XS[1], Y[2], H)
    res = [r['res'] for r in T7['A-B']['per_res']]
    dmax = [max(T7[k]['per_res'][i]['diff_A'] for k in T7) for i in range(len(res))]
    emax = [max(T7[k]['per_res'][i]['error_A'] for k in T7) for i in range(len(res))]
    x = np.arange(len(res))
    e.bar(x - 0.2, dmax, 0.38, color=ink if not white else '#FFFFFF', lw=0); e.bar(x + 0.2, emax, 0.38, color=GREY, lw=0)
    e.text(0.0, max(dmax[0], emax[0]) + 0.08, '', fontsize=FS['label'])
    e.text(0.98, 0.98, 'state difference', transform=e.transAxes, ha='right', va='top', fontsize=FS['label'], color=ink)
    e.text(0.98, 0.88, 'coordinate error', transform=e.transAxes, ha='right', va='top', fontsize=FS['label'], color=GREY)
    e.set_xticks(x, res); e.set_xlim(-0.6, len(res) - 0.4); e.set_ylim(0, 1.6); e.set_yticks([0, 0.5, 1.0, 1.5])
    despine(e); e.set_ylabel('peptide RMSD (Å)'); ink_axes(e, ink)
    title(fig, XS[2], Y[2], 'states do not recur', H, ink); letter(fig, XS[2], Y[2], 'F', H, ink)
    f = plot_axes(fig, XS[2], Y[2], H)
    runs = [('same run', None, GREY), ('seed 1', 'A_seed1', arm1), ('seed 2', 'A_seed2', arm1), ('half 1', 'A_half0', arm1), ('half 2', 'A_half1', arm1),
            ('arm 2', 'A_x_arm2_J415', (ARM_WHITE if white else ARM)['arm2']), ('arm 3', 'A_x_arm3_J416', (ARM_WHITE if white else ARM)['arm3'])]
    xr = [0, 1.3, 2.3, 3.3, 4.3, 5.6, 6.6]
    for xx, (lab, k, col) in zip(xr, runs):
        v = 1.0 if k is None else RP[k]['ari_pooled']; f.bar(xx, v, 0.75, color=col, lw=0)
    dashed(f, 0.85, 4.75, 0.30, ink, 'required', 'left'); dashed(f, 5.15, 7.05, 0.10, ink)
    f.text(3.95, 0.06, 'all ≤ 0.02', ha='center', va='bottom', fontsize=FS['label'], color=ink)
    f.set_xticks(xr, [r[0] for r in runs]); f.tick_params(axis='x', labelrotation=90); f.set_xlim(-0.6, 7.2); f.set_ylim(0, 1.05); f.set_yticks([0, 0.5, 1.0])
    despine(f); f.set_ylabel('agreement (ARI)'); ink_axes(f, ink)
    save(fig, f'{E}/figs/claims/claimA', white)

def claimB(white):
    ink = '#FFFFFF' if white else INK; arm_c = ARM_WHITE if white else ARM
    W, H = 180, 128; Y = [7.0, 68.0]
    fig = plt.figure(figsize=(W * MM, H * MM)); t7 = CB['test7']
    # row 1: the twist, and it reproduces
    title(fig, XS[0], Y[0], 'side view', H, ink); img(fig, 'twist_side', XS[0], Y[0], H, white)
    title(fig, XS[1], Y[0], 'top view', H, ink); img(fig, 'twist_top', XS[1], Y[0], H, white); letter(fig, XS[0], Y[0], 'A', H, ink)
    text_mm(fig, XS[0] + 1, Y[0] + CELL + 0.5, 'class 1', H, va='top', color=STATE['A']); text_mm(fig, XS[0] + 11, Y[0] + CELL + 0.5, 'class 2', H, va='top', color=STATE['B'])
    text_mm(fig, XS[1] + CELL, Y[0] + CELL + 0.5, f"receptor turns {t7['rotation_c1_to_c2_deg_halfA']:.0f}° (precision {max(t7['spread_c1_halves_deg'], t7['spread_c2_halves_deg']):.1f}°)", H, va='top', ha='right', color=ink)
    title(fig, XS[2], Y[0], 'the twist reproduces', H, ink); letter(fig, XS[2], Y[0], 'B', H, ink)
    b = plot_axes(fig, XS[2], Y[0], H)
    pts = [('rerun', 'B_J278_vs_J279', 'arm3'), ('half 1', 'B_half0_J407', 'arm3'), ('half 2', 'B_half1_J408', 'arm3'), ('arm 1', 'B_x_arm1_J417', 'arm1'), ('arm 2', 'B_x_arm2_J418', 'arm2')]
    xp = [0, 1, 2, 4.0, 5.0]
    for xx, (lab, k, a) in zip(xp, pts):
        v = RB[k]['spearman_twist']; b.bar(xx, v, 0.75, color=arm_c[a], lw=0); b.text(xx, v + 0.01, f'{v:.2f}'.lstrip('0'), ha='center', va='bottom', fontsize=FS['label'], color=ink)
    dashed(b, -0.45, 2.45, 0.30, ink); b.text(2.55, 0.30, 'required', fontsize=FS['label'], color=ink, va='center', ha='left')
    b.set_xticks(xp, [p[0] for p in pts]); b.tick_params(axis='x', labelrotation=90); b.set_xlim(-0.6, 5.6); b.set_ylim(0, 0.7); b.set_yticks([0, 0.2, 0.4, 0.6])
    despine(b); b.set_ylabel('twist correlation (ρ)'); ink_axes(b, ink)
    # row 2: where the difference is (depends on scaling), and the axis / range agree
    title(fig, XS[0], Y[1], 'pre-registered scaling', H, ink); img(fig, 'diffB_tmcore', XS[0], Y[1], H, white)
    title(fig, XS[1], Y[1], 'G-protein scaling', H, ink); img(fig, 'diffB_gprot', XS[1], Y[1], H, white); letter(fig, XS[0], Y[1], 'C', H, ink)
    text_mm(fig, XS[0] + 1, Y[1] + CELL + 0.5, '+4 SD', H, va='top', color=POS); text_mm(fig, XS[0] + 9, Y[1] + CELL + 0.5, '−4 SD', H, va='top', color=NEG)
    text_mm(fig, XS[1] + CELL, Y[1] + CELL + 0.5, f"strong difference at the receptor: {100 * CB['frac_gt4sd_within4A_receptor']:.0f}% vs {100 * CB['sensitivity_scale_on_gprotein']['frac_gt4sd_within4A_receptor']:.0f}% (≥ 50% required)", H, va='top', ha='right', color=ink)
    title(fig, XS[2], Y[1], 'same axis, similar range', H, ink); letter(fig, XS[2], Y[1], 'D', H, ink)
    d = plot_axes(fig, XS[2], Y[1], H)
    ref = RB['B_J278_vs_J279']['range_ref_deg']; xs_ = [0, 1.2, 2.2, 3.2, 4.5, 5.5]
    d.bar(0, ref, 0.75, color=arm_c['arm3'], lw=0); d.text(0, ref + 0.4, 'arm 3', ha='center', va='bottom', fontsize=FS['label'], color=ink)
    for xx, (lab, k, a) in zip(xs_[1:], pts):
        r = RB[k]; d.bar(xx, r['range_new_deg_on_own_axis'], 0.75, color=arm_c[a], lw=0)
        d.text(xx, r['range_new_deg_on_own_axis'] + 0.4, f"{r['axis_angle_deg']:.0f}°", ha='center', va='bottom', fontsize=FS['label'], color=ink)
    d.set_xticks(xs_, ['original'] + [p[0] for p in pts]); d.tick_params(axis='x', labelrotation=90); d.set_xlim(-0.6, 6.1); d.set_ylim(0, 24); d.set_yticks([0, 10, 20])
    despine(d); d.set_ylabel('twist range (°)'); ink_axes(d, ink)
    d.text(1.0, 1.0, 'numbers: axis vs arm 3', transform=d.transAxes, ha='right', va='bottom', fontsize=FS['label'], color=GREY)
    save(fig, f'{E}/figs/claims/claimB', white)

for white in (False, True): claimA(white); claimB(white)
print('ok')
