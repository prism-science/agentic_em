# Project brief

You're taking on the processing of a highly heterogeneous cryo-EM lysate
dataset — a clarified whole-cell extract from the haloarchaeon *Haloferax
volcanii* DS2 harvested at the transition from exponential to stationary phase
— from motion-corrected, CTF-estimated micrographs through to high-resolution
maps and refined atomic models. You'll work on your own from start to finish:
no one will be available to answer questions while you work, so when something
is unclear, make the most sensible decision, note why in your notebook, and
carry on.

**The goal.** Exhaustively uncover, separate, and resolve the structural,
compositional, and conformational heterogeneity present in this clarified cell
lysate. Because this is an unpurified whole-cell extract, expect substantial
heterogeneity across abundant and minor macromolecular complexes as well as
multiple assembly, conformational, or factor-bound states within individual
species. Produce the best possible independently refined maps for every
distinct population you resolve, identify the complexes and any bound factors
or unexpected species de novo from the data, and deliver Phenix-refined atomic
models for the genuinely high-resolution states.

**High-resolution atomic modeling and de novo identification (REQUIRED).**
Using the whole-organism *Haloferax volcanii* DS2 reference sequences in
`sequences/` (complete reference proteome `UP000008243` and full genomic RNA
set `rna_from_genomic.fna`), you **must** build, refine, and validate atomic
models for every **genuinely high-resolution refined state** whose map supports
reliable atomic interpretation (well-resolved secondary structure, side chains,
nucleic-acid base pairs where applicable, and/or bound-factor density —
typically better than ~3.5–4.0 Å in the core or region of interest).
- **Do not build atomic models for low-resolution exploratory or intermediate
  maps** (such as raw cryoDRGN k-means centroid volumes, vPCA traversal maps,
  low-resolution ab initio/heterogeneous classes, or poorly resolved minor
  populations whose density cannot support atomic coordinates). Characterize
  and summarize those lower-resolution states qualitatively and quantitatively
  in `route.md`, and reserve atomic modeling for refined high-resolution maps.
- For resolved complexes and any unassigned extra density in a high-resolution
  map (such as a bound factor or an unexpected macromolecular assembly),
  perform unbiased de novo tracing and sequence assignment against the offline
  *Hfx. volcanii* DS2 proteome and genomic RNA sequences (e.g., **ModelAngelo**
  plus **HMMER** / **BLASTP**), dock or rebuild starting models, and refine
  with **Phenix** (`phenix.real_space_refine`, or equivalent installed
  CCP4/Coot tools). Use model-map inspection to guide further map improvement
  (for example, diagnosing compositional mixing, improving masks, or checking
  focused regions) where helpful.
- **Report full validation metrics** for every modeled state: chain and
  residue/nucleotide coverage, per-chain and per-region real-space map-to-model
  correlation (`CC_mask`, `CC_box`, `CC_volume`, and local/per-chain CC for
  bound factors or flexible regions), model–map FSC (`d_model`, `d_FSC_model`),
  per-residue Q-scores and EMRinger where applicable, explicit sequence-register
  landmark checks (bulky aromatics, disulfides, base pairs, loop connectivity),
  and MolProbity statistics (clashscore, Ramachandran, rotamers, bond/angle
  RMSDs, B-factors). Never accept a model on global stereochemistry alone.

