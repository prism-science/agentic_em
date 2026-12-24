# Notebook — EMPIAR-10853 MRGPRX2–Gq–cortistatin-14, arm1_rep1 (P4, workspace W7)

## 2026-11-23 Setup & micrograph curation
- Inputs: W1 J5 (4161 mics, session 20210311, 50.74 e/Å², exp_group 0), J6 (8137 mics, 20210312, 47.87 e/Å², exp_group 1). Total 12298.
- Stats (ctf_stats): CTF fit median 3.19 Å (99%: 3.65), rel. ice median 1.001 (tail >1.04), defocus 0.4–2.0 µm.
- Computed own per-mic background mean & column-stripe statistic from background_blob (scripts/bgmean.py).
  Thumbnails: high bg (>1360) + col-stripe (>68) = vertical-stripe gain artefact mics; bg<1100 = carbon edge / thick areas.
- Rejected: bg<1100|>1360 (61), stripe>68 (41), CTF fit>3.6 Å (140), ice>1.04 (72) → 241 rejected, **12057 kept** (grp0 4073, grp1 7984).
- External job **J17.curated** (exposures, both sessions, exp groups kept separate).

## Denoise, junk detection, blob picking (subset)
- J18 Micrograph Denoiser (defaults) on J17 → 12057 denoised mics (~32 min).
- J19 Junk Detector on J17 (defaults, run without particles to get masks; will reuse for pick rejection). Note: lane GPU contention — a 2-GPU job waits while J19 holds GPU1; set GPU counts accordingly.
- J24: External random 300-mic subset (seed 0) of J18.
- J25 Blob picker 100–140 Å on denoised → 247,170 picks. Visual check (png/blobpicks.png): dense, good coverage; contamination blobs have high power.
- J26: External filter ncc>0.3 & raw power<80 → 208,913.
- J27 extract 256→64 px (subset).
- J27: 183,846 particles extracted (edge losses).
- J35 2D (K100, 12 Å, sigma init 1, mask 160/180 Å, zp1). Many good classes: micelle + G protein/scFv16 protrusion (0,28,31,34,40,47,66,68…); ovoid/ring candidates of top views (4,30). Lots of junk/featureless classes.
- J37 select_2D: classes 0,3,4,7,16,28,30,31,34,40,43,45,46,47,66,68,87,89 → 50,863 selected, 132,983 excluded.
- J38 ab initio K1 (selected) = good volume; J39 ab initio K5 on 30k of excluded = decoys.
- J40 template picker on all 12057 denoised mics, 18 templates from J37, d=150 Å.
- J19 junk detector writes per-mic label masks (J19/masks/<uid>.npy, ~8.7x binned, labels 1-3). Plan: reject picks within 30 Å of junk myself from those masks rather than rerun detector with particles (slow: ~70 mics/min).
- J38 ab initio K1 → recognisable micelle + G protein/scFv16 volume (png/J38.png). J39 K5 decoys: all blobs / fragments / micelle-like, none full complex → all 5 used as decoys.
- J40 template picking: 15,931,379 picks. Junk filter (own script, J19 masks, >30 Å from any junk): mean junk area 3.9%, junk on 99.4% of mics → 15,322,015 kept. Score filter ncc>0.35 & raw power<100 → 9,844,594 → External **J49**.
- J50 extraction 256→64 px: **8,834,981** particles (edge losses).
- J66 Hetero refinement R1: J38 good + J39 class 0–4 decoys, box 64, defaults otherwise.
- J66 R1 result: class0 (complex) 4,015,876 (45%); classes 1-5 junk (815k,1.28M,955k,890k,879k). Very slow: each full iteration over 8.8M ~2.3 h, CPU-bound single thread (GPU idle, no SSD cache on lane).
- J77 R2: J66 class0 particles vs the 6 J66 volumes (class0 good, 1-5 junk), box 64, final full iters = 1 (to save time).
- No local copy of PDB 7S8L (no network) → all masks will be map-derived (segmentation of consensus map), not model-based.
- J77 R2: class0 3,020,632 (78% of 3.88M); junk classes 123k–292k. → J83 R3 same scheme.
- J83 R3: class0 2,730,193 (90.4% of 3.02M). Stopped hetero cleaning (diminishing returns; avoid losing rare views).
- J85 Remove duplicates (50 Å, alignments3D shifts): 184 removed → 2,730,009.
- J86 re-extract 320 px → Fourier crop 256 px (1.1375 Å/px, Nyquist 2.275 Å), f16.
- J86: 2,667,272 particles re-extracted. J89 NU refine (scale min on, dyn mask start 1 Å, ref J83 class0 vol).

