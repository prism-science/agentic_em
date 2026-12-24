# EXPT_1 vs EXPT_2 Fig. the overall-performance curves of all SIX runs on one set of axes (PI 2026-12-09).
# figs/overall/overall.py draws EXPT_2's three arms; figs/compare/expt1_vs_expt2.py compares the two
# experiments' END POINTS. Neither shows the two experiments' TRAJECTORIES together, which is what this does.
#
# A/B/C  best-so-far peptide Q-score (each map scored on its own Phenix-refined model,
#        out/s8_pepq_milestones_refined.json) against active hours / CryoSPARC GPU-hours / model cost.
#        Six step curves: EXPT_1 dashed in EXPT_1's palette, EXPT_2 solid in EXPT_2's.
#        Marker = the first map at or above published quality (open = EXPT_1, filled = EXPT_2); an arm with
#        no marker never reached it. Each curve is extended flat to its run's end point.
# The dashed grey line is the published map's peptide Q under the same treatment. It is the SAME number in
# both experiments (0.62285627776036, byte-identical in the two files) -- the internal control for this
# comparison, which is why the two sets of curves can be read against one shared reference.
#
# Axis limits are EXPT_1's (45 h / 80 GPU-h / $135): EXPT_1's runs are the larger of the two in every
# dimension, so its limits contain both experiments without clipping. These are the same limits
# figs/overall/overall.py uses by default, so that figure overlays directly on panels A-C here.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/compare/overall_compare.py
import json, datetime as dt
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
E1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
E1R = '<AGENTIC_EM_ROOT>/EXPT_1/harness/results/state.json'
exec(open(f'{E}/figs/lib/sfi.py').read())
ARMS = ('arm1', 'arm2', 'arm3')

def ts(x):
    if isinstance(x, dict): x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()

class Exp:
    """One experiment's curves. The two trees differ only in how s7_compute.json is keyed."""
    def __init__(self, root, state, runmap, s7_by_run):
        self.M = json.load(open(f'{root}/out/s8_pepq_milestones_refined.json'))
        self.CT = json.load(open(f'{root}/out/s9_cost_timeline.json'))
        self.S7 = json.load(open(f'{root}/out/s7_compute.json'))
        self.ST = json.load(open(state)); self.runmap = runmap; self.s7_by_run = s7_by_run
    def s7(self, arm): return self.S7[self.runmap[arm] if self.s7_by_run else arm]
    def active(self, arm, h):
        run = self.ST['runs'][self.runmap[arm]]; t0 = ts(run['started']); t = t0 + h * 3600
        paused = sum(max(0, min(t, ts(p.get('end') or p['until'])) - ts(p['start'])) for p in run.get('pauses', []))
        return h - paused / 3600
    def cost_at(self, arm, h): return float(np.interp(h, self.CT[arm]['h'], self.CT[arm]['cum_usd']))
    def xs(self, arm):
        cv = self.M[arm]['curve']
        return ([self.active(arm, p['h']) for p in cv], [p['gpuh'] for p in cv],
                [self.cost_at(arm, p['h']) for p in cv], [p['best'] for p in cv], cv)
    def ends(self, arm):
        s = self.s7(arm)
        return (self.active(arm, s['run_wall_h']), s['gpuh_used_cryosparc'], self.CT[arm]['total_usd'])

_r2 = {}
exec(open(f'{E}/scripts/runs.py').read(), _r2)          # ARM_RUN: arm3 -> arm3_rep3
X2 = Exp(E, f'{E}/../results/state.json', _r2['ARM_RUN'], True)
X1 = Exp(E1, E1R, {a: f'{a}_rep1' for a in ARMS}, False)
PUB = X2.M['published_pep_q']
assert abs(PUB - X1.M['published_pep_q']) < 1e-12, 'published reference differs between experiments'

