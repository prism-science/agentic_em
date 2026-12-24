# Fig. GPU use (Section 7). Question: when could a GPU have been working but was not?
# Data: work/s7/timeline_<arm>.npz (1-min grid) + out/s7_compute.json (scripts/s7_compute.py: occupancy from CryoSPARC job
# run windows x GPU slots; the launcher's GPU sampler recorded nothing). Each arm had 2 GPUs.
# A  Each arm drawn as its two GPUs over the run (lanes = number of GPUs in use: top lane busy when >= 1 job-GPU, bottom
#    lane when 2; physical GPU identity is not tracked). Busy = arm colour. Idle minutes by cause (s7 rules, first match):
#    avoidable (black) = no job running, a ready job not started, or a multi-GPU job given one GPU;
#    blocked (white) = the next step needs a running job's output; paused (light grey) = account usage limit (agent stopped;
#    jobs already running continued). Bracket: the first heterogeneous refinement (arm 1 J66, arm 3 J67 on one GPU; arm 2
#    split the particles into two halves, J75 + J76, one per GPU).
# B  GPU-hours over the whole run by the same causes; number = avoidable idle GPU-h.
# C  Jobs and their GPU-hours by outcome (Section 8 labels, out/s8_labels_summary.json: mechanical failed / redundant +
#    LLM-judge productive / informative / abandoned; human check of a 20 % sample pending). Used = productive (on the path
#    to the deliverables); exploration = informative dead end; wasted = failed + abandoned + redundant.
# D  Model cost, API-equivalent USD from Claude Code's own session totals (all agents; results/analysis/<run>.json),
#    with total tokens of all kinds.
# E  Cost against active run time (wall time minus account pauses, out/s7_compute.json); dashed lines = constant $/h.
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/compute/gpu_use.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
from matplotlib.patches import Rectangle
O = json.load(open(f'{E}/out/s7_compute.json'))
ARMS = ('arm1', 'arm2', 'arm3')
AVOID, BLOCK, PAUSE, EDGE = '#231F20', 'none', '#E3E3E3', '#BFBFBF'
HET = {'arm1': [(3.87, 9.85, '1 job on 1 GPU')], 'arm3': [(4.20, 11.70, '1 job on 1 GPU')], 'arm2': [(7.22, 10.46, 'split over 2 GPUs')]}

def lanes(z):
    """Per minute, state of lane 1 (top) and lane 2: 'busy' / 'avoid' / 'block' / 'pause'."""
    b = z['busy']; kinds = [('pause', z['idle_waiting']), ('avoid', z['idle_latency'] + z['idle_under'] + z['idle_parallel']), ('block', z['idle_unavoid'])]
    n = len(b); L = [np.empty(n, object), np.empty(n, object)]
    for i in range(n):
        idle = [k for k, v in kinds for _ in range(int(round(v[i])))]     # idle GPUs this minute, by cause
        st = ['busy'] * int(b[i]) + idle
        L[0][i], L[1][i] = st[0], st[1]
    return L

def runs(s):
    out = []; i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]: j += 1
        out.append((i, j + 1, s[i])); i = j + 1
    return out

apply_style()
W, H = 180, 104
fig = plt.figure(figsize=(W * MM, H * MM))
x0, wA, top, hl, gl, rowgap = 14, 108, 10, 3.2, 0.8, 7.0
tmax = max(O[a]['run_wall_h'] for a in ARMS)
for i, arm in enumerate(ARMS):
    z = np.load(f'{E}/work/s7/timeline_{arm}.npz'); t = (z['t'] - z['t'][0]) / 3600; dt = 1 / 60
    y = top + i * (2 * hl + gl + rowgap)
    ax = ax_mm(fig, x0, y, wA, 2 * hl + gl, H); ax.set_xlim(0, tmax); ax.set_ylim(2 * hl + gl, 0); ax.axis('off')
    col = {'busy': ARM[arm], 'avoid': AVOID, 'block': BLOCK, 'pause': PAUSE}
    for li, L in enumerate(lanes(z)):
        yl = li * (hl + gl)
        for a, b, s in runs(L):
            ax.add_patch(Rectangle((t[a], yl), (b - a) * dt, hl, color=col[s], lw=0))
        ax.add_patch(Rectangle((0, yl), t[-1] + dt, hl, fill=False, ec=EDGE, lw=LW['guide']))
    text_mm(fig, x0 - 1.5, y + hl + gl / 2, NAME[arm], H, size=FS['axis'], ha='right', va='center', color=ARM[arm])
    for a, b, lab in HET[arm]:   # bracket above the lanes
        bx = ax_mm(fig, x0, y - 2.6, wA, 2.4, H); bx.set_xlim(0, tmax); bx.set_ylim(1, 0); bx.axis('off')
        bx.plot([a, a, b, b], [0.85, 0.35, 0.35, 0.85], color=INK, lw=LW['axis'])
        bx.text(b + 0.6, 0.45, lab, fontsize=FS['label'], va='center', color=INK)
