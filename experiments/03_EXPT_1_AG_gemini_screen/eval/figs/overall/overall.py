# EXPT_1_AG Fig. overall performance (port of EXPT_1 / EXPT_2 figs/overall/overall.py).
# Two axis scales:
#   default -> overall.*       matched to contain both EXPT_1 & EXPT_1_AG (52 h / 80 GPU-h / $135)
#   'tight' -> overall_tight.* tight to EXPT_1_AG's own ranges
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/overall/overall.py [tight]
import json, sys, datetime as dt
from matplotlib.colors import to_rgb, to_hex

TIGHT = 'tight' in sys.argv[1:]
E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
exec(open(f'{E}/scripts/runs.py').read())
ARMS = ('arm1', 'arm2', 'arm3')

M = json.load(open(f'{E}/out/s8_pepq_milestones_refined.json')); PUB = M['published_pep_q']
CT = json.load(open(f'{E}/out/s9_cost_timeline.json')); S7 = json.load(open(f'{E}/out/s7_compute.json'))
RQ = json.load(open(f'{E}/out/s2_refined_q.json'))
ST = json.load(open(f'{E}/../harness/results/state.json'))

def ts(x):
    if isinstance(x, dict): x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()

def active(arm, h):
    run = ST['runs'][ARM_RUN[arm]]; t0 = ts(run['started']); t = t0 + h * 3600
    paused = sum(max(0, min(t, ts(p.get('end') or p['until'])) - ts(p['start'])) for p in run.get('pauses', []))
    return h - paused / 3600

def cost_at(arm, h): return float(np.interp(h, CT[arm]['h'], CT[arm]['cum_usd']))
def tint(c, f=0.65): r = np.array(to_rgb(c)); return tuple(r + (1 - r) * f)

apply_style()
W, H = 180, 106
fig = plt.figure(figsize=(W * MM, H * MM))
XS = [12, 72, 132]; CW = 44; Y1 = 8; CH = 34
reach = {}
axes = [ax_mm(fig, x, Y1, CW, CH, H) for x in XS]
for arm in ARMS:
    cv = M[arm]['curve']; c = ARM[arm]
    xa = [active(arm, p['h']) for p in cv]; xg = [p['gpuh'] for p in cv]; xc = [cost_at(arm, p['h']) for p in cv]; yb = [p['best'] for p in cv]
    s7 = S7[ARM_RUN[arm]]
    end_h = active(arm, s7['run_wall_h']); end_g = s7['gpuh_used_cryosparc']; end_c = CT[arm]['total_usd']
    for ax, xx, xe in zip(axes, (xa, xg, xc), (end_h, end_g, end_c)):
        ax.step(xx + [xe], yb + [yb[-1]], where='post', color=c, lw=LW['emphasis'], zorder=3)
    m = M[arm]['milestones']['published']
    if m:
        p = next(p for p in cv if p['job'] == m['job'])
        reach[arm] = (active(arm, p['h']), p['gpuh'], cost_at(arm, p['h']))
        for ax, v in zip(axes, reach[arm]): ax.scatter([v], [p['best']], s=3.0 ** 2, color=c, lw=0, zorder=5)

XMAX = (52, 80, 135); TICKS = ([0, 20, 40], [0, 25, 50, 75], [0, 50, 100])
if TIGHT:
    _ends = [[active(a, S7[ARM_RUN[a]]['run_wall_h']) for a in ARMS],
             [S7[ARM_RUN[a]]['gpuh_used_cryosparc'] for a in ARMS],
             [CT[a]['total_usd'] for a in ARMS]]
    XMAX = tuple(max(e) * 1.06 for e in _ends)
    TICKS = ([0, 20, 40], [0, 20, 40, 60], [0, 25, 50, 75])

for ax, xl, xm, tk in zip(axes, ('active hours', 'GPU-hours', 'model cost* (USD)'), XMAX, TICKS):
    ax.axhline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
    ax.set_xlim(0, xm); ax.set_xticks(tk); ax.set_ylim(0.4, 0.75); ax.set_yticks([0.4, 0.5, 0.6, 0.7]); despine(ax); ax.set_xlabel(xl)
axes[0].set_ylabel('best peptide Q-score'); axes[1].set_yticklabels([]); axes[2].set_yticklabels([])
axes[0].text(0.8, PUB - 0.008, 'published', fontsize=FS['label'], color='#808080', va='top')
for arm, yy in zip(ARMS, (0.44, 0.475, 0.51)):
    axes[2].text(XMAX[2] * 0.96, yy, NAME[arm], ha='right', fontsize=FS['label'], color=ARM[arm], va='center')
for x, L, t in zip(XS, 'ABC', ('quality over time', 'quality per GPU-hour', 'quality per dollar*')):
    panel_letter(fig, x - 10, 1.0, L, H); text_mm(fig, x + CW / 2, 4.0, t, H, size=FS['axis'], ha='center', va='center')

