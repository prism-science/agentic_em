# EXPT_2 Fig. claim scorecard (Section 6): the pre-registered tests for all THREE arms' positive claims,
# with the key number behind each call, and the verdict.
# Numbers: out/s6_t1_claimB.json (arm1/arm2 tests 1-2), out/s6_t1_rep3.json (arm3 tests 1-2),
# out/s6_confounders.json (test 4), out/s6_repro_claimB.json + out/s6_repro_rep3.json (test 5).
# Criteria: out/section6_criteria.md (+ arm3 amendments 1-2). Verdict rule: validated = every test run
# passes; ARTIFACT = test 1 fails OR test 5 < 0.10; ambiguous = anything else.
# EXPT_2 differences from EXPT_1's version: three claims, not two; arm3 is scored on the claim-A set
# (its claim is claim-A-shaped) and so is the only arm with a selection-bias control; test 6 is not
# scored for any arm (J912 still running) and test 7 only for arm3.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/claims/scorecard.py
import json
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
from matplotlib.patches import Rectangle
PASS, FAIL, NR = '#B3DDC6', '#EEA5AF', '#E2E2E2'
T1B = json.load(open(f'{E}/out/s6_t1_claimB.json'))
T6 = json.load(open(f'{E}/out/s6_t6_claimB.json'))
T6A = json.load(open(f'{E}/out/s6_t6_rep3.json'))
T1A = json.load(open(f'{E}/out/s6_t1_rep3.json'))
CF = json.load(open(f'{E}/out/s6_confounders.json'))
R5B = json.load(open(f'{E}/out/s6_repro_claimB.json'))
R5A = json.load(open(f'{E}/out/s6_repro_rep3.json'))

TESTS = ['difference vs noise', 'location', 'equal particle number', 'confounders',
         'reproducibility', 'cross-arm', 'model']
def col(arm):
    if arm == 'arm3':
        v = T1A['verdict_inputs']; t2 = T1A['claim']['test2']
        return [('pass', f"{v['claim_outer_rms_ratio']:.1f} vs ctrl {v['control_best_outer_rms_ratio']:.2f}"),
                ('fail', f"{t2['outer_over_tmcore']:.2f}× TM core"),
                ('pass', 'by design (3.8%)'),
                ('pass', f"V ≤ {max(x['cramers_v'] for k, x in CF['arm3_rep3_J745'].items() if not k.startswith('_')):.3f}"),
                ('fail', f"ARI {R5A['_verdict']['median_ari_pooled_scored']:.3f}"),
                ('fail', 'CC ' + ' / '.join(f"{T6A[a]['region_cc']:+.2f}" for a in ('arm1', 'arm2'))),
                ('none', 'not run')]
    d = T1B[arm]; r = d['region']; k = {'arm1': 'arm1_J472', 'arm2': 'arm2_J552'}[arm]
    return [('pass', f"{d['rms_ratio'][r]:.2f} (TM core {d['rms_ratio']['tm_core']:.2f})"),
            ('fail', f"{100 * d['test2']['frac_near_region_atoms']:.0f}% at region"),
            ('pass', 'by design'),
            ('pass', f"V ≤ {max(x['cramers_v'] for kk, x in CF[k].items() if not kk.startswith('_')):.3f}"),
            ('fail', f"ρ {R5B[arm]['median_rho']:+.3f}"),
            ('pass' if T6[arm]['test6_pass'] else 'fail',
             'axis ' + ' / '.join(f"{t['axis_angle_deg']:.0f}°" for t in T6[arm]['targets'].values())),
            ('none', 'not run')]

COLS = [('arm1', 'claim B set', 'intracellular motion'),
        ('arm2', 'claim B set', 'ECL / vestibule motion'),
        ('arm3', 'claim A set', 'pocket sub-states')]
apply_style()
W, H = 150, 68
fig = plt.figure(figsize=(W * MM, H * MM)); ax = ax_mm(fig, 0, 0, W, H, H)
ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
x0, cw, rh, top = 40, 34, 6.0, 11
for j, (arm, setname, desc) in enumerate(COLS):
    xc = x0 + j * (cw + 2) + cw / 2
    ax.text(xc, 3.2, NAME[arm], ha='center', va='center', fontsize=FS['axis'], color=ARM[arm])
    ax.text(xc, 6.1, desc, ha='center', va='center', fontsize=FS['label'], color=INK)
    ax.text(xc, 8.8, setname, ha='center', va='center', fontsize=FS['label'], color='#808080')
DATA = [col(a) for a, _, _ in COLS]
for i, name in enumerate(TESTS):
    y = top + i * rh
    ax.text(1, y + rh / 2, f'{i + 1}  {name}', va='center', fontsize=FS['label'], color=INK)
    for j, cdat in enumerate(DATA):
        res, num = cdat[i]; x = x0 + j * (cw + 2)
        fc = {'pass': PASS, 'fail': FAIL}.get(res, NR)
        ax.add_patch(Rectangle((x, y + 0.4), cw, rh - 0.8, fc=fc, ec='none'))
        ax.text(x + 1.2, y + rh / 2, res if res != 'none' else '—', va='center',
                fontsize=FS['label'], color=INK, fontweight='bold')
        ax.text(x + cw - 1.2, y + rh / 2, num, va='center', ha='right', fontsize=FS['label'], color=INK)
y = top + 7 * rh + 1.5
ax.plot([1, x0 + 3 * cw + 4], [y - 0.6, y - 0.6], color=INK, lw=LW['axis'])
ax.text(1, y + 3, 'verdict', va='center', fontsize=FS['axis'], color=INK)
for j, (arm, _, _) in enumerate(COLS):
    ax.text(x0 + j * (cw + 2) + cw / 2, y + 3, 'artifact', ha='center', va='center',
            fontsize=FS['axis'], fontweight='bold', color=INK)
ax.text(1, y + 8, 'Artifact rule: test 1 fails, OR test 5 median ρ / ARI < 0.10. '
                  'Only arm 3 had a selection-bias control (claim B never specified one).',
        fontsize=FS['label'], color='#808080', va='center')
ax.text(1, y + 11.5, 'arm 3\'s criteria were amended after its run finished and are NOT blind; '
                     'arm 1\'s and arm 2\'s are.', fontsize=FS['label'], color='#808080', va='center')
save_fig(fig, f'{E}/figs/claims/scorecard',
         white_map={**WHITE_MAP, PASS: '#4E7A5E', FAIL: '#8A4652', NR: '#555555'})
print('ok')
