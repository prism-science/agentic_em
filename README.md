# Agentic Cryo-EM (`agentic_EM`)

**Autonomous multi-agent cryo-EM data processing, evaluation, and harness-design experiments** (Davis Lab / PRISM collaboration).

This repository serves as a **human-readable research log, code archive, and reproducible reference** tracking how autonomous coding/reasoning agents process real, multi-terabyte cryo-EM datasets from motion-corrected micrographs to high-resolution maps, heterogeneity analyses, and atomic models — and how **team architecture**, **domain guidance libraries**, **foundation models**, **external supervisory monitors**, and **per-task validators** affect scientific quality and reliability.

> **Want to run our best harness on your own cryo-EM data?** Go straight to **[`how_to_setup/`](how_to_setup/README.md)** for the drop-in **`arm2mv`** setup guide (Lead + 15 Task Specialists + External Supervisory Monitor + Per-Task Validators), ready-to-use templates, `render_project.py`, and the sanitized runtime bundle.

> **Statistical note:** Experiments 1–7 and `EXPT_HET1` `rep1` are controlled **`n = 1` per-cell screens** on shared, uniform ground-truth evaluation rulers (zero drift on published control maps across every evaluation). Where single-replicate stochasticity matters, we state it explicitly alongside mechanistic evidence.

---

## Visual Summary Across All Experiments

### Part 1 — EMPIAR-10853 Benchmark Progression (Experiments 1 → 7)

All 15 autonomous runs on **EMPIAR-10853** (12,299 movies; GPCR MRGPRX2–cortistatin-14–Gq–scFv16; published benchmark `EMD-24896` / `PDB 7S8L`, refined peptide Q = **`0.623`**, consensus FSC = **`2.47 Å`**) scored on the identical Phenix 2.3 / Pintilie Q-score / Section A FSC ruler:

![EMPIAR-10853 Benchmark Progression](docs/figs/empiar10853_progression.png)

### Harness & Model Selection Trajectory (Leading into Dataset 2)

Empirical ablation supporting the final production harness (**`arm2mv`**: Orchestrator + 15 Task Specialists + External Monitor + Per-Task Validators, paired with `gemini-4-neon-xhigh`):

![Harness Selection Summary](docs/figs/harness_selection.png)

---

## Chronological Research Log (Experiments 1 → 8)

Read down the table to follow the exact experimental progression — click any experiment name for its 1-page summary, inline figures, deep-dive evaluation sections, agents' own processing notebooks/routes, and exact harness code.

