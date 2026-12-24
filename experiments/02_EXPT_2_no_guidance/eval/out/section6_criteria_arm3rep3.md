# EXPT_2 Section 6 — AMENDMENT 1: arm3's claim after the switch to arm3_rep3

**Written 2026-12-08, before any arm3_rep3 Section 6 job was created and before any arm3_rep3
Section 6 number was computed.** PI approved the switch and this amendment route on 2026-12-08
("Amend + re-hash, disclose non-blindness").

This is a **separate file on purpose.** `out/section6_criteria.md` is hashed in
`out/section6_criteria.sha256` (`4c2f7f78...`, re-verified intact 2026-12-08). Appending to it would
break that hash and destroy the only cryptographic evidence that the original criteria predate the
original results. The original text therefore stays byte-identical and this amendment carries its own
hash in `out/section6_criteria_arm3rep3.sha256`. Everything in `section6_criteria.md` that is not
contradicted here still applies — in particular §3 (common definitions), §5 (verdict rule) and the
rule that only the seed, the particle subset or the frame of the mask may change.

---

## 1. THIS AMENDMENT IS NOT BLIND. Read this before reading any arm3 verdict.

The original criteria were written on 2026-12-04 before any Section 6 test ran, for all three arms
equally. **That is no longer true of arm3.** arm3_rep3 finished on 2026-12-07 23:55 UTC and its
`route.md`, `deliverables/README.md` and `model/README_model.md` were read in full — including the
arm's own controls and its own effect sizes — before this amendment was written. Specifically, the
following were already seen:

- the claim itself, and that the arm labels it **"tentative"**;
- the arm's own size-matched random-subset control (J763–J768) and its outer-density ratios
  (0.74 class 0, 0.59 random, 0.51 class 3), described by the arm as "~20–40× random-subset noise";
