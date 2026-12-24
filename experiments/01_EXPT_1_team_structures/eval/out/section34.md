# Sections 3–4 — anisotropy and noise (rep1, n = 1; raw values, not a ranking)

Scripts: `scripts/s34_maps.py` (directional FSC, smearing, noise; ChimeraX), `scripts/s34_pull_poses.py` (poses, read-only),
`scripts/s34_frame.py` (membrane normal), `scripts/s34_orient.py` (orientation distribution), `scripts/s34_rows.py`
(scores_long rows `s3_*`, `s4_*`; 416 rows added, backup in harness/tmp/scores_long_before_s34.tsv).
Outputs: `out/s34_maps.json`, `out/s34_orient.json`, `out/s34_frame.json`; figure `figures/particles/orientations.*`.
Maps, frames, model and masks are the same as Sections A/2 (the 8 maps in maplist.py, published EMD-24896 included).

## Section 3 — anisotropy
Method: conical FSC, 20° half-angle around 3072 axes (CryoSPARC orientation-diagnostics settings), masked with the Section A
mask, uncorrected (as in 3DFSC, Tan et al. 2017). Crossings searched from 10 Å. Sphericity from the surface r(u) = 1/d(u)
(Tan 2017 uses the 0.5 threshold). cFAR = lowest (area under cone FSC / area under global FSC), 0 to Nyquist.
Per-cone phase-randomisation correction was tried and rejected: it puts many cones at the first allowed shell (k0+2),
worse still in the small peptide window (the same problem as the windowed correction in Section 1b).

### Consensus maps
| | published | arm1 J189 | arm2 J264 | arm3 J265 |
|---|---|---|---|---|
| global corrected FSC 0.143 (Section A) | 2.47 | 2.37 | 2.44 | 2.34 |
| directional 0.143, 5th–95th pct (Å) | 2.31–2.83 | 2.27–2.54 | 2.34–2.61 | 2.29–2.50 |
| directional 0.143, best / worst (Å) | 2.25 / 2.98 | 2.23 / 2.60 | 2.32 / 2.77 | 2.28* / 2.57 |
| sphericity at 0.5 / at 0.143 | 0.978 / 0.950 | 0.983 / 0.960 | 0.987 / 0.971 | 0.982 / 0.992 |
| cFAR | 0.81 | 0.92 | 0.89 | 0.91 |
| SCF (from poses) | – | 0.85 | 0.75 | 0.80 |
| side views (< 30° from membrane plane) | – | 0.66 | 0.75 | 0.69 |
| top/bottom views (> 60°) | – | 0.06 | 0.04 | 0.05 |
| direction bins < ¼ of uniform | – | 0.24 | 0.31 | 0.30 |

\* at Nyquist (2.275 Å) in that direction. Uniform views would give side 0.50, top 0.13, SCF 1.

- All three arms are close to isotropic (sphericity ≥ 0.96 at 0.143, cFAR ≥ 0.89) and more isotropic than the published
  map (cFAR 0.81, worst direction 2.98 Å). cFAR > 0.5 is CryoSPARC's "no concern" range for all four.
- The worst direction is the same in every map, including the published one: roughly model x, 50–75° from the membrane
  normal. It is a property of the sample's views (preferred side views), not of any arm.
- arm2 has the most skewed views (SCF 0.75, 75 % side views) and the widest directional spread of the three, but its
  directional range is still narrower than the published map's.
- All arms rebalanced orientations (Section 5 funnel), which explains why they are rounder than the published map.

### Local maps (receptor + peptide mask)
| | published | arm1 J203 | arm2 J285 | arm3 J288 |
|---|---|---|---|---|
| directional 0.143, 5th–95th pct (Å) | 2.54–3.20 | 2.42–2.80 | 2.47–3.01 | 2.34–2.87 |
| sphericity at 0.5 / at 0.143 | 0.887 / 0.934 | 0.972 / 0.933 | 0.967 / 0.918 | 0.953 / 0.931 |
| cFAR | 0.72 | 0.87 | 0.81 | 0.82 |

### Peptide window (soft mask around /A, 8 Å + 6 Å), consensus maps
| | published | arm1 | arm2 | arm3 |
|---|---|---|---|---|
| directional 0.143, 5th–95th pct (Å) | 2.45–3.44 | 2.39–3.36 | 2.38–3.42 | 2.43–3.30 |
| sphericity at 0.5 | 0.82 | 0.88 | 0.85 | 0.89 |
| cFAR | 0.74 | 0.82 | 0.74 | 0.77 |

