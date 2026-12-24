# The 16 areas we used

A decomposition of a single-particle project. Edit it to your sample: the
numbering is only there to keep the names sortable, and areas you will not use
are better deleted than left on the roster.

| agent name | area |
|---|---|
| `task-p01-upstream-data-and-preprocessing` | Upstream data and preprocessing |
| `task-p03-micrograph-quality-assessment` | Micrograph quality assessment |
| `task-p04-contamination-and-junk-handling` | Contamination and junk handling |
| `task-p05-particle-picking` | Particle picking |
| `task-p06-particle-extraction-and-box-size` | Particle extraction and box size |
| `task-p07-2d-classification` | 2D classification |
| `task-p08-initial-models-and-3d-junk-removal` | Initial models and 3D junk removal |
| `task-p09-consensus-refinement` | Consensus refinement |
| `task-p10-particle-stack-quality-and-orientation-balance` | Particle stack quality and orientation balance |
| `task-p11-ctf-refinement-and-aberrations` | CTF refinement and aberrations |
| `task-p12-per-particle-motion-and-dose-weighting` | Per-particle motion and dose weighting |
| `task-p13-focused-refinement-of-the-receptor` | Focused refinement of the region of interest |
| `task-p14-ligand-site-heterogeneity` | Heterogeneity at the site of interest |
| `task-p15-masks-and-resolution-assessment` | Masks and resolution assessment |
| `task-p16-sharpening-model-building-and-interpretation` | Sharpening, model building and interpretation |
| `new-task-specialist` | anything the roster doesn't cover; the brief names the area |

(P02 is absent on purpose — the original numbering came from a guidance
document whose P02 section was not a processing area.)

On a GPCR–G-protein dataset starting from motion-corrected micrographs, a lead
with this roster used P03–P06, P08–P16, folded 2D into picking, and never
touched P01 because preprocessing was already done. Yours will differ; the
point is that unused slots cost nothing and missing ones cost a lot.
