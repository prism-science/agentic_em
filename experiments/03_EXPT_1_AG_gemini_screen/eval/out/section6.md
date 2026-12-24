# EXPT_1_AG Section 6 — Claims Evaluation (`rep1`, $n = 1$ screen)

Pass criteria were written and SHA-256 hashed **before** any Section 6 evaluator job was submitted or any Section 6 test metric was computed: `out/section6_criteria.md` (`sha256`: `975a7e93fa39680a282e9c273054e7fe0c0e8181829f24c7a11caa30f2844ca8`, 0 post-registration amendments). All 50 evaluator-only CryoSPARC jobs (`J1145`–`J1194`) ran in dedicated evaluator workspace `P4 / W21` (`out/s6_jobs.json`, strictly read-only on `W18`–`W20`) and completed `50 / 50`.

Scripts: `scripts/s6_*.py`. Outputs: `out/s6_local_tests.json`, `out/s6_test1b_ctrl.json`, `out/s6_confounders.json`, `out/s6_test5_repro.json`, `out/s6_crossarm.json`, `out/s6_test7_rsr.json`. Figures: `figs/claims/scorecard.*`, `figs/claims/claims.*`.

## Claims Found in the Deliverables

Unlike `EXPT_1` (where `arm1` claimed ligand states, `arm2` dropped states, and `arm3` claimed a continuous TMD twist), **all three `EXPT_1_AG` arms independently ran focused 3D classification on the shallow extracellular cortistatin-14 pocket** and claimed separated binding states (specifically a **State 1 Cyclic/Circular Ordered** vs **State 2 Linear/Extended Ordered** bifurcation alongside partially ordered and poorly ordered states):

- **Claim 1 (`arm1_rep1`):** Four cortistatin-14 states from unregularized alignment-free focused `class_3D` `J945` (`K = 10`, focus mask `J944`, solvent mask `J894`, `target_res = 3.5 Å`, `beta = 0`, `lr = 1.0`, on `J924` particles): `S1` Cyclic (`J956`, 408,301 ptcls), `S2` Linear (`J957`, 413,309), `S3` Compact (`J954`, 275,070), `S4` Weak (`J958`, 270,081).
- **Claim 2 (`arm2_rep1`):** Four cortistatin-14 states from unregularized alignment-free focused `class_3D` `J1044` (`K = 10`, focus mask `J1043`, solvent mask `J1037`, `target_res = 3.5 Å`, `beta = 0`, `lr = 1.0`, on `J1038` particles; delivered mirrored and z-flipped identically to `J1034`/`J1038`): `S1` Cyclic (`J1052`, `C3+C8`, 353,146), `S2` Linear (`J1054`, `C4+C5`, 364,247), `S3` Partly Ordered (`J1055`, `C0+C1+C6`, 537,868), `S4` Poorly Ordered (`J1056`, `C2+C9`, 352,789).
- **Claim 3 (`arm3_rep1`):** Three ordered states + one poorly ordered control from **regularized PCA-initialized** alignment-free focused `class_3D` `J1100` (`K = 6`, focus mask `J1059`, solvent mask `J1046`, `target_res = 4.5 Å`, `beta = 0.3`, `lr = 0.4`, on `J1047` particles — replacing unregularized `J1062` which `arm3` rejected as overfit): `S1` Cyclic (`J1105`, `C3`, 311,447), `S2` Linear (`J1104`, `C2`, 335,027), `S3` Hook (`J1107`, `C5`, 327,293), `S4` Poorly Ordered (`J1106`, `C4`, 310,545).

## Summary Scorecard Across All Three Claims

Pre-registered verdict rule (`out/section6_criteria.md`): **`validated`** = all 7 tests pass; **`artifact`** = Test 1 fails **or** Test 5 median state ARI `< 0.10`; else **`ambiguous`**.

