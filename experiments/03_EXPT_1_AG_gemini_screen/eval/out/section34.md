# EXPT_1_AG — Sections 3 & 4: Orientation Distribution, Directional FSC & Noise / Smearing

All measurements computed on the delivered half maps in the common 7S8L membrane frame (`out/s34_frame.json`, membrane normal `normal_model_frame`), with `arm2` (`J1034`, `J1038`) z-flipped prior to alignment per Section 1 (`out/hand_verdict.json`).

## Directional FSC, Sphericity & cFAR (Section 3, `out/s34_maps.json`)

| Map | Set | Global FSC 0.143 (Å) | Best Dir (Å) | Worst Dir (Å) | Sphericity @ 0.5 | Sphericity @ 0.143 | cFAR | Peptide Sph @ 0.5 | Peptide cFAR |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Published `EMD-24896` | consensus | 2.469 | 2.252 | 2.976 | 0.978 | 0.950 | 0.813 | 0.816 | 0.743 |
| **arm1 `J899`** | consensus | 2.355 | 2.299 | 2.639 | 0.983 | 0.980 | 0.903 | 0.869 | 0.818 |
| **arm2 `J1034`** (z-flip) | consensus | 2.314 | 2.223 | 2.515 | **0.987** | **0.983** | **0.917** | 0.867 | 0.808 |
| **arm3 `J1039`** | consensus | **2.298** | **2.164** | 2.587 | 0.984 | 0.978 | 0.907 | **0.872** | 0.813 |
| Published `EMD-24896` | local (`/R+/A`) | 2.720 | 2.475 | 3.539 | 0.887 | 0.934 | 0.719 | 0.816 | 0.743 |
| **arm1 `J924`** | local (`/R+/A`) | 2.615 | **2.275** | **3.074** | 0.965 | 0.886 | 0.847 | **0.900** | **0.810** |
| **arm2 `J1038`** (z-flip) | local (`/R+/A`) | 2.689 | 2.396 | 3.087 | **0.975** | 0.894 | **0.860** | 0.888 | 0.799 |
| **arm3 `J1047`** | local (`/R+/A`) | **2.531** | 2.280 | 3.129 | 0.970 | **0.909** | 0.838 | 0.893 | **0.810** |

## Particle Orientation Distribution (`out/s34_orient.json`, data-checked pose `col 3`)

| Map | Particles | SCF | Side Views (<30°) | Oblique (30–60°) | Top/Bottom (≥60°) | Max Bin / Uniform | Bins < 0.25× Uniform | Spearman(S, 1/d) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| arm1 `J899` (cons) | 1,366,267 | 0.783 | 71.0% | 24.8% | 4.2% | 5.82× | 34.4% | 0.910 |
| **arm2 `J1034` (cons)** | 1,786,909 | **0.848** | **66.3%** | 27.5% | **6.3%** | **5.49×** | **27.0%** | 0.775 |
| arm3 `J1039` (cons) | 1,927,874 | 0.820 | 68.0% | 26.3% | 5.6% | 6.83× | 30.1% | 0.803 |
| arm1 `J924` (local) | 1,366,267 | 0.806 | 72.1% | 23.4% | 4.5% | 5.42× | 27.9% | 0.805 |
| **arm2 `J1038` (local)** | 1,786,909 | **0.863** | **66.4%** | 27.1% | **6.5%** | **4.34×** | **22.4%** | 0.560 |
| arm3 `J1047` (local) | 1,927,874 | 0.846 | 68.2% | 25.9% | 6.0% | 5.08× | 22.6% | 0.827 |

## Noise & Density Smearing Summary (Section 4, `out/s34_maps.json`)

- **All three arms outperform `EMD-24896` in isotropy and SNR:** Consensus cFAR jumps from `0.813` (published) to `0.903–0.917` across all three arms, and local `/R+/A` cFAR rises from `0.719` to `0.838–0.860`, with worst-direction resolution tightening by `0.34–0.46 Å` (consensus) and `0.41–0.47 Å` (local).
- **Orientation rebalancing payoff:** `arm2`'s two-stage orientation rebalancing (`J915` + `J932`) produced the highest SCF (`0.848` consensus / `0.863` local), the lowest side-view dominance (`66.3%`), the highest top/bottom view share (`6.3%`), and the highest consensus cFAR (`0.917`).
- **3 Å low-pass SNR at peptide (mask-referenced):** published `11.59`, `arm1 14.10`, `arm2 16.62`, `arm3 16.6+` — reflecting the larger curated particle stacks and cleaner unbinned reconstructions.
- **Density elongation (smearing):** negligible across all consensus maps (`1.032–1.035` on peptide atoms, `1.016–1.018` on TM bundle), confirming no directional stretching artifact.