## Consensus & curation
- J89 NU (2.67M → 2,660,875 kept; 6,397 rejected at scale≈0): **GSFSC 2.90 Å** (auto-tight), B −150. Views broad, peaks but no holes. Scale unimodal mean 0.99 with low shoulder. Map clean, helices resolved (png/J89_views.png).
- J92 Rebalance orientations (192 bins, pct 80, exclude by alignments3D/alpha): 2,128,633 kept / 532,242 excluded.
- Scale distribution after rebalance: main peak ~1.05, shoulder ~0.8–0.9. J95 Subset by scale, manual threshold 0.9 → **1,623,289** (set_1) / 505,344 removed. (External save of .cs failed repeatedly with transport EOF, used native subset job instead.)
- J93 GCTF on full set killed in favour of J96 GCTF (tilt, trefoil, tetrafoil, Cs, anisomag) on curated 1.62M, ref J89.
- J97 NU on curated 1.62M w/o CTF refinement (comparison to J89).
- J96 GCTF: grp0 Cs→3.01 mm, grp1 Cs→2.98 mm (clear radial ring in even-term data → real Cs/voltage-scale mismatch); tilt ~(−0.08, 0.18) mrad; trefoil ~400 Å; tetrafoil large (1e4 Å scale, less obvious); anisomag ~0.06–0.09%.
- J99 NU on J96 particles + per-group CTF (tilt/tref/tetra/Cs, no anisomag), dyn mask start 1 Å.
- J97 NU curated, no CTF refinement: 2.89 Å (B −141) — curation alone doesn't change global res (as expected).
- **J99 NU curated + GCTF + per-group CTF: 2.58 Å (B −112)** → GCTF incl. Cs/tetra kept.
- J108 split J99 particles by exposure group (604,260 / 1,018,694); J101 split exposures (4073 / 7984).
- J109 (grp0) & J110 (grp1) RBMC to stage 3 (hyperparams + dose weights), ref J99 volume + mask_fsc_auto. Will inspect dose weights for late-frame HF artefact.

## TMD mask for local refinement (map-derived; no 7S8L offline)
- scripts/tmdmask.py on J99 map: axis micelle centroid→G-protein centroid; threshold lp2>4.5 SD, s in [-45,+20] Å, cylinder R about TMD centroid; dilate 3 vox, cosine soft edge 8 vox.
- v1 (no R): whole micelle. v2 (R=30): micelle belt at edges. R25/R22: the slice overlays (masks/tmd_R22.png) show the contour hugging the TMD helices inside the micelle and reaching the extracellular surface (low z ≈ 80) where the pocket is. The renders still show a "disc", which is the soft edge cutting the micelle cap, accepted. **Chose R22** → J111 (import, mask, 1.1375 Å/px).

## J112 Local refinement TMD (pre-RBMC test)
- J99 particles/volume + J111 mask; Gaussian priors on, rot 10°, shift 5 Å, re-centre rot/shift each iteration, init lowpass 4.5 Å, scale min on. Run while RBMC J109/J110 do CPU-bound hyperparameter search (GPUs idle).
- 13:24 J109/J110 killed ('unresponsive, no heartbeat 180 s'), likely a pod/worker hiccup (a pod exec also failed then). Cleared and requeued.

## RBMC stage 3 results
- J109 (grp0) hyperparams: spatial prior h1 6.4276e-3, distance 500, accel h3 1.9641e-3. Empirical dose weights (png/J109_dw.png): high-frequency weight is in frames 0–10 as it should be, BUT it comes back in the last ~4 frames (55–59), the known artefact. → J115: re-estimate dose weights with override h1 = 1.2855e-3 (1/5), h2 500, h3 1.9641e-3, stage 3. J110 (grp1) still running.

