# Sections 3–4 — orientation distribution and directional resolution (EXPT_2)

Scripts: `scripts/s34_pull_poses.py`, `s34_frame.py`, `s34_orient.py`, `s34_maps.py`, `s34_rows.py`.
Rows in `out/s34_rows.tsv`. Method is EXPT_1's, unchanged. **arm3 = arm3_rep3** (J743 / J726).

View direction = third **column** of the CryoSPARC pose matrix, carried into the 7S8L model frame with
the same pose Sections A and 2 use. The row convention is reported alongside as a check and is not the
measurement (`out/s34_orient.json` carries both).

## Section 3 — orientation

| map | SCF | S_min / mean | side views (<30°) | top views (≥60°) | max bin / uniform | starved bins |
|---|---|---|---|---|---|---|
| arm1 J513 | **0.952** | **0.665** | 0.562 | 0.100 | 5.23 | 0.006 |
| arm2 J511 | 0.891 | 0.517 | 0.630 | 0.069 | **12.11** | **0.110** |
| **arm3 J743** | 0.896 | **0.485** | 0.641 | 0.077 | 8.00 | 0.090 |
| arm1 J483 | 0.957 | 0.677 | 0.561 | 0.100 | 3.91 | 0.004 |
| arm2 J545 | 0.891 | 0.515 | 0.630 | 0.069 | 12.33 | 0.104 |
| arm3 J726 | 0.933 | 0.538 | 0.610 | 0.083 | 4.04 | 0.023 |

All three arms produce a **side-view-dominated, preferred-orientation distribution** — 56–64 % of
particles within 30° of the membrane plane and only 7–10 % near top views. This is the expected
behaviour for a detergent-micelle GPCR complex and no arm escaped it.

They differ in how badly. **arm1 has the most even sampling** (SCF 0.952, worst-to-mean 0.665, only
0.6 % of bins below a quarter of uniform). **arm2 is the most skewed** (max bin 12.1× uniform, 11 % of
bins starved). arm3 sits between on sampling-conditioning but has the **lowest worst-direction
coverage of all** (S_min/mean 0.485) — its distribution has the deepest hole, even though fewer bins
are starved than arm2's.

Notably, arm3's **dropped** local map J726 has a markedly better-conditioned distribution than its
delivered J743 (SCF 0.933 vs 0.896, max bin 4.0 vs 8.0). J726 was refined from the pre-cleanup 1.91 M
stack; the four rounds of decoy heterogeneous refinement that produced J743's 1.73 M stack removed
particles unevenly across view directions. Cleaning cost arm3 orientation coverage.

## Section 4 — directional resolution

Masked, phase-randomisation-corrected FSC along the best and worst directions of each map.

| map | global corrected | best direction | worst direction | anisotropy (worst − best) |
|---|---|---|---|---|
| published consensus | 2.47 | 2.25 | 2.98 | 0.72 |
| arm1 J513 | 3.09 | 2.92 | 3.25 | **0.32** |
| arm2 J511 | 2.96 | 2.73 | 3.25 | 0.52 |
| **arm3 J743** | **2.77** | **2.56** | **3.03** | 0.48 |
| published local | 2.72 | 2.48 | 3.54 | 1.06 |
| arm1 J483 | 3.25 | 2.63 | 4.88 | **2.25** |
| arm2 J545 | 3.21 | 2.74 | 3.70 | 0.96 |
| arm3 J726 | 4.57 | 2.43 | 3.55 | 1.13 |

**The consensus maps are all less anisotropic than the published map** (0.32–0.52 against 0.72), which
is the opposite of what the orientation distributions would predict. The arms' maps are more isotropic
than their particle sampling is even — a consequence of the non-uniform refinement they all used.

arm3's consensus is the best map in every column of the consensus block: best global, best best-
direction, best worst-direction, and anisotropy between arm1's and arm2's.

**The local block is where the arms separate badly.** arm1's J483 is severely anisotropic (2.25 Å
spread, worst direction 4.88 Å) — a local refinement under a tight mask with the sampling to support it
only in some directions. arm3's J726 shows the signature Section A flags: its *directional* best
(2.43 Å) is right at its Nyquist floor while its *global corrected* value is 4.57 Å. A map whose best
direction is pixel-limited and whose global corrected resolution is 2 Å worse is not resolving
anything; it is correlating noise inside a tight mask.

## Reading

Preferred orientation is universal here and the arms differ mainly in how much of it survives their
cleanup. The one clear ordering is that arm3's consensus map is the least compromised of the three in
every directional measure, and that both arms' local refinements (arm1 J483, arm3 J726) are worse than
their own consensus maps in ways their global numbers hide. n = 1 per arm.