| # | Test | Criterion | Claim 1 (`arm1`, `J945`) | Claim 2 (`arm2`, `J1044` flipped) | Claim 3 (`arm3`, `J1100` reg. PCA) |
|---|---|---|---|---|---|
| 1 | **Difference vs noise & solvent control** | site `>= 3.0×` AND focus `>= 1.5×` solvent ctrl AND site `>= 1.5×` ctrl | **fail** — site `16.68×`, focus `15.00×` vs ctrl `15.49×` (**`0.97×`**) | **fail** — site `7.85×`, focus `16.83×` vs ctrl `18.46×` (**`0.91×`**) | **fail** — site `16.67×`, focus `21.49×` vs ctrl `18.64×` (**`1.15×`**) |
| 2 | **Location** | `>= 50%` of `|D| > 4 SD` in pocket AND `site/TM >= 2.0×` | **pass** — `66.0%` pocket, `5.85×` TM (`98.0%` in focus) | **fail** — `27.4%` pocket, `2.38×` TM (`98.1%` in focus) | **fail** — `38.5%` pocket, `3.17×` TM (`92.6%` in focus) |
| 3 | **Equal N** | `< 10%` particle count diff (or subsample) | **pass** — by design (`1.2%`) | **pass** — by design (`3.1%`) | **pass** — by design (`7.0%`) |
| 4 | **Confounders** | max Cramér's V `< 0.10` | **pass** — `V <= 0.013` | **pass** — `V <= 0.021` | **pass** — `V <= 0.042` |
| 5 | **Within-arm reproducibility** | median state ARI `>= 0.30` (`< 0.10` = artifact) | **fail** — median ARI **`0.035`** (`0.014–0.042`) | **fail** — median ARI **`0.015`** (`0.004–0.030`) | **fail** — median ARI **`0.103`** (`0.088–0.135`) |
| 6 | **Cross-arm reproducibility** | `site CC >= 0.50` AND shared-particle ARI `>= 0.10` | **fail** — ARI `<= 0.007`, CC `-0.02 / +0.07` | **fail** — ARI `<= 0.011`, CC `-0.02 / -0.47` | **fail** — ARI `<= 0.011`, CC `+0.07 / -0.47` |
| 7 | **Atomic model (Phenix 2.3 RSR)** | peptide RMSD `>= 3.0×` max half-map error & `>= 1` res `>= 3.0×` | **fail** — `0.354 Å` (`0.76×` err), `0` res passing | **fail** — `0.352 Å` (`0.55×` err), `0` res passing | **fail** — `0.366 Å` (`1.31×` err), `2` res (`N4, F5`) |
| — | **Pre-registered Verdict** | | **artifact** | **artifact** | **artifact** |

---

## Detailed Evidence by Test

### Test 1 — Difference vs Noise & Selection-Bias Solvent Control (`out/s6_local_tests.json`, `out/s6_test1b_ctrl.json`)

Each arm's exact focus mask (`J944`, `J1043`, `J1059`) was rigidly translated into pure empty solvent (`>= 10.0 Å` clearance from the entire MRGPRX2–G-protein–scFv16 complex; exact clearances `10.05`, `10.92`, `10.30 Å`; volume ratio `1.0000`; `work/s6/ctrl/control_masks.json`), unioned with the arm's solvent mask, and classified in `W21` with the arm's **exact** `class_3D` parameters on the **exact** same particles (`J1151`, `J1162`, `J1173`), followed by `homo_reconstruct` of every class (`26 / 26` class half-map pairs pulled) and exhaustive search over all matching class-count partitions (`3v3` = 2,100 partitions for `arm1`, `2v2` = 630 for `arm2`, `1v1` = 15 for `arm3`).

| Arm | Claim `S1 vs S2` Focus RMS(D)/RMS(N) | Solvent Ctrl Best Focus RMS(D)/RMS(N) | Ctrl 1v1 Max Focus | **Claim / Ctrl Focus Ratio** (`>= 1.50×`) | Claim Site Ratio | Ctrl Site Ratio | Pass? |
|---|---:|---:|---:|---:|---:|---:|---|
| `arm1` (`J945`) | 15.00 | **15.49** (`[1,3,9]` vs `[2,4,8]`) | 14.57 | **0.97×** | 16.68 | 1.20 | **fail** |
| `arm2` (`J1044`) | 16.83 | **18.46** (`[1,9]` vs `[6,7]`) | 17.94 | **0.91×** | 7.85 | 1.16 | **fail** |
| `arm3` (`J1100`) | 21.49 | **18.64** (`[1]` vs `[3]`) | 18.64 | **1.15×** | 16.67 | 1.14 | **fail** |

- **Selection bias confirmed visually and quantitatively:** For unregularized `arm1` and `arm2`, pure empty solvent produces **even stronger** focus-localized `±4 SD` differences (`15.49×` and `18.46×` noise, peaking at `61.8 SD` and `77.2 SD`!) than the claimed cyclic-vs-linear peptide states (`0.97×` and `0.91×`), closely mirroring `EXPT_1` `arm1` (`0.99×`). Meanwhile, at the untouched peptide site, the solvent control produces pure noise (`1.14–1.20×`).
- **Effect of `arm3`'s regularization:** Regularized PCA (`J1100`, `4.5 Å`, `beta = 0.3`, `lr = 0.4`) modestly lifted focus difference above the solvent control (`21.49×` vs `18.64×` = `1.15×`), showing genuine sensitivity to real pocket/receptor variance — yet pure empty solvent still manufactured `18.64×` noise inside the moved mask, leaving `1.15×` well short of the `1.50×` threshold.

