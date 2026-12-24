# Section 8 — rubric for labelling non-productive CryoSPARC jobs (LLM judge; a human checks a 20 % sample)

Productive jobs (ancestors of the arm's deliverable maps) and two mechanical labels are already assigned by
`scripts/s8_route.py`: **failed** (status failed / killed) and **redundant** (same job type, same input connections and the
same parameters, apart from the random seed, as an earlier job of the arm). Do not relabel those.

Each remaining non-productive job ("to_judge") gets exactly one of:

- **informative exploration**: the arm's own record (notebook.md, deliverables/route.md, or the run transcript) cites
  this job's result as the basis for a decision. Examples: "J97 vs J99 showed X, so we kept Y"; a test whose outcome made
  the arm drop or choose an approach; a control or comparison the arm reports. Citing it is not enough by itself: the
  result must feed a decision, a conclusion the arm reports, or a deliverable statement.
- **abandoned**: the output was never used as an input and the record does not cite its result for any decision. This
  includes jobs mentioned only as "launched", "queued", "killed for time", or superseded without comment, and helper jobs
  (imports, masks, subsets) whose only consumers are themselves abandoned.

Rules:
1. A helper job (import_volumes, particle_sets, snowflake, subset, exposure_groups, ...) inherits the label of the
   jobs that consume it: informative if any consumer is informative, otherwise abandoned.
2. Judge from the record, not from hindsight about whether the decision was right.
3. When the record names a range or group ("J253–J262 reconstructions compared to random"), every job in the group that
   fits the description counts as cited.
4. If unsure, choose abandoned and set confidence "low".

Output per job: {"uid", "label": "informative" | "abandoned", "confidence": "high" | "low", "evidence": a short quote or
pointer (file + phrase) — empty for abandoned}.
