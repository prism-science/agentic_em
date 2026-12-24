# Local Refinement

- Over-fitting in local refinement shows up as radial spikes, plates or streaks of density that do not belong to the structure. These are worth checking for in every local refinement map.
- Persistent radial artefacts in local refinement can come from a poorly curated particle stack, from refining a very small masked region, or from detergent micelle inside the mask. Remedies include a different mask, narrower searches, tighter Gaussian priors and a lower maximum alignment resolution, accepting a lower reported resolution for an artefact-free map.
