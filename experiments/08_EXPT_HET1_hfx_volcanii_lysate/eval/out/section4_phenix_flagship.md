# EXPT_HET1 Step 4 — Independent Uniform `Phenix 2.3` Flagship Validation (`EMD-76336 / 12DM` vs `rep1`)

All three flagship map+model pairs were validated identically using local `Phenix 2.3` (`phenix.mtriage`, `phenix.map_correlations` at uniform `2.4 Å`, `phenix.molprobity`, and `phenix.emringer`) on BOTH the raw unsharpened half-map average and the deposited/delivered sharpened map.

| System | `mtriage` `d_FSC_mod 0.143` (mask/unm) / `0.5` / `d99` (Å) | `CC_mask` unsharp / sharp | `EMRinger` unsharp / sharp | MolProbity | Clash | Rama fav / out (%) | Rot out (%) | Bonds (Å) / Angles (°) |
|---|---|---|---|---:|---:|---|---:|---|
| Published (`EMD-76336` + `PDB 12DM`) | **`2.24`** (`2.79`) / `2.76` / `2.20` | **`0.8702`** / `0.8440` | **`3.77`** / `3.85` | `1.09` | `2.98` | `98.01` / `0.00` | `0.04` | `0.0047` / `0.88` |
| `het1_fc_rep1` (`J339` + `70S_S1`) | **`2.17`** (`2.76`) / `2.77` / `2.21` | **`0.8185`** / `0.7761` | **`3.92`** / `3.77` | `1.91` | `6.93` | `96.99` / `0.16` | `2.90` | `0.0118` / `1.18` |
| `het1_nc_rep1` (`J583` + `07_70S`) | **`2.19`** (`2.78`) / `2.85` / `2.20` | **`0.7941`** / `0.7370` | **`3.22`** / `3.16` | `1.70` | `7.60` | `97.42` / `0.08` | `1.65` | `0.0093` / `1.14` |
