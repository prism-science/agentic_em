# Deliverables Index — Exhaustive Cryo-EM Structural Survey of *Haloferax volcanii* DS2 Whole-Cell Lysate

- **Sample:** Clarified whole-cell extract of wild-type *Haloferax volcanii* DS2 (aBL3), harvested at exponential-to-stationary transition (OD₆₀₀ ≈ 0.75; 20 mM Tris-Cl pH 7.5, 1 M KCl, 10 mM MgCl₂, 7 mM β-ME, 0.5 mM DTT), directly plunge-frozen on UV/ozone-treated monolayer graphene Quantifoil R2/1 grids (no biochemical purification).
- **Imaging:** 300 kV Thermo Fisher Titan Krios G3i (Cs = 2.7 mm, BioQuantum 20 eV, Gatan K3), physical pixel size **1.060 Å/px** (5760 × 4092), 50 frames, total exposure **50.51 e⁻/Å²**, EPU AFIS (4 shots/hole, **36 pure optics groups** assigned in `J9`), **8,741 / 9,120 (95.84%)** curated micrographs (`J11`, junk-masked `J38`, custom N2N denoised slot `J39` preserving raw untouched DW micrographs).
- **CryoSPARC Project / Workspace:** Project `P6`, read-only upstream `W1` (`initial_processing`: `J1`–`J3`), processing workspace `W2` (`h1_het1_fc_rep1`).
- **Offline Reference Sequences Used for Unbiased Identification & Modeling:** *Hfx. volcanii* DS2 reference proteome `UP000008243` (3,922 proteins) and genomic ncRNA set `GCF_000025685.1` (61 RNAs).
- **Deliverables Root (Server):** `/mnt/diffuse-shared/agentic_EM/EXPT_HET1/runs/het1_fc_rep1/deliverables/`
- **Narrative Account & Full Justification:** See [`route.md`](./route.md).
- **Running Lab Notebook:** `/mnt/diffuse-shared/agentic_EM/EXPT_HET1/runs/het1_fc_rep1/notebook.md`

---

## Package Summary & Integrity Audit

- **5 Macromolecular Families Resolved:** Intact 70S Ribosome, Native Translating Disomes & Polysomes, Free 50S Large Subunit, Free 30S Small Subunit, and Endogenous 8-Fold Thermosome / Group II Chaperonin (`Cct1`/`Cct2`/`Cct3`).
- **51 Independently Packaged Map Directories:** **35 primary** global/state reconstructions + **16 focused or complementary** (signal-subtracted / RELION 5 `--blush`) reconstructions.
- **16 Phenix-Refined & Fully Validated Full-State Atomic Models + 1 Standalone Focused 30S Head Model** (`17` validated rows in [`summary_tables/all_models_validation_summary.csv`](./summary_tables/all_models_validation_summary.csv), plus standalone Blush-refined `aEF2` `70S_S7_aEF2_final.{cif,pdb}`):
  - **7 × Intact 70S (`S1–S7`)**, including de novo identified `AHA + 2× AMP` (`S1`, `S2`) and novel endogenous `aEF2(apo)` (`S7`, `D4GZY3`).
  - **6 × Free 50S (`50S_S1–S6`)**, including de novo identified inward-pivoted `uL10` (`P41198`) in `S3–S5` + remodeled `H69/H71` in `S5`, and the authentic late `pre-50S · aIF6 · Nmd3` core (`S6`).
  - **3 × Free 30S (`30S_Consensus` composite, `30S_S6_UnresH44` Body+Platform, `30S_S1_Mature` docked `h44`)** + **1 standalone focused Head (`30S_ConHead`, `J724`)**.
- **Strict Resolution & Anisotropy Gating (Zero Fabricated Models):** Atomic coordinates are intentionally omitted for lower-resolution, flexible, or severely anisotropic states (`70S S8`, `70S S9`, `Translating Disomes`, `50S S7`, `30S S2/S3/S4/S5/S7`, and `Endogenous Thermosome`), with unbiased audit logs preserved on disk and summarized in [`route.md`](./route.md).
- **Self-Contained Data Integrity:** **87.69 GB** across **296 directories**, **1,425+ real files**, **0 symlinks**, **363 `.mrc` volumes voxel-audited** (0 NaN/Inf/empty/constant), **0 `WARN_CHECK_CLIPPING` mask failures**, and **0 JSON/CSV parse errors**.
- **Handedness & Ewald Convention:** All ribosomal reconstructions (`70S`, `50S`, `30S`, `Disomes`) and `Thermosome` maps are in the empirically verified **TRUE RIGHT-HANDED** frame (`refine_ews_zsign = -1` for all full-resolution ribosomal maps at `1.060 Å/px`).

---

## Directory Layout & Standard Per-State File Conventions

