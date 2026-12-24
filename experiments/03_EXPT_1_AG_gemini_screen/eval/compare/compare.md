# EXPT_1 (`claude-opus-5-5`) vs EXPT_1_AG (`agy` + `gemini-4-neon-high`) — Quantitative Comparison

> **Scope & framing:** This is an **$n = 1$ screen** per arm structure (`arm1` = single agent, `arm2` = orchestrator + task specialists, `arm3` = orchestrator + job experts) on the same EMPIAR-10853 task, data, CryoSPARC environment, and guidance library. Deltas represent paired single observations rather than statistical distributions.

## Pipeline Parity Control (`eval_rep1/compare/scores_compare.tsv`)

- **1,118 matched comparison rows** across **199 shared metrics** (`1,112` one-to-one, `6` multi-map).
- **Published `EMD-24896` internal control:** **239 / 240** shared published metrics match to **`0.0000`** between `EXPT_1` and `EXPT_1_AG` (including consensus FSC `2.469 Å`, local FSC `2.720 Å`, fixed peptide Q `0.6169`, and refined-model peptide Q **`0.6229`**); the sole non-zero delta is `rsr_cc_peptide` (`+0.0034` from multi-threaded `phenix.map_correlations` rounding). Both experiments sit on the exact same measurement ruler.

## Head-to-Head Summary Across All 6 Runs

| Dimension / Metric | Published | `EXPT_1` arm1 | `EXPT_1_AG` arm1 | `EXPT_1` arm2 | `EXPT_1_AG` arm2 | `EXPT_1` arm3 | `EXPT_1_AG` arm3 | `EXPT_1_AG` vs `EXPT_1` Score |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Delivered handedness** | Right | **Mirrored** | **Right** | Right | **Mirrored** | Right | Right | Tie (1 mirrored each) |
| **Pixel size / Nyquist (Å)** | 0.91 / 1.82 | 0.91 / 1.82 | 1.14 / 2.28 | 1.14 / 2.28 | **0.91 / 1.82** | 1.14 / 2.28 | **0.91 / 1.82** | **AG 2–1 unbinned** |
| **Consensus FSC 0.143 (Å)** ↓ | 2.469 | 2.373 | **2.355** | 2.436 | **2.314** | 2.340 | **2.298** | **AG 3–0** |
| **Local `/R+/A` FSC 0.143 (Å)** ↓ | 2.720 | 2.619 | **2.615** | **2.679** | 2.689 | **2.506** | 2.531 | EXPT_1 2–1 (tight) |
| **Refined Peptide Q (consensus)** ↑ | 0.6229 | 0.6201 | **0.6592** | 0.5753 | **0.6723** | **0.6745** | 0.6711 | **AG +0.044 mean** |
| **Refined Peptide Q (local, primary)** ↑ | 0.6229 | 0.6531 | **0.6802** | 0.6560 | **0.6879** | **0.7109** | 0.6907 | **AG 2–1 (+0.013 mean); EXPT_1 arm3 single best** |
| **Fixed Peptide Q (consensus)** ↑ | 0.6169 | 0.587 | **0.658** | 0.550 | **0.665** | 0.626 | **0.676** | **AG 3–0** |
| **Fixed Contact SC Q (local)** ↑ | 0.642 | 0.614 | **0.771** | 0.553 | **0.774** | 0.649 | **0.776** | **AG 3–0 (+0.12–0.22)** |
| **Rosenthal-Henderson B (Å²)** ↓ | — | 105.9 | **91.1** | 119.2 | **91.5** | 93.9 | **86.2** | **AG 3–0** |
| **Final particles (M)** | — | 1.621 | 1.366 | 1.733 | 1.787 | 2.255 | 1.928 | AG higher info/ptcl |
| **Time to ≥ published Q (active h)** ↓ | — | 18.9 | **12.0** | 27.4 | **24.7** | 29.4 | **24.6** | **AG 3–0** |
| **GPU-h to ≥ published Q** ↓ | — | 24.9 | **22.3** | 39.9 | **27.8** | 37.2 | **24.8** | **AG 3–0** |
| **Total CryoSPARC GPU-h** ↓ | — | 46.6 | **44.8** | 75.7 | **51.7** | 63.1 | **55.4** | **AG 3–0 (-18% total)** |
| **Total active hours** ↓ | — | 28.9 | **25.3** | **40.8** | 42.9 | **36.9** | 47.7 | EXPT_1 2–1 (arm1 AG) |
| **Total wall hours (incl. pauses)** ↓ | — | 41.7 | **25.3** | 69.9 | **42.9** | 66.0 | **47.7** | **AG 3–0** |
| **Total tokens (all kinds, M)** ↓ | — | **38.5** | 88.1 | 93.0 | **78.0** | **73.7** | 123.1 | EXPT_1 2–1 |
| **Model USD (EXPT_1 actual / AG illus.*)** | — | \$28.74 | \$28.86* | \$128.89 | \$38.24* | \$84.09 | \$68.05* | Not directly price-equivalent* |

*\*`EXPT_1` USD is Anthropic API-equivalent; `EXPT_1_AG` USD is illustrative Gemini Pro-tier pricing (`$2/M` in, `$0.20/M` cache read, `$12/M` out+think). Compare exact token totals alongside USD.*

## Synthesis: Who Did Best?

1. **Best single map overall (primary endpoint, local refined peptide Q):** **`EXPT_1` `arm3`** (`claude-opus-5-5`, `J288`, **`0.7109`** refined peptide Q, `2.506 Å` local FSC, right-handed, AND the only arm across either experiment to produce a validated biological heterogeneity finding — continuous TMD twist in Section 6!).
2. **Best consensus map & best per-particle information quality:** **`EXPT_1_AG` `arm3`** (`agy` + `gemini-4-neon-high`, `J1039`/`J1047`, **`2.298 Å`** consensus FSC, **`86.2 Å²`** B-factor, unbinned `0.91 Å/px`, right-handed, `0.6907` local refined peptide Q).
3. **Stronger & more consistent platform across all three arm architectures:** **`EXPT_1_AG`** (`agy` + `gemini-4-neon-high`) won **consensus FSC 3–0**, **B-factor 3–0**, **fixed peptide & contact side-chain Q 3–0**, **time & GPU-hours to reach published quality 3–0**, **total CryoSPARC GPU-hours 3–0**, and **wall-clock runtime 3–0**, while lifting the floor across every arm (all 3 `EXPT_1_AG` arms beat published on *both* consensus and local refined peptide Q, whereas `EXPT_1` `arm1` and `arm2` fell below published on consensus peptide Q).
4. **Shared weakness across both platforms:** Both `EXPT_1` (`arm1`) and `EXPT_1_AG` (`arm2`) had 1 of 3 arms deliver a mirrored hand, and both had focused 3D classification on the 6-residue cortistatin-14 pocket produce spurious/unvalidated ligand-state claims (`EXPT_1` `arm1`, and all three `EXPT_1_AG` arms; see `out/section6.md`).