xa = ax_mm(fig, x0, top + 3 * (2 * hl + gl) + 2 * rowgap + 1.5, wA, 0.1, H); xa.set_xlim(0, tmax)
for s in ('left', 'right', 'top'): xa.spines[s].set_visible(False)
xa.set_yticks([]); xa.set_xticks(range(0, 71, 10)); xa.set_xlabel('hours from start')
text_mm(fig, x0 + wA + 1, top + hl / 2, 'GPU 1', H, va='center'); text_mm(fig, x0 + wA + 1, top + 1.5 * hl + gl, 'GPU 2', H, va='center')
# key (shared by A and B)
kx = x0
for lab, c in (('busy', None), ('idle: avoidable', AVOID), ('idle: blocked by a running job', BLOCK), ('idle: account paused', PAUSE)):
    if c is None:
        for j, arm in enumerate(ARMS):
            a = ax_mm(fig, kx + j * 1.3, 1.9, 1.3, 2.2, H); a.add_patch(Rectangle((0, 0), 1, 1, color=ARM[arm], lw=0)); a.axis('off')
        kx += 4.4
    else:
        a = ax_mm(fig, kx, 1.9, 2.2, 2.2, H); a.add_patch(Rectangle((0, 0), 1, 1, fc=c, ec=EDGE, lw=LW['guide'])); a.axis('off'); kx += 3.2
    tx = text_mm(fig, kx, 3.0, lab, H, va='center'); kx += len(lab) * 1.05 + 4.5
# ---- B: GPU-hours by cause ----
bx0, bw = 140, 36
ax = ax_mm(fig, bx0, top - 1, bw, 3 * (2 * hl + gl) + 2 * rowgap + 2, H)
for j, arm in enumerate(ARMS):
    o = O[arm]; idle = o['idle_gpuh']; avoid = idle['latency'] + idle['under'] + idle['parallel']
    segs = [(o['gpuh_used_cryosparc'], ARM[arm]), (avoid, AVOID), (idle['unavoid'], BLOCK), (idle['waiting'], PAUSE)]
    left = 0
    for v, c in segs:
        ax.barh(j, v, left=left, height=0.5, color=c, ec=EDGE if c in (BLOCK, PAUSE) else 'none', lw=LW['guide']); left += v
    xa_ = o['gpuh_used_cryosparc'] + avoid / 2       # number above the black (avoidable) segment
    ax.plot([xa_, xa_], [j - 0.27, j - 0.36], color=INK, lw=LW['guide'])
    ax.text(xa_, j - 0.4, f'{avoid:.1f} h avoidable', ha='center', va='bottom', fontsize=FS['label'], color=INK)
ax.set_ylim(2.4, -0.9); ax.set_yticks([]); ax.set_xlim(0, 145); ax.set_xticks([0, 50, 100]); despine(ax, keep=('bottom',))
ax.set_xlabel('GPU-hours')
panel_letter(fig, 0, 6.5, 'A', H); panel_letter(fig, bx0 - 6, 6.5, 'B', H)
# ================= row 2: outcomes and cost =================
from matplotlib.colors import to_rgb
def tint(c, f=0.55): r = np.array(to_rgb(c)); return tuple(r + (1 - r) * f)
LAB = json.load(open(f'{E}/out/s8_labels_summary.json'))
TOK = {a: json.load(open(f'{E}/../results/analysis/{a}_rep1.json'))['tokens'] for a in ARMS}
COST = {a: TOK[a]['session_totals']['api_equiv_cost_usd'] for a in ARMS}
ACT = {a: O[a]['run_active_h'] for a in ARMS}
y2 = 66; h2 = 28
# key for row 2
kx = x0
for lab, kind in (('used in the final map', 'used'), ('exploration', 'expl'), ('wasted', 'waste')):
    for j, arm in enumerate(ARMS):
        c = {'used': ARM[arm], 'expl': tint(ARM[arm]), 'waste': AVOID}[kind]
        if kind == 'waste' and j: break
        a = ax_mm(fig, kx + j * 1.3, y2 - 7.1, 1.3 if kind != 'waste' else 2.2, 2.2, H); a.add_patch(Rectangle((0, 0), 1, 1, color=c, lw=0)); a.axis('off')
    kx += 4.4 if kind != 'waste' else 3.2
    text_mm(fig, kx, y2 - 6.0, lab, H, va='center'); kx += len(lab) * 1.05 + 4.5