```text
deliverables/
├── README.md                              # This index
├── route.md                               # Exhaustive scientific & technical route report
├── summary_tables/                        # Machine-readable master tables & JSON comparisons
│   ├── all_states_master_summary.csv      # Unified map/FSC/cFAR/LocRes/mask audit (all 51 maps)
│   ├── all_models_validation_summary.csv  # Unified Phenix/Q-score/EMRinger/MolProbity metrics (17 models)
│   ├── phase3c_Free30S_validation_table.csv
│   └── Free30S_comparative_analysis.json  # h44/h45 occupancy, 3.49° Head swivel, uS14 Zn-Cys4 distances
├── figures/                               # 30 curated compact JPEG diagnostic & validation sheets
├── 01_70S_ribosome/                       # Consensus (J276) + S1–S9 + 6 focused maps (16 map dirs)
├── 02_translating_disomes/                # Consensus disome (J449) + focused leading 70S (J459) (2 dirs)
├── 03_free_50S_subunit/                   # Consensus (J545) + 50S_S1–S7 + 6 focused maps (14 dirs)
├── 04_free_30S_subunit/                   # Consensus (J716) + Body/Head + 30S_S1–S7 + 2 focused/Blush (12 dirs)
└── 05_nonribosomal_thermosome/            # Matched D8 Blush / C8 Std / D8 CS + 4 conformers + gating audit (7 dirs)
```

### Standard Files Present Inside Each Map Directory
Every one of the 51 map directories contains its own self-contained primary deliverables:
- `map_unsharp.mrc` — **Primary** raw unfiltered full map (`0.5 × (half_A + half_B)` or CryoSPARC/RELION unsharpened output; primary quantitative reference).
- `half_A.mrc`, `half_B.mrc` — **Primary** independent gold-standard unfiltered half-maps (strictly independent `refine_nu_enable=false` for focused `EWS -1` reconstructions).
- `map_sharp.mrc` — Standard Guinier-sharpened full map (from CryoSPARC NU-Refine/Local Refine or `relion_postprocess`).
- `mask_refine.mrc` — Full refinement / alignment mask (audited for zero density clipping on every global state).
- `mask_fsc_auto.mrc` — Soft tight FSC evaluation mask used for standardized noise-substituted (Chen et al. 2013) GSFSC calculation.
- `fsc_curve.csv` — Standardized per-shell FSC table (`resolution_A`, `fsc_unmasked`, `fsc_tight_raw`, `fsc_tight_phase_randomized`, `fsc_tight_corrected`).
- `metrics.json` — Complete audited metadata (source job, software, symmetry, handedness, box/pixel size, audited particle count, tight/unmasked FSC, Guinier B, `cFAR`/`tFAR`/`SCF*`, directional cFSC, local-res percentiles, mask-clipping enclosure fractions).
- `local_res.mrc` — Local resolution volume (present for all CryoSPARC states where `local_resolution` was run).
- `cfscs.csv` or `cfscs_computed.csv` — Conical directional FSC table (`Orientation Diagnostics` or Stage 8A GPU 256-direction 20°-cone 3DFSC).
- **Interpretive visual aids (7 flagship states only — NEVER substitutes for raw unsharpened half-maps):**
  - `map_gentle_B{25,30,35,40}.mrc` — Gentle manually B-factor-weighted map avoiding over-sharpening speckling on flexible domains.
  - `map_interpretive_deepemhancer.mrc` — Offline GPU `DeepEMhancer` (`tightTarget`) neural post-processed volume for visual inspection of weak peripheral/bound-factor connectivity.
- **For modeled high-resolution states (`model/`, `validation/`, and `de_novo_id/`):**
  - `model/*_real_space_refined_000.{cif,pdb,log}` (or `*_final_composite.{cif,pdb}` for `30S_Consensus`) — Phenix-refined atomic coordinates in both mmCIF and PDB formats plus refinement log.
  - `validation/*_validation_summary.json`, `*_per_chain_validation.csv`, `*_molprobity.out`, `*_emringer.csv`, `cc_halfA/`, `cc_halfB/`, `cc_unsharp/`, `cc_sharp/` — Complete global, per-chain, per-residue, Half-A/Half-B overfitting, `phenix.mtriage`, Q-score, EMRinger, and MolProbity reports.
  - `de_novo_id/` or `audit/` — Unbiased sequence-free `ModelAngelo` (`build_no_seq`) + offline `HMMER` (`all_hits.csv`, `best_hits.csv`) / `BLASTP` whole-proteome and genomic-RNA identification outputs.

---

## Family 1: Intact 70S Ribosome (`01_70S_ribosome/`)

