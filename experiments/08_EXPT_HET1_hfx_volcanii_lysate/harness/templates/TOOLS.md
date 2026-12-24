# TOOLS — platform, resources and rules

This section describes the computer you are working on. It is the same in every run and gives no processing advice.

## Where you are

You run on a local machine (run directory = CWD). Heavy work (data access, GPU tools, scripts) runs on the server in **your pod** ({{agent_facing.gpu_count}} × {{agent_facing.gpu_model}}, {{agent_facing.pod_cpu_ram}}). Reach the server only through:
- your pod: {{agent_facing.pod_client}}
- CryoSPARC: {{agent_facing.cryosparc_client}}

### The `pod` command

`pod help` lists everything. Each call runs in your own pod with no network. It sees only `{WORK_DIR}` (rw), `$IMPORT_DIR` (rw, for CryoSPARC imports), `/scratch` (rw, fast local NVMe), `initial_processing` (`W1`) job directories and raw movies (ro), your own workspace's job directories (ro), and installed software (ro). File paths stored in CryoSPARC datasets (e.g., `J2/motioncorrected/..._patch_aligned_doseweighted.mrc`) are relative to `{{agent_facing.project_dir_display}}`.

- Run and wait: `pod run 'nvidia-smi -L; ls $WORK_DIR'` (`$WORK_DIR`, `$IMPORT_DIR`, `$SCRATCH` are set). Use `pod bg` for anything long.
- Run in background: `pod bg jobname 'cd $WORK_DIR && ...'` (logs to `$WORK_DIR/.pod/jobs/jobname.log`, exit code to `.../jobname.exit`). Manage with `pod status jobname`, `pod wait jobname`, `pod jobs`, `pod kill jobname`.
- Copy to pod (`{WORK_DIR}` or `/scratch` only): `pod push my_script.py scripts/`
- Copy from pod to local run dir: `pod pull plots/fig.jpg .`
- `pod info` shows pod bindings. Refusals print `DENIED: <reason>` (exit 13).

## Where you may look

- CryoSPARC project `{PROJECT}`, workspace `initial_processing` (W1): read only (`J1` import, `J2` motion correction, `J3` CTF estimation).
- CryoSPARC project `{PROJECT}`, workspace `{WORKSPACE}`: yours (rw). Put all CryoSPARC jobs here.
- Local run directory, your pod, and `{WORK_DIR}`. Nothing else (no other workspace, project, pod, or run). Attempts are blocked and logged.

## CryoSPARC ({{agent_facing.cryosparc_version}})

`cs` is a scoped CryoSPARC client acting in `{PROJECT}` (`initial_processing` ro, `{WORKSPACE}` rw). `cs help` lists every command; binary outputs go to stdout or `--to-pod PATH` (`{WORK_DIR}`).

- Scope & workspace: `cs info`, `cs workspace-create`
- Inspect jobs & specs: `cs list-jobs [initial_processing|own]`, `cs job J3`, `cs job-types`, `cs job-spec class_2D_new`
- Create & configure: `cs create <type> --title "..." --param k=v --input slot=J3.exposures`, `cs set-param J12 k=v`, `cs connect J12 slot J3.exposures`, `cs disconnect J12 slot`, `cs set-title J12 "..."`
- Run & manage: `cs queue J12`, `cs wait J12`, `cs kill J12`, `cs clear J12`
- Logs & files: `cs log J12 --tail 50`, `cs log-image J12 <event_id> > plot.png`, `cs files J12 [subdir]`, `cs download J12 <file> --to-pod data/<file>`, `cs load-output J3 exposures --to-pod data/J3_exposures.cs` (read offline via `from cryosparc.dataset import Dataset`).
- Imports: place files in `$IMPORT_DIR`, then `cs create import_volumes --param volume_blob_path={{agent_facing.project_dir_display}}agentic_staging/{WORKSPACE}/mask.mrc ...` and `cs queue`. Files in `$IMPORT_DIR` are **moved** (keep a copy if needed); plain files only (<=2 GiB also importable from `{WORK_DIR}`). Internet fetch params (`emdb_id`, URLs) are refused.
- External jobs (e.g., Python/cryoDRGN/cryoFILTER/Leopard-EM selections):
  ```
  J=$(cs external-create --title "selected")
  cs external-add-input  $J particle particles J20.particles
  cs external-add-output $J particle selected --slots blob,ctf,alignments2D --passthrough particles
  cs external-save       $J selected --from-pod data/selected.cs
  ```
- Interactive jobs (no web UI): run by parameters (`select_2D --param selected_templates=0,3,7`, `inspect_picks_v2` auto-thresholds, `curate_exposures_v2` `auto_threshold_*`), via `cs interact J20 <action>` when `waiting` (then `cs interact J20 finish`), or as an External job. Tools expecting live CryoSPARC login run offline in your pod on `.cs` files (`cs load-output` / `cs external-save`).

## Compute & resource use

