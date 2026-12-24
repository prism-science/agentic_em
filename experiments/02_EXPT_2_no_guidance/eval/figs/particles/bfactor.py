# EXPT_2 Fig. resolution vs particle number (Section 5; Rosenthal & Henderson 2003). Would more data help?
# Data: out/s5_bfactor.json -- random 10/25/50/100 % subsets of each arm's final consensus stack, each re-refined
# with ONE fixed NU protocol (EXPT_1's, not any EXPT_2 arm's); d = corrected masked FSC 0.143 (Section A code).
# Plotted as 1/d^2 against ln N (straight-line fit; B = 2 / slope), axes labelled in resolution and particle number.
# Open circle = the equal-N point (every arm subsampled to arm1's 782,079).
# EXPT_2 differences from EXPT_1's version: arm3 = arm3_rep3 (1.2133 A/px, Nyquist 2.43 A -- the COARSEST of the
# three, where EXPT_1 had arm2 and arm3 sharing 1.1375); each arm gets its own Nyquist line because all three differ.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/particles/bfactor.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
O = json.load(open(f'{E}/out/s5_bfactor.json'))
NYQ = {'arm1': 2.24, 'arm2': 1.82, 'arm3': 2.43}
apply_style()
W, H = 90, 64
fig = plt.figure(figsize=(W * MM, H * MM)); ax = ax_mm(fig, 13, 4, 45, 47, H)
ends = []
for arm in ('arm1', 'arm2', 'arm3'):
    o = O[arm]; c = ARM[arm]
    n = np.array([p['n'] for p in o['points']], float)
    d = np.array([p['res_A'] for p in o['points']])
    k = np.polyfit(np.log(n), 1 / d ** 2, 1)
    xx = np.linspace(np.log(n.min()), np.log(n.max()), 20)
    ax.plot(xx, np.polyval(k, xx), color=c, lw=LW['data'], zorder=2)
    ax.scatter(np.log(n), 1 / d ** 2, s=2.8 ** 2, color=c, lw=0, zorder=4)
    if not o.get('equal_N_is_own_full_stack'):
        ax.scatter(np.log(o['equal_N']), 1 / o['res_at_equal_N_A'] ** 2, s=2.8 ** 2,
                   facecolors='none', edgecolors=c, lw=LW['axis'], zorder=4)
    ends.append([1 / d[-1] ** 2, f"{NAME[arm]}  B = {o['B_A2']:.0f} Å²", c])
# arm3's Nyquist is the only one close enough to matter on this scale
ax.axhline(1 / NYQ['arm3'] ** 2, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
ax.text(np.log(1.5e5), 1 / NYQ['arm3'] ** 2 + 0.0008, 'Nyquist, arm 3', fontsize=FS['label'],
        color='#808080', va='bottom')
RES = [3.4, 3.2, 3.0, 2.9, 2.8]
ax.set_yticks([1 / r ** 2 for r in RES], [f'{r:.1f}' for r in RES])
ax.set_ylim(1 / 3.45 ** 2, 1 / 2.80 ** 2)
NT = [1e5, 2e5, 5e5, 1e6, 2e6]
ax.set_xticks(np.log(NT), ['0.1', '0.2', '0.5', '1', '2']); ax.set_xlim(np.log(7e4), np.log(2.6e6))
despine(ax); ax.set_xlabel('particles (millions)'); ax.set_ylabel('resolution (Å)')
ends.sort(key=lambda e: e[0])
lo, hi = ax.get_ylim(); gap = 0.08 * (hi - lo)
for i in range(1, len(ends)):
    ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
for yv, lab, c in ends:
    text_mm(fig, 60, 4 + 47 * (1 - (yv - lo) / (hi - lo)), lab, H, va='center', color=c)
save_fig(fig, f'{E}/figs/particles/bfactor', white_map=WHITE_MAP)
for e in ends:
    print(e[1])
print('equal-N (782,079):', {a: round(O[a]['res_at_equal_N_A'], 3) for a in ('arm1', 'arm2', 'arm3')})