## J112 result (LocRef TMD R22, pre-RBMC)
- Stopped after 3 iterations: 2.77 → 2.88 Å (GSFSC auto-tight; the corrected curve dips at 3.6 Å, expected because the mask cuts density).
- z cross-sections (png/zs_112.png) and side slices (png/side_112.png): the helices at z 96–132 are sharper than in J99. BUT at the extracellular end (z ≈ 78–92) the local map has **radial streaks/sunburst** across a ~60 Å-wide region. In J99 this is a smooth, bright, featureless layer spanning the micelle width = the detergent cap on the extracellular face. The mask reached through it → over-fitting.
- Mask v4 (flat floor s>-22): moves the floor little. v5 (below s=-17 Å keep only r<14 Å column over the pocket) → J116. Partial improvement only (dilation and soft edge re-widen it).
- Tests launched: J117 = v5 mask, same settings; J118 = R22 mask + max align res 3.5 Å.
- J115 dose weights (png/J115_dw.png): high frequencies only in frames 0–15, late-frame artefact gone. ✔
- J110 (grp1) hyperparams: h1 9.7372e-3, h2 500, h3 3.2804e-3.
- J121: grp0 stage 4, overrides = J109's original h1/h2/h3 (motion) + hyperparameters input J115 (improved dose weights).
- J122: grp1 dose-weight re-estimation, h1 = 1.9474e-3 (1/5), h3 3.2804e-3, stage 3. Then grp1 stage 4 with the original J110 h-values + J122 DW.
- J110 (grp1) dose weights (png/J110_dw.png): same artefact, high-frequency weight peaks in frames 57–59 → J122 re-estimation justified.
- J122 dose weights (png/J122_dw.png) clean. J133 = grp1 stage 4 (original J110 h-values + J122 DW). J121 = grp0 stage 4 running.

## Local refinement tests (pre-RBMC, J99 particles)
| job | mask | change | GSFSC |
|---|---|---|---|
| J112 | R22 | – | 2.88 Å |
| J117 | v5 | – | 2.82 Å |
| J118 | R22 | align max 3.5 Å | 3.20 Å |
- png/zs_cmp.png, png/side_cmp.png: all three have the same helix quality, all still show radial streaks in the EC detergent cap (z 80–92). J117 slightly fewer. Neither the mask nor the align limit alone fixes it.
- Priors defaulted to σ 15°/7 Å (looser than the 10°/5 Å search), so effectively no restraint. → J134: v5 + σ 3°/2 Å + align max 3.5 Å.

## RBMC crashes → cause
- J121 and J133 (stage 4) were both killed at 16:53:12 ("unresponsive"), the same pattern as J109/J110 at 13:24. The pod's sshd uptime was 3 min, so the **whole pod restarted**, almost certainly hitting the 240 GiB memory limit: RBMC mem_cache_sz defaults to 80 GB per job, ×2 jobs + local refines.
- Fix: mem_cache_sz=50; run RBMC jobs **one at a time** (J121 first, then J133). J134 (tight-prior local refine) restarted after the pod came back.

## Streak diagnosis
- J134 (v5 mask, priors σ 3°/2 Å, align max 3.5 Å): 2.93 Å, streaks in the EC cap unchanged (png/zs_134.png).
- J156 homogeneous reconstruction (no NU) of J112 poses: streaks still present (png/zs_156.png) → **they come from the local poses, not NU filtering**.
- Next test: subtract everything except the TMD (micelle, cap, G protein, scFv16) so local alignment can't latch onto the cap. Mask scripts/submask.py: envelope (lp4 > 0.25 × median, dilate 4, fill, soft 6) × (1 − tmd_v5) → masks/sub_notmd.mrc → J157 (import via $IMPORT_DIR; a direct work-dir import was refused, unclear why).
- J158 particle subtraction (J99 particles/volume, J157 mask) → J159 local refine v5 mask, priors 3°/2 Å, rot 10°, shift 5 Å, init LP 4.5.
- J121 (RBMC grp0 stage 4, mem cache 50 GB) still running (alone).
- J121 (grp0 stage 4) completed in 2.2 h (alone, cache 50 GB). J133 (grp1) started 19:07.

