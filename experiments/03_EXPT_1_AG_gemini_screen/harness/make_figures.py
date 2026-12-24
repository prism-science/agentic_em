#!/usr/bin/env python3
"""EXPT_1 overview figure from results/analysis/<run>.json (written by analyze_runs.py). Read-only on the results.

    python3 harness/make_figures.py [--analysis results/analysis] [--out results/analysis/fig_overview.svg]
            [--note "arm2_rep1=+~15-20 GPU-h cryoDRGN (estimate, inside 'not in CryoSPARC jobs')"]

PI figure style: SVG on a 180 x 180 mm artboard, Myriad Pro Semibold 10 pt (Inter SemiBold fallback), 1 pt axes/ticks
in #4d4d4f, saturated pastel palette, round caps/joins, no grid. Units below are points (1 user unit = 1 pt).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

H = Path(__file__).resolve().parent
PT = 180 / 25.4 * 72                       # 180 mm in pt = 510.24
INK = "#4d4d4f"
FONT = "'Myriad Pro', 'MyriadPro-Semibold', 'Inter', 'Helvetica Neue', Arial, sans-serif"
# saturated pastels (CMYK-safe)
TEAL, CORAL, ROSE, PERI, BUTTER, GREY = "#5fc4b0", "#f4a085", "#e8738f", "#8fa8e0", "#f6cf6a", "#d5d5d7"
ARM_LABEL = {"arm1": ["Arm 1", "single agent"], "arm2": ["Arm 2", "task specialists"], "arm3": ["Arm 3", "job specialists"]}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self):
        self.el = []

    def text(self, x, y, s, size=10, anchor="start", fill=INK, weight=600):
        self.el.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
                       f'font-weight="{weight}">{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, w=1, color=INK):
        self.el.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{w}"/>')

    def rect(self, x, y, w, h, fill):
        if w > 0.05:
            self.el.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}"/>')

    def dump(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="180mm" viewBox="0 0 {PT:.2f} {PT:.2f}">\n'
                f'<rect width="100%" height="100%" fill="#ffffff"/>\n'
                f'<g font-family="{FONT}" stroke-linecap="round" stroke-linejoin="round">\n'
                + "\n".join(self.el) + "\n</g>\n</svg>\n")


def nice_ticks(vmax, n=4):
    raw = vmax / n
    mag = 10 ** len(str(int(raw))) / 10 if raw >= 1 else 1
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=raw)
    ticks, v = [], 0.0
    while v <= vmax + 1e-9:
        ticks.append(v); v += step
    if ticks[-1] < vmax:
        ticks.append(ticks[-1] + step)
    return ticks


def panel(svg, x0, y0, w, h, letter, title, unit, runs, series, right_note=None):
    """Horizontal stacked bars, one per run. series = [(label, colour, fn(run)->value)]."""
    lab_w, bottom = 78, 34
    top = 30 + 11 * len(series)
    px, pw = x0 + lab_w, w - lab_w - 14
    py, ph = y0 + top, h - top - bottom
    svg.text(x0, y0 + 12, letter, size=12)
    svg.text(x0 + 14, y0 + 12, title, size=10)
    # legend (two per row)
    for i, (lab, col, _) in enumerate(series):
        lx, ly = x0 + 14, y0 + 26 + i * 11
        svg.rect(lx, ly - 7, 8, 8, col)
        svg.text(lx + 12, ly, lab, size=8)
    vals = [[max(0.0, fn(r) or 0.0) for _, _, fn in series] for r in runs]
    ticks = nice_ticks(max(sum(v) for v in vals) * 1.15 or 1)
    scale = pw / ticks[-1]
    bh = min(22, ph / len(runs) * 0.55)
    for i, (r, v) in enumerate(zip(runs, vals)):
        cy = py + (i + 0.5) * ph / len(runs)
        name, sub = ARM_LABEL.get(r["arm"], [r["run"], ""])
        svg.text(px - 6, cy - 1, name, anchor="end")
        svg.text(px - 6, cy + 9, sub, size=7, anchor="end")
        x = px
        for (lab, col, _), val in zip(series, v):
            svg.rect(x, cy - bh / 2, val * scale, bh, col)
            x += val * scale
        tot = sum(v)
        svg.text(x + 3, cy + 3.5, f"{tot:,.0f}" if tot >= 100 or float(tot).is_integer() else f"{tot:,.1f}", size=8)
        if right_note:
            note = right_note(r)
            if note:
                svg.text(px, cy + bh / 2 + 9, note, size=7)
    # x axis
    ay = py + ph + 2
    svg.line(px, ay, px + pw, ay)
    for tv in ticks:
        tx = px + tv * scale
        svg.line(tx, ay, tx, ay + 3)
        svg.text(tx, ay + 13, f"{tv:g}", size=10, anchor="middle")
    svg.text(px + pw / 2, ay + 27, unit, size=10, anchor="middle")
    svg.line(px, py - 2, px, ay)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default=str(H / "results" / "analysis"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--note", action="append", default=[], help="RUN=text shown under that run's GPU bar")
    a = ap.parse_args()
    adir = Path(a.analysis)
    runs = [json.loads(p.read_text()) for p in sorted(adir.glob("arm*_rep*.json"))]
    notes = dict(n.split("=", 1) for n in a.note)
    s = Svg()
    half = PT / 2
    pad = 14

    def c(r):
        return r["convergence"]

    panel(s, pad, pad, half - pad, half - pad, "a", "Time", "hours", runs, [
        ("active, to final map", TEAL, lambda r: c(r)["hours_to_final_map_active"]),
        ("active, after final map", PERI, lambda r: c(r)["run_hours_active"] - c(r)["hours_to_final_map_active"]),
        ("paused (account limit)", GREY, lambda r: c(r)["account_paused_hours_total"]),
    ])

    def g(r):
        return r["gpu_hours"]
    panel(s, half, pad, half - pad, half - pad, "b", "GPU time", "GPU-hours", runs, [
        ("CryoSPARC, final-map lineage", TEAL, lambda r: g(r)["cryosparc_productive"] + g(r)["cryosparc_diagnostic"]),
        ("CryoSPARC, dead end", CORAL, lambda r: g(r)["cryosparc_dead_end_completed"]),
        ("CryoSPARC, failed/killed", ROSE, lambda r: g(r)["cryosparc_dead_end_failed_killed"]),
        ("not in CryoSPARC jobs*", GREY, lambda r: g(r)["idle_sampled"]),
    ], right_note=lambda r: notes.get(r["run"]))

    def tk(r):
        bp = r["tokens"]["by_path_approx"]
        allk = lambda b: sum(v for k, v in bp.get(b, {}).items() if k != "calls") / 1e6
        return allk
    panel(s, pad, half, half - pad, half - pad, "c", "Tokens (all kinds, mostly cache reads)", "million tokens", runs, [
        ("during final-map lineage", TEAL, lambda r: tk(r)("productive") + tk(r)("diagnostic")),
        ("during dead ends", CORAL, lambda r: tk(r)("dead_end") + tk(r)("dead_end_failed")),
        ("setup / wrap-up", PERI, lambda r: tk(r)("setup") + tk(r)("wrap_up") + tk(r)("untimed")),
    ], right_note=lambda r: f"{r['tokens']['session_totals']['outputTokens'] / 1e6:.2f} M output tokens · "
                            f"API-equivalent ${r['tokens']['session_totals']['api_equiv_cost_usd']:,.0f}")

    def jc(r):
        return r["job_counts"]
    panel(s, half, half, half - pad, half - pad, "d", "CryoSPARC jobs", "jobs", runs, [
        ("final-map lineage", TEAL, lambda r: jc(r).get("productive", 0) + jc(r).get("diagnostic", 0)),
        ("dead end", CORAL, lambda r: jc(r).get("dead_end", 0)),
        ("failed/killed", ROSE, lambda r: jc(r).get("dead_end_failed", 0)),
    ])
    s.text(pad, PT - 6, "* allocated to the run's pod, not used by a CryoSPARC job: idle or standalone tools (e.g. cryoDRGN)", size=7)
    out = Path(a.out) if a.out else adir / "fig_overview.svg"
    out.write_text(s.dump())
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
