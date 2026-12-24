# Fig. resolution vs particle number (Section 5; Rosenthal & Henderson 2003). Would more data help?
# Data: out/s5_bfactor.json (from out/s5_fsc.json + out/s5_jobs.json): random 10/25/50/100 % subsets of each arm's final
# consensus stack, each re-refined with one fixed NU protocol; resolution d = corrected masked FSC 0.143 (Section A code).
# Plotted as 1/d^2 against ln N (straight-line fit; B = 2 / slope), with the axes labelled in resolution (A) and particle
# number so the plot reads directly; the y-axis keeps the 1/d^2 spacing, so the fits stay straight.
# Open circle = arm 2 / arm 3 subset with arm 1's particle number. Grey dashed line = Nyquist of arm 2 / arm 3 (1.1375 A/px,
# 2.28 A); arm 1 (0.91 A/px) reaches Nyquist at 1.82 A, off the plot. arm 3's largest subset (2.36 A) is within 0.1 A of its
# Nyquist, so its top point is pixel-limited.
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/particles/bfactor.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
O = json.load(open(f'{E}/out/s5_bfactor.json'))
NYQ = {'arm1': 1.82, 'arm2': 2.275, 'arm3': 2.275}
apply_style()
W, H = 90, 64
fig = plt.figure(figsize=(W * MM, H * MM)); ax = ax_mm(fig, 13, 4, 45, 47, H)
ends = []
for arm, o in O.items():
    c = ARM[arm]; n = np.array([p['n'] for p in o['points']], float); d = np.array([p['d_A'] for p in o['points']])
    k = np.polyfit(np.log(n), 1 / d ** 2, 1); xx = np.linspace(np.log(n.min()), np.log(n.max()), 20)
    ax.plot(xx, np.polyval(k, xx), color=c, lw=LW['data'], zorder=2)
    ax.scatter(np.log(n), 1 / d ** 2, s=2.8 ** 2, color=c, lw=0, zorder=4)
    if o['equal_n']:
        ax.scatter(np.log(o['equal_n']['n']), 1 / o['equal_n']['d_A'] ** 2, s=2.8 ** 2, facecolors='none', edgecolors=c, lw=LW['axis'], zorder=4)
    ends.append([1 / d[-1] ** 2, f"{NAME[arm]}  B = {o['B_A2']:.0f} Å²", c])
ax.axhline(1 / NYQ['arm2'] ** 2, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
ax.text(np.log(1.4e5), 1 / NYQ['arm2'] ** 2 + 0.0008, 'Nyquist, arms 2 and 3', fontsize=FS['label'], color='#808080', va='bottom')
RES = [3.0, 2.8, 2.6, 2.5, 2.4, 2.3]
ax.set_yticks([1 / r ** 2 for r in RES], [f'{r:.1f}' for r in RES]); ax.set_ylim(1 / 3.05 ** 2, 1 / 2.22 ** 2)
NT = [2e5, 5e5, 1e6, 2e6]
ax.set_xticks(np.log(NT), ['0.2', '0.5', '1', '2']); ax.set_xlim(np.log(1.3e5), np.log(2.7e6))
despine(ax); ax.set_xlabel('particles (millions)'); ax.set_ylabel('resolution (Å)')
ends.sort(key=lambda e: e[0])
lo, hi = ax.get_ylim(); gap = 0.07 * (hi - lo)
for i in range(1, len(ends)): ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
for yv, lab, c in ends:
    text_mm(fig, 60, 4 + 47 * (1 - (yv - lo) / (hi - lo)), lab, H, va='center', color=c)
save_fig(fig, f'{E}/figs/particles/bfactor', white_map=WHITE_MAP)
for e in ends: print(e[1])