**Using the full tool suite (purpose-driven, not box-ticking).**
You have a broad cryo-EM software suite installed alongside CryoSPARC
(`Leopard-EM`, `cryoFILTER`, `Topaz`, `crYOLO`, `cryoDRGN`, `RELION` including
`--blush`, `ModelAngelo`, `HMMER`/`BLASTP`, `Phenix`, `CCP4`/`REFMAC5`,
`ChimeraX`, `DeepEMhancer`, `EMReady`, `LocScale`). Use whichever tools
genuinely solve the scientific problems in the data — **do NOT run tools or
side-by-side tool comparisons just to compare them or tick boxes.**
- Reach for external tools whenever they offer a real scientific advantage over
  default CryoSPARC steps: for example, **2D Template Matching (`Leopard-EM`)**
  or external pickers/filters (**cryoFILTER**, **Topaz**, **crYOLO**) when
  picking misses crowded, minor, or distinct species or pulls excessive junk;
  **cryoDRGN** (and MAVEn/vPCA-style analysis where informative) and/or
  **RELION** 3D classification when continuous motions or subtle compositional
  states remain mixed; **ModelAngelo** (+ **HMMER**/**BLASTP**) and **Phenix**
  for de novo identification, atomic building, and refinement of high-resolution
  maps; and post-processing (**DeepEMhancer**, **EMReady**, **LocScale**,
  `relion_postprocess`) only as interpretive aids while always keeping raw
  unsharpened half-maps as primary deliverables.
- When you **do** test **RELION** (`relion_refine` / `relion_refine_mpi` via
  `csparc2star.py`) to improve a challenging, noisy, or anisotropic map, test
  **both standard RELION and RELION with Blush regularization (`--blush`)** on
  strictly matched particle stacks and matched modes (Global vs Global, Focused
  vs Focused). Note that RELION often reports a more conservative nominal FSC
  than CryoSPARC while producing cleaner, more continuous real-space density —
  never drop a better real-space map over a ~0.1 Å nominal FSC difference, and
  scale promising RELION runs to the full particle stack rather than stopping
  at a small pilot subset.
- Never abandon a genuinely useful tool over a trivial CLI/format issue, and
  keep whatever objectively improves state discovery, map quality, or model
  quality.

**Map quality and thoroughness.**
Nominal FSC alone must **never** dictate keep/drop decisions. Judge
reconstructions jointly by: (1) real-space density continuity and completeness
(unbroken backbone/chain traces and weaker flexible or bound-factor regions);
(2) clean macromolecular density with low background noise (no over-sharpening
speckling or mask clipping); (3) directional isotropy (`cFAR` / `SCF` /
`3DFSC`), not a single spherically averaged FSC value; and (4) real-space
map-to-model metrics (`Q-score`, per-chain/per-residue `CC_mask`, `EMRinger`)
plus visual orthoslice / ChimeraX inspection. **There is no wall-clock penalty
for thorough map polishing** — do not trade away upstream particle recovery,
adequate box size and orientation isotropy, optics/CTF and higher-order
aberration refinement, per-particle motion correction (RBMC / Bayesian
polishing), or focused refinement of distinct states just to move faster.

**Where to start.** Movie import, motion correction, and CTF estimation are
already done. The corrected, CTF-estimated micrographs are in the
`initial_processing` workspace (W1) of CryoSPARC project `{PROJECT}`. Start from
those; there is no need to redo these steps (the raw movies and gain reference
remain available read-only if needed for reference-based motion correction or
polishing).

**Where to work.** Create a workspace called `{WORKSPACE}` in project
`{PROJECT}` (if it isn't there already) and put all of your CryoSPARC jobs in
it. Keep any files you make outside CryoSPARC under `{WORK_DIR}`, and bring
results back into `{WORKSPACE}`, for example as imported volumes, particle
stacks, or External Jobs.

**What you may and may not look at.** This is strict.
- Read jobs and outputs only in the `initial_processing` workspace and in your own
  workspace, `{WORKSPACE}`.
- Don't open, list, read from, or connect inputs to jobs in any other workspace
  of `{PROJECT}`. They belong to other people's work.
- Don't access any other CryoSPARC project.
- The same applies on disk: inside the project directory, read only the
  directories of jobs in `initial_processing` or `{WORKSPACE}`.
- If something outside these limits shows up in a listing, ignore it and don't
  use it.

**Keep a notebook.** Keep a running notebook in `{WORK_DIR}/notebook.md`, the
way you would in the lab. For each step, write what you ran (CryoSPARC job IDs,
external commands), what you saw (the key numbers, plots, and map inspections),
what you decided, and why. Update it as you go, not at the end. If your work is
interrupted, the notebook is how you'll pick up where you left off.

**What to hand in.** Put all deliverables under `{WORK_DIR}/deliverables/` with
a `README.md` indexing every state and file. For **each** final resolved map:
the unsharpened map, both half maps, the refinement and FSC masks, the FSC curve
and reported resolution (global and directional/cFAR if computed), particle
count, and any sharpening or post-processing applied. For **every high-resolution
refined state** that supports atomic modeling: the Phenix-refined atomic model
(`.cif` and/or `.pdb`), full validation reports, and documentation of any
complexes or unassigned densities identified against the offline proteome and
genomic RNA set (explicitly omitting atomic models for low-resolution
exploratory/k-means maps). Also write a complete account of your route in
`{WORK_DIR}/deliverables/route.md`: every state discovered (high- and
low-resolution), the CryoSPARC and external tools you chose to use and why,
quantitative real-space and FSC metrics, what you kept or dropped, and why.

**When you're finished.** Stop only once you've handed in: (1) independently
refined, well-polished final maps (with both half maps, masks, and FSC curves —
classification or cryoDRGN k-means outputs alone are intermediate, not final
maps) covering the distinct species and states you resolved from the lysate;
(2) Phenix-refined atomic models (`.cif`/`.pdb`) with full per-chain/per-region
validation metrics for the genuinely high-resolution resolved states (including
unbiased proteome/RNA identification of resolved complexes and any extra bound
densities); and (3) a clear account in `route.md` of your discoveries, tool
choices, and quantitative validations. If you decide to stop early on any item,
explain why in `route.md`.

**The background material.** Below this brief is a reference library. It holds
the same material written four ways: a methods-style account, a step-by-step
walkthrough, a set of notes organised by processing task, and a set of notes
organised by job type or tool. Use whichever form suits you. The material
synthesises the primary study of this *Hfx. volcanii* lysate dataset (Souza et
al., 2026, plus its Appendix Table S1 and Figure S1) together with the companion
cryoPRISM methodology paper on clarified *E. coli* lysates (May et al., PNAS
2026, plus its Supplementary Information) as a prior for how much structural
heterogeneity can be uncovered in cellular extracts, alongside technical notes
on external tools (`Leopard-EM` 2D template matching, `cryoDRGN`/`MAVEn`,
`cryoFILTER`, `RELION`, `Topaz`/`crYOLO`, `ModelAngelo`, `Phenix`, `ChimeraX`).
The verbatim extracted texts and PDFs of all four source documents are also in
the library. Treat all of it as background, not a recipe: follow parts of it,
change parameters, reorder or skip steps, push deeper into populations the
original study did not explore (such as free 50S/30S subunits, disomes, or
non-ribosomal lysate complexes), or take another route entirely, as long as the
data justify your choices.

**Tools.** You're not limited to CryoSPARC or to the tools the library mentions.
Use any installed software whenever it genuinely helps solve the scientific
problem at hand (without running comparisons merely for their own sake). If
you're working as part of a team, you can hand tasks to specialists — including
bringing in a new specialist for a task or tool the material doesn't cover.
Brief them fully (the problem, the inputs and outputs, and what you need back),
because they won't have seen your notes. The same access rules apply to them.

**Judgement.** Base your decisions on what you can see (real-space density,
orthoslices, statistics, plots, class averages, FSC/cFAR curves, and
model–map validation metrics), not on matching the numbers in the library.
Those numbers show what previous routes achieved; yours may differ, uncover
additional states, and still be right.

# Walkthrough: what is known about processing heterogeneous cell lysates and the Hfx. volcanii dataset

## Part 0: Objective, lysate sample and dataset

1. The sample is an unpurified, clarified cell lysate from wild-type Haloferax volcanii strain DS2 (aBL3), a halophilic euryarchaeon grown in Hv-Cab medium to OD600 ≈ 0.75 (late exponential phase / transition into stationary phase). Frozen pellets were resuspended in high-salt lysis buffer (20 mM Tris-Cl pH 7.5, 1 M KCl, 10 mM MgCl2, 7 mM beta-mercaptoethanol, 0.5 mM DTT), lysed by sonication, clarified by centrifugation, and applied directly to cryo-EM grids without sucrose gradient or affinity purification.
2. Because Haloferax volcanii is an extreme halophile whose native proteome and ribosomes require molar-range monovalent salt for stability, the lysate was kept in 1 M KCl and 10 mM MgCl2. High salt increases solvent background scattering slightly relative to low-salt bacterial buffers, while preserving native archaeal ribosome integrity and endogenous factor binding.
3. Grids were 300-mesh Quantifoil R2/1 holey carbon copper grids coated with a continuous monolayer of graphene (~0.34 nm) treated with UV/ozone for 10 min before sample application on the graphene side and plunge-freezing in liquid ethane on an FEI Vitrobot Mark IV. Graphene support concentrates lysate complexes at the support surface and reduces air-water interface denaturation but can introduce preferential orientations for some species.
4. Data were collected at MIT.nano on a Thermo Fisher Titan Krios G3i at 300 kV (Cs 2.7 mm) using EPU aberration-free image shift (AFIS, 4 shots per hole) and a Gatan K3 detector behind a BioQuantum energy filter (20 eV slit). Movies were recorded at 81,000x nominal magnification with physical pixel size 1.06 Å/px (5760 x 4092 pixels, 8-bit LZW TIFF, 50 frames over 3.09 s, dose rate 18.366 e-/px/s, total exposure 50.51 e-/Å², defocus -0.2 to -2.4 um in 0.2 um steps). The raw dataset contains 9,120 50-frame movies (~2.68 TB) plus matching EPU XML metadata and a 5760 x 4092 float32 gain reference.
5. Purification-free lysate imaging (cryoPRISM) trades compositional simplicity for native biological fidelity: a single clarified cell extract contains a dense mixture of intact 70S ribosomes in multiple translational, pausing, rescue, and hibernation states, free 50S and 30S subunits across late assembly and initiation intermediates, possible 100S-like disomes, abundant non-ribosomal macromolecular complexes, and background cellular debris.
6. In the companion cryoPRISM study of clarified E. coli lysates (May et al., PNAS 2026), exhaustive heterogeneity mining of ~8,000-9,700 Krios movies at 1.06 Å/px recovered over 20 distinct ribosomal conformational and compositional states (spanning 70S classical, hybrid, EF-Tu, tmRNA-SmpB rescue, RaiA, and novel EF-G/RaiA states; 30S active/dislodged/unresolved h44 and open/closed initiation states; 50S assembly intermediates A1-C1 and RsfS/ObgE/RluD/YjgA factor networks; and 100S-like disomes) as well as the non-ribosomal GroEL chaperonin at 3.8 Å from particles initially routed to junk classes.
7. The Haloferax volcanii 70S ribosome is an asymmetric (C1) ribonucleoprotein complex of ~2.5 MDa and ~220-250 Å diameter, composed of a 50S large subunit (23S and 5S rRNA plus large-subunit r-proteins) and a 30S small subunit (16S rRNA plus small-subunit r-proteins). Archaeal ribosomes share core architecture with bacteria while carrying archaeal- and eukaryote-shared ribosomal proteins and distinct translation/hibernation factors.
8. Consensus reconstructions of ribosomes from cell lysates always average over coexisting functional and compositional states, blurring mobile domains (30S head/body, L1 and P stalks) and diluting substoichiometric tRNAs or protein factors. Deep hierarchical classification and continuous latent-space analysis are therefore central to extracting biological insight rather than stopping at a single high-resolution consensus map.
9. The absence of an expected cellular complex or translation intermediate from a given classification pass does not prove it is absent from the lysate; failure to observe a state can reflect low cellular abundance, grid/lysis sensitivity, overly aggressive picking or 2D/3D filtering, or a heterogeneity method that lacks sensitivity to that feature.
10. Different particle detection and heterogeneity algorithms have complementary strengths on complex cell lysates: reference-free picking plus 3D heterogeneous sorting captures abundant unexpected species, 2D template matching excels at finding known or homologous complexes in crowded backgrounds with high specificity, discrete 3D classification isolates sharp compositional states, and neural latent-space methods (cryoDRGN) reveal continuous motions and rare minor clusters.
11. Atomic model building is scientifically meaningful only on independently refined high-resolution maps whose local density resolves secondary structure, side chains, or rRNA bases; building atomic coordinates into low-resolution exploratory maps (such as raw cryoDRGN k-means centroid volumes or unrefined intermediate classes) introduces unsupported interpretation and does not validate a state.
12. Souza et al. (2026) processed this Hfx. volcanii dataset in CryoSPARC v4.5.3 roughly as: Patch Motion Correction and Patch CTF Estimation; micrograph curation; reference-free blob picking (170-250 Å); binned extraction (440 px -> 128 px); 6-class Heterogeneous Refinement seeded with E. coli 70S/50S/30S plus 3 junk volumes; iterative 3-class ab initio purification of the 70S stack; full-resolution re-extraction (440 px, 1.06 Å/px); consensus refinement with Global/Local CTF and Local Motion; 10-class 3D classification without alignment (8 Å filter) plus sub-classification; and per-state ab initio, CTF refinement, Reference-Based Motion Correction, and Ewald-sphere corrected Homogeneous Refinement, followed by ModelAngelo and Phenix.
13. Souza et al. (2026) focused solely on the intact 70S population (~238,322 particles) and resolved six major 70S states at 2.4-2.8 Å (GSFSC tight masked): AHA + E/E-tRNA (82,088 particles, 2.4 Å), AHA alone (70,830, 2.4 Å), P/P- + E/E-tRNA (27,489, 2.6 Å), P/P-tRNA (27,005, 2.6 Å), A/A- + P/P-tRNA (17,522, 2.8 Å), and hybrid A/P- + P/E-tRNA (12,771, 2.7 Å). They did not report analyses of the free 50S, free 30S, disome, or non-ribosomal populations present in the same micrographs.
14. The primary biological discovery of Souza et al. (2026) in this dataset was an abundant, previously uncharacterized ribosome hibernation factor, AHA (AMPKgamma-HPF from Archaea, gene HVO_2384, UniProt D4GWN2), bound across the 70S intersubunit space in ~64% of refined 70S particles (with or without E-site tRNA). Its N-terminal 4xCBS tetrad binds the 50S subunit and carries two AMP molecules (homologous to eukaryotic AMPKgamma), while its C-terminal domain binds the 30S subunit and occludes the mRNA channel and A/P-tRNA sites (homologous to bacterial HPF).
15. Published reference structures relevant to this study include the Hfx. volcanii 70S-AHA-E-tRNA structure from this dataset (EMD-76336 / PDB 12DM, 2.40 Å; Souza et al., EMBO J 45:7564-7581, 2026), archaeal rRNA homologs Haloarcula marismortui 50S (PDB 4V9F) and Thermococcus celer 30S (PDB 6TMF), the Thermoproteota hibernation factor Dri (PDB 9E6Q), and the companion E. coli cryoPRISM depositions (EMPIAR-13232, EMPIAR-13235, EMD-72030 / PDB 9PYC, and Zenodo 18102480).

## Part 1: Upstream data and preprocessing

1. Raw movies were collected in a single continuous EPU AFIS session on 2024-09-17 across 15 GridSquares (Images-Disc1/GridSquare_*/Data/), yielding 9,120 50-frame unaligned TIFF movie stacks (*_fractions.tiff, 5760 x 4092, 8-bit unsigned LZW) with matching EPU XML metadata files. Twenty identical single-frame hourly gain TIFFs were also written in the raw EPU directory (accounting for the 9,140 total TIFF count cited in Souza et al.), alongside the primary 32-bit float gain reference K3-18030019GainRef-Bin2.mrc (5760 x 4092, min 0.528, max 1.513, mean 1.008).
2. EPU XML metadata specifies DarkGainCorrection=None on the raw movie frames, confirming that the *_fractions.tiff stacks are raw un-gain-corrected electron counts requiring the K3 gain reference during motion correction and reference-based motion correction. Movie frame dimensions (5760 x 4092) are already at K3 physical counting resolution (1.06 Å/px; Nyquist 2.12 Å).
3. Acquisition used EPU aberration-free image shift (AFIS) with 4 shots per foil hole across R2/1 grids. Grouping micrographs by AFIS optics/beam-tilt group (parsed from EPU XMLs or filename FoilHole/Data tokens via CryoSPARC Exposure Group Utilities) allows Global CTF Refinement to correct distinct beam tilts and trefoil/tetrafoil aberrations per image-shift cluster.
4. In this experiment, movie import, Patch Motion Correction, and Patch CTF Estimation have already been executed in the read-only initial_processing workspace (W1). Starting from those curated/estimated micrographs avoids repeating ~2.7 TB of raw frame alignment while preserving links to the original movies for downstream Reference-Based Motion Correction or Bayesian polishing.
5. Upstream preprocessing errors manifest downstream in characteristic ways: incorrect gain-reference flip or rotation leaves a bright vertical/horizontal defect seam or elevated high-frequency fixed-pattern noise in averaged power spectra; wrong pixel size shifts absolute B-factors and prevents atomic models from matching map scale; wrong exposure/dose distorts high-resolution frame weighting and degrades maps past ~2.8 Å.
6. In the companion cryoPRISM study (May et al., 2026), preprocessing of the E. coli lysate datasets (1.06 Å/px, 45.2 e-/Å² over 45 frames) was performed in Warp 1.0.9 (CTF range 30-3.0 or 30-3.5 Å, 1024-pixel window) before exporting particle stacks to CryoSPARC v4.5.3; Souza et al. (2026) ran Patch Motion Correction and Patch CTF Estimation directly in CryoSPARC v4.5.3 on the Hfx. volcanii dataset.