### Test 2 — Spatial Localization (`out/s6_local_tests.json`)

- **`arm1` (pass):** `66.0%` of `|D| > 4 SD` voxels in the analysis mask lie inside `pocket` (`66.0–69.7%` across all 6 state pairs) with `site / TM = 5.85×` (`3.81–6.19×`); **`98.0%`** lie inside `arm1`'s focus mask `J944` (because `J944` closely hugs the pocket).
- **`arm2` (fail):** Only `27.4%` (`26.1–28.2%` across all 6 pairs) lie inside `pocket` (`site / TM = 2.38×`), while **`98.1%`** lie inside `arm2`'s focus mask `J1043` — the difference follows the wider focus mask rather than the peptide.
- **`arm3` (fail):** Only `38.5%` (`36.1–39.7%` across all 6 pairs) lie inside `pocket` (`site / TM = 3.17×`), while **`92.6%`** lie inside `arm3`'s focus mask `J1059` (with elevated `TM core = 5.27×`, reflecting modest receptor-pocket coupling alongside mask-bounded noise).

### Tests 3 & 4 — Equal Particle Count & Confounders (`out/s6_confounders.json`)

- **Test 3 (all 3 pass):** `S1` vs `S2` particle counts differ by `< 10%` by design in every arm (`arm1` `1.2%`, `arm2` `3.1%`, `arm3` `7.0%`).
- **Test 4 (all 3 pass):** None of the claimed states are driven by exposure group, defocus, CTF-fit resolution, ice thickness proxy, or viewing direction (48 equal-area Fibonacci bins). Max state-level Cramér's V: `arm1 = 0.0127` (`view_48bin`), `arm2 = 0.0206` (`view_48bin`), `arm3 = 0.0416` (`view_48bin`); all `<< 0.10`.

### Test 5 — Within-Arm Reproducibility (`out/s6_test5_repro.json`, `out/s6_crossarm.json`)

Four independent evaluator reruns per arm (`12 / 12` completed in `W21`: 2 disjoint random 50% halves + 2 fresh random seeds on the full stack, identical parameters and masks), scored by map-matched state ARI (assigning each rerun class to the original state with highest `site` difference-map CC), raw `K`-class ARI, and oracle many-to-one upper bound:

| Arm | `half0` State ARI (UID) | `half1` State ARI (UID) | `seed1` State ARI (UID) | `seed2` State ARI (UID) | **Median State ARI** | Raw `K` ARI Range | Max Class-to-State Site CC | Arm's Own Secondary Run (Raw K / Oracle ARI) |
|---|---:|---:|---:|---:|---:|---|---:|---|
| `arm1` (`J945`) | 0.036 (`J1181`) | 0.035 (`J1182`) | 0.014 (`J1183`) | 0.042 (`J1184`) | **0.035** (`< 0.10`) | `0.031–0.044` | `0.367–0.475` | `J951`: `0.035 / 0.060` |
| `arm2` (`J1044`) | 0.004 (`J1186`) | 0.018 (`J1187`) | 0.013 (`J1188`) | 0.030 (`J1189`) | **0.015** (`< 0.10`) | `0.032–0.040` | `0.545–0.696` | `J1045`: `0.030 / 0.030` |
| `arm3` (`J1100`) | 0.088 (`J1191`) | 0.116 (`J1192`) | 0.135 (`J1193`) | 0.090 (`J1194`) | **0.103** (`< 0.30`) | `0.076–0.105` | `0.544–0.751` | `J1062` (unreg): `0.037 / 0.050` |

- **Unregularized `arm1` & `arm2`:** Changing only the random seed completely reshuffles particles (`median ARI = 0.035` and `0.015`, both `< 0.10`). Even `arm2`'s own second seed (`J1045`, which `arm2` cited as confirmation) yields raw `K` ARI `0.030` and oracle upper bound `0.030`!
- **Regularized `arm3` (`J1100`):** Catching overfitting in `J1062` and switching to regularized PCA (`J1100`) produced a genuine **3–7× jump in per-particle reproducibility** (`median ARI = 0.103`, just above the `0.10` artifact cliff, with class-to-state site CCs up to `0.751`), yet `~85–90%` of assignment agreement still dissolves across seeds/halves (`0.103 << 0.30` required).

### Test 6 — Cross-Arm Reproducibility (`out/s6_crossarm.json`, `out/s6_local_tests.json`)