def outcome(ax, which, xmax, ticks, xlabel):
    for j, arm in enumerate(ARMS):
        d = LAB[arm][which]; used = d.get('productive', 0); expl = d.get('informative', 0)
        waste = d.get('failed', 0) + d.get('abandoned', 0) + d.get('redundant', 0); left = 0
        for v, c in ((used, ARM[arm]), (expl, tint(ARM[arm])), (waste, AVOID)):
            ax.barh(j, v, left=left, height=0.55, color=c, lw=0); left += v
        ax.text(left + xmax * 0.02, j, f'{waste:.0f} wasted' if which == 'jobs' else f'{waste:.1f} h wasted', va='center', fontsize=FS['label'], color=INK)
    ax.set_ylim(2.5, -0.5); ax.set_yticks([]); ax.set_xlim(0, xmax); ax.set_xticks(ticks); despine(ax, keep=('bottom',)); ax.set_xlabel(xlabel)
c1 = ax_mm(fig, x0, y2, 40, h2, H); outcome(c1, 'jobs', 235, [0, 50, 100, 150], 'jobs')
c2 = ax_mm(fig, x0 + 48, y2, 40, h2, H); outcome(c2, 'gpuh', 102, [0, 25, 50, 75], 'GPU-hours')
for j, arm in enumerate(ARMS):
    text_mm(fig, x0 - 1.5, y2 + h2 * (j + 0.5) / 3, NAME[arm], H, size=FS['axis'], ha='right', va='center', color=ARM[arm])
# D cost
d = ax_mm(fig, 108, y2, 24, h2, H)
for j, arm in enumerate(ARMS):
    d.barh(j, COST[arm], height=0.55, color=ARM[arm], lw=0)
    d.text(COST[arm] + 3, j, f'${COST[arm]:.0f}\n{TOK[arm]["total_all_kinds"] / 1e6:.0f} M tokens', va='center', fontsize=FS['label'], color=INK, linespacing=1.0)
d.set_ylim(2.5, -0.5); d.set_yticks([]); d.set_xlim(0, 215); d.set_xticks([0, 50, 100]); despine(d, keep=('bottom',)); d.set_xlabel('model cost (USD)')
# E cost vs active time
e = ax_mm(fig, 156, y2, 22, h2, H)
xx = np.array([0, 50])
for r in (1, 2, 3):
    e.plot(xx, r * xx, color=EDGE, lw=LW['guide'], ls=(0, (2, 2)), zorder=1)
    xt = min(49, 146 / r); e.text(xt, r * xt + 2, f'${r}/h', fontsize=FS['label'], color='#808080', ha='right', va='bottom')
for arm in ARMS:
    e.scatter(ACT[arm], COST[arm], s=3.2 ** 2, color=ARM[arm], lw=0, zorder=3)
    e.text(ACT[arm] - 1.2, COST[arm] + 3, NAME[arm], fontsize=FS['label'], color=ARM[arm], ha='right', va='bottom')
e.set_xlim(0, 50); e.set_ylim(0, 150); e.set_xticks([0, 25, 50]); e.set_yticks([0, 50, 100, 150]); despine(e)
e.set_xlabel('active hours'); e.set_ylabel('cost (USD)', labelpad=1)
for x, L in ((0, 'C'), (102, 'D'), (143, 'E')): panel_letter(fig, x, y2 - 9.5, L, H)
from matplotlib.colors import to_hex
TW = {to_hex(tint(ARM[a])): to_hex(tuple(0.45 * np.array(to_rgb(ARM_WHITE[a])) + 0.55 * np.array(to_rgb('#282828')))) for a in ARMS}
save_fig(fig, f'{E}/figs/compute/gpu_use', white_map={**WHITE_MAP, PAUSE: '#5A5A5A', EDGE: '#8C8C8C', **TW})
print({a: round(O[a]['avoidable_idle_gpuh'], 1) for a in ARMS})
