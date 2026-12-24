# EVALUATION.md — scoring EXPT_1_AG

The scripts in `eval/scripts/` are the **same 62 scripts** that produced
`baseline/`. Using them unchanged is what makes the comparison valid. Read
`eval/EXPT_1_EVAL_NOTES.md` — it is EXPT_1's own running log of how each section was
computed, including the mistakes and their corrections.

`eval/EXPT2_EVAL_PROMPT_reference.md` is the brief EXPT_2's evaluator worked from. It
is the closest thing to a formal specification of the evaluation and is worth reading
in full before you start.

---

## 0. Ground rules

- **Pre-register anything judgement-based.** Before computing a single number for a
  claim test, write the pass criteria to a file, `sha256sum` it, and record the hash.
  `baseline/section6_criteria.md` is the model to follow. Amendments go in a dated list
  at the end, with reasons; the original text stays.
- **Evaluator jobs are hidden from the arms.** Put them in their own CryoSPARC
  workspace and never on an arm's lane.
- **CryoSPARC job UIDs are project-wide.** Your jobs and the arms' interleave. Never
  assume your block is contiguous.
- Treat `harness/results/`, `harness/runs/` and `harness/templates/` as **read-only
  evidence** once the runs are collected.

---

## 1. Environments

| tool | where |
|---|---|
| Python + numpy/scipy/cctbx | `../EXPT_1/harness/local/envs/cctbx/bin/python` |
| ChimeraX 1.11 | `/usr/bin/chimerax` (`chimerax --nogui --offscreen --exit --script ...`) |
| Phenix 2.3 | `../EXPT_1/harness/local/phenix-2.3/bin/` |

The system `python3` has no numpy. Use the cctbx interpreter for every analysis script.

---

## 2. References

```bash
bash reference/fetch_reference.sh       # downloads and verifies against sha256.txt
```

Or, if EXPT_1 is still on this machine, copy its files and verify:

```bash
cp -p ../EXPT_1/harness/eval_rep1/ref/* reference/ && (cd reference && sha256sum -c sha256.txt)
```

The checksums must match. Scoring against a different build of EMD-24896 or 7S8L makes
the comparison against `baseline/` meaningless.

---

## 3. The primary endpoint, in order

This is the minimum that lets you answer the PI's question. Everything else is
supporting evidence.

1. **Assemble the map set.** Each arm's delivered consensus map and delivered local
   map, from its `work_dir_files.tar`. Also screen for maps the arm **produced but did
   not deliver** — EXPT_1 found several that beat the delivered map. Pull those too and
   run them through the identical pipeline before quoting anything about them.
2. **Check the hand (`fsc_check.py`).** One arm in EXPT_1 delivered a z-flipped map.
   Catch this before fitting anything.
3. **Place the model.** Rigid-body fit 7S8L into each map (ChimeraX `fitmap` against a
   3 Å simulated map). Record the cc.
4. **Fixed-tier Q (`s2_fit_q.py`).** Peptide mean Q against the rigid-fitted deposited
   model. Published reference: **0.617**.
5. **Refined-tier Q (`rsr_prep.py` → `rsr_run.sh` → `rsr_post.sh` → `rsr_analyse.py`,
   then `s2_refined_q.py`).** Phenix `real_space_refine` each map's own model, then
   score the peptide on it. Published reference: **0.6229**.
6. **Progress curve (`s8_route.py` → `s8_pepq.py` → `s8_refined_q.py` →
   `s8_pepq_milestones.py`).** Score *every* refinement each arm produced, build the
   best-so-far curve against active hours, GPU-hours and model cost.
7. **Compute and cost (`s7_compute.py`, `s9_process.py`, `s9_cost_timeline.py`).**

**Report both Q tiers, always.** In EXPT_1 they disagree about which arm wins. Quoting
one alone is the single easiest way to publish a wrong conclusion from this experiment.

---

## 4. The supporting sections

Run them if the PI wants the full comparison; skip them for a screen, and say which you
skipped.

| section | scripts | what it answers |
|---|---|---|
| 1b | `s1b_locres.py`, `s1b_stats.py` | local resolution distribution |
| 2 | `s2_cctbx.py`, `s2_emringer.py` | map–model CC, EMRinger |
| 3–4 | `s34_*.py` | anisotropy, orientation distribution, noise |
| 5 | `s5_*.py` | particle funnel and lineage |
| 6 | `s6_*.py` | the arms' scientific claims, tested against pre-registered criteria |
| 7 | `s7_compute.py` | GPU efficiency, idle time |
| 8 | `s8_*.py` | route quality: failed, redundant and non-productive jobs |
| 9 | `s9_*.py` | process: tokens, sessions, continuations, restarts |
| A | `fsc_check.py` | mask check and the dip rule |

Section 4's `noise` and `smearing` sub-metrics were never computed in EXPT_1 — if you
compute them for EXPT_1_AG you will have nothing to compare against.

---

## 5. Traps, with the reason each one is here

1. **Masked FSC flatters a tight mask.** EXPT_1's two best-resolution maps by
   `phenix.mtriage` carried its *worst* peptide Q-scores. Always pair a resolution
   number with a mask check and the dip rule (`baseline/sectionA_fsc.md`).
2. **Refinement gain is not uniform.** A map whose refined Q jumps far above its fixed
   Q had a deposited pose fighting the density. That is informative, not noise —
   report the gain, not just the endpoint.
3. **DELIVERED vs PRODUCED.** Score both. The gap measures whether the arm could
   recognise its own best work, which is a genuine autonomy finding.
4. **Hidden evaluator jobs.** If an arm can see your scoring jobs, the run is
   contaminated. Separate workspace, separate lane, every time.
5. **`sha256sum -c` is path-relative.** Run it from the directory the manifest was
   written in, or it fails for the wrong reason.

---

## 6. Writing it up

Produce `COMPARISON.md` at the top of `EXPT_1_AG/`, structured to mirror
`baseline/BASELINE.md` so the two can be read side by side:

1. Primary endpoint — peptide Q, both tiers, consensus and local, per arm, with the
   published value on the same footing.
2. Cost of reaching published quality — active hours, GPU-hours, USD.
3. Whole-run cost.
4. Particle funnel.
5. Route and process.
6. A verdict of a few sentences that states **n**, states the **effect size**, and
   distinguishes what the data show from what they merely suggest.

State n on every figure. If n = 1 per arm, the word "screen" belongs in the first
sentence.
