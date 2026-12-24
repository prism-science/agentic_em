# Remove Duplicate Particles

- CryoSPARC Remove Duplicate Particles eliminates overlapping picks created when multiple pickers (blob, template, Topaz, crYOLO, Leopard-EM) are pooled or when re-centering shifts neighboring picks onto the same ribosome. A minimum separation distance around ~100-150 Å for 70S ribosomes (or ~0.5x particle diameter for smaller species) prevents half-map contamination from duplicate copies of the same physical particle.
