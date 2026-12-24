# EXPT_1 vs EXPT_2 Fig. the map-quality table: every delivered map, both experiments, one row each.
#
# figs/compare/expt1_vs_expt2.py compares the two experiments' end points as PLOTS and
# figs/compare/overall_compare.py draws their trajectories. Neither gives the numbers themselves,
# which is what a methods table or a talk backup slide needs. This is that table, as a figure and as
# compare/metrics_compare.csv.
#
# SOURCE. Every column but one comes from compare/scores_compare.tsv, which scripts/compare_build.py
# built by matching the two experiments' own out/scores_long.tsv row for row. Taking the numbers from
# there rather than re-reading each tree means this table cannot disagree with Part 3's text: the
# matching, the arm->job mapping and the arm3_rep3 swap are already applied. The exception is peptide
# Q on a per-map Phenix-REFINED model, which is not in scores_long and is read from each tree's
# out/s2_refined_q.json. The published reference has a refined model only for its consensus map, so
# its local "refined" cell is blank in both experiments -- the same gap in both trees, not a loss here.
#
# THE INTERNAL CONTROL IS A ROW, NOT A CAPTION. The published map is one row per block, not one per
# experiment, because every metric this table prints is identical across the two evaluations. That
# identity is what licenses reading an EXPT_1 row against an EXPT_2 row at all, so the table shows it.
#
# THE DAGGERS ARE THE POINT OF THE FIGURE, NOT DECORATION. A windowed-FSC local-resolution map assigns
# Nyquist (2 x pixel) to every window whose FSC never crosses 0.143, and that value means "not
# measurable at this sampling", NOT "this good". When more than half a region's points are pinned
# there, the median -- which is what the locres columns report -- IS that floor, because the floor is
# the smallest value a window can take. Nine of the 42 locres cells are in that state, eight of them
# EXPT_1's. Printed plain they are the best-looking resolutions in the table, which is the exact
# opposite of what they mean, and a reader comparing EXPT_1 to EXPT_2 down the column would conclude
# EXPT_1's maps were sharper at the peptide when the number is only EXPT_1's coarser pixel.
# So: CAP_FLAG = 0.5 is not a taste threshold, it is the condition under which the printed median is
# provably the floor. Cells between 0.1 and 0.5 are partially floored and biased without the median
# landing on the floor; they are named in the footnote instead of daggered, and every cell's exact
# floored fraction is a column in the CSV so this can be checked rather than taken on trust.
# out/section1b.md and compare/compare.md carry the same warning; this puts it on the number itself.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/compare/metrics_compare.py
import csv, json, textwrap
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
E1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
ARMS = ('arm1', 'arm2', 'arm3')
SETS = ('consensus', 'local')
CAP_FLAG = 0.5          # above this the reported median is the Nyquist floor itself (see header)
CAP_NOTE = 0.1          # above this the median is biased by flooring; named in the footnote

# ---------------------------------------------------------------- read the paired scores
T = {}                  # (metric, arm, set) -> (job1, v1, job2, v2)
for r in csv.DictReader(open(f'{E}/compare/scores_compare.tsv'), delimiter='\t'):
    if r['kind'] == 'single':
        T[(r['metric'], r['arm'], r['set'])] = (r['expt1_map_job'], float(r['expt1_value']),
                                                r['expt2_map_job'], float(r['expt2_value']))
pair = T.get

# particle counts are per ARM, not per map: scores_long files both under set 'consensus'.
NPART = {(a, st): pair((k, a, 'consensus')) for a in ARMS
         for st, k in (('consensus', 's5_funnel_final_consensus'), ('local', 's5_funnel_final_local'))}

RQ = {'E1': json.load(open(f'{E1}/out/s2_refined_q.json')),      # peptide Q on each map's OWN refined model
      'E2': json.load(open(f'{E}/out/s2_refined_q.json'))}

