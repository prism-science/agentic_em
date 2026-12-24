# EXPT_1 (claude-opus-5-5) vs EXPT_1_AG (agy + gemini-4-neon-high) trajectory overlay (all 6 runs).
# A/B/C: best-so-far refined peptide Q against active hours / CryoSPARC GPU-hours / model cost (EXPT_1_AG illustrative USD).
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/compare/overall_compare.py
import json, datetime as dt

E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
E1 = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
E1R = '<AGENTIC_EM_ROOT>/EXPT_1/harness/results/state.json'
exec(open(f'{E}/figs/lib/sfi.py').read())
ARMS = ('arm1', 'arm2', 'arm3')

def ts(x):
    if isinstance(x, dict): x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()

class Exp:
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

XAG = Exp(E, f'{E}/../harness/results/state.json', {a: f'{a}_rep1' for a in ARMS}, True)
X1 = Exp(E1, E1R, {a: f'{a}_rep1' for a in ARMS}, False)
PUB = XAG.M['published_pep_q']
assert abs(PUB - X1.M['published_pep_q']) < 1e-6, (PUB, X1.M['published_pep_q'])

apply_style()
W, H = 180, 68
fig = plt.figure(figsize=(W * MM, H * MM))
XS = [12, 72, 132]; CW = 44; Y1 = 9; CH = 36
axes = [ax_mm(fig, x, Y1, CW, CH, H) for x in XS]
for X, pal, ls, lw in ((X1, EXPT1_ARM, (0, (3.5, 2)), LW['axis']),
                       (XAG, ARM, '-', LW['emphasis'])):
    for arm in ARMS:
        xa, xg, xc, yb, cv = X.xs(arm); c = pal[arm]; ea, eg, ec = X.ends(arm)
        for ax, xx, xe in zip(axes, (xa, xg, xc), (ea, eg, ec)):
            ax.step(xx + [xe], yb + [yb[-1]], where='post', color=c, lw=lw, ls=ls, zorder=3 if X is XAG else 2)
        m = X.M[arm]['milestones']['published']
        if m:
            p = next(q for q in cv if q['job'] == m['job'])
            v = (X.active(arm, p['h']), p['gpuh'], X.cost_at(arm, p['h']))
            for ax, vv in zip(axes, v):
                if X is XAG: ax.scatter([vv], [p['best']], s=3.4 ** 2, color=c, lw=0, zorder=6)
                else: ax.scatter([vv], [p['best']], s=3.4 ** 2, facecolors='none', edgecolors=c, lw=LW['axis'], zorder=5)

for ax, xl, xm, tk in zip(axes, ('active hours', 'GPU-hours', 'model cost* (USD)'),
                          (52, 80, 135), ([0, 20, 40], [0, 25, 50, 75], [0, 50, 100])):
    ax.axhline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
    ax.set_xlim(0, xm); ax.set_xticks(tk); ax.set_ylim(0.4, 0.75); ax.set_yticks([0.4, 0.5, 0.6, 0.7])
    despine(ax); ax.set_xlabel(xl)
axes[0].set_ylabel('best peptide Q-score'); axes[1].set_yticklabels([]); axes[2].set_yticklabels([])
axes[0].text(0.8, PUB - 0.008, 'published', fontsize=FS['label'], color='#808080', va='top')
for x, L, t in zip(XS, 'ABC', ('quality against time', 'against GPU-hours', 'against model cost*')):
    panel_letter(fig, x - 10, 1.2, L, H)
    text_mm(fig, x + CW / 2, 4.2, t, H, size=FS['axis'], ha='center', va='center')

ky = H - 5.2; kx = 24
for arm in ARMS:
    a = ax_mm(fig, kx, ky - 1.1, 5.0, 2.2, H); a.axis('off'); a.set_xlim(0, 1); a.set_ylim(0, 1)
    a.plot([0, 1], [0.5, 0.5], color=EXPT1_ARM[arm], lw=LW['axis'], ls=(0, (3.5, 2)))
    a2 = ax_mm(fig, kx + 5.8, ky - 1.1, 5.0, 2.2, H); a2.axis('off'); a2.set_xlim(0, 1); a2.set_ylim(0, 1)
    a2.plot([0, 1], [0.5, 0.5], color=ARM[arm], lw=LW['emphasis'])
    text_mm(fig, kx + 11.8, ky, NAME[arm], H, va='center', size=FS['label'])
    kx += 32
text_mm(fig, 24, ky - 4.2, 'dashed, open = EXPT_1 (Claude Opus 5.5)      solid, filled = EXPT_1_AG (AGY Gemini 4 Neon)      marker = first ≥ published',
        H, va='center', size=FS['label'], color='#808080')
text_mm(fig, 24, H - 1.8, '*EXPT_1_AG USD is illustrative (Gemini Pro list rates); EXPT_1 USD is Anthropic API-equivalent',
        H, va='center', size=FS['label'], color='#808080')
save_fig(fig, f'{E}/figs/compare/overall_compare', white_map={**WHITE_MAP, **{EXPT1_ARM[k]: EXPT1_ARM_WHITE[k] for k in ARMS}})
print('ok  published =', round(PUB, 5))
for lbl, X in (('EXPT_1', X1), ('EXPT_1_AG', XAG)):
    for arm in ARMS:
        m = X.M[arm]['milestones']['published']
        print(f'  {lbl:9s} {arm}: best {X.M[arm]["best_pep_q"]:.4f}  reached published: {m}')
