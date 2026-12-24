# EXPT_1_AG Fig. peptide fit to each map (primary endpoint; port of EXPT_2 figs/peptide/peptide_q.py).
# Two versions from this script:
#   main (default): each map's OWN refined model (Phenix RSR, out/rsr.json; Q from out/s2_refined_q.json;
#                   per-residue CC from work/rsr/<key>/cc_per_residue.log)
#   'fixed' (argument): deposited 7S8L rigid-fitted into every map (out/s2_fit_q.json) -> supplementary check.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/peptide/peptide_q.py [fixed]
import json, re, sys
from scipy.stats import gaussian_kde
E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
FIXED = 'fixed' in sys.argv[1:]
SETS = {
    'consensus': [('published', 'ref_consensus'), ('arm1', 'arm1_J899'), ('arm2', 'arm2_J1034'), ('arm3', 'arm3_J1039')],
    'local': [('published', 'ref_local'), ('arm1', 'arm1_J924'), ('arm2', 'arm2_J1038'), ('arm3', 'arm3_J1047')],
}
if FIXED:
    Q = json.load(open(f'{E}/out/s2_fit_q.json'))
else:
    Q = json.load(open(f'{E}/out/s2_refined_q.json')); Q['ref_local'] = Q['ref_consensus']
RES = ['LYS3', 'ASN4', 'PHE5', 'PHE6', 'TRP7', 'LYS8']
XL = [{'LYS': 'K', 'ASN': 'N', 'PHE': 'F', 'TRP': 'W'}[r[:3]] + r[3:] for r in RES]
FSC = {(r['set'], re.sub(r'_rep\d+$', '', r['arm'])): r['corrected_0143_dip_rule']
       for r in json.load(open(f'{E}/out/fsc_check.json'))}
qexp = lambda d: 1.119 - 0.178 * d

def cc_res(key):
    k = 'ref_consensus' if key == 'ref_local' else key; out = {}
    for l in open(f'{E}/work/rsr/{k}/cc_per_residue.log'):
        s = l.split()
        if len(s) >= 4 and s[0] == 'A': out[f'{s[1]}{s[2]}'] = float(s[3])
    return out

def direct_labels(ax, ends, step):
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)): ends[i][0] = max(ends[i][0], ends[i - 1][0] + step)
    for yv, lab, c in ends: ax.text(len(RES) - 0.55, yv, lab, color=c, va='center', fontsize=FS['label'], clip_on=False)

def profile(ax, sset, metric):
    x = np.arange(len(RES)); ends = []
    if metric == 'Q':
        ds = [FSC[(sset, arm)] for arm, _ in SETS[sset]]
        ax.axhspan(qexp(max(ds)), qexp(min(ds)), color='#E3E3E3', lw=0, zorder=0)
        ax.text(1.0, -0.36, 'grey band: Q expected at map resolution', transform=ax.transAxes, fontsize=FS['label'], color='#808080', ha='right', va='top')
    for arm, key in SETS[sset]:
        if metric == 'Q': y = [Q[key]['pep_profile'][r]['all'] for r in RES]
        else: c_ = cc_res(key); y = [c_[r] for r in RES]
        ax.plot(x, y, color=ARM[arm], lw=LW['data'], zorder=2 if arm == 'published' else 3)
        ax.scatter(x, y, s=2.5 ** 2, color=ARM[arm], lw=0, zorder=4)
        ends.append([y[-1], NAME[arm], ARM[arm]])
    direct_labels(ax, ends, 0.045 if metric == 'Q' else 0.05)
    ax.set_xticks(x, XL); ax.set_xlim(-0.3, len(RES) - 0.7)
    if metric == 'Q': ax.set_ylim(0.35, 0.92); ax.set_yticks([0.4, 0.6, 0.8])
    else: ax.set_ylim(0.3, 0.92); ax.set_yticks([0.4, 0.6, 0.8])
    despine(ax); ax.set_xlabel('peptide residue'); ax.set_ylabel('Q-score' if metric == 'Q' else 'CC')
    ax.text(0, 1.03, f'{sset} maps', transform=ax.transAxes, fontsize=FS['axis'], va='bottom')

def dots(ax):
    xt, xl = [], []
    for g, sset in enumerate(('consensus', 'local')):
        for i, (arm, key) in enumerate(SETS[sset]):
            q = np.array([a[2] for a in Q[key]['q_atoms_peptide']]); xc = g * 5 + i
            kde = gaussian_kde(q, bw_method=0.35); yy = np.linspace(max(0, q.min() - 0.1), q.max() + 0.1, 240)
            dd = kde(yy); dd = 0.4 * dd / dd.max()
            ax.fill_betweenx(yy, xc - dd, xc + dd, color=ARM[arm], lw=0, alpha=0.85)
            q1, med, q3 = np.percentile(q, [25, 50, 75])
            ax.plot([xc, xc], [q1, q3], color=INK, lw=LW['emphasis'], solid_capstyle='butt')
            ax.scatter([xc], [med], s=2.2 ** 2, color='#FFFFFF', edgecolors=INK, lw=LW['guide'], zorder=5)
            xt.append(xc); xl.append(NAME[arm])
        ax.text(g * 5 + 1.5, 1.14, sset, ha='center', va='bottom', fontsize=FS['axis'], clip_on=False)
    ax.set_xticks(xt, xl); ax.set_ylim(0, 1.1); ax.set_yticks([0, 0.5, 1.0]); ax.set_xlim(-0.6, 8.6)
    despine(ax); ax.set_ylabel('Q-score per atom'); ax.tick_params(axis='x', labelrotation=90)
    for tl, (arm, _) in zip(ax.get_xticklabels(), SETS['consensus'] + SETS['local']): tl.set_color(ARM[arm])

apply_style()
if FIXED:
    W, H = 180, 58
    fig = plt.figure(figsize=(W * MM, H * MM))
    a = ax_mm(fig, 13, 8, 36, 34, H); b = ax_mm(fig, 74, 8, 36, 34, H); d = ax_mm(fig, 135, 8, 43, 34, H)
    profile(a, 'consensus', 'Q'); profile(b, 'local', 'Q'); dots(d)
    for x, L in ((0, 'A'), (61, 'B'), (124, 'C')): panel_letter(fig, x, 0.5, L, H)
    save_fig(fig, f'{E}/figs/peptide/peptide_q_fixedmodel', white_map=WHITE_MAP)
else:
    W, H = 180, 112
    fig = plt.figure(figsize=(W * MM, H * MM))
    a = ax_mm(fig, 13, 8, 65, 34, H); b = ax_mm(fig, 104, 8, 62, 34, H)
    c1 = ax_mm(fig, 13, 64, 25, 34, H); c2 = ax_mm(fig, 53, 64, 25, 34, H); d = ax_mm(fig, 104, 64, 62, 34, H)
    profile(a, 'consensus', 'Q'); profile(b, 'local', 'Q'); profile(c1, 'consensus', 'CC'); profile(c2, 'local', 'CC'); dots(d)
    c2.set_ylabel(''); c2.set_yticklabels([])
    for x, y, L in ((0, 0.5, 'A'), (91, 0.5, 'B'), (0, 56.5, 'C'), (91, 56.5, 'D')): panel_letter(fig, x, y, L, H)
    save_fig(fig, f'{E}/figs/peptide/peptide_q', white_map=WHITE_MAP)
print('ok', 'fixed' if FIXED else 'refined')
