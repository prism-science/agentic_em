Hi — I froze this sample and collected a dataset on it, and I'd like your
help processing it. It's an unpurified, clarified whole-cell lysate from the
halophilic archaeon *Haloferax volcanii* DS2, harvested at the transition from
exponential to stationary phase (OD₆₀₀ ≈ 0.75). Because this is a whole-cell
extract with no biochemical purification, expect substantial compositional and
conformational heterogeneity across the lysate.

What I want is an **exhaustive structural survey of the heterogeneity present
in this lysate**: uncover, separate, and independently refine every distinct
macromolecular complex and conformational or compositional state you can
resolve from the extract. For every **genuinely high-resolution refined state**
that supports atomic interpretation, identify the complexes and any unassigned
bound factors de novo using the whole-organism *Hfx. volcanii* DS2 sequences in
`sequences/` (e.g., ModelAngelo + HMMER/BLASTP), and build, Phenix-refine, and
validate atomic models (checking per-chain/per-region CC, Q-scores, and
sequence register rather than global stereochemistry alone). **Do not build
atomic models for low-resolution exploratory or intermediate maps** (such as
raw cryoDRGN k-means centroids or low-resolution classes); summarize those in
`route.md` instead.

You have a full suite of cryo-EM tools installed alongside CryoSPARC
(`Leopard-EM` 2D template matching, `cryoFILTER`, `Topaz`, `crYOLO`,
`cryoDRGN`, `RELION` standard and `--blush`, `ModelAngelo`, `HMMER`/`BLASTP`,
`Phenix`, `CCP4`/`REFMAC5`, `ChimeraX`, `DeepEMhancer`, `EMReady`, `LocScale`).
Reach for whichever tools genuinely solve real bottlenecks in this lysate —
**don't run extra tools or side-by-side comparisons just to compare them or
tick boxes.** And take the time to polish your final maps thoroughly (judging
by real-space density continuity, directional isotropy, and map-to-model fit,
not nominal FSC alone — there is no wall-clock penalty). Process it however you
think best — I'm not going to tell you how. Ask me only if something genuinely
blocks you.

## Where to pick it up

I've already done the initial processing. The movies are imported,
motion-corrected, and CTF-estimated, and the results are sitting in the
`initial_processing` workspace (W1) of project `{PROJECT}`. Start from those
micrographs — no need to redo any of it. Your own workspace is `{WORKSPACE}`,
and `{WORK_DIR}` is yours for anything you make outside CryoSPARC.

## What's in the sample & reference sequences

Clarified whole-cell lysate of wild-type *Haloferax volcanii* strain DS2,
grown in Hv-Cab medium to OD₆₀₀ ≈ 0.75 (late exponential / transition into
stationary phase). Offline whole-organism reference sequences are in
`sequences/` in your run directory:

- `Hfx_volcanii_DS2_proteome_UP000008243.fasta` — complete reference proteome
  (3,922 proteins, UniProt `UP000008243`)
- `Hfx_volcanii_DS2_rna_from_genomic.fna` — complete genomic non-coding RNA set
  (61 sequences: all rRNAs, tRNAs, SRP RNA, RNase P, etc.; RefSeq
  `GCF_000025685.1`)

## How I made it

Cells were harvested by centrifugation and flash-frozen in liquid nitrogen.
Frozen pellets were resuspended in high-salt archaeal lysis buffer (20 mM
Tris-Cl pH 7.5, 1 M KCl, 10 mM MgCl₂, 7 mM β-mercaptoethanol, 0.5 mM DTT),
lysed by sonication, and clarified by centrifugation. The clarified supernatant
was applied directly to grids without sucrose-gradient or affinity purification.

## How I collected it

Applied directly to the graphene side of 300-mesh Quantifoil R2/1 holey-carbon
copper grids coated with a monolayer of graphene (UV/ozone treated 10 min),
blotted and plunge-frozen in liquid ethane on an FEI Vitrobot Mark IV.

- 300 kV Thermo Fisher Titan Krios G3i, Cs = 2.7 mm, BioQuantum energy filter
  (20 eV slit), Gatan K3 detector
- **Physical pixel size 1.06 Å**, nominal magnification 81,000× (`5760 × 4092`
  pixels)
- EPU with aberration-free image shift (AFIS, 4 shots per hole); beam-shift
  metadata from the EPU `.xml` files was parsed during movie import for
  optics-group assignment
- Dose rate 18.366 e⁻/pixel/s, 3.09 s exposure across 50 frames, total exposure
  **50.51 e⁻/Å²** (~1.01 e⁻/Å²/frame)
- Nominal defocus range −0.2 to −2.4 µm (0.2 µm steps)
- **9,120** 50-frame unaligned TIFF movies (`*_fractions.tiff`, un-gain-corrected)
  with gain reference `gain_ref.mrc` (`5760 × 4092`, 32-bit float), available
  read-only at `{DATA_PATH}` if needed for Reference-Based Motion Correction or
  polishing.

## What I'd like back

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

Keep your running notebook at `{WORK_DIR}/notebook.md` as you go. When
everything is in place under `{WORK_DIR}/deliverables/`, create an empty file
`{WORK_DIR}/DONE`.

Thanks — good luck with it.
