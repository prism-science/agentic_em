# Route account — EMPIAR-10853 (arm3_rep1)

Full details, job by job, are in `../notebook.md`. All jobs are in P4 / arm3_rep1.

## Outcome in one paragraph
The final map is a single consensus Non-Uniform refinement, **J265**. It has 2.26 M particles, a global GSFSC of 2.32 Å (limited by Nyquist at 1.1375 Å/px), a corrected FSC of 2.42 Å inside a receptor + peptide mask, and about 3.0 Å inside the peptide pocket. For the peptide it is best sharpened at B = −50 Å². The pocket holds a continuous, branched, non-helical density about 15–20 Å across, filling the extracellular vestibule from about 2 to 19 Å below the receptor surface. Its strongest feature is a compact lobe on the pocket axis about 16 Å down, which could be the peptide's Trp side chain. The solvent-exposed upper part is weak.

I could **not** separate discrete binding states. Seven focused classifications were run, five at the pocket and two at the whole receptor, and every candidate subset was reconstructed at full resolution against a random subset of the same size. None was better than random. My interpretation is that the peptide site is heterogeneous in a continuous way and/or partly occupied, at a level this approach cannot resolve. It may still include mixtures such as cyclic and reduced peptide, but the data here do not split them. No peptide model was built (see below).

## Route and decisions
1. **Micrograph curation.**
   - J20 kept 11,919 of 12,299 micrographs. The criteria were CTF fit ≤ 3.5 Å and relative ice thickness ≤ 1.042, and 101 micrographs with gain-line artefacts were removed by index.
   - Micrograph Denoiser (J22) and Micrograph Junk Detector (J28) were then run. Picks near junk were removed in Python against the junk masks.
2. **Templates.**
   - Blob picking on a random 200-micrograph subset gave 205 k picks after NCC/power filtering (done in Python, because Inspect Picks is interactive).
   - Extraction at 256 → 64 px, then 2D classification (J36), gave 19 templates.
   - Ab initio reconstruction made one good volume and five decoy volumes.
3. **Picking and cleaning.**
   - Template picking (J46) gave 16.0 M picks. Score and junk filtering left 13.2 M, and extraction at 64 px gave 11.8 M.
   - Four rounds of heterogeneous refinement with decoys (J67 → J113) kept 47%, 72%, 91% and 93% in turn, giving 3.39 M particles. Junk was removed in 3D rather than by 2D class selection, so that rare views were kept.
   - Duplicates were removed and the particles were re-extracted at 320 → 256 px (1.1375 Å/px), giving 3.31 M.
4. **Consensus refinement and curation.**
   - NU refinement J148 (per-particle scale on, dynamic mask start 1 Å) reached 2.88 Å, cFAR 0.70.
   - Rebalance Orientations (J153, 90th percentile) left 2.82 M particles.
   - A per-particle-scale cut normalised per view (J162, External job) left 2.26 M. A plain cut at 0.9 (J155) was rejected because it removed 12–44% of particles in some views.
   - Global resolution was unchanged after curation (J166, 2.89 Å), as expected.
5. **CTF refinement.**
   - Two Global CTF variants were compared by homogeneous reconstruction alone: (a) tilt, trefoil and aniso-mag gave 2.83 Å; (b) the same plus tetrafoil and Cs gave 2.65 Å, against a 2.88 Å baseline. Variant (b), J175, was kept.
   - NU refinement J188, with per-group tilt, trefoil, tetrafoil and Cs, reached 2.52 Å. The pocket FSC did not change.
   - The fitted Cs came out at about 3.16 mm against the nominal 2.7 mm, which suggests a slight error in the pixel-size calibration.
6. **Reference Based Motion Correction.**
   - Run separately for the two dose groups. The default empirical dose weights put spurious high-frequency weight into frames 57–59.
   - The dose weights were re-estimated with the spatial prior at 1/5 of its value (J214/J215). Particles were then corrected with those weights combined with the original motion priors (J217/J219).
   - NU refinement **J265** reached 2.32 Å. The pocket FSC also improved: FSC at 3.5 Å in the pocket mask went from 0.45 to 0.54. **This is the final map.**
7. **Local refinement of the receptor TMD + peptide (about 40 kDa) — dropped.**
   - Settings like the case study's, with re-centring and a 10°/5 Å search (J170 on the earlier stack, J286 on the RBMC stack), over-fitted both times. Particles drifted to the edge of the search range, GSFSC crept upward to a false plateau, and streaks appeared.
   - Conservative settings (J195 and J288: tight priors, 6–8° search, alignment capped at 3.0–3.3 Å) ran cleanly. Even so, pocket FSC between 4 and 6 Å was lower than the consensus, with a bump at the alignment limit. J288 improved only the TMD core.
   - In this run, the consensus map was better at the peptide than any local refinement.
8. **Heterogeneity.**
   - **Pocket-focused 3D classification without alignment:**
     - J213 (K=10, 3.5 Å), J228 (K=6, 6 Å) and J229 (K=4, 4.5 Å) on J188 poses.
     - J294 and J296 (K=8, 4 Å, two seeds) on J265 poses.
     - All gave equal-sized classes with ESS around 2. The class-difference correlation was exactly −1/(K−1), the value expected for noise, and the runs did not reproduce each other.
   - **Full-resolution reconstructions of pooled particles** (J253–J262 and J338–J340) were compared with random subsets of the same size. Pools selected for "more" or "less" upper-pocket density only moved density up or down in mirror image, and never gave better pocket half-map FSC than random. They were therefore not kept.
   - **Receptor-level classification** (J278 K=4, J279 K=8) found a reproducible but *continuous* twist and tilt of the TMD of ±2–4° relative to the G protein, with no discrete states. This helps explain why the pocket is weaker than the core.
9. **Validation and sharpening.**
   - Corrected FSC was computed with masks covering the receptor + peptide and the pocket. Phase randomisation was set beyond 6 Å: CryoSPARC's standard cutoff of about 3.47 Å creates artificial dips with these small masks.
   - Sharpening scan: B = −40, −50, −60, −80 and −99 (auto). The pocket stays connected up to −50 and breaks apart from −60.
10. **Model (optional).**
    - No reference model or sequence was available offline. `phenix.trace_and_build` without a sequence built about 5 TM helices of the receptor but no extracellular loops.
    - The model-subtracted residual in the vestibule (about 1,900–2,100 Å³ at a moderate threshold, strongly threshold-dependent) is one branched mass. It inevitably includes unbuilt ECL2 and loop density, so no peptide register or pose could be assigned responsibly.
    - The auto-built receptor and the difference map are provided as exploratory files only.

## What I would try next
- With the MRGPRX2 sequence or a reference model:
  - build the receptor including ECL2;
  - subtract it to isolate the peptide density;
  - make a peptide-shaped mask, then redo focused classification with a better-defined mask and a model-based difference map, as in the case study.
- cryoDRGN or 3D Flex on the subtracted receptor/pocket region, to describe the continuous heterogeneity.
- Re-extract at a smaller pixel size. This would help the global number only.