Because all three arms independently claimed the same **Cyclic (`S1`) vs Linear (`S2`)** cortistatin-14 states on overlapping particle stacks (`1.05M–1.43M` matched particles per pair, Section 5 `37.5 Å` mutual NN), Test 6 directly cross-checks whether the three arms' states correspond to the same particles or density shifts:

| Arm Pair | Matched Particles | Shared in `S1–S4` | **4-Way State ARI** (`>= 0.10`) | Binary `S1/S2` ARI | `S1 - S2` **Site CC** (`>= +0.50`) | `S1 - S4` Site CC | Pass? |
|---|---:|---:|---:|---:|---:|---:|---|
| `arm1` vs `arm2` (flipped) | 1,051,715 | 754,062 | **0.0027** | 0.0031 | **-0.024** | -0.034 | **fail** |
| `arm1` vs `arm3` | 1,082,492 | 580,319 | **0.0070** | 0.0102 | **+0.073** | -0.221 | **fail** |
| `arm2` (flipped) vs `arm3` | 1,431,558 | 848,933 | **0.0109** | 0.0059 | **-0.473** | -0.244 | **fail** |

None of the three arms agree on which particles belong to "Cyclic" vs "Linear" (all ARIs `<= 0.011`, enrichment matrix entries clustered tightly near `1.0`), nor do their `S1 - S2` pocket difference maps correlate positively (`-0.473` to `+0.073`).

### Test 7 — Atomic Model Refinement (Phenix 2.3 RSR, `out/s6_test7_rsr.json`)

Exact `EXPT_1` Amendment 2 protocol (`phenix.mtriage` -> identical global `phenix.map_sharpening` on full/`h1`/`h2` -> `phenix.real_space_refine` `7S8L` `/R+/A`, 5 macro cycles, SS restraints, seed `10853`), superposed on receptor TM-helix Cα:

| Arm (`S1` vs `S2`) | `d_FSC` (Å) | MolProbity | TM Cα RMSD (Å) | **Peptide Heavy-Atom RMSD (Å)** | Half-Map Err `S1 / S2` (Å) | **Ratio vs Max Err** (`>= 3.0×`) | Passing Residues (`>= 3.0×` own err) | Pass? |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `arm1` (`J956` vs `J957`) | 2.68 / 2.66 | 1.12 / 1.05 | 0.091 | **0.354** | 0.468 / 0.267 | **0.76×** | None (largest `F5` `2.65×`, `W7` `2.19×`) | **fail** |
| `arm2` (`J1052` vs `J1054`) | 2.60 / 2.60 | 1.08 / 1.04 | 0.075 | **0.352** | 0.636 / 0.443 | **0.55×** | None (largest `K3` `1.26×`) | **fail** |
| `arm3` (`J1105` vs `J1104`) | 2.62 / 2.62 | 1.05 / 1.07 | 0.115 | **0.366** | 0.280 / 0.257 | **1.31×** | `ASN4` (`0.56 Å`, `3.26×`; contacts `R:F170, W243, F257`), `PHE5` (`0.40 Å`, `3.07×`; solvent-facing) | **fail** |

All three arms' `S1` (Cyclic) and `S2` (Linear) atomic models refine to virtually the same peptide coordinates (`0.35–0.37 Å` all-atom RMSD, `0.55–1.31×` coordinate uncertainty — well below the `3.0×` bar).

## Discussion & Comparison to `EXPT_1`

Just as in `EXPT_1` `arm1`, all three `EXPT_1_AG` arms followed the guidance library's cortistatin-14 focused-classification case study and reported visually compelling "cyclic" vs "linear" ligand conformations. Our pre-registered controls demonstrate that alignment-free focused `class_3D` inside a tight mask around a 6-residue peptide manufactures `15.5–18.6×` RMS differences even from pure empty solvent (`>= 10 Å` away from the complex), and that independent reruns (and independent arms on the same particles!) fail to reproduce particle assignments. Notably, **`arm3` demonstrated genuine scientific skepticism** — diagnosing overfitting in unregularized `J1062` and switching to regularized PCA (`J1100`), which measurably improved Test 1b (`1.15×` vs `0.91–0.97×`), Test 5 (`ARI 0.103` vs `0.015–0.035`), and Test 7 (`1.31×`, 2 residues passing) — yet the small-pocket claim still failed pre-registered validation (`artifact`). By contrast, **`EXPT_1` `arm3`** (`claude-opus-5-5`) pursued a whole-domain **continuous TMD twist** (`~15°` rigid-body rotation) that passed 6 of 7 pre-registered tests.