## J159 local refine on subtracted particles (J158 = J99 particles minus non-TMD signal, J157 mask)
- GSFSC 2.71 → 2.76 Å (best of all local runs). Micelle belt gone from the map; helices crisp.
- EC-end streak texture still present but much weaker than J112 (png/zs_159.png, png/pocket4.png at a common scale). Low amplitude relative to protein → not visible at protein thresholds. **Route chosen: subtraction + local refine** (repeat on RBMC particles).
- J99 map z 90–94 shows 3–4 discrete blobs at the top of the bundle (helix ends / ECLs / ligand?).

## Pocket mask (no model): scripts/pocketmask.py
- Cylinder along the receptor axis (through TMD centroid C), r 12 Å, axial z 84–104 (covers the helix-bundle EC end + ~10 Å beyond), cosine edge 5 vox. masks/pocket_v2.mrc → J171. ~10,400 Å3 core.
- J173 pilot focused class_3D on J159 particles: K10, filter 3.5 Å, batch 20k, lr init 1, class similarity 0, solvent mask = TMD v5 (J116), focus = J171.

## J173 pilot focused classification (J159 subtracted particles, pocket_v2)
- Failed at first (input volume needs init mode 'input'); volume disconnected → simple init.
- 10 classes, each 156–165k (equal populations); per-particle class ESS mean 2.83 (median 2.6). Soft assignments, as in the case study.
- Renders of the ligand slab z 78–97 (4 Å LP, normalised to the TMD core, level 1.2; png/cls173s_3d.png, scripts/clsrender.py):
  - c0: **closed ring** with a central hole (~6 Å), circular ordered → cyclic peptide?
  - c1: **straight bar** → linear ordered
  - c2: open "C"/ring; c9: broad heart with a small hole; c3: broad with two holes
  - c5, c6, c7: blobs / two lobes (poorly or partly ordered); c4, c8: irregular
- So the pocket holds distinct ligand shapes, consistent with a mixed cyclic and reduced (linear) cortistatin-14 (TCEP present).
- Backup full-resolution reconstructions of c0, c1 launched while J189 runs.
- J189: NU on RBMC particles J121 (603,999) + J133 (1,018,200), J99 settings (dyn mask 1 Å, scale min, per-group CTF tilt/tref/tetra/Cs).

## Post-RBMC consensus
- **J189 NU (RBMC particles, 1,622,199): 2.34 Å** (vs 2.58 J99). NOTE: RBMC output particles are at the full 320 px box, 0.91 Å/px (fcrop not set) → J189 map is 320³ @ 0.91 Å (Nyquist 1.82 Å).
- First subtraction/local refine (J196/J197) was created with 256-grid masks → killed. Masks resampled with scripts/resamp.py (trilinear about the box centre, same 291 Å box). Checked: J99 map resampled vs J189 corr 0.968, peak at zero shift.
  - J199 tmd_v5_320, J200 sub_notmd_320, J201 pocket_v2_320.
- J202 subtraction (J189 particles/volume, J200) → J203 local refine (J199 mask, priors 3°/2 Å, rot 10°, shift 5 Å, LP 4.5).
- Pilot reconstructions J191 (class 0) / J192 (class 1), homogeneous reconstruction with TMD v5 mask, ~2.9 Å: ring and bar shapes preserved (png/pil_3d.png).

## J203 final local refine (subtracted RBMC particles)
- GSFSC 2.58 Å (best iteration) / 2.61 Å (last); map J203_003, 320³ @ 0.91 Å.
- Compared with J159 (resampled to the 256 grid; png/zs_203.png, png/pocket203.png): EC-cap streak texture (z 82–92) **weaker** than J159; pocket blobs at z 90–96 cleaner. Accepted as the parent for focused classification.
- **J225** final focused class_3D on J203 particles: solvent J199, focus J201 (pocket_v2_320), K10, 3.5 Å, batch 20k, lr 1, similarity 0, simple init.

## J225 final focused classification (J203 particles; 1,602,963)
- 10 classes, 157–165k each (equal again). Class volumes 180³ @ 1.6178 Å (same 291 Å box) → rendered with clsrender (ZMAX 97, LP 4, level 1.2): png/c225_3d.png, png/c225_top.png, slices png/c225_slices.png (z 84–96).
- Pocket difference correlation (class − mean, r<12 Å, z 84–97; scripts/clscorr.py): all pairwise |r| < 0.4, no natural clusters → grouping must be by shape.
- Visual shapes (slices z 86–90 + top views):
  - ring around a dark centre: **c0, c9** (c1 has a hole, ambiguous)
  - compact central blob/bar: c3, c5
  - crescent: c2, c4
  - weak/diffuse: c6, c7, c8
