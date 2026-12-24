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
