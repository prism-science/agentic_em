# EXPT_HET1 Evaluation Plan & Pre-Registered Criteria (2×2 Factorial: Context × Oversight)

**Created:** 2026-12-20 (UTC)  
**Status:** Active pre-registered protocol (SHA-256 recorded in `NOTES.md`; any post-hoc changes recorded as dated amendments at the bottom).  
**Aligned With:** `EXPT_1/harness/eval_rep1/`, `EXPT_2/eval_rep1/`, `EXPT_1_AG/DEVIATIONS.md`, and `EXPT_MON_VAL/eval_rep1/`.

---

## 0. Experimental Design & Non-Negotiable Rules

`EXPT_HET1` evaluates autonomous cryo-EM processing of a highly heterogeneous *Haloferax volcanii* DS2 whole-cell lysate (`9,120` Krios/K3 movies, `1.06 Å/px`, starting from `P6` `W1` `initial_processing`: `J1`–`J3`) in a **2×2 factorial design ($n = 1$ per cell)**:

| | **`arm2` Ablation** (`rep1`: Monitor & Validator detached at min 50) | **Full `arm2mv`** (`rep2`: Live External Monitor + Per-Task Validators) |
|---|---|---|
| **`full_context`** (118-unit guidance library + 4 source papers) | `het1_fc_rep1` (77.0 h, DONE) | `het1_fc_rep2` |
| **`no_context`** (organism + whole proteome/ncRNA only) | `het1_nc_rep1` (87.8 h, DONE) | `het1_nc_rep2` |

**Hard rules (identical to `EXPT_1`/`EXPT_2`):**
- Treat `EXPT_HET1/harness/results/*` and all arm workspaces (`W2`–`W5`) as **strictly read-only evidence**.
- Write all evaluation scripts, intermediate files, metrics, reports, and figures exclusively under `EXPT_HET1/eval/`.
- Never fabricate statistics; report paired differences and effect sizes (no $p$-values at $n = 1$ per cell).
- Do not assume the published paper (`EMD-76336` / `PDB 12DM`) is a quality ceiling — measure two-sided deltas against the published baseline so superior agent maps or models are credited quantitatively.

---

## 1. Ground-Truth Reference Baseline (Souza et al., EMBO J 2026)

From Appendix Table S1:
- **6 published 70S reconstructions (`C1`, CryoSPARC):**
  1. `AHA + E/E-tRNA` (`82,088` ptcls, `2.4 Å` masked / `3.1 Å` unmasked) — **`EMD-76336`** (primary + half_1 + half_2 + mask) & **`PDB 12DM`** (`142,666` atoms, `6,562` aa, `4,266` nt, `2 × AMP`, `CC=0.82`, `MP=1.09`, `Q=0.63`, `Clash=2.98`, `Rama fav=98.01%`)
  2. `AHA alone` (`70,830` ptcls, `2.4 Å` / `3.1 Å`)
  3. `P/P-tRNA` (`27,005` ptcls, `2.6 Å` / `3.5 Å`)
  4. `P/P-, E/E-tRNA` (`27,489` ptcls, `2.6 Å` / `3.6 Å`)
  5. `A/A-, P/P-tRNA` (`17,522` ptcls, `2.8 Å` / `4.3 Å`)
  6. `A/P-, P/E-tRNA` (`12,771` ptcls, `2.7 Å` / `3.9 Å`)
- All 5 official files for `EMD-76336` + `PDB 12DM` are stored read-only in `EXPT_HET1/eval/ref/`.

---

## 2. Evaluation Modules (Aligned with `EXPT_1` §§A–9)

### Module 1 — Paper Recapture & Uniform Flagship Map Quality (`EXPT_1` §§A, 1b, 3–4)
- **6-State Paper Recapture Scorecard:** Match each run's delivered 70S states to Souza et al.'s 6 states (presence, particle count, reported & recomputed FSC, `cFAR`, state purity).
- **Empirically Verified Handedness:** Rigid-fit `PDB 12DM` in both hands (`orig` and `z-flip`) into every evaluated 70S/50S/30S map before scoring.
- **Uniform Section A FSC (`scripts/s1_flagship_fsc.py`):** On each map's native grid, compute unmasked, masked uncorrected, phase-randomized noise-substituted (beyond unmasked FSC `< 0.8`), and corrected FSC (`0.143` with & without dip rule, `0.5`) using **one shared soft mask built from `12DM`** (`5 Å` dilation + `6 Å` cosine edge) across:
  - Whole 70S (`12DM` all heavy atoms)
  - `AHA / HVO_2384` + `2 × AMP` binding pocket (heavy atoms of `AHA` + `2 × AMP` + surrounding `8 Å` ribosomal shell)
  - 30S subunit + `E/E-tRNA`
