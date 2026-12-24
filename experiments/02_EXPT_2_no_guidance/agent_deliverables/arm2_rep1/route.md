# Route — MRGPRX2 / cortistatin-14 / mini-Gαq/iN / Gβγ / scFv16 (X2_C14, workspace x2_arm2_rep1 = W13)

## Final maps (see README.md for files)
- **Map A — primary, for the peptide site: J545**. Local NU refinement of the receptor (TM bundle + extracellular vestibule; refinement/FSC mask J514, which fully covers the peptide pocket) on 866,832 particles after subtracting G protein, scFv16 and outer micelle (J518). GSFSC 3.03 Å uncorrected in mask J514; **3.1 Å** after the standard correction (3.11 Å from our own half-map FSC, 3.16 Å noise-substituted, J566). Local resolution (J559, FSC 0.5): TM core 3.2 Å, pocket 3.4 Å, EC surface 3.7–4.8 Å.
  - CryoSPARC auto-sharpening B = −122 Å² is provided. For interpretation, use **J568**: J545 locally filtered by J559 with B = −60 Å². DeepEMhancer and EMReady maps are labelled visual-only. LocScale failed, so it is not delivered.
- **Map B — consensus of the whole complex: J511**. NU refinement, 866,832 particles, GSFSC 2.90 Å (auto-tightened mask; 3.13 Å inside the receptor mask). B = −131 Å². Its auto FSC mask does not reach the receptor's extracellular tip, so use Map A for the peptide.

## Route
1. **Curation (J425).** 12,263 of 12,298 micrographs kept. The data were clean; only outliers were cut: CTF fit > 5 Å, relative ice > 1.1, motion > 80 px.
2. **Picking.**
   - Blob picking on 1,000 micrographs, then 2D, gave 13 templates (J428–J435).
   - Template picking on all micrographs (J436/J444): 2.67M particles extracted, binned to 2.73 Å/px (J445).
   - Two rounds of 2D (J449, J453) left 985k; re-extracted at full size, box 288 (J457), 980k.
3. **3D cleanup.**
   - Ab initio on the clean and on all picks (J462, J463) gave one complex class plus decoys (partial complexes, micelle-only, ice/aggregate).
   - Heterogeneous refinement of the clean set (J465, J470). The two "good" classes turned out to be mirror images, so they were pooled.
   - **Rescue:** heterogeneous refinement of all 2.67M picks (J466) recovered about 290k good particles that 2D had rejected. Kept: they sorted into the good class at 53% in J480, and the maps stayed sharp.
4. **Consensus.**
   - NU refinement J478: 3.04 Å.
   - Global CTF per session (beam tilt in group 1), local CTF, NU (J486): 2.90 Å.
   - Merged with the rescued particles, CTF re-refined (J509/J510), NU (**J511**): 2.90 Å with better local resolution at the receptor. Orientation distribution was acceptable (cFAR 0.6, SCF* 0.73).
5. **Focused work at the receptor.**
   - Masks were built from a membrane-normal frame: receptor mask J514, pocket mask J547, vestibule mask J551, subtraction mask J517.
   - **Dropped:** local refinement with default search ranges (J519, J524) drifted. Poses scrambled by about 20°, artefacts appeared at the mask edge, and the pocket got worse; both runs were killed.
   - **Kept:** tight searches (5°, 3 Å, Gaussian prior 2°/1.5 Å, initial low-pass 7 Å) were stable. J545 (subtracted) ≈ J546 (not subtracted); J545 was kept as the slightly better one. It gives a modest but consistent gain over J511 at the pocket and EC surface.
6. **Binding states.** I looked for more than one binding state and found none that are discrete.
   - Focused 3D classification without alignment on the pocket and vestibule (J548 K=6, J549 K=10, J552 K=4) gave near-uniform classes. The class assignments were not reproducible between runs (mutual information about 4% of the entropy).
   - Local refinement of the J552 classes (J554–J557) was worse at the pocket than the full set (3.8–4.0 Å against 3.45 Å, pocket-sphere FSC 0.5).
   - 3DVA (J561/J564) gave three unimodal components. All of them describe continuous motion of the extracellular loops ("lid") over the vestibule.
   - Extreme-component subsets reconstructed no better than a random control (J578–J584). No peptide-sized density appears in one subset and disappears in another.
   - Conclusion: one peptide-bound state, with flexible extracellular loops. No class or subset map is delivered as a separate state.
7. **Post-processing.** Global sharpening at B −60 and −90 (J566, J567), local filtering (J568, J569), and DeepEMhancer, EMReady and LocScale outside CryoSPARC.
   - Auto-sharpening and DeepEMhancer tightTarget wipe out the vestibule density.
   - EMReady agrees less with the independent half map at the EC surface.
   - J568 is recommended for interpretation.

## What the map shows at the peptide site
- The TM bundle is well resolved (about 3.2 Å).
- The extracellular vestibule holds continuous density at moderate thresholds (figures/mapA_J568_*), with local resolution falling from about 3.4 Å deep in the pocket to about 4.8 Å at the surface. The cortistatin-14 site is shallow, so the peptide density sits largely at this weaker, flexible EC surface. It merges with ECL density, which varies continuously between particles.
- The map is good enough to place the peptide envelope in the vestibule. It is not good enough to assign the peptide's side chains or register without a model.

## Not done
- No atomic model. The model was optional. At 4–5 Å the peptide cannot be told apart from ECL2 without first building the receptor, and there is no AlphaFold or network to start from. The map was the priority, and further classification gave no gain.
- Logical next steps: dock a receptor/peptide model (for example from a homologous structure), then use a model-based peptide mask for focused classification or refinement. Reference-based motion correction was not tried.
