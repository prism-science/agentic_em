# EXPT_1_AG Fig. resolution vs particle number (Section 5; Rosenthal & Henderson 2003).
# Random 10/25/50/100 % subsets of each arm's final consensus stack, each re-refined with ONE fixed NU protocol;
# d = Section-A corrected masked FSC 0.143. Open circle = equal-N point (1,366,267 = arm1 full stack).
# Nyquist limits: arm1 = 2.275 A (1.1375 A/px), arm2 & arm3 = 1.820 A (0.91 A/px).
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/particles/bfactor.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
O = json.load(open(f'{E}/out/s5_bfactor.json'))
NYQ = {'arm1': 2.275, 'arm2': 1.820, 'arm3': 1.820}
apply_style()
W, H = 90, 64
fig = plt.figure(figsize=(W * MM, H * MM)); ax = ax_mm(fig, 13, 4, 45, 47, H)
ends = []
all_d = []
for arm in ('arm1', 'arm2', 'arm3'):
    o = O[arm]; c = ARM[arm]
    n = np.array([p['n'] for p in o['points']], float)
    d = np.array([p['res_A'] for p in o['points']])
    all_d.extend(d.tolist())
    k = np.polyfit(np.log(n), 1 / d ** 2, 1)
    xx = np.linspace(np.log(n.min()), np.log(n.max()), 20)
    ax.plot(xx, np.polyval(k, xx), color=c, lw=LW['data'], zorder=2)
    ax.scatter(np.log(n), 1 / d ** 2, s=2.8 ** 2, color=c, lw=0, zorder=4)
    if not o.get('equal_N_is_own_full_stack'):
        all_d.append(o['res_at_equal_N_A'])
        ax.scatter(np.log(o['equal_N']), 1 / o['res_at_equal_N_A'] ** 2, s=2.8 ** 2,
                   facecolors='none', edgecolors=c, lw=LW['axis'], zorder=4)
    ends.append([1 / d[-1] ** 2, f"{NAME[arm]}  B = {o['B_A2']:.0f} Å²", c])

d_min = min(all_d + [NYQ['arm1']])
d_max = max(all_d)
y_lo = 1.0 / (d_max + 0.15) ** 2
y_hi = 1.0 / max(2.18, d_min - 0.08) ** 2
ax.axhline(1 / NYQ['arm1'] ** 2, color=ARM['arm1'], lw=LW['axis'], ls=(0, (3, 2)), alpha=0.8, zorder=1)
ax.text(np.log(1.4e5), 1 / NYQ['arm1'] ** 2 + (y_hi - y_lo) * 0.015, 'Nyquist, arm 1 (2.28 Å)',
        fontsize=FS['label'], color=ARM['arm1'], va='bottom')

CAND_RES = [3.4, 3.2, 3.0, 2.8, 2.6, 2.5, 2.4, 2.3, 2.2]
RES = [r for r in CAND_RES if y_lo <= 1 / r ** 2 <= y_hi]
ax.set_yticks([1 / r ** 2 for r in RES], [f'{r:.1f}' for r in RES])
ax.set_ylim(y_lo, y_hi)
NT = [1e5, 2e5, 5e5, 1e6, 2e6]
ax.set_xticks(np.log(NT), ['0.1', '0.2', '0.5', '1', '2']); ax.set_xlim(np.log(1.1e5), np.log(2.5e6))
despine(ax); ax.set_xlabel('particles (millions)'); ax.set_ylabel('resolution (Å)')
ends.sort(key=lambda e: e[0])
lo, hi = ax.get_ylim(); gap = 0.09 * (hi - lo)
for i in range(1, len(ends)):
    ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
for yv, lab, c in ends:
    text_mm(fig, 60, 4 + 47 * (1 - (yv - lo) / (hi - lo)), lab, H, va='center', color=c)
save_fig(fig, f'{E}/figs/particles/bfactor', white_map=WHITE_MAP)
for e in ends:
    print(e[1])
print('equal-N:', {a: round(O[a]['res_at_equal_N_A'], 3) for a in ('arm1', 'arm2', 'arm3')})
