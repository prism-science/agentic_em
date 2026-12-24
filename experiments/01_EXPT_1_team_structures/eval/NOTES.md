# EXPT_1 rep1 — quality evaluation (started 2026-11-26)

Everything runs locally on the arms' collected half maps; nothing on PRISM or CryoSPARC was touched.
The scripts run in ChimeraX 1.11.1's Python (numpy/scipy) and live in `scripts/`; results are in `out/`.

## Reference
- PDB **7S8L** / **EMD-24896** (Cao et al. 2021; MRGPRX2–Gq–cortistatin-14; 2.45 Å; 0.91 Å/px; author contour 0.13).
  Downloaded 2026-11-26 from RCSB and EMDB into `ref/`.
- 7S8L models only **6 of 14** peptide residues (chain A, K3–K8 "KNFFWK"). Phe5 is truncated; there is no disulfide or
  ring. "Peptide" metrics therefore cover this core only.
- The model is used **as deposited**. It is only rigid-placed into each map, using the receptor (chain R) for the final
  placement; the peptide is never fitted.

## Placement (`out/poses.json`, `out/arm1_axis_flip.json`)
| map | method | fit score (correlation, /R at 3–4 Å) |
|---|---|---|
| arm2 J264, arm3 J265 | whole complex, global search, then local refinement of /R | 0.83 / 0.84 (next-best whole-complex pose 0.52 / 0.48) |
| arm2 J285 | from the J264 pose, local refinement of /R (moved 0.24 Å: same frame) | 0.82 |
| arm1 J203 + pools | **mirrored map (z flip)**, axis-constrained exhaustive search in J203 × arm1's own TMD mask J199 | **0.86 mirrored; best 0.46 as delivered** |

### arm1's maps have the wrong hand
- As delivered, no placement of the receptor fits: random search, map-to-map search, backbone-overlap search and
  axis-constrained search all failed.
- Mirrored, the receptor fits at 0.86, and the TM-core backbone Q is 0.75–0.76, the highest of all maps.
- arm1's notebook never checks the hand. arm2 and arm3 don't either; their maps have the correct hand by chance
  (CryoSPARC ab initio picks the hand at random).
- Consequences: arm1's map quality is excellent but every map it handed in is mirror-imaged. Any peptide model or
  pose description built in its maps would be inverted. Comparisons between the pools are unaffected, since all are in
  the same hand.
- To see it: `chimerax/check_arm1_hand.cxc`.

## Metrics (`scripts/metrics.py`, table in `out/metrics_table.md`)
Inputs are the half maps; the full map is (h1+h2)/2 with no sharpening or filtering, treated identically for every map.

- **Q-score**: Pintilie 2020 method, re-implemented (0–2 Å shells, σ 0.6 Å, 8 points per shell). It is reported for the
  peptide, the pocket (receptor residues within 5 Å of the peptide) and TM-core backbone.
- **Masked FSC**: receptor+peptide soft mask (5 Å dilation + 6 Å cosine edge), phase-randomisation corrected (Chen 2013;
  corrected from 2 shells past the randomisation start, as in RELION). Masks smaller than this give unreliable
  corrected FSCs (mask-induced correlation dominates), so the site itself is judged by Q and density.
- **Density level**: 4 Å low-passed full map, mean at peptide (or pocket) atoms / mean at TM-core backbone atoms.
  This is an occupancy proxy.

## Open
1. Test arm1's three states: between-pool vs within-pool differences at the site; the decisive test needs new CryoSPARC
   jobs (PI approval).
2. Decide whether to extend the peptide model beyond 7S8L's 6-residue core.
3. Blinded ChimeraX sessions for the PI: maps on one grid, matched contour, random codes.

## 2026-11-27: arm3 local refinement J288
arm3 did run local refinements (J170/J286 over-fitted and were killed; J195 and J288 completed) but dropped them because the
peptide site was no better than the consensus J265. J288 (TMD + peptide mask, final RBMC stack) was copied read-only from PRISM
(sha256 verified) to maps/arm3/J288/. Same frame and hand as J265 (CC 0.96 vs 0.06 mirrored), so J265's placement is used.
Metrics: FSC rec+pep 2.54 A, Q peptide 0.601, Q pocket 0.627, Q TM core 0.717 (J265: 2.65, 0.629, 0.626, 0.696) -> better
receptor core, peptide no better, matching arm3's own account.

## 2026-11-27: figure maps (scripts/make_figmaps.py), identical processing for every map incl. the published one
Half maps -> masked, phase-randomisation-corrected FSC on each map's native grid (resampling to the common 0.91 A grid
inflated the arms' high-res shells) -> FSC weighting + B -50 + cut at 0.143 -> common soft display mask; level = 85% of
receptor+peptide heavy atoms enclosed. FSC 0.143 (A), consensus set / local set (receptor+peptide mask):
published 2.45 / 2.71, arm1 J189 2.37 / J203 2.60, arm2 J264 2.43 / J285 2.67, arm3 J265 2.33 / J288 2.49.
Consistent with metrics_table.md (receptor+peptide) and with the authors' / CryoSPARC global values.