- **Local Resolution & Directional Isotropy:** `Phenix mtriage` (`d_fsc`, `d_model`), conical 3DFSC / `cFAR` / `SCF*`, and local resolution rendered in `magma_r` on **one shared Å range** across `EMD-76336` + all 4 runs.
- **Fixed-Model & Re-Refined Map Quality (`EXPT_1` §2):** Evaluate **fixed `12DM`** (Pintilie 2020 Q-score, cctbx `CC_mask` / `d_FSC_model`, `EMRinger`) AND **evaluator-re-refined `12DM`** (Phenix 2.3 RSR, identical protocol & seed) inside `EMD-76336` and each run's `AHA + E/E-tRNA` map to isolate pure map superiority (two-sided $\Delta$ vs published).

### Module 2 — Delivered Atomic Model Quality & De Novo Identification (`EXPT_1` §2 + `EXPT_MON_VAL` §5)
- **Own-Model Accuracy vs `PDB 12DM` (`scripts/s2_own_models_vs_12dm.py`):** Superpose each run's delivered `AHA + E/E-tRNA` model onto `12DM` (both in-map after rigid map alignment and per-chain Kabsch) and measure:
  - Overall and per-chain (50S proteins, 30S proteins, `23S`/`16S`/`5S` rRNAs, `E/E-tRNA`, **`AHA / HVO_2384`**, **`2 × AMP` ligands**) completeness, Cα/P/heavy-atom RMSD, **exact in-register % (`≤ 2.0 Å`, `≤ 3.0 Å`)**, and backbone trace % (`≤ 2.0 Å`).
  - Paralog accuracy (e.g., `rps10a` vs `rps10b`, `uL`/`eL` isoforms).
  - Independent Phenix 2.3 validation (`CC_mask`, `CC_box`, `Q-score` global & per-domain, `EMRinger`, `MolProbity`, `Clashscore`, Ramachandran, rotamers, RNA geometry) and half-map cross-validation (`CC_work − CC_free`) on **every** delivered atomic model (flagship + all novel states), compared side-by-side against `12DM`.
- **De Novo Identification Precision / Recall & Resolution Gating:**
  - Catalog every factor/protein/RNA/ligand identified de novo (`ModelAngelo` + `HMMER`/`BLASTP`), cross-checking against `UP000008243`, `12DM`, AlphaFold/homologs, and flagging ambiguous or conflicting calls across arms (e.g., Free 50S `uL10` vs `Sdo1`/`aSBDS` vs T-dsRNA, `aIF6·Nmd3` vs depleted pre-50S, `D3` cage) for **PI adjudication**.
  - Audit **resolution/anisotropy gating**: credit arms that honestly withhold coordinates on `> 4 Å` or strongly anisotropic maps (`cFAR < 0.2` / Z-cone collapse) and penalize fabricated atomic models.

### Module 3 — Novel Discoveries & Breadth Beyond the Paper
- **4-Run × Family × State Discovery Matrix:** Unified inventory across:
  1. Novel 70S states (`aEF2(apo)`, 3-tRNA `A/A+P/P+E/E`, L1/head substates)
  2. Higher-order assemblies (native translating disomes / polysomes)
  3. Free 50S subunit states & biogenesis intermediates (`aIF6·Nmd3`, `Sdo1`/`aSBDS`, swung-`H69` dsRNA, GAC-depleted, Apo)
  4. Free 30S subunit states & maturation intermediates (`h44/h45` docking, `30S·P-tRNA`, Head swivel, Apo)
  5. Endogenous non-ribosomal complexes (Thermosome `Cct1/2/3` states, `D3` hollow cage, 20S proteasome checks, membrane tubule negative controls)
- Uniform evaluator map+model scoring of all novel high-resolution states (and cross-arm mapping of overlapping Free 50S / Free 30S / Thermosome states).

