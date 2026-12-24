# EXPT_1_AG — Section 2: Fixed-Model Map-Model Agreement (Q-Score, cctbx, EMRinger)

Supplementary check using deposited `7S8L` rigid-fitted at `3 Å` into each unsharpened half-map mean `(h1+h2)/2` on its native grid (`scripts/s2_fit_q.py`, `scripts/s2_cctbx.py`, `scripts/s2_emringer.py`; `arm2` z-flipped). Because deposited `7S8L` was built into `EMD-24896`, this fixed-model test inherently favours the published map; the primary endpoint using each map's own Phenix-refined model is reported in `out/section2_rsr.md`.

## Fixed-Model Summary (`out/s2_fit_q.json`, `out/s2_cctbx.json`, `out/s2_emringer.json`)

| Map | Set | Q Receptor (`R`) | **Q Peptide (`A`)** | **Q Contact SC** | Q Gα / Gβ / Gγ / scFv16 | `CC_mask` | `d_FSC_model` 0.5 (Å) | `d_FSC_model` 0.143 (Å) | EMRinger |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| Published `EMD-24896` | consensus | 0.672 | 0.617 | 0.649 | 0.766 / 0.814 / 0.758 / 0.810 | 0.858 | 2.74 | 2.26 | **4.58** |
| `arm1` `J899` | consensus | 0.689 | 0.658 | 0.764 | 0.765 / 0.800 / 0.741 / 0.788 | **0.859** | 2.65 | 2.30 | 4.19 |
| `arm2` `J1034` (z-flip) | consensus | **0.694** | 0.665 | 0.765 | 0.776 / 0.810 / 0.746 / 0.806 | 0.858 | **2.55** | **2.09** | 4.09 |
| **`arm3` `J1039`** | consensus | 0.692 | **0.676** | **0.776** | 0.775 / 0.810 / 0.743 / 0.806 | **0.859** | **2.55** | 2.10 | 4.30 |
| Published `EMD-24896` | local (`/R+/A`) | 0.674 | 0.620 | 0.642 | — | 0.775 | 3.37 | 2.61 | 2.63 |
| `arm1` `J924` | local (`/R+/A`) | 0.732 | 0.627 | 0.771 | — | **0.835** | 2.87 | 2.36 | 2.70 |
| `arm2` `J1038` (z-flip) | local (`/R+/A`) | **0.740** | **0.633** | 0.774 | — | 0.826 | 2.81 | 2.32 | 2.23 |
| **`arm3` `J1047`** | local (`/R+/A`) | 0.737 | 0.621 | **0.776** | — | 0.831 | **2.76** | **2.27** | **2.78** |

- **Even on the fixed deposited model**, all three `EXPT_1_AG` arms beat `EMD-24896` on consensus peptide Q (`0.658–0.676` vs `0.617`), contact side-chain Q (`0.764–0.776` vs `0.649`), receptor Q (`0.689–0.694` vs `0.672`), and `d_FSC_model_05` (`2.55–2.65 Å` vs `2.74 Å`), and jump dramatically in local refinement (`Q_receptor`: `0.732–0.740` vs `0.674`; `d_FSC_model_05`: `2.76–2.87 Å` vs `3.37 Å`; `CC_mask`: `0.826–0.835` vs `0.775`).
- `arm3` leads fixed-model consensus peptide Q (`0.676`), contact side-chain Q (`0.776` in both consensus & local), local `d_FSC_model_05` (`2.76 Å`), and local EMRinger (`2.78`, beating published `2.63`).
