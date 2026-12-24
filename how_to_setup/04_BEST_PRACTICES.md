# Best Practices & Pitfalls Learned (Experiments 1 → 8)

[← Back to Setup Guide](README.md)

These are the highest-leverage lessons distilled from 19+ autonomous multi-day cryo-EM runs (also see [`docs/future_extra_runs_design_notes.md`](../docs/future_extra_runs_design_notes.md)). All of them are already baked into our `templates/` and `config/monitor.yaml`.

---

## 1. Never Rank Maps on Nominal FSC Alone
- **Tight masks inflate nominal resolution while hurting real quality:** In `EXPT_1` Section A, maps with the sharpest `mtriage` numbers often carried the *worst* real-space ligand Q-scores.
- **Windowed local-resolution maps pin unmeasurable voxels at Nyquist:** Always check whether a map is binned near its Nyquist limit (unbin to physical pixel size once approaching `~2.5–2.8 Å`).
- **What works:** Require specialists and validators to judge reconstructions jointly by:
  1. Real-space density continuity and side-chain/ligand clarity in unsharpened / mild B-factor maps,
  2. Directional isotropy (`cFAR` / `SCF` / `3DFSC`),
  3. Map-to-model metrics (`Q-score`, per-residue `CC_mask`, `EMRinger`), and
  4. Visual orthoslice / ChimeraX renders.

## 2. Always Check Handedness Before Delivery
- Unmonitored runs delivered mirrored (left-handed) maps **~33% of the time** (`EXPT_1 arm1`, `EXPT_1_AG arm2`).
- Enabling the External Monitor + Per-Task Validators dropped mirrored deliveries to **0%** across all monitored runs (`EXPT_MON`, `EXPT_MON_VAL`, `EXPT_HET1`).
- Keep explicit handedness checks (checking α-helix right-handedness and/or checking both hands during atomic modeling) in both the brief and the validator rubric.

## 3. Don't Turn External Tools Into a Performative Checklist
- In `EXPT_MON_wExplicitAdds`, mandating 5 external tool categories as a strict checklist caused **checklist satisficing**: the team finished 10 h early and skipped RBMC, orientation rebalancing, and full-stack tight-prior local refinement just to tick downstream boxes (`−0.062` peptide Q).
- **What works (`EXPT_HET1` rule):** Make external tools **purpose-driven**, not box-ticking. Instruct the team (and the monitor/validator!) to reach for external tools when solving a real bottleneck:
  - **`RELION 5.1+ --blush`** for severe orientation anisotropy / streaking or weak regions (gave **3.4–10× cFAR rescues** on endogenous Thermosome and Free 30S in `EXPT_HET1`). *Important:* Always compare CryoSPARC, RELION standard, and RELION `--blush` on matched particle stacks, and **do not discard RELION just because its conservative FSC is ~0.1 Å higher than CryoSPARC** — check real-space density!
  - **`Topaz` / `crYOLO` / `cryoFILTER`** for unbiased picking of rare, low-contrast, or unknown complexes (zero-template `Topaz` unlocked a novel `~550 kDa D3` archaeal cage in blind `EXPT_HET1`).
  - **`cryoDRGN`** for continuous dynamics and `<1%` subpopulations where discrete `class_3D` collapses (unlocked `<1%` 3-tRNA ribosomes and native colliding disomes in `EXPT_HET1`).
  - **`Leopard-EM` (2DTM)** to diagnose physical preferred orientation / air-water or graphene adsorption directly in raw micrographs.
  - **`ModelAngelo` + `HMMER`/`BLASTP`** for unbiased proteome-wide *de novo* protein/RNA identification on genuinely high-resolution maps (`≤ ~3.5–4.0 Å` isotropic).

## 4. Guard Against Focused `class_3D` Overfitting
- In `EXPT_1` and `EXPT_1_AG`, alignment-free focused `class_3D` inside a small ligand pocket produced `15–18×` RMS difference peaks **even when the mask was shifted into pure empty solvent**.
- Before claiming discrete conformational or ligand-binding states, require:
  1. Random-seed / split-half reproducibility (`ARI` / class-map correlation across independent halves),
  2. A negative control (shifted mask or null split), and
  3. Real-space density differences exceeding half-map noise.

## 5. Gate Atomic Modeling Strictly to High-Resolution Maps & Audit Register Per-Region
- **High-resolution-only modeling:** Never build atomic models into low-resolution exploratory/k-means maps or severely Z-streaked maps (`NO-GO` gating saved hours and avoided hallucinated structures on anisotropic Thermosome and `D3` cage maps in `EXPT_HET1`).
- **Audit per-chain and per-region register:** Clean global MolProbity (`< 1.2`) can hide a `1–6` residue register slip in a single helix (`TM6` in `e2x`), a short bound peptide, or fragmented RNA chains (`A2`/`B2` in `het1_fc_rep1`). Require per-chain `CC_mask`/Q-score checks, bulky aromatic/disulfide landmarks, clean 1:1 chain bookkeeping, and proper cofactor/ion (`Zn²⁺`, `Mg²⁺`, `AMP`) placement.

## 6. Operational Hygiene for Multi-Day Runs
- **Named specialist roster > blank roster:** Always pre-name the ~15 cryo-EM areas in `ORG.md`.
- **Keep `notebook.md` live:** Never wait until the end; it is the sole durable state across compactions and restarts.
- **No underscores in worker hostnames:** OpenMPI (`relion_refine_mpi`) fails if the container/pod hostname contains `_` — use hyphens (`pod-my-run`).
- **Stage neural weights offline:** If your worker sandbox has `--unshare-net`, pre-stage `RELION --blush`, `ModelAngelo`, `DeepEMhancer`, `EMReady`, and `crYOLO` weights in a read-only tools directory and test them offline in Step 2.
- **Keep the lead inline-media budget guard enabled** (`emgw-hook`): prevents large ChimeraX PNG inspections from hitting CLI gRPC payload limits on long runs.
