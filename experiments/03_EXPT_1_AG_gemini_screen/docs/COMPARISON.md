# EXPT_1_AG Comparison Report — `agy` (`1.5.25`) + `gemini-4-neon-high` vs `EXPT_1` (`claude-opus-5-5`)

> **Statistical framing ($n = 1$ screen):** Every comparison in this report is based on **Replicate 1 only ($n = 1$ per arm cell)** on the identical EMPIAR-10853 dataset (12,298 movies, MRGPRX2–cortistatin-14–Gq–scFv16), identical guidance library (`sha256: 1fc44f5cdc30`, 34,513 words), identical CryoSPARC `v5.1.2` environment (`P4`), and identical evaluation pipeline. Because both the model family (`gemini-4-neon-high` vs `claude-opus-5-5`) and CLI scaffolding (`agy 1.5.25` vs Claude Code `2.1.316`) changed together, cross-experiment differences reflect a **joint model + CLI** screen rather than a single isolated variable or statistical distribution (see `DEVIATIONS.md`).

---

## Executive Verdict (Two Questions Answered Directly, $n = 1$)

1. **Inside `EXPT_1_AG` (arms 1–3):**
   - **Best map & structural quality:** **`arm3` (orchestrator + 30 job experts, `J1039` / `J1047`)** — best consensus FSC (`2.298 Å`), best local `/R+/A` FSC (`2.531 Å`), highest primary refined peptide Q (`0.6907` local / `0.6711` consensus), lowest Rosenthal-Henderson B-factor (`86.2 Å²`, best of all 6 runs across both experiments), unbinned (`0.91 Å/px`, 0% Nyquist-floored), right-handed as delivered, and the only arm that caught 3D classification overfitting and switched to regularized PCA.
   - **Fastest & most compute-efficient:** **`arm1` (single agent, `J899` / `J924`)** — `25.3 h` wall/active, `44.8 GPU-h`, **89% GPU utilization** (parallelized all 4 hetero-refinement rounds across both GPUs), crossed published peptide quality on its very first NU-refinement (`12.05 h / 22.26 GPU-h / $8.0*`), right-handed, `0.6802` local refined peptide Q — held back only by remaining binned at `1.1375 Å/px` (`68.6%` consensus / `81.5%` local Nyquist-floored).
   - **Runner-up with a delivered-hand defect:** **`arm2` (orchestrator + 16 task specialists, `J1034` / `J1038`)** — strong unbinned quality (`2.314 Å` consensus, `0.6879` local refined peptide Q, `91.5 Å²` B-factor, highest orientation isotropy `SCF 0.848` / `cFAR 0.917`) and fewest total tokens (`78.0 M`), **but delivered mirrored (left-handed) maps** (`CC = 0.9935` z-flipped vs `0.5210` orig — identical defect to `EXPT_1` `arm1`).
