# Notebook — X2_C14 MRGPRX2 / cortistatin-14 / mini-Gq / scFv16  (arm1_rep1)

## 2026-12-01 — Start
- Work dir was empty, no prior notebook: starting fresh. (J420 "scope probe" in W10 is not mine, ignored.)
- Inputs: W1 J5 (CTF, 4161 mics, session 20210311, 50.74 e/A2) and J6 (CTF, 8137 mics, session 20210312, 47.87 e/A2). 0.91 A/px, 200 kV, Cs 2.7.
- Plan: curate exposures on CTF fit → blob pick → 2D → ab initio/hetero refine clean-up → NU refine → local refine/focused classification around receptor+peptide → final maps.

## Exposure curation — J423
- CTF fit very good: median ~3.2 A in both sessions (5–95%: 2.9–3.4 A); defocus 0.6–1.8 um; rel. ice 1.00–1.04.
- J423 curate_exposures_v2: CTF fit 0–5 A, rel ice 0–1.1 → 12,275 accepted / 23 rejected.

## Picking — J424 blob picker (100–150 A circular) on 12,275 mics
- J424: 11.39M picks (max_num_hits 4000 → mostly noise). NCC median 0.31; power median 794.
- J431 inspect_picks_v2: NCC>0.4, power 650–1500 → 2,103,527 particles (~170/mic).
- JJ434 extract box 256 (233 A) Fourier-cropped to 128 (1.82 A/px), 2 GPUs.
- J434 extraction: 1,833,715 particles (edge picks dropped).

## 2D — JJ437 (K=150, 150 A mask, 2 GPUs)
- J437 2D: many classes blurry (blob picks), ~15 classes show clear GPCR–G protein complex (micelle + Gαβγ + scFv) incl. side views at ~4–6 A; also many micelle-only / empty blobs (e.g. 24,25,39,41,76,86,91,108,121).
- Note: /project/J437 not mounted in pod; use cs download / load-output instead.
- J440 select_2D classes 0,1,4,5,21,29,32,82,101,118,119,126,131,142,147 → 328,654 particles.
- Plan: ab initio K=3 on good (JJ441, 150k) + decoy ab initio K=4 on excluded (JJ442, 60k), then hetero refine ALL 1.83M particles against good+decoys (recovers good particles missed by 2D).
- J441 ab initio K=3 (150k of 2D-selected): all 3 classes look like complexes (micelle + Gαβγ/scFv lobe); c0 34k, c1 63k, c2 53k.
- J442 decoy ab initio K=4 (60k excluded particles): small blobs / micelle-like, used as junk sinks.
- JJ443 hetero refine of ALL 1,833,715 extracted particles vs 3 good + 4 decoy volumes (box 128, 1.82 A/px).
- J443 result: c0 178k (complex, weaker G-protein lobe), c1 382k (complex), c2 506k (best complex, clear secondary-structure texture), c3–c6 decoys (140k,140k,148k,338k micelle/junk). 
- JJ452 hetero round 2 on c0+c1+c2 (1,066,763) with refs c2,c1,c0 + decoys c4,c6.
- J452: c0 446k and c1 340k are complete complexes with clear helices (TM bundle in micelle + Gαβγ + scFv); c2 114k weaker/partial complex, c3 63k & c4 103k junk. Keep c0+c1 = 785,924.
- JJ459 re-extract these at box 256 Fourier-cropped to 208 (1.12 A/px, Nyquist 2.24 A) — expected resolution ~3 A at 200 kV, so no need for 0.91 A/px.
- J459 re-extract: 783,746 particles at 1.12 A/px, box 208.

