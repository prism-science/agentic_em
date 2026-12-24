# Default 15-Specialist Cryo-EM Roster (`arm2mv`)

Giving the orchestrator a **named** 15-area roster drives clean parallel delegation and prevents context overload across multi-day runs. (`scripts/render_project.py` generates one `.agents/agents/<name>.md` file for every entry below, plus `new-task-specialist.md`.)

| Specialist Name | Processing Area |
|---|---|
| `task-p01-upstream-and-qc` | Upstream preprocessing audit & micrograph quality assessment |
| `task-p02-contamination-and-curate` | Micrograph curation, denoising (`cryoFILTER`), & ice/junk removal |
| `task-p03-particle-picking` | Particle picking (CryoSPARC template/blob, `Topaz`, `crYOLO`, `Leopard-EM`) |
| `task-p04-extraction-and-2d` | Particle extraction, duplicate removal, & 2D classification |
| `task-p05-ab-initio-and-3d-clean` | Ab initio reconstruction & multi-round 3D heterogeneous cleaning |
| `task-p06-consensus-refinement` | Consensus 3D refinement (`NU-refinement` & `RELION` standard / `--blush`) |
| `task-p07-orientation-and-stack-qc` | Particle stack diagnostics, orientation isotropy (`cFAR`/`SCF`/`3DFSC`), & rebalancing |
| `task-p08-ctf-and-optics` | Beam-image-shift optics grouping, Global & Local CTF refinement |
| `task-p09-motion-and-polishing` | Per-particle motion correction (`RBMC` / Bayesian polishing) & unbinning |
| `task-p10-focused-refinement` | Signal subtraction & focused/local refinement of flexible or ligand regions |
| `task-p11-3d-heterogeneity` | 3D heterogeneity analysis (`3DVA`, `class_3D`, `cryoDRGN`, RELION 3D class) & reproducibility controls |
| `task-p12-masks-and-fsc` | Soft mask design, handedness verification, gold-standard FSC, & local resolution |
| `task-p13-sharpening-and-viz` | Post-processing (`phenix.auto_sharpen`, `EMReady`, `LocScale`, `DeepEMhancer`) & headless ChimeraX inspection |
| `task-p14-de-novo-id` | Unbiased *de novo* factor/complex identification (`ModelAngelo`, `HMMER`, `BLASTP`) |
| `task-p15-modeling-and-validation` | Atomic model building, `Phenix` real-space refinement, & per-region register validation |
| `new-task-specialist` | Overflow specialist for any specialized area not covered above (area named in brief) |