| # | Experiment | Dataset | Independent Variable | Headline Finding |
|---|---|---|---|---|
| **1** | **[EXPT_1 — Team Structures](experiments/01_EXPT_1_team_structures/README.md)** | EMPIAR-10853 (GPCR) | **Agent architecture**: Single Agent (`arm1`) vs Orchestrator + 16 Task Specialists (`arm2`) vs Orchestrator + 30 Job Experts (`arm3`) · Claude Opus 5.5 · Guidance Library **ON** | **All 3 arms beat published `EMD-24896`** on local refined peptide Q (`0.653 / 0.656 / 0.711` vs `0.623`). `arm3` achieved the single best local peptide Q (**`0.711`**) and the only real structural heterogeneity finding (~15° continuous TMD twist, passing 6/7 pre-registered tests). `arm1` was fastest/cheapest (`29 h / 47 GPU-h / $29`), but delivered a mirrored hand. |
| **2** | **[EXPT_2 — Removing Guidance](experiments/02_EXPT_2_no_guidance/README.md)** | EMPIAR-10853 *(de-identified)* | **Guidance Library OFF** (same 3 arms, same Claude Opus 5.5 model, strict de-identification & zero web access) | **Every arm got worse across every map metric**: consensus FSC dropped `0.43–0.72 Å` (`2.77–3.09 Å` vs `2.34–2.44 Å`), final particle counts halved, Rosenthal–Henderson B-factors worsened `1.6–3.5×`, and **0/3** heterogeneity claims survived reproducibility testing. `arm2` degraded least and was the sole arm beating published local peptide Q (`0.658`). |
| **3** | **[EXPT_1_AG — Antigravity / Gemini Screen](experiments/03_EXPT_1_AG_gemini_screen/README.md)** | EMPIAR-10853 (GPCR) | **Platform + Model swap**: Antigravity CLI (`agy 1.5.25`) + `gemini-4-neon-high` vs `EXPT_1` (Claude Opus 5.5) · Library **ON** | **Swept `EXPT_1` 3–0** on consensus FSC (`2.30–2.36` vs `2.34–2.44 Å`), B-factor (`86–92` vs `94–119 Å²`), CryoSPARC GPU-hours (`-18%`), and wall-clock time (`25–48 h`), lifting all 3 arms above published peptide Q on both consensus (`0.659–0.672`) and local (`0.680–0.691`) maps. Shared two failure modes: 1 mirrored hand (`arm2`) and pocket `class_3D` overfitting artifacts (0/3 claims validated). |
| **4** | **[EXPT_MON — External Supervisory Monitor](experiments/04_EXPT_MON_external_monitor/README.md)** | EMPIAR-10853 (Lib ON & OFF) | **External read-only Supervisory Monitor** (`arm2m`) running concurrently on Library ON (`e1_arm2m`) and Library OFF (`e2_arm2m`) | **Eliminated mirrored-hand defects (`0` mirrored)** and cut Library-ON active time by `7.9 h` (`35.0 h`). `e1_arm2m` achieved all-time best consensus (`2.21 Å` mtriage, `0.744` receptor Q, `SCF 0.897`, `3.31` local EMRinger). Remarkably, Library-OFF **`e2_arm2m`** reached **`0.707`** local refined peptide Q (highest of any `agy` run) with a rigorous 4-way proof of a single binding state. |
| **5** | **[EXPT_MON_wExplicitAdds — Modeling & Multi-Tool Mandate](experiments/05_EXPT_MON_explicit_adds/README.md)** | EMPIAR-10853 *(de-identified)* | Added **mandatory offline de novo atomic modeling (Phenix)** + **5-stage external multi-tool exploration** (`e2x_rep1`, Library OFF + Monitor) | Completed fastest (`29.7 h`, `34.4 GPU-h`), benchmarked all 5/5 external tool stages (Topaz, crYOLO, cryoFILTER, cryoDRGN, RELION, Phenix, EMReady/LocScale), and built template-free de novo models nailing **6/7 GPCR TM helices (`0.21–0.50 Å` median error)** and `Gα α5` (`0.30 Å` RMSD) — but revealed **checklist satisficing** (stopped polishing early at `0.645` local Q; `TM6` and `-1` peptide register slips). |
| **6** | **[EXPT_MON_VAL — Per-Task-Agent Validators](experiments/06_EXPT_MON_VAL_task_validators/README.md)** | EMPIAR-10853 *(de-identified)* | Controlled ablation adding **Per-Task-Agent Validators** (`arm2vm`, `e2xv_rep1`, `PreToolUse(send_message)` deterministic + LLM gate) on top of `e2x_rep1` | **29 specialist handoffs validated, 2 flaws caught & fixed in revision, 0 escalations.** Lifted local refined peptide Q **`0.645 → 0.683`** (`+0.038`), consensus Q **`0.552 → 0.634`** (`+0.082`), focused MRGPRX2 in-register accuracy **`74.1% → 81.0%`** (`0.34 Å` TM med err), and `Gγ2` **`0% → 73.1%`** (still missed short cortistatin-14 peptide register). |
| **7** | **[EXPT_1_AG_MODELCMP — Model Screen (Neon XHigh vs Carbon High)](experiments/07_EXPT_1_AG_MODELCMP_neon_vs_carbon/README.md)** | EMPIAR-10853 (GPCR) | Head-to-head pre-`EXPT_HET1` model screen on `arm2` Library ON: **`gemini-4-neon-xhigh`** vs **`gemini-4-carbon-high`** | Both delivered right-handed `2.30–2.31 Å` consensus maps; **`gemini-4-neon-xhigh`** decisively beat `carbon-high` on local refined peptide Q (**`0.696`** vs `0.660`), local `mtriage` (`2.44` vs `2.48 Å`), fixed peptide Q (`0.614` vs `0.571`), and local EMRinger (`3.07` vs `2.14`) — selecting **`neon-xhigh` + `arm2mv`** for `EXPT_HET1`. |
| **8** | **[EXPT_HET1 — Whole-Cell Archaeal Lysate](experiments/08_EXPT_HET1_hfx_volcanii_lysate/README.md)** | *Haloferax volcanii* DS2 cell extract (`9,120` movies) | **Extreme compositional & conformational heterogeneity**: `full_context` vs completely blind `no_context` (`rep1` unsteered `arm2` evaluated; `rep2` full `arm2mv` in progress) | **Both `full_context` (`2.395 Å`) and blind `no_context` (`2.405 Å`) beat published `EMD-76336` (`2.537 Å`)** and modeled **6/6** Souza et al. (2026) 70S states (blind `nc` rediscovered `AHA`/`HVO_2384` + `2×AMP` to **`0.21 Å`** median Cα). Complementary novel discoveries: `fc` found **`70S·aEF2`**, **native collided translating disomes**, and 7-state Free 30S; `nc` discovered **`Sdo1 (aSBDS)`** on Free 50S, a **brand-new `~550 kDa D3` hollow archaeal cage** (via zero-template Topaz), and `Leopard-EM` 2DTM face-on Thermosome proof. `RELION --blush` delivered massive `3.4–10×` isotropy gains in both arms. |

---

## Five Core Lessons Learned

