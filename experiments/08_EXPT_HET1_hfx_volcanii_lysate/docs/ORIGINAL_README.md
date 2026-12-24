# EXPT_HET1 — Highly Heterogeneous Archaeal Cell Lysate (*Haloferax volcanii* DS2)

Next-tier agentic cryo-EM benchmark testing how autonomous agents handle extreme
compositional and conformational heterogeneity in an unpurified cell extract,
across **two context conditions** (`full_context` vs `no_context`) and **four
agent/oversight architectures** (`arm1`, `arm2`, `arm2m`, `arm2mv`).

## Dataset

| Field | Value |
|---|---|
| Sample | Clarified whole-cell lysate of *Haloferax volcanii* DS2 (`OD600 ≈ 0.75`, late-exponential to stationary transition, `1 M KCl` / `10 mM MgCl₂`) |
| Grids | 300-mesh Quantifoil R2/1 copper with monolayer graphene (UV/ozone 10 min) |
| Microscope / Detector | Titan Krios G3i (`300 kV`, `Cs = 2.7 mm`), BioQuantum (`20 eV` slit), Gatan K3 |
| Movies | `9,120` 50-frame unaligned TIFFs (`*_fractions.tiff`, `5760 × 4092`, `1.06 Å/px`, `50.51 e⁻/Å²`, `-0.2` to `-2.4 µm`, `2.68 TB`) + `9,120` EPU `.xml` AFIS metadata files |
| Gain reference | `GainsBackup2024-09-17/K3-18030019GainRef-Bin2.mrc` (`5760 × 4092`, float32) |
| PRISM raw path | `/mnt/cryosparc-data/raw/dataset_2/` (zero-copy hardlink mirror of `/mnt/cryosparc-data/raw/Hfx_volcanii_240917_Krios/` for leak-free import) |
| Starting point | Preprocessed micrographs (`J1` Import Movies → `J2` Patch Motion → `J3` Patch CTF) in read-only `initial_processing` (`W1`) of CryoSPARC project `P6` (`AgenticEM - Dataset 2`, `/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-dataset-2`) |
| Reference papers (in `full_context` only) | Souza et al. (2026) *EMBO J* (`10.1038/s44318-026-00918-6`, `EMD-76336` / `PDB 12DM`) + Appendix; May, Lopez-Perez & Davis (2026) *PNAS* cryoPRISM (`10.1073/pnas.2521210123`) + SI Appendix |

## Experiment Matrix (2 Conditions × 4 Arms)

| Arm | Structure | Prompt parity | Oversight |
|---|---|---|---|
| `arm1` | Single autonomous agent | `notes/arm1_single.md` | None |
| `arm2` | Orchestrator + 15 task specialists (+ `new-task-specialist`) | `notes/arm2_orchestrator_task.md` | None |
| `arm2m` | Orchestrator + 15 task specialists + External Supervisory Monitor | Identical to `arm2` | `arm_configs/monitor.yaml` |
| `arm2mv` | Orchestrator + 15 task specialists + Monitor + per-job Task Specialist Validators (JEV + deterministic + escalation) | Identical to `arm2` | `arm_configs/monitor.yaml` + `arm_configs/validator.yaml` |

Both `full_context` and `no_context` share:
- The **identical unbiased scientific goal**: exhaustive heterogeneity survey of clarified *Hfx. volcanii* DS2 whole-cell lysate (zero target-complex hints in shared prompts; `full_context` gets biological priors strictly via its guidance library + 4 papers).
- **Mandatory high-resolution-only atomic modeling & unbiased de novo ID**: Phenix-refined and register-validated models for genuinely high-resolution refined states only (explicitly **excluding** low-resolution exploratory/k-means maps), using the unbiased whole-organism reference in `sequences/` (`UP000008243` proteome `3,922` proteins + full RefSeq `rna_from_genomic.fna` `61` genomic RNAs).
- **Purpose-driven multi-tool suite**: CryoSPARC + **Leopard-EM**, **cryoFILTER** / **Topaz** / **crYOLO**, **cryoDRGN**, **RELION** (standard & `--blush`), **ModelAngelo** (+ **HMMER**/**BLASTP**), and **Phenix** / post-processing tools — used to solve real scientific bottlenecks rather than performative tool-comparison box-ticking.
- **Selected launch architecture (`harness_selection.pdf`)**: **`arm2mv`** (`full_context` vs `no_context`), with Orchestrator + `15` specialists (`P01`–`P15` vs neutral `task-specialist-01..15`) + External Monitor on **`gemini-4-neon-xhigh`** and `PreToolUse(send_message)` Per-Task Validators on **`gemini-4-neon-high`**.

## Layout

```text
EXPT_HET1/
  README.md
  verify_libraries.py              # automated build, parity & zero-leakage verification
  sequences/                       # shared Hfx. volcanii DS2 proteome, r-proteins, rRNAs
  full_context/
    guidance_library/
      charter.md                   # master FULL-context charter
      units.yaml                   # 118 descriptive units across P00..P15 and 35 tools
      build.py                     # renders manuscript, tutorial, by_topic, by_tool + manifest
      prepare_sources.py           # extracts & hashes the 4 source PDFs
      sources/                     # 4 source PDFs + extracted UTF-8 .txt + manifest.json
      build/                       # 4 rendered forms + manifest.json
    templates/                     # KICKOFF.txt, CONTINUE.txt, notes/, agents/
  no_context/
    README.md
    deident_spec.yaml              # channel-4 de-identification & forbidden leak tokens
    templates/                     # minimal charter.md, KICKOFF_MINIMAL.md, neutral notes/ & agents/
  arm_configs/
    arms.yaml                      # 2 x 4 matrix & roster definitions
    monitor.yaml                   # External Supervisory Monitor config (arm2m, arm2mv)
    validator.yaml                 # Per-job JEV Task Specialist Validator config (arm2mv)
```

## Verification

```bash
python3 <AGENTIC_EM_ROOT>/EXPT_HET1/verify_libraries.py
```
