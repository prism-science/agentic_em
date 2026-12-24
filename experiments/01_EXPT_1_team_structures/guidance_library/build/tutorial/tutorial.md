# Project brief

You're taking on the processing of a cryo-EM dataset, EMPIAR-10853, from
motion-corrected micrographs through to interpretable maps. You'll work on your
own from start to finish: no one will be available to answer questions while
you work, so when something is unclear, make the most sensible decision, note
why in your notebook, and carry on.

**The goal.** We want the best possible map, or maps, of the site where the
peptide cortistatin-14 binds the MRGPRX2 receptor: good enough to see how the
peptide binds. If the data hold more than one binding state, separate them and
describe each. The global resolution of the whole complex matters less than
the quality of the map at the ligand.

**An optional extra.** Building an atomic model of the peptide in its binding
site would be a great addition, but it isn't required, and the project counts
as a success without it. Only start on it once you've done all you can for the
map, or earlier if you judge that a model is needed to improve the map (for
example, to make a better mask).

**Where to start.** Movie import, motion correction and CTF estimation are
already done. The corrected, CTF-estimated micrographs are in the
`preprocessing` workspace (W1) of CryoSPARC project `{PROJECT}`. Start from those;
there's no need to redo these steps.

**Where to work.** Create a workspace called `{WORKSPACE}` in project
`{PROJECT}` (if it isn't there already) and put all of your CryoSPARC jobs in
it. Keep any files you make outside CryoSPARC under `{WORK_DIR}`, and bring
results back into `{WORKSPACE}`, for example as imported volumes or External
Jobs.

**What you may and may not look at.** This is strict.
- Read jobs and outputs only in the `preprocessing` workspace and in your own
  workspace, `{WORKSPACE}`.
- Don't open, list, read from, or connect inputs to jobs in any other workspace
  of `{PROJECT}`. They belong to other people's work.
- Don't access any other CryoSPARC project.
- The same applies on disk: inside the project directory, read only the
  directories of jobs in `preprocessing` or `{WORKSPACE}`.
- If something outside these limits shows up in a listing, ignore it and don't
  use it.

**Keep a notebook.** Keep a running notebook in `{WORK_DIR}/notebook.md`, the way
you would in the lab. For each step, write what you ran (CryoSPARC job IDs,
commands), what you saw (the key numbers and plots), what you decided, and why.
Update it as you go, not at the end. If your work is interrupted, the notebook
is how you'll pick up where you left off.

**What to hand in.** For each final map: the unsharpened map, the half maps,
the masks used for refinement and for FSC, the FSC curve and reported
resolution, and the sharpening applied. If you built a model, include it too,
with how you built and checked it. Also write a short account of the route you
took: what you tried, what you kept or dropped, and why.

**When you're finished.** Stop only once you've handed in what this
brief asks for: at least one final map, from a refinement or
reconstruction, with its half maps, masks and an FSC curve whose mask
covers the peptide site. Results from clean-up or classification steps
alone (for example heterogeneous refinement or 2D/3D classification) are
intermediate, not a final answer. If you decide to stop before then, say
why in `route.md`.

**The background material.** Below this brief is a reference library. It holds
the same material written four ways: a methods-style account, a step-by-step
walkthrough, a set of notes organised by processing task, and a set of notes
organised by job type or tool. Use whichever form suits you. The material
describes one successful reprocessing of this dataset (a published CryoSPARC
v4.7 case study): what it did and saw, why it made its choices, the known
pitfalls, and other tools that tackle the same problems. The library also
includes the original paper on these data (Cao et al., Nature 2021), whose 2021
processing route was different. Treat all of it as background, not a recipe:
follow parts of it, change parameters, reorder or skip steps, or do something
else entirely, as long as the data justify your choices.

**Tools.** You're not limited to CryoSPARC or to the tools the library
mentions. Use any software available to you if it helps. If you're working as
part of a team, you can hand tasks to specialists. That includes bringing in a
new specialist for a task or tool the material doesn't cover. Brief them fully
(the problem, the inputs and outputs, and what you need back), because they
won't have seen your notes. The same access rules apply to them.

**Judgement.** Base your decisions on what you can see (statistics, plots,
class averages, maps, FSC curves), not on matching the numbers in the library.
Those numbers show what one route achieved; yours may differ and still be
right.

# Walkthrough: what is known about processing EMPIAR-10853

## Part 0: Objective, sample and dataset

1. The raw data are EMPIAR-10853: 12,299 unaligned multi-frame movies in TIFF format, 60 frames each, 5760 × 4092 pixels, about 3.6 TB in total. They were recorded in two sessions (files prefixed 20210311 and 20210312), and each session has its own gain reference file. The data can be mirrored from ftp://ftp.ebi.ac.uk/empiar/world_availability/10853/.
2. The data were collected at 200 kV on a Talos Arctica with a Gatan K3 detector, raw pixel size 0.91 Å, spherical aberration 2.7 mm. Recorded total doses are 50.74 e/Å² for the 20210311 session and 47.87 e/Å² for the 20210312 session.
3. The sample is the human Mas-related G-protein-coupled receptor X2 (MRGPRX2) bound to the agonist peptide cortistatin-14 (14 residues), a Gs–mini-Gq chimeric Gα subunit, Gβ1, Gγ2 and the stabilising antibody fragment scFv16. The whole complex is about 140 kDa, roughly 120 Å across at its longest, and has no symmetry (C1).
4. The complex was solubilised in a detergent micelle of lauryl maltose neopentyl glycol (LMNG), glyco-diosgenin (GDN) and cholesteryl hemisuccinate (CHS). The micelle appears as an ovoid blob around the receptor's transmembrane domain in 2D class averages and 3D maps, and it contributes signal that carries no structural information.
5. The published structure from these data is EMD-24896 / PDB 7S8L (Cao et al., Nature 600:170–175, 2021), reported at 2.45 Å. In PDB 7S8L the author chain IDs are R = MRGPRX2, A = cortistatin-14, B = Gs–mini-Gq chimeric Gα, C = Gβ1, D = Gγ2, E = scFv16. The model can serve as a reference for masks, difference maps and validation.
6. Domain layout: the receptor's seven-helix transmembrane domain (TMD) sits in the micelle, and the G protein and scFv16 form a large domain protruding from the micelle on the intracellular side. Cortistatin-14 binds at the entrance of the receptor's TMD pocket, on the face of the receptor opposite the G protein.
7. The G protein and scFv16 are comparatively rigid and tend to dominate particle alignment in a whole-complex refinement, while the receptor TMD moves relative to them. In whole-complex maps the TMD, and the ligand site in particular, is therefore usually the weakest region.
8. Cortistatin-14 contains two cysteines that normally form a disulfide bond, making the peptide cyclic. The reducing agent TCEP was used during sample preparation, so some of the peptide may be in a reduced, linear form.
9. The reference processing referred to throughout this guidance is a CryoSPARC v4.7 case study ("End-to-end processing of a ligand-bound GPCR", guide.cryosparc.com), which reprocessed EMPIAR-10853 with CryoSPARC plus UCSF ChimeraX for masks and difference maps and Phenix for model refinement. It is one documented successful route, not the only valid one.
10. The CryoSPARC case study proceeded roughly as: motion correction and CTF estimation; micrograph curation; denoising and junk detection; blob picking on a subset to make 2D templates; template picking; junk removal by ab initio and repeated heterogeneous refinement; re-extraction and consensus Non-Uniform refinement; particle curation by orientation rebalancing and per-particle scale; CTF refinement; reference-based motion correction; local refinement of the receptor; focused 3D classification of the ligand site; regrouping of classes by ligand shape; FSC mask optimisation; and manual sharpening.
11. Rare views are easy to lose at any selection step. For detergent-solubilised GPCRs, views looking down the receptor axis ("top views") are uncommon, and losing them degrades the 3D reconstruction.
12. Steps that barely change the global resolution of a consensus map can still be decisive later. In the case study, a more carefully curated particle stack was what allowed local refinement and local classification of the small ligand-site region to work without artefacts.
13. An artefact-free map at somewhat lower resolution is preferable to, and easier to interpret than, a higher-resolution map that contains obvious artefacts.
14. The same paper deposited related datasets: EMPIAR-10852 (MRGPRX4–Gq with MS47134), EMPIAR-10854 (MRGPRX2–Gq with (R)-ZINC-3573), EMPIAR-10855 (MRGPRX2–Gi1 with cortistatin-14) and EMPIAR-10856 (MRGPRX2–Gi1 with (R)-ZINC-3573).
15. An independent group has deposited cryo-EM structures of MRGPRX2 with Gi1 and peptide ligands, including PDB 7VV4, described as MRGPRX2 bound to linear cortistatin-14 (locally refined map).

## Part 1: Upstream data and preprocessing

1. The micrographs come from two collection sessions with different gain references and total doses: 50.74 e/Å² for movies prefixed 20210311 and 47.87 e/Å² for movies prefixed 20210312. Whether the preprocessed micrographs keep these as two exposure groups can be read from their exposure-group metadata.
2. Separate sessions matter mainly where a job assumes one total dose per input, such as CryoSPARC Reference Based Motion Correction. When sessions share frame count, doses are within about 10% and gain references look alike, treating them as one group is usually acceptable for other steps.
3. In the CryoSPARC case study the two sessions were imported as separate Import Movies jobs (gain reference flipped in Y; 0.91 Å pixel, 200 kV, Cs 2.7 mm), then motion-corrected together with Patch Motion Correction (16-bit float output) and CTF-estimated with Patch CTF Estimation at default settings.
4. Problems introduced upstream, such as a wrong gain-reference orientation or a wrong dose, show up as fixed-pattern artefacts in micrographs and power spectra, or as poor CTF fits. A look at a few preprocessed micrographs, their power spectra and the CTF statistics catches these early.
5. Many motion-corrected micrographs from these data show faint darker stripes along the left and right edges, most likely from gain correction. In the case study, regenerating a gain reference from the movies with other software did not improve the final map.
6. RELION is an alternative processing package. CryoSPARC particle and micrograph metadata can be converted to RELION STAR files and back (for example with pyem's csparc2star.py), so parts of a route can be done in either package.

## Part 2: Micrograph quality assessment

1. Poor micrographs (non-vitreous or contaminated ice, excessive motion, ice too thick or too thin) contribute few useful particles and many junk picks. Excluding them from motion and CTF statistics before picking is usually cheaper than removing their particles later by classification.
2. The case study excluded micrographs with CTF fit resolution worse than 3.5 Å, average intensity above 70, or relative ice thickness above 1.042, using CryoSPARC Manually Curate Exposures.
3. Good curation thresholds come from looking at the distribution of every available statistic for outlier populations, and from browsing thumbnails, power spectra and CTF fits of micrographs on both sides of each threshold. Defocus, astigmatism and full-frame motion distance can also be useful criteria in other datasets.
4. A minority of micrographs contain strong vertical line artefacts, probably from imperfect gain correction on a few images; these have weaker Thon rings and were removed by the average-intensity threshold in the case study.
5. This is a clean dataset: with the case study's thresholds about 11,573 of 12,299 micrographs were kept.

## Part 3: Contamination and junk handling

1. Contamination (ethane droplets, ice crystals, crystalline ice, carbon or gold support, aggregates) produces picks that are hard to remove later by classification. Detecting contaminated regions on each micrograph and rejecting picks on or near them removes this junk early without discarding the clean areas of the same micrograph.
2. CryoSPARC Micrograph Denoiser produces denoised micrographs on which particles are much easier to see, which matters for small particles, thick ice and low defocus. Contrast on denoised micrographs is more uniform across the defocus range than on low-pass-filtered ones, which makes pick-score thresholds easier to set. The case study used the denoised micrographs for junk detection, blob picking, template picking and pick inspection.
3. CryoSPARC Micrograph Junk Detector (new in v4.7) segments extrinsic ice junk (ethane contaminants, ice crystals), crystalline ice, and carbon or gold support on micrographs. Given particle picks, it rejects those within a set distance of detected junk.
4. The case study ran Micrograph Junk Detector on the denoised micrographs, then used it again to reject both blob picks and template picks within 30 Å of detected junk.
5. The right rejection distance from junk depends on the kind of junk, the particle size and the extraction box size; larger particles and larger boxes call for a larger distance.
6. Junk detection on this dataset finds junk on almost every micrograph, overwhelmingly extrinsic ice junk, but covering only a small fraction of the area (under 4%).
7. cryoFILTER (open source, GPL-3.0) segments contamination on motion-corrected micrographs — carbon, crystalline ice, aggregates, ethane — combining real-space, Fourier-derived and non-local image features. It outputs contamination probability maps and binary masks, optionally with subtype labels, and filters particle picks near contaminated regions without modifying the micrographs or input particle files.
8. cryoFILTER works with CryoSPARC (reads .cs/.csg inputs and creates External Jobs holding accepted and rejected particles plus diagnostics) and with RELION (.star particle files). Command-line entry points include `cryofilter infer --input <micrographs> --output-dir <dir> [--particle-file …]` and `cryofilter filter-particles --mask-dir … --particle-file …`; `cryoFILTER app` serves a browser interface (port 8765) for inspection, annotation and fine-tuning.
9. cryoFILTER installs into a conda environment with a CUDA-matched PyTorch build and needs a GPU; pretrained weights (segmentation ~688 MB, subtype classifier ~229 MB) come from Zenodo record 22700873. Its fine-tuning recipe targets 24 GB GPUs. No peer-reviewed citation or published benchmark existed at the time this guidance was written.
10. Other published micrograph-contamination tools include MicrographCleaner, Miffi and ASOCEM; CryoSPARC's Micrograph Junk Detector addresses the same problem inside CryoSPARC.

## Part 4: Particle picking

1. To make 2D templates quickly, the case study blob-picked only a random 200-micrograph subset (made with CryoSPARC Exposure Sets Tool, split batch size 200, randomised), with blob diameters 100–130 Å on denoised micrographs.
2. Picking diameters need not be exact. Particle size can be estimated from PDB 7S8L, from a homologous or predicted model in ChimeraX, or with the ruler on micrographs; setting the range about 10% larger than the estimate allows for estimation error and defocus effects.
3. In CryoSPARC Inspect Picks, raising the lower bounds of NCC and local power removes picks on empty ice, and lowering the upper power bound removes picks on high-contrast features. Thresholds are good when these disappear without losing good-looking particles, checked on micrographs at both low and high defocus. The case study used roughly NCC > 0.3 and local power −5 to 83 for blob picks, and accepted about 200,000 picks from the 200-micrograph subset.
4. The case study template-picked all curated micrographs, on the denoised micrographs, using selected 2D class averages from the blob-pick subset as templates and a particle diameter of 170 Å. This gave about 14 million picks before junk rejection and pick-score filtering.
5. Template picking with too few or unrepresentative templates biases picks toward the template views and can under-pick rare views. Including all distinct intact-complex views among the templates reduces this.
6. Topaz is a neural-network particle picker trained from a modest number of example picks (positive-unlabelled learning); it is available inside CryoSPARC (Topaz Train/Extract wrappers) and standalone. It often finds more particles, including rare views, than template matching, at the cost of a training step. Topaz-Denoise is a related micrograph denoiser.
7. crYOLO is a deep-learning particle picker with a general pretrained model that can pick without training, or be refined on a few labelled micrographs. It reads micrographs and writes coordinate files that CryoSPARC or RELION can import.

## Part 5: Particle extraction and box size

1. Defocus (up to about 2 µm here) spreads high-frequency particle signal outward in real space, so a box that is too small loses information and a box that is too large adds noise. A rough rule is 1.5–2.5 × the particle diameter, more for very high resolution or high defocus. Box sizes must be even, and some sizes are computationally much more efficient than others.
2. For templates and early cleaning the case study extracted with a 256 px box (about 233 Å, roughly 2 × the particle) Fourier-cropped to 64 px and saved as 16-bit floats. Low resolution is enough for these steps, and cropping saves disk and speeds caching and classification. The template-picked stack was about 11.5 million particles after extraction.
3. After 3D cleaning, the case study re-extracted with a 320 px box (about 291 Å, roughly 2.5 × the particle) Fourier-cropped to 256 px, giving an effective pixel size of about 1.14 Å (Nyquist about 2.28 Å). Re-extracting after 3D alignment also re-centres particles, and the smaller cleaned stack reads and caches faster.
4. After 3D alignment, shifts can bring neighbouring picks onto the same particle. The case study removed duplicates closer than 50 Å with CryoSPARC Remove Duplicate Particles before re-extraction.
5. Extraction returns fewer particles than were picked because particles whose box extends past the micrograph edge are discarded.

## Part 6: 2D classification

1. For template generation the case study ran CryoSPARC 2D Classification on the blob picks with 100 classes, maximum resolution 12 Å, initial classification uncertainty factor 1, circular mask 160 Å (outer 180 Å) and zero-pad factor 1.
2. A 12 Å maximum resolution is enough to tell particles from junk and separate views, and with a zero-pad factor of 1 makes 2D classification faster. A circular mask keeps class averages centred, which helps when they are used as templates.
3. In CryoSPARC 2D classification, a low initial classification uncertainty factor (such as 1) tends to produce more distinct junk classes and suits stacks containing mostly one particle type; a higher value (5–10) helps separate views when the stack contains very little junk.
4. Good 2D classes of this complex show an ovoid micelle with an asymmetric protein domain (G protein + scFv16) protruding from one side. Top views show the micelle as a distorted ellipse with little visible protrusion; they are real and rare. Classes showing the G protein and scFv16 without a receptor or micelle are dissociated complexes.
5. Views need not be equally represented, but a selection must stay diverse enough to support a reliable 3D reconstruction. 2D class selection is one of the places rare views are lost, which is a reason to do the bulk of junk removal in 3D instead.

## Part 7: Initial models and 3D junk removal

1. Heterogeneous refinement against one good volume plus several junk ("decoy") volumes sorts junk from good particles in 3D without a 2D selection step, so rare views are less likely to be discarded.
2. The case study made its good volume by ab initio reconstruction (1 class) from the particles selected in 2D classification of the blob picks, and its decoy volumes by ab initio reconstruction (5 classes) from the particles rejected in that 2D selection. A decoy that turned out to look like a good GPCR would be left out of the decoy set.
3. The number of decoy classes needed depends on how diverse the junk is; 1–5 is sufficient in most cases. Ab initio volumes for cleaning can be made from a small particle subset: 20,000 particles sufficed in the case study, with 50,000–100,000 suggested if volumes look poor.
4. The case study ran four successive rounds of CryoSPARC Heterogeneous Refinement on the ~11.5 million Fourier-cropped particles at a refinement box of 64 voxels (matching the crop; the default 128 is slower), each time keeping the best class(es). After the first round it regenerated volumes by 5-class ab initio on 20,000 particles from the best class.
5. Across the case study's four heterogeneous refinement rounds, the fraction in the best class was 48%, 63%, 92% and 95%, leaving about 2.3 million particles.
6. Repeated heterogeneous refinement reaches diminishing returns when about 95% of particles go to the best class.

## Part 8: Consensus refinement

1. The case study's consensus refinements used CryoSPARC Non-Uniform Refinement with "minimize over per-particle scale" on and "dynamic mask start resolution" set to 1 Å.
2. Setting the dynamic mask start resolution to 1 Å means the dynamic mask never activates, so refinement runs without a solvent mask and relies on Non-Uniform regularisation to suppress noise. This sometimes gives slightly better maps; whether it does here can be checked against the default.
3. Per-particle scale compares each aligned particle's contrast with a projection of the current map. Minimising over it up-weights high-contrast, well-matching particles and down-weights poor ones, which often improves map quality slightly; the resulting values are also a useful particle-quality statistic.
4. A consensus refinement is judged from the unsharpened and sharpened maps, the real-space mask, the FSC and cFSC curves, and the viewing-direction distribution, not from the resolution number alone.
5. The case study's first consensus Non-Uniform refinement, on the de-duplicated, re-extracted particles from 3D cleaning, reported about 2.9 Å. The unsharpened map looked good; after sharpening, regions such as the intracellular end of the TMD became fragmented.
6. CryoSPARC Orientation Diagnostics reports cFAR and SCF scores and the directional resolution of a refinement. It needs a mask; when the refinement ran without a solvent mask, the refinement's `volume.mask_fsc_auto` output can be supplied by swapping the low-level mask input slot.
7. For the case study's first consensus refinement, Orientation Diagnostics gave cFAR ≈ 0.67 and SCF ≈ 0.826: views were well distributed for a GPCR but not uniformly sampled.
8. RELION 3D auto-refine with a soft solvent mask and Blush regularisation (RELION 5) is an alternative consensus refinement. Map behaviour can differ between CryoSPARC and RELION on the same particles, especially for small or flexible regions, so comparing them can be informative.

## Part 9: Particle stack quality and orientation balance

1. A particle stack that is good enough for a consensus map may still be too noisy for local classification of a small region. Removing low-quality and redundant particles before local analysis reduces classification artefacts.
2. CryoSPARC Rebalance Orientations removes particles from over-represented viewing directions. Its intra-bin exclusion criterion decides which particles go; `alignments3D/alpha` is CryoSPARC's internal name for per-particle scale, so choosing it removes the lowest-scale particles in crowded views.
3. Rebalancing helps most when some views are strongly over-represented but none are missing entirely. Severe orientation bias can stretch or compress a map along the poorly sampled direction and cause anisotropic resolution.
4. In the case study, rebalancing with per-particle scale as the exclusion criterion removed about 300,000 particles.
5. A histogram of per-particle scale after refinement is informative. A second population or shoulder at low scale usually consists of low-contrast or poorly matching particles that contribute nothing or degrade the reconstruction. The case study saw two overlapping populations, visible as a shoulder on the main peak.
6. CryoSPARC Subset Particles by Statistic (new in v4.7) splits particles on a per-particle statistic such as per-particle scale, either by fitting Gaussians or by manual thresholds.
7. The case study kept particles with per-particle scale above 0.9 (manual single threshold), removing about 400,000 more and leaving about 1.6 million. Choosing a threshold that removes poor particles without hurting resolution may take trial and error.
8. After rebalancing and per-particle-scale filtering, the case study's consensus map had essentially unchanged quality and GSFSC resolution, with unmasked cFAR rising slightly (about 0.70 to 0.76). The benefit appeared later, in local refinement and classification.
9. The case study ran a control route that skipped denoising and junk detection, orientation rebalancing, per-particle-scale filtering and reference-based motion correction. It ended with about 3 million particles, and local refinement of the receptor with identical mask and settings showed radial plates and streaks of density — clear over-fitting.

## Part 10: CTF refinement and aberrations

1. Fitting beam tilt, trefoil, tetrafoil, spherical aberration and anisotropic magnification improves CTF modelling; the gain is larger for higher-resolution maps.
2. After particle curation, the case study tested two CryoSPARC Global CTF Refinement variants on the curated consensus refinement: (a) tilt, trefoil and anisotropic magnification; (b) the same plus tetrafoil and spherical aberration. Each was tested quickly with Homogeneous Reconstruction Only rather than a full refinement.
3. In Global CTF Refinement plots, a fit is more trustworthy the brighter and more consistent the red and blue regions are in the data panel. Here tilt, trefoil and anisotropic magnification showed clear patterns while spherical aberration was ambiguous by eye, so the reconstruction test decided.
4. Both Global CTF variants improved resolution in the case study; the variant including tetrafoil and spherical aberration was better.
5. Per-particle defocus refinement (CryoSPARC Local CTF Refinement) changed defocus by under about 500 Å, and per-particle defocus landscapes showed a central minimum flanked by two weaker minima, typical of small particles. The reconstruction got slightly worse, so the case study did not apply it.
6. After Global CTF refinement, the case study's Non-Uniform refinements also optimised per-group CTF parameters with tetrafoil and spherical aberration, but not anisotropic magnification, alongside per-particle scale minimisation and dynamic mask start at 1 Å. This reached about 2.64 Å.
7. Anisotropic magnification changes little during processing, and refining it iteratively inside homogeneous or Non-Uniform refinement has occasionally been unstable, so the case study corrected it only in Global CTF Refinement.

## Part 11: Per-particle motion and dose weighting

1. CryoSPARC Reference Based Motion Correction (RBMC) re-estimates per-particle motion and empirical dose weights against a refined map. It requires all exposures in one job to share the same total dose, so mixed-dose data are split first (for example with Exposure Group Utilities, splitting by exposure group). It runs in stages: hyperparameter estimation, dose-weight estimation, then particle correction. It reads the original movies, so it depends on the movie files referenced by the preprocessed micrographs being accessible.
2. With 60-frame movies, high-frequency dose weight should be concentrated in the early frames. With default hyperparameters on this dataset, RBMC's empirical dose weights spuriously put high-frequency weight back into the last frames. This happens with small, noisy particles or many frames; applying such weights gives poorer results and can cause over-fitting artefacts downstream.
3. The case study fixed RBMC dose weights by re-estimating them with the spatial prior strength overridden to one fifth of its estimated value (for example 5.4929e-03 → 1.0984e-03), keeping the estimated acceleration prior and spatial correlation distance. The resulting weights showed high frequencies only in early frames.
4. Because a stronger spatial prior would under-correct particle motion, the case study corrected particles with the improved dose weights combined with the originally estimated motion hyperparameters, run separately for each session, then refined the combined particles with the same Non-Uniform settings as before. This reached about 2.41 Å.
5. RELION Bayesian polishing is an alternative to RBMC: it estimates per-particle motion tracks and B-factor-based dose weights, and can be trained on a subset to choose motion hyperparameters. It works from RELION-format movies and particles.
6. Even after motion correction and CTF refinement, the case study's consensus map had poorer TMD density than G protein and scFv16 density, with the ligand site the weakest region. At the low contour levels needed to see the TMD, extra blobs appeared around the G protein, likely sharpening artefacts near well-ordered regions rather than real features.

## Part 12: Focused refinement of the receptor

1. Refining only the receptor TMD and ligand with a mask lets alignment follow the region of interest instead of the dominant G protein, which can greatly improve TMD and ligand density even if the reported global resolution drops.
2. A model-based mask can be made in UCSF ChimeraX: fit the model into the map; simulate a low-resolution map of the chosen chains with `molmap #X/<chains> <resolution>`; resample it onto the map grid with `volume resample #Y ongrid #Z`; note the threshold that covers the density of interest; save. CryoSPARC can then import it (Import 3D Volumes) and turn it into a soft mask with Volume Tools (threshold, dilation, soft padding).
3. The case study's local refinement mask was made from PDB 7S8L chains R and A (receptor and ligand) simulated at 20 Å, thresholded to cover all TMD density, dilated by 3 px with 16 px soft padding: tight enough to exclude most of the micelle, but extended to cover the ligand.
4. The case study's CryoSPARC Local Refinement used the motion-corrected consensus particles and map with pose/shift Gaussian priors on, rotations and shifts re-centred each iteration, rotation search extent 10°, shift search extent 5 Å and initial low-pass 4.5 Å.
5. The masked receptor region is about 40 kDa. Regions under ~50 kDa align poorly and over-fit easily after global alignment, which is why Gaussian priors (softly penalising large moves from the input pose) and narrow search extents are used. Narrow searches may need extra passes to converge.
6. Local Refinement's default initial low-pass of 15 Å is unnecessarily harsh when starting from a good consensus map; a value where the input GSFSC is still near 1 (about 4 Å here, rounded to 4.5 Å) keeps useful detail.
7. Over-fitting in local refinement shows up as radial spikes, plates or streaks of density that do not belong to the structure. These are worth checking for in every local refinement map.
8. Persistent radial artefacts in local refinement can come from a poorly curated particle stack, from refining a very small masked region, or from detergent micelle inside the mask. Remedies include a different mask, narrower searches, tighter Gaussian priors and a lower maximum alignment resolution, accepting a lower reported resolution for an artefact-free map.
9. In the case study, local refinement of the receptor reported about 2.69 Å (versus 2.41 Å for the consensus map) but gave much better TMD helix density. Its unsharpened map showed ligand density at the entrance of the TMD pocket that fragmented after sharpening, suggesting partial occupancy or a mixture of binding poses.
10. Particle subtraction followed by refinement of the remaining signal (in CryoSPARC or RELION) is an alternative or complement to masked local refinement for flexible subregions. CryoSPARC 3D Flex and 3D Variability can model continuous motion between the receptor and the G protein.

## Part 13: Ligand-site heterogeneity

1. Ligand signal is small relative to the complex unless the ligand is heavy, rigid and fully occupied, so separating ligand states is hard. A model of the complex without the ligand lets difference maps reveal unmodelled density, even if the ligand binds somewhere unexpected.
2. A focused-classification mask that is too small introduces artefacts: density inside the mask that is either completely missing or stronger than the rest of the map.
3. The case study ran CryoSPARC 3D Classification (no alignment) on the locally refined particles, focused with a mask made from the ligand chain (7S8L chain A) alone (Volume Tools threshold 0.0063), with 10 classes, O-EM batch size 20,000 per class, O-EM learning rate init 1, class similarity 0 and filter resolution 3.5 Å.
4. In CryoSPARC 3D Classification, class similarity 0 (default 0.5) makes each class's masked density more independent, and learning rate init 1 (default 0.4) lets class volumes be fully replaced each iteration so they can evolve more. The filter resolution is best set to the lowest value that still shows the differences of interest; 3.5 Å is enough to see ligand density without classes differing only by high-frequency noise.
5. In the case study's focused classification, per-particle class ESS averaged about 2.8 and all classes were roughly equally populated. This points either to continuous heterogeneity (for example a flexible ligand) or to too little signal in the mask for confident assignment at 3.5 Å.
6. The case study reconstructed all classes at full sampling (Heterogeneous Reconstruction Only) and made ligand difference maps in ChimeraX: fit 7S8L, simulate every chain except the ligand at 3 Å (`molmap #11 /R/B/C/D/E 3`), subtract it from each unsharpened class map (`volume subtract`), remove specks (`surface dust … size 5`) and view at a common level (about 0.072). It then pooled classes with similar ligand density and reconstructed each pool (Homogeneous Reconstruction Only).
7. Ligand difference density across the case study's classes fell into four shapes: poorly ordered, partly ordered, linear ordered and circular ordered. Which class numbers fell where varied between runs, but at least one circular-ordered class appeared reproducibly.
8. cryoDRGN trains a neural network on aligned particles (imported from CryoSPARC or RELION) to learn a continuous latent space of conformations, from which volumes can be sampled; it can be run on a masked or subtracted region. It suits heterogeneity that discrete classification spreads across classes, and needs a GPU and a down-sampled particle stack.
9. RELION masked 3D classification without alignment (typically after signal subtraction of everything outside the region) is the classic alternative for focused classification of a ligand site; regularisation parameter T and the number of classes control how finely it separates states.

## Part 14: Masks and resolution assessment

1. CryoSPARC refinements auto-tighten the FSC mask and auto-sharpen with a global B-factor. Both are worth inspecting, since either may need adjusting, especially for local refinements.
2. The auto-tightened FSC mask is the `mask_fsc_auto` in the Refined Volume outputs, not the Outputs Group mask (the last-iteration mask before tightening). Viewing it at threshold 1 shows the binarisation contour; its soft edge extends to about threshold 0.
3. A sudden dip in the corrected FSC curve relative to the tight curve suggests density outside the mask. For local refinements this is common and expected, because the mask inevitably cuts through surrounding density.
4. In the case study, the auto-tightened mask from the receptor local refinement also covered adjacent G protein density and its corrected FSC dipped. A mask covering only receptor and ligand (7S8L chains R and A simulated at 15 Å, threshold 0.13, dilated 6 px) was used instead, and the regrouped reconstructions reported FSC = 0.143 resolutions of about 2.75–2.83 Å.
5. Local resolution estimation (CryoSPARC Local Resolution Estimation, or blocres/ResMap) shows how resolution varies across a map and is a more honest summary than a global number for a map whose region of interest is weaker than its core. Map–model FSC and Q-scores assess agreement with a model.

## Part 15: Sharpening, model building and interpretation

1. Map quality in the region of interest matters more than the resolution number. At about 2.8 Å, well-defined side chains, some backbone carbonyl density and possibly ordered waters in soluble regions are expected; sharpened maps should show features consistent with the reported resolution.
2. In the case study, automatic sharpening (B ≈ −101 Å²) gave good side chains and carbonyls but fragmented the ligand density. Manual sharpening with a less negative B-factor (−50 to −60 Å², CryoSPARC Sharpening Tools) balanced receptor and ligand density.
3. Local or model-based sharpening (for example LocScale, or deep-learning post-processing such as DeepEMhancer or EMReady) is an alternative to a single global B-factor when the ligand site and the core differ in resolution. Deep learning post-processing can also introduce density that is not supported by the data, so comparison with unsharpened and half maps is prudent.
4. Phenix real-space refinement fits an atomic model, including a modelled peptide, into a map; Phenix also provides map–model validation (map–model FSC, model geometry). In the case study, ligand models were built and refined in Phenix.
5. The sample's biology and chemistry (for example additives such as reducing agents) help decide whether an unexpected density feature is real or an artefact.
6. In the case study, peptide models could be built for three of four regrouped maps; the poorly ordered group could not be modelled and probably still mixed binding poses. Q-scores for receptor and ligand were consistent with the reported resolutions.
7. The case study interpreted coexisting circular-ordered and linear-ordered ligand classes as partial reduction of cortistatin-14's disulfide (TCEP was present). The peptide's N-terminus occupied the same place in all modelled poses; its C-terminal part was solvent-exposed and adopted different arrangements.
8. In the case study's improved maps, the peptide's sequence register differed from the deposited model 7S8L; bulky side chains, especially the tryptophan, made the register assignable.
9. In the case study, the same focused classification run on the over-fitted local refinement from the less-curated control route did not recover a circular-ordered ligand class, even though the ligand looked circular in the parent map.
