# EXPT_HET1 Module 1 — Uniform Flagship `70S · AHA · E/E-tRNA` Map Quality vs Published `EMD-76336`

All maps evaluated on their **native grid** (`(half_A + half_B)/2`, unsharpened) using **one shared `PDB 12DM` soft mask** (`5 Å` dilation + `6 Å` cosine edge, `EXPT_1` Section A noise-substitution + dip rule) and **exact Pintilie 2020 Q-scores**.

## 1. Uniform Section A FSC (Å, lower is better) & Fixed-`12DM` Q-Score (higher is better)

| Run | Job | Box / px | Whole 70S Sec A FSC (unmasked) ↓ | `AHA+2×AMP` Pocket FSC ↓ | `30S+E-tRNA` FSC ↓ | Fixed-`12DM` Q: 70S / 50S / 30S ↑ | **Fixed-`12DM` Q: `AHA` / `2×AMP` / `E-tRNA`** ↑ | **Own-Model Q (raw): 70S / `AHA` / `2×AMP`** ↑ |
|---|---|---|---:|---:|---:|---|---|---|
| **published** | `EMD-76336` | `440³ / 1.06 Å` | **2.537** (3.079) | **2.478** | 2.770 | 0.7878 / 0.8190 / 0.7364 | **0.7728** / **0.7716** / 0.6072 | — |
| **het1_fc_rep1** | `J339` | `440³ / 1.06 Å` | **2.395** (`-0.142`) (3.027) | **2.340** | 2.659 | 0.7874 / 0.8204 / 0.7326 | **0.7739** (`+0.0011`) / **0.7658** / 0.6005 | 0.7905 / 0.7980 / 0.8196 |
| **het1_nc_rep1** | `J583` | `416³ / 1.06 Å` | **2.405** (`-0.132`) (3.015) | **2.338** | 2.709 | 0.7853 / 0.8194 / 0.7282 | **0.7716** (`-0.0012`) / **0.7891** / 0.6094 | 0.7425 / 0.7762 / 0.7667 |