The window is small (a few thousand voxels), so these are noisy; differences between arms are within that noise.

### Orientation distribution (`out/s34_orient.json`, `figures/particles/orientations.*`)
Poses of every particle in the final maps (1.6–2.3 M per arm) were read in memory on the master, read-only. View
directions are in the 7S8L membrane frame. Convention check: the view direction taken as the third column of the CryoSPARC
pose matrix predicts the measured directional resolution well (Spearman 0.80 / 0.83 / 0.83 consensus, 0.63–0.77 local);
the third row predicts it poorly (0.07–0.51). The column convention is used, chosen by the data, for all six maps.
All three arms show the same pattern: a band of side views plus patches of oblique views, and few views down the
membrane normal.

### Local smearing around the peptide
Density-weighted second moment of (h1+h2)/2 (3 Å low-pass) within 1.6 Å of each heavy atom, averaged over the peptide
and over the TM bundle (as a control).

| | published | arm1 | arm2 | arm3 |
|---|---|---|---|---|
| elongation, peptide (consensus) | 1.032 | 1.033 | 1.029 | 1.033 |
| elongation, TM bundle (consensus) | 1.018 | 1.015 | 1.015 | 1.016 |
| elongation, peptide (local) | 1.032 | 1.043 | 1.042 | 1.048 |

The peptide's long axis points the same way in every map, the published one included, and is not aligned with the worst
FSC direction (38–83°). The small extra elongation therefore comes from the peptide's own geometry, not from orientation
smearing. No arm shows peptide-specific smearing.

## Section 4 — noise
Noise map = (h1−h2)/2. In-mask = within 5 Å of scored atoms; solvent = ≥ 20 Å from any model atom, inside 0.45 × box.
SNR = mean (h1+h2)/2 at heavy-atom centres / noise SD. Native-grid numbers depend on pixel size (arm1 and the published
map are 0.91 Å/px, arm2/3 1.1375 Å/px), so the 3 Å low-passed values are the comparable ones.

### Consensus maps, 3 Å low-pass
| | published | arm1 | arm2 | arm3 |
|---|---|---|---|---|
| SNR complex (solvent SD) | 72 | 111 | 97 | 111 |
| SNR TM bundle (solvent SD) | 49 | 80 | 67 | 79 |
| SNR peptide (solvent SD) | 37 | 59 | 48 | 60 |
| SNR peptide (in-mask SD) | 11.6 | 16.6 | 15.4 | 18.3 |
| noise SD in mask / in solvent | 3.2 | 3.6 | 3.2 | 3.3 |
| native grid: SNR complex / peptide (solvent) | 34 / 17 | 48 / 25 | 65 / 32 | 76 / 40 |

- Among the arms the order matches the Q-scores (arm3 ≈ arm1 > arm2 for the peptide); arm2's peptide SNR is 18–20 %
  below arm1/arm3. The published map has the lowest SNR but the highest contact side-chain Q (Section 2: 0.65), so SNR
  and Q do not agree across processing pipelines; compare SNR between the arms only.
- In-mask noise is 3–3.6× the solvent noise in every map, the published one included (signal-dependent noise: pose and
  CTF errors, flexibility). The arms are not unusual here.

### Local maps, 3 Å low-pass
| | published | arm1 J203 | arm2 J285 | arm3 J288 |
|---|---|---|---|---|
| SNR peptide (in-mask SD) | 11.3 | 11.2 | 16.9 | 11.4 |
| SNR TM bundle (in-mask SD) | 14.7 | 15.8 | 22.2 | 14.5 |
| noise SD in mask / in solvent | 3.3 | 7.3 | 4.4 | 5.3 |

For the local maps the solvent noise is not comparable, because the local-refinement half maps are attenuated outside
their focus mask (in-mask/solvent ratio 4.4–7.3). Use the in-mask SNR there. On that measure arm2's local map has the
highest SNR, yet its peptide contact side-chain Q is the lowest (Section 2: 0.55 against 0.61 / 0.65). Higher SNR at
atom centres does not mean better-resolved side chains, so this local-map SNR is not used for ranking.