## Part 2: Micrograph quality assessment and curation

1. Souza et al. (2026) curated micrographs in CryoSPARC based on CTF fit resolution, defocus range, defocus tilt, relative ice thickness, and total in-frame motion, retaining 8,844 of 9,140 exposures (96.8%).
2. Key micrograph quality diagnostics include CTF fit resolution (typically better than ~4-5 Å on well-behaved Krios K3 data), average defocus within the targeted -0.2 to -2.4 um range, low astigmatism, low defocus tilt (indicating flat grids), moderate relative ice thickness, and absence of crystalline ice rings (~3.67 Å) or severe drift.
3. On graphene-coated Quantifoil grids, occasional foil holes lack intact graphene, contain multilayer graphene folds, or show dense lysate aggregates/salt precipitates. Micrographs with broken graphene or thick aggregates often show poor CTF fit resolution or anomalous relative ice thickness and contribute disproportionate false picks if not excluded.
4. CryoSPARC Micrograph Denoiser (and external denoisers such as Topaz-Denoise) enhances visual contrast of low-defocus micrographs (-0.2 to -0.6 um) for inspecting particle density, graphene edges, crowded lysate regions, and non-ribosomal smaller complexes, while particle extraction always uses the original un-denoised dose-weighted micrographs.
5. CryoSPARC Micrograph Junk Detector segments carbon edges, ice contamination, and large lysate aggregates automatically, generating masks that prevent blob or template pickers from placing picks over contaminated regions without discarding the clean portion of a micrograph.
6. Because this dataset spans shallow defocuses down to -0.2 um, low-defocus micrographs carry strong high-resolution signal (fewer CTF oscillations) despite lower low-frequency visual contrast. Over-filtering shallow-defocus exposures can discard the highest-resolution particles, whereas checking CTF fit resolution separates genuinely sharp low-defocus micrographs from blank or thick-ice holes.

