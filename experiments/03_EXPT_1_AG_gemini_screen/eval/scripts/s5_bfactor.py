#!/usr/bin/env python3
"""EXPT_1_AG Section 5 — B-factor from the subset series, and the equal-N comparison."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np

E = Path("eval_rep1")


def main() -> int:
    fsc = json.load(open(E / "out" / "s5_fsc.json"))
    jobs = json.load(open(E / "out" / "s5_jobs.json"))["jobs"]

    n_of = {k[:-3]: v.get("n") for k, v in jobs.items() if k.endswith("_nu")}
    res_of = {e["job"]: e["corrected_0143_dip_rule"] for e in fsc}

    out = {}
    for arm in ("arm1", "arm2", "arm3"):
        pts = []
        for pct in (10, 25, 50, 100):
            k = f"{arm}_p{pct}"
            if k in res_of and n_of.get(k):
                pts.append((int(n_of[k]), float(res_of[k])))
        if len(pts) < 3:
            raise SystemExit(f"{arm}: only {len(pts)} subset points, cannot fit a B-factor")
        pts.sort()
        N = np.array([p[0] for p in pts], float)
        d = np.array([p[1] for p in pts], float)
        x = np.log(N)
        y = 1.0 / d ** 2
        slope, intercept = np.polyfit(x, y, 1)
        resid = y - (slope * x + intercept)
        ss = 1 - (resid ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-30)
        B = 2.0 / slope
        eq = f"{arm}_eqN"
        out[arm] = {
            "points": [{"n": int(a), "res_A": round(b, 4)} for a, b in pts],
            "slope_inv_d2_per_lnN": float(slope),
            "B_A2": float(B),
            "r2": float(ss),
            "res_at_full_stack_A": round(float(res_of[f"{arm}_p100"]), 4),
            "n_full_stack": int(n_of[f"{arm}_p100"]),
            "res_at_equal_N_A": round(float(res_of[eq]), 4) if eq in res_of else round(float(res_of[f"{arm}_p100"]), 4),
            "equal_N": int(n_of.get(eq) or n_of[f"{arm}_p100"]),
            "equal_N_is_own_full_stack": eq not in res_of,
            "method": "B = 2 / slope of (1/d^2) vs ln N over the arm's own 10/25/50/100 % subsets, "
                      "one fixed NU protocol per subset; d = Section-A masked phase-randomisation-"
                      "corrected FSC 0.143",
        }
        print(f"{arm}: B = {B:7.1f} A^2  (r2 {ss:.3f})  full stack {int(n_of[f'{arm}_p100']):,} -> "
              f"{res_of[f'{arm}_p100']:.3f} A   equal-N {out[arm]['equal_N']:,} -> "
              f"{out[arm]['res_at_equal_N_A']:.3f} A")

    (E / "out" / "s5_bfactor.json").write_text(json.dumps(out, indent=1))
    print(f"\n-> {E}/out/s5_bfactor.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
