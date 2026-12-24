# Full-guidance library — EXPT_HET1 (*Haloferax volcanii* DS2 clarified cell lysate)

Reference knowledge for an agent that processes this highly heterogeneous archaeal
cell lysate dataset **autonomously**. The guidance tells the agent what is known
about the sample and dataset, what the companion cryoPRISM methodology demonstrates
about structural heterogeneity in cellular extracts, what Souza et al. (2026) did
and observed on this dataset, and what external tools exist (`Leopard-EM` 2D
template matching, `cryoDRGN`/`MAVEn`, `cryoFILTER`, `RELION`, `Topaz`, `crYOLO`,
`ModelAngelo`, `Phenix`, `ChimeraX`). It does not prescribe steps.

The knowledge is rendered in four forms (`manuscript`, `tutorial`, `by_topic`,
`by_tool`). Every agent in the `full_context` condition receives all four forms
plus the verbatim extracted source texts (`sources/`) as one reference library;
the arms (`arm1`, `arm2`, `arm2m`, `arm2mv`) differ only in agent/oversight
structure.

## Files

- `sources/` — the four source PDFs (Souza et al. 2026 preprint + EMBO J Appendix;
  May et al. 2026 PNAS cryoPRISM + SI Appendix) and their verbatim page-numbered
  UTF-8 text extractions (`prepare_sources.py` -> `sources/manifest.json`).
- `charter.md` — objective, mandatory high-resolution atomic modeling & factor
  identification rules (explicitly excluding low-resolution exploratory/k-means
  maps), mandatory multi-tool exploration (including `Leopard-EM`, `cryoDRGN`,
  `RELION`, `cryoFILTER`/`Topaz`/`crYOLO`, `ModelAngelo`, `Phenix`), strict access
  limits, and deliverables. **Identical in every arm** (SHA-256 recorded in
  `build/manifest.json`).
- `units.yaml` — 118 atomic knowledge units (~6,824 words) across 16 topics
  (`P00` overview + 15 processing problem areas `P01`–`P15`) and 35 tools, in
  strictly descriptive (non-imperative) voice.
- `build.py` — renders the four forms and fails if any form drops or duplicates a
  unit, if the charter differs across forms, or if any unit starts with an
  imperative verb.
- `build/` — the four rendered forms (`manuscript/`, `tutorial/`, `by_topic/`,
  `by_tool/`) plus `manifest.json`.

## Context-removal / ablation support

Each unit is tagged with a `kind`: `context`, `principle`, `reference`,
`rationale`, `diagnostic`, `pitfall`, `tool`, `observation`, `finding`,
`literature`. Running:

```bash
python3 build.py --exclude-kinds observation,finding,literature --out build_prior_only
```

removes dataset-specific outcomes and discoveries identically across all four
forms while retaining the cryoPRISM heterogeneity prior and multi-tool knowledge.
For the full **NO-context** condition (zero library, neutral task-specialist slots,
de-identified paths), see `../../no_context/`.
