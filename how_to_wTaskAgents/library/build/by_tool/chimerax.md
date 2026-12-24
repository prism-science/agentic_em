# ChimeraX

- A model-based mask can be made in UCSF ChimeraX: fit the model into the map; simulate a low-resolution map of the chosen chains with `molmap #X/<chains> <resolution>`; resample it onto the map grid with `volume resample #Y ongrid #Z`; note the threshold that covers the density of interest; save. CryoSPARC can then import it (Import 3D Volumes) and turn it into a soft mask with Volume Tools (threshold, dilation, soft padding).