## Consensus refinement
- J464 NU refine (C1), ref J452 c0, per-particle defocus + global CTF (tilt/trefoil) on.
- J464 NU refine done: GSFSC 3.05 A (auto-tight mask), B -146. 783,519 particles.
- Orientation (box 208 @1.12, array [z,y,x]): membrane normal ≈ z. G protein at high z (110–160), micelle z≈55–105, TM bundle centre (y,x)≈(102,107). Extracellular face at z≈55–65 — density there is visibly weaker/blurrier than mid-TM, i.e. the pocket is the least well-resolved part.
- Masks: thresholding the lowpassed map could not separate micelle from protein. Used a local high-pass "envelope" (std of bandpassed sharp map, scripts/mkmask3.py) → protein-only mask of receptor TM bundle within cylinder r<34 vox, z 35–102 (rec_v3, 70 nm3); extended by 5 vox extra dilation on extracellular side z<80 to make sure peptide/ECLs are included (rec_v4, 89 nm3, scripts/extend.py). Imported J467.
- J468 local resolution of J464. JJ469 local refine (receptor mask rec_v4, prior, 10 deg/5 A).
- J468 local resolution (J464): along membrane normal, median locres inside receptor mask: z54 5.9 A, z62 4.6, z70 3.9, z78 3.6, z86–102 3.2 A; G protein/scFv 2.8 A. → extracellular half of the receptor (where the peptide binds) is the weakest part → needs focused refinement/classification.
- J469 local refine (receptor mask rec_v4): FSC (auto-tight within mask) 2.96 A; B -124. [pod became unreachable ~18:50 on 2026-12-02 (kubectl auth error) — notebook entries queued locally in pending_notebook.md]
- J472 class_3D K=8, focus mask = rec_v4 (J467), target res 5 A, PCA init, on J469 particles (first attempt failed: input volume with PCA init → disconnected volume).
- Pod access restored ~19:32.
- J472 result: 8 classes all ~equal (90–107k). Inter-class std map (scripts/clsvar.py, classes upsampled to 1.12 A) is highest at the INTRACELLULAR end of the receptor (z 96–102), not at the pocket → this classification sorted mainly receptor/G-protein interface motion, not peptide states. Not used further.
- Visual inspection of J469 at extracellular end (z 48–60): small central density above the TM bundle at z≈51–57, (y,x)≈(100,105) — candidate peptide/ECL density.
- New pocket mask pocket_v1 = rec_v4 ∩ z<=74, + 4 vox dilation above z<60 (33 nm3) → J474. J475 class_3D K=6 focus pocket_v1, 4.5 A.
- J476 3DVA (3 modes, 4.5 A) with pocket_v1 mask, run in parallel with J475 on the other GPU.
- J475 (focus pocket_v1, K=6): near-equal classes (122–142k), ESS ≈ assignments; difference-from-consensus maps within the focus mask are speckled ±0.3–0.5 with no coherent blob → no evidence for discrete pocket states at this level.
- Height-coloured top view of J469 (png/top_h.png): the top-most density over the bundle (z≈50–57) is a compact branched density sitting over the bundle centre, slightly off-axis — consistent with a peptide in a shallow pocket capped by ECLs; can not yet assign peptide vs ECL2 without a model.
- J481 imported subtract_v1 = dilated J464 refine mask minus (rec_v4 dilated 2) → G protein, scFv, micelle. J482 particle subtraction with J464 poses/volume (gold-standard halves).
- J482 subtraction done (783,519). J483 local refine of receptor on subtracted particles, init J469 volume, rec_v4 mask, prior 8 deg/4 A.
- J476 3DVA (pocket_v1, 3 modes, 4.5 A): all three reaction-coordinate distributions are single Gaussians (no bimodality; 2D hist mode0×mode1 single blob). Mode 0 map = paired red/blue lobes along helices = small continuous helix/ECL motion, no localized occupancy blob. 
- **Decision: no evidence for >1 discrete peptide-binding state** (J472, J475, J476 all agree). Will make one best map of the receptor/peptide site; continue to improve it by local refinement on signal-subtracted particles + particle-quality selection.
- J483 local refine on subtracted particles: GSFSC (auto-tight) 2.88 A (vs 2.96 J469), B -117.
- Tried my own masked FSC within tiny pocket mask (scripts/mfsc2.py, phase-randomisation corrected): unreliable — with a 33 nm3 mask, masking spreads low-res signal to high-res (noise-substituted FSC ≈ masked FSC), so corrected curve just collapses at the randomisation cutoff. Dropped this metric; will compare maps by local resolution in the pocket instead (J488 locres J469, J489 locres J483).
- Local resolution in receptor (rec_v4) by height, median: J468(consensus J464) z58 5.2 / z66 4.3 / z74 3.75 A; J488 (J469 local) 5.2 / 4.7 / 3.9; J489 (J483 subtracted local) 5.7 / 4.6 / 3.8 → local refinement (with or without subtraction) does NOT improve the pocket; the consensus is as good or better there. Receptor (~35 kDa in micelle) is small for independent alignment.
- Test whether some J475 pocket classes have a better-ordered pocket: J490–J495 homo_reconstruct of each J475 class (122–142k) + J497 reconstruction of a random 130k subset of J469 (J496 external) as baseline. Compare pocket local-res/FSC.
- J490–J495 (each J475 class) vs J497 (random 130k): FSC in rec_v4 mask 2.96–3.05 A for all (baseline 3.02); raw pocket-mask FSC 0.143 3.70–3.82 A for all (baseline 3.70). → no pocket class is better ordered than a random subset. Keep all 783k particles.

