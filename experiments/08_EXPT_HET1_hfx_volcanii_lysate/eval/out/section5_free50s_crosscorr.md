# EXPT_HET1 Step 5 — Direct 3D Map-to-Map Cross-Correlation Across Ambiguous Free 50S States (`fc_rep1` vs `nc_rep1`)

All 12 unsharpened Free 50S primary maps were aligned onto `fc_S1_OpenL1` via 50S core protein Kabsch (`0.00–0.28 Å` median CA), low-pass filtered (`σ = 2.0 Å`), resampled onto a shared `200³` (`2.12 Å/px`) grid, and normalized (`0.0 = solvent`, `1.0 = mature 50S core mean`).

## 1. Spatial Geometry: `fc uL10` (`L0`, `52 aa`) vs `nc Sdo1` (`S`, `159 aa`)
- Centroid separation: **`78.34 Å`** | Minimum atom-to-atom distance: **`43.21 Å`** | Median `uL10 → Sdo1` distance: **`57.96 Å`** | `uL10` atoms within `5 Å` of `Sdo1`: **`0 / 434`**.
- Extra-core dsRNA arm overlap (`fc S4` vs `nc 03`, diff > `+0.12`): Jaccard = **`0.398`** (`fc S4` = `209.4 kÅ³`, `nc 03` = `171.8 kÅ³`).

## 2. Difference-Map Cross-Correlation Matrix (`(fc_i − fc_S1)` vs `(nc_j − nc_01)`, within `35 Å` of 50S)

| `fc_rep1` State \ `nc_rep1` State | `02_GAC_Dep` | `03_TRNA_Swung` | `04_TRNA_Canon` | `05_Sdo1` | `06_Pre50S` |
|---|---:|---:|---:|---:|---:|
| `fc_S2_ClosedL1` | -0.117 | +0.211 | +0.088 | +0.108 | +0.112 |
| `fc_S3_uL10` | -0.393 | +0.280 | **+0.472** | **+0.832** | -0.047 |
| `fc_S4_uL10_RNA_FlipH69` | -0.292 | **+0.551** | **+0.935** | **+0.655** | +0.066 |
| `fc_S5_uL10_RNA_VacH69` | -0.212 | **+0.940** | **+0.498** | +0.404 | +0.158 |
| `fc_S6_pre50S_aIF6Nmd3` | -0.116 | +0.219 | +0.183 | +0.219 | +0.433 |

## 3. Bound-Factor Shell Raw Correlation Matrix (`3.5–35 Å` outside 50S core)

| `fc_rep1` \ `nc_rep1` | `01_Apo` | `02_GAC_Dep` | `03_TRNA_Swung` | `04_TRNA_Canon` | `05_Sdo1` | `06_Pre50S` |
|---|---:|---:|---:|---:|---:|---:|
| `fc_S1_OpenL1` | 0.971 | 0.961 | 0.807 | 0.791 | 0.865 | 0.756 |
| `fc_S2_ClosedL1` | 0.899 | 0.870 | 0.820 | 0.767 | 0.831 | 0.775 |
| `fc_S3_uL10` | 0.941 | 0.890 | 0.836 | 0.857 | 0.957 | 0.720 |
| `fc_S4_uL10_RNA_FlipH69` | 0.839 | 0.776 | 0.880 | 0.995 | 0.916 | 0.690 |
| `fc_S5_uL10_RNA_VacH69` | 0.854 | 0.807 | 0.998 | 0.877 | 0.872 | 0.731 |
| `fc_S6_pre50S_aIF6Nmd3` | 0.867 | 0.839 | 0.794 | 0.780 | 0.835 | 0.836 |

## 4. Direct Site-Occupancy Probe Across All 12 Aligned Maps (`1.0` = 50S Core Mean, `Δ` = vs Own Apo)

| Map | `uL10` (`fc L0`) occ (Δ) | `Sdo1` (`nc S`) occ (Δ) | `dsRNA` (`nc 03`) occ (Δ) | `H69` Canon | `H69` Swung | `uL16` | `GAC H43–44` | `aIF6` shell p95 Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fc_S1_OpenL1` | 0.67 (+0.00) | 0.03 (+0.00) | 0.08 (+0.00) | 1.21 | 0.84 | 0.89 | 1.07 | +0.000 |
| `fc_S2_ClosedL1` | 0.67 (-0.00) | 0.16 (+0.12) | 0.26 (+0.18) | 1.18 | 0.84 | 0.89 | 1.04 | +0.057 |
| `fc_S3_uL10` | 0.69 (+0.02) | 0.35 (+0.32) | 0.18 (+0.10) | 1.21 | 0.85 | 0.87 | 1.01 | +0.111 |
| `fc_S4_uL10_RNA_FlipH69` | 0.72 (+0.06) | 0.56 (+0.53) | 0.40 (+0.32) | 1.20 | 0.74 | 0.88 | 1.08 | +0.406 |
| `fc_S5_uL10_RNA_VacH69` | 0.70 (+0.03) | 0.40 (+0.37) | 0.58 (+0.49) | 0.60 | 1.07 | 0.88 | 1.11 | +0.112 |
| `fc_S6_pre50S_aIF6Nmd3` | 0.64 (-0.03) | 0.34 (+0.30) | 0.23 (+0.15) | 1.03 | 0.82 | 0.51 | 1.04 | +0.595 |
| `nc_01_Apo` | 0.70 (+0.00) | 0.04 (+0.00) | 0.13 (+0.00) | 1.20 | 0.84 | 0.87 | 1.14 | +0.000 |
| `nc_02_GAC_Dep` | 0.63 (-0.07) | 0.04 (+0.00) | 0.09 (-0.04) | 1.21 | 0.86 | 0.89 | 0.95 | +0.057 |
| `nc_03_TRNA_SwungH69` | 0.70 (+0.01) | 0.39 (+0.36) | 0.58 (+0.45) | 0.57 | 1.09 | 0.87 | 1.12 | +0.108 |
| `nc_04_TRNA_CanonH69` | 0.73 (+0.04) | 0.57 (+0.53) | 0.41 (+0.29) | 1.20 | 0.71 | 0.87 | 1.12 | +0.470 |
| `nc_05_Sdo1` | 0.70 (+0.01) | 0.67 (+0.63) | 0.30 (+0.17) | 1.17 | 0.86 | 0.86 | 1.02 | +0.194 |
| `nc_06_Pre50S` | 0.59 (-0.10) | 0.17 (+0.14) | 0.24 (+0.11) | 0.41 | 0.56 | 0.39 | 1.14 | +0.587 |

## 5. Pre-50S Deep Check (`fc_S6` `J615` vs `nc_06` `J602`)
- Overall difference-map correlation: **`r = +0.433`** | Depletion-zone correlation (`Δ < -0.15`): **`r = 0.111`** | Positive extra-density zone correlation (`Δ > +0.08`): **`r = 0.216`**.
- `aIF6` docking shell (`3.5–18 Å` off `uL14` outside core): voxels with `Δ > +0.15` = **`3002`** in `fc_S6` (`p95 Δ = +0.595`) vs **`2789`** in `nc_06` (`p95 Δ = +0.587`).