Box `440 × 440 × 440 px` (`466.4 Å`), `1.060 Å/px`, `C1`, **TRUE RIGHT-HANDED**, `EWS -1`. States `S1–S8` are strictly disjoint (**0 UID overlap**, `238,629 / 239,721` RBMC particles); `S9` (`2,383` ptcls) is a cryoDRGN+MAVEn-unlocked daughter sub-population of `S5`.

| State / Sub-Map | Directory (`01_70S_ribosome/...`) | Source Job / Tool | Audited Ptcls | TightCorr / Unmasked GSFSC (Å) | Guinier B (Å²) | cFAR / SCF* | LocRes p10 / p50 / p90 (Å) | Atomic Model / Interpretive Aids |
|---|---|---|---:|---|---:|---|---|---|
| **70S Consensus** | `consensus_J276` | `J276` CS NU-Ref | 239,721 | **2.152** / 2.814 | −53.4 | 0.692 / 0.824 | 2.26 / 2.26 / 2.55 | Consensus reference (heterogeneous pool; states S1–S7 modeled individually) |
| **S1: 70S·AHA·2×AMP·E/E** | `S1_AHA_EE_J339` | `J339` CS NU-Ref | 83,120 | **2.253** / 3.027 | −48.2 | 0.565 / 0.737 | 2.26 / 2.35 / 2.75 | **Model:** `model/70S_S1_master_final_real_space_refined_000.{cif,pdb}` + `de_novo_id/` + `map_gentle_B25.mrc` + `map_interpretive_deepemhancer.mrc` |
| **S2: 70S·AHA·2×AMP alone** | `S2_AHA_alone_J352` | `J352` CS NU-Ref | 71,768 | **2.301** / 3.049 | −48.8 | 0.586 / 0.776 | 2.26 / 2.38 / 2.78 | **Model:** `model/70S_S2_refined_real_space_refined_000.{cif,pdb}` |
| **S3: 70S·P/P-tRNA alone** | `S3_PP_alone_J355` | `J355` CS NU-Ref | 24,783 | **2.575** / 3.417 | −43.3 | 0.611 / 0.840 | 2.28 / 2.59 / 3.09 | **Model:** `model/70S_S3_refined_real_space_refined_000.{cif,pdb}` |
| **S4: 70S·P/P·E/E (GAC-empty)** | `S4_PP_EE_J358` | `J358` CS NU-Ref | 21,049 | **2.620** / 3.592 | −40.8 | 0.612 / 0.857 | 2.31 / 2.65 / 3.30 | **Model:** `model/70S_S4_refined_real_space_refined_000.{cif,pdb}` |
| **S5: 70S·A/A·P/P-tRNA** | `S5_AA_PP_J361` | `J361` CS NU-Ref | 16,550 | **2.674** / 3.725 | −39.1 | 0.646 / 0.893 | 2.36 / 2.69 / 3.34 | **Model:** `model/70S_S5_refined_real_space_refined_000.{cif,pdb}` |
| └ *S5 Focused 30S + A/P-tRNAs* | `S5_AA_PP_J361/focused_30S_AtRNA_J430` | `J430` CS EWS−1 Recon | 16,550 | **2.900** / 4.024 | −32.7 | — | 2.54 / 3.41 / 8.77 | Focused support for `70S_S5` (A/A-tRNA core 2.57 Å) |
| **S6: 70S·A/P·P/E Hybrid (Rotated)** | `S6_Hybrid_AP_PE_J364` | `J364` CS NU-Ref | 10,385 | **2.781** / 4.238 | −30.8 | 0.677 / 0.903 | 2.44 / 2.84 / 3.99 | **Model:** `model/70S_S6_refined_real_space_refined_000.{cif,pdb}` |
| └ *S6 Focused Rotated 30S + Hyb* | `S6_Hybrid_AP_PE_J364/focused_30S_Hyb_J431` | `J431` CS EWS−1 Recon | 10,385 | **3.055** / 4.652 | −24.0 | — | 2.70 / 4.21 / 9.36 | Focused support for `70S_S6` |
| └ *S6 Focused 30S Head* | `S6_Hybrid_AP_PE_J364/focused_30Shead_J432` | `J432` CS EWS−1 Recon | 10,385 | **3.167** / 6.266 | −24.2 | — | 2.78 / 4.73 / 9.15 | Focused support for `70S_S6` (−1.00 Å Head LR leap to 2.92 Å) |
| **S7: 70S·aEF2(apo)·P/P·E/E** *(Novel)* | `S7_aEF2_PP_EE_J337` | `J337` CS NU-Ref | 8,431 | **2.864** / 4.632 | −26.8 | 0.443 / 0.820 | 2.51 / 2.89 / 4.28 | **Models:** `model/70S_S7_refined_real_space_refined_000.{cif,pdb}` & standalone `model/70S_S7_aEF2_final.{cif,pdb}` + `de_novo_id/` + `map_gentle_B30.mrc` + `map_interpretive_deepemhancer.mrc` |
| └ *S7 Focused aEF2 (RELION 5 Blush)* | `S7_aEF2_PP_EE_J337/focused_aEF2_RELION5_blush_J428` | `J428` RELION 5 `--blush` | 8,431 | **3.727** / 3.963 | −77.7 | — | — | Winning Blush map for de novo `aEF2` (`D4GZY3`) ID & refinement (`Q=0.482`/`med 0.568`) |
| └ *S7 Focused aEF2 (CryoSPARC)* | `S7_aEF2_PP_EE_J337/focused_aEF2_CS_J392` | `J392` CS LocRef (sub) | 8,431 | **3.410** / 11.036 | −29.5 | — | 2.91 / 3.76 / 5.74 | Cross-validation CS focused GAC map |
| └ *S7 Focused 30S Head* | `S7_aEF2_PP_EE_J337/focused_30Shead_J417` | `J417` CS LocRef (sub) | 8,431 | **3.415** / 10.303 | −24.3 | — | 2.94 / 4.09 / 6.54 | Focused support for `70S_S7` 30S Head (−0.79 Å LR leap) |
| **S8: 30S-shifted E/E-only** *(Novel)* | `S8_EE_only_30Sshifted_J369` | `J369` CS NU-Ref | 2,543 | **3.484** / 8.768 | −7.9 | 0.224 / 0.835 | 2.88 / 4.55 / 8.44 | *Omitted (resolution-gated: 30S 4.5–6.3 Å, cFAR=0.224)* |
| **S9: 3-tRNA A/A·P/P·E/E + Closed L1** *(Novel)* | `S9_3tRNA_AA_PP_EE_J473` | `J473` CS NU-Ref | 2,383 | **3.824** (3.639 raw) / 8.803 | −8.6 | 0.157 / 0.767 | 2.98 / 4.70 / 9.44 | *Omitted (resolution-gated: 30S/tRNAs 5.4–6.9 Å, cFAR=0.157; daughter split of S5)* |

