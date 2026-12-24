# EXPT_2 Fig. GPU use (Section 7). PORT of EXPT_1 figs/compute/gpu_use.py -- same five panels, same layout,
# same rules; only the data plumbing and axis ranges differ. (An earlier EXPT_2-only two-panel version is kept
# at tmp/gpu_use_2panel_superseded.py; it was replaced on 2026-12-09 because EXPT_2 must mirror EXPT_1.)
# Question: when could a GPU have been working but was not?
# Data: work/s7/timeline_<run>.npz (1-min grid) + out/s7_compute.json (scripts/s7_compute.py). Each arm had 2 GPUs.
# A  Each arm drawn as its two GPUs over the run (lanes = number of GPUs in use: top lane busy when >= 1 job-GPU,
#    bottom lane when 2; physical GPU identity is not tracked). Busy = arm colour. Idle minutes by cause:
#    avoidable (black) = no job running, a ready job not started, or a multi-GPU job given one GPU;
#    blocked (white) = the next step needs a running job's output; paused (light grey) = account usage limit.
#    Bracket: the first heterogeneous refinement (arm 1 J443, arm 3 J704 on one GPU; arm 2 ran J465 + J466
#    concurrently, one GPU each -- the same "split over 2 GPUs" pattern EXPT_1's arm 2 showed).
# B  GPU-hours over the whole run by the same causes; number = avoidable idle GPU-h.
# C  Jobs and their GPU-hours by outcome (Section 8 labels, out/s8_labels_summary.json).
# D  Model cost, API-equivalent USD (out/s9_process.json), with total tokens of all kinds.
# E  Cost against active run time (wall minus account pauses); dashed lines = constant $/h.
#
# EXPT_2 differences from EXPT_1's version, all forced by the data, none by taste:
#   1. s7_compute.json and the npz files are keyed by RUN name ('arm3_rep3'), not arm label -> ARM_RUN.
#   2. The npz stores RAW signals (busy/cpu/under/paused/runnable/NG) instead of EXPT_1's pre-binned idle
#      causes, so `causes()` below recomputes the five categories with s7_compute.py's own rules
#      (its lines 139-151) before the EXPT_1 lane code runs on them unchanged.
#   3. Model cost comes from out/s9_process.json; EXPT_2 has no results/analysis/<run>.json.
#   4. Axis ranges follow EXPT_2's own numbers (smaller runs than EXPT_1 throughout).
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/compute/gpu_use.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
exec(open(f'{E}/scripts/runs.py').read())        # ARM_RUN -- arm3 is rep3, not rep1
ARMS = ('arm1', 'arm2', 'arm3')                  # runs.py exports run names into ARMS; restore arm labels
from matplotlib.patches import Rectangle
O = json.load(open(f'{E}/out/s7_compute.json'))
AVOID, BLOCK, PAUSE, EDGE = '#231F20', 'none', '#E3E3E3', '#BFBFBF'
HET = {'arm1': [(17.59, 20.02, '1 job on 1 GPU')], 'arm2': [(22.48, 25.43, 'split over 2 GPUs')],
       'arm3': [(2.50, 5.74, '1 job on 1 GPU')]}

def causes(z):
    """Re-derive the five idle categories from the raw timeline, exactly as scripts/s7_compute.py does."""
    busy = z['busy'].astype(float); NG = int(z['NG']); cpu = z['cpu'].astype(bool)
    under = z['under'].astype(float); paused = z['paused'].astype(bool); runnable = z['runnable'].astype(bool)
    n = len(busy); idle = NG - busy; anyjob = (busy > 0) | cpu
    cat = {k: np.zeros(n) for k in ('waiting', 'latency', 'under', 'parallel', 'unavoid')}
    cat['waiting'][paused] = idle[paused]
    lat = ~paused & ~anyjob; cat['latency'][lat] = idle[lat]
    rest = ~paused & anyjob
    u_ = np.minimum(under, idle) * rest; cat['under'] = u_
    left = idle * rest - u_
    cat['parallel'][rest & runnable] = left[rest & runnable]
    cat['unavoid'][rest & ~runnable] = left[rest & ~runnable]
    return busy, cat

