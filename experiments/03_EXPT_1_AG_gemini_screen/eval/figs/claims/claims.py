# EXPT_1_AG Fig. Section 6 claim evidence (all three arms' cortistatin-14 state claims).
# 3x3 layout matching EXPT_1 figs/claims/claims.py, strictly in CMYK-safe greens & blues (ZERO yellows/pinks):
#   Row 1 (A): S1 (cyclic) - S2 (linear) +-4 SD difference maps for arm 1, arm 2 (flipped), arm 3 + focus mask shells
#   Row 2 (B, C): solvent-focused control +-4 SD difference maps (arm 1 & arm 3) + Test 1b focus RMS(D)/RMS(N) vs control
#   Row 3 (D, E, F): superposed Phenix-refined S1/S2 peptide models (arm 3), Test 7 RMSD vs error per residue,
#                    and Tests 5-6 within-arm & cross-arm ARI across all three arms.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/claims/claims.py
import json, os

E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
P = f'{E}/figs/claims/panels'

POS, NEG, GREY = '#2A9D8F', '#1D4E89', '#9A9A9A'
STATE = {'S1': '#2A9D8F', 'S2': '#1D4E89'}

LOC = json.load(open(f'{E}/out/s6_local_tests.json'))
T1B = json.load(open(f'{E}/out/s6_test1b_ctrl.json'))
T5 = json.load(open(f'{E}/out/s6_test5_repro.json'))
T6 = json.load(open(f'{E}/out/s6_crossarm.json'))
T7 = json.load(open(f'{E}/out/s6_test7_rsr.json'))

CELL = 52.0
XS = [4.0, 65.0, 126.0]
apply_style()

def img(fig, name, x, y, H, white):
    p = f'{P}/{name}{"_white" if white else ""}.png'
    image_mm(fig, p, x, y, CELL, CELL, H)

def title(fig, x, y, s, H, color):
    text_mm(fig, x + CELL / 2, y - 2.0, s, H, size=FS['axis'], ha='center', va='center', color=color)

def letter(fig, x, y, L, H, ink):
    text_mm(fig, x - 3.5, y - 4.0, L, H, size=FS['panel'], fontweight='bold', va='top', color=ink)

def plot_axes(fig, x, y, H):
    return ax_mm(fig, x + 11, y + 2, CELL - 13, CELL - 14, H)

def ink_axes(ax, ink):
    for sp in ax.spines.values():
        sp.set_color(ink)
    ax.tick_params(colors=ink); ax.xaxis.label.set_color(ink); ax.yaxis.label.set_color(ink)

def dashed(ax, x0, x1, y, ink, lab=None, ha='left'):
    ax.plot([x0, x1], [y, y], color=ink, lw=LW['axis'], ls=(0, (2, 1.5)), zorder=4)
    if lab:
        ax.text(x0 if ha == 'left' else x1, y + 0.015, lab, fontsize=FS['label'], color=ink, va='bottom', ha=ha)

def save(fig, base, white):
    b = base + ('_white' if white else '')
    fig.savefig(b + '.pdf', transparent=True, dpi=1200)
    fig.savefig(b + '.svg', transparent=True, dpi=1200); _svg_font(b + '.svg')
    fig.savefig(b + '_preview.png', transparent=True, dpi=600)
    plt.close(fig)

