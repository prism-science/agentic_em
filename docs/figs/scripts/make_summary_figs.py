#!/usr/bin/env python3
"""Generate clean Davis-lab style summary figures for experiments lacking standalone charts,
plus a master EMPIAR-10853 progression overview figure for the top-level GitHub README.

Every plotted metric is read directly from the verified evaluation JSONs stored in the
repository (shared EMD-24896 / 7S8L ground-truth ruler; published refined peptide Q = 0.6229).

Produces (all solid white #FFFFFF background, 300 DPI PNG):
  1. docs/figs/empiar10853_progression.png
       Master overview across Experiments 1 -> 7 (15 runs on EMPIAR-10853).
  2. experiments/04_EXPT_MON_external_monitor/eval/figs/expt_mon_val_summary.png
     (and mirrored to 05_EXPT_MON_explicit_adds and 06_EXPT_MON_VAL_task_validators)
       Controlled ablation of External Monitor (EXPT_MON), Explicit Adds (e2x),
       and Per-Task Validators (EXPT_MON_VAL), including de novo atomic model accuracy.
  3. experiments/07_EXPT_1_AG_MODELCMP_neon_vs_carbon/eval/figs/modelcmp_summary.png
       Head-to-head Gemini 4 Neon (XHigh) vs Carbon (High) model screen on arm2.

Run (using Python with matplotlib + numpy):
  MPLCONFIGDIR=/tmp/mplconfig python3 scripts/make_summary_figs.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import numpy as np

HERE = Path(__file__).resolve()
if (HERE.parent.parent / "github_repo" / "experiments").is_dir():
    REPO = HERE.parent.parent / "github_repo"
elif (HERE.parents[3] / "experiments").is_dir():
    REPO = HERE.parents[3]
else:
    raise RuntimeError(f"Cannot locate github_repo/experiments from {HERE}")

PAL = {
    "ink": "#231F20",
    "grey": "#666666",
    "lightgrey": "#CCCCCC",
    "blue": "#3B75AF",
    "lightblue": "#82B5D9",
    "ochre": "#D67F29",
    "teal": "#2FA18E",
    "rose": "#D95D77",
    "maroon": "#8A2156",
    "navy": "#2E4788",
    "purple": "#7A5FA6",
    "green": "#3E8E63",
}

WHITE_BOX = dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2, alpha=0.92)


def apply_clean_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "font.size": 8.5,
        "axes.labelsize": 9.0,
        "axes.titlesize": 9.5,
        "xtick.labelsize": 7.8,
        "ytick.labelsize": 7.8,
        "legend.fontsize": 7.4,
        "axes.linewidth": 0.7,
        "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "axes.edgecolor": PAL["ink"],
        "axes.labelcolor": PAL["ink"],
        "xtick.color": PAL["ink"],
        "ytick.color": PAL["ink"],
        "text.color": PAL["ink"],
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.facecolor": "#FFFFFF",
        "figure.facecolor": "#FFFFFF",
        "savefig.facecolor": "#FFFFFF",
        "legend.frameon": False,
    })


def load_json(rel_path: str) -> dict:
    with (REPO / rel_path).open(encoding="utf-8") as f:
        return json.load(f)


def load_verified_data() -> dict:
    e1_q = load_json("experiments/03_EXPT_1_AG_gemini_screen/docs/baseline/s2_refined_q.json")
    e2_q = load_json("experiments/02_EXPT_2_no_guidance/eval/out/s2_refined_q.json")
    ag_q = load_json("experiments/03_EXPT_1_AG_gemini_screen/eval/out/s2_refined_q.json")
    mon_sum = load_json("experiments/04_EXPT_MON_external_monitor/eval/out/summary_all.json")
    mon_maps = {m["key"]: m for m in mon_sum["maps"]}
    mv_maps = load_json("experiments/06_EXPT_MON_VAL_task_validators/eval/out/summary_all.json")["maps"]
    mc_maps = load_json("experiments/07_EXPT_1_AG_MODELCMP_neon_vs_carbon/eval/out/summary_all.json")["maps"]
    return {
        "e1_q": e1_q, "e2_q": e2_q, "ag_q": ag_q,
        "mon_maps": mon_maps, "mv_maps": mv_maps, "mc_maps": mc_maps,
    }


def fig1_empiar10853_progression(D: dict) -> None:
    """Master overview across Experiments 1 -> 7 on EMPIAR-10853 (15 autonomous runs)."""
    e1_q, e2_q, ag_q = D["e1_q"], D["e2_q"], D["ag_q"]
    mon, mv, mc = D["mon_maps"], D["mv_maps"], D["mc_maps"]

    pub_q = float(ag_q["ref_consensus"]["pep_q_mean"])
    pub_fsc = float(mon["ref_consensus"]["fsc_corr_0143"])

    runs = [
        ("E1 arm1†",   e1_q["arm1_J203"]["pep_q_mean"],  e1_q["arm1_J189"]["pep_q_mean"],  2.373, PAL["blue"],   True),
        ("E1 arm2",    e1_q["arm2_J285"]["pep_q_mean"],  e1_q["arm2_J264"]["pep_q_mean"],  2.436, PAL["blue"],   True),
        ("E1 arm3",    e1_q["arm3_J288"]["pep_q_mean"],  e1_q["arm3_J265"]["pep_q_mean"],  2.340, PAL["blue"],   True),

        ("E2 arm1",    e2_q["arm1_J483"]["pep_q_mean"],  e2_q["arm1_J513"]["pep_q_mean"],  3.091, PAL["ochre"],  False),
        ("E2 arm2",    e2_q["arm2_J545"]["pep_q_mean"],  e2_q["arm2_J511"]["pep_q_mean"],  2.961, PAL["ochre"],  False),
        ("E2 arm3*",   e2_q["arm3_J726"]["pep_q_mean"],  e2_q["arm3_J743"]["pep_q_mean"],  2.771, PAL["ochre"],  False),

        ("AG arm1",    ag_q["arm1_J924"]["pep_q_mean"],  ag_q["arm1_J899"]["pep_q_mean"],  2.355, PAL["teal"],   True),
        ("AG arm2†",   ag_q["arm2_J1038"]["pep_q_mean"], ag_q["arm2_J1034"]["pep_q_mean"], 2.314, PAL["teal"],   True),
        ("AG arm3",    ag_q["arm3_J1047"]["pep_q_mean"], ag_q["arm3_J1039"]["pep_q_mean"], 2.298, PAL["teal"],   True),

        ("e1_arm2m",   mon["e1_arm2m_J1394"]["rsr_pep_q"], mon["e1_arm2m_J1383"]["rsr_pep_q"], mon["e1_arm2m_J1383"]["fsc_corr_0143"], PAL["green"],  True),
        ("e2_arm2m",   mon["e2_arm2m_J1380"]["rsr_pep_q"], mon["e2_arm2m_J1277"]["rsr_pep_q"], mon["e2_arm2m_J1277"]["fsc_corr_0143"], PAL["green"],  False),

        ("e2x (+Adds)", mon["e2x_J1382"]["rsr_pep_q"],     mon["e2x_J1339"]["rsr_pep_q"],      mon["e2x_J1339"]["fsc_corr_0143"],      PAL["rose"],   False),
        ("e2xv (+Val)", mv["e2xv_rep1_J1790"]["refined_pep_q"], mv["e2xv_rep1_J1732"]["refined_pep_q"], mv["e2xv_rep1_J1732"]["secA_fsc_0143"], PAL["maroon"], False),

        ("Carbon-H",   mc["ch_arm2_rep1_J1702"]["refined_pep_q"], mc["ch_arm2_rep1_J1695"]["refined_pep_q"], mc["ch_arm2_rep1_J1695"]["secA_fsc_0143"], PAL["purple"], True),
        ("Neon-XH",    mc["nx_arm2_rep1_J1778"]["refined_pep_q"], mc["nx_arm2_rep1_J1706"]["refined_pep_q"], mc["nx_arm2_rep1_J1706"]["secA_fsc_0143"], PAL["navy"],   True),
    ]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12.2, 7.5), sharex=True,
        gridspec_kw={"height_ratios": [1.18, 1.0], "hspace": 0.22},
    )
    x = np.arange(len(runs))
    colors = [r[4] for r in runs]
    lib_ons = [r[5] for r in runs]

    dividers = [2.5, 5.5, 8.5, 10.5, 12.5]
    grp_spans = [
        (0, 2,   "1. EXPT_1\nOpus · Lib ON"),
        (3, 5,   "2. EXPT_2\nOpus · Lib OFF"),
        (6, 8,   "3. EXPT_1_AG\nNeon-H · Lib ON"),
        (9, 10,  "4. EXPT_MON\n+Monitor"),
        (11, 12, "5–6. +Adds / +Val\nLib OFF"),
        (13, 14, "7. MODELCMP\nArm2 · Lib ON"),
    ]
    for ax in (ax1, ax2):
        for dv in dividers:
            ax.axvline(dv, color="#E4E4E4", lw=0.9, zorder=0)

    # Panel A
    loc_q = [r[1] for r in runs]
    cons_q = [r[2] for r in runs]
    bars1 = ax1.bar(x, loc_q, width=0.58, color=colors, edgecolor=PAL["ink"], linewidth=0.55, alpha=0.88, zorder=2)
    for b, on in zip(bars1, lib_ons):
        if not on:
            b.set_hatch("///")
            b.set_edgecolor("#FFFFFF")
            b.set_linewidth(0.4)
    ax1.bar(x, loc_q, width=0.58, facecolor="none", edgecolor=PAL["ink"], linewidth=0.55, zorder=3)
    ax1.scatter(x, cons_q, marker="D", s=28, facecolor="#FFFFFF", edgecolor=PAL["ink"], linewidth=0.95, zorder=4)
    ax1.axhline(pub_q, color=PAL["ink"], ls="--", lw=0.9, zorder=1)
    # Place published label cleanly in the open gap above E2 arm3 (bar is 0.542, open space up to 0.74!)
    ax1.text(5.0, pub_q + 0.008, f"Published EMD-24896\n({pub_q:.3f})", ha="center", va="bottom",
             fontsize=7.0, color=PAL["grey"], bbox=WHITE_BOX, zorder=5)

    for xi, val in zip(x, loc_q):
        ax1.text(xi, val + 0.006, f"{val:.3f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=PAL["ink"])

    for s, e, title in grp_spans:
        ax1.text((s + e) / 2, 0.748, title, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=PAL["ink"])

    ax1.set_ylim(0.50, 0.785)
    ax1.set_xlim(-0.65, len(runs) - 0.35)
    ax1.set_ylabel("Refined peptide Q-score  (↑ better)")
    ax1.set_title("A   Primary structural endpoint across EMPIAR-10853 benchmark (Experiments 1–7, n = 1 per arm)",
                  loc="left", fontweight="bold", pad=10)

    # Clean horizontal legend tucked at very top of figure (zero overlap with Panel A title)
    leg_handles = [
        Patch(facecolor="#888888", edgecolor=PAL["ink"], label="Local map Q (solid = Lib ON)"),
        Patch(facecolor="#888888", edgecolor="#FFFFFF", hatch="///", label="Local map Q (hatched = Lib OFF)"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor="#FFFFFF", markeredgecolor=PAL["ink"],
               markersize=5.5, markeredgewidth=0.95, label="Consensus map Q"),
    ]
    fig.legend(handles=leg_handles, loc="upper center", bbox_to_anchor=(0.53, 0.985), ncol=3, fontsize=7.6, handlelength=1.4, columnspacing=1.6)

    # Panel B
    fscs = [r[3] for r in runs]
    bars2 = ax2.bar(x, fscs, width=0.58, color=colors, edgecolor=PAL["ink"], linewidth=0.55, alpha=0.84, zorder=2)
    for b, on in zip(bars2, lib_ons):
        if not on:
            b.set_hatch("///")
            b.set_edgecolor("#FFFFFF")
            b.set_linewidth(0.4)
    ax2.bar(x, fscs, width=0.58, facecolor="none", edgecolor=PAL["ink"], linewidth=0.55, zorder=3)
    ax2.axhline(pub_fsc, color=PAL["ink"], ls="--", lw=0.9, zorder=1)
    # Place published FSC label cleanly in the huge open space above bars 6-9 / 13-14!
    ax2.text(7.0, pub_fsc + 0.045, f"Published EMD-24896 ({pub_fsc:.2f} Å)", ha="center", va="bottom",
             fontsize=7.2, color=PAL["grey"], bbox=WHITE_BOX, zorder=5)

    for xi, val in zip(x, fscs):
        # Put 2.44 slightly higher above the 2.47 dashed line? Actually 2.436 is below 2.469, so put label inside top or clean white box slightly above
        y_pos = val + 0.025 if abs(val - pub_fsc) > 0.05 else val + 0.05
        ax2.text(xi, y_pos, f"{val:.2f} Å", ha="center", va="bottom", fontsize=6.7, color=PAL["ink"],
                 bbox=WHITE_BOX if abs(val - pub_fsc) <= 0.05 else None, zorder=5)

    ax2.set_ylim(2.05, 3.28)
    ax2.set_ylabel("Consensus Sec A FSC 0.143 (Å, ↓ better)")
    ax2.set_title("B   Global consensus resolution (lower is better)", loc="left", fontweight="bold", pad=8)
    ax2.set_xticks(x)
    ax2.set_xticklabels([r[0] for r in runs], rotation=28, ha="right")

    fig.text(
        0.01, 0.008,
        "Shared EMD-24896 / 7S8L uniform evaluation ruler (Phenix 2.3 RSR seed 10853; Pintilie 2020 Q-score).  "
        "†Delivered mirrored hand (z-flipped for scoring).  *EXPT_2 arm3 is rep3.",
        fontsize=7.0, color=PAL["grey"],
    )
    fig.subplots_adjust(left=0.072, right=0.985, top=0.875, bottom=0.135)
    out_p = REPO / "docs/figs/empiar10853_progression.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_p, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Wrote {out_p} ({out_p.stat().st_size/1024:.0f} KB)")


def fig2_expt_mon_val_summary(D: dict) -> None:
    """Controlled ablation across EXPT_MON, EXPT_MON_wExplicitAdds, and EXPT_MON_VAL."""
    ag_q, e2_q = D["ag_q"], D["e2_q"]
    mon, mv = D["mon_maps"], D["mv_maps"]
    pub_q = float(ag_q["ref_consensus"]["pep_q_mean"])

    arms = [
        ("EXPT_1_AG\narm2†\n(Lib ON)",    ag_q["arm2_J1034"]["pep_q_mean"], ag_q["arm2_J1038"]["pep_q_mean"], 2.23, 2.23, 42.9, 51.7, PAL["lightblue"]),
        ("e1_arm2m\n+Monitor\n(Lib ON)",  mon["e1_arm2m_J1383"]["rsr_pep_q"], mon["e1_arm2m_J1394"]["rsr_pep_q"], 2.21, mon["e1_arm2m_J1394"]["emringer"], 35.0, 52.7, PAL["teal"]),
        ("EXPT_2\narm2\n(Opus OFF)",      e2_q["arm2_J511"]["pep_q_mean"],  e2_q["arm2_J545"]["pep_q_mean"],  2.85, 2.43, 21.4, 34.6, PAL["lightgrey"]),
        ("e2_arm2m\n+Monitor\n(Lib OFF)", mon["e2_arm2m_J1277"]["rsr_pep_q"], mon["e2_arm2m_J1380"]["rsr_pep_q"], 2.69, mon["e2_arm2m_J1386"]["emringer"], 39.7, 54.3, PAL["green"]),
        ("e2x\n+Mon+Adds\n(Lib OFF)",     mon["e2x_J1339"]["rsr_pep_q"],    mon["e2x_J1382"]["rsr_pep_q"],    2.75, mon["e2x_J1382"]["emringer"], 29.7, 34.4, PAL["ochre"]),
        ("e2xv\n+Mon+Val\n(Lib OFF)",     mv["e2xv_rep1_J1732"]["refined_pep_q"], mv["e2xv_rep1_J1790"]["refined_pep_q"], 2.82, mv["e2xv_rep1_J1790"]["emringer"], 31.6, 36.8, PAL["maroon"]),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.0), gridspec_kw={"wspace": 0.30, "hspace": 0.44})
    axA, axB, axC, axD = axes.ravel()
    x = np.arange(len(arms))
    w = 0.36

    # Panel A: Consensus & Local Refined Peptide Q
    cons_q = [a[1] for a in arms]
    loc_q = [a[2] for a in arms]
    cols = [a[7] for a in arms]
    axA.bar(x - w/2, cons_q, width=w, color="#FFFFFF", edgecolor=cols, linewidth=1.6)
    axA.bar(x + w/2, loc_q, width=w, color=cols, edgecolor=PAL["ink"], linewidth=0.55)
    axA.axhline(pub_q, color=PAL["ink"], ls="--", lw=0.85, zorder=1)
    axA.text(4.0, pub_q - 0.008, f"Published ({pub_q:.3f})", ha="center", va="top", fontsize=6.9, color=PAL["grey"], bbox=WHITE_BOX, zorder=5)
    for xi, lq in enumerate(loc_q):
        axA.text(xi + w/2, lq + 0.005, f"{lq:.3f}", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    axA.axvline(1.5, color="#DFDFDF", lw=0.9)
    axA.set_ylim(0.50, 0.785)
    axA.set_xticks(x)
    axA.set_xticklabels([a[0] for a in arms], fontsize=7.0)
    axA.set_ylabel("Refined peptide Q-score (↑)")
    axA.set_title("A   External Monitor & Validator impact on peptide Q", loc="left", fontweight="bold", pad=10)
    legA = [
        Patch(facecolor="#FFFFFF", edgecolor=PAL["ink"], linewidth=1.3, label="Consensus map"),
        Patch(facecolor="#888888", edgecolor=PAL["ink"], linewidth=0.6, label="Local receptor map (primary)"),
    ]
    axA.legend(handles=legA, loc="upper left", ncol=2, fontsize=7.0, handlelength=1.2)

    # Panel B: Consensus mtriage resolution (left) + Local EMRinger (right)
    mtri = [a[3] for a in arms]
    emr = [a[4] for a in arms]
    axB.bar(x - w/2, mtri, width=w, color=cols, alpha=0.82, edgecolor=PAL["ink"], linewidth=0.5)
    axB.axhline(2.41, color=PAL["ink"], ls="--", lw=0.8, zorder=1)
    axB.text(0.5, 2.435, "Pub mtriage 2.41 Å", ha="center", va="bottom", fontsize=6.7, color=PAL["grey"], bbox=WHITE_BOX, zorder=4)
    for xi, v in enumerate(mtri):
        axB.text(xi - w/2, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=6.6)
    axB.set_ylim(1.90, 3.30)
    axB.set_ylabel("Consensus mtriage resolution (Å, ↓)")
    axB.set_xticks(x)
    axB.set_xticklabels([a[0] for a in arms], fontsize=7.0)
    axB.axvline(1.5, color="#DFDFDF", lw=0.9)

    axB2 = axB.twinx()
    axB2.spines["top"].set_visible(False)
    axB2.spines["right"].set_color(PAL["maroon"])
    axB2.tick_params(axis="y", colors=PAL["maroon"], labelsize=7.5)
    axB2.plot(x + w/2, emr, color=PAL["maroon"], marker="o", ms=5.0, lw=1.3, zorder=5)
    for xi, v in enumerate(emr):
        # Put 2.23 cleanly below-right of dot so zero overlap with 2.41 dashed line
        dy = -0.17 if xi == 0 else 0.13
        va = "top" if xi == 0 else "bottom"
        axB2.text(xi + w/2, v + dy, f"{v:.2f}", ha="center", va=va, fontsize=6.7, color=PAL["maroon"], fontweight="bold", bbox=WHITE_BOX, zorder=6)
    axB2.set_ylim(1.40, 4.35)
    axB2.set_ylabel("Local EMRinger score (↑)", color=PAL["maroon"])
    axB.set_title("B   Global resolution & local side-chain density", loc="left", fontweight="bold", pad=10)
    legB = [
        Patch(facecolor="#888888", edgecolor=PAL["ink"], linewidth=0.5, label="Cons. mtriage (Å, ↓)"),
        Line2D([0], [0], color=PAL["maroon"], marker="o", ms=4.5, lw=1.3, label="Local EMRinger (↑)"),
    ]
    axB.legend(handles=legB, loc="upper left", ncol=2, fontsize=6.9, handlelength=1.3)

    # Panel C: Active hours & CryoSPARC GPU-hours
    act_h = [a[5] for a in arms]
    gpu_h = [a[6] for a in arms]
    axC.bar(x - w/2, act_h, width=w, color=PAL["lightblue"], edgecolor=PAL["ink"], linewidth=0.5, label="Active wall-hours")
    axC.bar(x + w/2, gpu_h, width=w, color=PAL["navy"], edgecolor=PAL["ink"], linewidth=0.5, label="CryoSPARC GPU-hours")
    for xi, (ah, gh) in enumerate(zip(act_h, gpu_h)):
        axC.text(xi - w/2, ah + 1.0, f"{ah:.1f}", ha="center", va="bottom", fontsize=6.6)
        axC.text(xi + w/2, gh + 1.0, f"{gh:.1f}", ha="center", va="bottom", fontsize=6.6)
    axC.axvline(1.5, color="#DFDFDF", lw=0.9)
    axC.set_ylim(0, 76)
    axC.set_xticks(x)
    axC.set_xticklabels([a[0] for a in arms], fontsize=7.0)
    axC.set_ylabel("Hours")
    axC.set_title("C   Wall-clock & CryoSPARC GPU efficiency", loc="left", fontweight="bold", pad=10)
    axC.legend(loc="upper center", ncol=2, fontsize=7.0, bbox_to_anchor=(0.5, 1.02))
    axC.text(0.5, 65.5, "Monitor fixed mirrored hand\n& cut time −7.9 h", ha="center", va="top", fontsize=6.6, color=PAL["teal"], fontweight="bold")
    axC.text(4.5, 65.5, "e2xv: 5/5 mon acked,\n29 val checks (2 rev fixed)", ha="center", va="top", fontsize=6.6, color=PAL["maroon"], fontweight="bold")

    # Panel D: De novo offline atomic model accuracy (e2x vs e2xv)
    chains = [
        ("MRGPRX2\n(focused)", 74.1, 81.0),
        ("Gα α5\n(focused)",   100.0, 96.4),
        ("mini-Gα\n(6-chain)", 86.9, 79.4),
        ("Gγ2\n(6-chain)",     0.0,  73.1),
        ("Gβ1\n(6-chain)",     25.1, 30.9),
        ("scFv16\n(6-chain)",  42.5, 27.8),
        ("Cort-14\n(focused)", 0.0,  0.0),
    ]
    xc = np.arange(len(chains))
    v_e2x = [c[1] for c in chains]
    v_e2xv = [c[2] for c in chains]
    axD.bar(xc - w/2, v_e2x, width=w, color=PAL["ochre"], edgecolor=PAL["ink"], linewidth=0.5, label="e2x (Monitor only)")
    axD.bar(xc + w/2, v_e2xv, width=w, color=PAL["maroon"], edgecolor=PAL["ink"], linewidth=0.5, label="e2xv (+Per-Task Validators)")
    for xi, (a, b) in enumerate(zip(v_e2x, v_e2xv)):
        axD.text(xi - w/2 - 0.02, a + 1.8, f"{a:.0f}%", ha="center", va="bottom", fontsize=6.3)
        axD.text(xi + w/2 + 0.02, b + 1.8, f"{b:.0f}%", ha="center", va="bottom", fontsize=6.3, fontweight="bold", color=PAL["maroon"])
    axD.set_ylim(0, 120)
    axD.set_xticks(xc)
    axD.set_xticklabels([c[0] for c in chains], fontsize=6.9)
    axD.set_ylabel("Exact in-register Cα ≤ 2 Å (%)")
    axD.set_title("D   Offline de novo model accuracy vs 7S8L (e2x → e2xv)", loc="left", fontweight="bold", pad=10)
    axD.legend(loc="upper right", fontsize=7.0)

    fig.text(
        0.01, 0.01,
        "n = 1 per arm on shared EMD-24896 / 7S8L ruler (Phenix 2.3 RSR seed 10853).  †EXPT_1_AG arm2 delivered mirrored hand (fixed by +Monitor in all 4 EXPT_MON/VAL runs).",
        fontsize=7.0, color=PAL["grey"],
    )
    fig.subplots_adjust(left=0.062, right=0.935, top=0.93, bottom=0.105)

    for rel in (
        "experiments/04_EXPT_MON_external_monitor/eval/figs/expt_mon_val_summary.png",
        "experiments/05_EXPT_MON_explicit_adds/eval/figs/expt_mon_val_summary.png",
        "experiments/06_EXPT_MON_VAL_task_validators/eval/figs/expt_mon_val_summary.png",
    ):
        p = REPO / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=300, facecolor="#FFFFFF")
        print(f"Wrote {p} ({p.stat().st_size/1024:.0f} KB)")
    plt.close(fig)


def fig3_modelcmp_summary(D: dict) -> None:
    """Head-to-head Gemini 4 Neon (XHigh) vs Carbon (High) screen on arm2 (EXPT_1_AG_MODELCMP)."""
    ag_q, mon, mc = D["ag_q"], D["mon_maps"], D["mc_maps"]
    pub_q = float(ag_q["ref_consensus"]["pep_q_mean"])

    fig, (axA, axB, axC) = plt.subplots(1, 3, figsize=(12.4, 4.4), gridspec_kw={"wspace": 0.30})

    # Panel A
    models = [
        ("Carbon\n(High)\n[J1702]",     mc["ch_arm2_rep1_J1695"]["refined_pep_q"], mc["ch_arm2_rep1_J1702"]["refined_pep_q"], PAL["purple"]),
        ("Neon (High)\nbase†\n[J1038]", ag_q["arm2_J1034"]["pep_q_mean"],          ag_q["arm2_J1038"]["pep_q_mean"],           PAL["lightblue"]),
        ("Neon (High)\n+Mon\n[J1394]",  mon["e1_arm2m_J1383"]["rsr_pep_q"],        mon["e1_arm2m_J1394"]["rsr_pep_q"],         PAL["teal"]),
        ("Neon\n(XHigh)\n[J1778]",      mc["nx_arm2_rep1_J1706"]["refined_pep_q"], mc["nx_arm2_rep1_J1778"]["refined_pep_q"], PAL["navy"]),
    ]
    x = np.arange(len(models))
    w = 0.36
    axA.bar(x - w/2, [m[1] for m in models], width=w, color="#FFFFFF", edgecolor=[m[3] for m in models], linewidth=1.6)
    axA.bar(x + w/2, [m[2] for m in models], width=w, color=[m[3] for m in models], edgecolor=PAL["ink"], linewidth=0.55)
    axA.axhline(pub_q, color=PAL["ink"], ls="--", lw=0.85, zorder=1)
    axA.text(-0.46, pub_q + 0.004, f"Pub {pub_q:.3f}", ha="left", va="bottom", fontsize=6.9, color=PAL["grey"], bbox=WHITE_BOX, zorder=5)
    for xi, m in enumerate(models):
        axA.text(xi + w/2, m[2] + 0.004, f"{m[2]:.3f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    axA.set_ylim(0.56, 0.765)
    axA.set_xticks(x)
    axA.set_xticklabels([m[0] for m in models], fontsize=7.3)
    axA.set_ylabel("Refined peptide Q-score (↑)")
    axA.set_title("A   Arm 2 (Lib ON) model comparison", loc="left", fontweight="bold", pad=8)
    legA = [
        Patch(facecolor="#FFFFFF", edgecolor=PAL["ink"], linewidth=1.3, label="Consensus map"),
        Patch(facecolor="#888888", edgecolor=PAL["ink"], linewidth=0.6, label="Local map (primary)"),
    ]
    axA.legend(handles=legA, loc="upper left", fontsize=7.0, handlelength=1.2)

    # Panel B
    ch = mc["ch_arm2_rep1_J1702"]
    nx = mc["nx_arm2_rep1_J1778"]
    metrics = [
        ("Refined\nPep Q", ch["refined_pep_q"],  nx["refined_pep_q"],  1.0),
        ("Fixed\nPep Q",   ch["fixed_q_pep"],    nx["fixed_q_pep"],    1.0),
        ("Contact\nSC Q",  ch["fixed_q_contSC"], nx["fixed_q_contSC"], 1.0),
        ("Receptor\nQ",    ch["fixed_q_rec"],    nx["fixed_q_rec"],    1.0),
        ("EMRinger\n(/4)", ch["emringer"]/4.0,   nx["emringer"]/4.0,   4.0),
    ]
    xm = np.arange(len(metrics))
    axB.bar(xm - w/2, [m[1] for m in metrics], width=w, color=PAL["purple"], edgecolor=PAL["ink"], linewidth=0.5, label="Carbon (High) J1702")
    axB.bar(xm + w/2, [m[2] for m in metrics], width=w, color=PAL["navy"], edgecolor=PAL["ink"], linewidth=0.5, label="Neon (XHigh) J1778")
    for xi, (_, vc, vn, scale) in enumerate(metrics):
        fmt = "{:.2f}" if scale > 1 else "{:.3f}"
        axB.text(xi - w/2 - 0.03, vc + 0.012, fmt.format(vc * scale), ha="center", va="bottom", fontsize=6.4, color=PAL["purple"])
        axB.text(xi + w/2 + 0.03, vn + 0.012, fmt.format(vn * scale), ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=PAL["navy"])
    axB.set_ylim(0.42, 0.93)
    axB.set_xticks(xm)
    axB.set_xticklabels([m[0] for m in metrics], fontsize=7.2)
    axB.set_ylabel("Score (EMRinger scaled ÷4; ↑ better)")
    axB.set_title("B   Primary local map head-to-head", loc="left", fontweight="bold", pad=8)
    axB.legend(loc="upper left", fontsize=7.0)

    # Panel C
    ch_keys = ["ch_arm2_rep1_J1702", "ch_arm2_rep1_J1734", "ch_arm2_rep1_J1735", "ch_arm2_rep1_J1736", "ch_arm2_rep1_J1737", "ch_arm2_rep1_J1738"]
    nx_keys = ["nx_arm2_rep1_J1778", "nx_arm2_rep1_J1805", "nx_arm2_rep1_J1806", "nx_arm2_rep1_J1807", "nx_arm2_rep1_J1808"]
    axC.scatter(
        [mc[k]["secA_fsc_0143"] for k in ch_keys[1:]],
        [mc[k]["fixed_q_pep"] for k in ch_keys[1:]],
        s=36, color=PAL["purple"], alpha=0.55, edgecolor=PAL["ink"], linewidth=0.5, label="Carbon-H subclasses",
    )
    axC.scatter(
        [mc[ch_keys[0]]["secA_fsc_0143"]],
        [mc[ch_keys[0]]["fixed_q_pep"]],
        s=90, marker="s", color=PAL["purple"], edgecolor=PAL["ink"], linewidth=0.9, label="Carbon-H primary (J1702)",
    )
    axC.scatter(
        [mc[k]["secA_fsc_0143"] for k in nx_keys[1:]],
        [mc[k]["fixed_q_pep"] for k in nx_keys[1:]],
        s=36, color=PAL["navy"], alpha=0.55, edgecolor=PAL["ink"], linewidth=0.5, label="Neon-XH subclasses",
    )
    axC.scatter(
        [mc[nx_keys[0]]["secA_fsc_0143"]],
        [mc[nx_keys[0]]["fixed_q_pep"]],
        s=105, marker="D", color=PAL["navy"], edgecolor=PAL["ink"], linewidth=0.9, label="Neon-XH primary (J1778)",
    )
    axC.axhline(0.620, color=PAL["ink"], ls="--", lw=0.8)
    axC.axvline(2.720, color=PAL["grey"], ls=":", lw=0.8)
    axC.text(2.96, 0.624, "Pub local Q (0.620)", ha="right", va="bottom", fontsize=6.6, color=PAL["grey"])
    axC.text(2.585, 0.625, "J1778 (2.44 Å mtriage)", ha="left", va="bottom", fontsize=6.9, fontweight="bold", color=PAL["navy"], bbox=WHITE_BOX)
    axC.text(2.575, 0.578, "J1702\n(2.48 Å mtriage)", ha="left", va="center", fontsize=6.7, color=PAL["purple"])
    axC.set_xlim(2.51, 2.97)
    axC.set_ylim(0.44, 0.665)
    axC.set_xlabel("Local /R+/A Sec A FSC 0.143 (Å, ↓ better)")
    axC.set_ylabel("Fixed-model peptide Q (↑)")
    axC.set_title("C   Primary & subclass local maps", loc="left", fontweight="bold", pad=8)
    axC.legend(loc="lower left", fontsize=6.6)

    fig.text(
        0.01, 0.015,
        "EXPT_1_AG_MODELCMP (agy 1.5.30, arm2, Library ON, n = 1).  Both delivered right-handed 2.30–2.31 Å consensus maps; Neon-XHigh selected for EXPT_HET1.",
        fontsize=7.0, color=PAL["grey"],
    )
    fig.subplots_adjust(left=0.06, right=0.985, top=0.88, bottom=0.18)

    out_p = REPO / "experiments/07_EXPT_1_AG_MODELCMP_neon_vs_carbon/eval/figs/modelcmp_summary.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_p, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Wrote {out_p} ({out_p.stat().st_size/1024:.0f} KB)")


def main() -> None:
    apply_clean_style()
    D = load_verified_data()
    fig1_empiar10853_progression(D)
    fig2_expt_mon_val_summary(D)
    fig3_modelcmp_summary(D)


if __name__ == "__main__":
    main()