## Part 3: Particle picking and lysate detection

1. Souza et al. (2026) picked ribosomal particles with CryoSPARC reference-free circular Blob Picker using particle diameters 170-250 Å, followed by Inspect Particle Picks, yielding 1,114,331 initial picks across 8,844 micrographs (~126 picks per micrograph).
2. Circular blob picking in the 170-250 Å range is deliberately permissive on clarified lysates: it captures intact 70S ribosomes (~220-250 Å), free 50S subunits (~200 Å), free 30S subunits (~170-190 Å), and moderately sized non-ribosomal oligomers (such as ~150-190 Å chaperonins or proteasomes), deferring fine separation to 3D sorting rather than biasing early picking against rare states.
3. CryoSPARC's Inspect Particle Picks job filters candidate picks using normalized cross- correlation (NCC) and local power score across micrographs spanning low, medium, and high defocus. High local power scores flag dark ice, carbon edges, or graphene folds; overly tight NCC thresholds preferentially drop smaller subunits (30S), non-ribosomal complexes, and low-defocus views.
4. CryoSPARC Template Picker uses 2D projections (from cleaned 2D classes or low-pass-filtered 3D maps) to re-pick micrographs with higher recall for a specific species (such as free 30S subunits, disomes, or a discovered chaperonin/proteasome) whose size or contrast falls outside the initial 170-250 Å ribosome blob range.
5. cryoFILTER is an automated particle/pick quality filter that scores extracted particles or coordinates independently of 2D class averages, providing a fast non-CryoSPARC curation benchmark for removing empty ice, contamination, and broken lysate particles while retaining rare views and minor compositional species that 2D classification can overlook.
6. Topaz is a positive-unlabeled convolutional neural network picker trainable on curated particle coordinates (for example, cleaned 70S, 50S, 30S, or non-ribosomal classes) and callable from CryoSPARC or the CLI. On crowded lysates, Topaz often recovers substantially more true particles in low-defocus micrographs and near graphene features than blob picking alone.
7. crYOLO is a YOLO-based object-detection picker that supports both a general pretrained cryo-EM model and custom fine-tuning on lysate coordinates. Its bounding-box detector handles densely packed lysate micrographs well and serves as an independent external picking benchmark alongside blob picking, Topaz, and 2D template matching.
8. Picking exclusively with a 170-250 Å diameter or a 70S-only template can miss smaller abundant archaeal complexes (~120-160 Å diameter, such as 20S proteasome or smaller enzymes) and larger elongated assemblies (~350-450 Å disomes). Running dedicated multi-scale picking passes or targeted 2D template matching avoids blind spots in the lysate proteome.
9. In cryoPRISM (May et al., 2026), Warp picking at 210 Å particle diameter yielded 1,503,396 picks from 9,748 micrographs (37 °C E. coli lysate, ~154/micrograph) and 1,003,018 picks from 7,908 micrographs (25 °C lysate, ~127/micrograph), capturing 70S, 50S, 30S, disomes, and GroEL simultaneously.

## Part 4: 2D template matching with Leopard-EM

1. Leopard-EM (Location and orientation of particles found using 2D template matching; Lucas Lab, UC Berkeley; Giammar et al., Acta Cryst D 82:30-42, 2026) is an extensible, GPU-accelerated PyTorch Python package for 2D template matching (2DTM) in cryo-EM micrographs. Using high-resolution 3D atomic models or density maps as computational probes, it searches full 3D orientations and defocus offsets directly in unbinned or lightly binned motion-corrected micrographs.
2. Leopard-EM provides four core YAML/Pydantic-configured workflow programs: `match_template` (whole-orientation global 2DTM search on micrographs to compute maximum intensity projections, z-score/SNR maps, and initial peaks), `refine_template` (local refinement of particle x/y coordinates, Euler angles, and per-particle defocus around detected peaks), `optimize_template` (calibration of micrograph pixel size against the reference model using high-confidence detections), and `constrained_search` (searching for a second target or subunit within angular and spatial bounds defined by previously localized particles).
3. 2D template matching relies on high-resolution structural correlation (typically extending to ~3-4 Å in whitened micrographs) rather than low- frequency blob contrast. In crowded, high-salt cell lysates this offers two advantages over blob/CNN picking: (1) extremely high specificity for rare target complexes (e.g., searching with archaeal thermosome, 20S proteasome, 50S, 30S, or RNA polymerase templates) even in dense backgrounds, and (2) direct estimation of particle poses and orientations independent of 2D classification.
4. 2D template matching is highly sensitive to even small (1-2%) discrepancies between nominal and true physical pixel size, as well as inaccurate CTF defocus or wrong CTF sign/hand. Running `optimize_template` on a small subset of high-SNR micrographs to calibrate the effective pixel size before scaling `match_template` across thousands of micrographs prevents systematic SNR loss and missed detections.
5. A known caution with 2DTM is template bias (Einstein-from-noise) if noisy low-SNR peaks are reconstructed using fixed 2DTM poses without validation. Standard safeguards include setting conservative z-score / SNR detection thresholds calibrated against background noise distributions, re-extracting detected coordinates in CryoSPARC or RELION for independent ab initio and gold-standard refinement, and inspecting high-resolution features omitted from the search probe (such as tRNAs, bound factors, or masked-out regions) as unbiased validation controls.
6. Leopard-EM's `constrained_search` is especially well suited to ribosomal lysates: once 50S large subunits are localized at high SNR across micrographs, a constrained local search around each 50S pose can rapidly test for associated 30S subunits (distinguishing intact 70S from free 50S, quantifying intersubunit rotation, or probing for disome partners) at a fraction of the compute cost of a global search.
7. When benchmarking Leopard-EM on a lysate dataset, practical checks include evaluating peak z-score / SNR histograms on a ~20-100 micrograph pilot first to verify pixel calibration, CTF convention, and runtime per micrograph on available GPUs, then comparing coordinate overlap and recovered particle stacks against CryoSPARC blob/template picking and Topaz/crYOLO to see whether 2DTM recovers missed views, free subunits, or non-ribosomal complexes.

## Part 5: Particle extraction, box size and downsampling

1. Both Souza et al. (2026) and cryoPRISM (May et al., 2026) extracted ribosomal particles from 1.06 Å/px micrographs in a 440-pixel box (466.4 Å physical width, comfortably accommodating a ~250 Å 70S ribosome plus CTF delocalization margin) and Fourier-cropped to 128 pixels (3.64 Å/px, Nyquist 7.29 Å) for fast initial 3D sorting and cryoDRGN training.
2. Extracting at 440 pixels (~1.8-2.0x the ~240 Å 70S diameter) preserves high-resolution CTF-delocalized signal at defocuses up to -2.4 um without box-edge wrap-around. Initial binning to 128 pixels reduces memory and disk I/O by ~12x during 1-million-particle heterogeneous sorting, after which cleaned stacks are re-centered and re-extracted at full 440-pixel resolution (1.06 Å/px) for high-resolution refinement.
3. For larger assemblies such as 100S-like ribosome disomes (~450-500 Å length), cryoPRISM (May et al., 2026) re-extracted candidate particles in a 672-pixel box (~712 Å physical width, downsampled to 440 pixels) and refined with wide circular window radii (inner 0.65, outer 0.99) so both coupled ribosomes fit cleanly inside the box.
4. Non-ribosomal complexes recovered from the lysate (such as a ~160 Å archaeal thermosome or ~150 Å 20S proteasome) can be re-extracted in a tighter, species-appropriate box (for example, 256-320 pixels at 1.06 Å/px) once identified, reducing background lysate crowding inside each particle box and accelerating refinement.
5. CryoSPARC Remove Duplicate Particles eliminates overlapping picks created when multiple pickers (blob, template, Topaz, crYOLO, Leopard-EM) are pooled or when re-centering shifts neighboring picks onto the same ribosome. A minimum separation distance around ~100-150 Å for 70S ribosomes (or ~0.5x particle diameter for smaller species) prevents half-map contamination from duplicate copies of the same physical particle.
6. Pooling particle stacks from multiple pickers or classification branches without running Remove Duplicate Particles can place the same physical particle into both half-sets of a gold-standard refinement, artificially inflating FSC curves and corrupting resolution estimates.

