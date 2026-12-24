# Section 2 add-on — model refinement into each map (rep1, n = 1)

Phenix 2.3 (installed 2026-12-02). Protocol = `out/section6_criteria.md` amendment 2 (+ notes 2a, 2b), applied identically
to every map. Scripts: `scripts/rsr_prep.py` → `rsr_run.sh` → `rsr_post.sh` → `rsr_analyse.py`; numbers in `out/rsr.json`.

- **Maps.** Each map's delivered half maps (arm1 z-flipped to the correct hand). Full = mean of the halves. One global
  half-map sharpening (phenix.map_sharpening defaults) applied identically to the full and both half maps; resolution =
  mtriage masked half-map FSC 0.143.
- **Model.** Deposited 7S8L rigid-fitted (all chains for consensus maps and the J403/J404 classes; receptor + peptide for
  local maps and pools), then phenix.real_space_refine (defaults + secondary-structure restraints, 5 macro cycles, seed
  10853). Comparisons between maps and arms use the **full-map** models. Half maps are used only for the coordinate
  error (half-map 1 model vs half-map 2 model) and the overfitting check.
- **Comparison.** Peptide (chain A, K3–K8) heavy-atom RMSD after superposing on receptor TM-helix Cα atoms.

## Per map
| map | d (Å) | CC_mask | peptide CC | peptide error (Å) | MolProbity | clashscore | rotamer outl. (%) | FSC work / free |
|---|---|---|---|---|---|---|---|---|
| published (EMD-24896) | 2.41 | 0.84 | 0.51 | 0.40 | 1.36 | 2.5 | 1.6 | 0.71 / 0.70 |
| arm1 J189 consensus | 2.27 | 0.80 | 0.55 | 0.46 | 1.22 | 2.1 | 1.3 | 0.66 / 0.66 |
| arm2 J264 consensus | 2.38 | 0.79 | 0.50 | 0.33 | 1.17 | 2.6 | 0.6 | 0.68 / 0.67 |
| arm3 J265 consensus | 2.29 | 0.82 | 0.57 | 0.66 | 1.18 | 2.0 | 1.3 | 0.68 / 0.68 |
| arm1 J203 local | 2.47 | 0.77 | 0.61 | 0.87 | 1.08 | 2.1 | 1.0 | 0.60 / 0.59 |
| arm2 J285 local | 2.67 | 0.72 | 0.61 | 0.43 | 1.24 | 1.9 | 1.6 | 0.59 / 0.59 |
| arm3 J288 local | 2.40 | 0.74 | 0.61 | 0.25 | 1.17 | 2.9 | 0.5 | 0.49 / 0.48 |
| arm1 pool A ring | 2.60 | 0.76 | 0.60 | 0.41 | 1.08 | 2.1 | 1.0 | 0.61 / 0.60 |
| arm1 pool B compact | 2.58 | 0.76 | 0.57 | 0.45 | 1.38 | 2.9 | 1.6 | 0.61 / 0.60 |
| arm1 pool C diffuse | 2.59 | 0.77 | 0.60 | 0.63 | 1.10 | 1.6 | 0.5 | 0.60 / 0.59 |
| arm3 J403 class 1 | 2.66 | 0.82 | 0.48 | 0.19 | 1.08 | 2.2 | 0.4 | 0.67 / 0.66 |
| arm3 J404 class 2 | 2.71 | 0.82 | 0.49 | 0.55 | 1.15 | 2.5 | 0.7 | 0.69 / 0.69 |

d = this pipeline's mtriage value (Phenix's own mask; differs slightly from Section A's corrected FSC). Ramachandran
outliers 0 % everywhere. FSC work / free = mean model–map FSC up to 1/d of the shaken (0.5 Å), half-map-1-refined
model against half map 1 (work) and half map 2 (free); work − free ≤ 0.01 for every map, so **no overfitting**.

## Arms vs the published map (peptide models)
| map | difference from published model (Å) | larger coordinate error (Å) | ratio |
|---|---|---|---|
| arm1 J189 | 0.41 | 0.46 | 0.9 |
| arm2 J264 | 0.34 | 0.40 | 0.9 |
| arm3 J265 | 0.74 | 0.66 | 1.1 |
| arm1 J203 (local) | 0.75 | 0.87 | 0.9 |
| arm2 J285 (local) | 0.59 | 0.43 | 1.4 |
| arm3 J288 (local) | 0.65 | 0.40 | 1.6 |

Every arm's map gives the published peptide pose within about 1–1.6× the coordinate error (≥ 3× would be a real
difference). The largest per-residue differences are at N4 (1.2–1.8 Å), the residue with the largest error in every map.

## Claims (details in section6.md)
- Claim A test 7: pool models differ by 0.26–0.44 Å against errors of 0.41–0.63 Å (ratio 0.58–0.70); **fail**. Verdict
  unchanged (artifact).
- Claim B, supporting: J403 vs J404 peptide models 0.53 Å apart, error 0.55 Å (ratio 0.96).

## Reading
- All three arms' maps support the same model quality as the published map: geometry, clashes and overfitting are
  indistinguishable. The published map gives the best overall CC_mask (0.84); arm3's consensus is closest (0.82).
- The peptide pose is the same in every map within error. Local refinement raises the peptide CC from 0.50–0.57 to 0.61 in
  all three arms.
- n = 1 replicate: no between-arm ranking is claimed from differences this small.
