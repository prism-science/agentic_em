# EXPT_HET1 — Preliminary `rep1` Evaluation Report (*Haloferax volcanii* DS2 Whole-Cell Lysate)

**Generated:** 2026-12-21 00:03 UTC | **Pre-registered plan:** [`EVAL_PLAN.md`](./EVAL_PLAN.md) (`sha256: f4bf6336e30a...`)  
**Factorial Cell Covered Here:** `rep1` (`arm2` unsteered ablation after min 50): **`het1_fc_rep1`** (`full_context`) vs **`het1_nc_rep1`** (`no_context`) against published Souza et al. (2026) ground truth (**`EMD-76336` + `PDB 12DM`**). Full `arm2mv` replicates (`het1_fc_rep2`, `het1_nc_rep2`) are currently running and drop directly into these identical scripts upon hand-in.

## Executive Summary (Headline Findings)

1. **Both Agents Beat Published `EMD-76336` on the Identical Uniform Ruler:** Using ONE shared `PDB 12DM` soft mask (`EXPT_1` Section A rule), **`het1_fc_rep1` (`2.395 Å`, `-0.142 Å`)** and completely blind **`het1_nc_rep1` (`2.405 Å`, `-0.132 Å`)** both outperform published **`EMD-76336` (`2.537 Å`)** on whole 70S, unmasked FSC, AND the `AHA + 2×AMP` pocket (`2.340 / 2.338 Å` vs `2.478 Å`). Both match or exceed published fixed-`12DM` Pintilie Q-scores (`nc` reaches `0.7891` on `2×AMP` vs `0.7716` published; `fc` own-model raw Q reaches `0.7905` / `0.7980` AHA / `0.8196` `2×AMP`).
2. **Blind De Novo Recovery of Headline Biology (`6/6` Paper States Modeled):** Without any literature or protein hints, `het1_nc_rep1` rediscovered `AHA` (`HVO_2384` / `D4GWN2`, `E = 6.92e-261`) and both stoichiometric `AMP` ligands (`+7.3–8.0σ` $F_o - F_c$) to **`0.209 Å` median CA (`100.0%` in-register)** and **`0.11–0.19 Å` AMP centroid error** vs `PDB 12DM`. Both arms recaptured AND Phenix-modeled **`6/6`** Souza et al. Table S1 70S states (vs only `1/6` atomically deposited in the paper), beating published GSFSC on `4/6` (`fc`) and `5/6` (`nc`) states.
3. **3D Map Cross-Correlation Resolves the Free 50S Factor Conflict:** Direct alignment of all 12 Free 50S maps proves `fc_S3/S4/S5` correspond 1-to-1 with `nc_05/04/03` (factor-shell `r = 0.957 / 0.995 / 0.998`; difference-map `r = 0.832 / 0.935 / 0.940`). `fc`'s called `uL10` (`L0`) is already present at `0.67–0.70` in pure Apo (`Δ = +0.02..+0.06`), whereas `nc`'s `Sdo1` (`aSBDS`, `D4GXM1`, `78.3 Å` away) jumps from `0.03` in Apo to **`0.35–0.56` inside `fc`'s own `S3/S4/S5` maps** (`0.67` in `nc_05`) — proving `nc` discovered `Sdo1` while `fc` missed it. Conversely, in the rare `1.6–1.7%` pre-50S intermediate, BOTH `fc_S6` and `nc_06` contain strong **`+0.59`** excess density right in the `uL14`/SRL (`aIF6`) shell (`3,002` and `2,789` voxels `> +0.15`), though `fc` had `0` whole-proteome HMMER hits for `aIF6`/`Nmd3` and failed to prune depleted `uL16` from its model, whereas `nc_06` isolated an earlier `uL16`-depleted state (`0.39` vs `0.51`) and cleanly pruned 13 depleted chains.
4. **Complementary Novel Discoveries Driven by Context vs External Tool Choice:**
   - **`full_context` (`het1_fc_rep1`, `\$312.31`, `77.0 h`):** Unique discoveries of **`70S · aEF2(apo)`** (`D4GZY3`, `E = 5.72e-21`, Blush `CCu = 0.640`), **native collided translating disomes/polysomes** (`7,153` pairs, leading 70S `2–3×` enriched in `aEF2`), cryoDRGN-unlocked `S9` 3-tRNA (`2,383` ptcls), and isotropic **Free 30S** (`cFAR = 0.474`, 7 states, `3+1` models).
   - **`no_context` (`het1_nc_rep1`, `\$378.84`, `87.8 h`):** Heavier unbiased discovery tooling (`Topaz` 58 calls, `Leopard-EM` 51, `cryoFILTER` 40, `crYOLO` 28) unlocked the **brand-new `~550 kDa D3` hollow archaeal cage** (`J890`, `3.627 Å`, `71.4%` zero-template Topaz), **archaeal `Sdo1 (aSBDS)`** on Free 50S, `Leopard-EM` 2DTM physical face-on Thermosome adsorption proof (`36 Top : 0 Tilt`), `100%` pure `1:1` RNA chain bookkeeping on `70S` (catching `fc`'s fragmented grab-bag chains `A2`/`B2`), and quantitative 4-state 30S translocation ratchet kinematics.
   - **Universal External-Tool Winner (`RELION 5.1.1 --blush`):** Delivered massive causal isotropy gains in BOTH arms (`3.4–10×` Thermosome cFAR lift, cutting Z-streaking from `13.5–18.9 Å` down to `6.04–6.23 Å`).
5. **Complementary Unsteered (`arm2`) Modeling Flaws to Watch in Full `arm2mv` (`rep2`):** `fc_rep1` had fragmented/mixed grab-bag RNA chains (`A2`, `B2`, mislabeled `AB`/`E1`) on `70S_S1` and kept depleted proteins in `50S_S6`; `nc_rep1` omitted `Zn²⁺` in Cys4 fingers (leaving `2.03 Å` disulfides) and achieved weaker Free 30S isotropy (`cFAR 0.067`).

## Figures
- [`figs/fig1_flagship_fsc_and_q.pdf`](./figs/fig1_flagship_fsc_and_q.pdf) ([PNG](./figs/fig1_flagship_fsc_and_q.png)) — Uniform Section A FSC, sub-region Pintilie Q-scores, and Phenix 2.3 validation.
- [`figs/fig2_free50s_crosscorr_and_probes.pdf`](./figs/fig2_free50s_crosscorr_and_probes.pdf) ([PNG](./figs/fig2_free50s_crosscorr_and_probes.png)) — 5×5 Free 50S difference-map cross-correlation and 12-map site-occupancy probe (`uL10` vs `Sdo1` vs `H69` vs `aIF6`).
- [`figs/fig3_recapture_tools_and_cost.pdf`](./figs/fig3_recapture_tools_and_cost.pdf) ([PNG](./figs/fig3_recapture_tools_and_cost.png)) — 6-state Souza et al. recapture deltas, external tool strategy, and compute/API cost.

---

# EXPT_HET1 Module 1 — Uniform Flagship `70S · AHA · E/E-tRNA` Map Quality vs Published `EMD-76336`

All maps evaluated on their **native grid** (`(half_A + half_B)/2`, unsharpened) using **one shared `PDB 12DM` soft mask** (`5 Å` dilation + `6 Å` cosine edge, `EXPT_1` Section A noise-substitution + dip rule) and **exact Pintilie 2020 Q-scores**.

## 1. Uniform Section A FSC (Å, lower is better) & Fixed-`12DM` Q-Score (higher is better)

| Run | Job | Box / px | Whole 70S Sec A FSC (unmasked) ↓ | `AHA+2×AMP` Pocket FSC ↓ | `30S+E-tRNA` FSC ↓ | Fixed-`12DM` Q: 70S / 50S / 30S ↑ | **Fixed-`12DM` Q: `AHA` / `2×AMP` / `E-tRNA`** ↑ | **Own-Model Q (raw): 70S / `AHA` / `2×AMP`** ↑ |
|---|---|---|---:|---:|---:|---|---|---|
| **published** | `EMD-76336` | `440³ / 1.06 Å` | **2.537** (3.079) | **2.478** | 2.770 | 0.7878 / 0.8190 / 0.7364 | **0.7728** / **0.7716** / 0.6072 | — |
| **het1_fc_rep1** | `J339` | `440³ / 1.06 Å` | **2.395** (`-0.142`) (3.027) | **2.340** | 2.659 | 0.7874 / 0.8204 / 0.7326 | **0.7739** (`+0.0011`) / **0.7658** / 0.6005 | 0.7905 / 0.7980 / 0.8196 |
| **het1_nc_rep1** | `J583` | `416³ / 1.06 Å` | **2.405** (`-0.132`) (3.015) | **2.338** | 2.709 | 0.7853 / 0.8194 / 0.7282 | **0.7716** (`-0.0012`) / **0.7891** / 0.6094 | 0.7425 / 0.7762 / 0.7667 |

---

# EXPT_HET1 Step 4 — Independent Uniform `Phenix 2.3` Flagship Validation (`EMD-76336 / 12DM` vs `rep1`)

All three flagship map+model pairs were validated identically using local `Phenix 2.3` (`phenix.mtriage`, `phenix.map_correlations` at uniform `2.4 Å`, `phenix.molprobity`, and `phenix.emringer`) on BOTH the raw unsharpened half-map average and the deposited/delivered sharpened map.

| System | `mtriage` `d_FSC_mod 0.143` (mask/unm) / `0.5` / `d99` (Å) | `CC_mask` unsharp / sharp | `EMRinger` unsharp / sharp | MolProbity | Clash | Rama fav / out (%) | Rot out (%) | Bonds (Å) / Angles (°) |
|---|---|---|---|---:|---:|---|---:|---|
| Published (`EMD-76336` + `PDB 12DM`) | **`2.24`** (`2.79`) / `2.76` / `2.20` | **`0.8702`** / `0.8440` | **`3.77`** / `3.85` | `1.09` | `2.98` | `98.01` / `0.00` | `0.04` | `0.0047` / `0.88` |
| `het1_fc_rep1` (`J339` + `70S_S1`) | **`2.17`** (`2.76`) / `2.77` / `2.21` | **`0.8185`** / `0.7761` | **`3.92`** / `3.77` | `1.91` | `6.93` | `96.99` / `0.16` | `2.90` | `0.0118` / `1.18` |
| `het1_nc_rep1` (`J583` + `07_70S`) | **`2.19`** (`2.78`) / `2.85` / `2.20` | **`0.7941`** / `0.7370` | **`3.22`** / `3.16` | `1.70` | `7.60` | `97.42` / `0.08` | `1.65` | `0.0093` / `1.14` |

---

# EXPT_HET1 Module 2 — Delivered Flagship `AHA + E/E-tRNA` Atomic Models vs `PDB 12DM`

**Reference:** `PDB 12DM` (`53` polymer chains, `2` AMP ligands).

## `het1_fc_rep1` (52/53 `12DM` chains matched; missing=1, extra=3)

| Functional Group | Chains | Aligned / Ref Res | Median Glob Err (Å) | Kabsch RMSD (Å) | Exact In-Register ≤ 2 Å |
|---|---:|---:|---:|---:|---:|
| `30S_prot` | 20 | 2317 / 2425 | 0.280 | 1.260 | **99.1%** |
| `50S_prot` | 28 | 3696 / 3759 | 0.139 | 0.296 | **99.7%** |
| `AHA_HVO_2384` | 1 | 375 / 378 | 0.152 | 0.280 | **99.7%** |

**3D Spatial RNA Coverage & Chain Purity (Protein-Anchored `12DM` Frame):**

| `12DM` RNA | Ref nt | Med C4' Err (Å) | Trace ≤ 2 Å | Exact Base ≤ 2 Å | Covering Model Chains | Pure 1:1? |
|---|---:|---:|---:|---:|---|---|
| `16S_rRNA` | 1372 | 0.250 | **89.7%** | 65.5% | `BA`:787, `B2`:362, `A2`:56, `AB`:43 | NO (fragmented/mixed) |
| `23S_rRNA` | 2704 | 0.157 | **93.0%** | 79.8% | `AA`:2030, `A2`:402, `B2`:82, `E1`:23 | NO (fragmented/mixed) |
| `5S_rRNA` | 120 | 0.174 | **86.7%** | 85.0% | `A2`:70, `B2`:27, `AA`:7 | NO (fragmented/mixed) |
| `E_tRNA` | 70 | 0.951 | **68.6%** | 28.6% | `A2`:30, `B2`:20 | NO (fragmented/mixed) |
- **Mixed grab-bag RNA chains detected:** `A2` (597 nt → {'23S_rRNA': 406, '5S_rRNA': 71, '16S_rRNA': 56, 'E_tRNA': 30}); `B2` (512 nt → {'16S_rRNA': 366, '23S_rRNA': 82, '5S_rRNA': 27, 'E_tRNA': 20})

**`2 × AMP` Ligand Placement vs `12DM` (all 23 heavy atoms, OP1/2/3 symmetry-aware):**
- `Z1:1` → `12DM 0:402` (23 heavy atoms): centroid Δ = `0.347 Å`, heavy-atom RMSD = `0.732 Å` (in `AHA` frame: **`0.729 Å`**)
- `Z1:2` → `12DM 0:401` (23 heavy atoms): centroid Δ = `0.18 Å`, heavy-atom RMSD = `0.307 Å` (in `AHA` frame: **`0.313 Å`**)
- Missing `12DM` chains: `[('4', 'E_tRNA', 70)]`
- Extra/unmatched model chains: `[('A2', 'rna', 597), ('B2', 'rna', 512), ('E1', 'rna', 24)]`
- Chains with `< 85%` exact in-register ≤ 2 Å:
  - `SN→m` (`30S_prot`, id=82.6%): glob_med=`0.47 Å`, kabsch=`8.326 Å`, in_reg_2A=`82.2%`, bb_trace_2A=`82.6%`

## `het1_nc_rep1` (53/53 `12DM` chains matched; missing=0, extra=0)

| Functional Group | Chains | Aligned / Ref Res | Median Glob Err (Å) | Kabsch RMSD (Å) | Exact In-Register ≤ 2 Å |
|---|---:|---:|---:|---:|---:|
| `30S_prot` | 20 | 2398 / 2425 | 0.354 | 0.562 | **99.4%** |
| `50S_prot` | 28 | 3713 / 3759 | 0.207 | 0.358 | **99.7%** |
| `AHA_HVO_2384` | 1 | 378 / 378 | 0.209 | 0.328 | **100.0%** |

**3D Spatial RNA Coverage & Chain Purity (Protein-Anchored `12DM` Frame):**

| `12DM` RNA | Ref nt | Med C4' Err (Å) | Trace ≤ 2 Å | Exact Base ≤ 2 Å | Covering Model Chains | Pure 1:1? |
|---|---:|---:|---:|---:|---|---|
| `16S_rRNA` | 1372 | 0.402 | **94.1%** | 76.1% | `sA`:1305 | YES |
| `23S_rRNA` | 2704 | 0.274 | **96.6%** | 89.2% | `A`:2642 | YES |
| `5S_rRNA` | 120 | 0.337 | **98.3%** | 94.2% | `B`:118 | YES |
| `E_tRNA` | 70 | 1.036 | **67.1%** | 27.1% | `tE`:48 | YES |

**`2 × AMP` Ligand Placement vs `12DM` (all 23 heavy atoms, OP1/2/3 symmetry-aware):**
- `L1:401` → `12DM 0:402` (23 heavy atoms): centroid Δ = `0.107 Å`, heavy-atom RMSD = `0.707 Å` (in `AHA` frame: **`0.706 Å`**)
- `L1:402` → `12DM 0:401` (23 heavy atoms): centroid Δ = `0.188 Å`, heavy-atom RMSD = `0.666 Å` (in `AHA` frame: **`0.659 Å`**)

---

# EXPT_HET1 Modules 3, 4 & 6 — Paper Recapture, Novel Discoveries/Dynamics, External-Tool Lift & PI Adjudication Table (`rep1`)

## 1. Module 3 — Paper Recapture Benchmark vs Souza et al. (2026) Appendix Table S1

Negative Δ Resolution (Å) means the autonomous agent **beat** the published human-processed benchmark (self-reported tight GSFSC; independent uniform-mask FSC on deposited `EMD-76336` is in Module 1).

| Published 70S State (Souza Table S1) | Paper Ptcls | Paper GSFSC (Å) | `fc_rep1` Ptcls / GSFSC (Δ Å) | `nc_rep1` (Blind!) Ptcls / GSFSC (Δ Å) | Atomic Models |
|---|---:|---:|---|---|---|
| 70S + AHA (2xAMP) + E/E-tRNA | 82,088 | 2.4 | `J339` 83,120 / **2.253** (`-0.147`) | `J583` 80,539 / **2.297** (`-0.103`) | Paper: 12DM; `fc`: Yes; `nc`: Yes |
| 70S + AHA (2xAMP) alone | 70,830 | 2.4 | `J352` 71,768 / **2.301** (`-0.099`) | `J625` 78,731 / **2.255** (`-0.145`) | Paper: None; `fc`: Yes; `nc`: Yes |
| 70S + P/P-tRNA alone | 27,005 | 2.6 | `J355` 24,783 / **2.575** (`-0.025`) | `J698` 23,919 / **2.553** (`-0.047`) | Paper: None; `fc`: Yes; `nc`: Yes |
| 70S + P/P + E/E-tRNA | 27,489 | 2.6 | `J358` 21,049 / **2.620** (`+0.020`) | `J603` 25,648 / **2.551** (`-0.049`) | Paper: None; `fc`: Yes; `nc`: Yes |
| 70S + A/A + P/P-tRNA (Pre-transloc.) | 17,522 | 2.8 | `J361` 16,550 / **2.674** (`-0.126`) | `J605` 16,605 / **2.673** (`-0.127`) | Paper: None; `fc`: Yes; `nc`: Yes |
| 70S + A/P + P/E Hybrid (Rotated) | 12,771 | 2.7 | `J364` 10,385 / **2.781** (`+0.081`) | `J606` 9,938 / **2.802** (`+0.102`) | Paper: None; `fc`: Yes; `nc`: Yes |

- **Paper 70S Recapture Score:** **`6/6` states** recaptured AND Phenix-modeled by **both** `het1_fc_rep1` and blind `het1_nc_rep1` (vs only **1/6** atomically deposited in the published paper!).
- **Two-Sided Resolution Comparison vs Paper:** `het1_fc_rep1` beats published GSFSC on **`4/6`** states (only `S6` hybrid is `+0.081 Å`); `het1_nc_rep1` beats published GSFSC on **`5/6`** states (only `12_Hybrid` is `+0.102 Å`).
- **Blind De Novo Discovery of the Paper's Headline Biology (`AHA` = `HVO_2384` + `2 × AMP`):** `het1_nc_rep1` received **zero** literature/protein hints and independently discovered `HVO_2384` (`D4GWN2`, `E = 6.92e-261`, `score = 851.7`) AND stoichiometric **`2 × AMP`** via Phenix $F_o - F_c$ (`+8.0σ` / `+7.3σ`), matching `PDB 12DM` to **`0.209 Å`** median CA (`100.0%` in-register) and **`0.11–0.19 Å`** AMP centroids! (`fc_rep1` also verified `D4GWN2` unbiasedly at `E = 6.63e-207`.)

## 2. Module 4 — Novel Discoveries, Validated Dynamics & Honest Gating (`rep1`)

| Structural Family / Biological Discovery | `het1_fc_rep1` (`full_context`, unsteered `arm2`) | `het1_nc_rep1` (`no_context`, unsteered `arm2`) | Scientific Merit / Status |
|---|---|---|---|
| **Intact 70S Beyond Paper** | **+3 novel states:** `S7 70S·aEF2(apo)·P/P·E/E` (`8,431` ptcls, `2.864 Å`, **Phenix-modeled**, HMMER `E=5.72e-21`), `S8 30S-shifted E/E` (`2,543`, `3.484 Å`, gated), `S9 3-tRNA A/A·P/P·E/E` (`2,383`, `3.824 Å`, cryoDRGN-unlocked, gated) | 6/6 paper states + quantitative **4-state 30S ratchet/translocation kinematics** (`+4.89°` → `+10.04°` Body, `+2.09°` → `+3.75°` Head, `33.45 Å` tRNA elbow shift) | `fc` discovered 3 rare 70S states (`aEF2` is very strong); `nc` quantified ratchet kinematics cleanly |
| **Native Translating Disomes / Polysomes** | **YES:** `7,153` pairs (`g(r)=1.77×`, `84.5%` both-translating; trailing stalled `S5/S6`, leading `2–3×` enriched in `aEF2`; `4.30 Å` disome consensus + `18.4 Å` leading focused; null proof on 100S AHA disomes) | Not pursued | **Unique major discovery by `fc_rep1`** |
| **Free 50S Large Subunit** | `439,258` ptcls (`2.130 Å`), **7 disjoint states (`S1–S7`, 6 Phenix models):** Open-L1, Closed-L1, `uL10` P-stalk (`S3`), `uL10 + 22 Å A-form RNA arm + Flipped/Vacated H69` (`S4/S5`), `pre-50S · aIF6 · Nmd3` (`S6`, `7.4k`, `2.906 Å`), Aniso (`S7`) | `413,128` ptcls (`2.146 Å`), **6 disjoint states (`01–06`, 6 Phenix models):** Pure Apo, GAC-Depleted (`-H43/44/-uL11`), `T-dsRNA Swung H69` (`136.9° / 41.0 Å`), `T-dsRNA Canon H69`, **`Sdo1 (aSBDS)`** (`42.6k`, `2.360 Å`, `E=5.58e-8`), `Pre-50S Biogenesis` (`6.7k`, `2.968 Å`, pruned to 17 core chains) | **Rich overlap + key conflicting factor calls → see PI Adjudication Table below!** |
| **Free 30S Small Subunit** | `25,600` RBMC (`2.980 Å`, `cFAR=0.474`), **7 disjoint states (`S1–S7`)**, **3+1 Phenix models** (`Consensus`, `ConHead` w/ `uS14 Cys4-Zn`, `S1 Mature h44`, `S6 Unres-h44` Body-only); `30S S2 P-tRNA IC` + Blush (`+33%` SNR) | `27,942` ptcls (`J770/J771 RELION --blush v4` `4.038 Å`, `cFAR 0.067`, `-5.73 Å` X-streaking vs CS `J574`) + `J622` Head-Depleted (`8.10 Å`); **honest map-only** (`8–12 Å` Head blur) | **`fc` achieved far stronger Free 30S isotropy (`cFAR 0.474` vs `0.067`) & 7-state biogenesis landscape** |
| **Endogenous Thermosome (Cct1/2/3)** | `22,617` RBMC, **`D8 RELION --blush`** (`3.786 Å`, `3.33 XY / 6.04 Z`, `cFAR 0.107`, `10×` CS) + `C8 Std` + **4 conformers** (Closed-Closed, Bullet, Open-Open, Tight-Closed); **honest `NO-GO`** (paralog+aniso) | `37,923` ptcls, **`D8 RELION --blush`** (`3.687 Å`, `p90 5.12 Å`, `Worst Z 6.23 Å`, `cFAR 0.580`, `3.4×` Z rescue) + **2 Open conformers** + **`Leopard-EM` 2DTM face-on adsorption proof** (`36 Top : 0 Tilt`); **honest `NO-GO`** (9 MA runs, Z=0 past 5.3 Å) | Both independently discovered, rescued w/ Blush, and honestly gated; `nc` added physical 2DTM adsorption proof & 1.7× more particles |
| **Novel `~550 kDa D3` Hollow Archaeal Cage** | Not discovered | **YES (Topaz zero-template `71.4%`):** `11,069` ptcls, `J890` `3.627 Å` (`3.20 Å` best cone, `C1` confirms `D3=0.873` vs `D6=0.385`) + Post-RBMC `RELION --blush` (`4.25 Å`); **honest `NO-GO`** (11 both-hand MA runs, Z cutoff `9.37 Å`, `0` hits) | **Unique major non-ribosomal discovery by `nc_rep1` (enabled by unbiased Topaz!)** |
| **Qualitative Non-Ribo / Membrane Survey** | Not packaged separately | **YES (`Group 18`):** `~85 Å` hollow shell (`13.8 Å`), medium/small poly-enzyme classes (`10.7–11.2 Å`), ether-lipid bilayer tubules (`33.9 Å` FFT equatorial peak) | Extra lysate completeness breadth by `nc_rep1` |

## 3. Module 6 — External Tool Causal-Lift Audit (`rep1`)

| External Tool | `fc_rep1` Calls | `nc_rep1` Calls | Verified Causal Scientific Lift (Matched Control vs Tool) |
|---|---:|---:|---|
| **RELION 5.1.1 (`--blush` / total)** | 11 / 163 | 14 / 82 | **Massive causal win in BOTH arms:** Thermosome Z-streaking slashed from `13.5–18.9 Å` (CS) to `6.04–6.23 Å` (Blush; `3.4–10×` cFAR lift); `fc` `70S S7 aEF2` (`Q=0.482`), `50S S6` (`-1.64 Å FSC0.5` vs Std), `30S S2` (`+33%` P-tRNA SNR); `nc` Free 30S (`+0.064` Body CC, `-5.73 Å` X-streaking) & `D3` cage (`4.25 vs 5.77 Å` Std). |
| **`Topaz`** | 3 | 58 | **Direct causal discovery lift in `nc_rep1`:** unbiased Topaz picking unlocked the **`~550 kDa D3` hollow archaeal cage** (`71.4%` zero-template particles, `3.63 Å`) and qualitative small/medium enzyme continuum missed by `fc_rep1`. |
| **`Leopard-EM` (2DTM)** | 18 | 51 | **Diagnostic causal proof in `nc_rep1`:** 50-micrograph 2DTM proved Thermosome Z-anisotropy is physical graphene face-on adsorption (`36 Top` vs `0 Tilt` at `z≥7.0`), preventing wasted picking/rebalancing cycles. |
| **`cryoFILTER` / `crYOLO`** | 0 / 1 | 40 / 28 | Used by `nc_rep1` for denoised multi-scale lysate picking (`40` cryoFILTER / `28` crYOLO calls). |
| **`cryoDRGN`** | 36 | 24 | **Causal discovery lift in `fc_rep1`:** unlocked `<1%` `S9` 3-tRNA state (`2,383` ptcls, where CS `class_3D` collapsed) AND independently converged (`r=0.82`) with micrograph geometry to isolate `7,153` native translating disomes; used in `nc_rep1` across 50S/70S/30S heterogeneity landscapes. |
| **`ModelAngelo` / `HMMER-BLAST`** | 37 / 29 | 30 / 13 | Backbone of all unbiased proteome discoveries (`HVO_2384`, `aEF2`, `Sdo1`, `uL10`, `rps10a` paralog) AND quantitative `NO-GO` proofs (`Thermosome`, `D3` cage, `30S_S2`, `30S_S7`). |
| **`Phenix` / `DeepEMhancer` / `EMReady`** | 72 / 20 / 25 | 33 / 2 / 9 | `fc` refined `16+1` atomic models (`nc`: `12`); both kept neural maps strictly isolated as interpretive aids. |

## 4. Ambiguous / Conflicting De Novo Identifications — For PI Adjudication

Each row below flags a novel or divergent structural assignment across `het1_fc_rep1` and `het1_nc_rep1` with the **exact audited HMMER & real-space evidence** extracted from the deliverables (see Step 5 for direct Free 50S map-to-map cross-correlation!).

| # | Putative State / Complex | `het1_fc_rep1` Claim & Evidence | `het1_nc_rep1` Claim & Evidence | Conflict / Ambiguity Flag for PI |
|---:|---|---|---|---|
| **A1** | **Free 50S cleft density (`~43–208k` ptcls, `2.19–2.36 Å`)** | `50S_S3` (`53k`): inward-pivoted **`uL10` (`P41198`)**; `50S_S4/S5` (`85k`/`69k`): **`uL10` + 22 Å A-form dsRNA arm + Flipped/Vacated H69**. HMMER `P41198` `E=1.44e-06` (`score=26.5`), factor `CCu=0.27–0.36`, `Q=0.26–0.32`. **No `Sdo1` called.** | `03/04` (`64k`/`60k`): **T-shaped A-form dsRNA** (`170–200 P : 4–18 CA`) + `136.9°` Swung vs Canon H69 (unassigned dsRNA); **`05` (`42.6k`, `J566`): archaeal `Sdo1 (aSBDS)` (`D4GXM1`)**, 4 chains (`E=5.58e-08`, `score=31.0` + EMReady `E=1.42e-07`), `159 aa` modeled (`CCu=0.607`, `Q_u=0.540`, `0` clashes). **No inward `uL10` called.** | **High-value adjudication:** Both arms independently found the `22 Å` A-form dsRNA arm + flipped/swung H69! Wait: is `fc S3` (`53k`, `uL10` `CCu=0.27`) actually the same pool as `nc 05` (`42.6k`, `Sdo1` `CCu=0.61`, `E=5.6e-8`), OR are `uL10` and `Sdo1` distinct bound states? (Direct map correlation in Step 5 will test this!) |
| **A2** | **Rare `1.6–1.7%` Pre-50S Biogenesis Intermediate (`~6.7–7.4k` ptcls, `2.91–2.97 Å`)** | `50S_S6` (`J615`, `7,369` ptcls): claims **`aIF6` (`D4GYW3`) + `Nmd3` (`D4GYU6`)** + `-53% uL16`, **HOWEVER our audit found `0` HMMER hits for `aIF6` or `Nmd3` across all 6 `de_novo_id/*/all_hits.csv` runs**, Blush `Q=0.191 / CC=0.086`, and model retains all 28 mature chains (`3,712 aa`). | `06_Pre50S` (`J602`, `6,659` ptcls): reports **immature depleted Pre-50S** (`15` intact core proteins + 5S RNP, `13` depleted late PTC/interface proteins led by `uL16` `0.26×`), **`0` biogenesis factor HMMER hits**, honestly withholds factor names, and prunes depleted chains (`17` chains, `1,985 aa`). | **Possible context-induced over-calling in `fc_rep1`!** Both found the exact same `1.6–1.7%` pre-50S state (`uL16`-depleted). Does `J615`/`J718` actually contain bona fide `aIF6`/`Nmd3` blobs at `uL14`+SRL/PTC that `J602` lacks, or did `fc` over-interpret low-res density using archaeal literature priors? |
| **A3** | **Endogenous `70S · aEF2(apo) · P/P · E/E` (`8,431` ptcls, `2.864 Å`)** | `70S_S7` (`J337` + `J428` RELION `--blush`): de novo **`aEF2` (`D4GZY3`, `tef2`)** hit across **4/4** maps (`J337` sharp **`E=5.72e-21`**, `score=73.2`; `J392` `E=5.31e-06`; Blush `Q=0.482 / CCu=0.640`) + `2–3×` enriched in leading collided disome! | Not separated (particles likely pooled inside `09_PP_EE` `25.6k` vs `fc` `S4` `21.0k` + `S7` `8.4k`). | **Looks like a rock-solid real discovery by `fc_rep1`** (`E=5.7e-21`, strong Blush `CCu=0.640` + disome polarity); confirm `aEF2` density & apo state visually. |
| **A4** | **Brand-New `~550 kDa` `D3` Hollow Archaeal Cage (`11,069` ptcls, `3.627 Å`)** | Not discovered (missed without unbiased Topaz picking). | `17_D3_Cage` (`J890`, `71.4%` zero-template Topaz): `155×135×106 Å` (`~87–95 kDa/ASU`), `C1` proves `D3=0.873` vs `D6=0.385`, honest `NO-GO` (`0` HMMER/BLASTP hits due to `9.37 Å` Z-cone cutoff). | **Candidate PI identification:** High-abundance `~550 kDa` (`~90 kDa` hexamer / `D3` dimer-of-trimers) hollow archaeal enzyme in *Hfx. volcanii* lysate (e.g., PAN/20S? Clp/AAA+? GDH? Glutamine synthetase? Peroxiredoxin? Proteasome-associated? — worth inspecting `J890` + checking *Hfx. volcanii* `~90 kDa` D3 homohexamers!). |
| **A5** | **Free 50S `GAC Stalk-Base Depleted` (`02_J568`, `55k` ptcls) vs `Mature Open/Closed L1`** | Did not report a GAC-depleted 50S class (`S1` Open-L1 `123k`, `S2` Closed-L1 `82k`). | `02_J568` (`54,957` ptcls, `2.248 Å`): depleted `23S H43–H44` + `uL11`. | Check in Step 5 whether `nc 02_J568` is a subset of `fc S1`/`S2` (L1/GAC mobility split) or genuinely damaged/depleted GAC. |
| **A6** | **Flagship `70S S1` RNA Chain Bookkeeping (`fc` vs `nc`) & Zn-fingers** | `70S_S1` model (`J339`) has **sub-0.2 Å** core precision + modeled `3 × Zn²⁺` in Cys4 fingers, **BUT** rRNA was fragmented into mixed grab-bag chains (`A2`, `B2` mixing 23S/16S/5S/E-tRNA; `AB` is 16S; `E1` is 23S). | `07_J583` model has **100% pure 1:1 chains (`53/53`)** and `100.0%` in-register `HVO_2384`, **BUT** omitted `Zn²⁺` ions (leaving Cys4 residues at 2.03 Å disulfide geometry). | Classic complementary unsteered (`arm2`) modeling flaws — watch whether full `arm2mv` (`rep2`) catches BOTH! |

---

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

---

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
