# Ligand-site heterogeneity

- A focused-classification mask that is too small introduces artefacts: density inside the mask that is either completely missing or stronger than the rest of the map.
- cryoDRGN trains a neural network on aligned particles (imported from CryoSPARC or RELION) to learn a continuous latent space of conformations, from which volumes can be sampled; it can be run on a masked or subtracted region. It suits heterogeneity that discrete classification spreads across classes, and needs a GPU and a down-sampled particle stack.
- RELION masked 3D classification without alignment (typically after signal subtraction of everything outside the region) is the classic alternative for focused classification of a ligand site; regularisation parameter T and the number of classes control how finely it separates states.