## 2026-11-28 scoring plan: Section A, 2, 1b
- Section A: out/sectionA_fsc.md (mask not inflating any map; dip rule inert, dropped).
- Section 2 + 1b: out/section2_1b.md (deposited 7S8L, rigid fit; Q-scores, cctbx CC/FSC_model, EMRinger; local resolution
  by pre-whitened windowed FSC). Tools: harness/local/envs/cctbx (conda-forge cctbx = Phenix core, no real_space_refine).
- Local resolution of arm2/arm3 is floored at Nyquist 2.275 A (1.1375 A pixels): pixel-limited.
- Figures: figures/peptide/peptide_q.*, figures/locres/{consensus,local}/locres_*.svg, figures/locres/colorbar.*.

## 2026-11-29 Section 5 (out/section5.md)
- Funnel from P4 job.json (read-only copy tmp/s5_jobs). No arm used 2D classification (hetero refinement with decoys).
- Overlap: Jaccard 0.41 (arm1–2), 0.49 (arm1–3), 0.51 (arm2–3) at 37.5 Å, insensitive to radius.
- Equal-N / B-factor: 25 PI-approved CryoSPARC jobs J364–J388 in a NEW workspace W8 "eval_rep1 (evaluator only)" in P4
  (hidden from the arms: broker and pod ACLs only expose their own workspace). Lanes astera-gpu-burst/-burst2. Created via
  `cryosparcm cli` on the master (scripts/s5_cs_submit.py, out/s5_jobs.json). Maps copied to maps/s5/.
- Equal N 1.62M, fixed NU: arm1 2.38, arm2 2.45, arm3 2.38 Å; B 106 / 119 / 94 Å². Peptide Q order unchanged.
- Kube token expired mid-run (24 h); the PI re-logged in, then everything resumed.

## 2026-11-30 — Sections 3–4 (anisotropy, noise)
- Kube token renewed by PI (valid to 2026-12-01 15:40 UTC). Poses of J189/J264/J265/J203/J285/J288 read in memory on the
  master (read-only) → work/s34/pose_*.npz. No CryoSPARC jobs created.
- scripts/s34_maps.py (cone FSC 20°/3072 axes, sphericity, cFAR, peptide window, smearing tensor, noise/SNR),
  s34_frame.py, s34_orient.py, s34_rows.py; out/section34.md; figures/particles/orientations.py.
- Per-cone phase-randomisation correction rejected (cones piling up at k0+2); directional metrics use masked uncorrected
  cone FSC. Pose convention chosen by data: view = third COLUMN of the CryoSPARC pose matrix (Spearman with directional
  resolution 0.63–0.83 vs 0.07–0.51 for the row).
- scores_long.tsv: +416 s3_/s4_ rows (backup harness/tmp/scores_long_before_s34.tsv).

## 2026-11-30 — Section 6 (claims), in progress
- PI approved evaluator-only W8 jobs for tests 3/5/6 ("Yes, run in W8"). Criteria fixed first: out/section6_criteria.md
  (sha256 at creation 73152a15…; after amendment 1 d4e56c2b…). Amendment 1 (19:10 UTC, before any control result):
  claim-A test-1 control compared inside its own moved focus region (selection bias appears in the focus region).
- 30 jobs J389–J418 in W8 (out/s6_jobs.json): 8 mask imports (uploaded to agentic_imports/eval_rep1/<ts>/), solvent-focus
  control class3D + hetero recon, equal-N splits + recons, J225 reruns (seeds 1, 2; two halves), cross-arm class3D,
  J278 class recons, J278 half reruns, cross-arm J278-style class3D. 30 jobs instead of the 10–15 estimated (imports and
  splits counted separately; claim B added).
- Read-only copies: J231 class half maps, J225/J278/J279 class volumes, J240 halves, J168 mask → maps/s6/; per-particle
  metadata/posteriors → work/s6/.
- Note: ChimeraX Volume.interpolated_values returned 0 for placed volumes here; use full_matrix + map_coordinates.
- 2026-12-01 19:57 UTC: all 30 §6 jobs completed. Verdicts: claim A (arm1 3 states) artifact (t1 fails vs solvent control,
  t5 median ARI 0.006, t6 fails); claim B (arm3 TMD twist) ambiguous (only t2 fails as pre-registered; TM-core scaling
  caveat). out/section6.md; scores_long +s6_ rows (backup tmp/scores_long_before_s6.tsv).
- 2026-12-02: §7 (out/section7.md; scripts/s7_compute.py; figures/compute/occupancy.*), §8 (out/section8.md; s8_route.py,
  s8_merge.py; LLM judge rubric out/section8_judge_rubric.md; 20 % human-check sample out/s8_human_check_sample.tsv,
  human_label empty), §9 (out/section9.md; s9_process.py). GPU sampler recorded zeros → occupancy from CryoSPARC job
  windows. Arm pods had 2 GPUs (plan assumed 4). scores_long +s7_/s8_/s9_ rows (backup tmp/scores_long_before_s789.tsv).
