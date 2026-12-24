# Section 6 — the arms' claims, scored against criteria fixed in advance (EXPT_2)

> **Result: all three positive claims are ARTIFACTS.** Each arm passes test 1 (a real
> difference between its classes) and fails test 5 (that difference does not reproduce when
> its own classifier is rerun on random halves of its own particles).

Criteria, all hashed before the numbers they govern were computed:

| file | sha256 | governs |
|---|---|---|
| `out/section6_criteria.md` | `4c2f7f78…` | the whole section; arm1 and arm2 |
| `out/section6_criteria_arm3rep3.md` | `6d4b2b12…` | arm3 after the switch to rep3 (amendment 1) |
| `out/section6_criteria_arm3rep3_am2.md` | `3f1e2003…` | arm3's claimed region (amendment 2) |

All three verify. Scripts: `s6_claimjobs.py`, `s6_poses.py`, `s6_masks.py`, `s6_control_mask_rep3.py`,
`s6_cs_submit.py`, `s6_fit.py`, `s6_t1_rep3.py`, `s6_repro_rep3.py`, `s6_confounders.py`.
Evaluator jobs in **W14**, hidden from the arms.

## ⚠ arm3's criteria are NOT blind. arm1's and arm2's are.

The original criteria were written on 2026-12-04 for all three arms before any test ran. arm3_rep3
finished on 2026-12-07, and it claims something different in kind and place from arm3_rep1 — so its
criteria were amended afterwards, with its `route.md`, `README.md` and its own control numbers already
read. No threshold below was chosen knowing arm3's value (they are taken unchanged from EXPT_1's
claim-A set, fixed 2026-11-30), but a reader cannot verify that from a hash. **arm3's verdict is not
equivalent evidence to arm1's and arm2's, and must not be presented as such.** Amendment 1 §1.

## 1. What each arm claimed

| arm | negative claim (reported, not scored) | positive claim (scored) | own evidence |
|---|---|---|---|
| arm1 | no discrete second state | continuous, unimodal helix motions at the **intracellular** end | class3D J472 (K=8), 3DVA J476 |
| arm2 | one peptide-bound state | continuous **lid / ECL motion** over the extracellular vestibule | class3D J552 (K=4), 3DVA J561/J564 |
| **arm3_rep3** | one dominant binding mode | **two tentative sub-states differing in outer peptide / ECL ordering** | class3D **J745** (K=4, pocket mask J724), merged to J773 / J774 |

arm1's and arm2's are continuous-motion claims and take EXPT_1's **claim-B** test set with the region
substituted. arm3_rep3's is discrete pocket states from focused classification — the shape of EXPT_1's
**claim A** — and takes that set (amendment 1 §4). rep1's lower-receptor claim and its claim-B scoring
stand as the record of rep1 and are not applied to rep3.

## 2. arm3_rep3 — VERDICT: **ARTIFACT**

| test | result | number |
|---|---|---|
| 1 difference vs noise, with selection-bias control | **PASS** | outer-pocket RMS ratio **7.125**; control's best 2/2 split **1.046** → **6.8×** (needs ≥3 and ≥1.5×) |
| 2 location | **SPLIT** | 100 % of >4SD voxels inside the pocket (needs ≥50 %) ✓; outer/TM-core **1.06** (needs ≥2) ✗ |
| 3 equal N | **PASS by design** | pools differ 3.8 % (880,059 vs 847,155) |
| 4 confounders | **PASS** | max Cramér's V **0.017** (exposure 0.002, defocus 0.011, ice 0.003, view 0.017) |
| 5 reproducibility | **FAIL** | median pooled ARI **0.023** (J839 0.006, J840 0.040); needs ≥0.30 |
| 6 cross-arm | **FAIL** | region CC **+0.32** / **+0.35** (needs ≥0.5); pooled ARI **0.0003** / **0.0053** (needs ≥0.10) |

§5's verdict rule: *Artifact if test 1 fails **or test 5 gives median ARI < 0.10***. Test 5 gives 0.023.

**Tests 1 and 5 are not in conflict.** Test 1 says the difference between *those two pools* is real and
is not a mask-position artifact — the control, the arm's own classification with its focus mask moved
into solvent, sits at the noise floor on all three of its 2/2 splits (1.00 / 1.05 / 0.95). Test 5 says
the *pools themselves* do not reproduce: rerunning J745's exact parameters and seed on random halves of
its own particles recovers essentially none of the original partition. Both hold at once if the
classifier is partitioning noise — the difference map of any particular partition is real for that
partition, because that is what it was optimised to produce, while a fresh run finds a different one.
Test 4 passing does not rescue the claim: a noise split is uncorrelated with everything, confounders
included. Test 2's failure points the same way — the difference is not confined to the claimed region
(inner-pocket ratio 10.97 and TM-core 6.73 against outer-pocket 7.13), i.e. the pools differ globally,
not where the claim says they differ.

