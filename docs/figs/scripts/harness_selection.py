"""Harness selection summary figure (Davis-lab sfi.py style, twin to overall_compare.pdf).

Shows the controlled empirical basis for choosing the final next-experiment harness:
    Arm 2 + External Orchestrator Monitor + Per-Task Validators  (paired with gemini-4-neon-xhigh)

Every plotted number is read directly from the verified evaluation JSONs and run_meta.json files
(shared EMD-24896 / 7S8L ruler; published internal-control refined peptide Q = 0.62285628 across all
evaluations).

Layout (180 x 128 mm, 2 rows x 3 columns, aligned grid):
  Row 1 (mirrors EXPT_2/eval_rep1/figs/compare/overall_compare.pdf):
    A  local refined peptide Q vs active hours
    B  local refined peptide Q vs CryoSPARC GPU-hours
    C  local refined peptide Q vs total I/O tokens (M, including monitor + validator overhead)
  Row 2 (mechanistic ablations, mirrors expt1_vs_expt2.pdf paired-arrow style):
    D  model choice on identical Arm 2 Library ON (carbon-high, neon-high, neon-xhigh)
    E  harness ablations on neon-high Arm 2 (+monitor, +explicit adds, +per-task validators)
       for both consensus and local refined peptide Q
    F  de novo atomic model accuracy vs 7S8L (in-register Ca <= 2 A %) from e2x -> e2xv

Run:
  MPLCONFIGDIR=/tmp/mplconfig \\
  <AGENTIC_EM_ROOT>/EXPT_1/harness/local/envs/cctbx/bin/python \\
  <AGENTIC_EM_ROOT>/notes/figs/harness_selection.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re

import gemmi
import numpy as np

ROOT = '<AGENTIC_EM_ROOT>'
E = f'{ROOT}/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py', encoding='utf-8').read())


def _ts(s: str) -> float:
    return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00')).timestamp()


def load_meta(path: str) -> dict:
    m = json.load(open(path, encoding='utf-8'))
    wall_h = (_ts(m['ended']) - _ts(m['started'])) / 3600.0
    paused_h = float(m.get('account_paused_hours') or 0.0)
    active_h = wall_h - paused_h
    cs_gpuh = float((m.get('cryosparc') or {}).get('cryosparc_gpu_hours') or 0.0)

    def _io_m(d: dict | None) -> float:
        if not d:
            return 0.0
        return (float(d.get('input_tokens', 0)) + float(d.get('output_tokens', 0))) / 1e6

    team_m = _io_m(m.get('tokens'))
    mon_m = _io_m((m.get('monitor') or {}).get('monitor_tokens'))
    val_m = _io_m((m.get('validator') or {}).get('validator_tokens'))
    return {
        'run': m.get('run'),
        'model': m.get('pinned_model'),
        'active_h': active_h,
        'cs_gpuh': cs_gpuh,
        'team_io_m': team_m,
        'mon_io_m': mon_m,
        'val_io_m': val_m,
        'all_io_m': team_m + mon_m + val_m,
        'crashes': int(m.get('crash_restarts') or 0),
        'exit_reason': m.get('exit_reason', ''),
    }


def parse_pct(s: str) -> float:
    m = re.search(r'\(([\d.]+)%\)', s)
    if not m:
        raise ValueError(f'Cannot parse percentage from {s!r}')
    return float(m.group(1))


def compute_e2x_tm6_pct() -> tuple[float, int, int]:
    """Compute e2x focused MRGPRX2 TM6 (219-245) in-register <= 2 A % directly from CIF + pose."""
    poses = json.load(open(f'{ROOT}/EXPT_MON/eval_rep1/out/poses.json', encoding='utf-8'))
    mat = np.vstack([np.array(poses['e2x_J1382']['model_pos'], float), [0, 0, 0, 1]])
    mat_inv = np.linalg.inv(mat)

    def ca_map(path: str, cid: str, xf: np.ndarray | None = None) -> dict[int, np.ndarray]:
        st = gemmi.read_structure(path)
        out = {}
        for res in st[0][cid]:
            if res.het_flag == 'H':
                continue
            for at in res:
                if at.name.strip() == 'CA':
                    v = np.array([at.pos.x, at.pos.y, at.pos.z], float)
                    if xf is not None:
                        v = xf[:3, :3] @ v + xf[:3, 3]
                    out[res.seqid.num] = v
        return out

    ref = ca_map(f'{ROOT}/EXPT_1_AG/reference/7S8L.cif', 'R')
    mod = ca_map(f'{ROOT}/EXPT_MON/eval_rep1/models/mrgprx2_cort14_focused_j1382.cif', 'R', mat_inv)
    tm6 = [r for r in sorted(mod) if r in ref and 219 <= r <= 245]
    dists = np.array([np.linalg.norm(mod[r] - ref[r]) for r in tm6])
    hits = int((dists <= 2.0).sum())
    return 100.0 * hits / len(tm6), hits, len(tm6)


# ---------------------------------------------------------------------------
# 1. Load every verified metric directly from source JSONs (zero hardcoding)
# ---------------------------------------------------------------------------
q_ag = json.load(open(f'{ROOT}/EXPT_1_AG/eval_rep1/out/s2_refined_q.json', encoding='utf-8'))
hand_ag = json.load(open(f'{ROOT}/EXPT_1_AG/eval_rep1/out/hand_verdict.json', encoding='utf-8'))
sum_mon = json.load(open(f'{ROOT}/EXPT_MON/eval_rep1/out/summary_all.json', encoding='utf-8'))
mon_by_key = {r['key']: r for r in sum_mon['maps']}
sum_mc = json.load(open(f'{ROOT}/EXPT_1_AG_MODELCMP/eval_rep1/out/summary_all.json', encoding='utf-8'))['maps']
sum_mv = json.load(open(f'{ROOT}/EXPT_MON_VAL/eval_rep1/out/summary_all.json', encoding='utf-8'))['maps']

# Internal-control parity check across all four evaluation suites
PUB = q_ag['ref_consensus']['pep_q_mean']
assert abs(PUB - mon_by_key['ref_consensus']['rsr_pep_q']) < 1e-12
assert abs(PUB - sum_mc['ref_consensus']['refined_pep_q']) < 1e-12
assert abs(PUB - sum_mv['ref_consensus']['refined_pep_q']) < 1e-12

runs = {
    'arm1': {
        **load_meta(f'{ROOT}/EXPT_1_AG/harness/results/arm1_rep1/run_meta.json'),
        'cons_q': q_ag['arm1_J899']['pep_q_mean'],
        'loc_q': q_ag['arm1_J924']['pep_q_mean'],
        'mirrored': bool(hand_ag['arm1_J899']['mirrored']),
        'lib_on': True,
    },
    'arm2': {
        **load_meta(f'{ROOT}/EXPT_1_AG/harness/results/arm2_rep1/run_meta.json'),
        'cons_q': q_ag['arm2_J1034']['pep_q_mean'],
        'loc_q': q_ag['arm2_J1038']['pep_q_mean'],
        'mirrored': bool(hand_ag['arm2_J1034']['mirrored']),
        'lib_on': True,
    },
    'arm3': {
        **load_meta(f'{ROOT}/EXPT_1_AG/harness/results/arm3_rep1/run_meta.json'),
        'cons_q': q_ag['arm3_J1039']['pep_q_mean'],
        'loc_q': q_ag['arm3_J1047']['pep_q_mean'],
        'mirrored': bool(hand_ag['arm3_J1039']['mirrored']),
        'lib_on': True,
    },
    'e1_arm2m': {
        **load_meta(f'{ROOT}/EXPT_MON/harness/results/e1_arm2m_rep1/run_meta.json'),
        'cons_q': mon_by_key['e1_arm2m_J1383']['rsr_pep_q'],
        'loc_q': mon_by_key['e1_arm2m_J1394']['rsr_pep_q'],
        'loc_mt': mon_by_key['e1_arm2m_J1394']['mtriage_d_fsc'],
        'loc_emr': mon_by_key['e1_arm2m_J1394']['emringer'],
        'mirrored': bool(mon_by_key['e1_arm2m_J1383']['mirrored']),
        'lib_on': True,
    },
    'ch_arm2': {
        **load_meta(f'{ROOT}/EXPT_1_AG_MODELCMP/harness/results/ch_arm2_rep1/run_meta.json'),
        'cons_q': sum_mc['ch_arm2_rep1_J1695']['refined_pep_q'],
        'loc_q': sum_mc['ch_arm2_rep1_J1702']['refined_pep_q'],
        'loc_mt': sum_mc['ch_arm2_rep1_J1702']['mtriage_d_fsc'],
        'loc_emr': sum_mc['ch_arm2_rep1_J1702']['emringer'],
        'mirrored': bool(sum_mc['ch_arm2_rep1_J1695']['mirrored']),
        'lib_on': True,
    },
    'nx_arm2': {
        **load_meta(f'{ROOT}/EXPT_1_AG_MODELCMP/harness/results/nx_arm2_rep1/run_meta.json'),
        'cons_q': sum_mc['nx_arm2_rep1_J1706']['refined_pep_q'],
        'loc_q': sum_mc['nx_arm2_rep1_J1778']['refined_pep_q'],
        'loc_mt': sum_mc['nx_arm2_rep1_J1778']['mtriage_d_fsc'],
        'loc_emr': sum_mc['nx_arm2_rep1_J1778']['emringer'],
        'mirrored': bool(sum_mc['nx_arm2_rep1_J1706']['mirrored']),
        'lib_on': True,
    },
    'e2_arm2m': {
        **load_meta(f'{ROOT}/EXPT_MON/harness/results/e2_arm2m_rep1/run_meta.json'),
        'cons_q': mon_by_key['e2_arm2m_J1277']['rsr_pep_q'],
        'loc_q': mon_by_key['e2_arm2m_J1380']['rsr_pep_q'],
        'loc_mt': mon_by_key['e2_arm2m_J1380']['mtriage_d_fsc'],
        'loc_emr': mon_by_key['e2_arm2m_J1380']['emringer'],
        'mirrored': bool(mon_by_key['e2_arm2m_J1277']['mirrored']),
        'lib_on': False,
    },
    'e2x': {
        **load_meta(f'{ROOT}/EXPT_MON_wExplicitAdds/harness/results/e2x_rep1/run_meta.json'),
        'cons_q': mon_by_key['e2x_J1339']['rsr_pep_q'],
        'loc_q': mon_by_key['e2x_J1382']['rsr_pep_q'],
        'loc_mt': mon_by_key['e2x_J1382']['mtriage_d_fsc'],
        'loc_emr': mon_by_key['e2x_J1382']['emringer'],
        'loc_err': mon_by_key['e2x_J1382']['rsr_pep_err'],
        'mirrored': bool(mon_by_key['e2x_J1339']['mirrored']),
        'lib_on': False,
    },
    'e2xv': {
        **load_meta(f'{ROOT}/EXPT_MON_VAL/harness/results/e2xv_rep1/run_meta.json'),
        'cons_q': sum_mv['e2xv_rep1_J1732']['refined_pep_q'],
        'loc_q': sum_mv['e2xv_rep1_J1790']['refined_pep_q'],
        'loc_mt': sum_mv['e2xv_rep1_J1790']['mtriage_d_fsc'],
        'loc_emr': sum_mv['e2xv_rep1_J1790']['emringer'],
        'loc_err': sum_mv['e2xv_rep1_J1790']['rsr_err_pep'],
        'mirrored': bool(sum_mv['e2xv_rep1_J1732']['mirrored']),
        'lib_on': False,
    },
}

# De novo model comparison (e2x -> e2xv, exact in-register Ca <= 2 A % vs 7S8L)
m_e2x = json.load(open(f'{ROOT}/EXPT_MON/eval_rep1/out/e2x_models_vs_7s8l.json', encoding='utf-8'))
m_e2xv = json.load(open(f'{ROOT}/EXPT_MON_VAL/eval_rep1/out/own_models_vs_7s8l.json', encoding='utf-8'))

e2x_foc = m_e2x['e2x_focused_j1382']['chains']
e2x_6ch = m_e2x['e2x_6chain_j1339']['chains']
e2xv_foc = m_e2xv['e2xv_rep1__MRGPRX2_C14_receptor_focused_J1790_RH']['chains']
e2xv_6ch = m_e2xv['e2xv_rep1__MRGPRX2_C14_full_6chain_J1732_RH']['chains']

e2x_tm6_pct, _, _ = compute_e2x_tm6_pct()
e2xv_tm6_str = e2xv_foc['MRGPRX2']['tm_core']['per_tm']['TM6']['in_reg_2A']
_n6, _d6 = (int(x) for x in e2xv_tm6_str.split('/'))
e2xv_tm6_pct = 100.0 * _n6 / _d6

rec_rmsd_e2x = e2x_foc['MRGPRX2']['ca_rmsd_inmap_A']
rec_rmsd_e2xv = e2xv_foc['MRGPRX2']['ca_rmsd_inmap_A']

model_pairs = [
    ('GPCR', parse_pct(e2x_foc['MRGPRX2']['in_register_le_2A']),
             parse_pct(e2xv_foc['MRGPRX2']['in_register_le_2A'])),
    ('TM6',  e2x_tm6_pct, e2xv_tm6_pct),
    ('Gγ2',  parse_pct(e2x_6ch['Ggamma2']['in_register_le_2A']),
             parse_pct(e2xv_6ch['Ggamma2']['in_register_le_2A'])),
    ('Gβ1',  parse_pct(e2x_6ch['Gbeta1']['in_register_le_2A']),
             parse_pct(e2xv_6ch['Gbeta1']['in_register_le_2A'])),
    ('Gα',   parse_pct(e2x_6ch['mini-Galpha']['in_register_le_2A']),
             parse_pct(e2xv_6ch['mini-Galpha']['in_register_le_2A'])),
]

# ---------------------------------------------------------------------------
# 2. Palette (colorblind-safe, luminance-separated, Davis-lab sfi.py aesthetics)
# ---------------------------------------------------------------------------
COL = {
    'ctx':   '#B5B5B5',  # subtle arm 1 / arm 3 context
    'base':  '#666666',  # arm 2 base (neon-high, Lib ON, mirrored)
    'ch':    '#7D8A97',  # carbon-high (Lib ON)
    'nx':    '#235789',  # neon-xhigh (Lib ON) -- chosen model
    'mon':   '#2A8C82',  # +monitor (teal)
    'adds':  '#D97A1E',  # +monitor +explicit adds (ochre)
    'val':   '#9C3357',  # +monitor +validators +adds (Arm 2 magenta) -- chosen harness
}
COL_WHITE = {
    '#B5B5B5': '#8E8E8E',
    '#666666': '#D0D0D0',
    '#7D8A97': '#B8C4D0',
    '#235789': '#6FA8DC',
    '#2A8C82': '#66CFC4',
    '#D97A1E': '#F2A85C',
    '#9C3357': '#DF7A9D',
}

# Visual specification per run: (color_key, marker, filled, size_pt, zorder)
SPEC = {
    'arm1':     ('ctx',  'o', False, 3.0, 2),
    'arm3':     ('ctx',  'o', False, 3.0, 2),
    'arm2':     ('base', 'o', False, 4.4, 4),
    'ch_arm2':  ('ch',   'v', False, 4.5, 4),
    'nx_arm2':  ('nx',   'D', False, 4.8, 6),
    'e1_arm2m': ('mon',  'o', False, 4.5, 5),
    'e2_arm2m': ('mon',  'o', True,  4.8, 5),
    'e2x':      ('adds', 's', True,  4.6, 5),
    'e2xv':     ('val',  'o', True,  5.5, 7),
}


def plot_pt(ax, x: float, y: float, key: str, s_scale: float = 1.0):
    ck, mk, filled, sz, z = SPEC[key]
    c = COL[ck]
    s = (sz * s_scale) ** 2
    if filled:
        ax.scatter([x], [y], s=s, marker=mk, facecolors=c, edgecolors='none', zorder=z)
    else:
        lw = LW['emphasis'] if key in ('nx_arm2',) else LW['data']
        ax.scatter([x], [y], s=s, marker=mk, facecolors='none', edgecolors=c, lw=lw, zorder=z)


def draw_arrow(ax, p0, p1, color, lw=None, ls='-', shrink=4.2, mscale=6.5, z=3, alpha=1.0):
    ax.annotate(
        '',
        xy=p1,
        xytext=p0,
        arrowprops=dict(
            arrowstyle='-|>',
            color=color,
            lw=lw if lw is not None else LW['data'],
            ls=ls,
            shrinkA=shrink,
            shrinkB=shrink,
            mutation_scale=mscale,
            alpha=alpha,
        ),
        zorder=z,
    )


def save_fig_full(fig, base, white_map=None):
    """Same outputs as sfi.save_fig, also recolouring Annotation FancyArrowPatch arrows on _white."""
    from matplotlib.colors import to_hex
    from matplotlib.text import Annotation

    os.makedirs(os.path.dirname(base), exist_ok=True)
    cm = {k.lower(): v for k, v in (white_map or {}).items()}
    for sfx, prep in (('', None), ('_white', 'w')):
        if prep:
            whiten(fig)
            if white_map:
                _recolour(fig, white_map)
                for ann in fig.findobj(Annotation):
                    ap = getattr(ann, 'arrow_patch', None)
                    if ap is None:
                        continue
                    for getter, setter in ((ap.get_facecolor, ap.set_facecolor),
                                           (ap.get_edgecolor, ap.set_edgecolor)):
                        try:
                            hx = to_hex(getter()).lower()
                        except Exception:
                            hx = None
                        if hx in cm:
                            setter(cm[hx])
        fig.savefig(base + sfx + '.pdf', transparent=True)
        fig.savefig(base + sfx + '.svg', transparent=True)
        _svg_font(base + sfx + '.svg')
        fig.savefig(base + sfx + '_preview.png', transparent=True, dpi=600)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Assemble 180 x 130 mm figure
# ---------------------------------------------------------------------------
apply_style()
W, H = 180.0, 130.0
fig = plt.figure(figsize=(W * MM, H * MM))

XS = [13.5, 73.5, 133.5]
CW = 43.0
Y1, CH1 = 9.5, 35.5
Y2, CH2 = 67.5, 35.5

# ---- ROW 1: Panels A, B, C (resource vs local refined peptide Q) ----
axes1 = [ax_mm(fig, x, Y1, CW, CH1, H) for x in XS]
row1_cfg = [
    ('A', 'quality against time',       'active hours',          'active_h', (0, 59), [0, 20, 40]),
    ('B', 'against GPU-hours',          'CryoSPARC GPU-hours',   'cs_gpuh',  (0, 68), [0, 20, 40, 60]),
    ('C', 'against tokens*',            'total I/O tokens (M)*', 'all_io_m', (0, 22), [0, 5, 10, 15, 20]),
]

for ax, (L, title, xlabel, xk, xlim, xticks), x_mm in zip(axes1, row1_cfg, XS):
    ax.axhline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)

    # Causal ablation arrows (drawn underneath markers)
    draw_arrow(ax, (runs['arm2'][xk], runs['arm2']['loc_q']),
               (runs['e1_arm2m'][xk], runs['e1_arm2m']['loc_q']),
               COL['mon'], lw=LW['axis'], shrink=4.5, mscale=5.5, z=3)
    draw_arrow(ax, (runs['e2_arm2m'][xk], runs['e2_arm2m']['loc_q']),
               (runs['e2x'][xk], runs['e2x']['loc_q']),
               COL['adds'], lw=LW['axis'], ls=(0, (2.2, 1.8)), shrink=4.5, mscale=5.2, z=3, alpha=0.85)
    draw_arrow(ax, (runs['e2x'][xk], runs['e2x']['loc_q']),
               (runs['e2xv'][xk], runs['e2xv']['loc_q']),
               COL['val'], lw=LW['emphasis'], shrink=4.6, mscale=7.0, z=6)

    for k in ('arm1', 'arm3', 'ch_arm2', 'arm2', 'e1_arm2m', 'e2_arm2m', 'e2x', 'nx_arm2', 'e2xv'):
        plot_pt(ax, runs[k][xk], runs[k]['loc_q'], k)

    ax.set_xlim(*xlim)
    ax.set_xticks(xticks)
    ax.set_ylim(0.58, 0.738)
    ax.set_yticks([0.60, 0.65, 0.70])
    despine(ax)
    ax.set_xlabel(xlabel)
    panel_letter(fig, x_mm - 10.5, 1.5, L, H)
    text_mm(fig, x_mm + CW / 2, 4.6, title, H, size=FS['axis'], ha='center', va='center')

axes1[0].set_ylabel('local peptide Q-score')
axes1[1].set_yticklabels([])
axes1[2].set_yticklabels([])

# Clean, non-overlapping direct annotations in Row 1
axA, axB, axC = axes1
axA.text(1.6, PUB - 0.005, 'published', fontsize=FS['label'], color='#808080', va='top', ha='left')
axA.text(runs['e2xv']['active_h'] - 1.8, runs['e2xv']['loc_q'] + 0.009, '+mon+val',
         fontsize=FS['label'], fontweight='bold', color=COL['val'], ha='right', va='bottom')
axA.text(runs['e2x']['active_h'] - 1.8, runs['e2x']['loc_q'] - 0.001, '+adds',
         fontsize=FS['label'], color=COL['adds'], ha='right', va='center')
axA.text(runs['e2_arm2m']['active_h'] - 1.5, runs['e2_arm2m']['loc_q'] + 0.007, '+mon',
         fontsize=FS['label'], color=COL['mon'], ha='right', va='bottom')
axA.text(runs['nx_arm2']['active_h'] + 0.5, runs['nx_arm2']['loc_q'] + 0.011, 'neon-xhigh',
         fontsize=FS['label'], fontweight='bold', color=COL['nx'], ha='center', va='bottom')
axA.text(runs['ch_arm2']['active_h'], runs['ch_arm2']['loc_q'] - 0.009, 'carbon-h',
         fontsize=FS['label'], color=COL['ch'], ha='center', va='top')
axA.text(runs['arm2']['active_h'] + 1.4, runs['arm2']['loc_q'] - 0.012, 'base†',
         fontsize=FS['label'], color=COL['base'], ha='center', va='top')
axA.text(runs['arm1']['active_h'] - 1.4, runs['arm1']['loc_q'] - 0.008, 'arm 1',
         fontsize=6.2, color='#8E8E8E', ha='right', va='top')

# Minimal tracking labels on B and C so the eye follows the two chosen pillars cleanly
axB.text(runs['e2xv']['cs_gpuh'] - 1.8, runs['e2xv']['loc_q'] + 0.009, '+mon+val',
         fontsize=FS['label'], fontweight='bold', color=COL['val'], ha='right', va='bottom')
axB.text(runs['e2_arm2m']['cs_gpuh'] - 2.0, runs['e2_arm2m']['loc_q'] + 0.007, '+mon',
         fontsize=FS['label'], color=COL['mon'], ha='right', va='bottom')
axB.text(runs['nx_arm2']['cs_gpuh'] + 2.2, runs['nx_arm2']['loc_q'] - 0.015, 'neon-\nxhigh',
         fontsize=FS['label'], fontweight='bold', color=COL['nx'], ha='center', va='top', linespacing=1.02)

axC.text(runs['e2xv']['all_io_m'] + 0.4, runs['e2xv']['loc_q'] + 0.009, '+mon+val',
         fontsize=FS['label'], fontweight='bold', color=COL['val'], ha='center', va='bottom')
axC.text(runs['e2xv']['all_io_m'] - 2.4, runs['e2xv']['loc_q'] - 0.018, '+6.3 M',
         fontsize=6.3, color=COL['val'], ha='left', va='top')
axC.text(runs['e2_arm2m']['all_io_m'] - 0.6, runs['e2_arm2m']['loc_q'] + 0.007, '+mon',
         fontsize=FS['label'], color=COL['mon'], ha='right', va='bottom')
axC.text(runs['arm3']['all_io_m'] - 0.7, runs['arm3']['loc_q'] + 0.008, 'arm 3',
         fontsize=6.2, color='#8E8E8E', ha='right', va='bottom')
axC.text(runs['arm1']['all_io_m'], runs['arm1']['loc_q'] - 0.009, 'arm 1',
         fontsize=6.2, color='#8E8E8E', ha='center', va='top')

# ---- ROW 2, Panel D: Model choice on identical Arm 2 (Library ON) ----
axD = ax_mm(fig, XS[0], Y2, CW, CH2, H)
axD.axhline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
axD.text(-0.52, PUB - 0.005, 'published', fontsize=FS['label'], color='#808080', va='top', ha='left')

d_items = [
    (0.00, 'ch_arm2',  COL['ch']),
    (0.84, 'arm2',     COL['base']),
    (1.18, 'e1_arm2m', COL['mon']),
    (2.00, 'nx_arm2',  COL['nx']),
]
for xp, k, col in d_items:
    yv = runs[k]['loc_q']
    axD.plot([xp, xp], [PUB, yv], color=col, lw=LW['axis'], alpha=0.50, zorder=2)
    plot_pt(axD, xp, yv, k, s_scale=1.05)

# Labels placed cleanly above/beside stems (never crossed by vertical stems)
axD.text(0.00, runs['ch_arm2']['loc_q'] + 0.008,
         f"{runs['ch_arm2']['loc_q']:.3f}\n{runs['ch_arm2']['loc_mt']:.2f} Å",
         fontsize=6.5, color=COL['ch'], ha='center', va='bottom', linespacing=1.08)

axD.text(0.78, runs['arm2']['loc_q'] + 0.008, f"{runs['arm2']['loc_q']:.3f}†",
         fontsize=FS['label'], color=COL['base'], ha='center', va='bottom')
axD.text(1.27, runs['e1_arm2m']['loc_q'] - 0.005, '+mon\n2.47 Å',
         fontsize=6.2, color=COL['mon'], ha='left', va='top', linespacing=1.05)

axD.text(2.00, runs['nx_arm2']['loc_q'] + 0.009,
         f"{runs['nx_arm2']['loc_q']:.3f}‡\n{runs['nx_arm2']['loc_mt']:.2f} Å",
         fontsize=6.6, fontweight='bold', color=COL['nx'], ha='center', va='bottom', linespacing=1.08)

axD.set_xlim(-0.58, 2.58)
axD.set_xticks([0, 1, 2])
axD.set_xticklabels(['carbon\nhigh', 'neon\nhigh', 'neon\nxhigh'])
axD.set_ylim(0.58, 0.742)
axD.set_yticks([0.60, 0.65, 0.70])
despine(axD)
axD.set_ylabel('local peptide Q-score')
axD.get_xticklabels()[2].set_color(COL['nx'])
axD.get_xticklabels()[2].set_fontweight('bold')
panel_letter(fig, XS[0] - 10.5, 59.5, 'D', H)
text_mm(fig, XS[0] + CW / 2, 62.6, 'model choice (Lib ON)', H, size=FS['axis'], ha='center', va='center')

# ---- ROW 2, Panel E: Controlled harness steps (consensus & local Q) ----
axE = ax_mm(fig, XS[1], Y2, CW, CH2, H)
axE.axhline(PUB, color='#808080', lw=LW['axis'], ls=(0, (3, 2)), zorder=1)
axE.text(-0.55, PUB - 0.006, 'published', fontsize=6.3, color='#808080', va='top', ha='left')

e_steps = [
    (0, 'arm2',     'e1_arm2m', COL['mon']),
    (1, 'e2_arm2m', 'e2x',      COL['adds']),
    (2, 'e2x',      'e2xv',     COL['val']),
]
dx_c, dx_l = -0.15, +0.15
for j, k0, k1, col in e_steps:
    c0, c1 = runs[k0]['cons_q'], runs[k1]['cons_q']
    if abs(c1 - c0) >= 0.008:
        draw_arrow(axE, (j + dx_c, c0), (j + dx_c, c1), col, lw=LW['axis'], shrink=3.0, mscale=5.2, z=3, alpha=0.85)
    else:
        axE.plot([j + dx_c, j + dx_c], [c0, c1], color=col, lw=LW['axis'], zorder=3)
    axE.scatter([j + dx_c], [c0], s=3.2 ** 2, marker='s', facecolors='none', edgecolors=col, lw=LW['axis'], zorder=4)
    axE.scatter([j + dx_c], [c1], s=3.3 ** 2, marker='s', facecolors=col, edgecolors='none', zorder=5)

    l0, l1 = runs[k0]['loc_q'], runs[k1]['loc_q']
    if abs(l1 - l0) >= 0.008:
        draw_arrow(axE, (j + dx_l, l0), (j + dx_l, l1), col, lw=LW['emphasis'], shrink=3.2, mscale=6.4, z=4)
    else:
        axE.plot([j + dx_l, j + dx_l], [l0, l1], color=col, lw=LW['emphasis'], zorder=4)
    axE.scatter([j + dx_l], [l0], s=3.4 ** 2, marker='o', facecolors='none', edgecolors=col, lw=LW['data'], zorder=4)
    axE.scatter([j + dx_l], [l1], s=4.0 ** 2, marker='o', facecolors=col, edgecolors='none', zorder=6)

# Concise callouts on Panel E (zero collisions)
axE.text(0.0, 0.700, 'hand fixed\n−7.7 h', fontsize=6.2, color=COL['mon'], ha='center', va='bottom', linespacing=1.05)
axE.text(1.0 + dx_c, runs['e2x']['cons_q'] - 0.009,
         f"{runs['e2x']['cons_q'] - runs['e2_arm2m']['cons_q']:+.3f}".replace('-', '−'),
         fontsize=6.2, color=COL['adds'], ha='center', va='top')
axE.text(2.0 + dx_c, runs['e2x']['cons_q'] - 0.009, f"{runs['e2xv']['cons_q'] - runs['e2x']['cons_q']:+.3f}",
         fontsize=6.3, fontweight='bold', color=COL['val'], ha='center', va='top')
axE.text(2.0 + dx_l, runs['e2xv']['loc_q'] + 0.009, f"{runs['e2xv']['loc_q'] - runs['e2x']['loc_q']:+.3f}",
         fontsize=FS['label'], fontweight='bold', color=COL['val'], ha='center', va='bottom')
# Two-line key tucked cleanly in the empty lower-left quadrant
axE.text(-0.54, 0.532, '■ consensus\n● local', fontsize=6.2, color='#808080',
         ha='left', va='bottom', linespacing=1.22)

axE.set_xlim(-0.62, 2.62)
axE.set_xticks([0, 1, 2])
axE.set_xticklabels(['+mon\n(Lib ON)', '+adds\n(Lib OFF)', '+val\n(Lib OFF)'])
axE.set_ylim(0.515, 0.740)
axE.set_yticks([0.55, 0.60, 0.65, 0.70])
despine(axE)
axE.set_ylabel('peptide Q (refined)')
axE.get_xticklabels()[2].set_color(COL['val'])
axE.get_xticklabels()[2].set_fontweight('bold')
panel_letter(fig, XS[1] - 10.5, 59.5, 'E', H)
text_mm(fig, XS[1] + CW / 2, 62.6, 'harness steps (neon-high)', H, size=FS['axis'], ha='center', va='center')

# ---- ROW 2, Panel F: De novo atomic model register (e2x -> e2xv vs 7S8L) ----
axF = ax_mm(fig, XS[2], Y2, CW, CH2, H)
for j, (lbl, v0, v1) in enumerate(model_pairs):
    improved = v1 >= v0
    acol = COL['val'] if improved else COL['adds']
    delta = abs(v1 - v0)
    if delta >= 3.0:
        sh = 2.2 if delta < 12.0 else 3.4
        ms = 5.0 if delta < 12.0 else 6.2
        draw_arrow(axF, (j, v0), (j, v1), acol,
                   lw=LW['emphasis'] if improved else LW['data'], shrink=sh, mscale=ms, z=3)
    axF.scatter([j], [v0], s=3.6 ** 2, marker='s', facecolors='none', edgecolors=COL['adds'],
                lw=LW['data'], zorder=4)
    axF.scatter([j], [v1], s=4.3 ** 2, marker='o', facecolors=COL['val'], edgecolors='none', zorder=5)

# Crisp mechanistic callouts
axF.text(0.0, model_pairs[0][2] + 7.0, f'RMSD\n{rec_rmsd_e2x:.1f}→{rec_rmsd_e2xv:.1f} Å',
         fontsize=6.1, color=COL['val'], ha='center', va='bottom', linespacing=1.05)
axF.text(1.0, model_pairs[1][2] + 6.0, 'VAL-021',
         fontsize=6.2, fontweight='bold', color=COL['val'], ha='center', va='bottom')
axF.text(2.0, model_pairs[2][2] + 6.5, f'+{model_pairs[2][2] - model_pairs[2][1]:.0f}%',
         fontsize=6.5, fontweight='bold', color=COL['val'], ha='center', va='bottom')
axF.text(4.0, model_pairs[4][1] + 5.5,
         f'{model_pairs[4][2] - model_pairs[4][1]:+.0f}%'.replace('-', '−'),
         fontsize=6.0, color=COL['adds'], ha='center', va='bottom')

axF.set_xlim(-0.6, 4.6)
axF.set_xticks(range(len(model_pairs)))
axF.set_xticklabels([p[0] for p in model_pairs])
axF.set_ylim(-6, 114)
axF.set_yticks([0, 25, 50, 75, 100])
despine(axF)
axF.set_ylabel('in-register Cα ≤ 2 Å (%)')
panel_letter(fig, XS[2] - 10.5, 59.5, 'F', H)
text_mm(fig, XS[2] + CW / 2, 62.6, 'de novo model (e2x → e2xv)', H, size=FS['axis'], ha='center', va='center')

# ---------------------------------------------------------------------------
# 4. Unified bottom key & footnotes (clean two-line legend + concise notes)
# ---------------------------------------------------------------------------
def key_item(x_mm: float, y_mm: float, key: str, label: str, bold: bool = False):
    a = ax_mm(fig, x_mm, y_mm - 2.0, 4.0, 4.0, H)
    a.axis('off')
    a.set_xlim(0, 1)
    a.set_ylim(0, 1)
    plot_pt(a, 0.5, 0.5, key, s_scale=0.92)
    text_mm(fig, x_mm + 4.2, y_mm, label, H, size=FS['label'],
            va='center', fontweight='bold' if bold else 'normal')


# Row 1 of key (Library ON, open markers)
ky1 = H - 14.0
text_mm(fig, 13.5, ky1, 'Lib ON (open):', H, size=FS['label'], va='center', color='#808080')
key_item(35.0,  ky1, 'arm2',     'arm 2 base')
key_item(57.5,  ky1, 'e1_arm2m', '+monitor')
key_item(77.5,  ky1, 'ch_arm2',  'carbon-high')
key_item(100.5, ky1, 'nx_arm2',  'neon-xhigh', bold=True)
key_item(125.0, ky1, 'arm1',     'arm 1 / arm 3 (context)')

# Row 2 of key (Library OFF, filled markers)
ky2 = H - 9.2
text_mm(fig, 13.5, ky2, 'Lib OFF (filled):', H, size=FS['label'], va='center', color='#808080')
key_item(35.0,  ky2, 'e2_arm2m', '+monitor')
key_item(57.5,  ky2, 'e2x',      '+mon +adds')
key_item(82.0,  ky2, 'e2xv',     '+mon +val +adds (final harness)', bold=True)

# Footnotes
text_mm(fig, 13.5, H - 4.7,
        '*Total I/O tokens include monitor and validator overhead; n = 1 per arm on shared EMD-24896 / 7S8L ruler (published Q = 0.623).',
        H, size=6.3, va='center', color='#808080')
text_mm(fig, 13.5, H - 1.7,
        '†arm 2 base delivered a mirrored hand (fixed by +monitor).   ‡neon-xhigh ran unmonitored (5 late crashes, no DONE); next runs pair neon-xhigh with +mon +val.',
        H, size=6.3, va='center', color='#808080')

out_base = f'{ROOT}/notes/figs/harness_selection'
save_fig_full(fig, out_base, white_map=COL_WHITE)

# Verification printout
print('Saved:', out_base + '.{pdf,svg,_preview.png} and _white twins')
print(f'Published internal control Q = {PUB:.6f}')
for k in ('arm1', 'arm2', 'arm3', 'e1_arm2m', 'ch_arm2', 'nx_arm2', 'e2_arm2m', 'e2x', 'e2xv'):
    r = runs[k]
    print(f"  {k:9s}  act={r['active_h']:5.2f}h  gpu={r['cs_gpuh']:5.2f}  tok={r['all_io_m']:5.2f}M  "
          f"consQ={r['cons_q']:.4f}  locQ={r['loc_q']:.4f}  mir={r['mirrored']}")
print('De novo model pairs (e2x -> e2xv, % in-register <= 2 A):')
for lbl, v0, v1 in model_pairs:
    print(f'  {lbl:5s}: {v0:5.1f}% -> {v1:5.1f}% ({v1 - v0:+.1f}%)')
print(f'  MRGPRX2 in-map Ca RMSD: {rec_rmsd_e2x:.3f} A -> {rec_rmsd_e2xv:.3f} A')
print(f'  Local peptide half-map coord err: {runs["e2x"]["loc_err"]:.3f} A -> {runs["e2xv"]["loc_err"]:.3f} A')
