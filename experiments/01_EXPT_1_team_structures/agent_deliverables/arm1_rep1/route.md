# Route: EMPIAR-10853, MRGPRX2–Gq–scFv16 with cortistatin-14

CryoSPARC v5.1.2, project P4, workspace `arm1_rep1` (W7). The day-by-day record is in `../notebook.md`.
In brief: whole-complex consensus → per-particle curation → CTF and per-particle motion refinement →
signal subtraction of everything except the receptor TMD → local refinement of the TMD → focused
classification of the peptide pocket → pooled reconstructions of three ligand states.

## 1. Micrographs (W1 J5/J6 → J17)
- 12,298 motion-corrected, CTF-estimated micrographs in two sessions. The sessions were kept as separate exposure groups because their doses differ (50.74 vs 47.87 e/Å²), which matters for RBMC.
- I curated on CTF fit, relative ice thickness, background intensity and an edge-stripe statistic. The thresholds came from the distributions and thumbnails: CTF fit > 3.6 Å, ice > 1.04, background outliers, strong stripe artefacts.
- **12,057 micrographs kept** (241 rejected).

## 2. Picking and junk removal (J18–J50)
- **Denoising and junk detection:** Micrograph Denoiser (J18), then Micrograph Junk Detector (J19). The junk detector found junk on 99.4% of micrographs but covering only 3.9% of the area.
- **Blob picking on a subset:** 100–140 Å on denoised micrographs → 2D classification (J35) → 18 templates covering all distinct views, including rare top-view-like ovals (J37).
- **Template picking** on all micrographs (J40): 15.9 M picks.
- **Junk rejection:** I removed picks within 30 Å of detected junk with my own script on the J19 masks, which was faster than re-running the detector with particles: 15.3 M left.
- **Score filtering:** NCC > 0.35 and power < 100 → 9.84 M picks (J49). Extraction at 256 → 64 px gave 8.83 M particles (J50).
- **No 2D selection on the full stack**, to avoid losing rare views. Junk was removed in 3D instead.

## 3. 3D cleaning, re-extraction, consensus (J38–J89)
- Ab initio good volume (K1, from selected blob-pick 2D) plus 5 decoys from the rejected particles.
- Three rounds of heterogeneous refinement at box 64 (J66, J77, J83): 45% → 78% → 90% in the good class. I stopped there because returns were diminishing and further rounds risk losing rare views.
- Duplicate removal (50 Å; J85), then re-extraction at 320 → 256 px (1.1375 Å/px; J86): 2.67 M particles.
- **NU refinement J89:** 2.90 Å (per-particle scale minimisation; dynamic mask start 1 Å, i.e. no solvent mask).

## 4. Particle curation and CTF (J92–J99)
- **Rebalance Orientations** (exclusion by per-particle scale; J92): 2.13 M particles. Then Subset by Statistic, scale > 0.9 (J95), which cut the low-scale shoulder of the distribution: **1.62 M particles**.
- **Curation effect:** global resolution unchanged (J97: 2.89 Å), as expected. I kept the curation because it is meant to help the later local work.
- **Global CTF refinement (J96):** tilt, trefoil, tetrafoil, Cs (a clear ring signal; Cs refined to about 3.0 mm) and anisotropic magnification.
- **NU with per-group CTF (J99):** **2.58 Å**.

## 5. Reference-based motion correction (J109–J133) → J189
- RBMC per exposure group. With default hyperparameters, the empirical dose weights in both sessions put high-frequency weight back into the last frames, a known artefact.
- I re-estimated the dose weights with the spatial prior at 1/5 of its estimated value (J115, J122); the high-frequency weight then sat only in the early frames.
- Particle correction used the improved dose weights plus the originally estimated motion hyperparameters (J121, J133).
- Two RBMC jobs at once exceeded the pod's RAM and crashed it. I ran them one at a time with a 50 GB cache.
- **NU on the RBMC particles (J189): 2.34 Å** (1,622,199 particles, 0.91 Å/px, 320 box).

## 6. Focused refinement of the receptor (key decision)
- No PDB 7S8L was available offline, so all masks are **map-derived**:
  - J199: TMD cylinder along the receptor axis. Below the helix ends it is restricted to a 14 Å-radius column over the pocket, so it excludes the detergent cap on the extracellular face.
  - J200: whole complex minus the TMD, used for subtraction.
  - J201: pocket cylinder, radius 12 Å, used as the classification focus mask.
- **Plain masked local refinement failed this check:**
  - Runs: J112, J117, J118, J134 (several masks, tight Gaussian priors of σ 3°/2 Å, 3.5 Å alignment limit), all at 2.8–3.2 Å.
  - Every run gave **radial streaks in the extracellular detergent cap**, right above the ligand.
  - A homogeneous reconstruction of the same poses (J156) kept the streaks, so they come from pose over-fitting, not from NU filtering.