def lanes(busy, cat):
    """Per minute, state of lane 1 (top) and lane 2: 'busy' / 'avoid' / 'block' / 'pause'."""
    kinds = [('pause', cat['waiting']), ('avoid', cat['latency'] + cat['under'] + cat['parallel']),
             ('block', cat['unavoid'])]
    n = len(busy); L = [np.empty(n, object), np.empty(n, object)]
    for i in range(n):
        idle = [k for k, v in kinds for _ in range(int(round(v[i])))]     # idle GPUs this minute, by cause
        st = ['busy'] * int(busy[i]) + idle
        while len(st) < 2: st.append('block')
        L[0][i], L[1][i] = st[0], st[1]
    return L

def runs_(s):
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
tmax = max(O[ARM_RUN[a]]['run_wall_h'] for a in ARMS)
for i, arm in enumerate(ARMS):
    z = np.load(f'{E}/work/s7/timeline_{ARM_RUN[arm]}.npz')
    busy, cat = causes(z); t = np.arange(len(busy)) / 60.0; dt = 1 / 60
    y = top + i * (2 * hl + gl + rowgap)
    ax = ax_mm(fig, x0, y, wA, 2 * hl + gl, H); ax.set_xlim(0, tmax); ax.set_ylim(2 * hl + gl, 0); ax.axis('off')
    col = {'busy': ARM[arm], 'avoid': AVOID, 'block': BLOCK, 'pause': PAUSE}
    for li, L in enumerate(lanes(busy, cat)):
        yl = li * (hl + gl)
        for a, b, s in runs_(L):
            ax.add_patch(Rectangle((t[a], yl), (b - a) * dt, hl, color=col[s], lw=0))
        ax.add_patch(Rectangle((0, yl), t[-1] + dt, hl, fill=False, ec=EDGE, lw=LW['guide']))
    text_mm(fig, x0 - 1.5, y + hl + gl / 2, NAME[arm], H, size=FS['axis'], ha='right', va='center', color=ARM[arm])
    for a, b, lab in HET[arm]:   # bracket above the lanes
        bx = ax_mm(fig, x0, y - 2.6, wA, 2.4, H); bx.set_xlim(0, tmax); bx.set_ylim(1, 0); bx.axis('off')
        bx.plot([a, a, b, b], [0.85, 0.35, 0.35, 0.85], color=INK, lw=LW['axis'])
        bx.text(b + 0.6, 0.45, lab, fontsize=FS['label'], va='center', color=INK)
xa = ax_mm(fig, x0, top + 3 * (2 * hl + gl) + 2 * rowgap + 1.5, wA, 0.1, H); xa.set_xlim(0, tmax)
for s in ('left', 'right', 'top'): xa.spines[s].set_visible(False)
xa.set_yticks([]); xa.set_xticks(range(0, 41, 10)); xa.set_xlabel('hours from start')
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
    o = O[ARM_RUN[arm]]; idle = o['idle_gpuh']; avoid = idle['latency'] + idle['under'] + idle['parallel']
    segs = [(o['gpuh_used_cryosparc'], ARM[arm]), (avoid, AVOID), (idle['unavoid'], BLOCK), (idle['waiting'], PAUSE)]
    left = 0
    for v, c in segs:
        ax.barh(j, v, left=left, height=0.5, color=c, ec=EDGE if c in (BLOCK, PAUSE) else 'none', lw=LW['guide']); left += v
    xa_ = o['gpuh_used_cryosparc'] + avoid / 2       # number above the black (avoidable) segment
    ax.plot([xa_, xa_], [j - 0.27, j - 0.36], color=INK, lw=LW['guide'])
    ax.text(xa_, j - 0.4, f'{avoid:.1f} h avoidable', ha='center', va='bottom', fontsize=FS['label'], color=INK)