# metric key | csv column | header line 1 | header line 2 | decimals | companion Nyquist-fraction metric
COLS = [('s5_funnel_final_*',           'particles',                 'particles', 'in map',          0, None),
        ('fsc_corrected_0143_dip_rule', 'fsc_corrected_0143_A',      'FSC 0.143', 'corr. (Å)',  2, None),
        ('locres_whole_median',         'locres_whole_median_A',     'locres',    'whole (Å)',  2, 'locres_whole_frac_at_nyquist'),
        ('locres_tm_bundle_median',     'locres_tm_bundle_median_A', 'locres',    'TM (Å)',     2, 'locres_tm_bundle_frac_at_nyquist'),
        ('locres_peptide_median',       'locres_peptide_median_A',   'locres',    'peptide (Å)',2, 'locres_peptide_frac_at_nyquist'),
        ('q_peptide',                   'q_peptide_fixed_model',     'Q peptide', 'fixed',           3, None),
        ('*refined',                    'q_peptide_refined_model',   'Q peptide', 'refined',         3, None),
        ('q_receptor',                  'q_receptor',                'Q',         'receptor',        3, None),
        ('mm_cc_mask',                  'cc_mask',                   'CC',        'mask',            3, None),
        ('emringer_score',              'emringer',                  'EMRinger',  '',                2, None)]
CAPCOL = {c[1]: c[1].replace('_median_A', '_frac_at_nyquist') for c in COLS if c[5]}

# ---------------------------------------------------------------- assemble the rows
rows = []
for st in SETS:
    for arm in ('published',) + ARMS:
        for label, which in ([('published', 'E1')] if arm == 'published'
                             else [('EXPT_1', 'E1'), ('EXPT_2', 'E2')]):
            p = pair(('fsc_corrected_0143_dip_rule', arm, st))
            job = (p[0] if which == 'E1' else p[2]).split(' ')[0]
            d = {'source': label, 'arm': arm, 'map_set': st, 'job': job}
            for mk, ck, _, _, _, capk in COLS:
                if mk == 's5_funnel_final_*':
                    n = NPART.get((arm, st))
                    d[ck] = None if n is None else (n[1] if which == 'E1' else n[3])
                elif mk == '*refined':
                    # 'ref_consensus' is the PUBLISHED CONSENSUS map's refined score and belongs only to
                    # that row. Falling back to it for the published local row would print 0.623 against
                    # the local map, which was never refined -- a number from the wrong map, in the
                    # column the whole comparison turns on.
                    k = ('ref_consensus' if st == 'consensus' else '_none') if arm == 'published' else f'{arm}_{job}'
                    d[ck] = RQ[which][k]['pep_q_mean'] if k in RQ[which] else None
                else:
                    q = pair((mk, arm, st))
                    d[ck] = None if q is None else (q[1] if which == 'E1' else q[3])
                if capk:
                    q = pair((capk, arm, st))
                    d[CAPCOL[ck]] = None if q is None else (q[1] if which == 'E1' else q[3])
            rows.append(d)

# The control, asserted rather than trusted: if a published metric differed between the two
# evaluations the pipelines would have drifted and no row here could be read across experiments.
# Asserted over the columns this table PRINTS, which are all equal to every digit stored.
#
# NOT over all 213 shared metrics, because 9 of those are not equal: mm_cc_chain_A,
# mm_fsc_model_05_masked, pep_q_contact_sidechains, q_pep_LYS8, q_pep_PHE5 (all local, all +/-0.0001)
# and rsr_cc_mask (+0.0001), rsr_cc_peptide (+0.0007), rsr_fsc_free (-0.0003), rsr_fsc_work (-0.0002).
# Every one is computed on or by a Phenix real-space refinement, which is not deterministic between
# runs; none is a map measurement. So the control holds for what it is used for here. Asserting the
# broad "every metric is identical" version would make this figure fail on a true statement.
TABLE_METRICS = [c[0] for c in COLS if not c[0].startswith(('s5_funnel', '*'))] + [c[5] for c in COLS if c[5]]
for (mk, arm, st), (j1, v1, j2, v2) in T.items():
    if arm == 'published' and mk in TABLE_METRICS:
        assert abs(v1 - v2) < 1e-9, f'published {mk} ({st}) differs between experiments: {v1} vs {v2}'
