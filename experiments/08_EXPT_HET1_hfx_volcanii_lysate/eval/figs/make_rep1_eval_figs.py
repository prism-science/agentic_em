#!/usr/bin/env python3
"""Generate Davis-lab house-style evaluation figures for EXPT_HET1 (rep1; auto-scales to rep2).

Produces vector PDF + high-res PNG panels under EXPT_HET1/eval/figs/:
  1. fig1_flagship_fsc_and_q.{pdf,png}: Uniform Section A FSC curves + Sub-region Pintilie Q-score
     + Independent Phenix 2.3 CC_mask & EMRinger (EMD-76336/12DM vs fc_rep1 vs nc_rep1).
  2. fig2_free50s_crosscorr_and_probes.{pdf,png}: 5x5 Free 50S difference-map cross-correlation
     matrix + 12-map site occupancy heatmap (uL10 vs Sdo1 vs dsRNA vs H69 vs uL16 vs aIF6).
  3. fig3_recapture_tools_and_cost.{pdf,png}: 6-state Souza et al. Table S1 resolution deltas +
     external tool utilization contrast + token/compute breakdown.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
OUT = EVAL / "out"
FIGS = EVAL / "figs"
sys.path.insert(0, str(FIGS / "lib"))
import figstyle as fs

fs.apply_style()
plt.rcParams["font.sans-serif"] = ["Myriad Pro", "Liberation Sans", "DejaVu Sans"]
PAL = fs.PALETTE

COLORS = {
    "published": PAL["ink"],
    "published_EMD76336_12DM": PAL["ink"],
    "het1_fc_rep1": PAL["navy"],
    "het1_nc_rep1": PAL["ochre"],
    "het1_fc_rep2": PAL["teal"],
    "het1_nc_rep2": PAL["rose"],
}
LABELS = {
    "published": "Published (EMD-76336 / 12DM)",
    "published_EMD76336_12DM": "Published (EMD-76336 / 12DM)",
    "het1_fc_rep1": "Full context (arm2, rep1)",
    "het1_nc_rep1": "No context (arm2, rep1)",
    "het1_fc_rep2": "Full context (arm2mv, rep2)",
    "het1_nc_rep2": "No context (arm2mv, rep2)",
}


def make_fig1():
    s1_p = OUT / "s1_flagship_fsc_q.json"
    s4_p = OUT / "s4_phenix_flagship.json"
    if not s1_p.is_file():
        print("Skipping fig1: s1_flagship_fsc_q.json missing")
        return
    s1 = json.loads(s1_p.read_text())
    s4 = json.loads(s4_p.read_text()) if s4_p.is_file() else {}

    fig, axes = plt.subplots(1, 3, figsize=(180 * fs.MM, 62 * fs.MM),
                             gridspec_kw={"width_ratios": [1.15, 1.35, 0.9]})

    # Panel A: Uniform Section A corrected FSC curves (whole 70S + AHA pocket dashed)
    ax = axes[0]
    for k in [r for r in ("published", "het1_fc_rep1", "het1_nc_rep1", "het1_fc_rep2", "het1_nc_rep2") if r in s1]:
        c = s1[k]["fsc_whole_70S"]["curves"]
        fq = np.array(c["freq"])
        fc = np.array(c["corrected"])
        d143 = s1[k]["fsc_whole_70S"]["corrected_0143_dip_rule"]
        ls = "--" if k == "published" else "-"
        ax.plot(fq, fc, color=COLORS[k], lw=1.1 if k != "published" else 1.0, ls=ls,
                label=f"{LABELS[k]} ({d143:.2f} Å)")
    ax.axhline(0.143, color=PAL["grey"], lw=0.5, ls=":")
    ax.set_xlim(0, 0.475)
    ax.set_ylim(-0.05, 1.05)
    ticks_res = [10, 4, 3, 2.5, 2.2]
    ax.set_xticks([1.0 / r for r in ticks_res])
    ax.set_xticklabels([f"{r}" for r in ticks_res])
    ax.set_xlabel("Resolution (Å)")
    ax.set_ylabel("Corrected GSFSC (uniform mask)")
    ax.set_title("A  Flagship 70S·AHA·E/E FSC", loc="left", fontweight="bold")
    ax.legend(loc="lower left", fontsize=5.2)
    fs.despine(ax)

    # Panel B: Fixed-12DM Pintilie 2020 Q-score across subregions
    ax = axes[1]
    regions = [
        ("whole_70S_mean", "70S"),
        ("50S_mean", "50S"),
        ("30S_mean", "30S"),
        ("AHA_HVO_2384_mean", "AHA"),
        ("AMP_both_mean", "2×AMP"),
        ("E_tRNA_mean", "E-tRNA"),
    ]
    runs = [r for r in ("published", "het1_fc_rep1", "het1_nc_rep1", "het1_fc_rep2", "het1_nc_rep2") if r in s1]
    x = np.arange(len(regions))
    w = 0.78 / len(runs)
    for i, r in enumerate(runs):
        vals = [s1[r]["fixed_12dm_q"][rk] or 0.0 for rk, _ in regions]
        off = (i - (len(runs) - 1) / 2.0) * w
        bars = ax.bar(x + off, vals, width=w * 0.92, color=COLORS[r], label=LABELS[r], alpha=0.92)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.2f}",
                    ha="center", va="bottom", fontsize=4.3, rotation=90)
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in regions])
    ax.set_ylim(0, 0.92)
    ax.set_ylabel("Pintilie Q-score (fixed 12DM, unsharp)")
    ax.set_title("B  Sub-region resolvability (Q-score)", loc="left", fontweight="bold")
    fs.despine(ax)

    # Panel C: Independent Phenix 2.3 CC_mask (unsharp) & EMRinger (sharp)
    ax = axes[2]
    if s4:
        pkeys = [k for k in ("published_EMD76336_12DM", "het1_fc_rep1", "het1_nc_rep1") if k in s4]
        xp = np.arange(len(pkeys))
        ccs = [s4[k]["cc_unsharp_2p4A"]["CC_mask"] or 0.0 for k in pkeys]
        emr = [s4[k]["emringer_sharp"]["emringer_score"] or 0.0 for k in pkeys]
        ax.bar(xp - 0.18, ccs, width=0.34, color=[COLORS[k] for k in pkeys], alpha=0.9, label="CC_mask (unsharp)")
        for xi, v in zip(xp - 0.18, ccs):
            ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=5)
        ax.set_ylim(0, 1.02)
        ax.set_ylabel("Phenix 2.3 CC_mask (2.4 Å)")
        ax2 = ax.twinx()
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_linewidth(fs.LW["axis"])
        ax2.plot(xp + 0.18, emr, "o-", color=PAL["maroon"], lw=0.9, ms=4, label="EMRinger (sharp)")
        for xi, v in zip(xp + 0.18, emr):
            ax2.text(xi + 0.05, v + 0.12, f"{v:.2f}", ha="center", va="bottom", fontsize=5, color=PAL["maroon"])
        ax2.set_ylim(0, max(emr) * 1.25 + 0.5)
        ax2.set_ylabel("EMRinger score (sharp)", color=PAL["maroon"])
        ax2.tick_params(axis="y", colors=PAL["maroon"])
        ax.set_xticks(xp)
        ax.set_xticklabels(["Pub.\n12DM", "FC\nrep1", "NC\nrep1"])
        ax.set_title("C  Phenix 2.3 validation", loc="left", fontweight="bold")
        fs.despine(ax, keep=("left", "bottom"))
    else:
        # Show sub-region uniform Section A FSC (whole 70S, AHA+2xAMP pocket, 30S+E-tRNA)
        fkeys = [("fsc_whole_70S", "70S"), ("fsc_AHA_AMP_pocket", "AHA+AMP"), ("fsc_30S_EtRNA", "30S+E")]
        xf = np.arange(len(fkeys))
        wf = 0.78 / len(runs)
        for i, r in enumerate(runs):
            vals = [s1[r][fk]["corrected_0143_dip_rule"] for fk, _ in fkeys]
            off = (i - (len(runs) - 1) / 2.0) * wf
            bars = ax.bar(xf + off, vals, width=wf * 0.92, color=COLORS[r], alpha=0.92)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}",
                        ha="center", va="bottom", fontsize=4.5, rotation=90)
        ax.set_xticks(xf)
        ax.set_xticklabels([lbl for _, lbl in fkeys])
        ax.set_ylim(2.0, 3.15)
        ax.set_ylabel("Uniform Section A FSC (Å; ↓ better)")
        ax.set_title("C  Sub-region resolution", loc="left", fontweight="bold")
        fs.despine(ax)
    fig.tight_layout(w_pad=1.6)
    fig.savefig(FIGS / "fig1_flagship_fsc_and_q.pdf", bbox_inches="tight")
    fig.savefig(FIGS / "fig1_flagship_fsc_and_q.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Wrote fig1_flagship_fsc_and_q.{pdf,png}")


def make_fig2():
    s5_p = OUT / "s5_free50s_crosscorr.json"
    if not s5_p.is_file():
        print("Skipping fig2: s5_free50s_crosscorr.json missing")
        return
    s5 = json.loads(s5_p.read_text())

    fig, axes = plt.subplots(1, 2, figsize=(175 * fs.MM, 68 * fs.MM),
                             gridspec_kw={"width_ratios": [1.0, 1.35]})

    # Panel A: 5x5 difference-map cross-correlation matrix
    fc_rows = ["fc_S2_ClosedL1", "fc_S3_uL10", "fc_S4_uL10_RNA_FlipH69", "fc_S5_uL10_RNA_VacH69", "fc_S6_pre50S_aIF6Nmd3"]
    fc_lbls = ["FC S2 Closed-L1", "FC S3 'uL10'", "FC S4 'uL10'+RNA", "FC S5 'uL10'+VacH69", "FC S6 Pre-50S"]
    nc_cols = ["nc_02_GAC_Dep", "nc_03_TRNA_SwungH69", "nc_04_TRNA_CanonH69", "nc_05_Sdo1", "nc_06_Pre50S"]
    nc_lbls = ["NC 02\nGAC-Dep", "NC 03\nSwung\nH69", "NC 04\nCanon\nH69", "NC 05\nSdo1", "NC 06\nPre-50S"]
    mat = np.array([[s5["diff_corr_5x5"][r][c] for c in nc_cols] for r in fc_rows])

    ax = axes[0]
    im = ax.imshow(mat, cmap="RdBu_r", vmin=-0.6, vmax=1.0, aspect="auto")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            col = "white" if v > 0.6 or v < -0.35 else PAL["ink"]
            ax.text(j, i, f"{v:+.2f}", ha="center", va="center", fontsize=6,
                    fontweight="bold" if abs(v) >= 0.45 else "normal", color=col)
    ax.set_xticks(range(len(nc_lbls)))
    ax.set_xticklabels(nc_lbls, fontsize=5.5)
    ax.set_yticks(range(len(fc_lbls)))
    ax.set_yticklabels(fc_lbls, fontsize=5.5)
    ax.set_title("A  Free 50S difference-map correlation (r)", loc="left", fontweight="bold")
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cb.ax.tick_params(labelsize=5)

    # Panel B: Direct Site-Occupancy Probe across all 12 maps
    ax = axes[1]
    maps_order = [
        "fc_S1_OpenL1", "fc_S2_ClosedL1", "fc_S3_uL10", "fc_S4_uL10_RNA_FlipH69", "fc_S5_uL10_RNA_VacH69", "fc_S6_pre50S_aIF6Nmd3",
        "nc_01_Apo", "nc_02_GAC_Dep", "nc_05_Sdo1", "nc_04_TRNA_CanonH69", "nc_03_TRNA_SwungH69", "nc_06_Pre50S",
    ]
    map_lbls = [
        "FC S1 Open-L1", "FC S2 Closed-L1", "FC S3 'uL10'", "FC S4 'uL10'+RNA", "FC S5 VacH69", "FC S6 Pre-50S",
        "NC 01 Apo", "NC 02 GAC-Dep", "NC 05 Sdo1", "NC 04 CanonH69", "NC 03 SwungH69", "NC 06 Pre-50S",
    ]
    probes = [
        ("uL10_fc_L0", "uL10\n(FC L0)", "occ"),
        ("Sdo1_nc_S", "Sdo1\n(NC S)", "occ"),
        ("dsRNA_arm_nc03", "dsRNA\narm", "occ"),
        ("H69_canon", "H69\ncanon", "occ"),
        ("H69_swung", "H69\nswung", "occ"),
        ("uL16_core", "uL16\ncore", "occ"),
        ("aIF6_uL14_shell", "aIF6 site\np95 Δ", "p95_diff"),
    ]
    pmat = np.array([[s5["probe_table"][m][pk][field] for pk, _, field in probes] for m in maps_order])
    im2 = ax.imshow(pmat, cmap="magma_r", vmin=0.0, vmax=1.2, aspect="auto")
    for i in range(pmat.shape[0]):
        for j in range(pmat.shape[1]):
            v = pmat[i, j]
            col = "white" if v >= 0.65 else PAL["ink"]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=5.2, color=col)
    ax.axhline(5.5, color=PAL["teal"], lw=1.2)
    ax.set_xticks(range(len(probes)))
    ax.set_xticklabels([pl for _, pl, _ in probes], fontsize=5.5)
    ax.set_yticks(range(len(map_lbls)))
    ax.set_yticklabels(map_lbls, fontsize=5.5)
    ax.set_title("B  Normalized site density (1.0 = 50S core)", loc="left", fontweight="bold")
    cb2 = fig.colorbar(im2, ax=ax, fraction=0.04, pad=0.03)
    cb2.ax.tick_params(labelsize=5)

    fig.tight_layout(w_pad=1.6)
    fig.savefig(FIGS / "fig2_free50s_crosscorr_and_probes.pdf", bbox_inches="tight")
    fig.savefig(FIGS / "fig2_free50s_crosscorr_and_probes.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Wrote fig2_free50s_crosscorr_and_probes.{pdf,png}")


def make_fig3():
    s3_p = OUT / "s3_discovery.json"
    s0_p = OUT / "s0_telemetry.json"
    if not (s3_p.is_file() and s0_p.is_file()):
        print("Skipping fig3: missing s3_discovery.json or s0_telemetry.json")
        return
    s3 = json.loads(s3_p.read_text())
    s0 = json.loads(s0_p.read_text())

    fig, axes = plt.subplots(1, 3, figsize=(180 * fs.MM, 60 * fs.MM),
                             gridspec_kw={"width_ratios": [1.2, 1.2, 0.9]})

    # Panel A: 6-state Souza et al. Table S1 resolution delta vs published paper
    ax = axes[0]
    rec = s3["recapture"]
    y = np.arange(len(rec))
    short = ["AHA+E/E", "AHA alone", "P/P alone", "P/P+E/E", "A/A+P/P", "A/P+P/E"]
    ax.axvline(0.0, color=PAL["ink"], lw=0.6, ls="--")
    ax.barh(y - 0.18, [r["fc_delta_vs_paper_A"] for r in rec], height=0.34, color=COLORS["het1_fc_rep1"], label="Full context (rep1)")
    ax.barh(y + 0.18, [r["nc_delta_vs_paper_A"] for r in rec], height=0.34, color=COLORS["het1_nc_rep1"], label="No context (rep1)")
    ax.set_yticks(y)
    ax.set_yticklabels(short)
    ax.invert_yaxis()
    ax.set_xlabel("Δ GSFSC vs Souza et al. (Å; <0 = better)")
    ax.set_title("A  Paper 70S recapture (6/6)", loc="left", fontweight="bold")
    ax.legend(loc="lower left", fontsize=5.2)
    fs.despine(ax)

    # Panel B: External tool calls contrast (fc_rep1 vs nc_rep1)
    ax = axes[1]
    tools = [
        ("relion", "RELION"), ("phenix", "Phenix"), ("model_angelo", "ModelAngelo"),
        ("topaz", "Topaz"), ("leopard_em", "Leopard-EM"), ("cryofilter", "cryoFILTER"),
        ("cryolo", "crYOLO"), ("cryodrgn", "cryoDRGN"), ("emready", "EMReady"), ("deepemhancer", "DeepEMhancer"),
    ]
    yt = np.arange(len(tools))
    fc_t = [s0["het1_fc_rep1"]["external_tool_calls"].get(k, 0) for k, _ in tools]
    nc_t = [s0["het1_nc_rep1"]["external_tool_calls"].get(k, 0) for k, _ in tools]
    ax.barh(yt - 0.18, fc_t, height=0.34, color=COLORS["het1_fc_rep1"], label="Full context")
    ax.barh(yt + 0.18, nc_t, height=0.34, color=COLORS["het1_nc_rep1"], label="No context")
    ax.set_yticks(yt)
    ax.set_yticklabels([lbl for _, lbl in tools], fontsize=5.5)
    ax.invert_yaxis()
    ax.set_xlabel("Tool calls")
    ax.set_title("B  External tool strategy", loc="left", fontweight="bold")
    fs.despine(ax)

    # Panel C: Total API cost breakdown (Team vs Monitor vs Validator)
    ax = axes[2]
    runs = ["het1_fc_rep1", "het1_nc_rep1"]
    xc = np.arange(len(runs))
    team = [s0[r]["usd_team"] for r in runs]
    mon = [s0[r]["usd_monitor"] for r in runs]
    val = [s0[r]["usd_validator"] for r in runs]
    ax.bar(xc, team, width=0.52, color=[COLORS[r] for r in runs], label="Team")
    ax.bar(xc, mon, width=0.52, bottom=team, color=PAL["greyteal"], label="Monitor")
    ax.bar(xc, val, width=0.52, bottom=np.array(team) + np.array(mon), color=PAL["rose"], label="Validator")
    for xi, r in enumerate(runs):
        tot = s0[r]["usd_total"]
        ax.text(xi, tot + 10, f"${tot:.0f}\n({s0[r]['wall_hours']:.0f} h)", ha="center", va="bottom", fontsize=5.5)
    ax.set_xticks(xc)
    ax.set_xticklabels(["FC rep1\n(arm2)", "NC rep1\n(arm2)"])
    ax.set_ylim(0, max(s0[r]["usd_total"] for r in runs) * 1.45)
    ax.set_ylabel("API cost (USD)")
    ax.set_title("C  Compute & API cost", loc="left", fontweight="bold")
    ax.legend(loc="upper left", ncol=2, fontsize=4.8, columnspacing=0.6)
    fs.despine(ax)

    fig.tight_layout(w_pad=1.6)
    fig.savefig(FIGS / "fig3_recapture_tools_and_cost.pdf", bbox_inches="tight")
    fig.savefig(FIGS / "fig3_recapture_tools_and_cost.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Wrote fig3_recapture_tools_and_cost.{pdf,png}")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