- 2026-12-02: §8 peptide-resolved milestone done. 26 intermediate half-map pairs copied read-only (sha256) to
  maps/s8/; scripts/s8_pepq.py (ChimeraX; both hands per map) → out/s8_pepq.json; s8_pepq_milestones.py →
  out/s8_pepq_milestones.json, +30 s8_pepq_ rows (backup tmp/scores_long_before_s8pepq.tsv). Thresholds set post hoc.
  Phenix (claim test 7) is not installed; not run. No CryoSPARC jobs created.
- 2026-12-02: viewing packets for the two open claim decisions: scripts/s6_view_export.py → viz/s6_view/; chimerax/
  claimA_view.cxc (pools, A-B/A-C/B-C and solvent-control differences in noise-SD units, focus masks) and
  chimerax/claimB_view.cxc (J403/J404 classes, differences with TM-core vs G-protein scaling). Model-map CC 0.82–0.85.
- 2026-12-02: Phenix 2.3-6249 (PI-downloaded installer) installed to harness/local/phenix-2.3 (batch mode, post-install
  skipped; rotarama + cablam caches rebuilt by hand). Smoke test: phenix.molprobity on 7S8L → MolProbity 1.24, clash 2.32.
- 2026-12-02 17:26 UTC criteria amendment 2 + 2a (claim A test 7 via Phenix); sha256 cea50001b6a1b67e…
- 2026-12-02: PI: all figures in the Davis-lab skill style (tmp/sfi_skill) with short plain labels. New tree figs/ (old
  figures/ kept as v1, untouched): figs/lib/{sfi.py, figstyle.py, check_figure.py (skill copies)}; plots
  compute/gpu_use (Section 7, A timelines + B idle GPU-h by cause), peptide/peptide_q, particles/{bfactor, orientations};
  structures/render.py (ChimeraX: 48 panels, skill lighting/silhouettes/cartoon, 1200 dpi at placed size, _white twins,
  .cxs + .cxc per panel) + structures/assemble.py → consensus, local, locres_consensus, locres_local (180 mm pages).
  Every page .pdf/.svg/_preview.png + _white.*; check_figure.py PASS on all (font check run with --allow-font
  LiberationSans: no Myriad Pro on this workstation; SVGs carry font-family Myriad Pro). Arm colours now skill palette:
  arm1 teal #54C1AF, arm2 ochre #D67F29, arm3 navy #38549F, published grey #808080; peptide maroon #8A2156, receptor
  sage #B3DDC6. Offscreen ChimeraX quirks: 'camera ortho' needs ctx.stereo set; camera framed in Python (fit()).
- 2026-12-02 ~19:50 UTC criteria note 2b (map_correlations replaces map_model_cc; work/free FSC recomputed in separate
  folders, scripts/rsr_post.sh); sha256 50698a81912a42b1…. Analysis: scripts/rsr_analyse.py → out/rsr.json.
- 2026-12-03: peptide fit on each map's own Phenix-refined model (scripts/s2_refined_q.py → out/s2_refined_q.json; 49
  scores_long rows s2r_*): mean peptide Q published 0.623, arm1 0.620 / 0.653 (J189 / J203), arm2 0.575 / 0.656, arm3
  0.675 / 0.711 (fixed deposited model: 0.617, 0.587/0.586, 0.550/0.594, 0.626/0.615). Figure figs/peptide/peptide_q
  (main: refined models, expected-Q band 1.119 − 0.178·d, per-residue CC from map_correlations) + peptide_q_fixedmodel
  (supplementary). Other figs/ changes: consensus (arm-coloured maps, white models, clip, close-up, CryoSPARC-style FSC),
  locres (pocket row, region boxes), particles (bfactor axes in Å / millions; orientations with views + projections).
- 2026-12-03: §8 milestone, refined-model version (26 new full-map RSRs in work/rsr8/ + the 6 in work/rsr/; out/s8_pepq_refined.json,
  out/s8_pepq_milestones_refined.json, 30 scores_long rows s8r_pepq_*; backup harness/tmp/scores_long_before_s8r.tsv). Table in
  section8.md. Claim figures: figs/claims/{claimA, claimB, scorecard}.* (render_claims.py, claims.py, scorecard.py).
- 2026-12-03: overall-performance figure figs/overall/overall.* (overall.py): best-so-far refined-model peptide Q vs active hours
  (pauses removed), GPU-h and model cost; cost/time to first published-level map vs whole run; best Q (consensus/local).
  Cost timeline: scripts/s9_cost_timeline.py → out/s9_cost_timeline.json (session-total $ apportioned by price-weighted tokens
  per call, analyze_runs.stream_calls; call counts 402/1274/1312 = Section 9). Published-level reached: arm1 18.2 active h /
  24.9 GPU-h / ~$15; arm2 24.3 / 39.9 / ~$44; arm3 24.9 / 37.2 / ~$32.
