# Notebook — EMPIAR-10853 (MRGPRX2–Gq–cortistatin-14), arm3_rep1

Project P4, workspace arm3_rep1 = W6. Work dir /mnt/diffuse-shared/agentic_EM/EXPT_1/runs/arm3_rep1

## 2026-11-23 Start
- Inputs (W1 preprocessing): J5 = Patch CTF of session 20210311 (4161 mics, 50.74 e/Å²), J6 = Patch CTF of session 20210312 (8137 mics, 47.87 e/Å²). 0.91 Å/px, 200 kV, Cs 2.7, gain flipped Y. Total 12,298 mics.
- Plan (broadly case-study route, adapted to data): curate exposures → denoise + junk detect → blob pick subset → 2D → templates → template pick all → extract 64px crop → ab initio good/decoys → iterative hetero refine → dedup, re-extract 320→256 → NU refine → rebalance + per-particle-scale filter → global CTF → RBMC per session → local refine receptor → focused 3D class of ligand site → regroup → final maps, FSC masks, sharpen.

## Step 1 — Exposure curation (J20)
- curate_exposures_v2 J20 on J5+J6. Thresholds: CTF fit ≤3.5 Å, rel ice thickness ≤1.042, plus 101 mics with vertical-line gain artefacts rejected by index (column/row profile noise ratio >2, mostly J6 idx 2180–2252, 2365–2378). Avg intensity not used (definition uncertain; line score used instead).
- Result: 11,919/12,298 kept (J5 4046/4161, exp group 0; J6 7873/8137, exp group 1). Plots in curation/ (hists.png, scatter.png, thumbs_*.png).
- Defocus/astig/motion: no separable outlier population → not used.
- Use J20.exposures_accepted downstream.

## Step 2 — Micrograph Denoiser (J22)
- J22 on J20.exposures_accepted, defaults (train 100 mics, 200 epochs), ~32 min, 1 GPU (no multi-GPU option). Output J22.exposures (micrograph_blob_denoised slot, 2.96 Å/px), exp groups preserved.
- Denoised mics: particles clearly visible at all defocus; very densely packed (touching); ice contaminants as black blobs. → picking separation ~0.5–0.6 × diameter. denoise/raw_vs_denoised*.png