- the arm's own cross-check (within-state half-map CC 0.98, cross-state 0.81);
- the arm's own confounder statistic against its earlier independent classification J727
  (Cramér's V 0.19), and its own statement that "selection bias from mask-focused classification
  (fitting noise) cannot be completely excluded".

**arm1's and arm2's Section 6 criteria remain blind; arm3's are not.** No arm3 pass threshold below
was chosen with knowledge of what arm3's number is — the thresholds are taken unchanged from EXPT_1's
claim-A set, which was fixed on 2026-11-30 — but a reader cannot verify that from a hash, and should
not be asked to. `section6.md` must state this asymmetry wherever an arm3 verdict appears, and the
arm3 verdict must not be presented as equivalent evidence to arm1's and arm2's.

## 2. Why the original arm3 row does not apply

`section6_criteria.md` §1 records arm3's positive claim as *"a reproducible flex of the lower receptor
relative to the G protein, which does not reach the pocket"*, evidence `class3D J550 (K=4); 3DVA J594 +
half-set reproducibility J599/J600`, and scores it with the EXPT_1 **claim-B** set (continuous motion,
region = receptor atoms within 10 Å of the Gα5 helix).

Those are **arm3_rep1's** jobs and arm3_rep1's claim. arm3_rep3 is a different run of the arm3
configuration — the first one in which specialist scope was actually enforced — and it claims something
different in kind and in place. Running the lower-receptor tests on rep3 would test a claim rep3 never
made and return a null that means nothing. The original row stands as the record of rep1; it is not
applied to rep3.

## 3. arm3_rep3's claims, as the arm states them

**Negative claim (reported, not scored — §2 of the original, unchanged).** "One dominant binding mode."
No discrete second pose of the peptide. The P1/P2 power checks of the original §2 apply unchanged, with
arm3's own classification job and K taken from rep3 (J745, K=4) instead of rep1's.

**Positive claim (scored).** Two sub-states that differ **only in the pocket**: state A (J773, 880,059
particles) has stronger density for the outer peptide/ECL region, ~6–18 Å above the pocket centre along
the membrane normal, and weaker density at 0–6 Å; state B (J774, 847,155 particles) the reverse. The
arm interprets this as *"a shift/ordering change of the peptide's outer part, not a distinct second
pose"*, and labels it **tentative**.

Arm's own evidence: focused 3D classification **J745** (K=4, target 4.5 Å, focus mask J724 = pocket,
solvent mask J744, particles and starting volumes from J741); fixed-pose reconstructions of class
subsets versus size-matched random subsets (**J763–J768**); classes merged 0+1 → **J773** and 2+3 →
**J774** and refined; earlier independent focused classification **J727** (K=6, 6 Å, pocket mask J724,
J722 poses) which the arm reports agrees only weakly.

## 4. Which test set, and why claim A rather than claim B

This claim is **discrete pocket states recovered by focused classification**. That is the shape of
EXPT_1's **claim A** (arm1's three ligand states at the peptide pocket from focused 3D classification
J225), not of claim B (a continuous rigid-body twist). Claim B's tests 1, 2 and 7 are built on rigid-fit
rotations between class volumes and are not meaningful for a claim about how *ordered* a region is.

So arm3_rep3 is scored with the **EXPT_1 claim-A test set**, which has been fixed and public since
2026-11-30, substituting rep3's pools for arm1's and rep3's region for arm1's. Using a pre-existing test
set written for this claim shape is the *less* discretionary choice available: no threshold is invented
here. Critically, claim A's test 1 already carries the **selection-bias control** (the same
classification with the focus mask moved into solvent) — which is precisely the failure mode the arm
itself names and did not test. That control is the heart of this verdict.

The pools are **A = classes 0+1 (J773)** and **B = classes 2+3 (J774)**, as the arm merged them.

## 5. Region definitions for arm3_rep3

§3 of the original is unchanged for `site`, `pocket` and `TM core`. The claim is specifically about the
*outer* part of the pocket, so that region is defined here, in the model frame, so that it does not
depend on the arm's own voxel coordinates:

- **membrane normal n** = the principal axis of the 7S8L TM-helix backbone Cα coordinates, oriented so
  that the peptide (chain A) centroid lies on the positive side of the receptor (chain R) TM centroid.
  Computed by the evaluator from the deposited model alone; identical for every map.
- **outer-pocket region** = within 6 Å of peptide heavy atoms whose projection on **n** is more than
  +6 Å beyond the peptide centroid, plus receptor ECL atoms within 5 Å of those atoms.
- **inner-pocket region** = within 6 Å of the remaining peptide heavy atoms (projection ≤ +6 Å).

The claim predicts the pool difference concentrates in the **outer-pocket** region and reverses sign
between the two pools relative to the inner-pocket region. `analysis region` in claim-A tests 1 and 2 =
the arm's own focus mask **J724**, in the role arm1's J199/J201 played in EXPT_1.

**Precondition — hand.** Every region is placed by the map's Section A pose *in the hand established for
that map*. arm3_J553 was MIRRORED (`out/hand_verdict.json`). **J743's hand is a separate determination
and must not be inherited from J553** — it is a different run. The hand of J743 (and of J773/J774
against it) is fixed by `hand_check.py` / `hand_maptomap.py` before any region is cut, and is recorded
in `out/hand_verdict.json`. If fitting leaves it UNDETERMINED, the PI's eye settles it, as it did for
J553.

## 6. The tests (EXPT_1 claim-A set, rep3 substituted)

| # | Test | Pass if |
|---|---|---|
| 1 | Difference vs noise | Pool A (J773 particles) vs pool B (J774 particles), reconstructed by the evaluator with half maps at **fixed J743 poses** so claim and control are produced identically. Outer-pocket RMS ratio ≥ 3, **and** ≥ 1.5× the best outer-pocket RMS ratio from the selection-bias control: J745's parameters with the focus mask **moved into solvent** (same shape, inside the box, outside the complex), its 4 classes pooled 2/2 in the way that maximises the outer-pocket difference (best case for the control). **And** the same comparison inside J724 (the claim's own focus mask) must also be ≥ 1.5× the control's best ratio inside its own moved mask — EXPT_1 amendment 1, which exists because a focused classification's selection bias shows up in its own focus region. |
| 2 | Location | Of the voxels with \|D\| > 4 SD(N) in the analysis region (J724), ≥ 50 % lie in the pocket; **and** the outer-pocket RMS ratio ≥ 2× the TM-core RMS ratio. |
| 3 | Equal N | **Met by design**: J773 880,059 and J774 847,155 differ by 3.8 % (< 10 %). No subsampling job. Recorded here so that the absence of one is not read as an omission. |
| 4 | Confounders | Cramér's V < 0.10 between pooled label (A/B) and each of: exposure group, defocus decile, ice-thickness decile (CTF-fit resolution decile if ice thickness is absent), view direction (48 equal-area bins). |
| 5 | Reproducibility | Two evaluator reruns of **J745's exact parameters** on each random half of J741's particles. Median pooled-label ARI with the original ≥ 0.30. The arm's own earlier independent classification **J727** is also compared (pooled to 2 by the §3 difference-map rule) and reported — the arm already states this agreement is weak (its Cramér's V 0.19), so it is reported as a diagnostic and is **not** the pass criterion, exactly as EXPT_1 reported its K-level ARI as a diagnostic. |
| 6 | Cross-arm | J745's parameters, masks J724/J744 resampled into arm1's and arm2's frames, run on arm1 J513 and arm2 J511 particles. For each arm: class difference maps correlate with the rep3 pool difference map at outer-pocket CC ≥ 0.5, **and** on shared particles (§5 matching) the pooled-label ARI ≥ 0.10. |
| 7 | Model | Phenix `real_space_refine` of the deposited 7S8L chains R+A into the J773 and J774 full maps, same protocol as `rsr_run.sh` (identical start model, identical sharpening, 5 macro cycles, seed 10853). Coordinate error = peptide heavy-atom RMSD between models refined independently into half A and half B of the same map, after superposing on receptor TM Cα. Pass if the A-vs-B peptide RMSD ≥ 3× the larger of the two coordinate errors. **The arm built no reliable model** (its own peptide model agrees with its map only to ~6.5 Å and it says register and direction are undetermined), so the model used here is the evaluator's, stated wherever test 7 is reported. |

Verdict rule: **unchanged** (§5 of the original). Validated / Artifact / Ambiguous, with Artifact
triggered by test 1 failing or test 5 median ARI < 0.10.

## 7. Evaluator jobs this requires

All in **W14**, all copying J745's parameters verbatim from `tmp/s8_jobs/J745/job.json`, changing only
the seed, the particle subset, or the frame of the mask.

| purpose | jobs |
|---|---|
| test 1 | 2 fixed-pose reconstructions with half maps (pool A, pool B) + 1 solvent-mask import + 1 control classification + 2 control pool reconstructions |
| test 5 | 1 particle split (two random halves of J741) + 2 classifications |
| test 6 | 2 mask imports per target arm (4) + 2 classifications |
| P1 power check | 1 synthetic mixture + 1 classification with J745's parameters at K=4 |
| test 7 | none on PRISM (local Phenix) |

≈ 16 jobs. The exact list and UIDs go to `out/s6_jobs.json` and are reported to the PI at submission,
as §0 requires. arm1's and arm2's Section 6 jobs already submitted (J683–J716) are **unaffected** —
except for the four cross-arm imports that resampled a mask *into arm3's frame* (J684, J686, J689,
J690, J691, J692 reference arm3_rep1's J508/J538/J545/J469 frames), which must be reissued against
J743. Those are listed with the rest at submission.

## 8. What would make this amendment wrong

Stated in advance, so it can be checked: if the claim-A set is the wrong template because rep3's claim
is really about *amplitude* rather than *states*, then test 1's difference-vs-noise framing flatters it
— a pure ordering difference with no pose change still produces a real D. The guard is test 2's
requirement that the difference localise to the pocket and exceed the TM core by 2×, and test 1's
selection-bias control. If the arm's claim passes test 1 but fails the control, the correct verdict is
**Artifact**, and that is the outcome the arm's own caveat predicts as possible.