ax.set_ylim(2.4, -0.9); ax.set_yticks([]); ax.set_xlim(0, 92); ax.set_xticks([0, 25, 50, 75]); despine(ax, keep=('bottom',))
ax.set_xlabel('GPU-hours')
panel_letter(fig, 0, 6.5, 'A', H); panel_letter(fig, bx0 - 6, 6.5, 'B', H)
# ================= row 2: outcomes and cost =================
from matplotlib.colors import to_rgb
def tint(c, f=0.55): r = np.array(to_rgb(c)); return tuple(r + (1 - r) * f)
LAB = json.load(open(f'{E}/out/s8_labels_summary.json'))
PROC = json.load(open(f'{E}/out/s9_process.json'))
COST = {a: PROC[ARM_RUN[a]]['api_equiv_cost_usd'] for a in ARMS}
TOKS = {a: PROC[ARM_RUN[a]]['tokens_all_kinds_total'] for a in ARMS}
ACT = {a: O[ARM_RUN[a]]['run_active_h'] for a in ARMS}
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
c1 = ax_mm(fig, x0, y2, 40, h2, H); outcome(c1, 'jobs', 112, [0, 25, 50, 75], 'jobs')
c2 = ax_mm(fig, x0 + 48, y2, 40, h2, H); outcome(c2, 'gpuh', 70, [0, 20, 40, 60], 'GPU-hours')
for j, arm in enumerate(ARMS):
    text_mm(fig, x0 - 1.5, y2 + h2 * (j + 0.5) / 3, NAME[arm], H, size=FS['axis'], ha='right', va='center', color=ARM[arm])
# D cost
d = ax_mm(fig, 108, y2, 24, h2, H)
for j, arm in enumerate(ARMS):
    d.barh(j, COST[arm], height=0.55, color=ARM[arm], lw=0)
    d.text(COST[arm] + 1.5, j, f'${COST[arm]:.0f}\n{TOKS[arm] / 1e6:.0f} M tokens', va='center', fontsize=FS['label'], color=INK, linespacing=1.0)
d.set_ylim(2.5, -0.5); d.set_yticks([]); d.set_xlim(0, 98); d.set_xticks([0, 25, 50]); despine(d, keep=('bottom',)); d.set_xlabel('model cost (USD)')
# E cost vs active time
e = ax_mm(fig, 156, y2, 22, h2, H)
xx = np.array([0, 35])
# EXPT_1 put these labels where each line leaves the axes; that worked because its limits were 1:3
# (50 h x 150 USD). EXPT_2's are 1:2, so the $3/h and $2/h lines both exit within a hair of the top-right
# corner and their labels collide. Place each one part-way along its OWN line instead, same look, no overlap.
for r, f in ((3, 0.95), (2, 0.62), (1, 0.34)):
    e.plot(xx, r * xx, color=EDGE, lw=LW['guide'], ls=(0, (2, 2)), zorder=1)
    yt = 70 * f; xt = yt / r
    e.text(xt, yt + 1.2, f'${r}/h', fontsize=FS['label'], color='#808080', ha='right', va='bottom')
for arm in ARMS:
    e.scatter(ACT[arm], COST[arm], s=3.2 ** 2, color=ARM[arm], lw=0, zorder=3)
    # arm 3 sits just right of arm 2 at a similar cost; label it below so the two do not touch.
    if arm == 'arm3':
        e.text(ACT[arm] - 0.9, COST[arm] - 2.0, NAME[arm], fontsize=FS['label'], color=ARM[arm], ha='right', va='top')
    else:
        e.text(ACT[arm] - 0.9, COST[arm] + 1.5, NAME[arm], fontsize=FS['label'], color=ARM[arm], ha='right', va='bottom')
e.set_xlim(0, 35); e.set_ylim(0, 70); e.set_xticks([0, 10, 20, 30]); e.set_yticks([0, 25, 50]); despine(e)
e.set_xlabel('active hours'); e.set_ylabel('cost (USD)', labelpad=1)
for x, L in ((0, 'C'), (102, 'D'), (143, 'E')): panel_letter(fig, x, y2 - 9.5, L, H)
from matplotlib.colors import to_hex
TW = {to_hex(tint(ARM[a])): to_hex(tuple(0.45 * np.array(to_rgb(ARM_WHITE[a])) + 0.55 * np.array(to_rgb('#282828')))) for a in ARMS}
save_fig(fig, f'{E}/figs/compute/gpu_use', white_map={**WHITE_MAP, PAUSE: '#5A5A5A', EDGE: '#8C8C8C', **TW})
print({a: round(O[ARM_RUN[a]]['avoidable_gpuh'], 1) for a in ARMS})