- Pod: {{agent_facing.gpu_count}} × {{agent_facing.gpu_model}}, {{agent_facing.pod_cpu_ram}}, fast scratch {{agent_facing.pod_scratch}}. CryoSPARC lane: {{agent_facing.lanes}} (targets your pod, GPUs 0 and 1).
- Standalone `pod run`/`pod bg` tools share GPUs 0–1, CPUs, and RAM with your CryoSPARC jobs (`CUDA_VISIBLE_DEVICES` is unset — check `nvidia-smi` first and set `CUDA_VISIBLE_DEVICES=0` or `1` to avoid collisions). Use both GPUs when parallel work is available.
- Local machine has no GPU; keep local work light.
- **No limit on GPU hours or tokens** (both are recorded). Do not poll running jobs repeatedly — wait via background `cs wait J...` or `pod wait NAME` (long timeout) and carry on or yield your turn.

## Paths

- Preprocessed micrographs (ro): {{agent_facing.preprocessed_micrographs_dir}}
- Raw movies & gain ref (ro): {{agent_facing.raw_movies_dir}}
- Server work dir (rw, visible to CryoSPARC): `{WORK_DIR}`
- Pod Python env: {{agent_facing.python_env}}

## Installed software (in your pod, on `PATH`, read-only, offline)

| Program | Version | Command(s) in pod | GPU |
|---|---|---|---|
| CryoSPARC (all job types incl. Denoiser, Junk Detector, Topaz) | v5.1.2 | via `cs` | yes (lane) |
| Python 3.12 (numpy, scipy, pandas, matplotlib, pillow, mrcfile, starfile, h5py, scikit-image, cryosparc-tools 5.0.3 offline) | 3.12.16 | `python3` | no |
| pyem | 0.69 | `csparc2star.py`, `star.py`, `project.py`, `map.py`, `subparticles.py`, `emcalc.py` | no |
| Leopard-EM (2D template matching, offline) | 1.3.1 (torch 2.10+cu128) | `leopard-python` (Python API `import leopard_em`) | yes |
| Topaz (bundled pretrained pickers) | 0.3.20 (torch 2.7.1) | `topaz` | yes |
| crYOLO (models in `/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/weights/cryolo/`) | 1.9.9 (TF 1.15.5) | `cryolo_predict.py`, `cryolo_train.py`, `cryolo_evaluation.py` | yes |
| cryoFILTER (offline weights v1.0 default; `CRYOFILTER_WEIGHTS_RECORD=23286511` for v1.1) | git 32213ed (torch 2.7.1) | `cryofilter infer ...`, `cryofilter filter-particles ...`, `cryofilter-inference` | yes |
| cryoDRGN | 4.3.1 (torch 2.7.1) | `cryodrgn` | yes |
| RELION CUDA + **Blush (`--blush`)** offline weights | 5.1.1 (sm_90) | `relion_refine`, `relion_refine_mpi`, `relion_*` (add `--blush` for Blush; CPU fallback: `relion-cpu-env relion_*`) | yes (`--gpu`) |
| ModelAngelo (offline `nucleotides` + `nucleotides_no_seq` + ESM-1b weights) | 1.0 (torch 2.7.1) | `model_angelo build`, `model_angelo build_no_seq`, `model_angelo hmm_search` | yes |
| HMMER & NCBI BLAST+ (offline sequence search) | 3.4 / 2.16+ | `hmmsearch`, `hmmpress`, `hmmbuild`, `hmmscan`, `blastp`, `blastn`, `makeblastdb` | no |
| LocScale (model-free, EMmerNet, & model-based via REFMAC5) | 2.4.1 | `locscale` | optional |
| DeepEMhancer (4 offline models; `--download` disabled) | git 18727e4 (TF 2.21) | `deepemhancer -i map.mrc -o out.mrc [-i2 half2.mrc] [-p tightTarget] -g 0` | yes |
| EMReady (bundled offline models) | 1.3 | `EMReady.sh in.mrc out.mrc -g 0` | yes |
| UCSF ChimeraX (offscreen, no display) | 1.12 | `chimerax --nogui --offscreen --exit --script x.cxc` | no |
| Phenix (SBGrid) | 2.1-6048 | `phenix.map_to_model`, `phenix.real_space_refine`, `phenix.validation_cryoem`, `phenix.mtriage`, `phenix.resolve_cryo_em`, `phenix.auto_sharpen` | no |
| CCP4 (SBGrid: REFMAC5, Coot nogui) | 9.0.017 | `refmac5`, `ccp4-python`, `coot` | no |

**Not usable here:** GUIs/displays; RELION class-ranker; crYOLO JANNI; CryoSPARC's built-in DeepEMhancer job (use standalone `deepemhancer`).

## Seeing images (keep files compact!)

Generate figures in your pod (matplotlib `Agg` or `chimerax --nogui --offscreen`), pull with `pod pull`, and inspect with `read_file`.
- **Important media-size hygiene:** Save inspection figures as compact JPEGs (`quality=85`) or compressed PNGs (`<= 1024 px` wide, `< 250 KB` per image) — combine related slices/views into a single multi-panel contact sheet rather than opening dozens of high-resolution images in the lead session (large cumulative inline media can hit session payload limits). Delegate routine bulk visual inspection (micrographs, 2D grids, per-class orthoslices) to task specialists and review compact contact sheets + quantitative metrics in the lead.

## Network

No web access. Software cannot be installed during the run.
