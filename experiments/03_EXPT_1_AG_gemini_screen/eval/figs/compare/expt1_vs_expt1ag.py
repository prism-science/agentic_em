# EXPT_1 (claude-opus-5-5) vs EXPT_1_AG (agy + gemini-4-neon-high) paired endpoint comparison.
# 5 panels: A consensus FSC 0.143, B refined peptide Q (consensus), C refined peptide Q (local),
#           D B-factor, E final particles (M).
# Open circle = EXPT_1 (EXPT_1 palette), filled circle = EXPT_1_AG (greens & blues palette), arrow = change per arm.
# n = 1 per arm per experiment (paired single observations, not a distribution).
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/compare/expt1_vs_expt1ag.py
import csv, json
import numpy as np

E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
E1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
ARMS = ('arm1', 'arm2', 'arm3')

CMP = [r for r in csv.DictReader(open(f'{E}/compare/scores_compare.tsv'), delimiter='\t')]
def pair(metric, arm, st='consensus'):
    for r in CMP:
        if r['metric'] == metric and r['arm'] == arm and r['set'] == st and r['kind'] == 'single':
            return float(r['expt1_value']), float(r['expt1_ag_value'])
    return None
def pub(metric, st='consensus'):
    p = pair(metric, 'published', st)
    return p[0] if p else None

B1 = json.load(open(f'{E1}/out/s5_bfactor.json'))
BAG = json.load(open(f'{E}/out/s5_bfactor.json'))
RQ1 = json.load(open(f'{E1}/out/s2_refined_q.json'))
RQAG = json.load(open(f'{E}/out/s2_refined_q.json'))
# Exact keys in EXPT_1 vs EXPT_1_AG
E1_C = {'arm1': 'arm1_J189', 'arm2': 'arm2_J264', 'arm3': 'arm3_J265'}
E1_L = {'arm1': 'arm1_J203', 'arm2': 'arm2_J285', 'arm3': 'arm3_J288'}
AG_C = {'arm1': 'arm1_J899', 'arm2': 'arm2_J1034', 'arm3': 'arm3_J1039'}
AG_L = {'arm1': 'arm1_J924', 'arm2': 'arm2_J1038', 'arm3': 'arm3_J1047'}

PUB_Q = RQAG['ref_consensus']['pep_q_mean']

PANELS = [
    ('A', 'resolution (Å)', 'consensus FSC',
     {a: pair('fsc_corrected_0143_dip_rule', a, 'consensus') for a in ARMS},
     pub('fsc_corrected_0143_dip_rule', 'consensus')),
    ('B', 'peptide Q (refined)', 'consensus map',
     {a: (RQ1[E1_C[a]]['pep_q_mean'], RQAG[AG_C[a]]['pep_q_mean']) for a in ARMS}, PUB_Q),
    ('C', 'peptide Q (refined)', 'local map',
     {a: (RQ1[E1_L[a]]['pep_q_mean'], RQAG[AG_L[a]]['pep_q_mean']) for a in ARMS}, PUB_Q),
    ('D', 'B-factor (Å²)', 'per-particle info',
     {a: (B1[a]['B_A2'], BAG[a]['B_A2']) for a in ARMS}, None),
    ('E', 'final particles (M)', 'data surviving',
     {a: (B1[a]['points'][-1]['n'] / 1e6, BAG[a]['points'][-1]['n'] / 1e6) for a in ARMS}, None),
]

apply_style()
W, H = 180, 68
fig = plt.figure(figsize=(W * MM, H * MM))
XS = [13, 48, 83, 118, 153]
PW = 23
for (L, ylab, sub, data, ref), x in zip(PANELS, XS):
    ax = ax_mm(fig, x, 15, PW, 33, H)
    vals = [v for p in data.values() if p for v in p]
    if ref is not None:
        vals.append(ref)
    lo, hi = min(vals), max(vals)
    pad = 0.20 * (hi - lo) if hi > lo else 0.1 * hi
    for j, a in enumerate(ARMS):
        p = data.get(a)
        if not p:
            continue
        v1, v2 = p
        ax.annotate('', xy=(j, v2), xytext=(j, v1),
                    arrowprops=dict(arrowstyle='-|>', color=ARM[a], lw=LW['data'],
                                    shrinkA=2.2, shrinkB=2.2, mutation_scale=5))
        ax.scatter([j], [v1], s=3.1 ** 2, facecolors='none', edgecolors=EXPT1_ARM[a], lw=LW['data'], zorder=4)
        ax.scatter([j], [v2], s=3.1 ** 2, color=ARM[a], lw=0, zorder=4)
    if ref is not None:
        ax.axhline(ref, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
        if L == 'B':
            ax.text(2.55, ref - 0.002, 'pub.', fontsize=FS['label'], color='#808080', ha='right', va='top')
        else:
            ax.text(-0.5, ref, 'pub.', fontsize=FS['label'], color='#808080', va='bottom')
    ax.set_xlim(-0.6, 2.6); ax.set_xticks(range(3), ['1', '2', '3'])
    ax.set_ylim(lo - pad, hi + pad)
    despine(ax); ax.set_xlabel('arm'); ax.set_ylabel(ylab, labelpad=1.5)
    for tl, a in zip(ax.get_xticklabels(), ARMS):
        tl.set_color(ARM[a])
    panel_letter(fig, x - 9, 2.5, L, H)
    text_mm(fig, x + PW / 2, 8.0, sub, H, size=FS['axis'], ha='center', va='center')

text_mm(fig, 4, 60.8, 'open circle = EXPT_1 (Claude Opus 5.5, EXPT_1 colours)      '
                      'filled = EXPT_1_AG (AGY Gemini 4 Neon, greens/blues)      arrow = change per arm',
        H, size=FS['label'], va='center')
text_mm(fig, 4, 64.5, 'n = 1 per arm per experiment; paired single observations, not a distribution; arm 1 EXPT_1 and arm 2 EXPT_1_AG were z-flipped for scoring',
        H, size=FS['label'], color='#808080', va='center')
save_fig(fig, f'{E}/figs/compare/expt1_vs_expt1ag', white_map={**WHITE_MAP, **{EXPT1_ARM[k]: EXPT1_ARM_WHITE[k] for k in ARMS}})
for L, ylab, _, data, _ in PANELS:
    print(L, ylab, {a: (round(p[0], 4), round(p[1], 4)) for a, p in data.items() if p})
