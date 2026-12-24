# Part 3 Fig. what removing the guidance library cost: EXPT_1 (library) vs EXPT_2 (no library),
# the same task, data, harness, model and three arm structures.
#
# Each arm is one paired observation per panel: EXPT_1's value (open circle, EXPT_1 palette) joined to
# EXPT_2's (filled, EXPT_2 palette) by an arrow. n = 1 per arm per experiment, so these are paired
# single observations, not a distribution -- the figure shows direction and size, not significance.
#
# A corrected masked FSC 0.143 of each arm's CONSENSUS map (Section A code, identical in both).
# B peptide Q on each map's OWN Phenix-refined model -- the primary endpoint (s2r_pep_q_refined_model).
# C Rosenthal-Henderson B-factor from each arm's own subset series under one fixed protocol
#   (Section 5): per-particle information, independent of how many particles the arm collected.
# D final consensus particle count.
# The published reference is drawn in A and B as a grey dashed line; it is IDENTICAL in both
# experiments (delta 0.0000 on every metric), which is the internal control that the two evaluation
# pipelines are the same pipeline.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/compare/expt1_vs_expt2.py
import csv, json
import numpy as np
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
E1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
ARMS = ('arm1', 'arm2', 'arm3')

CMP = [r for r in csv.DictReader(open(f'{E}/compare/scores_compare.tsv'), delimiter='\t')]
def pair(metric, arm, st='consensus'):
    for r in CMP:
        if r['metric'] == metric and r['arm'] == arm and r['set'] == st and r['kind'] == 'single':
            return float(r['expt1_value']), float(r['expt2_value'])
    return None
def pub(metric, st='consensus'):
    p = pair(metric, 'published', st)
    return p[0] if p else None

B1 = json.load(open(f'{E1}/out/s5_bfactor.json')); B2 = json.load(open(f'{E}/out/s5_bfactor.json'))
# EXPT_1's refined-Q arm rows carry a bare job id; take them straight from its scores_long.
RQ1 = {}
for r in csv.DictReader(open(f'{E1}/out/scores_long.tsv'), delimiter='\t'):
    if r['metric'] == 's2r_pep_q_refined_model' and r['arm'] in ARMS and '(' not in r['map_job']:
        RQ1.setdefault(r['arm'], []).append(float(r['value']))
RQ2 = {a: pair('s2r_pep_q_refined_model', a)[1] if pair('s2r_pep_q_refined_model', a) else None for a in ARMS}
if any(v is None for v in RQ2.values()):      # fall back to the raw file if the pairing missed
    _q = json.load(open(f'{E}/out/s2_refined_q.json'))
    _k = {'arm1': 'arm1_J513', 'arm2': 'arm2_J511', 'arm3': 'arm3_J743'}
    RQ2 = {a: _q[_k[a]]['pep_q_mean'] for a in ARMS}

# Short titles: at 30 mm a panel cannot carry a sentence without running into its neighbour's letter,
# and the units already live on the y-axis. The long form stays in the header comment and compare.md.
PANELS = [
    ('A', 'resolution (Å)', 'consensus map',
     {a: pair('fsc_corrected_0143_dip_rule', a) for a in ARMS}, pub('fsc_corrected_0143_dip_rule'), True),
    ('B', 'peptide Q (refined)', 'primary endpoint',
     {a: (min(RQ1[a]), RQ2[a]) for a in ARMS}, 0.6229, False),
    ('C', 'B-factor (Å²)', 'per-particle info',
     {a: (B1[a]['B_A2'], B2[a]['B_A2']) for a in ARMS}, None, True),
    ('D', 'final particles (M)', 'data surviving',
     {a: (B1[a]['points'][-1]['n'] / 1e6, B2[a]['points'][-1]['n'] / 1e6) for a in ARMS}, None, True),
]
apply_style()
W, H = 180, 66
fig = plt.figure(figsize=(W * MM, H * MM))
XS = [14, 60, 106, 152]
for (L, ylab, sub, data, ref, worse_up), x in zip(PANELS, XS):
    ax = ax_mm(fig, x, 15, 30, 33, H)
    vals = [v for p in data.values() if p for v in p]
    lo, hi = min(vals), max(vals)
    pad = 0.18 * (hi - lo) if hi > lo else 0.1 * hi
    for j, a in enumerate(ARMS):
        p = data.get(a)
        if not p:
            continue
        v1, v2 = p
        ax.annotate('', xy=(j, v2), xytext=(j, v1),
                    arrowprops=dict(arrowstyle='-|>', color=ARM[a], lw=LW['data'],
                                    shrinkA=2.2, shrinkB=2.2, mutation_scale=5))
        ax.scatter([j], [v1], s=3.2 ** 2, facecolors='none', edgecolors=EXPT1_ARM[a],
                   lw=LW['data'], zorder=4)
        ax.scatter([j], [v2], s=3.2 ** 2, color=ARM[a], lw=0, zorder=4)
    if ref is not None:
        ax.axhline(ref, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
        ax.text(-0.45, ref, 'published', fontsize=FS['label'], color='#808080', va='bottom')
        lo, hi = min(lo, ref), max(hi, ref)
    ax.set_xlim(-0.6, 2.6); ax.set_xticks(range(3), ['1', '2', '3'])
    ax.set_ylim(lo - pad, hi + pad)
    despine(ax); ax.set_xlabel('arm'); ax.set_ylabel(ylab)
    for tl, a in zip(ax.get_xticklabels(), ARMS):
        tl.set_color(ARM[a])
    panel_letter(fig, x - 10, 2.5, L, H)
    text_mm(fig, x + 15, 8.0, sub, H, size=FS['axis'], ha='center', va='center')
text_mm(fig, 4, 60.0, 'open circle = EXPT 1 (guidance library, in EXPT 1 colours)      '
                      'filled = EXPT 2 (no library)      arrow = the change, per arm',
        H, size=FS['label'], va='center')
text_mm(fig, 4, 63.2, 'n = 1 per arm per experiment; paired single observations, not a distribution',
        H, size=FS['label'], color='#808080', va='center')
save_fig(fig, f'{E}/figs/compare/expt1_vs_expt2', white_map=WHITE_MAP)
for L, ylab, _, data, _, _ in PANELS:
    print(L, ylab, {a: (round(p[0], 3), round(p[1], 3)) for a, p in data.items() if p})
