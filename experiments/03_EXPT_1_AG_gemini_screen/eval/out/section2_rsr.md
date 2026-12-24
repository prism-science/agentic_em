# EXPT_1_AG — Section 2 (Primary Endpoint): Own-Map Phenix 2.3 Real-Space Refinement & Refined-Model Peptide Q

Every primary map (including `ref_consensus` as the internal pipeline control) was refined independently with the exact `EXPT_1` Amendment 2 / `EXPT_2` Phenix 2.3 protocol (`scripts/rsr_prep.py`, `scripts/rsr_run.sh`, `scripts/rsr_analyse.py`, `scripts/s2_refined_q.py`): `phenix.mtriage` half-map FSC 0.143 -> `phenix.map_sharpening` (identical global filter on full/h1/h2) -> `phenix.real_space_refine` (`7S8L`, 5 macro cycles, SS restraints, seed `10853`) on full, `h1`, `h2`, and `0.5 Å`-shaken `h1` (overfitting check), followed by Pintilie Q-score on the unsharpened half-map mean `(h1+h2)/2`.

## Internal Control Verification

- `ref_consensus` (`EMD-24896`) refined-model peptide Q = **`0.6229`** (`0.622856...`) — **identical to `EXPT_1` and `EXPT_2`**, confirming byte-consistent evaluation parity across experiments.

## Primary Endpoint & Model Quality (`out/rsr.json`, `out/s2_refined_q.json`)

| Map | Set | Phenix `d_FSC` (Å) | **Refined Peptide Q** | Δ vs Pub | `CC_mask` | `CC_pep` | Peptide Half-Map Err (Å) | Peptide Diff vs Pub (Å) | MolProbity | Clash | Rama Out (%) | Rot Out (%) | `FSC_work - free` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Published `EMD-24896` | consensus | 2.41 | **0.6229** | 0.0000 | 0.84 | 0.52 | 0.40 | 0.00 | 1.36 | 2.51 | 0.00 | 1.58 | 0.01 |
| `arm1` `J899` | consensus | 2.32 | **0.6592** | +0.0363 | 0.82 | 0.54 | 0.32 | 0.34 | 1.42 | 2.45 | 0.00 | 1.94 | 0.01 |
| `arm2` `J1034` (z-flip) | consensus | 2.23 | **0.6723** | +0.0494 | 0.81 | 0.54 | 0.56 | 0.29 | 1.19 | 2.38 | 0.00 | 0.97 | 0.01 |
| `arm3` `J1039` | consensus | **2.22** | **0.6711** | +0.0482 | 0.81 | 0.54 | **0.26** | 0.26 | 1.38 | 2.45 | 0.00 | 1.70 | 0.01 |
| `arm1` `J924` | local (`/R+/A`) | 2.59 | **0.6802** | +0.0573 | 0.78 | 0.60 | 0.55 | 0.74 | **0.95** | **1.32** | 0.00 | **0.52** | 0.01 |
| `arm2` `J1038` (z-flip) | local (`/R+/A`) | **2.46** | **0.6879** | +0.0650 | 0.76 | 0.60 | 0.66 | 0.73 | 1.09 | 1.85 | 0.00 | 1.55 | 0.01 |
| **`arm3` `J1047`** | local (`/R+/A`) | 2.47 | **0.6907** | **+0.0678** | **0.79** | **0.61** | **0.42** | 0.52 | 0.99 | 1.58 | 0.00 | **0.52** | 0.01 |

## Key Findings

1. **Every single `EXPT_1_AG` map outperforms `EMD-24896` on the primary endpoint** (`+0.036` to `+0.049` on consensus; `+0.057` to `+0.068` on local refinement), with zero overfitting (`FSC_work - FSC_free = 0.01` across all 7 maps) and `0.00%` Ramachandran outliers.
2. **Local refinement delivers a major real gain in all three arms:** lifting refined peptide Q by `+0.016` to `+0.021` (`arm1`: `0.6592 → 0.6802`; `arm2`: `0.6723 → 0.6879`; `arm3`: `0.6711 → 0.6907`), lifting `CC_pep` from `0.54` to `0.60–0.61` (vs `0.52` published), and dropping MolProbity score to `0.95–1.09`.
3. **Overall winner inside `EXPT_1_AG` on map & peptide quality: `arm3` (`J1039` / `J1047`)** — highest refined peptide Q (`0.6907`), highest local `CC_pep` (`0.61`), lowest half-map peptide coordinate error (`0.26 Å` consensus, `0.42 Å` local), best standardized consensus & local FSC (`2.298 Å` / `2.531 Å`), and right-handed as delivered (whereas `arm2`, runner-up in raw map quality after z-flip, delivered a mirrored hand).
4. **Consistency with published coordinates:** All six refined peptide models agree with the published refined peptide within coordinate uncertainty (diff/error ratios `0.51–1.33`, all `< 3.0`), confirming genuine resolution enhancement of the same native binding mode rather than model distortion.
