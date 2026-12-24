# EXPT_1_AG Fig. claim scorecard (Section 6): all 7 pre-registered tests for all THREE arms'
# cortistatin-14 state claims (out/section6_criteria.md, SHA-256 pre-registered before any test).
# CMYK-safe greens & blues palette (ZERO pinks, ZERO yellows!):
#   PASS = #A9DFBE (pastel sage-mint), FAIL = #B6C4D1 (cool slate-blue-grey), NR = #E2E2E2.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/figs/claims/scorecard.py
import json
from matplotlib.patches import Rectangle

E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())

PASS, FAIL, NR = '#A9DFBE', '#B6C4D1', '#E2E2E2'

LOC = json.load(open(f'{E}/out/s6_local_tests.json'))
T1B = json.load(open(f'{E}/out/s6_test1b_ctrl.json'))
CF = json.load(open(f'{E}/out/s6_confounders.json'))
T5 = json.load(open(f'{E}/out/s6_test5_repro.json'))
T6 = json.load(open(f'{E}/out/s6_crossarm.json'))
T7 = json.load(open(f'{E}/out/s6_test7_rsr.json'))

TESTS = [
    'difference vs noise & ctrl',
    'location (pocket / TM)',
    'equal particle number',
    'confounders (Cramér V)',
    'within-arm repro (ARI)',
    'cross-arm (CC & ARI)',
    'atomic model (Phenix)',
]

PCT_DIFF = {'arm1': '1.2%', 'arm2': '3.1%', 'arm3': '7.0%'}
CJOB = {'arm1': 'J945', 'arm2': 'J1044', 'arm3': 'J1100'}

def max_cross_for(arm):
    aris = []
    ccs = []
    for k, v in T6['pairs'].items():
        if arm in k:
            aris.append(v['ari_state_4way'])
    for k, v in LOC['cross_arm_diff_cc'].items():
        if k.startswith('S1_cyclic - S2_linear:') and arm in k:
            ccs.append(v['site_cc'])
    return max(aris), max(ccs, key=abs)

def build_col(arm):
    p = LOC['arms'][arm]['pairs']['S1_cyclic_vs_S2_linear']
    # Test 1
    if arm in T1B:
        t1 = T1B[arm]
        t1_res = 'pass' if t1['test1_pass'] else 'fail'
        t1_num = f"{t1['claim_S1_vs_S2_focus_rms_ratio']:.1f} vs {t1['ctrl_best_focus_rms_ratio']:.1f} ({t1['ratio_claim_over_ctrl_focus']:.2f}×)"
    else:
        t1_res = 'none'
        t1_num = f"site {p['rms_ratio']['site']:.1f} (ctrl pending)"
    # Test 2
    fpok = p['frac_gt4sd_in_pocket']
    stm = p['rms_ratio']['site'] / max(p['rms_ratio']['tm_core'], 1e-6)
    t2_pass = (fpok >= 0.50) and (stm >= 2.0)
    t2_res = 'pass' if t2_pass else 'fail'
    t2_num = f"{100 * fpok:.0f}% pocket, {stm:.1f}× TM"
    # Test 3
    t3_res, t3_num = 'pass', f"by design ({PCT_DIFF[arm]})"
    # Test 4
    cf = CF[f'{arm}_{CJOB[arm]}']
    t4_res = 'pass' if cf['test4_pass'] else 'fail'
    t4_num = f"V ≤ {cf['max_cramers_v_state']:.3f}"
    # Test 5
    r5 = T5.get(arm, {})
    med = r5.get('median_state_ari')
    if med is not None:
        t5_res = 'pass' if med >= 0.30 else 'fail'
        t5_num = f"ARI {med:.3f} (n={r5['n_reruns']})"
    else:
        t5_res, t5_num = 'none', 'pending'
    # Test 6
    mari, mcc = max_cross_for(arm)
    t6_pass = (mari >= 0.10) and (mcc >= 0.50)
    t6_res = 'pass' if t6_pass else 'fail'
    t6_num = f"ARI ≤ {mari:.3f}, CC {mcc:+.2f}"
    # Test 7
    r7 = T7[arm]
    t7_res = 'pass' if r7['test7_pass_vs_h1h2'] else 'fail'
    t7_num = f"{r7['pep_diff_A']:.2f} Å ({r7['ratio_vs_h1h2']:.2f}× err)"

    cells = [(t1_res, t1_num), (t2_res, t2_num), (t3_res, t3_num),
             (t4_res, t4_num), (t5_res, t5_num), (t6_res, t6_num), (t7_res, t7_num)]
    # Pre-registered verdict rule:
    if t1_res == 'fail' or (med is not None and med < 0.10):
        verdict = 'artifact'
    elif all(r == 'pass' for r, _ in cells):
        verdict = 'validated'
    else:
        verdict = 'ambiguous'
    return cells, verdict

