# Future "Extra" Runs — Prompt, Validator & Harness Design Notes

**Recorded:** 2026-12-14 (lessons from `EXPT_MON`, `EXPT_MON_wExplicitAdds` [`e2x_rep1`], and pre-launch design of `EXPT_MON_VAL`).  
**Scope:** Strictly for *future* experimental arms/runs — do **not** modify any completed or currently running experiment (`EXPT_1`, `EXPT_2`, `EXPT_1_AG`, `EXPT_MON`, `EXPT_MON_wExplicitAdds`, `EXPT_MON_VAL`).

---

## 1. FSC Is Not the End-All Metric of Map Quality
In future `GEMINI.md` / `TOOLS.md` prompts and Per-Task Validator rubrics, explicitly instruct agents that **nominal FSC alone must not dictate keep/drop decisions**:
- Always judge reconstructions jointly by:
  1. **Real-space density continuity & completeness** (unbroken backbone traces, loop connectivity, and resolved density in weaker/flexible/ligand regions).
  2. **Protein-like density & low noise** (clean side-chain definition, minimal background/micelle noise, no over-sharpening speckling or clipping).
  3. **Directional isotropy** (`SCF` / `cFAR` / `3DFSC`), not a single spherically averaged FSC number.
  4. **Real-space map-to-model metrics** (`Q-score`, per-chain/per-residue `CC_mask`, `EMRinger`) and **visual orthoslice / ChimeraX inspection** of key regions (receptor/ligand/interface).
- Never trust an ultra-tight atomic-model mask FSC in isolation (e.g., `e2x_rep1` saw `2.59 Å` inside a tight pocket mask despite anisotropic `SCF = 0.828` density and a `-1` peptide register slip).

---

## 2. RELION Benchmarking: Always Test Both Without & With Blush + Fair Real-Space Comparison
- **RELION's conservative FSC:** Explicitly note that **RELION frequently reports a more conservative nominal FSC than CryoSPARC while producing cleaner, more continuous, better-regularized maps**. Agents must **not** drop RELION purely because its nominal FSC is `~0.1 Å` higher than CryoSPARC without inspecting real-space density continuity, side-chain clarity, and map-to-model fit (`Q-score` / `CC` / `EMRinger`).
- **Always test BOTH without Blush AND with Blush (`--blush`):** Every future RELION 3D refinement benchmark (global and/or focused) should explicitly compare:
  1. **CryoSPARC** (NU-refinement / Local refinement),
  2. **RELION standard** (without Blush regularization), and
  3. **RELION + Blush regularization** (`--blush`),
  on **strictly matched particle stacks and matched modes** (Global vs Global, Focused vs Focused).
- **Scale promising RELION runs to the full stack:** If RELION (standard or Blush) shows equal or better real-space pocket/backbone quality on a 500k benchmark subset, run it on the full particle stack rather than stopping at the subset pilot.
- **Pre-launch infra checklist for future runs:**
  - Verify **offline Blush model weights** are staged inside `/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/` (since worker pods have zero network egress via `bwrap --unshare-net`) and confirm `relion_refine --blush` runs cleanly offline in `test_*`.
  - Use **hyphenated hostnames** (e.g., `--hostname "pod-${RUN//_/-}"` in `agent-exec`) instead of underscores (`pod-e2x_rep1`), which caused OpenMPI to reject `relion_refine_mpi` in `e2x_rep1`.

---

## 3. Avoid Checklist Satisficing on Map Quality
- Because `e2x_rep1` had a long mandatory external-tool + modeling checklist (and monitor notes emphasizing turnaround across all 5 tool stages), it finished 10 h *faster* (`29.7 h` vs `39.7 h` for `e2_arm2m`) with `37%` fewer CryoSPARC GPU-hours (`34.4` vs `54.3`) and stopped iterating on the map once consensus hit `2.79 Å` (skipping RBMC, orientation rebalancing, and full-stack zero-bleed subtracted tight-prior local refinement).
- In future prompts and External Monitor instructions, explicitly emphasize: **there is no hard wall-clock penalty for thorough map polishing** — do not trade away upstream particle isotropy (e.g., adequate box size like `320 px`, strong top/tilted view recovery, orientation rebalancing), per-particle motion correction (RBMC / Bayesian polishing), or full-stack subtracted tight-prior local refinement just to check off downstream tools faster.

---

## 4. Atomic Modeling & Register Verification
- Keep enforcing per-chain and per-region real-space validation (`CC_mask`, per-residue `Q-score`, landmark checks on aromatics/disulfides/loops) rather than accepting models on global Clashscore/MolProbity alone — specifically auditing any lower-CC helices, loops, or bound peptides/ligands where a 1–6 residue register slip can hide behind clean stereochemistry.