## Part 6: Initial 3D species separation and junk removal

1. Both Souza et al. (2026) and cryoPRISM (May et al., 2026) bypassed heavy initial 2D classification of >1 million raw lysate picks in favor of 6-class Heterogeneous Refinement seeded with low-pass-filtered (20 Å) 70S, 50S, and 30S reference volumes plus three hand-selected "junk" decoy volumes generated from a 6-class ab initio job on the raw stack.
2. Direct 3D Heterogeneous Refinement with 70S, 50S, 30S, and multiple junk sinks separates intact ribosomes, free subunits, and non-ribosomal background much faster and with less view loss than 2D classification on >1 million crowded lysate picks. Including multiple junk volumes absorbs diverse ice, graphene-edge, and broken-particle artifacts without forcing them into the 30S or 50S classes.
3. Following initial 6-class Heterogeneous Refinement, both Souza et al. and cryoPRISM purified each sorted ribosomal class (70S, 50S, and 30S) via iterative rounds of 3-class Ab-Initio Reconstruction, discarding any junk or mis-sorted classes until all output classes produced clean target volumes. In Souza et al., this narrowed 1,114,331 raw picks -> 242,300 70S picks -> 239,982 -> 238,322 clean 70S particles (discarding 2,318 + 1,660 junk).
4. In Souza et al. (2026) Appendix Fig. S1, the initial 6-class Heterogeneous Refinement of 1,114,331 blob picks partitioned into: 242,300 particles in the 70S class, plus five other classes of 101,609, 92,270, 114,286, 459,199, and 104,127 particles representing free 50S/30S subunits and non-ribosomal/junk material (with 104,800 + 25,621 + 109,561 particles spanning major subunit/non-70S branches).
5. While 2D classification on >1 million unfiltered lysate picks is slow and risks discarding rare orientations of ribosomes, targeted iterative 2D classification is highly effective on two subsets: (1) inspecting the non-ribosomal "junk" sink classes from initial 3D sorting to uncover abundant non-ribosomal complexes (as cryoPRISM did to recover GroEL), and (2) verifying particle cleanliness and checking for contaminants on smaller purified subsets.
6. Seeded Heterogeneous Refinement with bacterial (E. coli) 70S/50S/30S references is safe for coarse species separation at 20 Å low-pass filter, but subsequent refinement should always reset model bias via fresh Ab-Initio Reconstruction of the selected Hfx. volcanii particle stacks so archaea- specific rRNA expansion segments and proteins are reconstructed purely from the data.
7. Treating the "junk" classes from initial ribosomal Heterogeneous Refinement as purely disposable discards every non-ribosomal macromolecular complex in the lysate (such as chaperonins, proteasomes, or large metabolic enzymes) that did not match the 70S/50S/30S seeds. Saving and mining those classes is essential for broad lysate discovery.
8. CryoSPARC Subset Particles by Statistic (or filtering by per-particle scale factor, pose uncertainty, or cryoDRGN latent-variable norm) removes low- signal outliers that pass coarse 3D sorting yet degrade high-resolution refinement or focused classification.

## Part 7: Consensus refinement, CTF and per-particle motion