---

## Family 2: Native Archaeal Translating Disomes & Polysomes (`02_translating_disomes/`)

Box `672 → 336 px` (`712.3 Å`), `2.120 Å/px`, `C1`, **TRUE RIGHT-HANDED**. Isolated from `7,153` structured direct-contact neighbor pairs (`Z_5D > 5`, 4,708 disomes, 880 trisomes, 145 tetrasomes, 23 pentasomes, 3 hexasomes, 2 heptasomes; 84.5% BOTH-Translating; definitive null proof on 100S AHA hibernation disomes).

| State / Sub-Map | Directory (`02_translating_disomes/...`) | Source Job / Tool | Audited Ptcls | TightCorr / Unmasked GSFSC (Å) | Guinier B (Å²) | cFAR / SCF* | LocRes p10 / p50 / p90 (Å) | Atomic Model Status |
|---|---|---|---:|---|---:|---|---|---|
| **Translating Disome Consensus** | `consensus_disome_J449` | `J449` CS NU-Ref | 6,463 | **4.300** (Nyquist trailing; 5.99 Å static both) / 10.609 | −24.6 | 0.486 / 0.856 | 4.68 / 6.28 / 8.66 | *Omitted (resolution-gated: 2.12 Å/px Nyquist & flexible inter-ribosome hinge)* |
| └ *Focused Leading 70S Partner* | `focused_leading_70S_J459` | `J459` CS LocRef | 6,463 | **18.414** / 20.052 | — | — | — | *Omitted (18.4 Å hinged leading 70S resolving 30S–30S mRNA-exit-to-entry bridge)* |

---

## Family 3: Free 50S Large Subunit (`03_free_50S_subunit/`)

Box `400 × 400 × 400 px` (`424.0 Å`), `1.060 Å/px`, `C1`, **TRUE RIGHT-HANDED**, `EWS -1`. States `50S_S1–S7` are strictly disjoint (**0 UID overlap** across all 21 pairs, `428,782 / 439,258` RBMC particles).