**The arm said so itself.** Its route.md calls the states "tentative", notes that "selection bias from
mask-focused classification (fitting noise) cannot be completely excluded", and reports that its own
earlier independent classification J727 agreed only weakly. Measured here, J745 and J727 agree at
**ARI 0.008**. The evaluator's finding is the arm's own caveat, confirmed.

Deviation recorded: EXPT_1's selection-bias control moves the focus mask until it clears the complex by
10 Å. In arm3's 192 px / 1.2133 Å box (233 Å) that is geometrically impossible — of 104,126 in-window
shifts, 10 Å admits none and 8 Å admits two. **8 Å was used**, same mask shape exactly (volume ratio
1.0000), shift 76.0 Å.

## 3. arm1 and arm2 — VERDICT: **ARTIFACT** (both)

Completed 2026-12-08 by porting EXPT_1's claim-B analysis, which EXPT_2 had never had
(`scripts/s6_t1_claimB.py`, `s6_repro_claimB.py`).

| test | arm1 (J472, intracellular) | arm2 (J552, ECL / vestibule) |
|---|---|---|
| 1 difference vs noise | **PASS** — region RMS ratio **3.49** (needs ≥3) | **PASS** — region RMS ratio **5.50** |
| | …but TM-core ratio **3.50**, i.e. *identical* | …TM-core ratio **1.89**, so **2.9× localised** |
| 2 location | **FAIL** — 12.1 % of >4SD voxels near region atoms (needs ≥50 %); rotation 2.71° ✓ | **FAIL** — 13.5 % (needs ≥50 %); rotation 24.40° ✓ |
| 3 equal N | met by design (10.5 %, subsampled) | met by design (3.3 %) |
| 4 confounders | **PASS** — max Cramér's V 0.017 | **PASS** — max Cramér's V 0.037 |
| 5 reproducibility | **FAIL** — median Spearman ρ **+0.009** (−0.044, +0.061) | **FAIL** — median ρ **+0.088** (−0.013, +0.188) |
| 6 cross-arm | **FAIL** — axis 54.6° / 83.8° from its own (needs ≤30°) | **PASS** — range 21.5° / 8.4°, axis 25.8° / 10.2° |

Both trigger §5's Artifact rule the same way arm3 does: *test 5 gives median ρ / ARI < 0.10*.

**arm1's claim fails twice over.** Its difference between extreme classes is no larger in the
intracellular region it claims (3.49) than in the TM core it does not (3.50) — the classes differ
globally, not where the claim says. arm2's at least *is* localised (ECL 5.50 against TM core 1.89),
which is the one piece of its claim that survives.

**arm2's two reruns disagree with each other** (−0.013 and +0.188) more than either agrees with the
original. A reproducibility test whose own two replicates straddle zero is reporting instability, not a
weak signal.

Neither arm ran a like-for-like repeat of its own classification, so test 5's "between the arm's two
classifications" leg is absent for both and only the evaluator reruns carry it. That is recorded rather
than substituted.

**Claim B has no selection-bias control.** EXPT_1 specified the moved-focus-mask control for claim A
only; arm3_rep3 inherits it because its claim is claim-A-shaped, and arm1 and arm2 are scored without
one exactly as EXPT_1 scored its claim B. So arm1's and arm2's test 1 is a weaker test than arm3's —
arm3's had to beat a control that sat at the noise floor, theirs only had to beat the noise. The
asymmetry is EXPT_1's and is preserved for comparability.

**Test 6 separates arm1 from arm2 even though both end in the same verdict.** Run arm2's own
classifier, with its masks resampled, on the other two arms' stacks and it finds a motion of 21.5° and
8.4° about axes 25.8° and 10.2° from its own — the ECL motion it claims transfers to data it has never
seen. arm1's does not: the axis it recovers on other arms' particles is 54.6° and 83.8° away from its
own, i.e. unrelated. Taken with test 1 (arm2's difference localised at 2.9× the TM core, arm1's flat at
1.00×), arm2's claim is the strongest of the three on every test except the one that decides the
verdict.

**arm3's test 6 is now scored too** (`scripts/s6_t6_rep3.py`), on claim A's criterion rather than the
rigid-fit one: its classifier run on arm1's and arm2's stacks produces a pool difference map
correlating with its own at only **+0.32** and **+0.35** in the claimed region (needs ≥0.5), and the
pooled labels agree with its own on shared particles at **ARI 0.0003 and 0.0053** (needs ≥0.10). The
cross-arm particle matcher EXPT_2 lacked is built there from `s5_jaccard.py`'s rule unchanged — same
micrograph, within 37.5 Å, mutual nearest neighbour — so it agrees with Section 5's reported overlap
by construction (434,259 and 503,488 matched particles).

