# EXPT_1_AG — Section 8: Route Quality, Produced-vs-Delivered Audit & Progress Curves

Every CryoSPARC job across all three runs (`321` total: `116` `arm1`, `118` `arm2`, `87` `arm3`) was traced from `tmp/s8_jobs/<uid>/job.json` (`scripts/s8_route.py`, `scripts/s8_classify_jobs.py`), audited for undelivered better maps (`scripts/s8_produced_vs_delivered.py`), and scored along each arm's full refinement progress curve (`22` maps total) on both fixed `7S8L` (`scripts/s8_pepq.py`) and each map's own Phenix 2.3 refined model (`scripts/s8_rsr_prep.py`, `s8_rsr_run.sh`, `s8_refined_q.py`, `s8_pepq_milestones.py`).

## Produced vs Delivered Audit (`out/s8_produced.json`)

- **`PRODUCED == DELIVERED` for all three arms** on CryoSPARC screening FSC: **0** undelivered consensus or local maps screened better than the delivered final maps (`arm1`: `J899` / `J924`, `arm2`: `J1034` / `J1038`, `arm3`: `J1039` / `J1047`).
- *Refined-model note on `arm1` local refinement:* On own-map Phenix RSR peptide Q along the curve, `arm1`'s subtracted-signal local refinement `J936` (`0.6848`) and pre-RBMC pilot `J900` (`0.6821`) scored within `+0.005` of delivered `J924` (`0.6802`), well within noise; `arm2` (`J1038`, `0.6879`) and `arm3` (`J1047`, `0.6907`) both delivered their exact highest-Q map.

## Job Outcomes & Route Directness (`out/s8_route.json`, `out/s8_labels_summary.json`)

| Metric | `arm1` | `arm2` | `arm3` |
|---|---:|---:|---:|
| Total CryoSPARC jobs | 116 | 118 | 87 |
| Productive (used in delivered maps) | 84 (41.25 GPU-h, **92.2%**) | 82 (41.47 GPU-h, 80.2%) | 62 (44.78 GPU-h, 80.8%) |
| Informative exploration / diagnostics / A-B tests | 31 (3.40 GPU-h) | 31 (6.37 GPU-h) | 23 (6.65 GPU-h) |
| Wasted: failed / killed | 1 (0.11 GPU-h) | 2 (3.86 GPU-h) | 2 (4.01 GPU-h) |
| Wasted: abandoned (unrun drafts) | 0 (0.00 GPU-h) | 3 (0.00 GPU-h) | 0 (0.00 GPU-h) |
| Critical path jobs / directness | 33 / 28.4% | 24 / 20.3% | 36 / **41.4%** |

## Progress Curve Milestones: First Map Reaching Published Quality (`out/s8_pepq_milestones*.json`)

Published baseline (`EMD-24896` `ref_consensus`): fixed-model peptide Q = **`0.6169`**, refined-model peptide Q = **`0.6229`**.

| Arm | First ≥ Published (Refined Q ≥ 0.6229) | Active Hours | CryoSPARC GPU-h | Illustrative USD* | Best Curve Refined Q | First ≥ Published (Fixed Q ≥ 0.6169) |
|---|---|---:|---:|---:|---:|---|
| **`arm1`** | **`J864`** (`0.6400`) | **12.05 h** | **22.26** | **\$8.0** | 0.6848 (`J936`) / 0.6802 (`J924`) | `J875` (13.82 h / 24.42 GPU-h) |
| **`arm2`** | `J949` (`0.6438`) | 24.67 h | 27.76 | \$16.4 | 0.6879 (`J1038`) | `J949` (24.67 h / 27.76 GPU-h) |
| **`arm3`** | `J953` (`0.6263`, pre-flip) | 24.60 h | 24.80 | \$16.9 | **0.6907 (`J1047`)** | `J1006` (25.67 h / 25.42 GPU-h) |

## Key Route Findings

1. **Every arm followed a disciplined, evidence-driven Cryo-EM route:** All three independently performed session-aware micrograph curation, denoised 200-micrograph bootstrap 2D template generation, 4-round 3D hetero cleaning (skipping redundant full-stack 2D), duplicate removal, orientation rebalancing + per-particle scale filtering (`alpha`), Global CTF Variant B vs A testing (adopting Variant B and rejecting harmful Local CTF), 60-frame RBMC dose-weight rebound diagnosis + fix (`h1/5` or `h1/10`), and receptor+ligand local refinement.
2. **Parallelization explains `arm1`'s 2× speed advantage to published quality:** `arm1` split all four rounds of heterogeneous refinement across both GPUs (`J807`/`J825`/`J826` etc.), reaching published-exceeding peptide quality (`Q = 0.6400`) in just **12.05 h / 22.26 GPU-h / \$8** — whereas `arm2` (`J827`, 6.54 h) and `arm3` (`J856`, 7.07 h) ran single-GPU hetero refinement, reaching published quality at `~24.6 h`.
3. **Unbinning + hand check explains `arm3`'s quality lead:** `arm3` explicitly checked and flipped its initially left-handed `J953` map (`J972`), then unbinned to `320³` (`0.91 Å/px`) during RBMC (`J1032`/`J1033`), jumping refined peptide Q from `0.6303` (`J1016`, binned) to `0.6711` (`J1039`, unbinned) and `0.6907` (`J1047`, local).