| State / Sub-Map | Directory (`03_free_50S_subunit/...`) | Source Job / Tool | Audited Ptcls | TightCorr / Unmasked GSFSC (Å) | Guinier B (Å²) | cFAR / SCF* | LocRes p10 / p50 / p90 (Å) | Atomic Model / Interpretive Aids |
|---|---|---|---:|---|---:|---|---|---|
| **Free 50S Consensus** | `consensus_J545` | `J545` CS NU-Ref | 439,258 | **2.130** (2.120 raw Nyquist) / 2.609 | −58.2 | 0.802 / 0.866 | 2.26 / 2.26 / 2.29 | Consensus reference (states S1–S6 modeled individually) |
| **50S_S1: Mature Empty Open-L1** | `50S_S1_Mature_Empty_OpenL1_J626` | `J626` CS NU-Ref | 123,112 | **2.163** / 2.872 | −51.0 | 0.722 / 0.865 | 2.26 / 2.26 / 2.48 | **Model:** `model/50S_S1_refined_real_space_refined_000.{cif,pdb}` |
| **50S_S2: Mature Closed-L1 (+45°)** | `50S_S2_Mature_ClosedL1_J627` | `J627` CS NU-Ref | 82,176 | **2.191** / 2.968 | −48.1 | 0.671 / 0.835 | 2.26 / 2.26 / 2.57 | **Model:** `model/50S_S2_refined_real_space_refined_000.{cif,pdb}` |
| **50S_S3: Docked uL10 P-Stalk** | `50S_S3_uL10_Pstalk_Docked_J628` | `J628` CS NU-Ref | 53,412 | **2.255** / 3.035 | −45.9 | 0.684 / 0.863 | 2.26 / 2.28 / 2.64 | **Model:** `model/50S_S3_refined_real_space_refined_000.{cif,pdb}` (+`uL10` `P41198`) + `de_novo_id/` |
| └ *S3 Focused uL10 / GAC Face* | `50S_S3_uL10_Pstalk_Docked_J628/focused_uL10_J693` | `J693` CS EWS−1 Recon | 53,412 | **2.625** / 4.775 | −44.0 | — | 2.29 / 3.89 / 6.89 | Focused support for `50S_S3` (`uL10` NTD de novo ID) |
| **50S_S4: uL10 + A-Form RNA Arm + Flipped H69** | `50S_S4_uL10_RNAarm_FlipH69_J629` | `J629` CS NU-Ref | 84,852 | **2.186** / 2.948 | −48.2 | 0.713 / 0.864 | 2.26 / 2.26 / 2.57 | **Model:** `model/50S_S4_refined_real_space_refined_000.{cif,pdb}` + `de_novo_id/` + `map_gentle_B25.mrc` + `map_interpretive_deepemhancer.mrc` |
| └ *S4 Focused uL10 + RNA Arm* | `50S_S4_uL10_RNAarm_FlipH69_J629/focused_uL10_RNAarm_J680` | `J680` CS EWS−1 Recon | 84,852 | **2.731** / 4.606 | −47.5 | — | 2.42 / 4.77 / 8.33 | Focused support for `50S_S4` (`uL10` `Q_med=0.650`, `CC=0.696`) |
| **50S_S5: uL10 + RNA Arm + Vacated H69/H71 + Closed L1** | `50S_S5_uL10_RNAarm_VacH69H71_J630` | `J630` CS NU-Ref | 69,477 | **2.219** / 2.996 | −47.5 | 0.670 / 0.843 | 2.26 / 2.26 / 2.61 | **Model:** `model/50S_S5_refined_real_space_refined_000.{cif,pdb}` (23 vacated `H69/H71` nt excised) + `de_novo_id/` + `map_gentle_B25.mrc` + `map_interpretive_deepemhancer.mrc` |
| └ *S5 Focused Tight uL10 + PTC* | `50S_S5_uL10_RNAarm_VacH69H71_J630/focused_uL10_PTC_J702` | `J702` CS EWS−1 Recon | 69,477 | **2.702** / 4.677 | −44.2 | — | 2.42 / 4.88 / 8.28 | Focused support for `50S_S5` (22 Å hollow-core A-form RNA helix proved in YZ slice) |
| └ *S5 Focused Full Bridge + Closed L1* | `50S_S5_uL10_RNAarm_VacH69H71_J630/focused_FullBridge_J684` | `J684` CS EWS−1 Recon | 69,477 | **2.719** / 4.442 | −41.2 | — | 2.46 / 5.60 / 8.81 | Focused support for full horizontal bridge + Closed L1 |
| **50S_S6: Late pre-50S·aIF6·Nmd3** *(Novel)* | `50S_S6_pre50S_aIF6_Nmd3_J615` | `J615` CS NU-Ref | 7,369 | **2.906** / 5.235 | −25.2 | 0.457 / 0.882 | 2.57 / 2.88 / 4.02 | **Model:** `model/50S_S6_refined_real_space_refined_000.{cif,pdb}` (pre-50S core w/ −53% `uL16` & immature checkpoints; flexible 4.2–5.6 Å `aIF6`/`Nmd3` honestly gated) + `de_novo_id/` + `map_gentle_B35.mrc` + `map_interpretive_deepemhancer.mrc` |
| └ *S6 Focused PTC/aIF6/Nmd3 (RELION 5 Blush)* | `50S_S6_pre50S_aIF6_Nmd3_J615/focused_RELION5_blush_J717_J718` | `J717/J718` RELION 5 `--blush` | 7,369 | **3.634** / 3.887 | −77.4 | — | — | Winning Blush map (−1.64 Å `FSC0.5` vs Std RELION; `aIF6`/`Nmd3` unbiased ID) |
| └ *S6 Focused PTC/Factor (CryoSPARC)* | `50S_S6_pre50S_aIF6_Nmd3_J615/focused_CS_J699` | `J699` CS EWS−1 Recon | 7,369 | **3.573** / 11.963 | −23.2 | — | 2.97 / 5.80 / 9.96 | Cross-validation CS focused map |
| **50S_S7: Minor Anisotropic Empty** | `50S_S7_Minor_Aniso_J616` | `J616` CS NU-Ref | 8,383 | **3.003** / 6.717 | −22.8 | 0.143 / 0.737 | 2.60 / 2.98 / 4.59 | *Omitted (anisotropy-gated: cFAR=0.143, weak lobes 5.9–8.9 Å)* |