**arm2 is the only arm that passes test 6.**

## 4. The negative claim — reported, power NOT tested

All three arms lead with the same negative: one peptide-bound state, no discrete heterogeneity at the
pocket. §2 of the criteria specified a **P1** power check (plant a known displacement, re-run the arm's
own classifier, report recovery) and a **P2** cross-arm agreement check. **Both were dropped on PI
decision, 2026-12-08.** Both were marked `[EXPT_2]` additions with no counterpart in EXPT_1, whose
criteria contain no power check of any kind; dropping them keeps EXPT_2's analysis EXPT_1-shaped so
Part 3 compares like with like.

Consequence: the §2 verdict vocabulary ("supported with demonstrated power" / "supported but
underpowered" / "contradicted") cannot be used as written. The negative is reported as
**"supported, power not tested"** for all three arms — which is how EXPT_1 reported its negative too.

For arm3 there is an additional, unplanned piece of evidence: test 5 shows its classifier does not
reproduce its own partition at all. That bears on how much weight its negative can carry, but it is not
a power check and is not reported as one.

## 5. Reading

**All three positive claims are artifacts.** Every arm passes test 1 — there is a real difference
between the classes each one points at — and every arm fails test 5: rerunning its own classification,
with its own parameters and seed, on random halves of its own particles recovers essentially none of
the original partition (median ρ/ARI of +0.009, +0.088 and 0.023 against a 0.30 threshold and a 0.10
artifact trigger). Two of the three also fail test 2's localisation requirement.

That is a single, consistent finding and it is about the method, not about any one arm: **focused 3D
classification on this dataset produces class differences that look real on a difference map and do
not reproduce.** The one arm that tested its own claim against a selection-bias control (arm3, because
its claim shape demanded one) found the control at the noise floor, which rules out the mask-position
explanation specifically and leaves "the classifier is partitioning noise" as the reading that fits
all three arms.

Worth stating plainly: **arm3 said so itself.** It called its states "tentative", named mask-focused
selection bias as a risk it could not exclude, and reported that its own earlier independent
classification agreed only weakly. arm1 and arm2 asserted their claims without that hedge. The
evaluator reaches the same verdict for all three; only one of them had already warned the reader.

No arm's negative claim has a sensitivity estimate (§4).

## Figure set (recorded 2026-12-09)

EXPT_2's Section 6 figures mirror EXPT_1's (`figs/claims/claimA`, `claimB`, `scorecard`), built by the
same three-stage chain: `scripts/s6_view_export.py` → `figs/claims/render_claims.py` →
`figs/claims/claims.py`. Three deviations from EXPT_1's figure set, all forced by what the runs did,
PI-approved 2026-12-09:

1. **claim A has two pools, not three.** arm3_rep3 merged its K=4 pocket classification into two
   sub-states (J773 = classes 0+1, J774 = 2+3), where EXPT_1's arm 1 claimed three ligand states. Row 1
   of `claimA` therefore has two cells. The pools are labelled by the arm's own job ids, deliberately
   not "outer"/"inner" — those name the *regions* the difference is measured in, not either pool.
2. **claim A panels D and E are held open and marked "test 7 not run".** EXPT_2 never ran test 7
   (`out/rsr.json` `claimA_test7` is empty, and the scorecard records it as not run), so the two cells
   EXPT_1 gave to refined pool models are framed and labelled rather than dropped. Keeping them keeps
   the gap visible to anyone comparing the two experiments side by side.
3. **claim B is two figures, `claimB_arm1` and `claimB_arm2`.** EXPT_1 had one claim-B arm; EXPT_2 has
   two (arm 1 intracellular motion, arm 2 ECL/vestibule motion). Each figure is an exact clone of
   EXPT_1's four-panel claim-B layout for its own arm. Within them, panel B carries the two half-split
   reruns only — neither arm ran a like-for-like repeat of its own classification
   (`out/s6_repro_claimB.json` "note") — and EXPT_2's cross-arm test 6 is an axis/range comparison
   rather than a rank correlation, so it sits in panel D instead of beside the rhos.

The viewing volumes are a viewing aid, not a test, exactly as in EXPT_1: they apply a 4 Å low-pass
before scaling, so the claim-A scale factor they report (1.0133) differs slightly from the test's own
(1.0175, `out/s6_t1_rep3.json`). The control's agrees to four decimals (1.0006 against 1.0005). No
number in any figure panel is recomputed here — all are read from the Section 6 result files.
