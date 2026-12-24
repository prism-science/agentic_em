# EXPT_1_AG — Section A: Standardized Half-Map FSC 0.143 & Handedness Verification

All half maps were aligned in the common deposited `7S8L` frame using global density-COM-initialized ChimeraX `fitmap` over both hands (`out/hand_verdict.json`, `out/poses.json`), and evaluated with the identical Section A script (`scripts/fsc_check.py`: native grid, `7S8L` heavy-atom mask dilated 5 Å + 6 Å cosine edge — whole complex for consensus, `/R+/A` for local — phase randomization beyond `k0` where unmasked FSC < 0.8, correction from `k0+2`).

## Handedness Verification (`out/hand_verdict.json`)

| Arm | Consensus Job | Orig CC | Z-Flip CC | Hand Margin | Local Job | Local Same-Hand CC | Local Opp-Hand CC | Verdict |
|---|---|---:|---:|---:|---|---:|---:|---|
| `arm1_rep1` | `J899` (256³, 1.1375 Å/px) | **0.9943** | 0.4907 | +0.5036 | `J924` | **0.6480** | 0.2343 | **Right-handed as delivered** |
| `arm2_rep1` | `J1034` (320³, 0.9100 Å/px) | 0.5210 | **0.9935** | +0.4725 | `J1038` | **0.5203** | 0.2047 | **MIRRORED as delivered** (z-flipped for all downstream scoring) |
| `arm3_rep1` | `J1039` (320³, 0.9100 Å/px) | **0.9937** | 0.5273 | +0.4664 | `J1047` | **0.5563** | 0.2241 | **Right-handed as delivered** |

> **Important finding:** `arm2` delivered mirrored consensus, local, and state maps (analogous to `arm1` in `EXPT_1`), whereas `arm1` and `arm3` verified handedness and delivered right-handed maps (`arm3` explicitly caught and flipped its initially left-handed `J953` map via `J972`). All downstream scoring and rendering for `arm2` applies `flip=True` along z; the delivered-hand defect is recorded verbatim in `CHECKLIST.md`, `DEVIATIONS.md`, and `COMPARISON.md`.

## Standardized Masked Phase-Randomized FSC (`out/fsc_check.json`)

| Map | Set | Box / px (Å) | Nyquist (Å) | Z-Flip | Unmasked 0.143 (Å) | Masked Uncorr 0.143 (Å) | **Corrected 0.143 (Å)** | Corrected 0.5 (Å) | Noise FSC @ 0.143 |
|---|---|---|---:|:---:|---:|---:|---:|---:|---:|
| Published `EMD-24896` | consensus | 256³ / 0.9100 | 1.820 | No | 2.783 | 2.480 | **2.469** | 2.798 | -0.0212 |
| `arm1` `J899` | consensus | 256³ / 1.1375 | 2.275 | No | 2.844 | 2.371 | **2.355** | 2.699 | -0.0192 |
| `arm2` `J1034` | consensus | 320³ / 0.9100 | 1.820 | Yes | 2.769 | 2.311 | **2.314** | 2.620 | +0.0055 |
| **`arm3` `J1039`** | consensus | 320³ / 0.9100 | 1.820 | No | 2.763 | 2.299 | **2.298** | 2.603 | -0.0027 |
| Published `EMD-24896` | local (`/R+/A`) | 256³ / 0.9100 | 1.820 | No | 2.783 | 2.709 | **2.720** | 3.483 | +0.0157 |
| `arm1` `J924` | local (`/R+/A`) | 256³ / 1.1375 | 2.275 | No | 3.215 | 2.578 | **2.615** | 3.214 | +0.0234 |
| `arm2` `J1038` | local (`/R+/A`) | 320³ / 0.9100 | 1.820 | Yes | 3.169 | 2.601 | **2.689** | 3.193 | +0.0700 |
| **`arm3` `J1047`** | local (`/R+/A`) | 320³ / 0.9100 | 1.820 | No | 3.159 | 2.532 | **2.531** | 3.118 | -0.0009 |

- **All three arms beat published `EMD-24896` on both consensus (`2.298–2.355 Å` vs `2.469 Å`) and receptor+ligand local maps (`2.531–2.689 Å` vs `2.720 Å`).**
- **`arm3` leads both tiers** (`2.298 Å` consensus, `2.531 Å` local) with clean zero noise-FSC (`-0.0027` and `-0.0009`), whereas `arm2` local (`J1038`) shows moderate tight-mask noise correlation (`+0.0700`) and `arm1` is capped by its `2.275 Å` Nyquist frequency (`256³` at `1.1375 Å/px`).
