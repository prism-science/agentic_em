# Route — MRGPRX2 / cortistatin-14 (X2_C14, workspace x2_arm3_rep3)

## Outcome
- **Main map: J743** (NU refinement of 1.73 M polished, cleaned particles), 2.71–2.75 Å global; peptide pocket FSC 0.143 at 2.89 Å (pocket mask), local resolution 3.1–3.5 Å in the deep pocket, degrading to 4–6 Å for the outermost (extracellular) part of the peptide/ECLs. One dominant binding mode.
- **Two tentative sub-states** (J773 / J774, ~0.85–0.88 M particles each) that differ only in the pocket: state A has stronger density for the outer peptide/ECL region (6–18 Å above the pocket centre) and weaker density at 0–6 Å; state B the reverse. No resolution gain for either. Interpreted as a shift/ordering change of the peptide's outer part, not a distinct second pose.

## Steps (job IDs in W16)
1. **Curation** J675: 12,126 / 12,298 micrographs (CTF fit ≤5 Å, ice, defocus, astigmatism, motion).
2. **Picking** J677/J678 blob picker (90–150 Å) on two halves → J679 inspect (NCC ≥0.35, power 450–1500) → 6.24 M → J680 extract box 256→64: 5.51 M.
3. **Clean-up**: J681 2D (150 cls) used for diagnosis; J682/J718 ab initio gave a complex class and decoys (partial complex, empty micelle, junk). Three rounds of heterogeneous refinement with decoys (J704→J719→J720) → 1.91 M; **chosen over 2D selection** (J717, 1.43 M) because it keeps rare views and is less subjective. J721 re-extract 192 px @1.2133 Å.
4. **Consensus** J722 NU refine: 2.97 Å.
5. **Attempts to improve the pocket that were dropped** (all compared in pocket/receptor masks):
   - Receptor-only local refinement J726 (poses near-random) and with priors J730 (worse FSC) → receptor (~35 kDa TM in micelle) too small to align alone.
   - NU refine with static no-micelle mask J729 → worse.
   - Focused 3D classification J727 (6 cls) and 3DVA J728 (3 modes) → no discrete states, flat/unimodal.
   - Pose-stability filter J739/J740 → depleted top views, slightly worse → dropped.
6. **Further clean-up** J731 heterogeneous refinement at 1.82 Å/px with decoys → 1.73 M (J741, 2.91 Å).
7. **Reference-based motion correction** per session (J738, J732; split needed because sessions differ in dose) → J742 (1.73 M) → **J743** NU refine with per-particle defocus and global CTF (tilt, trefoil, Cs, tetrafoil, aniso-mag per exposure group): 2.71 Å, pocket FSC@3.5 Å 0.62 (vs 0.56). Control J748 without Cs/tetrafoil: 2.89 Å global but identical pocket (CC 0.992) → J743 kept; fitted Cs (~3.2 mm) treated as an effective parameter.
8. **States**: focused classification round 2 J745 (4 classes, 4.5 Å, pocket mask, J741 poses) gave classes with real differences (inter-class CC 0.58–0.68 vs 0.98 for random splits) graded in outer density. Tested with fixed-pose reconstructions of class subsets vs **size-matched random subsets** (J763–J768): outer-density ratio (6–12/0–6 Å) 0.74 (class 0) vs 0.59 (random) vs 0.51 (class 3), ~20–40× random-subset noise, but identical pocket FSC. Classes merged into 0+1 and 2+3 and refined (J773, J774). Independent half maps cross-check (LP 4 Å, pocket): within-state A–B CC 0.98, cross-state 0.81 → difference reproducible.
   **Caveat:** differences are confined to the classification mask and alternate in sign; selection bias from mask-focused classification (fitting noise) cannot be completely excluded, and the earlier independent classification J727 agreed only weakly (Cramér's V 0.19). Hence "tentative".
9. **Post-processing**: local resolution J769; CryoSPARC global sharpening (B ≈ −145..−149) is too strong for the pocket → milder B = −80 maps supplied as the recommended viewing maps; DeepEMhancer and LocScale maps supplied as visualisation aids only.
10. **Model**: see the model section below.

## What limits the ligand map
The pocket is limited by flexibility/partial ordering of the outer peptide and ECLs, not by particle number, alignment or CTF: pocket FSC at 6 Å was unchanged across clean-up, polishing and CTF refinement, while the core improved. Local refinement of the small receptor failed to improve alignment.

## Model (optional; low confidence)
An isolated, receptor-disconnected density (~17×13×13 Å) in the pocket was traced as a 13-residue closed loop and CST14 (res 1–13, Cys2–Cys13
disulfide) was threaded and real-space refined (see `model/README_model.md`). Peptide model–map agreement only ~6.5 Å (FSC 0.5, half-map
test, no overfitting). **Only the placement of the cyclic peptide is supported**: its disulfide-closed base sits deep (−3..+3 Å along the
normal), the upper half of the ring (+6..+10 Å) is weak. Register, chain direction and side-chain contacts are not determined by this map.

## What was kept / dropped
Kept: decoy-based heterogeneous refinement clean-up, per-session RBMC, full global CTF refinement (J743), consensus J743 as the ligand map,
B −80 sharpening for viewing, and the J773/J774 split as tentative sub-states. Dropped: 2D-selection route, receptor local refinement,
static-mask NU, pose-stability filter, 3DVA (no states), DeepEMhancer/LocScale for anything but visualisation.

## How peptide binding looks in these maps
The cyclic cortistatin-14 sits in the centre of the receptor's extracellular vestibule. Its disulfide-bridged base inserts deepest, about
3–6 Å below the top of the TM helices, near the acidic pocket residues (map_to_model labels D184 and E164/E165, numbering uncertain). The
rest of the ring rises toward the extracellular side, where it becomes progressively mobile. State A and state B differ in how ordered this
upper part is compared with the base. With the resolution available at the site (3.1–3.5 Å deep, 4–6 Å outer), individual side-chain
contacts cannot be assigned reliably.
