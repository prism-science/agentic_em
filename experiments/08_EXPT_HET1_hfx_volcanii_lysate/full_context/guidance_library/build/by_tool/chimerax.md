# ChimeraX

- Masks for focused refinement, focused 3D classification, or MAVEn occupancy analysis can be generated from docked models in UCSF ChimeraX (`molmap` at 15-20 Å, `volume resample ongrid` onto the target map) and converted to soft binary masks via CryoSPARC Volume Tools or RELION `relion_mask_create` (binarization threshold, dilation, and soft cosine edge padding).
- UCSF ChimeraX (run headlessly with `--nogui --offscreen`) supports rigid-body fitting (`fitmap`), simulated difference maps (`molmap` + `volume subtract`) to highlight unassigned factor or ligand density in any resolved state, Q-score calculation (via the MapQ plugin or standalone `mapq`), and publication-quality orthogonal/slab renderings of maps and docked models for diagnostics.
