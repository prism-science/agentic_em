# EXPT_1_AG — Section 1b: Local Resolution & Nyquist Ceiling Analysis

Windowed half-map FSC 0.143 local resolution (`scripts/s1b_locres.py`, `scripts/s1b_stats.py`, identical 20 Å window / 4 Å stride across all 8 maps; `arm2` z-flipped). Pooled 2nd–98th percentile colour scale across all maps: **`[2.02, 3.13] Å`** (`out/s1b_stats.json`).

## Per-Region Local Resolution Medians & Nyquist Flooring (`out/s1b_stats.json`)

| Map | Set | px (Å) | Nyquist (Å) | Whole Complex Med (Å) | TM Bundle Med (Å) | **Peptide (Chain A) Med (Å)** | Frac Whole @ Nyquist | Frac Peptide @ Nyquist |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Published `EMD-24896` | consensus | 0.9100 | 1.820 | 2.39 | 2.75 | 3.01 | 0.0% | 0.0% |
| `arm1` `J899` | consensus | 1.1375 | 2.275 | 2.27 | 2.62 | 2.96 | **68.6%** | 0.0% |
| `arm2` `J1034` (z-flip) | consensus | 0.9100 | 1.820 | **2.23** | **2.60** | 2.89 | 0.0% | 0.0% |
| **`arm3` `J1039`** | consensus | 0.9100 | 1.820 | **2.23** | 2.62 | **2.81** | 0.0% | 0.0% |
| Published `EMD-24896` | local | 0.9100 | 1.820 | 2.77 | 2.75 | 3.00 | 0.0% | 0.0% |
| `arm1` `J924` | local | 1.1375 | 2.275 | 2.27 | 2.27 | 2.27 | **81.5%** | **66.1%** |
| `arm2` `J1038` (z-flip) | local | 0.9100 | 1.820 | **2.19** | **2.17** | 2.27 | 0.0% | 0.0% |
| **`arm3` `J1047`** | local | 0.9100 | 1.820 | 2.20 | 2.19 | **2.21** | 0.0% | 0.0% |

- **Unbinning payoff:** `arm2` and `arm3` both recognized the `2.275 Å` Nyquist limit during RBMC and unbinned to `320³` (`0.91 Å/px`, Nyquist `1.82 Å`), yielding **0.0%** Nyquist-floored atoms everywhere. By contrast, `arm1` remained binned at `256³` (`1.1375 Å/px`), hitting its Nyquist floor across **68.6%** of consensus atoms and **81.5%** of local atoms (**66.1%** of local peptide atoms!).
- **Peptide local resolution:** All three arms dramatically sharpen cortistatin-14 in local refinement (`2.21–2.27 Å` median vs `3.00 Å` published), with **`arm3` leading both consensus (`2.81 Å`) and local (`2.21 Å`) peptide local resolution**.
- **Capped-Nyquist figures (`figs/locres_*_capped`):** `out/locres_cap.json` flags voxels within `0.02 Å` of Nyquist as neutral grey (`#9A9A9A`), visually highlighting `arm1`'s Nyquist clipping against `arm2` and `arm3`'s unclipped `0.91 Å/px` maps.