- Before pooling: J231 hetero_reconstruct_new of all classes at full sampling (J199 mask) to judge shapes at higher resolution.
- FSC mask check: J199 (tmd_v5_320) covers 97.8% of the pocket core (>0.5) → used as the FSC mask covering the peptide site.

## J231 full-sampling reconstructions of all J225 classes (J199 mask)
- Each class 2.66–2.70 Å (FSC 0.143, J199 TMD mask). Resampled to 256, LP 3 Å renders: png/c231_top.png, png/c231_slices.png.
- Shapes at higher resolution:
  - c9 clearest closed ring
  - c0, c1 ring with a central hole
  - c3 bar; c4, c5 compact
  - c2, c6, c8 broad/diffuse; c7 thin/fragmented
- Pools (homo_reconstruct, J199 mask): **J239 A ring (c0,c1,c9)**, **J240 B compact/bar (c3,c4,c5)**, **J241 C diffuse (c2,c6,c7,c8)**.
- Caveat: pocket-difference correlations between the ring classes are ~0, so pooling may blur the ring; check against the single best class c9 (J231 class 9).

## Pools (homo_reconstruct, J199 mask) — FINAL MAPS
| pool | classes | particles | GSFSC (J199 mask) | pocket-only FSC* | auto B |
|---|---|---|---|---|---|
| A ring J239 | c0,c1,c9 | 486,348 | 2.67 Å | 2.75 | −98.8 |
| B compact/bar J240 | c3,c4,c5 | 479,966 | 2.64 Å | 2.65 | −97.9 |
| C diffuse J241 | c2,c6,c7,c8 | 636,649 | 2.63 Å | 2.65 | −99.5 |
- *My own FSC (scripts/fscs.py, fsc/J2xx.txt/png) reproduces the CryoSPARC values. The pocket-only mask is small and not phase-randomised, so it is indicative only.
- Pool A keeps the closed ring seen in c9 alone (png/cpool.png), so pooling did not blur it. B: one compact lobe with a dimple. C: two separated lobes, weak central density (poorly ordered / mixed).
- Pool resolution ≈ single class, so the limit is pose accuracy, not particle number.
- Sharpening: J243/J245/J246 Sharpening Tools B = −55 (auto −99 is expected to fragment the ligand, as in the case study). Local resolution J249/J250/J251 (J199 mask).
- No 7S8L offline → no model-based mask or difference map; peptide model building deferred (optional).

## Sharpening and local resolution of the pools
- Sharpening Tools first failed (needs a mask for the FSC low-pass) → connected J199 mask, rerun: J243 (A), J245 (B), J246 (C) at B = −55.
- Renders of the ligand slab (png/csh.png, LP 2.6, level 0.9): auto (−99) fragments the ligand; −55 keeps a continuous ring arc in A and a continuous compact mass in B. **−55 recommended**; both delivered.
- Local resolution (J249/J250/J251, J199 mask): pocket-mask median 3.14 / 3.11 / 3.12 Å (A/B/C; IQR ~2.75–3.8), whole-TMD median ~3.0 Å. 
- Deliverables collected (scripts/collect.sh) into deliverables/poolA_ring, poolB_compact, poolC_diffuse, plus masks/.
- J252: local refinement of pool A particles alone (from J239 map, same settings as J203) to test whether a state-specific alignment improves the ring.

## J252 test and wrap-up
- J252 local refine of pool A particles alone: 2.72 Å by the J199 mask (vs 2.67 J239); ring no clearer, slightly more radial texture at z 84–88 (png/c252_*.png) → dropped, J239 kept.
- J203 by my FSC with the J199 mask: 2.58 Å; pocket-only 2.51 Å.
- Deliverables written: deliverables/README.md and route.md; maps, half maps, masks, FSC and local resolution for pools A/B/C plus parent J203; figures/.
- Peptide model not built (no 7S8L offline, no ModelAngelo); reasons in route.md §10.