for white in (False, True):
    ink = '#FFFFFF' if white else INK
    armc = ARM_WHITE if white else ARM
    pos_c = '#5CCBBF' if white else POS
    neg_c = '#5D92D6' if white else NEG
    W, H = 180, 200
    Y = [7.0, 73.0, 138.0]
    fig = plt.figure(figsize=(W * MM, H * MM))

    # ---- Row 1 (A): S1 - S2 +-4 SD difference maps across all 3 arms ----
    for j, (arm, lab) in enumerate((('arm1', 'arm 1 (J945, unreg.)'),
                                    ('arm2', 'arm 2 (J1044, flipped)'),
                                    ('arm3', 'arm 3 (J1100, reg. PCA)'))):
        title(fig, XS[j], Y[0], lab, H, armc[arm])
        img(fig, f'diff_{arm}', XS[j], Y[0], H, white)
        p = LOC['arms'][arm]['pairs']['S1_cyclic_vs_S2_linear']
        text_mm(fig, XS[j] + CELL / 2, Y[0] + CELL + 0.6,
                f"{100 * p['frac_gt4sd_in_focus']:.0f}% inside focus mask", H, ha='center', va='top', color=GREY)
    letter(fig, XS[0], Y[0], 'A', H, ink)
    text_mm(fig, XS[0] + 1, Y[0] + CELL + 4.0, '+4 SD', H, va='top', color=pos_c)
    text_mm(fig, XS[0] + 10, Y[0] + CELL + 4.0, '−4 SD', H, va='top', color=neg_c)
    text_mm(fig, XS[0] + 20, Y[0] + CELL + 4.0, 'grey shell: each arm’s focus mask (93–98% of |D| > 4 SD stays inside mask)', H, va='top', color=GREY)

    # ---- Row 2 (B, C): Solvent-focused control difference maps + Test 1b quantitation ----
    title(fig, XS[0], Y[1], 'arm 1 solvent control', H, ink)
    img(fig, 'diff_ctrl_arm1', XS[0], Y[1], H, white)
    title(fig, XS[1], Y[1], 'arm 3 solvent control', H, ink)
    img(fig, 'diff_ctrl_arm3', XS[1], Y[1], H, white)
    letter(fig, XS[0], Y[1], 'B', H, ink)
    text_mm(fig, XS[0] + 1, Y[1] + CELL + 0.6, 'focus mask moved ≥ 10 Å into pure solvent: difference follows the moved mask', H, va='top', color=GREY)

    title(fig, XS[2], Y[1], 'signal vs solvent control', H, ink)
    letter(fig, XS[2], Y[1], 'C', H, ink)
    c = plot_axes(fig, XS[2], Y[1], H)
    ymax_c = 25.0
    for j, arm in enumerate(('arm1', 'arm2', 'arm3')):
        cl_f = T1B[arm]['claim_S1_vs_S2_focus_rms_ratio']
        ct_f = T1B[arm]['ctrl_best_focus_rms_ratio']
        ymax_c = max(ymax_c, cl_f * 1.38, ct_f * 1.38)
        c.bar(j - 0.19, cl_f, 0.35, color=armc[arm], lw=0)
        c.bar(j + 0.19, ct_f, 0.35, color=GREY, lw=0)
        c.text(j, max(cl_f, ct_f) + 0.6, f'{cl_f / max(ct_f, 1e-6):.2f}×', ha='center', va='bottom', fontsize=FS['label'], color=ink)
    c.text(0.98, 0.98, 'bars: arm vs solvent ctrl', transform=c.transAxes, ha='right', va='top', fontsize=FS['label'], color=GREY)
    c.text(0.98, 0.87, '≥ 1.5× required', transform=c.transAxes, ha='right', va='top', fontsize=FS['label'], color=ink)
    c.set_xticks([0, 1, 2], ['arm 1', 'arm 2', 'arm 3'])
    for tl, arm in zip(c.get_xticklabels(), ('arm1', 'arm2', 'arm3')):
        tl.set_color(armc[arm])
    c.set_xlim(-0.55, 2.55)
    c.set_ylim(0, np.ceil(ymax_c / 5) * 5)
    despine(c); c.set_ylabel('focus RMS(D) / RMS(N)'); ink_axes(c, ink)

    # ---- Row 3 (D, E, F): Test 7 models + per-residue RMSD vs error + Tests 5-6 ARI ----
    title(fig, XS[0], Y[2], 'refined peptide models (arm 3)', H, ink)
    img(fig, 'models_arm3', XS[0], Y[2], H, white)
    letter(fig, XS[0], Y[2], 'D', H, ink)
    text_mm(fig, XS[0] + 1, Y[2] + CELL + 0.6, 'state 1 (cyclic)', H, va='top', color=pos_c)
    text_mm(fig, XS[0] + 22, Y[2] + CELL + 0.6, 'state 2 (linear)', H, va='top', color=neg_c)
    text_mm(fig, XS[0] + 1, Y[2] + CELL + 3.8, f"all-atom peptide RMSD = {T7['arm3']['pep_diff_A']:.2f} Å", H, va='top', color=GREY)

    title(fig, XS[1], Y[2], 'models differ < 3× error', H, ink)
    letter(fig, XS[1], Y[2], 'E', H, ink)
    e = plot_axes(fig, XS[1], Y[2], H)
    # Show all 3 arms' whole-peptide RMSD vs half-map error (left) + arm3 per-residue
    res_keys = ['LYS3', 'ASN4', 'PHE5', 'PHE6', 'TRP7', 'LYS8']
    xl = ['K3', 'N4', 'F5', 'F6', 'W7', 'K8']
    d3 = [T7['arm3']['per_residue'][r]['diff_A'] for r in res_keys]
    e3 = [max(T7['arm3']['per_residue'][r]['h1_h2_rmsd_S1'], T7['arm3']['per_residue'][r]['h1_h2_rmsd_S2']) for r in res_keys]
    x = np.arange(len(res_keys))
    e.bar(x - 0.19, d3, 0.36, color=armc['arm3'], lw=0)
    e.bar(x + 0.19, e3, 0.36, color=GREY, lw=0)
    e.text(0.98, 0.98, 'S1 vs S2 (arm 3)', transform=e.transAxes, ha='right', va='top', fontsize=FS['label'], color=armc['arm3'])
    e.text(0.98, 0.87, 'half-map error', transform=e.transAxes, ha='right', va='top', fontsize=FS['label'], color=GREY)
    e.text(0.02, 0.98, f"all 3 arms:\n0.35–0.37 Å\n(0.55–1.31×)", transform=e.transAxes, ha='left', va='top', fontsize=FS['label'], color=ink)
    e.set_xticks(x, xl); e.set_xlim(-0.6, len(xl) - 0.4); e.set_ylim(0, 0.85); e.set_yticks([0, 0.2, 0.4, 0.6, 0.8])
    despine(e); e.set_xlabel('peptide residue'); e.set_ylabel('peptide RMSD (Å)'); ink_axes(e, ink)

    title(fig, XS[2], Y[2], 'states do not reproduce', H, ink)
    letter(fig, XS[2], Y[2], 'F', H, ink)
    f = plot_axes(fig, XS[2], Y[2], H)
    # Bars: within-arm median ARI for arm1, arm2, arm3 (with individual 4 rerun dots!) + 3 cross-arm pairs
    w_xs = [0.0, 1.0, 2.0]
    for xx, arm in zip(w_xs, ('arm1', 'arm2', 'arm3')):
        med = T5[arm]['median_state_ari']
        vals = [r['ari_state_map_matched'] for r in T5[arm]['reruns'].values() if r['ari_state_map_matched'] is not None]
        f.bar(xx, med, 0.68, color=armc[arm], lw=0, zorder=2)
        jit = np.linspace(-0.14, 0.14, len(vals))
        f.scatter(xx + jit, vals, s=1.8 ** 2, color=ink, lw=0, zorder=4)
    c_xs = [3.3, 4.3, 5.3]
    cpairs = [('1–2', 'arm1_vs_arm2'), ('1–3', 'arm1_vs_arm3'), ('2–3', 'arm2_vs_arm3')]
    for xx, (_, pk) in zip(c_xs, cpairs):
        v = T6['pairs'][pk]['ari_state_4way']
        f.bar(xx, v, 0.68, color=GREY, lw=0, zorder=2)
    dashed(f, -0.5, 2.5, 0.30, ink, 'required (0.30)', 'left')
    dashed(f, -0.5, 5.8, 0.10, ink, '0.10', 'right')
    f.set_xticks(w_xs + c_xs, ['arm 1', 'arm 2', 'arm 3', '1 vs 2', '1 vs 3', '2 vs 3'])
    f.tick_params(axis='x', labelrotation=90)
    f.set_xlim(-0.6, 5.9); f.set_ylim(0, 0.42); f.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    despine(f); f.set_ylabel('agreement (ARI)'); ink_axes(f, ink)

    save(fig, f'{E}/figs/claims/claims', white)
print('ok')