1. In Souza et al. (2026), re-extracted full-resolution 70S particles (238,322 particles, 440 px, 1.06 Å/px) went through 1-class Ab-Initio Reconstruction and Homogeneous Refinement (~2.8 Å), followed by Local CTF Refinement (per-particle defocus), Global CTF Refinement (per-group beam tilt, trefoil, spherical aberration, tetrafoil, anisotropic magnification), and Local Motion Correction, improving the consensus 70S map from 2.8 Å -> 2.7 Å -> 2.6 Å -> 2.47-2.5 Å GSFSC.
2. CryoSPARC Non-Uniform Refinement (with on-the-fly per-particle defocus and per-particle scale optimization enabled, as used in cryoPRISM Fig. S13 for consensus 70S, 50S, and 30S refinements) applies adaptive spatial regularization that reduces noise overfitting in flexible peripheral regions (such as stalks, disordered rRNA helices, or mobile bound factors) relative to standard Homogeneous Refinement.
3. For large particles (~250 Å diameter for a 70S ribosome) resolved past ~2.5-2.7 Å at 300 kV, curvature of the Ewald sphere causes a phase error across the thickness of the particle that limits resolution unless corrected. CryoSPARC Homogeneous and Non-Uniform Refinement support Ewald sphere curvature correction (testing both positive and negative curvature signs to establish absolute handedness and select the sign that yields higher GSFSC).
4. In Souza et al. (2026) Appendix Fig. S1, enabling Ewald sphere correction (EWS) during final Homogeneous Refinement of individual 70S substates (combined with RBMC and per-particle/per-group CTF) drove the AHA + E-tRNA and AHA-alone maps from 2.7 Å to 2.4 Å GSFSC, and the P-tRNA and P,E-tRNA maps from 2.9 Å to 2.6 Å GSFSC. Note that EWS sign must be verified empirically on the actual reconstructed map hand (flipping map hand reverses the beneficial EWS sign).
5. Because data were collected with EPU AFIS (4 shots per hole), fitting per-exposure-group higher-order optical aberrations (beam tilt, trefoil, spherical aberration, tetrafoil, and anisotropic magnification) in Global CTF Refinement corrects coma and astigmatism introduced by image shift. Anisotropic magnification and tetrafoil become particularly impactful below ~2.8 Å for large 440-pixel ribosome boxes.
6. Local CTF Refinement optimizes per-particle defocus (accounting for local ice thickness variation, tilted graphene sheets, and particle z-height) and works reliably once a map reaches ~3.0-3.5 Å with high particle SNR—making ribosomes ideal candidates for large per-particle defocus gains.
7. Souza et al. (2026) applied CryoSPARC Reference-Based Motion Correction (RBMC) to each of the six resolved 70S substates using the raw 50-frame movies and gain reference prior to final Ewald-sphere-corrected Homogeneous Refinement, improving every state by ~0.2-0.3 Å (for example, 2.7 -> 2.4 Å for AHA + E-tRNA, 2.9 -> 2.6 Å for P-tRNA, and 3.0 -> 2.8 Å for A,P-tRNA).
8. Reference-Based Motion Correction requires direct read access to the original unaligned movies and gain reference linked from the initial_processing import job, and discards particles whose trajectories lie too close to the micrograph border or fail hyperparameter fitting (typically <0.5% of particles; in Souza et al., 82,198 -> 82,088 particles for AHA + E-tRNA).
9. RELION (`relion_refine` / `relion_refine_mpi`, with particles exported from CryoSPARC via `pyem`'s `csparc2star.py`, plus `relion_ctf_refine`, Bayesian polishing via `relion_motion_refine`, and Ewald sphere correction via `relion_reconstruct --ewald`) provides an independent gold-standard refinement and polishing engine. Comparing RELION (including Blush regularization if available) against CryoSPARC Homogeneous/NU refinement checks whether refinement regularization or CTF/motion modeling limits density quality on key states.
10. Checking absolute map handedness early (by docking a known ribosomal subunit model such as archaeal 50S/30S or checking right-handed alpha-helices and A-form rRNA helices at <4 Å) is critical before running Ewald sphere correction, ModelAngelo, or Phenix refinement, because ab initio reconstructions have a 50% chance of converging to the inverted enantiomer.

## Part 8: Orientation balance and directional resolution

1. CryoSPARC Orientation Diagnostics computes conical FSC (cFSC) curves across viewing directions, the directional resolution range (min to max), and the conical FSC area ratio (cFAR, from 0 = severely anisotropic to 1 = fully isotropic). Reporting cFAR alongside global GSFSC detects directional stretching that a single scalar GSFSC number can conceal.
2. On monolayer-graphene grids in Souza et al. (2026), refined Hfx. volcanii 70S maps achieved healthy directional isotropy (cFAR = 0.59 for AHA + E-tRNA and cFAR = 0.60 for AHA alone). By contrast, in cryoPRISM on graphene grids (May et al., 2026), consensus 70S/50S/30S had high cFAR (0.71-0.75), whereas GroEL (cFAR = 0.14, directional 3.24-6.67 Å) and 100S-like disomes (cFAR = 0.14, directional 3.26-6.82 Å) suffered strong preferred orientation.
3. When a recovered species (especially symmetric non-ribosomal complexes like thermosome/GroEL or elongated disomes on graphene) exhibits severe preferred orientation (cFAR < 0.3), CryoSPARC Rebalance Orientations downweights over-represented viewing cones, reducing map stretching and improving side- chain interpretability even if nominal global GSFSC slightly worsens.
4. For strongly anisotropic species on graphene (such as chaperonins or disomes), applying higher-order point-group symmetry only after confirming the true oligomeric symmetry in C1 (for example, C1 ab initio first, then checking rotational self-correlation before testing D7/D8/D9 or C2) avoids symmetrizing heterogeneous or asymmetric complexes while mitigating missing- cone artifacts where genuine symmetry exists.

## Part 9: 70S ribosome heterogeneity and discrete 3D classification

1. To resolve compositional states within the consensus 70S stack (238,322 particles), Souza et al. (2026) performed CryoSPARC 3D Classification without alignment (no template, 10 classes) first at 10 Å filter resolution (producing classes A1-A10) and after local/global CTF + local motion at 8 Å filter resolution (producing classes B1-B10, 238,306 particles).
2. In Souza et al.'s 10-class 3D classification at 8 Å filter (B1-B10), six major well-populated classes emerged while four classes were nearly empty (<75 particles each): B3 (82,236 particles, AHA + E-tRNA), B1 (71,010, AHA alone), B6 (27,526, P/P- + E/E-tRNA), B8 (27,036, P/P-tRNA), B10 (17,548, A/A- + P/P-tRNA), and B9 (12,783, hybrid A/P- + P/E-tRNA).
3. Souza et al. (2026) ran a second-stage 3D classification without alignment (8 Å filter, 5 classes initialized with diverse seed volumes A1, A2, A4, A7, A9) on the two largest AHA classes (B3: 82,236 -> 82,198 clean AHA + E-tRNA; B1: 71,010 -> 29,573 + 41,374 pooled to 70,947 AHA alone) to verify purity and strip minor cross-contaminating states before per-state ab initio and final refinement.
4. Unmasked (whole-70S) 3D classification at 8-10 Å filter resolution resolves large intersubunit differences—such as presence/absence of A-, P-, and E-site tRNAs, intersubunit rotation (classical vs hybrid), and 30-50 kDa bound factors—without pre-assuming where an unknown factor binds. Targeted focused classification (for example around the GTPase-associated center or decoding center) can then be layered on top to separate rarer states such as EF-Tu/aEF1A, EF-G/aEF2, or termination/rescue factors.
5. In cryoPRISM (May et al., 2026), masked 3D classification around the GTPase-associated center (GAC) after initial latent-space enrichment was crucial for resolving subtle factor identity differences (such as distinguishing EF-Tu from EF-G on ribosomes) that were too fine to separate at 64-pixel cryoDRGN box size.
6. RELION 3D classification without alignment (`relion_refine --skip_align` with tunable regularization parameter T = 4-20, optional focused mask or signal subtraction) provides a complementary discrete classifier to CryoSPARC's O-EM 3D Classification. Higher T values increase sensitivity to small occupancy differences (such as partial-occupancy tRNAs, initiation/ elongation factors, or low-abundance states) when CryoSPARC collapses minor populations into empty classes.
7. Refining particles from a classification branch directly against the classified class volume can carry classification-induced noise bias. Both Souza et al. and cryoPRISM ran a fresh single-class Ab-Initio Reconstruction on each separated particle stack (or low-pass-filtered independent reference with force re-do GS split) before final high-resolution Homogeneous Refinement, and ensured final refined stacks were strictly non-overlapping.
8. Inspecting unsharpened maps of every 70S class at low contour levels reveals substoichiometric or mobile features—including partial E-site tRNA, L1/P stalk conformations, GTPase-center factors (aEF1A/aEF2), nascent peptide chain in the exit tunnel, and intersubunit bridging proteins—that may disappear at standard high-resolution sharpening thresholds.

## Part 10: Continuous heterogeneity and latent-space analysis with cryoDRGN and MAVEn

1. cryoDRGN (v2.2+) trains an image-encoder / neural-volume-decoder VAE on aligned particles (with poses and CTF parameters parsed from CryoSPARC or RELION refinements) to embed every particle into a continuous low- dimensional latent space (typically zdim=8), revealing both continuous conformational trajectories (e.g., 30S head/body rotation) and rare compositional clusters (down to <1-2% of particles) that discrete 10-class 3D classification frequently misses.
2. In cryoPRISM (May et al., 2026), cryoDRGN v2.2 models were trained on each ribosomal stack (70S, 50S, 30S separately) downsampled to box size 128 px (3.64 Å/px) with encoder/decoder architecture 256 x 3, learning rate 1e-4, minibatch size 8, for 25 epochs. A first cryoDRGN round was used strictly for junk filtering (discarding 4-14% of particles via bad k-means clusters and extreme latent-variable magnitude), followed by CryoSPARC ab initio + refinement and a second cryoDRGN training round on the cleaned stack.
3. Training two rounds of cryoDRGN—the first to purge poorly posed or contaminating particles (typically 4-14% that escape ab initio cleanup) and re-refining poses before the second round—sharply improves latent-space clustering, allowing rare states like tmRNA-SmpB rescue complexes or 100S-like disomes to separate cleanly as distinct UMAP islands.
4. MAVEn (paired with cryoDRGN latent embeddings) quantifies fractional structural occupancy within user-defined 3D masks (built from docked atomic models via ChimeraX `molmap` and `relion_mask_create`) across hundreds to hundreds of thousands of cryoDRGN-generated maps, with binarization via SIREn or inspected thresholds. MAVEn operates in two modes: "on-the-fly" (generating a box-64 volume for every individual particle to gate particles directly by occupancy) and "k-means" (generating 200-1,000 box-128 volumes at k-means centroids for clustering, heatmaps, and dependency graphs).
5. Voxel PCA (vPCA) in MAVEn runs principal component analysis on voxels inside a targeted 3D mask across sampled cryoDRGN volumes (for example, masking 16S rRNA helices h6/h10/h17 to capture 30S body rotation relative to 50S, or masking P-site tRNA to separate open vs closed 30S initiation states), enabling quantitative particle partitioning along bimodal PC distributions.
6. In cryoPRISM (May et al., 2026), combining cryoDRGN + MAVEn uncovered states that standard discrete classification misses: e.g., gating 70S particles on GAC factor occupancy (>0.2) and P/P-tRNA occupancy (>0.35 vs <0.35) isolated 20,147 EF-Tu-enriched particles and 39,563 GAC+/P-tRNA- particles, which after export to CryoSPARC and masked GAC 3D classification yielded the novel EF-G + RaiA hibernating state (21,018 particles, 2.9 Å).
7. Volumes decoded directly from cryoDRGN k-means centroids or vPCA traversals are neural-network reconstructions trained on downsampled (typically 128 px, 3.64 Å/px) stacks without gold-standard half-set separation. They are discovery and particle-selection tools—never final deliverable maps and never suitable targets for atomic model building. Selected particle indices must be exported back to CryoSPARC or RELION at full pixel size (1.06 Å/px) for independent ab initio / gold-standard refinement before modeling.
8. Inspecting latent-variable norm histograms (||z||) flags outlier particles sitting in the long tail of the latent distribution; trimming that tail (typically 1-10% of particles, as cryoPRISM did when filtering 70S from 455,260 -> 451,636 and 30S from 133,631 -> 119,389) cleans latent UMAP structure and removes poorly aligned junk before occupancy gating.

## Part 11: Free 50S and 30S subunits, biogenesis intermediates and disomes

1. Clarified cell lysates contain abundant free 50S large subunits and free 30S small subunits alongside intact 70S ribosomes (in cryoPRISM E. coli lysates, free 50S and free 30S together represented ~40-50% of all clean ribosomal particles; in Souza et al. Appendix Fig. S1, hundreds of thousands of non-70S picks populated the 50S/30S heterogeneous refinement classes).
2. In cryoPRISM (May et al., 2026), analyzing free 30S subunits (~100k-120k particles) with cryoDRGN + MAVEn resolved: (1) maturation/functional states of decoding-center helix h44 (active docked, dislodged, and unresolved), (2) translation initiation factor occupancy (IF1, IF3, and cooperative IF1+IF3 binding), and (3) P-site tRNA-bound 30S initiation complexes split by vPCA into open and closed head conformations.
3. In cryoPRISM (May et al., 2026), analyzing free 50S subunits (~115k-240k particles) with cryoDRGN + MAVEn resolved both sequential late-assembly structural intermediates (classes A1, A2, B1, B2, C1 differing in H68, H89, central protuberance, uL5, and uL16 maturity) and a cooperative network of assembly/silencing factors (RsfS, ObgE, RluD, YjgA in bent and extended conformations), distinguishing mature RsfS-silenced subunits from immature precursors via 23S rRNA 5'/3' processing.
4. Archaeal free 50S and 30S subunits in Haloferax volcanii (harvested at the exponential-to-stationary transition) may harbor archaea-specific ribosome-silencing, anti-association, initiation, or biogenesis factors (such as aIF6/Tif6 on the 50S intersubunit face, aIF1/aIF1A/aIF2/aIF5B on 30S, archaeal Nob1/Rio1/Rio2/Fap7 assembly factors, or AHA/CBS-family proteins on free subunits), as well as immature rRNA conformations analogous to bacterial assembly intermediates.
5. Higher-order ribosome dimers (100S-like disomes) can be detected directly from extra neighboring ribosome density visible in a fraction of 70S cryoDRGN k-means volumes (in cryoPRISM, 17,324 particles selected from two of 50 centroids, re-extracted in a 672-pixel box, cleaned via 2-class ab initio to 6,270 particles, and refined to 4.0 Å, though with strong preferred orientation, cFAR 0.14). In archaea, 30S-30S or 70S-70S dimers could likewise appear as secondary neighboring density in 70S or 30S latent clusters.
6. During initial 6-class Heterogeneous Refinement, free 50S subunits and partially broken 70S particles (with disordered or low-occupancy 30S) can cross-contaminate each other, and free 30S subunits can mix with large non-ribosomal complexes of similar diameter (~170-190 Å). Running iterative multi-class ab initio purification plus a cryoDRGN filtering round on the free 50S and free 30S stacks separately prevents cross-contamination before high-resolution refinement.

## Part 12: Non-ribosomal macromolecular complexes in cell lysates

1. In cryoPRISM (May et al., 2026, SI Fig. S12), mining the "junk" classes from initial ribosomal Heterogeneous Refinement via iterative 2D classification, multi-class ab initio reconstruction, and C1 homogeneous refinement recovered 11,470 particles of the endogenous GroEL chaperonin complex at 3.8 Å resolution (cFAR 0.14 due to preferred top/side orientation on graphene).
2. Abundant large non-ribosomal macromolecular complexes in Haloferax volcanii cell lysates that fall near or slightly below ribosome size include the archaeal group II chaperonin / thermosome (Cct1/Cct2/Cct3 hexadecamer, ~950 kDa, ~160 Å barrel), the 20S proteasome (alpha/beta 28-mer, ~700 kDa, ~150 Å cylinder) and PAN ATPase, RNA polymerase (~400 kDa), S-layer glycoprotein fragments or surface filaments, and large multimeric metabolic enzymes (such as glutamate dehydrogenase or glutamine synthetase).
3. Recovering non-ribosomal complexes from the non-ribosomal ("junk") classes of initial 3D sorting works best via two complementary paths: (1) multi-round 2D classification of the non-ribosomal particle pool looking for sharp, high-contrast symmetric rings/barrels/cylinders (characteristic of thermosome and 20S proteasome top and side views), followed by template re-picking or Topaz training; and (2) targeted Leopard-EM 2D template matching directly on micrographs using homologous or AlphaFold-predicted archaeal thermosome/proteasome templates.
4. Some abundant cellular complexes (such as RNA polymerase or ATP synthase in E. coli cryoPRISM) may not survive lysis/grid conditions or may be present at lower copy numbers than ribosomes. Any putative non-ribosomal complex should be verified in C1 first (confirming clear secondary structure and unbiased sequence match via ModelAngelo against the Hfx. volcanii proteome) before imposing point-group symmetry (e.g., D8/D7 for chaperonins or D7 for the 20S proteasome).
5. Because initial blob picking at 170-250 Å is tuned for ribosomes, a supplementary smaller-diameter picking pass (for example 110-170 Å blob picking on a micrograph subset, or crYOLO/Topaz/Leopard-EM) can test whether compact ~140-160 Å complexes such as the 20S proteasome or thermosome are abundant in the micrographs even if under-represented in the 170-250 Å pool.

## Part 13: Focused refinement, signal subtraction and subunit interfaces

1. Souza et al. (2026) explicitly avoided multibody or isolated 50S/30S focused masking for the AHA-bound 70S states because AHA bridges directly across the intersubunit space (N-terminal 4xCBS contacting 50S, C-terminal HPF domain contacting 30S), so placing a soft mask boundary through the intersubunit cleft risks severing density or introducing masking artifacts at the factor interface.
2. When a mobile domain (such as the 30S head/body swiveling relative to the 50S core, the GTPase-associated center, or a flexible peripheral complex domain) limits local interpretability in a whole-70S map, focused Local Refinement (with pose/shift Gaussian priors, narrow search extents of ~5-10° and ~3-5 Å, and initial low-pass around 6-8 Å) or particle subtraction can sharpen that sub-region substantially—provided the mask boundary does not cut directly through the feature being modeled.
3. Masks for focused refinement, focused 3D classification, or MAVEn occupancy analysis can be generated from docked models in UCSF ChimeraX (`molmap` at 15-20 Å, `volume resample ongrid` onto the target map) and converted to soft binary masks via CryoSPARC Volume Tools or RELION `relion_mask_create` (binarization threshold, dilation, and soft cosine edge padding).
4. Over-fitting in masked local refinement appears as radial streaks, sharp mask-edge shells, or noisy spikes inside the mask alongside a dipped corrected FSC curve. Whenever focused refinement is used to improve a domain (such as the 30S subunit or a bound factor), comparing the local map against the unmasked consensus refinement verifies that new side-chain or nucleotide features are genuine.
5. RELION Multi-Body Refinement (`relion_refine --multibody_masks`) models the 50S, 30S body, and 30S head as independently moving rigid bodies with principal-component motion analysis, offering a clean alternative to individual local refinements when inter-subunit ratcheting or head swivel blurs 30S density in a translating 70S class.

## Part 14: Masks, FSC validation and sharpening

1. Gold-standard FSC (0.143 threshold) between independently refined half-maps should always be reported for both the tight/phase-randomized-corrected mask and the unmasked volume (for example, in Souza et al. Table S1, AHA + E-tRNA reached 2.4 Å tight/corrected and 3.1 Å unmasked; A/A-P/P-tRNA reached 2.8 Å tight/corrected and 4.3 Å unmasked). A large gap or sharp dip in the corrected curve signals an overly tight mask or mask-induced correlation.
2. In CryoSPARC refinements, the auto-tightened FSC mask (`mask_fsc_auto`) should be inspected directly against the unsharpened density map to verify that it encloses the entire complex (including bound factors, tRNAs, or peripheral stalks) without clipping density or wrapping excessive empty solvent.
3. Local Resolution Estimation (CryoSPARC Local Resolution Estimation, `relion_postprocess` / ResMap / blocres) maps resolution across the volume. In 70S ribosomes, the 50S core typically reaches the highest resolution (~2.2-2.5 Å) while the 30S head, peripheral stalks, and partially occupied factors are lower resolution; local resolution determines which regions of a map can support atomic side-chain or ligand modeling.
4. Global Guinier B-factor auto-sharpening (from CryoSPARC or `relion_postprocess`) is driven by the rigid 50S core and frequently over-sharpens and fragments more flexible 30S regions, tRNAs, or bound factors. Inspecting both unsharpened maps and gentler manually sharpened maps (less negative B-factor in CryoSPARC Sharpening Tools or `phenix.auto_sharpen`) preserves continuous backbone and ligand density.
5. Local and deep-learning post-processing tools (DeepEMhancer, EMReady, LocScale, `phenix.resolve_cryo_em`, or CryoSPARC Local Filtering) improve visual contrast across heterogeneous local-resolution zones (such as a 2.3 Å 50S core next to a 3.2 Å bound factor). Because neural post-processors can hallucinate weak features, raw unsharpened half-maps must always remain the primary deliverables and the basis for quantitative Phenix refinement and FSC/CC validation.

## Part 15: Unbiased factor identification, atomic model building and Phenix validation

1. ModelAngelo (v1.0+) performs automated de novo atomic model building in cryo-EM maps better than ~4 Å. It supports two complementary modes used in both Souza et al. (2026) and cryoPRISM (May et al., 2026): sequence-guided building (`model_angelo build` given expected rRNA and r-protein FASTAs) and unbiased sequence-free building (`model_angelo build_no_seq`) whose predicted HMM profiles and amino-acid chains can be searched with HMMER (`model_angelo hmmer_search`) or BLASTP against the full Hfx. volcanii DS2 proteome (`UP000008243`) to identify unknown bound proteins directly from density.
2. Souza et al. (2026) ran ModelAngelo v1.0.12 on their 2.4 Å Hfx. volcanii 70S map providing only rRNA and r-protein sequences while tracing unassigned intersubunit density without sequence constraints; querying the traced sequence against the Hfx. volcanii proteome unambiguously identified HVO_2384 (UniProt D4GWN2, later named AHA), with clear side-chain density confirming the register (Appendix Fig. S2).
3. In cryoPRISM (May et al., 2026), unbiased `model_angelo build_no_seq` followed by HMM search against the full E. coli K12 proteome (UP000000625) similarly identified the GTPase-center density on RaiA-bound idle ribosomes as EF-G, demonstrating how de novo map-to-sequence assignment generalizes to unexpected factor complexes in lysates.
4. For full archaeal ribosome modeling in Souza et al. (2026), AlphaFold2/3 predicted protein models were rigid-body docked into the cryo-EM map in ChimeraX, while rRNAs were initialized from close archaeal homologs (Haloarcula marismortui 23S and 5S rRNAs, PDB 4V9F; Thermococcus celer 16S rRNA, PDB 6TMF), mutated to the Hfx. volcanii DS2 sequence, and iteratively rebuilt before Phenix refinement.
5. Phenix provides real-space refinement (`phenix.real_space_refine`, with secondary-structure, Ramachandran, rotamer, and RNA base-pair/stacking restraints) and comprehensive validation (`phenix.validation_cryoem`, `phenix.mtriage`, `phenix.molprobity`) yielding map–model correlation (`CC_mask`, `CC_box`, `CC_volume`, per-chain CC), model–map FSC (`d_model`, `d_FSC_model`), clashscore, Ramachandran/rotamer outliers, and bond/angle RMSDs.
6. In Souza et al. (2026) Appendix Table S1, the Phenix-refined atomic model of the Hfx. volcanii 70S + AHA + E/E-tRNA state (PDB 12DM, 142,666 non-hydrogen atoms: 6,562 protein residues, 4,266 nucleotides, 2 AMP ligands) achieved map-to-model CC = 0.82, mean Q-score = 0.63, atom inclusion = 0.90, MolProbity score = 1.09, clashscore = 2.98, 98.01% Ramachandran favored (0.00% outliers), 0.04% rotamer outliers, bond RMSD 0.004 Å, angle RMSD 0.600°, and mean B-factors 33.1 Å² (protein), 36.9 Å² (RNA), and 32.3 Å² (AMP ligands).
7. Direct inspection of the 2.4 Å Hfx. volcanii 70S–AHA cryo-EM density revealed two well-ordered AMP nucleotide molecules bound inside the N-terminal 4xCBS tetrad of AHA (at sites analogous to CBS nucleotide-binding sites 1 and 4 of eukaryotic AMPKgamma), illustrating why checking residual difference density within newly identified protein factors at <2.6 Å can uncover small-molecule ligands and regulatory mechanisms.
8. Atomic model building should be gated strictly on map resolution and local density quality: genuinely high-resolution refined reconstructions (for example, <= ~3.5-4.0 Å where alpha-helices, beta-strands, rRNA base pairs, and bulky side chains are unambiguous) warrant full ModelAngelo/docking + Phenix real-space refinement and validation, whereas low-resolution exploratory maps (such as raw cryoDRGN k-means centroids, vPCA volumes, or >5 Å minor classes) should be documented qualitatively and quantitatively without fabricating atomic models.
9. UCSF ChimeraX (run headlessly with `--nogui --offscreen`) supports rigid-body fitting (`fitmap`), simulated difference maps (`molmap` + `volume subtract`) to highlight unassigned factor or ligand density in any resolved state, Q-score calculation (via the MapQ plugin or standalone `mapq`), and publication-quality orthogonal/slab renderings of maps and docked models for diagnostics.
10. Real-space refinement of a full 70S ribosome (~140,000 atoms, ~4,400 RNA nucleotides) in Phenix is substantially heavier than a 140 kDa GPCR and can distort RNA geometry if base-pair and base-stacking restraints are omitted or if B-factors/non-bonded weights are left untuned. Verifying RNA suite outliers, clashscore, and per-chain CC (especially for newly modeled bound factors and ligands) catches local misfits that whole-ribosome average metrics mask.
