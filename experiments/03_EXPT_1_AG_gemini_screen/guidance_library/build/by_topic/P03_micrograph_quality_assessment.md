# Micrograph quality assessment

- Poor micrographs (non-vitreous or contaminated ice, excessive motion, ice too thick or too thin) contribute few useful particles and many junk picks. Excluding them from motion and CTF statistics before picking is usually cheaper than removing their particles later by classification.
- The case study excluded micrographs with CTF fit resolution worse than 3.5 Å, average intensity above 70, or relative ice thickness above 1.042, using CryoSPARC Manually Curate Exposures.
- Good curation thresholds come from looking at the distribution of every available statistic for outlier populations, and from browsing thumbnails, power spectra and CTF fits of micrographs on both sides of each threshold. Defocus, astigmatism and full-frame motion distance can also be useful criteria in other datasets.
- A minority of micrographs contain strong vertical line artefacts, probably from imperfect gain correction on a few images; these have weaker Thon rings and were removed by the average-intensity threshold in the case study.
- This is a clean dataset: with the case study's thresholds about 11,573 of 12,299 micrographs were kept.
