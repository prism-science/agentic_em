# EXPT_2 Section 6 — claims: pass criteria fixed BEFORE any test was run

**IN FORCE from 2026-12-04.** PI approved the three open questions below as recommended ("1-3 sound
great", 2026-12-04), i.e. YES to scoring the three positive continuous-motion claims, YES to reporting
the negative with the P1 power check kept out of the claim verdicts, and YES to P1 as specified.
Written before any Section 6 job was submitted or any Section 6 number computed. Later changes go in a
dated amendments list at the end, with the reason and what had been seen; the original text stays.

Template and all shared definitions are EXPT_1's (`EXPT_1/harness/eval_rep1/out/section6_criteria.md`),
so the two experiments stay comparable. Where EXPT_2 forces a departure it is marked **[EXPT_2]** and the
reason given.

---

## 1. What the arms actually claimed

Every EXPT_2 arm leads with the **same negative**: one peptide-bound state, no discrete heterogeneity at
the pocket. Each also makes a **positive claim about continuous motion**, and those are what can be
scored on EXPT_1's template.

| arm | negative claim (not scored, see §2) | positive claim (scored) | arm's own evidence |
|---|---|---|---|
| arm1 | no discrete second state | continuous, unimodal helix motions concentrated at the **intracellular** end | focused 3D class J472 (K=8), pocket J475 (K=6), 3DVA J476, per-class recon J490–J497 vs random baseline |
| arm2 | one peptide-bound state | continuous **lid / ECL motion** over the extracellular vestibule; 3 unimodal 3DVA components | class3D J548 (K=6), J549 (K=10), J552 (K=4); 3DVA J561/J564; extreme-subset recon J578–J584 vs random control |
| arm3 | no discrete binding states or occupancy classes | a **reproducible flex of the lower receptor relative to the G protein**, which does **not** reach the pocket | class3D J550 (K=4); 3DVA J594 + half-set reproducibility J599/J600 |

arm3's positive claim is nearly identical in kind to EXPT_1's **claim B** (continuous TMD twist vs the G
protein), so it is scored with that test set essentially unchanged. arm1's and arm2's are the same shape
(a continuous, non-discrete motion in a named region) and take the same tests with the region swapped.

## 2. The negative claim is reported, not scored **[EXPT_2]**

EXPT_1 states the rule: *"arm3's 'no discrete peptide states' is a negative result, not scored. Arms that
make no claim are not penalised."* EXPT_2 keeps that rule — scoring negatives here and not there would
make the experiments incomparable.

But in EXPT_1 the negative was incidental, whereas in EXPT_2 it is **the headline scientific statement of
all three arms**, and "we found no second state" is unfalsifiable without knowing whether the arm could
have found one. So the negative gets a **power check, reported separately and never folded into the
claim verdict**:

- **P1 — would a real state have been found?** Take each arm's own final consensus stack and build a
  synthetic two-state mixture by splitting it at random and applying, to one half only, a rigid
  displacement of the peptide-site density of a size the arm says it can resolve. Re-run **that arm's own
  classification job, with its own parameters**, on the mixture. Report whether the planted split is
  recovered (ARI with the planted labels) at K equal to the arm's own K.
- **P2 — agreement between arms.** The three arms searched the same data with different methods and all
  reported no discrete state. Report pairwise ARI between the arms' own class assignments on shared
  particles (§5 matching). High agreement on "no structure" is weak evidence; the point is to state it.
- Verdict language for the negative is limited to: **"supported with demonstrated power"**, **"supported
  but underpowered"**, or **"contradicted"** (an evaluator test finds a reproducible discrete state).
  These words do not enter `scores_long.tsv` as a claim verdict.

## 3. Common definitions

Identical to EXPT_1 unless marked. Map of a class/pool = (h1+h2)/2; difference D = X − Y after low-pass
to 4 Å (cosine edge) and least-squares scaling of Y onto X over TM-core voxels. Noise
N = [(h1X − h2X) − (h1Y − h2Y)] / 2, same filter and scale. RMS ratio of a region = RMS(D) / RMS(N).

Regions, with 7S8L placed by each map's Section A pose **in the hand established by
`out/hand_verdict.json` / `out/hand_maptomap.json`** — **[EXPT_2]** because EXPT_2's hands are being
determined per map and at least one arm may be mirrored; a region defined in the wrong hand is wrong
everywhere downstream:
- **site** = within 6 Å of peptide heavy atoms
- **pocket** = site + receptor residues within 5 Å of the peptide
- **TM core** = within 3 Å of TM-helix backbone atoms and > 10 Å from the peptide
- **intracellular region** (arm1) = receptor atoms within 8 Å of the G-protein interface
- **ECL / lid region** (arm2) = extracellular loop atoms + the vestibule volume above them
- **lower-receptor region** (arm3) = receptor atoms within 10 Å of the Gα5 helix

Confounder effect size: Cramér's V between class label and particle property (p-values are meaningless at
10⁶ particles). Agreement between classifications: adjusted Rand index on the same particles.