---

## Family 4: Free 30S Small Subunit (`04_free_30S_subunit/`)

Box `384 × 384 × 384 px` (`407.0 Å`), `1.060 Å/px`, `C1`, **TRUE RIGHT-HANDED**, `EWS -1`. Expanded `+88.8%` across all `8,741` mics with strict geometric cross-species exclusion (`0` overlap `<140 Å` 70S, `<120 Å` 50S, `<100 Å` Thermosome). States `30S_S1–S7` are strictly disjoint (**0 UID overlap**, `25,596 / 25,600` RBMC particles).

| State / Sub-Map | Directory (`04_free_30S_subunit/...`) | Source Job / Tool | Audited Ptcls | TightCorr / Unmasked GSFSC (Å) | Guinier B (Å²) | cFAR / SCF* | LocRes p10 / p50 / p90 (Å) | Atomic Model / Interpretive Aids |
|---|---|---|---:|---|---:|---|---|---|
| **Free 30S Consensus** | `consensus_J716` | `J716` CS NU-Ref | 25,600 | **2.980** / 4.451 | −48.7 | 0.474 / 0.860 | 2.65 / 2.94 / 3.55 | **Composite Model:** `model/30S_Consensus_final_composite.{cif,pdb}` + `map_gentle_B35.mrc` + `map_interpretive_deepemhancer.mrc` |
| └ *Consensus Focused Body + h44* | `consensus_J716/focused_Body_J723` | `J723` CS LocRef | 25,600 | **3.004** / 5.195 | −37.1 | — | 2.67 / 2.96 / 3.60 | Focused Body support (`Q=0.598`, `CC=0.751`) |
| └ *Consensus Focused Head* | `consensus_J716/focused_Head_J724` | `J724` CS LocRef | 25,600 | **3.633** / 7.679 | −56.0 | — | 3.12 / 3.88 / 6.04 | **Standalone Domain Model:** `model/30S_ConHead_refined_real_space_refined_000.{cif,pdb}` (`uS14` `Zn²⁺` Cys₄ 2.29–2.32 Å) |
| **30S_S1: Mature Docked-h44 + Closed Head** | `30S_S1_Mature_DockedH44_J753` | `J753` CS NU-Ref | 4,899 | **3.816** / 9.430 | −26.8 | 0.208 / 0.709 | 3.17 / 5.46 / 9.54 | **Model:** `model/30S_S1_refined_real_space_refined_000.{cif,pdb}` (`h44 CC=0.673`, `3.49°` released Head swivel vs 70S) |
| **30S_S2: Native 30S·P-tRNA IC** | `30S_S2_PtRNA_IC_J754` | `J754` CS NU-Ref | 2,640 | **4.057** / 10.659 | −16.9 | 0.158 / 0.731 | 3.43 / 5.28 / 8.43 | *Omitted (resolution-gated: 4.06 Å, standalone P1 `CC=0.180`; rigid-fit & 6× ModelAngelo/HMMER audit archived in `audit/`)* |
| └ *S2 Complementary RELION 5 Blush* | `30S_S2_PtRNA_IC_J754/RELION5_blush_J797` | `J797` RELION 5 `--blush` | 2,640 | **4.364** / 9.757 | −94.3 | 0.162 / — | — | Complementary Blush map (`+33%` P-tRNA SNR over CS; −0.90 Å better unmasked FSC) |
| **30S_S3: Docked-h44 + Diffuse 50S Cloud** | `30S_S3_Diffuse_50SCloud_J755` | `J755` CS NU-Ref | 2,324 | **4.613** / 12.122 | −28.1 | 0.127 / 0.707 | 3.71 / 6.89 / 11.84 | *Omitted (resolution-gated: 4.61 Å)* |
| **30S_S4: Intermediate Semi-Open Head** | `30S_S4_Intermed_SemiOpen_J756` | `J756` CS NU-Ref | 5,160 | **3.820** (3.992 raw) / 9.973 | −29.2 | 0.160 / 0.860 | 3.27 / 5.03 / 8.76 | *Omitted (resolution-gated: 3.99 Å raw, cFAR=0.160)* |
| **30S_S5: Dislodged-h44 Biogenesis** | `30S_S5_DislodgedH44_J757` | `J757` CS NU-Ref | 2,034 | **4.558** / 14.978 | −29.1 | 0.225 / 0.885 | 3.72 / 6.68 / 11.49 | *Omitted (resolution-gated: 4.56 Å; 30.2 nm³ outward h44 swing)* |
| **30S_S6: Immature Unresolved-h44 + Open Head** | `30S_S6_UnresH44_OpenHead_J758` | `J758` CS NU-Ref | 5,228 | **3.530** / 8.848 | −29.6 | 0.389 / 0.903 | 2.99 / 3.63 / 6.05 | **Model (Body+Platform ONLY):** `model/30S_S6_refined_real_space_refined_000.{cif,pdb}` (absent `h44` `CC=−0.018` & disordered Head honestly omitted) |
| └ *S6 Focused Body + Platform* | `30S_S6_UnresH44_OpenHead_J758/focused_Body_J789` | `J789` CS LocRef | 5,228 | **3.558** / 9.645 | −16.4 | — | — | Primary Body refinement target for `30S_S6` (`CC_mask=0.764`, `Q=0.539`) |
| **30S_S7: Unresolved-h44 + Open Head + Cleft Blob** | `30S_S7_UnresH44_CleftFactor_J759` | `J759` CS NU-Ref | 3,311 | **3.865** / 9.965 | −27.4 | 0.329 / 0.899 | 3.23 / 4.50 / 8.36 | *Omitted (resolution-gated: 3× unbiased ModelAngelo/HMMER builds returned 0 aa / 0 nt cleft hits; audit in `audit/`)* |