COLS = [
    ('arm1', 'J945 (unreg K=10, 3.5 Å)', '4 cortistatin-14 states'),
    ('arm2', 'J1044 (unreg K=10, 3.5 Å)', '4 cortistatin-14 states'),
    ('arm3', 'J1100 (reg PCA K=6, 4.5 Å)', '4 cortistatin-14 states'),
]

apply_style()
W, H = 180, 70
fig = plt.figure(figsize=(W * MM, H * MM))
ax = ax_mm(fig, 0, 0, W, H, H)
ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
x0, cw, rh, top = 46, 42, 6.2, 11.5

for j, (arm, setname, desc) in enumerate(COLS):
    xc = x0 + j * (cw + 2) + cw / 2
    ax.text(xc, 3.2, NAME[arm] + (' (flipped)' if arm == 'arm2' else ''), ha='center', va='center', fontsize=FS['axis'], color=ARM[arm])
    ax.text(xc, 6.2, desc, ha='center', va='center', fontsize=FS['label'], color=INK)
    ax.text(xc, 9.0, setname, ha='center', va='center', fontsize=FS['label'], color='#808080')

RESULTS = [build_col(a) for a, _, _ in COLS]
for i, name in enumerate(TESTS):
    y = top + i * rh
    ax.text(1.5, y + rh / 2, f'{i + 1}  {name}', va='center', fontsize=FS['label'], color=INK)
    for j, (cdat, _) in enumerate(RESULTS):
        res, num = cdat[i]; x = x0 + j * (cw + 2)
        fc = {'pass': PASS, 'fail': FAIL}.get(res, NR)
        ax.add_patch(Rectangle((x, y + 0.4), cw, rh - 0.8, fc=fc, ec='none'))
        ax.text(x + 1.2, y + rh / 2, res if res != 'none' else '—', va='center',
                fontsize=FS['label'], color=INK, fontweight='bold')
        ax.text(x + cw - 1.2, y + rh / 2, num, va='center', ha='right', fontsize=FS['label'], color=INK)

y = top + 7 * rh + 1.5
ax.plot([1.5, x0 + 3 * cw + 4], [y - 0.6, y - 0.6], color=INK, lw=LW['axis'])
ax.text(1.5, y + 3.0, 'verdict', va='center', fontsize=FS['axis'], color=INK)
for j, (_, verdict) in enumerate(RESULTS):
    ax.text(x0 + j * (cw + 2) + cw / 2, y + 3.0, verdict, ha='center', va='center',
            fontsize=FS['axis'], fontweight='bold', color=INK)

ax.text(1.5, y + 8.0, 'Pre-registered rule (out/section6_criteria.md, SHA-256 975a7e93): validated = all 7 pass; '
                      'artifact = test 1 fails OR test 5 median ARI < 0.10; else ambiguous.',
        fontsize=FS['label'], color='#808080', va='center')
ax.text(1.5, y + 11.4, 'Test 1 shows focus-mask RMS(D)/RMS(N) of S1 vs S2 against best moved-solvent control (≥ 1.5× required). '
                       'Test 7 requires ≥ 3.0× half-map error.',
        fontsize=FS['label'], color='#808080', va='center')

save_fig(fig, f'{E}/figs/claims/scorecard',
         white_map={**WHITE_MAP, PASS: '#427557', FAIL: '#4C6173', NR: '#555555'})
for (arm, _, _), (cdat, v) in zip(COLS, RESULTS):
    print(arm, 'VERDICT:', v, '|', [(i + 1, r, n) for i, (r, n) in enumerate(cdat)])
