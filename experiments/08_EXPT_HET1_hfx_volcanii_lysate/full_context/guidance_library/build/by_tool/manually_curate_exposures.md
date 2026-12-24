# Manually Curate Exposures

- Souza et al. (2026) curated micrographs in CryoSPARC based on CTF fit resolution, defocus range, defocus tilt, relative ice thickness, and total in-frame motion, retaining 8,844 of 9,140 exposures (96.8%).
- Key micrograph quality diagnostics include CTF fit resolution (typically better than ~4-5 Å on well-behaved Krios K3 data), average defocus within the targeted -0.2 to -2.4 um range, low astigmatism, low defocus tilt (indicating flat grids), moderate relative ice thickness, and absence of crystalline ice rings (~3.67 Å) or severe drift.
- On graphene-coated Quantifoil grids, occasional foil holes lack intact graphene, contain multilayer graphene folds, or show dense lysate aggregates/salt precipitates. Micrographs with broken graphene or thick aggregates often show poor CTF fit resolution or anomalous relative ice thickness and contribute disproportionate false picks if not excluded.