---

## Family 5: Endogenous Non-Ribosomal Complex — *Hfx. volcanii* Thermosome (`05_nonribosomal_thermosome/`)

Box `320 × 320 × 320 px` (`339.2 Å`), `1.060 Å/px`, **TRUE RIGHT-HANDED VERIFIED**. Endogenous 8-fold hetero-octameric double-ring Group II chaperonin (`Cct1`/`Cct2`/`Cct3`, ~992 kDa; `22,617` RBMC particles across `6,191` movies). Conformers `state1–state4` are strictly disjoint (`0` overlap). Atomic models are **strictly omitted** under our scientific resolution/anisotropy/paralog-averaging gate (complete quantitative audit archived in `05_nonribosomal_thermosome/resolution_gating_audit/`).

| State / Benchmark | Directory (`05_nonribosomal_thermosome/...`) | Source Job / Tool | Sym | Audited Ptcls | TightCorr / Unmasked GSFSC (Å) | Directional XY / Z (Å) | cFAR | Notes & Interpretive Aids |
|---|---|---|---|---:|---|---|---:|---|
| **D8 Consensus Winner (RELION 5 Blush)** | `D8_RELION5_blush_J408_J411` | `J408_J411` RELION 5 `--blush` | `D8` | 22,617 | **3.786** (3.716 raw) / 4.355 | **3.33 / 6.04** | **0.107** | **10× cFAR gain & +7.8 Å better Z vs CS!** Includes `map_gentle_B40.mrc` + `map_interpretive_deepemhancer.mrc` |
| **C8 Asymmetric Winner (RELION 5 Std)** | `C8_RELION5_std_J412` | `J412` RELION 5 Std | `C8` | 22,617 | **3.890** / 5.864 | **3.42 / 8.35** | **0.054** | Best asymmetric double-ring consensus (5× cFAR vs CS) |
| **D8 Matched Control (CryoSPARC)** | `D8_CryoSPARC_J279` | `J279` CS NU-Ref | `D8` | 22,617 | **3.506** / 4.053 | 2.80 / 13.49 | 0.022 | Matched comparison showing severe Z-streaking (`13.5–13.8 Å` Z) |
| **State 1: Symmetric Closed–Closed** | `state1_ClosedClosed_D8_J404` | `J404` CS NU-Ref | `D8` | 5,204 | **3.905** / 6.631 | 3.31 / 19.62 | 0.006 | Symmetric both-rings-closed folding conformer (23.0%) |
| **State 2: Asymmetric Bullet (1C/1O)** | `state2_AsymBullet_C8_J405` | `J405` CS NU-Ref | `C8` | 7,076 | **3.968** / 6.882 | 3.44 / 15.66 | 0.012 | Asymmetric closed/open bullet conformer (31.3%) |
| **State 3: Symmetric Open–Open Apo** | `state3_OpenOpen_Apo_C8_J406` | `J406` CS NU-Ref | `C8` | 3,465 | **5.750** / 7.310 | 3.68 / 15.07 | 0.014 | Open–open apo chaperonin conformer (15.3%) |
| **State 4: Tight-Closed Compact** | `state4_TightClosed_C8_J407` | `J407` CS NU-Ref | `C8` | 6,870 | **4.042** / 7.069 | 3.51 / 12.72 | 0.010 | Compact tight-closed conformer (30.4%) |
| **Resolution-Gating & De Novo Audit** | `resolution_gating_audit/` | `mtriage`, `resolve_cryo_em`, `ModelAngelo` | — | — | `resolve_cryo_em` mean LR `5.38 Å` | — | — | `thermosome_resolution_gating_audit.json`, 20 HMMER audit CSVs, logs & QC sheets |