apply_style()
W, H = 180, 64
fig = plt.figure(figsize=(W * MM, H * MM))
XS = [12, 72, 132]; CW = 44; Y1 = 9; CH = 36
axes = [ax_mm(fig, x, Y1, CW, CH, H) for x in XS]
for X, pal, ls, lw, label in ((X1, EXPT1_ARM, (0, (3.5, 2)), LW['axis'], 'EXPT_1'),
                              (X2, ARM, '-', LW['emphasis'], 'EXPT_2')):
    for arm in ARMS:
        xa, xg, xc, yb, cv = X.xs(arm); c = pal[arm]; ea, eg, ec = X.ends(arm)
        for ax, xx, xe in zip(axes, (xa, xg, xc), (ea, eg, ec)):
            ax.step(xx + [xe], yb + [yb[-1]], where='post', color=c, lw=lw, ls=ls,
                    zorder=3 if X is X2 else 2)
        m = X.M[arm]['milestones']['published']
        if m:
            p = next(q for q in cv if q['job'] == m['job'])
            v = (X.active(arm, p['h']), p['gpuh'], X.cost_at(arm, p['h']))
            for ax, vv in zip(axes, v):
                if X is X2: ax.scatter([vv], [p['best']], s=3.4 ** 2, color=c, lw=0, zorder=6)
                else: ax.scatter([vv], [p['best']], s=3.4 ** 2, facecolors='none', edgecolors=c,
                                 lw=LW['axis'], zorder=5)
for ax, xl, xm, tk in zip(axes, ('active hours', 'GPU-hours', 'model cost (USD)'),
                          (45, 80, 135), ([0, 20, 40], [0, 25, 50, 75], [0, 50, 100])):
    ax.axhline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
    ax.set_xlim(0, xm); ax.set_xticks(tk); ax.set_ylim(0.4, 0.75); ax.set_yticks([0.4, 0.5, 0.6, 0.7])
    despine(ax); ax.set_xlabel(xl)
axes[0].set_ylabel('best peptide Q-score'); axes[1].set_yticklabels([]); axes[2].set_yticklabels([])
axes[0].text(0.8, PUB + 0.006, 'published', fontsize=FS['label'], color='#808080', va='bottom')
for x, L, t in zip(XS, 'ABC', ('quality against time', 'against GPU', 'against model cost')):
    panel_letter(fig, x - 10, 1.2, L, H)
    text_mm(fig, x + CW / 2, 4.2, t, H, size=FS['axis'], ha='center', va='center')
# key: colour = arm (one swatch per experiment), line style = experiment
# key: each arm shows its EXPT_1 swatch (dashed) beside its EXPT_2 swatch (solid), so the pairing is
# read off the swatches themselves rather than from labels parked at the ends of the row.
ky = H - 4.0; kx = 24
for arm in ARMS:
    a = ax_mm(fig, kx, ky - 1.1, 5.0, 2.2, H); a.axis('off'); a.set_xlim(0, 1); a.set_ylim(0, 1)
    a.plot([0, 1], [0.5, 0.5], color=EXPT1_ARM[arm], lw=LW['axis'], ls=(0, (3.5, 2)))
    a2 = ax_mm(fig, kx + 5.8, ky - 1.1, 5.0, 2.2, H); a2.axis('off'); a2.set_xlim(0, 1); a2.set_ylim(0, 1)
    a2.plot([0, 1], [0.5, 0.5], color=ARM[arm], lw=LW['emphasis'])
    text_mm(fig, kx + 11.8, ky, NAME[arm], H, va='center', size=FS['label'])
    kx += 32
# explanatory line sits ABOVE the swatch row: below it would collide with the x-axis labels.
text_mm(fig, 24, ky - 4.2, 'dashed, open marker = EXPT_1      solid, filled marker = EXPT_2'
                           '      marker = first map at published quality', H,
        va='center', size=FS['label'], color='#808080')
save_fig(fig, f'{E}/figs/compare/overall_compare')
print('ok  published =', round(PUB, 5))
for lbl, X in (('EXPT_1', X1), ('EXPT_2', X2)):
    for arm in ARMS:
        m = X.M[arm]['milestones']['published']
        print(f'  {lbl} {arm}: best {X.M[arm]["best_pep_q"]:.4f}  reached published: {"yes" if m else "NO"}')