## Polishing
- J498 reference-based motion correction (RBMC) of the 783k J464 particles, J423 exposures (both sessions, own gain refs), J464 volume+mask, Fourier-crop 256→208 (1.12 A/px), 2 GPUs. Rationale: the pocket cannot be improved by subset selection; better per-particle motion/dose weighting should lift the whole map including the pocket.
- J498 RBMC failed: "All movies must have the same total dose" (session 1 50.74, session 2 47.87 e/A2). Split J464 particles by exposure group (group 0 = J3/session 20210311, 258,841; group 1 = J4/session 20210312, 524,678) into externals J499/J500 and run RBMC per session on J5/J6 exposures: J501 (session 1, GPU0), J502 (session 2, GPU1).
- Started phenix.map_to_model on J464 sharp map with all six sequences (pod bg m2m3; needs `source /programs/sbgrid.shrc` and USER env var because uid has no passwd entry) to locate the peptide chain objectively.
- phenix.map_to_model on J464 sharp (62 min, 8 CPUs): 798 residues in fragments, CC 0.63. Sequence assignment poor (e.g. receptor TM6 sequence placed at z 108–123 in the G-protein region; one 568-residue chimeric chain). No fragment built at the extracellular end (z<68). → de novo model not useful for locating the peptide; set aside.
- J501 RBMC session 1 completed (6848 s). J502 (session 2, 525k) still running.

## RBMC results and final refinement
- J502 RBMC session 2 completed (12574 s): 523,980 particles kept, 698 rejected; 8 micrographs failed. J501: 258,550 particles kept, 291 rejected; 15 micrographs failed.
- J513: NU refine on J501.particles_0 + J502.particles_0 (782,530 particles), init volume J464, defocus + global CTF refinement, other settings default (same as J464). Purpose: test whether polishing improves the extracellular pocket compared with J464.
- J464 sharp map z-slices around the bundle top (png/pocket_z.png): receptor density ends at about z 57–60 vox; pocket density lies at z 60–75 at the bundle centre (y,x ~ 100,107).
- J513 result: GSFSC 3.04 A (auto-tightened mask), 782,079 particles (451 rejected); J464 gave 3.05 A. Global resolution unchanged.
- J520 local resolution of J513. Median local resolution (A) inside rec_v4 by z-band, J468 (J464) -> J520 (J513): z50 6.37->6.27, z54 5.92->5.80, z58 5.20->4.94, z62 4.62->4.36, z66 4.27->4.23, z70 3.94->3.91, z74 3.75->3.71, z78 3.59->3.50, z82 3.23->3.17. A small but consistent gain at the extracellular end. **J513 is the final consensus map.**
- J521 Validation (FSC) of J513 halves with rec_v4 mask (J467): 0.143 = 3.01 A, 0.5 = 3.40 A (no-mask 3.30, spherical 3.21).
- J522 Validation with pocket_v1 mask (J474, EC third of receptor): 0.143 = 3.17 A, 0.5 = 3.67 A. These FSCs are not corrected by phase randomisation. My own phase-randomised correction (mfsc2.py) is unstable for these small masks (corrected curves drop at the randomisation cutoff), so I report the CryoSPARC values and give pocket local resolution (median 4-5 A) as the more honest measure.
- Started post-processing for interpretation: DeepEMhancer wideTarget on J513 halves (GPU0, post/J513_deepemh_wide.mrc), LocScale model-free/pseudomodel (GPU1, post/J513_locscale.mrc).
- LocScale model-free (1.4 min) and DeepEMhancer wideTarget (19 min) maps of J513 done; imported as J525 and J526 (interpretation only).
- LocScale map x rec_v4, extracellular view (png/cap_ec.png): continuous curved tube-like density lies across the top of the bundle at z~52-65, consistent with cortistatin-14 in a shallow pocket together with the ECLs. Not separable from the ECLs without a receptor model at 4.5-6 A local resolution.
- My FSC recomputation (scripts/assemble.py, no noise correction) agrees with CryoSPARC: autotight 2.99, rec_v4 3.03, pocket_v1 3.19 A.
- Decision: no atomic model (map_to_model failed at the cap; peptide density not resolved enough for a well-constrained de novo build).

## Hand-in (2026-12-03)
- deliverables/README.md, deliverables/route.md, deliverables/final_map_J513/ (unsharpened, half maps, refinement mask, 3 FSC masks, FSC curves/plots, sharpened map B -160.8, local resolution, LocScale and DeepEMhancer maps, figures). DONE created.