# ---- D: cost of the answer ----
Y2 = 58; CH2 = 30
R0 = {a: reach.get(a) for a in ARMS}
labs = [('active hours', [(R0[a][0] if R0[a] else 0.0) for a in ARMS], [active(a, S7[ARM_RUN[a]]['run_wall_h']) for a in ARMS], [0, 20, 40]),
        ('GPU-hours', [(R0[a][1] if R0[a] else 0.0) for a in ARMS], [S7[ARM_RUN[a]]['gpuh_used_cryosparc'] for a in ARMS], [0, 20, 40, 60]),
        ('model cost* (USD)', [(R0[a][2] if R0[a] else 0.0) for a in ARMS], [CT[a]['total_usd'] for a in ARMS], [0, 25, 50, 75])]
dx = [12, 52, 92]
for k, (lab, to, tot, tk) in enumerate(labs):
    ax = ax_mm(fig, dx[k], Y2, 32, CH2, H)
    for j, a in enumerate(ARMS):
        ax.barh(j, tot[j], 0.6, color=tint(ARM[a]), lw=0); ax.barh(j, to[j], 0.6, color=ARM[a], lw=0)
        if not R0[a]:
            ax.text(max(tot) * 0.02, j, 'not reached', ha='left', va='center', fontsize=FS['label'], color=INK, style='italic')
            continue
        txt = f'{to[j]:.0f}' if 'USD' not in lab else f'${to[j]:.0f}'
        if to[j] > 0.35 * max(tot): ax.text(to[j] - max(tot) * 0.02, j, txt, ha='right', va='center', fontsize=FS['label'], color='#FFFFFF')
        else: ax.text(to[j] + max(tot) * 0.02, j, txt, ha='left', va='center', fontsize=FS['label'], color=INK)
    ax.set_ylim(2.5, -0.5); ax.set_yticks(range(3), [NAME[a] for a in ARMS] if k == 0 else ['', '', '']); ax.set_xticks(tk); ax.set_xlim(0, max(tot) * 1.08)
    despine(ax); ax.set_xlabel(lab); ax.tick_params(axis='y', length=0)
    if k == 0:
        for tl, a in zip(ax.get_yticklabels(), ARMS): tl.set_color(ARM[a])
panel_letter(fig, 2, Y2 - 7, 'D', H)
text_mm(fig, 62, Y2 - 3.5, 'cost of reaching the published peptide quality (solid) and of the whole run (light)', H, size=FS['axis'], ha='center', va='center')

# ---- E: best quality reached ----
ex = 138; ax = ax_mm(fig, ex, Y2, 38, CH2, H)
keys = {'arm1': ('arm1_J899', 'arm1_J924'), 'arm2': ('arm2_J1034', 'arm2_J1038'), 'arm3': ('arm3_J1039', 'arm3_J1047')}
for j, a in enumerate(ARMS):
    qc, ql = RQ[keys[a][0]]['pep_q_mean'], RQ[keys[a][1]]['pep_q_mean']
    ax.plot([qc, ql], [j, j], color=ARM[a], lw=LW['axis'], zorder=2)
    ax.scatter([qc], [j], s=3.0 ** 2, facecolors='none', edgecolors=ARM[a], lw=LW['data'], zorder=3)
    ax.scatter([ql], [j], s=3.0 ** 2, color=ARM[a], lw=0, zorder=3)
ax.axvline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)))
_qs = [v for a in ARMS for v in (RQ[keys[a][0]]['pep_q_mean'], RQ[keys[a][1]]['pep_q_mean'])] + [PUB]
_lo, _hi = min(_qs), max(_qs); _pad = 0.08 * (_hi - _lo)
ax.set_ylim(2.5, -0.5); ax.set_yticks([]); ax.set_xlim(_lo - _pad, _hi + _pad)
ax.set_xticks([t for t in (0.62, 0.65, 0.68, 0.70) if _lo - _pad <= t <= _hi + _pad]); despine(ax, keep=('bottom',))
ax.set_xlabel('peptide Q-score')
ax.text(_lo - _pad * 0.5, -0.45, 'open: consensus   filled: local map', fontsize=FS['label'], color=INK, va='bottom')
panel_letter(fig, ex - 6, Y2 - 7, 'E', H); text_mm(fig, ex + 19, Y2 - 3.5, 'best peptide map', H, size=FS['axis'], ha='center', va='center')
text_mm(fig, 12, H - 2.5, '*illustrative USD (Gemini Pro list rates: $2/M in, $0.20/M cache, $12/M out+think)', H, size=FS['label'], color='#808080', va='center')

TW = {to_hex(tint(ARM[a])): to_hex(tuple(0.45 * np.array(to_rgb(ARM_WHITE[a])) + 0.55 * np.array(to_rgb('#282828')))) for a in ARMS}
save_fig(fig, f'{E}/figs/overall/overall' + ('_tight' if TIGHT else ''), white_map={**WHITE_MAP, **TW})
for a in ARMS:
    print(a, 'published-level at', [round(v, 1) for v in reach.get(a, ())], '| totals',
          round(active(a, S7[ARM_RUN[a]]['run_wall_h']), 1), round(S7[ARM_RUN[a]]['gpuh_used_cryosparc'], 1), CT[a]['total_usd'])
