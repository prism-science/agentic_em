# Route taken (short account)

1. **Micrographs.** I started from the W1 preprocessing job (J5/J6, 12,298 CTF-estimated micrographs from two sessions). Curation J628 (CTF fit ≤4.5 Å, relative ice thickness ≤1.1) kept 12,271.
2. **Picking.**
   - Blob picks on 1,000 micrographs (J630–J632) went through 2D classification (J633/J634) and ab initio with 3 classes (J635). The ab initio gave one class of the complex and two decoy classes.
   - Template picking (J636–J638) produced 4.54 M particles at 128 px.
   - I kept the picking permissive and did the clean-up with heterogeneous refinement: two good classes plus two decoys, two rounds (J639, J641), with duplicate removal (J640). This left 2.83 M particles.
   - I chose heterogeneous refinement over repeated 2D classification so that rare good views would not be lost.
3. **Consensus refinement.** I re-extracted at 192 px / 1.2133 Å (J642). NU refinement with per-particle defocus and per-group CTF (J643) reached 2.92 Å.
4. **Searching for ligand states and improving the pocket (all dropped).**
   - Particle subtraction plus local refinement of the receptor (J649/J650/J653) made the pocket *worse*: corrected FSC in the peptide mask 3.3–3.6 Å against 2.85 Å for the consensus. I dropped it.
   - 3D classification without alignment on receptor or pocket masks (J651, J652, J656; K = 4–8) gave even, noise-like splits with the peptide present in every class.
   - 3DVA on the pocket (J658) showed unimodal coordinates and no discrete motion.
   - Conclusion: **one occupied binding state**, so one final map.
   - The first pocket mask (J646) was misplaced. I found the peptide properly through a de novo Phenix trace of the receptor and rebuilt the masks (v2).
5. **Polishing.** Reference-based motion correction was run per session, because the sessions have different total doses (J665, J667). Then NU refinement with per-particle scale and defocus and higher-order per-group CTF (tilt, trefoil, Cs, tetrafoil, anisotropic magnification) gave **J670: 2.69 Å global; peptide-mask corrected FSC 2.70 Å** (from 2.85 Å). **This is the final map.**
6. **Post-processing.**
   - I compared global B −50, −80 and −152, LocScale and DeepEMhancer at the pocket. A moderate B (−50) keeps the peptide density continuous, so I report it as the primary sharpened map.
   - The others are provided too.
   - LocScale feature-enhance mode produced background artefacts, so I dropped it.
7. **Model (optional).**
   - The peptide model is a flat CST-14 β-hairpin built by rigid-body search, sequence threading and Phenix real-space refinement, validated by a half-map cross-check and MolProbity.
   - The pose is supported. The exact registration is probable; the R3–D184 salt bridge is one consequence of it.
   - The ECL loops are not built.

**Not done / limitations**
- I did not build ECL2 and ECL3, because there is no Coot GUI here.
- The slight rise of the RBMC dose weights at frames 55–59 was not investigated.
- No separate apo or partial-occupancy class was found. If such states exist, they are below what this classification can detect.