assert abs(RQ['E1']['ref_consensus']['pep_q_mean'] - RQ['E2']['ref_consensus']['pep_q_mean']) < 1e-12

# ---------------------------------------------------------------- CSV
CSVCOLS = (['source', 'arm', 'map_set', 'job'] + [c[1] for c in COLS]
           + [CAPCOL[c[1]] for c in COLS if c[5]])
with open(f'{E}/compare/metrics_compare.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=CSVCOLS); w.writeheader()
    for d in rows:
        w.writerow({k: ('' if d.get(k) is None else d[k]) for k in CSVCOLS})
print('wrote', f'{E}/compare/metrics_compare.csv', len(rows), 'rows')

floored = [(d, ck) for d in rows for ck in CAPCOL if (d.get(CAPCOL[ck]) or 0) > CAP_FLAG]
partial = [(d, ck) for d in rows for ck in CAPCOL
           if CAP_NOTE < (d.get(CAPCOL[ck]) or 0) <= CAP_FLAG]
print(f'{len(floored)} locres cells are AT the Nyquist floor (>{CAP_FLAG:.0%} of points pinned):')
for d, ck in floored:
    print(f"   {d['source']:9s} {d['arm']:9s} {d['map_set']:9s} {ck:26s}"
          f" {d[ck]:.2f} A  {d[CAPCOL[ck]]:.0%} floored")
print(f'{len(partial)} partially floored ({CAP_NOTE:.0%}-{CAP_FLAG:.0%}), named in the footnote:')
for d, ck in partial:
    print(f"   {d['source']:9s} {d['arm']:9s} {d['map_set']:9s} {ck:26s}"
          f" {d[ck]:.2f} A  {d[CAPCOL[ck]]:.0%} floored")

# ---------------------------------------------------------------- figure
# Drawn in page millimetres on one full-page axes (origin top-left) rather than as a matplotlib
# table: the row labels carry colour, some cells carry a dagger and the column groups need their own
# rules, none of which ax.table gives without fighting it.
apply_style()
W = 180.0
X_SWATCH, X_LABEL, X_SRC, X_JOB = 2.0, 6.2, 18.2, 41.0
X0, X1 = 53.0, 178.0
NCOL = len(COLS); CW = (X1 - X0) / NCOL
RIGHT = [X0 + CW * (i + 1) for i in range(NCOL)]
RH, HDR, BLOCKGAP, TITLE, NROW = 4.3, 7.4, 7.0, 11.0, 7
MUTE = PALETTE['grey']

def ph(x): return f'{100 * x:.0f} %'
REGION = {'locres_whole_median_A': 'whole map', 'locres_tm_bundle_median_A': 'TM bundle',
          'locres_peptide_median_A': 'peptide'}
FOOT = [
 'Peptide Q is the primary endpoint. "fixed" scores the deposited 7S8L peptide in each map; "refined" scores each map on its own '
 'Phenix-refined copy of it. The published map has a refined model only for the consensus map, so its "refined" local cell is blank.',
 '† The printed value is the map’s Nyquist sampling limit (2 × pixel), not a resolution. Windowed-FSC local resolution pins every '
 'window whose FSC never crosses 0.143 at Nyquist; where more than half a region is pinned, the median is that floor. '
 'Daggered cells must not be read as the sharpest in their column — they are the least measurable. '
 + 'Partially floored and biased without reaching the floor: '
 + '; '.join(f"{d['source']} {NAME[d['arm']]} {d['map_set']} {REGION[ck]} {ph(d[CAPCOL[ck]])}" for d, ck in partial) + '.',
 'Particles = each arm’s final stack for that map. locres = median local resolution over the modelled atoms of the region; the floored '
 'fraction behind every locres cell is a column in the CSV. CC mask = model–map correlation inside the FSC mask. '
 'n = 1 per arm per experiment; EXPT_2 arm 3 is rep 3.',
 'Source: compare/scores_compare.tsv (built from both experiments’ out/scores_long.tsv) and each tree’s out/s2_refined_q.json; '
 'same numbers in compare/metrics_compare.csv.',
]
FOOT_LINES = [seg for t in FOOT for seg in textwrap.wrap(t, 150)]
# Page height is the layout, not a guess: per block = its title (4.4) + header + rows + gap, then the
# footnote's own wrapped line count. A hardcoded height silently clipped the last footnote line.
H = (TITLE + 2.0 + 2 * (4.4 + HDR + NROW * RH + BLOCKGAP) - BLOCKGAP + 3.5
     + 2.6 * len(FOOT_LINES) + 0.9 * len(FOOT) + 3.0)

fig = plt.figure(figsize=(W / 25.4, H / 25.4))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
def line(x0, x1, y, lw=LW['axis'], c=None):
    ax.plot([x0, x1], [y, y], lw=lw, color=c or INK, solid_capstyle='butt', clip_on=False)
def txt(x, y, s, size=FS['label'], ha='left', c=None, weight='normal'):
    ax.text(x, y, s, fontsize=size, ha=ha, va='baseline', color=c or INK, fontweight=weight)
def fmt(v, dec): return '–' if v is None else (f'{v:,.0f}' if dec == 0 else f'{v:.{dec}f}')

txt(2, TITLE - 4.5, 'Delivered maps, EXPT_1 and EXPT_2', size=FS['panel'], weight='bold')
txt(2, TITLE - 0.6, 'one row per map; the published reference is the internal control and is a single row, '
                    'identical in both evaluations', c=MUTE)
y = TITLE + 2.0
for st in SETS:
    sub = [d for d in rows if d['map_set'] == st]
    txt(2, y + 2.6, {'consensus': 'consensus maps', 'local': 'local-refinement maps'}[st],
        size=FS['axis'], weight='bold')
    y += 4.4
    for i, (_, _, h1, h2, _, _) in enumerate(COLS):
        txt(RIGHT[i], y + 2.4, h1, ha='right', c=MUTE); txt(RIGHT[i], y + 5.0, h2, ha='right', c=MUTE)
    txt(X_JOB, y + 5.0, 'job', c=MUTE)
    line(2, X1, y + 6.4)
    y += HDR
    for j, d in enumerate(sub):
        arm, src = d['arm'], d['source']
        col = (ARM['published'] if arm == 'published'
               else (EXPT1_ARM[arm] if src == 'EXPT_1' else ARM[arm]))
        base = y + j * RH + 3.0
        ax.add_patch(plt.Rectangle((X_SWATCH, base - 2.3), 2.6, 2.6, facecolor=col, edgecolor='none'))
        if arm == 'published':
            txt(X_LABEL, base, 'published'); txt(X_SRC, base, 'EMD-24896 / 7S8L', c=MUTE)
        else:
            txt(X_LABEL, base, NAME[arm]); txt(X_SRC, base, src, c=col)
        txt(X_JOB, base, '–' if arm == 'published' else d['job'], c=MUTE)
        for i, (mk, ck, _, _, dec, capk) in enumerate(COLS):
            s, c = fmt(d[ck], dec), None
            if capk and (d.get(CAPCOL[ck]) or 0) > CAP_FLAG:
                s, c = s + '†', MUTE
            txt(RIGHT[i], base, s, ha='right', c=c)
        if arm == 'published' or (src == 'EXPT_2' and j < len(sub) - 1):
            line(2, X1, base + 1.6, lw=LW['guide'], c=PALETTE['lightgrey'])
    y += NROW * RH + BLOCKGAP

fy = y - BLOCKGAP + 3.5
line(2, X1, fy - 3.0)
ly = fy
for t in FOOT:
    for seg in textwrap.wrap(t, 150):
        txt(2, ly, seg, c=MUTE); ly += 2.6
    ly += 0.9
save_fig(fig, f'{E}/figs/compare/metrics_compare',
         white_map={**WHITE_MAP, **{EXPT1_ARM[k]: EXPT1_ARM_WHITE[k] for k in EXPT1_ARM},
                    MUTE: '#A8A8A8', PALETTE['lightgrey']: '#6E6E6E'})
print('page', round(W, 1), 'x', round(H, 1), 'mm; last baseline', round(ly, 1))