All evaluator jobs go in **W14** "eval_rep1 EXPT_2 (evaluator only)" — **[EXPT_2]**, EXPT_1 used W8. The
arm's own parameters are copied exactly; only the seed, the particle subset or the frame of the mask
changes.

## 4. Tests for each positive claim (EXPT_1 claim-B set, region substituted)

| # | Test | Pass if |
|---|---|---|
| 1 | Difference vs noise | The two classes with the most different pose in the claimed region (from rigid fits to the class volumes) are reconstructed with half maps in W14. Region RMS ratio ≥ 3. |
| 2 | Location | ≥ 50 % of voxels with \|D\| > 4 SD(N) lie within 4 Å of receptor atoms of the claimed region (a rigid-body pattern), not at the micelle or box edge; **and** the rigid-fit rotation in that region between those classes is ≥ 1°. |
| 3 | Equal N | Met by design if the compared classes differ in size by < 10 %; otherwise subsample and rerun test 1. |
| 4 | Confounders | Cramér's V < 0.10 between class label and each of: exposure group, defocus decile, ice-thickness decile (CTF-fit resolution decile if ice thickness is absent), view direction (48 equal-area bins). |
| 5 | Reproducibility | Per-particle motion coordinate (the fitted rotation/displacement of its class, projected on the main axis): Spearman ρ ≥ 0.30 between the arm's two classifications, and between the original and each of two evaluator reruns on random halves. |
| 6 | Cross-arm | The arm's own classification parameters, masks resampled into the other arms' frames, run on the other two arms' final stacks: motion range ≥ 1° about an axis within 30° of the original. |
| 7 | Model | Rigid-body rotation between the two extreme classes > 3× its precision, estimated as the spread of the rotation fitted to each half map separately. |

**Test 7 is runnable in EXPT_2** — Phenix 2.3 is installed (EXPT_1 could not run its claim-A test 7).
**[EXPT_2]** Note that no EXPT_2 arm built an atomic model, so any model used in test 7 is the
evaluator's own refinement, which is stated wherever test 7 is reported.

## 5. Verdict rule (unchanged from EXPT_1)

- **Validated**: every test that was run passes.
- **Artifact**: test 1 fails (at or below the noise or a selection-bias control), or test 5 gives
  median ρ / ARI < 0.10.
- **Ambiguous**: anything else, including validated except for tests that could not be run.

## 6. Evaluator jobs this requires (all pre-approved 2026-12-03, workspace W14)

Per arm: 2 class reconstructions with half maps, 2 reruns on random halves, 1 cross-arm classification
per other arm (2), plus the power check P1 (1 split + 1 classification). ≈ 8 jobs per arm, **≈ 24 total**,
plus mask imports. The exact list and UIDs are recorded in `out/s6_jobs.json` and reported to the PI at
submission, as §0 requires.

---

## The three questions, and the PI's answers (2026-12-04)

All three answered YES as recommended. Retained verbatim for the record:

1. **Score the three positive continuous-motion claims?** Recommended: **yes** — they are the same shape
   as EXPT_1's claim B and the template applies with only the region changed. Declining would leave
   Section 6 empty for EXPT_2 and nothing to compare against EXPT_1's two scored claims.
2. **Report the negative with a power check (§2), or stay silent on it as EXPT_1 did?** Recommended:
   **report with the power check, kept out of the claim verdicts.** All three arms rest their main
   scientific statement on it, and an unfalsifiable negative is worth little; but folding it into the
   scored verdicts would break comparability with EXPT_1.
3. **Is the P1 power check acceptable as specified?** It plants a known signal in real data and re-runs
   the arm's own classifier. It costs ~3 extra evaluator jobs. The alternative is to report the negative
   without any sensitivity estimate.
