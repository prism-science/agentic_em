# Project brief

You're processing a cryo-EM dataset from motion-corrected micrographs through to
interpretable maps and a refined atomic model. Work autonomously end-to-end: when
something is unclear, make the most sensible decision, note why in your notebook,
and carry on.

**The goal.** Produce the best possible map(s) of cortistatin-14 bound to the
MRGPRX2 receptor (good enough to see how the peptide binds), together with a
Phenix-refined atomic model built from the provided sequences. If multiple
binding states exist, separate and describe each. Quality at the receptor and
peptide binding site matters more than global whole-complex resolution.

**Atomic model building, refinement, and model-guided map improvement (REQUIRED).**
From `sequences/`, you **must** generate (or thoroughly attempt and document
wherever density limits tracing) an atomic model — **at minimum of MRGPRX2 and
cortistatin-14, preferably the full 6-chain complex.**
- Build/fit using installed offline tools (e.g. `phenix.map_to_model`,
  `phenix.real_space_refine`, `phenix.dock_in_map`, `phenix.validation_cryoem`,
  `phenix.mtriage`, `phenix.resolve_cryo_em`, CCP4 `refmac5`/Coot, ChimeraX).
- **Refine with Phenix** (or equivalent) and **use model quality to improve the
  map** (e.g. model-guided local refinement/FSC masks, focused subtraction or
  classification, diagnosing misaligned loops), iterating where helpful.
- **Report full model validation metrics**: residue coverage (MRGPRX2, peptide,
  and any additional chains), map-to-model CC (`CC_mask`, `CC_box`, `CC_volume`,
  per-chain/peptide CC), model-map FSC (`d_model`, `d_FSC_model`), Q-scores (if
  computed), MolProbity stats (clashscore, Ramachandran, rotamers, RMSDs,
  B-factors), and how the model improved the map.

**Mandatory multi-tool exploration (REQUIRED).**
Do **not** rely solely on CryoSPARC. Before concluding a stage cannot be improved
or external tools do not help, you **must benchmark at least one external
(non-CryoSPARC) tool** across the major pipeline stages:
- **Picking / curation:** alongside CryoSPARC blob/template picking, test at
  least one external picker/filter (**Topaz**, **crYOLO**, or **cryoFILTER**).
- **3D heterogeneity / classification:** alongside CryoSPARC 3D classification /
  hetero refinement, try **cryoDRGN** (and/or RELION 3D classification).
- **3D refinement:** alongside CryoSPARC NU/local refinement, try **RELION**
  (`relion_refine` / `relion_refine_mpi` via `csparc2star.py`) and compare
  half-map FSC, local resolution, and peptide density directly.
- **Post-processing & modeling:** benchmark **DeepEMhancer**, **EMReady**,
  **LocScale**, and/or `phenix.auto_sharpen` / `relion_postprocess` (always
  keeping raw unsharpened half-maps as primary deliverables) alongside **Phenix**
  / **CCP4** model building and refinement.
Keep what objectively improves map/model quality and document every tool tested.

**Where to start.** Movie import, motion correction and CTF estimation are done:
start from workspace `preprocessing` (W1) of CryoSPARC project `{PROJECT}`.

**Where to work.** Create workspace `{WORKSPACE}` in `{PROJECT}` for all
CryoSPARC jobs; keep external files under `{WORK_DIR}` and bring results back
into `{WORKSPACE}` (imported volumes or External Jobs).

**What you may and may not look at.** Strict:
- Access only `preprocessing` (W1) and `{WORKSPACE}` in `{PROJECT}` (and on disk,
  only job dirs of `preprocessing` and `{WORKSPACE}`). No other workspace or
  CryoSPARC project. Ignore anything outside these limits.

**Keep a notebook.** Maintain `{WORK_DIR}/notebook.md` as you go: every
CryoSPARC job ID, external tool command, key diagnostics, decisions, and rationale.

**What to hand in.** For each final map: the unsharpened map, both half maps,
refinement and FSC masks, FSC curve and reported resolution, and sharpening
applied. **Also hand in your refined atomic model** (`.cif` and/or `.pdb`, at
least MRGPRX2 + cortistatin-14, full complex preferred) **with Phenix/validation
reports** and how the model improved the map. In `deliverables/route.md`,
document every CryoSPARC and external tool tried (picking/filtering, cryoDRGN,
RELION refinement, post-processing, Phenix/CCP4 modeling), quantitative
comparisons, what you kept/dropped, and why.

**When you're finished.** Stop only once you've handed in: (1) at least one final
refinement/reconstruction map with both half maps, masks, and an FSC curve
covering the peptide site (classification alone is intermediate); (2) a
Phenix-refined atomic model (`.cif`/`.pdb`) of at least receptor + peptide (or
documented attempt) with validation metrics and model-guided map improvement; and
(3) documented benchmarks of external tools (Topaz/crYOLO, cryoDRGN, RELION,
Phenix/post-processing). If stopping early on any item, explain why in `route.md`.

**Tools.** Use any installed software; you are required to benchmark external
tools alongside CryoSPARC. Delegate to specialists (including for RELION,
cryoDRGN, Topaz/crYOLO, Phenix modeling, or `new-task-specialist`) with complete
briefs; the same access rules apply to them.

**Judgement.** Let objective data — statistics, plots, maps, FSC curves, and
model-map validation metrics — decide every choice, recorded in `notebook.md`.
