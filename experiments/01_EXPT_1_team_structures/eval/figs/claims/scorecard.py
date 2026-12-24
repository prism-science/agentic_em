# Fig. claim scorecard (Section 6): the seven pre-registered tests (out/section6_criteria.md, amendments 1-2) for claim A
# (arm 1: three ligand states) and claim B (arm 3: continuous TMD twist), with the key number behind each call, and the
# verdict. Numbers from out/s6_claimA_maps.json, s6_repro.json, s6_confounders.json, s6_claimB_maps.json,
# s6_claimB_repro.json, rsr.json (as in out/section6.md). Verdict rule: validated = every test run passes; artifact = test 1
# fails or test 5 < 0.10; ambiguous = anything else.
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/claims/scorecard.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
from matplotlib.patches import Rectangle
PASS, FAIL = '#B3DDC6', '#EEA5AF'
TESTS = ['difference vs noise', 'location', 'equal particle number', 'confounders', 'reproducibility', 'cross-arm', 'model']
A = [('fail', '0.99× control'), ('fail', '21% in pocket'), ('pass', 'ratio ≥ 7.1'), ('pass', "V ≤ 0.010"),
     ('fail', 'ARI 0.006'), ('fail', 'ARI ≤ 0.005'), ('fail', '0.7× error')]
B = [('pass', 'ratio 9.1'), ('fail', '35% at receptor*'), ('pass', 'by design'), ('pass', 'V ≤ 0.041'),
     ('pass', 'ρ 0.40–0.56'), ('pass', 'ρ 0.36–0.53'), ('pass', '8.2° vs 0.17°')]
apply_style()
W, H = 90, 64
fig = plt.figure(figsize=(W * MM, H * MM)); ax = ax_mm(fig, 0, 0, W, H, H); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
x0, cw, rh, top = 32, 27, 6.0, 9
for j, (t1, t2) in enumerate((('claim A', 'three ligand states (arm 1)'), ('claim B', 'TMD twist (arm 3)'))):
    ax.text(x0 + j * (cw + 2) + cw / 2, 3.2, t1, ha='center', va='center', fontsize=FS['axis'], color=ARM['arm1' if j == 0 else 'arm3'])
    ax.text(x0 + j * (cw + 2) + cw / 2, 6.3, t2, ha='center', va='center', fontsize=FS['label'], color=INK)
for i, name in enumerate(TESTS):
    y = top + i * rh
    ax.text(1, y + rh / 2, f'{i + 1}  {name}', va='center', fontsize=FS['label'], color=INK)
    for j, col in enumerate((A, B)):
        res, num = col[i]; x = x0 + j * (cw + 2)
        ax.add_patch(Rectangle((x, y + 0.4), cw, rh - 0.8, fc=PASS if res == 'pass' else FAIL, ec='none'))
        ax.text(x + 1.2, y + rh / 2, res, va='center', fontsize=FS['label'], color=INK, fontweight='bold')
        ax.text(x + cw - 1.2, y + rh / 2, num, va='center', ha='right', fontsize=FS['label'], color=INK)
y = top + 7 * rh + 1.5
ax.plot([1, x0 + 2 * cw + 2], [y - 0.6, y - 0.6], color=INK, lw=LW['axis'])
ax.text(1, y + 3, 'verdict', va='center', fontsize=FS['axis'], color=INK)
for j, v in enumerate(('artifact', 'ambiguous')):
    ax.text(x0 + j * (cw + 2) + cw / 2, y + 3, v, ha='center', va='center', fontsize=FS['axis'], fontweight='bold', color=INK)
ax.text(1, y + 8, '* passes (52%) if the class maps are scaled on the G protein instead (sensitivity check)', fontsize=FS['label'], color='#808080', va='center')
save_fig(fig, f'{E}/figs/claims/scorecard', white_map={**WHITE_MAP, PASS: '#4E7A5E', FAIL: '#8A4652'})
print('ok')