- **Fix: signal subtraction.** I subtracted the micelle, the cap and the G protein/scFv16 (J158), then local-refined the TMD on the subtracted particles (J159: 2.71–2.76 Å). The streaks became much weaker and the micelle belt disappeared. I adopted this route.
- **Final parent map, J202 subtraction → J203 local refinement on the RBMC particles:**
  - Settings: priors on (σ 3°/2 Å), rotation 10° / shift 5 Å search, re-centred each iteration, initial low-pass 4.5 Å, scale minimisation.
  - Result: 2.58 Å GSFSC (2.58 Å by my FSC with the J199 mask), with weaker cap streaks than J159.

## 7. Ligand-site heterogeneity
- **Pilot (J173, on the J159 particles):** gave the same kinds of shapes as below, which shows the result is reproducible across particle sets.
- **Final classification: 3D Classification without alignment (J225)** on the J203 particles.
  - Masks: focus J201, solvent mask J199.
  - Settings: K = 10, filter 3.5 Å, O-EM batch 20,000, learning rate init 1, class similarity 0.
- **Class populations:** all equal (157–165 k), ESS ~2.8. Pocket difference correlations between classes are all |r| < 0.4. Assignments are soft and the heterogeneity is probably partly continuous, as in the case study.
- **Full-sampling reconstruction of every class (J231)**, 2.66–2.70 Å each. I grouped the classes by ligand shape in ligand-slab renders and slices (figures/):
  - **A, circular ordered (rings):** c0, c1, c9. A closed ring of density about 6 Å across around an empty centre, consistent with the **cyclic, disulfide-bonded** cortistatin-14.
  - **B, compact or linear ordered:** c3, c4, c5. One continuous mass or bar, with no hole.
  - **C, poorly ordered:** c2, c6, c7, c8. Two separated lobes with weak central density, probably mixed poses or partial occupancy.
- **Pooled reconstructions** (homogeneous reconstruction, J199 mask):

| State | Job | Particles | FSC 0.143 (J199 mask) | Local resolution, pocket median |
|---|---|---|---|---|
| A ring | J239 | 486,348 | 2.67 Å | 3.14 Å |
| B compact | J240 | 479,966 | 2.64 Å | 3.11 Å |
| C diffuse | J241 | 636,649 | 2.63 Å | 3.12 Å |

- Pooling preserved the ring: pool A looks like the single best class c9, but less noisy.
- Interpretation:
  - Rings coexist with compact/linear density. This matches partial reduction of the Cys2–Cys13 disulfide by the TCEP used during purification, as the case study proposed.
  - The ring in state A sits over the TMD bundle at the entrance of the shallow pocket. Without a model I did not assign residues or anchoring points.
  - State C still looks mixed.
  - The sequence register cannot be assigned from these maps alone without a model.

## 8. Sharpening
- **Auto sharpening (B ≈ −99 Å²)** fragments the ligand density.
- **Manual B = −55 Å² (Sharpening Tools; J243, J245, J246)** keeps the ligand continuous (ring arc in A, compact mass in B) and still gives good helix side-chain detail. **This is the recommended sharpening.** Both versions are delivered.

## 9. Tried and dropped
- **Local refinement without subtraction:** streaks in the extracellular cap (see §6).
- **Alignment resolution limit 3.5 Å:** lost resolution and did not remove the streaks.
- **Local refinement of the ring-pool particles alone (J252):**
  - Its ring was no clearer than J239's.
  - It was slightly worse by the same mask (2.72 vs 2.67 Å) and had slightly more radial texture.
  - Dropped; J239 is the state-A map.
- **Local CTF refinement:** not run. The case study found it hurt for this particle size, and the remaining limit here is alignment, not CTF.

## 10. Model building: not done
Peptide model building was optional. I did not attempt it:
- No starting receptor model (7S8L) was available offline, and there is no network.
- ModelAngelo weights are not installed.
- Hand-building a 14-residue peptide de novo into 2.6–3.1 Å ligand density, with no receptor model for context and no interactive Coot, would not have given a model I could validate.
- I judged the maps themselves to be the deliverable and spent the effort on them.

## Caveats
- **Masks:** all are map-derived, not model-based. J199 is both the refinement mask (J203) and the FSC mask for the final reconstructions. It covers 98% of the pocket core (> 0.5), so the FSC includes the peptide site. It also includes the whole TMD, so the global number is dominated by the helices; local resolution and the pocket-only FSC give the ligand-site view.
- **Pocket-only FSC:** this small-mask FSC is not phase-randomised and is indicative only.
- **Class assignment:** soft (ESS ~2.8), so each pool still contains some particles of the other states. The shapes are reproducible between the pilot (J173) and the final (J225) classifications.
