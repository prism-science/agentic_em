# EXPT_HET1 Section 7 — Compute, Cost, External Tools & Oversight Telemetry

**Runs collected so far:** `['het1_fc_rep1', 'het1_nc_rep1']` (script auto-expands as `rep2` finishes).
**Illustrative USD formula (identical to `EXPT_1_AG`):** `\$2.00 / 1M` uncached input, `\$0.20 / 1M` cache read, `\$12.00 / 1M` output + thinking.

## 1. Compute, Deliverables & Cost Overview

| Metric | het1_fc_rep1 | het1_nc_rep1 |
|---|---:|---:|
| Condition | `full_context` | `no_context` |
| Oversight | `arm2_ablation` | `arm2_ablation` |
| Active / Wall hours | 77.0 / 77.0 h | 87.8 / 87.8 h |
| CryoSPARC jobs (completed / failed) | 435 (430 / 2) | 406 (384 / 15) |
| CryoSPARC GPU-h / Alloc GPU-h | 109.2 / 153.9 (70.9%) | 142.5 / 175.5 (81.2%) |
| Deliverables (files / GB) | 1429 / 94.16 GB | 512 / 43.18 GB |
| Team uncached in / out / cache (M tok) | 32.0 / 3.88 / 768.3 | 39.6 / 4.74 / 932.7 |
| Team illustrative USD | \$264.30 (\$3.43/h) | \$322.71 (\$3.68/h) |
| Monitor + Validator USD | \$47.56 + \$0.45 | \$55.69 + \$0.44 |
| **Total illustrative USD** | **\$312.31** | **\$378.84** |
| Monitor cp / iv (acked/total) | 150 / 0/11 | 174 / 0/13 |
| Validator total / rev / esc | 2 / 0 / 0 | 3 / 1 / 0 |
| Gateway calls (allow / deny / err) | 4953 (4807 / 3 / 134) | 5602 (5505 / 21 / 53) |

## 2. External Tool Calls & Measured Pod Background Wall-Hours

| External Tool | het1_fc_rep1 calls (bg h) | het1_nc_rep1 calls (bg h) |
|---|---:|---:|
| `leopard_em` | 18 (0.3 bg / 0.2 fg) | 51 (1.2 bg / 1.2 fg) |
| `topaz` | 3 (0.0 bg / 0.0 fg) | 58 (3.2 bg / 0.2 fg) |
| `cryolo` | 1 (0.0 bg / 0.0 fg) | 28 (0.2 bg / 0.0 fg) |
| `cryofilter` | 0 (0.0 bg / 0.0 fg) | 40 (1.8 bg / 0.3 fg) |
| `cryodrgn` | 36 (3.1 bg / 1.4 fg) | 24 (2.9 bg / 0.2 fg) |
| `relion` | 163 (5.0 bg / 3.1 fg) | 82 (4.9 bg / 3.1 fg) |
| `relion_blush` | 11 (0.0 bg / 0.0 fg) | 14 (3.3 bg / 0.6 fg) |
| `model_angelo` | 37 (8.5 bg / 0.9 fg) | 30 (3.9 bg / 0.0 fg) |
| `hmmer_blast` | 29 (0.8 bg / 0.1 fg) | 13 (0.0 bg / 0.0 fg) |
| `deepemhancer` | 20 (0.7 bg / 0.1 fg) | 2 (0.0 bg / 0.6 fg) |
| `emready` | 25 (2.3 bg / 0.4 fg) | 9 (0.2 bg / 0.6 fg) |
| `phenix` | 72 (5.3 bg / 0.8 fg) | 33 (0.2 bg / 1.5 fg) |
| `refmac5_ccp4` | 99 (0.9 bg / 1.1 fg) | 101 (6.9 bg / 0.8 fg) |
| `chimerax` | 86 (0.0 bg / 5.3 fg) | 82 (0.0 bg / 1.7 fg) |