## Step 3 — Blob picks on 200-mic subset (J29, J30, J32)
- J29 External: random 200 mics (seed 10853; 63 grp0, 137 grp1). J30 blob picker 100–130 Å circular, min sep 0.8 d, denoised → 249,064 picks.
- J32 External (Python inspect): NCC>0.3, raw pick_stats power 28–90 → 204,973 picks (~1025/mic, no defocus bias). (Inspect-picks native power scale appears offset vs raw; library's −5..83 not comparable.) Overlays in blobpick/png/.
- Decision: use J32.particles_accepted + J30.micrographs; extract 256→64 and 2D now; junk junk-rejection only needed for full template-pick set (2D will remove junk here and rejected particles feed decoys).

## Step 4 — Extraction + 2D of blob picks (J33, J36, J41, J42)
- J33 extract 256→64 px (3.64 Å/px), f16: 182,709 particles (11% lost at edges).
- J36 2D (100 cls, 12 Å, uncertainty 1, mask 160/180 Å, zp 1). Many classes show particle + dark gap + neighbour (crowding), plus small fuzzy/noise classes, aggregates, and dissociated G-protein+scFv (66,74,93).
- J41 select: 29 good classes, 75,757 good / 106,952 rejected (inclusive incl. putative top views 12,14,39,45,49,51,79). J42: 19 template classes (3,12,14,26,28,32,38,39,47,49,50,53,58,61,83,86,87,92,94).
- J28 junk detector (min_dist 100 Å default) still running CPU-bound for >25 min after examples.

## Step 5 — Ab initio volumes (J43, J44)
- J43 1-class ab initio on 75,757 good → clear micelle + protruding G protein/scFv lobe. Good volume J43.volume_class_0.
- J44 5-class ab initio on 40k rejected: cls0 thin/elongated, cls1 three small lobes (dissociated G+scFv?), cls2 compact boxy blob (no lobe; looks like micelle/aggregate — I checked slices, keep as decoy), cls3 diffuse ring, cls4 faint fragment. All 5 used as decoys; watch cls2 population in hetero.

## Step 6 — Template picking (J45 test, J46 all, J48 filtered)
- J46 template picker on denoised J22, 19 templates (J42), d=160 Å, min sep 0.5 (80 Å), lowpass 20 Å → 16.03M picks (~1345/mic).
- NCC and power both scale with defocus (r≈0.9/0.8) → filter: NCC ≥0.20, power/micrograph-median in 0.7–1.5 → J48.particles_filtered 13.24M (~1111/mic). templatepick/*.png.
- J47 abandoned external (stuck building), ignore.

## Step 7 — Junk detection (J28)
- J28 junk_detector_v1 on J22, detection only, defaults; 2.2 h, 1 GPU. Junk on 99.5% of mics, 3.95% of area overall (extrinsic ice 3.68%, carbon/gold 0.25% on 5.9% of mics). junk/J28_junk_overlay.png.
- Decision: reject template picks near junk with Python against J28 masks (≈30 Å; ~60 Å for carbon) rather than rerun the 2-h job per pick set. Keep all micrographs.
- J54 External: picks >10 Å from (20 Å-dilated) ice mask, >40 Å from carbon mask → 13,217,337 kept, 20,475 rejected (power filter had already removed most junk picks). junk/junk_reject_overlay.png

## Step 8 — Extraction of template picks (J56)
- J56 extract 256→64 (3.64 Å/px) f16, 2 GPUs, 65 min: 11,791,394 particles (10.8% lost at edges). 90 GB.

## Step 9 — Heterogeneous refinement rounds (box 64)
- R1 J67: J56 (11.79M) vs J43 good + J44 ×5 decoys, 7.5 h on 1 GPU. Good cls0 5,549,627 (47.1%); others 9–13% each, all junk-like. hetero/R1_J67_classes.png
- R2 J84 on J67.particles_class_0 with J67 volumes — running.
- R2 J84: good cls0 3,996,904 (72.0%); decoys junk. R3 J98 on J84.particles_class_0 — running.
- R3 J98: good 3,636,470 (91.0%). R4 J113 on J98.particles_class_0 — running.
- R4 J113: good 3,385,346 (93.1%); decoys 1–2.4% each. Decision: stop at R4 (returns falling, remaining loss may be good particles misassigned; downstream per-particle-scale/rebalance cleaning will handle residual junk). Use J113.particles_class_0. hetero/R*_classes.png

## Step 10 — Dedup (J131)
- J131 remove duplicates 50 Å with alignments3D shifts: only 34 removed (shifts ≤24 Å, picks ≥80 Å apart) → 3,385,312 in J131.particles_kept.

## Step 11 — Re-extraction (J132)
- J132 extract 320→256 (1.1375 Å/px), recentred on alignments3D (verified), f16: 3,308,637 (2.3% lost at edges).

## Step 12 — Consensus NU refinement (J148, J149)
- J148: NU, per-particle scale ON, dyn mask start 1 Å → 2.88 Å GSFSC, cFAR 0.70, B -152; 3,296,193 kept (12,444 nonpositive scale rejected).
- J149: same but default dynamic mask → 2.90 Å; 73k rejected. Maps indistinguishable. → Use J148 as consensus.
- Maps: G protein/scFv16 strongest; TMD weaker and fragments on sharpening (as case study). nu1/montage3_J148.png
- Per-particle scale: single broad peak around 1.0 (1% 0.68, 25% 0.90), slight low tail; 9.4% < 0.8.
- Next: rebalance orientations (alpha criterion) + orientation diagnostics; then per-particle-scale filter; global CTF; RBMC.
- J150 Orientation Diagnostics on J148 (mask J148.mask_fsc_auto): cFAR 0.697, tFAR 0.78, SCF* 0.798, cFSC 3.05–2.70 Å. Views well spread for a GPCR; rebalancing is for particle curation rather than anisotropy.

## Step 13 — Rebalance orientations (J151–J153)
- rebalance_3D, 192 bins, intra-bin criterion alignments3D/alpha. J151 (70th pct) too aggressive (35%) – superseded. J152 93rd pct: 3,084,903 kept. J153 90th pct: 2,822,952 kept, 473,241 excluded (14.4%; only ~20 over-populated side-view bins trimmed). Excluded median alpha 0.915 vs kept 1.025.
- Decision: use J153.particles_rebalanced. Next per-particle-scale subset.

## Step 14 — Per-particle scale subset (J154, J155, + view-normalised)
- Alpha on J153: median 1.025, low-side shoulder 0.75–0.9, no separate peak (2–3-component GMM ambiguous: boundary 0.84–0.95). J154 (GMM 2 comp, keeps 1.91M) not used.
- J155 manual alpha>0.9: 2,184,629 kept (77.4%). BUT mean alpha depends on view → removal 12–44% per view bin, undoing rebalancing.
- Decision: make view-normalised subset (alpha / bin median, remove ~20% uniformly across views) via External job; compare. J155 kept as fallback.
- J162 External (view-normalised scale): 180 equal-area view bins, alpha/bin-median > 0.8735 (20th pct) → 2,258,361 kept (80%); per-bin removal 16–25% (vs 13–41% for J155); view distribution preserved (TV 0.011). Bin median alpha varies 0.94–1.07 mainly with elevation. → USE J162.kept. (J160 BAD, J161 failed.)

## Step 15 — Map-derived masks (no PDB offline) — masks/
- From J148 maps (ChimeraX/Python): membrane normal from micelle short axis; receptor separated from micelle by 2.5–4 Å band power (helices ~0.05 vs micelle ~0.005), cylinder r 34 Å around bundle, cut 30 Å below micelle midplane.
- mask_receptor_ligand_binary (90,400 Å³) + soft_d3e6; mask_ligand_site_binary (ellipsoid 18×14 Å at the extracellular pocket entrance, 19,000 Å³) + soft_d2e6; FSC mask mask_receptor_ligand_fsc_soft_d4e8.
- Ligand-site density: fuzzy central density at top of bundle + weak lump just above micelle surface; merges with detergent cap in unsharpened map. J148 fsc_auto only covers ~50% of ligand mask.
- Caveat: ligand mask is a geometric guess; ~30% of it solvent/detergent cap.

## Step 16 — NU on curated stack (J166)
- J166: J162.kept (2.26M), same settings as J148 → 2.89 Å, cFAR 0.70, cFSC 2.67–3.02, B -141; maps indistinguishable from J148 (as in case study: curation doesn't change consensus). Use J166 downstream.
- J168/J169 imported masks (receptor+ligand soft d3e6; FSC soft d4e8). J170 local refine test on J162/J148 running.

## Step 17 — Global CTF refinement (J174, J175)
- On J166 (mask J166.mask_fsc_auto), fit 10–3.0 Å. J174 (a) tilt+trefoil+aniso; J175 (b) +tetrafoil+Cs.
- Group 1 beam tilt ~0.2 mrad, clear pattern; group 0 weaker (0.05 mrad). Trefoil ~400 Å both. Aniso mag small (≤0.09%). (b): Cs 3.06 / 2.99 mm, tetrafoil unstable between iterations, ambiguous by eye.
- Testing by HRO (baseline vs a vs b) — running.
- HRO tests (mask J166 fsc_auto): baseline J182 2.88 Å; (a) J183 2.83 Å; (b) J184 2.65 Å (FSC@3.0 Å 0.42→0.63). Baseline FSC cliff ~3 Å suggests CTF phase error; Cs fit 3.0–3.06 mm vs nominal 2.7 probably absorbs a small pixel-size miscalibration (~1%) — fine for reconstruction; note for model building.
- Decision: use J175.particles; next NU with per-group CTF (tilt/trefoil/tetrafoil/Cs, not aniso).

## Step 18 — Local refinement test J170 (KILLED, over-fitting)
- J170: J162/J148, mask J168 (soft 6 px edge), priors σ 15°/7 Å, search 10°/5 Å, recentre each iter, lp 4.5. FSC creeps 2.82→2.46 Å over 8 iters with plateau ~0.2 at 2.9–2.4 Å while mid-res FSC drops; 25% of particles hit search edge in iter 0; cumulative drift to 30°; strong streak artefact at mask bottom edge (cut through receptor–G protein interface). Killed.
- Fixes for next try: no re-centring, tighter priors (~5°/3 Å), max align res ~3.5 Å, much softer mask edge (≥14 px) esp. at the G-protein cut, FSC mask J169 + noise substitution.

## Step 19 — NU refinement with Global CTF (J188)
- J188 NU: input J175.particles, initial volume J166.volume. Settings: per-particle scale on, dynamic mask start 1 Å, per-group CTF (tilt, trefoil, tetrafoil, Cs; no aniso mag).
- Result: GSFSC **2.52 Å**, up from 2.89 Å for J166. cFAR 0.61. Auto B-factor −111 Å². 2,257,529 particles.
- Masked FSC (uncorrected): receptor+ligand mask 2.85 → 2.62 Å; ligand-site mask 3.00 → 3.00 Å. The ligand site is not limited by optics, so improving it needs local or focused work.
- Final CTF fit: Cs ~3.16 mm in both groups, which points to a slight pixel-size miscalibration (note for model building). Beam tilt in group 1 is ~0.3 mrad.
- Nyquist at 1.1375 Å/px is 2.275 Å, so the global number is near the sampling limit; not important for the ligand.
- Decision: J188 is the new consensus. Next is RBMC split by exposure group.

### Local refinement test 2 (local-refinement expert) — J194, J195
- J194 import_volumes: local2/mask_receptor_ligand_soft_d3e15.mrc (binary rec+lig mask, dilate 3 px, 15 px cosine edge; 18% of weight in micelle vs 13% for d3e6).
- J195 new_local_refine: J162.kept (2.26M) + J148.volume + J194 mask; priors ON 5°/2.5 Å, search 8°/4 Å, no re-centring, align max 3.3 Å, init LP 4.5 Å, FSC noise-sub ON. (No separate FSC-mask input exists in this job type in v5.1.2.) 4 iters + final, 1.5 h, 1 GPU.
- GSFSC 3.07 -> 3.00 -> 2.98 -> 2.96 Å (auto-tight), smooth, no plateau; incremental pose changes in last iter <1° for ~90%; cumulative angle change vs consensus broad (median ~4°, tail to 10°).
- Own half-map FSCs (local2/fscreg.py, fsc2.py): J169 d4e8 mask 2.91 Å for both J148 and J195. TMD core: J148 2.85, J195 2.88. ECL+pocket and ligand site: J195 mid-res FSC (5-3.3 Å) BELOW J148, with a bump at ~3.2 Å near the 3.3 Å alignment cap that pushes 0.143 to 2.83-2.94 Å -> inflated by mild over-fitting; J148 is better at the ligand site in the band that matters.
- Maps: no streak at the mask bottom edge, no spikes/plates in full box; mild radial striation in micelle shell (tangential/radial gradient energy 0.35 vs 0.22 for J148); granular noise over the extracellular pocket in J195 unsharpened map, less coherent than J148.
- Verdict: J195 is clean of gross artefacts but gives no gain over consensus J148 at TMD or ligand; not a final map candidate.

## Step 21 — Decision after local test 2 (J195)
- J195 (soft d3e15 mask, priors 5°/2.5 Å, search 8°/4 Å, align ≤3.3 Å, no re-centring) ran cleanly with no gross artefacts. Its GSFSC of 2.96 Å is not better than the consensus where it matters.
- The pocket FSC is lower than J148's between 5 and 3.3 Å. A bump at the alignment limit inflates the ligand-site number to 2.83 Å.
- Median pose drift was about 4°: the ~40 kDa region carries too little signal to steer alignment.
- Decision: drop TMD-only local refinement as the main route. Classify the ligand site with focused 3D classification (no alignment) on consensus poses. Start it now on the J188 particles, in parallel with RBMC. Use the RBMC particles later if they help.

## Step 22 — Focused 3D classification of the ligand site (J212 mask; J213, J228, J229)
- **Mask:** the existing ligand mask is actually about 36×26 Å. The specialist widened it to an ellipsoid with r=19 Å across and 15 Å along the normal, shifted 3 Å towards the extracellular side: `class3d/mask_lig2_soft_d2e6.mrc`, imported as J212. I checked the overlay myself (`class3d/png/mask_check_side_lp45.png`). It covers the helix tops and the pocket entrance, and stays out of the micelle.
- **Runs:** all used J188 particles with no alignment, learning rate init 1, class similarity 0.
  - J213: K=10, 3.5 Å.
  - J228: K=6, 6 Å.
  - J229: K=4, 4.5 Å.
- **Result:** every run gave nearly equal populations, with mean ESS 2.5 / 2.2 / 1.9. The class difference maps are uncorrelated (about −1/(K−1)), and agreement between runs is weak (NMI 0.03–0.06). The classes do not separate discrete, reproducible ligand states.
- **Only recurring feature:** how far ordered density extends above the helix tops.
- **No class** shows a linear or ring-shaped peptide at 3.5 Å.
- **Pools:**
  - P1 J242 (1.12M) and P2 J244 (1.14M) split J213 by density above the pocket.
  - P3 J247 (317k; more density, agreed across runs).
  - P4 J248 (175k; less density).
- **Next:** reconstruct the pools and the J229 classes, plus a size-matched random baseline, at full resolution with half maps (new-job-expert). Compare FSC and density in the pocket mask. If no subset beats the baseline, the ligand site is continuously heterogeneous or partly occupied. Then consider RELION masked classification after subtraction, or cryoDRGN, or settle on the full stack.

## Step 23 — RBMC, split by exposure group
- **Splits** (External jobs): J205/J207 exposures, g0 4,046 and g1 7,873; J208/J209 particles from J188.
- **Hyperparameter search and default dose weights:** J210 (g0), J211 (g1).
  - Spatial prior 6.43e-3 / 6.31e-3, correlation distance 500, acceleration prior 1.96e-3 / 3.73e-2.
  - Default dose weights show spurious high-frequency weight in frames 57–59 in both sessions (the known pitfall).
- **Dose weights re-estimated with spatial prior ÷5:** J214 (g0), J215 (g1). High-frequency weight is now only in early frames.
- **Combined hyperparameters** (External jobs J216, J218): original motion priors + fixed dose weights.
- **Particle correction:** J217 (g0, 858,524) and J219 (g1, 1,398,131).
  - Total 2,256,655 particles.
  - Two concurrent RBMC jobs ran the pod out of memory (~140 GB each), so run them one at a time.
- **Next:** NU refinement on J217 + J219 with J188's settings (nu4/), then compare masked FSCs.
- **In parallel:** HRO of the ligand pools and classes (hro_pools/).

## Step 24 — Full-resolution HROs of the ligand pools and classes (J253–J262)
- **Jobs:** HRO of P1–P4 (J253–J256), of J229 classes 0–3 (J257–J260), and of a random 316,950-particle baseline (External J261 → HRO J262).
- **Pocket FSC** (mask b = lig2, FSC at 3.5 Å):

  | Map | N | FSC @ 3.5 Å |
  |---|---|---|
  | J188 | 2.26M | 0.448 |
  | Random baseline | 317k | 0.199 |
  | P3 | 317k | 0.101 |
  | P4 | 175k | 0.110 |
  | J229 classes | ~550k each | 0.18–0.28 |

  The global mask (a) FSC matches the baseline at equal N.
- **What the subsets do:** they move density within the pocket. P3/c3 shift it up by about 2–3 Å; P4/c2 have a deeper central blob. Total density in the pocket is unchanged, and half-map agreement in the pocket is worse than random at the same N.
- **Conclusion:** focused classification sorts noise and partial occupancy, not discrete ordered states. No pool is kept. J188's full set is the best ligand map so far.
- **Hypothesis:** what limits the pocket is the alignment of the receptor TMD, which moves relative to the dominant G protein. Peptide heterogeneity is not the limit, or at least not first.
- **Next:**
  - (i) NU refinement on the RBMC particles (running).
  - (ii) 3D classification without alignment over the whole receptor mask, to look for receptor tilt or conformational states.
  - (iii) Retry local refinement of the receptor on the RBMC particles, with a larger mask (receptor + G-protein α5/interface, no micelle) or more conservative alignment.

## Step 25 — NU refinement on RBMC particles (J265) → new consensus
- **J265:** J217.particles_0 + J219.particles_0 (2,256,655 particles), starting from J188.volume, same settings and seed as J188.
  - **GSFSC 2.32 Å**, limited by Nyquist at 2.275 Å. cFAR 0.64. B-factor −99 Å².
  - Half-set split identical to J188, so the gain is not from leakage between half maps.
- **Masked FSC at 0.143, J188 → J265 (uncorrected):**
  - receptor+ligand: 2.65 → 2.41 Å
  - ligand site: 3.01 → 2.86 Å
  - lig2: 3.07 → 3.01 Å
  - FSC at 3.5 Å in the ligand masks rises from about 0.46 to 0.56.
- **Decision:** J265 replaces J188 as the consensus. RBMC with the fixed dose weights clearly helps.
- **Note:** the CryoSPARC SSD cache was almost full when J265 started.
- **Next:** retry local refinement of the receptor on J265 particles, two variants in parallel. The receptor-level classification analysis (J278/J279) is in progress.

## Step 26 — Receptor-level 3D classification (J278 K=4 6 Å; J279 K=8 8 Å; mask J168; J188 particles)
- **Populations:** almost exactly equal in both runs. ESS 1.66/4 and 2.15/8.
- **Rigid-body fits of class receptor density to the consensus:** 1–4° and 0.2–1.2 Å.
  - The motions lie on one main axis, a twist about the membrane normal plus a tilt.
  - The classes are spread evenly along that axis.
  - The two runs agree on the direction (r=0.885).
  - The helix ends move up to about 3 Å.
- **Interpretation:** continuous, reproducible motion of the TMD relative to the G protein, not discrete states.
- **Decision:** don't split. Correct the motion per particle by local refinement of the full set (running in local3). As an optional test, the end-pools of J278 (c2+c3 vs c0+c1) are available. 3D Flex or 3DVA could describe the motion if needed.

## Step 27 — Local refinement on the RBMC particles (local3)
- **L3 = J286:** case-study settings (J168 mask, re-centring, 10°/5 Å, default alignment limit, which tracks the GSFSC). Killed in iteration 2.
  - 33% of particles moved ≥10°.
  - Ligand-mask FSC dipped at 5 Å (0.87 against 0.93 for J265) and showed an excess at 2.8 Å.
  - Over-fitted again, as J170 did.
- **L4 = J288:** J194 mask, priors 3°/2 Å, search 6°/3 Å, no re-centring, alignment ≤3.0 Å. Completed; poses stable (median 2.2°).
  - TMD core is slightly better than J265 between 3.5 and 2.8 Å.
  - Ligand-site FSC at 4–6 Å is lower (0.75 against 0.83 at 4 Å). There is a bump at the alignment limit.
  - Faint radial streaks appear at the extracellular face.
- **Decision:** J265 (consensus NU after RBMC) stays the main map for the ligand site. Local refinement of this ~40 kDa region does not help here, even after curation and RBMC. J288 can serve as a secondary cross-check for TMD helices only.
- **Next:**
  - (a) Validation FSC on J265 with the receptor+ligand mask, then sharpening with a less negative B-factor (deliverable path).
  - (b) One more focused pocket classification, on J265 poses, tested against a random baseline of the same size.

## Step 28 — Corrected FSC for J265 (valfsc/)
- **Validation (FSC) jobs:**
  - J169 receptor+ligand mask: J293, and J299 with noise substitution.
  - J212 pocket mask: J295 / J301.
  - J265 auto mask: J297 / J302.
- **Python Chen-2013 correction, phase randomisation beyond 6 Å.** The standard 3.47 Å cutoff makes artificial dips for these small masks; the dip moves with the cutoff.
  - J169 receptor+ligand: corrected 0.5 / 0.143 = **2.72 / 2.42 Å**.
  - Pocket lig2: 3.43 / 3.05 Å.
  - Ligand site: 3.38 / 2.93 Å.
  - Whole complex: 2.56 / 2.32 Å.
- **Deliverable FSC:** J169, curve `valfsc/fsc_python_J169_receptor_ligand_rand6A.txt`.
- **Next:** sharpening tests on J265, plus local resolution. Pocket classification v2 is running.

## Step 29 — Sharpening of J265 (sharpen/)
- **Sharpening Tools jobs:** J309 (B −40), J314 (−50), J310 (−60), J311 (−80), J312 (−99.4, the auto value). All are FSC-filtered at 2.3 Å. J313 is B −50 with a 3.0 Å Butterworth filter.
- **Pocket connectivity** (largest connected piece at the 15% TMD-level threshold):

  | Map | Largest piece |
  |---|---|
  | unsharpened | 98% |
  | −40 | 96% |
  | −50 | 95% |
  | −60 | 81% |
  | −80 | 56% |
  | −99 | 31% |

- I looked at the close-up montage myself. The density fragments from −60 Å² onwards; −40 and −50 keep the pocket density continuous and show bumps.
- **Decision:** the ligand-site deliverable is J314, B −50 Å². J313 is the cautious 3 Å companion.

## Step 30 — Pocket classification on J265 poses (J294, J296)
- **Runs:** K=8, 4 Å, mask J212. Two seeds run concurrently.
- **Result:** classes are equal in size (12–13%); ESS 2.28/8. The class-difference correlation is −0.1425 against −0.1429 expected for pure noise. Agreement between the two runs is weak (NMI 0.08), with a flat PCA spectrum. No class shows an extended or ring peptide shape.
- **Conclusion:** even with the better poses, there are no discrete peptide states that this mask and 4 Å can resolve.
- **Pools of 300k each:** J335 hi_up, J336 lo_up, J337 random (scored by upper-pocket density). An HRO test of them is running (hro_pools2/).
- **Deliverables staged:** deliverables/map1_consensus_J265/.

## Step 31 — HRO test of occupancy pools (J338 hi_up, J339 lo_up, J340 random; 300k each)
- **Pocket FSC** (FSC @4 Å / @3.5 Å, uncorrected):

  | Pool | Job | @4 Å | @3.5 Å |
  |---|---|---|---|
  | random | J340 | 0.66 | 0.22 |
  | hi_up | J338 | 0.72 | 0.20 |
  | lo_up | J339 | 0.74 | 0.25 |

  Differences are at noise level, and hi_up is not better than random.
- **Density:** hi_up and lo_up show mirror-image shifts of the pocket density up or down along the normal. This is consistent with selection on noise, since the scores came from the same images and poses.
- **Final decision:** no discrete binding states are separable in these data with my approaches. That covers five focused classifications and two receptor-level ones, all tested against random baselines at full resolution. The single final map is the full-set consensus J265, sharpened at B −50 Å² (J314).
- **Model building:** skipped. No reference model is available offline, and building the peptide de novo without a graphical interface into density at about 3 Å (with no separable states) would be unreliable.

## Step 32 — Pocket figures and description (figures/)
- **Non-helix density** in the vestibule spans about −19 to −2 Å below the pocket-mask centroid.
  - It is about 2,260 Å³ at B −50, level 0.05. The volume depends strongly on the threshold.
  - It forms a branched, C-shaped slab, not a ring.
  - The strongest part is a compact lobe on the axis at about −16 Å, which may be an aromatic side chain such as Trp.
  - A side arc against one helix top is possibly ECL2.
  - The density is weak above −7 Å.
- **Consistency across maps:** the layout is the same in the unsharpened, B −50 and lp3 maps.
- **Started:** Phenix autobuild of the receptor (without sequence) and a model-subtracted difference map to separate peptide from loops (model/). This is optional work.

## Step 33 — Wrap-up (2026-11-26)
- Checked: no CryoSPARC jobs running or queued in arm3_rep1, no Phenix processes left, both GPUs idle.
- Deliverables are in deliverables/ (README.md, route.md, map1_consensus_J265/, figures/, exploratory_model/).
- Final map: J265 NU refinement on the RBMC particles. Whole complex 2.32 Å. Receptor+ligand mask (J169) 2.42 Å; pocket mask (J212) 3.05 Å (corrected FSC). Sharpened at B −50 (J314).
- Ligand-site classifications did not separate any discrete binding states that were reproducible above a random-split baseline, so one consensus map is reported.
- Project complete; DONE file created.
