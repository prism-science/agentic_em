# D2: Preprocessing workspace check (P2-W1 `preprocessing`)

For the PI only. 2026-11-02. Read-only queries with cryosparc-tools 5.0.3 as <user> (`load_output`, job models).
**To be re-run through the broker under the `setup_test` scope once it exists** (spec/04 asks for that).

## Jobs (all `completed`, all only in W1)
| Job | Type | Input | Output | Items |
|---|---|---|---|---|
| J1 | import_movies | `raw/EMPIAR-10853/20210311*.tif`, gain `CountRef_20210311_109_000.mrc` (flip Y) | imported_movies / failed_movies | 4,161 / 0 |
| J2 | import_movies | `raw/EMPIAR-10853/20210312*.tif`, gain `CountRef_20210312_96-1_000.mrc` (flip Y) | imported_movies / failed_movies | 8,138 / 0 |
| J3 | patch_motion_correction_multi (2 GPUs) | J1.imported_movies | micrographs / incomplete | 4,161 / 0 |
| J4 | patch_motion_correction_multi (2 GPUs) | J2.imported_movies | micrographs / incomplete | 8,137 / **1** |
| J5 | patch_ctf_estimation_multi (2 GPUs) | J3.micrographs | exposures / incomplete | **4,161** / 0 |
| J6 | patch_ctf_estimation_multi (2 GPUs) | J4.micrographs | exposures / incomplete | **8,137** / 0 |

**Micrographs available: 12,298** (J5 + J6), out of 12,299 movies.

## Exposure groups and stored parameters
| | J5 (session 20210311) | J6 (session 20210312) |
|---|---|---|
| exp_group_id | 0 | 1 (separate groups) |
| Pixel size (micrograph and movie) | 0.91 Å | 0.91 Å |
| Voltage / Cs | 200 kV / 2.7 mm | 200 kV / 2.7 mm |
| Total dose | 50.74 e/Å² | 47.87 e/Å² |
| Micrograph shape | 4092 × 5760 | 4092 × 5760 |
| CTF fit resolution (min / median / max) | 2.46 / 3.16 / 5.81 Å | 2.54 / 3.20 / 6.42 Å |

## Raw movies
- Movie blobs point to `J1/imported/*.tif` and `J2/imported/*.tif`, which are **absolute symlinks** to
  `/mnt/cryosparc-data/raw/EMPIAR-10853/<name>.tif`; gain references are copied into J1/J2 `imported/`.
  The raw files are present, so Reference Based Motion Correction can reach them, **provided the pod view keeps the same absolute paths**.

## Unusual
- **One movie missing downstream:** `20210312_266-9_019.tif` is J4's single `micrographs_incomplete` item. The download log shows this file
  was truncated (4,096 bytes) and re-fetched on 2026-10-30 15:32, after J4 had started (2026-10-29 14:31). The file on disk is now
  complete (317 MB). The preprocessing is otherwise intact. Whether to re-process that one movie is the PI's decision; I will not touch W1.
- Session 20210312 has about twice as many movies as 20210311 (8,138 vs 4,161).