1. **Domain context matters hugely — unless external oversight closes the gap:** Stripping the guidance library in `EXPT_2` degraded every arm by `0.4–0.7 Å`, yet adding an independent read-only External Monitor (`e2_arm2m`) recovered primary-endpoint peptide clarity all the way to **`0.707`** *without* the guidance library, and blind `EXPT_HET1` (`no_context`) outperformed the published ribosome map and made novel discoveries (`Sdo1`, `D3` cage) that `full_context` missed.
2. **Oversight prevents silent catastrophic defects:** Unmonitored runs suffered a `~33%` mirrored-hand delivery rate (`EXPT_1 arm1`, `EXPT_1_AG arm2`) and unverified claims. Adding the External Monitor eliminated mirrored deliveries (`0/4` across `EXPT_MON`/`EXPT_MON_VAL`), and adding Per-Task Validators (`EXPT_MON_VAL`) measurably lifted both map Q-score (`+0.038`) and de novo model register accuracy (`+6.9%` on GPCR, `+73%` on `Gγ2`).
3. **Nominal FSC alone lies — always evaluate real-space density & pre-registered controls:** Tight masks inflate nominal FSC while degrading real-space peptide Q (`EXPT_1` Section A); alignment-free focused `class_3D` on a small ligand pocket generated `15–18×` RMS noise differences even inside empty solvent (`EXPT_1_AG` Section 6); and `RELION --blush` frequently gave huge real-space isotropy rescues despite more conservative nominal FSCs (`EXPT_HET1`, [design notes](docs/future_extra_runs_design_notes.md)).
4. **Watch out for checklist satisficing:** Giving agents a long mandatory tool + modeling checklist without explicit map-polishing priority (`EXPT_MON_wExplicitAdds`) caused them to stop polishing consensus maps earlier to finish downstream boxes faster.
5. **Multi-tool ecosystems unlock real biology:** Unbiased `Topaz` unlocked the novel `D3` archaeal cage; `cryoDRGN` unlocked `<1%` 3-tRNA ribosomes and native translating disomes; `Leopard-EM` proved physical graphene face-on adsorption; and `RELION 5.1.1 --blush` rescued severely anisotropic endogenous Thermosome and Free 30S reconstructions.

---

## Repository Guide

| Path | What's Inside |
|---|---|
| [`experiments/01_…` → `08_…`](experiments/) | Per-experiment 1-page `README.md`, curated evaluation reports (`eval/`), figures (`eval/figs/`), master score tables (`.tsv`/`.json`), agents' own deliverables (`agent_deliverables/<run>/{README,route,notebook}.md`), guidance libraries, and the exact harness & evaluation code snapshot for each experiment. |
| [`how_to_setup/`](how_to_setup/README.md) | **Start here to run the best-ranked harness (`arm2mv`) on your own data.** Step-by-step setup docs, an agent hand-off setup guide, `project.example.json` + `render_project.py`, `monitor.yaml`, and the sanitized `arm2mv` gateway/monitor/validator runtime & hooks. |
| [`how_to_wTaskAgents/`](how_to_wTaskAgents/README.md) | Earlier standalone Claude Code guide for plain `arm2` (Lead + Task Specialists without External Monitor or Per-Task Validators), plus a starter cryo-EM knowledge library. |
| [`oversight/`](oversight/PLAN.md) | Reusable Claude Code hooks + JEV/LLM Per-Task Validator & External Monitor architecture (`PLAN.md`, Python package, and `pytest` suite). |
| [`scripts/`](scripts/) | Unified automated evaluation pipeline (`scripts/auto_eval/`) and dataset download/transfer helpers. |
| [`docs/`](docs/) | Cross-experiment design notes ([`future_extra_runs_design_notes.md`](docs/future_extra_runs_design_notes.md)) and reproducible master summary figure scripts ([`docs/figs/scripts/`](docs/figs/scripts/)). |

---

## Data, Licensing & Privacy Note

- **Large binary data excluded:** Raw cryo-EM movies (~6.3 TB across EMPIAR-10853 and *Hfx. volcanii* lysate), `.mrc`/`.ccp4` density volumes, `.tar` archives, raw transcripts, and pinned CLI/CryoSPARC/Phenix installers are excluded from git. Public datasets can be retrieved from EMPIAR (`EMPIAR-10853`) and EMDB/PDB (`EMD-24896` / `7S8L`; `EMD-76336` / `12DM`).
- **Copyrighted publications excluded:** Published paper PDFs and full-text paper extractions used in `full_context` guidance libraries (`Cao et al. 2021`, `Souza et al. 2026`, `May et al. 2026`) are **not redistributed** here; only bibliographic citations, checksums (`sources/manifest.json`), and original authored knowledge units (`units.yaml`, `charter.md`) are included.
- **Sanitized configs:** Internal cluster hostnames, local workstation paths, and operator emails have been sanitized to placeholders (`*.example.org`, `<AGENTIC_EM_ROOT>`, `<user>`) for public release.
