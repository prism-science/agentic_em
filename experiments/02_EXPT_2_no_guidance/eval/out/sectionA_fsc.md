# Section A: mask check and dip rule (EXPT_2, 2026-12-08)

Script: `scripts/fsc_check.py`; full curves in `out/fsc_check.json`; rows in `out/scores_long.tsv`.
Method is EXPT_1's, unchanged, so the two experiments compare directly: all maps on their native grids
(no resampling); one fixed soft mask from 7S8L, 5 Å dilation + 6 Å cosine edge, identical for every map
— whole model (consensus set) or receptor + peptide (local set); phase randomisation beyond the shell
where the unmasked FSC first falls below 0.8 (k0), independent random phases per half, correction from
k0+2 (as RELION); crossings linearly interpolated. Resolutions in Å at FSC 0.143 unless noted.

**arm3 is `arm3_rep3`** (hand-in J743) from 2026-12-08; see `scripts/runs.py` SWAP_NOTE.

| set | arm | job | px | unmasked | masked, uncorr. | phase-rand. FSC at crossing | corrected (dip rule) | corrected (no dip rule) | Δ | corrected @0.5 |
|---|---|---|---|---|---|---|---|---|---|---|
| consensus | published | EMD-24896 | 0.9100 | 2.78 | 2.48 | −0.021 | 2.47 | 2.47 | +0.00 | 2.80 |
| consensus | arm1 | J513 | 1.1200 | 3.33 | 3.05 | +0.052 | 3.09 | 3.09 | +0.00 | 3.32 |
| consensus | arm2 | J511 | 0.9100 | 3.29 | 2.94 | +0.036 | 2.96 | 2.96 | +0.00 | 3.24 |
| consensus | arm3 | J743 | 1.2133 | 3.08 | 2.76 | +0.011 | **2.77** | 2.77 | +0.00 | 3.04 |
| local | published | EMD-24896 | 0.9100 | 2.78 | 2.71 | +0.016 | 2.72 | 2.72 | +0.00 | 3.48 |
| local | arm1 | J483 | 1.1200 | 3.52 | 3.25 | +0.004 | 3.25 | 3.25 | +0.00 | 7.17 |
| local | arm2 | J545 | 0.9100 | 3.51 | 3.08 | +0.109 | 3.21 | 3.21 | +0.00 | 3.70 |
| local | arm3 | J726 | 1.2133 | 3.45 | 2.83 | **+0.462** | **3.61** | 4.57 | **−0.96** | 4.62 |

## The dip rule is no longer inert — this is new in EXPT_2

**Dip rule (exact, unchanged from EXPT_1):** search the corrected FSC for its first 0.143 crossing
starting at shell k0 + 6; without the rule the search starts at k0 + 2.

EXPT_1 found Δ = 0.000 Å for all eight of its maps and concluded the rule "is inert and can be
dropped". **Do not drop it.** On EXPT_2's arm3 local map J726 the rule changes the answer by **0.96 Å**
(3.61 vs 4.57). Every other map here still gives Δ = 0.00, so EXPT_1's observation was correct for
EXPT_1's maps and wrong as a general conclusion. The rule earns its place on exactly the kind of map
EXPT_1 did not contain.

## Mask check

For six of the eight maps the phase-randomised masked FSC at the crossing is ≈ 0 (−0.021 to +0.052)
and the corrected and uncorrected resolutions agree within 0.04 Å. For those maps the mask is not
inflating anything, the published map included.

**Two maps fail that check, and both are local refinements:**

- **arm2 J545**: noise FSC +0.109, corrected 3.21 against 3.08 uncorrected (+0.13 Å).
- **arm3 J726**: noise FSC **+0.462**, corrected **3.61** against **2.83** uncorrected (**+0.78 Å**,
  and +1.74 Å without the dip rule). Nearly half the apparent correlation at the crossing survives
  phase randomisation, which is the signature of a tight mask correlating noise, not resolved signal.

J726's masked-uncorrected 2.83 Å would otherwise read as the best local map in the experiment. It is
not. This matters for how arm3 is read elsewhere: J726 is the map arm3_rep3 **ran and then dropped**
("poses near-random", its route.md step 5), and the evaluator pulled it read-only only because the
map-table rule requires each arm's best local attempt. The arm's own judgement and this measurement
agree, which is worth saying plainly — the arm did not ship a mask artifact.

## Pixel size is not uniform and limits what can be compared

arm1 1.1200 Å/px (Nyquist 2.24 Å), arm2 0.9100 (1.82), **arm3 1.2133 (2.43)**, published 0.9100 (1.82).
arm3_rep3 has the coarsest sampling of the three. None of the consensus values above is close enough to
its own Nyquist to be pixel-limited, so the consensus column is a fair comparison; but see
`section1b.md`, where arm3's *local-resolution* columns are floored over half the map by this same
choice.

**Ranking, per the PI's standing instruction:** n = 1 per arm. The consensus spread here (2.77 / 2.96 /
3.09 Å) is larger than EXPT_1's (~0.1 Å) but is still one run each, and Section 5 shows that at equal
particle count the three arms' maps are far closer than these numbers suggest. Report the ordering;
do not call it a ranking.
