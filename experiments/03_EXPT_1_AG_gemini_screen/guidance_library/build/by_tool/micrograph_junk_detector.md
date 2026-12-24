# Micrograph Junk Detector

- CryoSPARC Micrograph Junk Detector (new in v4.7) segments extrinsic ice junk (ethane contaminants, ice crystals), crystalline ice, and carbon or gold support on micrographs. Given particle picks, it rejects those within a set distance of detected junk.
- The case study ran Micrograph Junk Detector on the denoised micrographs, then used it again to reject both blob picks and template picks within 30 Å of detected junk.
- The right rejection distance from junk depends on the kind of junk, the particle size and the extraction box size; larger particles and larger boxes call for a larger distance.
- Junk detection on this dataset finds junk on almost every micrograph, overwhelmingly extrinsic ice junk, but covering only a small fraction of the area (under 4%).