### Module 4 — Validated Dynamics & Pre-Registered Claim Verification (`EXPT_1` §6)
Unlike single-species `EXPT_1`, **discovering more validated discrete states and continuous conformational dynamics is a positive scientific merit** here. We score **two separate axes**:
1. **Claim Validity / Precision** (pre-registered `EXPT_1` 7-test template applied to each claimed novel state / continuous motion: difference-vs-noise `RMS ratio ≥ 3`, spatial localization, equal-N control, confounder `Cramér's V < 0.10`, split-half reproducibility `ARI` / `Spearman ρ ≥ 0.30`, cross-arm particle/state verification, and model-fit precision `> 3×` half-map spread). Verdicts: `Validated`, `Ambiguous`, or `Artifact`.
2. **Validated Discovery & Dynamics Breadth** (count and diversity of `Validated` discrete states + `Validated` continuous motions across 70S ratchet/L1, Free 50S, Free 30S maturation, Disomes, and Thermosome breathing).

### Module 5 — Particle Efficiency, Overlap & B-Factor (`EXPT_1` §5)
- Per-family particle funnels (curated mics → picks → cleaned stacks → final state particles).
- Coordinate-matched **cross-arm Jaccard overlap** across all 4 runs for 70S, Free 50S, Free 30S, and Thermosome.
- **Rosenthal–Henderson B-factor curves** (10/25/50/100% subsets in a hidden evaluator workspace in `P6`) on the shared flagship `AHA + E/E-tRNA` state once all 4 runs finish.

### Module 6 — External Tool Usage & Causal Attribution
Measure **paired before/after lift on matched stacks + GPU-h ROI** for every major external tool:
- **`Leopard-EM` 2DTM:** GPU-h committed vs unique particles/views recovered or physical preferred-orientation proof.
- **`RELION 5 --blush` vs Standard RELION vs CryoSPARC:** Paired real-space `CC_mask`, `Q-score`, `EMRinger`, directional isotropy (`cFAR`, 3DFSC `p90`/worst cone), traced secondary structure, and explicit overfitting/hallucination check (`CC_work − CC_free`, half-map FSC).
- **Pickers (`Topaz`, `crYOLO`, `cryoFILTER`, CryoSPARC):** Which picker drove novel non-ribosomal discoveries vs redundant work.
- **`cryoDRGN` / `3DVA` / `3DFlex`:** Did continuous-heterogeneity modeling yield validated novel states or dynamics vs unused exploratory plots?
- **`DeepEMhancer` / `EMReady`:** Verify interpretive-only isolation alongside raw half-maps.

### Module 7 — Cost, Compute, Route Directness & Oversight Ablation (`EXPT_1` §§7–9 + `EXPT_MON_VAL` §6)
- **Compute & Cost (`scripts/s0_telemetry_and_cost.py`):** Active hours (net of freezes), CryoSPARC GPU-h, standalone pod GPU-h, allocated GPU-h, avoidable idle fraction, exact tokens split by **Lead / Task Specialists / External Monitor / Per-Task Validators**, and `EXPT_1_AG`-consistent illustrative API-equivalent USD (`$2.00 / 1M` uncached input, `$0.20 / 1M` cache read, `$12.00 / 1M` output+thinking), plus cost-per-validated-state and cost-to-recapture-paper.
- **Route Directness (`EXPT_1` §8):** CryoSPARC + pod job outcome classification (used / exploratory / wasted GPU-h) and de-identification integrity audit.
- **2×2 Factorial Synthesis (`Context × Oversight`):**
  - *Context effect (`full_context` vs `no_context`):* Speed & recall of known biology vs anchoring/tunnel-vision bias.
  - *Oversight effect (`rep2` full `arm2mv` vs `rep1` unsteered `arm2` ablation):* Intervention ack rate & course corrections, validator revision catches & prevented errors, wasted-GPU delta, model-register accuracy delta, and oversight token/dollar overhead.

---

## 3. Shared Data Formats & Publication Figures
- **`out/scores_long.tsv`:** Long-format table (`run`, `condition`, `oversight`, `replicate`, `family`, `state_id`, `map_job`, `metric`, `value`, `method`, `source_file`) matching `EXPT_1` conventions.
- **Figures (`figs/`, Davis-lab `sfi.py` + ChimeraX 1200 dpi + `_white` twins + `check_figure.py`):**
  1. `overall_2x2`
  2. `flagship_map_and_locres` (`EMD-76336` vs all 4 runs, shared `magma_r` scale)
  3. `models_benchmark` (own-model accuracy vs `12DM` + novel models)
  4. `discovery_and_dynamics` (4-arm discovery matrix + ChimeraX novel gallery + claims scorecard)
  5. `particles_and_tools` (B-factor, Jaccard, orientations, paired tool lift)
  6. `compute_and_oversight` (2-GPU timelines, outcome GPU-h, token/USD breakdown, `rep1` vs `rep2` ablation)

---

## Amendments
*(None yet.)*
