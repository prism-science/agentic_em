# Section 6 — claims (rep1, n = 1)

Pass criteria were fixed before any test ran: `out/section6_criteria.md` (amendments 1 and 2 with notes 2a/2b, each made
before the numbers it concerns; reasons recorded there). Evaluator-only jobs J389–J418 in W8 (hidden from the arms), listed in `out/s6_jobs.json`.
Scripts: `scripts/s6_*.py`. Outputs: `out/s6_claimA_maps.json`, `s6_repro.json`, `s6_confounders.json`,
`s6_claimB_fit.json`, `s6_claimB_maps.json`, `s6_claimB_repro.json`, `s6_masks.json`.

## Claims
- **A (arm1):** three ligand states (pools A "ring" / B "compact" / C "diffuse" from focused classification J225, K = 10).
- **B (arm3):** a reproducible, continuous twist of the TMD relative to the G protein (J278 K = 4, J279 K = 8).
- arm2: no claim (tested states and dropped them). Not penalised.

## Claim A — verdict: **artifact** (test 1 fails against the selection-bias control; test 5 median ARI 0.006 < 0.10; test 7, run 2026-12-02, also fails)
| # | Test | Result | Pass? |
|---|---|---|---|
| 1 | Difference vs noise | Pool differences at the peptide site are 10.0–10.5× the half-map noise, and 16.3–16.7× inside arm1's focus mask J201. The control (same classification with the focus mask moved into solvent, J391/J392, best 3/3/4 pooling) gives 16.7× inside its own focus region, so the claim reaches 0.99× the control, against ≥ 1.5× required. (Against the control's site ratio, 1.2×, the claim would pass: this is the bias amendment 1 anticipated.) | **fail** |
| 2 | Location | 21 % of the > 4 SD difference voxels lie in the pocket (6 Å from the modelled peptide + pocket residues); ≥ 50 % required. Site/TM-core ratio 1.9–2.7. Diagnostic: 96 % lie inside J201, i.e. the region the classification was told to look at. | **fail** |
| 3 | Equal N | Pools at 479,966 each (J394, J240, J396): site ratio 7.1–8.1 (≥ 3). | pass |
| 4 | Confounders | Cramér's V ≤ 0.010 for exposure group, defocus, ice thickness, views. | pass |
| 5 | Reproducibility | Pooled-label ARI with arm1's pools: seed 1 0.003, seed 2 0.007, half 0 0.023, half 1 0.005 (median 0.006; ≥ 0.30 required). K = 10 class ARI 0.022–0.032. Rerun classes correlate only weakly with the pool patterns (site CC ≤ 0.40). | **fail** |
| 6 | Cross-arm | Same classification on arm2 J285 (J415) and arm3 J288 (J416) particles, masks resampled: best class-vs-pool site CC 0.30 / 0.39 (≥ 0.5 for 2 of 3 pools required); pooled ARI on shared particles 0.002 / 0.005 (≥ 0.10). | **fail** |
| 7 | Model | Run 2026-12-02 (amendment 2, Phenix 2.3; `out/rsr.json`, `out/section2_rsr.md`). Peptide models refined into the full pool maps differ by 0.26 (A–B), 0.44 (A–C) and 0.41 Å (B–C); the coordinate error (half-map 1 vs half-map 2 models) is 0.41 / 0.45 / 0.63 Å (A / B / C). Ratios 0.58–0.70 (≥ 3 required); no residue reaches 3× its own error (largest 1.2×, F5). The three states have the same peptide model within error. | **fail** |

What this means: a focused classification of this pocket produces strong, focus-localised class differences whatever
the data contain. Classifying pure solvent gives the same strength. Every rerun splits the particles differently,
including a rerun on the same particles that changes only the random seed.
One observation to discuss: arm1's pools also differ in the TM core (3.8–5.3× noise), while the solvent control's do not
(1.0×). Something real may co-vary with arm1's classes, but it is not localised to the ligand, and the class assignment
itself does not reproduce.

## Claim B — verdict: **ambiguous** (every test passes except test 2 as pre-registered; see the test-2 caveat)
| # | Test | Result | Pass? |
|---|---|---|---|
| 1 | Difference vs noise | Extreme classes 1 vs 2 (J403 / J404): TMD-region RMS ratio 9.1 (≥ 3). | pass |
| 2 | Location | Rigid-fit TMD rotation between the classes ≈ 8° (≥ 1°), but only 35 % of > 4 SD voxels lie within 4 Å of the receptor (≥ 50 % required). | **fail** |
| 3 | Equal N | Met by design (J278 classes 553k–580k, < 10 % apart). | pass |
| 4 | Confounders | Cramér's V ≤ 0.041. | pass |
| 5 | Reproducibility | Per-particle twist, Spearman ρ vs J278: J279 0.40, half 0 0.56, half 1 0.52 (≥ 0.30). Twist axes within 1.8–10° of each other, 16° from the membrane normal. | pass |
| 6 | Cross-arm | arm2 J264 particles (J418): TMD twist range 12° (≥ 1°) about an axis 8° from arm3's (≤ 30°); per-particle twist on shared particles ρ = 0.53. arm1 J189 (J417): range 10.5° about an axis 2.9° from arm3's; ρ = 0.36. | pass |
| 7 | Model | TMD rotation class 1 → class 2: 8.2° (half A) / 7.9° (half B); spread between half maps 0.16–0.17°; ratio 47 (> 3). | pass |

- The twist is real and reproducible. It is about the receptor's long axis, with a range of about 15° across the J278
  classes (±7°), larger than arm3's own ±2–4° estimate.
- **Test 2 caveat, for discussion:** the pre-registered scaling fits Y to X over TM-core voxels, which are the voxels that
  move in this claim. The fitted scale is 0.78, so 22 % of the map leaks into the difference everywhere (G-protein
  ratio 5.3). Fitting the scale on the G protein instead (sensitivity check only, not the verdict) gives 52 % of strong
  voxels at the receptor, which would narrowly pass. The verdict stays as pre-registered unless the PI decides otherwise.
- Supporting only (amendment 2, not part of the verdict): flexible Phenix refinement of the peptide into J403 / J404 gives
  peptide models 0.53 Å apart against a coordinate error of 0.55 Å (ratio 0.96). The twist moves the TMD as a rigid body
  (test 7); it does not change the peptide pose.

## All jobs
All 30 evaluator jobs completed (J389–J418, 2026-11-30 18:50 → 2026-12-01 19:57 UTC). The class_3D runs were I/O-bound
(4 concurrent reads of 0.6 TB stacks over NFS, no SSD cache, GPUs mostly idle) and took 4–6.5 h each instead of
J225's 1.5 h.

## For discussion: the case study did the same thing
arm1 followed the guidance's case-study route here. The case study also ran focused 3D classification of the ligand site
(K = 10, equal-sized classes, ESS ≈ 2.8) and regrouped the classes by ligand shape. The walkthrough says that which
class numbers fell where varied between runs, but a circular-ordered class kept appearing. Our test 5 asks a stricter
question: do the same particles land in the same pool? They do not (median ARI 0.006). And the rerun classes do not
correlate well with arm1's pool patterns either (site CC ≤ 0.40). Test 1 adds that a solvent-focused classification
produces equally strong focus-localised differences. Whether "a ring-like class recurs" should count as reproducibility
is a criterion question for the PI. Under the criteria fixed in advance, the claim is an artifact.