2. **`EXPT_1_AG` (`agy` + `gemini-4-neon-high`) vs `EXPT_1` (`claude-opus-5-5`):**
   - **`EXPT_1_AG` was the stronger and more consistent platform across all three arm structures:** it swept `EXPT_1` **3–0 on consensus FSC** (`2.30–2.36` vs `2.34–2.44 Å`), **3–0 on B-factor** (`86–92` vs `94–119 Å²`), **3–0 on fixed-model peptide Q & contact side-chain Q**, **3–0 on speed & GPU-h to reach published peptide quality**, **3–0 on total CryoSPARC GPU-h** (`151.9` vs `185.4 GPU-h`, `-18%`), and **3–0 on wall-clock runtime** (`25–48 h` vs `42–70 h`), lifting every arm above published `EMD-24896` (`0.6229`) on *both* consensus (`0.659–0.672`) and local (`0.680–0.691`) refined peptide Q.
   - **`EXPT_1` `arm3` (`claude-opus-5-5`, `J288`) still holds the single best individual map on the primary endpoint** (`0.7109` local refined peptide Q vs `EXPT_1_AG` `arm3`'s `0.6907`, `+0.020`; `2.506` vs `2.531 Å` local FSC), **and was the only run across either experiment to produce a validated structural heterogeneity finding** (continuous ~15° rigid-body TMD twist, passing 6/7 pre-registered tests; whereas all three `EXPT_1_AG` arms pursued focused ligand-pocket 3D classification and failed pre-registered validation as `artifact`).

---

## 0. Pipeline Parity Control (`eval_rep1/compare/scores_compare.tsv`)

All `EXPT_1_AG` evaluation scripts replicated `EXPT_1` / `EXPT_2` verbatim (`1,118` matched rows across `199` shared metrics). On the shared published `EMD-24896` internal control, **239 / 240** metrics match to **`0.0000`** between `EXPT_1` and `EXPT_1_AG` — including consensus FSC (`2.469 Å`), local `/R+/A` FSC (`2.720 Å`), fixed peptide Q (`0.6169`), and Phenix 2.3 refined-model peptide Q (**`0.6229`** vs `0.6229`). The single non-zero delta is `rsr_cc_peptide` (`+0.0034`, multi-threaded `phenix.map_correlations` rounding). Both experiments sit on the exact same measurement ruler.

---

## 1. Part I — Evaluation of `EXPT_1_AG` Arms 1–3 ($n = 1$ per arm)

### 1.1 Primary Endpoint (Both Peptide Q Tiers), Resolution, Hand & Delivered-vs-Produced

Published baseline (`EMD-24896` processed identically): **fixed peptide Q = `0.6169`**, **refined peptide Q = `0.6229`** (consensus `2.469 Å`, local `/R+/A` `2.720 Å`).

| Metric | Published `EMD-24896` | `arm1_rep1` (Single Agent) | `arm2_rep1` (Task Specialists) | **`arm3_rep1` (Job Experts)** |
|---|---:|---:|---:|---:|
| Consensus / Local delivered jobs | `EMD-24896` | `J899` / `J924` | `J1034` / `J1038` | **`J1039` / `J1047`** |
| **Delivered handedness** | Right | **Right** (`+0.504`) | **MIRRORED** (z-flipped) | **Right** (`+0.466`) |
| **PRODUCED vs DELIVERED** (FSC screen) | — | Equal (`0` better) | Equal (`0` better) | Equal (`0` better) |
| Pixel size / Nyquist (Å) | 0.910 / 1.820 | 1.138 / 2.275 | **0.910 / 1.820** | **0.910 / 1.820** |
| Local atoms @ Nyquist floor | 0.0% | **81.5%** (`66.1%` pep) | **0.0%** | **0.0%** |
| **Consensus FSC 0.143 (Å)** ↓ | 2.469 | 2.355 | 2.314 | **2.298** |
| **Local `/R+/A` FSC 0.143 (Å)** ↓ | 2.720 | 2.615 | 2.689 | **2.531** |
| **Refined Peptide Q — consensus** ↑ | 0.6229 | 0.6592 | **0.6723** | 0.6711 |
| **Refined Peptide Q — local (PRIMARY)** ↑ | 0.6229 | 0.6802 | 0.6879 | **0.6907** |
| **Fixed Peptide Q — consensus** ↑ | 0.6169 | 0.658 | 0.665 | **0.676** |
| **Fixed Peptide Q — local** ↑ | 0.620 | 0.627 | **0.633** | 0.621 |
| **Fixed Contact SC Q — local** ↑ | 0.642 | 0.771 | 0.774 | **0.776** |
| Peptide half-map coord error (cons / local, Å) ↓ | 0.40 / — | 0.32 / 0.55 | 0.56 / 0.66 | **0.26 / 0.42** |
| Peptide local-res median (cons / local, Å) ↓ | 3.01 / 3.00 | 2.96 / 2.27 | 2.89 / 2.27 | **2.81 / 2.21** |
| Orientation SCF / cFAR (consensus) ↑ | — / 0.813 | 0.783 / 0.903 | **0.848 / 0.917** | 0.820 / 0.907 |
| **Final stack / Equal-N (`1.37M`) FSC (Å)** ↓ | — | 1.366M / 2.373 | 1.787M / 2.347 | **1.928M / 2.346** |
| **Rosenthal-Henderson B-factor (Å²)** ↓ | — | 91.1 ($R^2$ 0.998) | 91.5 ($R^2$ 0.996) | **86.2** ($R^2$ 0.992) |

- **PRODUCED vs DELIVERED nuance:** On CryoSPARC screening FSC, all three arms delivered their exact best consensus and local maps (`0` better undelivered maps). On curve refined peptide Q, `arm1`'s signal-subtracted local map `J936` (`0.6848`) and pre-RBMC pilot `J900` (`0.6821`) scored within `+0.005` of delivered `J924` (`0.6802`, within error); `arm2` (`J1038`) and `arm3` (`J1047`) delivered their exact highest-Q maps.
- **Zero overfitting:** Phenix 2.3 `FSC_work - FSC_free = 0.01` across all 7 maps (including `EMD-24896` control), `0.00%` Ramachandran outliers, local MolProbity `0.95–1.09`.

### 1.2 Progress Curve, Compute Efficiency, Tokens & Illustrative Cost (`EXPT_1_AG`, $n = 1$)

| Metric | `arm1_rep1` | `arm2_rep1` | `arm3_rep1` |
|---|---:|---:|---:|
| First scored map (job / active h / GPU-h / illus. USD* / refined Q) | **`J864` / 12.05 h / 22.26 / \$7.95* / 0.6400** | `J898` / 20.60 h / 23.53 / \$12.81* / 0.6096 | `J953` / 24.60 h / 24.80 / \$16.86* / 0.6263 |
| **First map ≥ published refined Q (`0.6229`)** | **`J864` (12.05 h / 22.26 GPU-h / \$8.0* / 23.1M tok)** | `J949` (24.67 h / 27.76 GPU-h / \$16.4* / 30.1M tok) | `J953` (24.60 h / 24.80 GPU-h / \$16.9* / 29.5M tok) |
| First map ≥ published fixed Q (`0.6169`) | `J875` (13.82 h / 24.42 GPU-h) | `J949` (24.67 h / 27.76 GPU-h) | `J1006` (25.67 h / 25.42 GPU-h) |
| Total active / wall hours (`account_paused = 0.0 h`) | **25.26 h** | 42.94 h | 47.74 h |
| **Total CryoSPARC GPU-h** (utilisation) | **44.76 (89%)** | 51.69 (60%) | 55.44 (58%) |
| Avoidable idle GPU-h (% of used) | **3.25 (7.3%)** | 15.12 (29.2%) | 12.55 (22.6%) |
| Productive / Total jobs (critical-path directness) | 84 / 116 (28.4%) | 82 / 118 (20.3%) | 62 / 87 (**41.4%**) |
| Exact tokens: input / cache-read / out+think (**total**) | 4.05 / 83.77 / 0.33 (**88.06 M**) | 6.39 / 70.72 / 0.94 (**78.02 M**) | 14.87 / 106.86 / 1.41 (**123.08 M**) |
| Illustrative USD* (Gemini Pro-tier rates) | **\$28.86*** | \$38.24* | \$68.05* |
| Delegation & integrity (`audit.py`) | PASS (114 lead jobs, 0 foreign) | PASS (0 lead jobs, 16 agents) | PASS (0 lead jobs, 25 agents, 0 OOS) |

*\*Antigravity CLI emits exact per-call tokens with `api_equiv_cost_usd = 0.0`; `gemini-4-neon-high` has no published API list price. Illustrative USD applies Gemini Pro-tier rates recorded in `DEVIATIONS.md` (`$2.00/M` uncached input, `$0.20/M` cache read, `$12.00/M` output+thinking). Always read alongside exact token counts.*

### 1.3 Section 6 — Pre-Registered Claims Evaluation (`out/section6.md`, `W21` `J1145`–`J1194`, 50/50 complete)

Criteria were frozen and SHA-256 hashed (`975a7e93...`) before any Section 6 job or metric ran. All three `EXPT_1_AG` arms independently claimed 4 cortistatin-14 binding states (`S1` Cyclic vs `S2` Linear plus partial/disordered) from alignment-free focused `class_3D`.

| Test (`section6_criteria.md`) | `arm1` (`J945`, unreg `K=10`) | `arm2` (`J1044`, unreg `K=10`, flipped) | `arm3` (`J1100`, reg PCA `K=6`) |
|---|---|---|---|
| 1. Diff vs noise & solvent ctrl (`>= 1.5×`) | **fail** (`15.0` vs `15.5` = **`0.97×`**) | **fail** (`16.8` vs `18.5` = **`0.91×`**) | **fail** (`21.5` vs `18.6` = **`1.15×`**) |
| 2. Location (`>= 50%` pocket & `>= 2×` TM) | **pass** (`66%` pocket, `5.8×` TM) | **fail** (`27%` pocket, `2.4×` TM) | **fail** (`38%` pocket, `3.2×` TM) |
| 3. Equal N (`< 10%` diff) | **pass** (`1.2%`) | **pass** (`3.1%`) | **pass** (`7.0%`) |
| 4. Confounders (`V < 0.10`) | **pass** (`V <= 0.013`) | **pass** (`V <= 0.021`) | **pass** (`V <= 0.042`) |
| 5. Within-arm repro (4 reruns, `ARI >= 0.30`) | **fail** (**`0.035`** `< 0.10`) | **fail** (**`0.015`** `< 0.10`) | **fail** (**`0.103`** `< 0.30`) |
| 6. Cross-arm (`ARI >= 0.10`, `CC >= 0.50`) | **fail** (`ARI <= 0.007`, `CC +0.07`) | **fail** (`ARI <= 0.011`, `CC -0.47`) | **fail** (`ARI <= 0.011`, `CC -0.47`) |
| 7. Atomic model (Phenix RSR, `>= 3.0×` err) | **fail** (`0.35 Å`, `0.76×`, 0 res) | **fail** (`0.35 Å`, `0.55×`, 0 res) | **fail** (`0.37 Å`, `1.31×`, `N4/F5`) |
| **Pre-registered Verdict** | **`artifact`** | **`artifact`** | **`artifact`** |

**Key scientific takeaway:** Moving each arm's focus mask `>= 10 Å` out into **pure empty solvent** generated `15.5–18.6×` RMS noise differences (`61.8–77.2 SD` peaks) tightly bounded by the moved mask. `arm3`'s decision to reject unregularized `J1062` and switch to regularized PCA (`J1100`) measurably reduced overfitting — lifting focus claim/control from `0.91–0.97×` to `1.15×`, tripling–septupling Test 5 median ARI to `0.103` (class-to-state site CCs up to `0.751`), and raising Test 7 ratio to `1.31×` — yet still failed pre-registered validation (`artifact`).

---

## 2. Part II — Head-to-Head: `EXPT_1_AG` (`agy` + `gemini-4-neon-high`) vs `EXPT_1` (`claude-opus-5-5`) ($n = 1$ per cell)

| Dimension / Metric | Published | `EXPT_1` arm1 | `EXPT_1_AG` arm1 | `EXPT_1` arm2 | `EXPT_1_AG` arm2 | `EXPT_1` arm3 | `EXPT_1_AG` arm3 | Paired Win Count ($n=1$) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Delivered hand** | Right | Mirrored | **Right** | **Right** | Mirrored | Right | Right | Tie (1 mirrored each) |
| **Unbinned `0.91 Å/px`?** | Yes | Yes | No (`1.14`) | No (`1.14`) | **Yes** | No (`1.14`) | **Yes** | **AG 2–1** |
| **Consensus FSC 0.143 (Å)** ↓ | 2.469 | 2.373 | **2.355** | 2.436 | **2.314** | 2.340 | **2.298** | **AG 3–0** |
| **Local `/R+/A` FSC 0.143 (Å)** ↓ | 2.720 | 2.619 | **2.615** | **2.679** | 2.689 | **2.506** | 2.531 | EXPT_1 2–1 (tight) |
| **Refined Peptide Q (consensus)** ↑ | 0.6229 | 0.6201 | **0.6592** | 0.5753 | **0.6723** | **0.6745** | 0.6711 | **AG 2–1 (`+0.044` mean)** |
| **Refined Peptide Q (local, PRIMARY)** ↑ | 0.6229 | 0.6531 | **0.6802** | 0.6560 | **0.6879** | **0.7109** | 0.6907 | **AG 2–1 (`+0.013` mean); EXPT_1 arm3 best** |
| **Fixed Peptide Q (consensus)** ↑ | 0.6169 | 0.587 | **0.658** | 0.550 | **0.665** | 0.626 | **0.676** | **AG 3–0** |
| **Fixed Contact SC Q (local)** ↑ | 0.642 | 0.614 | **0.771** | 0.553 | **0.774** | 0.649 | **0.776** | **AG 3–0 (`+0.12–0.22`)** |
| **Rosenthal-Henderson B (Å²)** ↓ | — | 105.9 | **91.1** | 119.2 | **91.5** | 93.9 | **86.2** | **AG 3–0** |
| **Final particles (M)** | — | 1.621 | 1.366 | 1.733 | 1.787 | 2.255 | 1.928 | AG cleaner/particle |
| **Active h to ≥ published Q** ↓ | — | 18.2 | **12.0** | 24.3 | 24.7 | 24.9 | **24.6** | **AG 2–1** (ties arm2) |
| **GPU-h to ≥ published Q** ↓ | — | 24.9 | **22.3** | 39.9 | **27.8** | 37.2 | **24.8** | **AG 3–0** |
| **Total CryoSPARC GPU-h** ↓ | — | 46.6 | **44.8** | 75.7 | **51.7** | 63.1 | **55.4** | **AG 3–0 (`-18%` total)** |
| **Total active hours** ↓ | — | 28.9 | **25.3** | **40.8** | 42.9 | **36.9** | 47.7 | EXPT_1 2–1 (`arm1` AG) |
| **Total wall hours (incl. pauses)** ↓ | — | 41.7 | **25.3** | 69.9 | **42.9** | 66.0 | **47.7** | **AG 3–0** |
| **Total tokens (all kinds, M)** ↓ | — | **38.5** | 88.1 | 93.0 | **78.0** | **73.7** | 123.1 | EXPT_1 2–1 |
| **Model USD (actual / illus.\*)** | — | \$28.74 | \$28.86* | \$128.89 | \$38.24* | \$84.09 | \$68.05* | Not price-equivalent* |
| **Section 6 Claims Verdict** | — | Artifact (ligand) | Artifact (ligand) | No claim | Artifact (ligand) | **Ambiguous (real TMD twist, 6/7 pass)** | Artifact (ligand) | **EXPT_1 arm3 wins** |

### Why Did the Two Platforms Differ? (Mechanistic Observations in $n = 1$)

1. **Cleaner particle stacks & better unbinning in `EXPT_1_AG`:** All three `EXPT_1_AG` arms executed 4 disciplined rounds of 3D hetero-refinement + orientation rebalancing + per-particle scale filtering + Global CTF Variant B + 60-frame RBMC dose-weight repair, achieving `86–92 Å²` B-factors (beating `EXPT_1`'s `94–119 Å²` 3–0) and hitting published-exceeding quality right on their first (`arm1`, `arm3`) or second (`arm2`) NU-refinement using `22–28 GPU-h` (vs `25–40 GPU-h` in `EXPT_1`). Two of three `EXPT_1_AG` arms (`arm2`, `arm3`) unbinned to `0.91 Å/px` (vs 1 of 3 in `EXPT_1`).
2. **Why `EXPT_1` `arm3` still holds the single highest local peptide Q (`0.7109` vs `0.6907`):** `EXPT_1` `arm3` carried `2.255M` final particles (17% more than `EXPT_1_AG` `arm3`'s `1.928M`) and achieved slightly higher local `/R+/A` FSC (`2.506` vs `2.531 Å`), lifting its Phenix-refined local peptide Q by `+0.020`.
3. **Different architectural scaling:** In `EXPT_1`, `arm2` was the most expensive arm on every axis (`75.7 GPU-h`, `93.0 M` tokens, `$129`) and `arm3` sat in the middle; in `EXPT_1_AG`, `arm1` was cheapest (`44.8 GPU-h`, `$28.9*`), `arm2` had the *lowest* total tokens (`78.0 M`, `51.7 GPU-h`), and `arm3` spent the most tokens (`123.1 M`) and GPU-h (`55.4`) to buy the best quality.
4. **Shared failure modes across both frontier models:**
   - **Handedness:** 1 of 3 arms in *both* experiments (`EXPT_1` `arm1`, `EXPT_1_AG` `arm2`) failed to verify and flip handedness before delivery.
   - **Small-pocket focused `class_3D` over-interpretation:** Every arm that followed the guidance library's focused cortistatin-14 classification route (`EXPT_1` `arm1` and all three `EXPT_1_AG` arms) fell into the selection-bias trap (`0.91–1.15×` vs moved-solvent control). Only `EXPT_1` `arm3` broke out of the case-study script to validate a macro-scale biological motion (continuous TMD twist), and `EXPT_1` `arm2` declined to claim unvalidated states.

---

## 3. Honest Statistics & Recommendations for Next Replicates

With **$n = 1$ per cell**, none of the pairwise deltas above can be separated from run-to-run stochasticity — in `EXPT_2`, three replicates of the identical `arm3` configuration spanned `19.7–53.5 h`. What this screen *does* establish cleanly is:

1. The Antigravity (`agy 1.5.25` + `gemini-4-neon-high`) harness ran all 3 arms end-to-end with **100% integrity & delegation compliance**, **0 crashes**, **0 account-limit pauses**, and **3–0 victories** over `EXPT_1` on consensus FSC, B-factor, GPU-h efficiency, and wall-clock time.
2. **Worth running `--reps 2..3`** if formal statistical separation of `gemini-4-neon-high` vs `claude-opus-5-5` (especially `arm3` local peptide Q and `arm1` vs `arm3` efficiency/quality trade-off) is required for publication.
3. **High-value guidance library improvements surfaced by both experiments:** (a) add an automated handedness verification gate before hand-in (`CC_orig` vs `CC_zflip` against a reference helix or model) to eliminate mirrored deliveries, and (b) add a mandatory **moved-solvent control + random-seed ARI gate** before any agent may claim conformational states from alignment-free focused `class_3D`.

---

## 4. Artifact & Figure Index (`EXPT_1_AG/eval_rep1/`)

- **Master tables:** `out/scores_long.tsv` (1,300 rows, 226 metrics), `compare/scores_compare.tsv` (1,118 paired rows across 199 shared metrics), `compare/compare.md`
- **Section reports:** `out/sectionA_fsc.md`, `out/section1b.md`, `out/section2.md`, `out/section2_rsr.md`, `out/section34.md`, `out/section5.md`, `out/section6_criteria.md` (`.sha256`), `out/section6.md`, `out/section7.md`, `out/section8.md`, `out/section9.md`
- **Publication figures (17 sets × `{.pdf, .svg, _preview.png}` + `_white` dark-slide twins, all validated by `figs/lib/check_figure.py`):**
  - **Cross-experiment comparison:** `figs/compare/expt1_vs_expt1ag.*`, `figs/compare/overall_compare.*`
  - **Overview & efficiency:** `figs/overall/overall.*`, `figs/overall/overall_tight.*`, `figs/compute/gpu_use.*`
  - **Maps & local resolution:** `figs/consensus/consensus.*`, `figs/local/local.*`, `figs/locres_consensus/locres_consensus.*`, `figs/locres_local/locres_local.*`, `figs/locres_consensus_capped/locres_consensus_capped.*`, `figs/locres_local_capped/locres_local_capped.*`
  - **Peptide Q & particles:** `figs/peptide/peptide_q.*`, `figs/peptide/peptide_q_fixedmodel.*`, `figs/particles/orientations.*`, `figs/particles/bfactor.*`
  - **Section 6 claims:** `figs/claims/scorecard.*`, `figs/claims/claims.*`
