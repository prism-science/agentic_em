# Sharpening, model building and interpretation

- Map quality in the region of interest matters more than the resolution number. At about 2.8 Å, well-defined side chains, some backbone carbonyl density and possibly ordered waters in soluble regions are expected; sharpened maps should show features consistent with the reported resolution.
- Local or model-based sharpening (for example LocScale, or deep-learning post-processing such as DeepEMhancer or EMReady) is an alternative to a single global B-factor when the ligand site and the core differ in resolution. Deep learning post-processing can also introduce density that is not supported by the data, so comparison with unsharpened and half maps is prudent.
- Phenix real-space refinement fits an atomic model, including a modelled peptide, into a map; Phenix also provides map–model validation (map–model FSC, model geometry).
- The sample's biology and chemistry (for example additives such as reducing agents) help decide whether an unexpected density feature is real or an artefact.
