# EXPT_2 Section 6 — AMENDMENT 2 to arm3_rep3's criteria: the outer-pocket region is a VOLUME

**Written 2026-12-08, before any arm3_rep3 test-1, test-2 or test-5 number was computed.** The
reconstructions it will be computed from (J845–J848 claim, J850–J853 control) had finished and their
half maps were on disk, but no difference map, RMS ratio, correlation or ARI had been calculated, and
none of the pass thresholds below is changed from amendment 1.

Amends: `out/section6_criteria_arm3rep3.md` §5 (sha256 `6d4b2b12…`, unchanged on disk).
Does not amend: anything in `out/section6_criteria.md` (sha256 `4c2f7f78…`, unchanged on disk).

## What is wrong with amendment 1 §5

Amendment 1 defined arm3_rep3's claimed region from **deposited 7S8L atoms**:

> **outer-pocket region** = within 6 Å of peptide heavy atoms whose projection on **n** is more than
> +6 Å beyond the peptide centroid, plus receptor ECL atoms within 5 Å of those atoms.

Measured, that region contains **13 atoms**. The reason is structural, not a coding error:
**7S8L models cortistatin-14 only as residues 3–8.** Those six residues span −6.9 Å to +6.6 Å along
the membrane normal, so almost nothing in the deposited model lies beyond +6 Å. The deposited
structure does not model the part of the peptide arm3_rep3's claim is about. An RMS ratio over 13
atoms is not a measurement.

This is itself a finding and `section6.md` should say it: the claim concerns density the reference
deposition does not account for.

## The replacement

The region becomes a **volume**, not an atom selection. There is precedent in these criteria: §3's
ECL/lid region for arm2 is already "extracellular loop atoms **+ the vestibule volume above them**",
with the note in `scripts/s6_regions.py` that "the vestibule is a volume and is added by the map
scripts, not here". arm3_rep3's region is handled the same way.

Using, unchanged from amendment 1, the membrane normal **n** = the principal axis of the 7S8L TM-helix
backbone, signed so the peptide lies on the positive side of the receptor TM centroid, and the origin
= the deposited peptide (chain A) centroid:

- **outer-pocket region** = voxels of the arm's own focus mask **J724** whose projection on **n**
  exceeds **+6 Å**.
- **inner-pocket region** = the remaining voxels of J724 (projection ≤ +6 Å).

Measured on J724 in the model frame via J743's Section A pose: the mask spans −25.2 Å to +19.4 Å and
holds 26,269 voxels above 0.5, of which **5,394 (20.5 %) are outer** and 20,875 inner. Both parts are
large enough to carry an RMS ratio.

Three reasons this is the right region rather than a convenient one:

1. It is **the arm's own claim, in the arm's own numbers**. Its route.md says the two sub-states
   differ "6–18 Å above the pocket centre" versus "0–6 Å". The +6 Å boundary is the arm's, not one
   chosen here, and it is the same +6 Å amendment 1 already fixed.
2. It is **the arm's own mask**. J724 is the focus mask its classification actually used, and
   amendment 1 §6 already names J724 as the analysis region for tests 1 and 2.
3. It **removes a dependence on the deposited model** where the deposited model is silent, while
   keeping the model frame — n and the origin are still defined by 7S8L alone, so the region is
   identical for every map and no arm's voxel coordinates enter its definition.

## What does NOT change

- Every pass threshold of amendment 1 §6: test 1 RMS ratio ≥ 3 and ≥ 1.5× the control's best, test 2's
  ≥ 50 % and 2× TM-core, test 4's Cramér's V < 0.10, test 5's ARI ≥ 0.30, test 6's CC ≥ 0.5 and
  ARI ≥ 0.10, test 7's 3× coordinate error.
- The verdict rule, the pools (A = J745 classes 0+1, B = classes 2+3), the selection-bias control, the
  evaluator job list, and the disclosure in amendment 1 §1 that **arm3's criteria are not blind**.
- `inner_pocket` keeps its role from amendment 1: the claim predicts the difference reverses sign
  between outer and inner, and that is reported either way.

## What would make this amendment wrong

If the J724 mask is itself asymmetric in a way that manufactures an outer/inner difference — for
instance if its soft edge falls inside the outer region and not the inner one. The guard is that the
**control uses the same mask, moved into solvent**, and is pooled and measured identically; a mask
artifact appears in both and cancels in the claim-over-control ratio that test 1 actually requires.