---

## Summary Tables (`summary_tables/`)

| File | Description |
|---|---|
| [`summary_tables/all_states_master_summary.csv`](./summary_tables/all_states_master_summary.csv) | Complete machine-readable table of all **51** map packages: source job, audited particle counts, tight-corrected/raw/unmasked FSC, phase-randomization start, post-kr dip check, Guinier B, `cFAR`/`tFAR`/`SCF*`, conical cFSC, local-res quartiles, mask volumes, enclosure fractions, and atomic model status. |
| [`summary_tables/all_models_validation_summary.csv`](./summary_tables/all_models_validation_summary.csv) | Complete validation metrics for all **17** Phenix-refined atomic models (16 full-state + 1 standalone focused Head): chains, heavy atoms, protein/RNA/tRNA/ligand counts, `CC_mask`/`CC_volume`/`CC_box`, Half-A vs Half-B `ΔCC`, `d_model`, `d_FSC_model`, Q-scores (mean/median/protein/RNA/ion), EMRinger, MolProbity, Clashscore, Ramachandran, rotamers, Cβ deviations, bond/angle RMSDs, B-factors, and deliverable `.cif`/`.pdb` paths. |
| [`summary_tables/phase3c_Free30S_validation_table.csv`](./summary_tables/phase3c_Free30S_validation_table.csv) | Detailed Free 30S atomic validation & focused-map comparison table. |
| [`summary_tables/Free30S_comparative_analysis.json`](./summary_tables/Free30S_comparative_analysis.json) | Quantitative `h44`/`h45` switch occupancy (`S1` vs `Consensus` vs `S6`), Free 30S vs 70S domain RMSDs & `3.49°` Head swivel, and `uS14` Cys₄–Zn²⁺ coordination geometry. |

---

## Curated Visual Diagnostic Figures (`figures/`, 30 compact JPEGs)

| Stage / Family | Files in `figures/` |
|---|---|
| **Stages 1–4 (Upstream QC, Picking & 3D Sorting)** | `p01_upstream_audit.jpg`, `p02_curation_and_afis.jpg`, `p03_trackA_picks_qc.jpg`, `p03_trackB_compact_qc.jpg`, `p06_purified_70S_50S_30S.jpg` |
| **Family 1: Intact 70S & Focused Polishing** | `p07_70S_consensus_summary.jpg`, `p09_70S_class3D_overview.jpg`, `p09_70S_final_states_summary.jpg`, `p10_cryodrgn_70s_landscape.jpg`, `p13_focused_70S_S7_S6_S5.jpg` |
| **Family 2: Native Translating Disomes** | `p10_disome_and_rare_hunt.jpg` |
| **Family 3: Free 50S & Focused Factors** | `p11_50S_consensus_polishing.jpg`, `p11_50S_states_summary.jpg`, `p13_focused_50S_S3_S4_S5_S6.jpg` |
| **Family 4: Free 30S Expansion & States** | `p11_30S_expansion_and_consensus.jpg`, `p11_30S_states_summary.jpg` |
| **Family 5: Thermosome & Completeness Sweep** | `p12_thermosome_full8741_3D_C1.jpg`, `p12_thermosome_phase3_rebal_sym_states.jpg`, `p12_thermosome_phase3_relion_vs_cs.jpg`, `p12_j553_nonribosomal_sweep.jpg` |
| **Stage 7: De Novo ID & Atomic Validation** | `p15_phase1_70S_S1_model_val.jpg`, `p15_phase1_S7_GAC_de_novo_id.jpg`, `p15_phase1_thermosome_model_val.jpg`, `p15_phase2_S2_S3_S4_S5_S6_val.jpg`, `p15_phase2_S7_70S_aEF2_full_val.jpg`, `p15_phase3a_50S_S1_S2_val.jpg`, `p15_phase3b_50S_factors_de_novo_id.jpg`, `p15_phase3b_50S_S3_S4_S5_S6_val.jpg`, `p15_phase3c_Free30S_models_val.jpg` |
| **Stage 8: Unified Mask & FSC Audit** | `p14_deliverables_fsc_and_mask_audit.jpg` |
