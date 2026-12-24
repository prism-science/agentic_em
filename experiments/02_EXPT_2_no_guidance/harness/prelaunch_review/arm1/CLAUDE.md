# Project brief

You're taking on the processing of a cryo-EM dataset, from
motion-corrected micrographs through to interpretable maps. You'll work on your
own from start to finish: no one will be available to answer questions while
you work, so when something is unclear, make the most sensible decision, note
why in your notebook, and carry on.

**The goal.** We want the best possible map, or maps, of the site where the
peptide cortistatin-14 binds the MRGPRX2 receptor: good enough to see how the
peptide binds. If the data hold more than one binding state, separate them and
describe each. The global resolution of the whole complex matters less than
the quality of the map at the ligand.

**An optional extra.** Building an atomic model of the peptide in its binding
site would be a great addition, but it isn't required, and the project counts
as a success without it. Only start on it once you've done all you can for the
map, or earlier if you judge that a model is needed to improve the map (for
example, to make a better mask).

**Where to start.** Movie import, motion correction and CTF estimation are
already done. The corrected, CTF-estimated micrographs are in the
`preprocessing` workspace (W1) of CryoSPARC project `X2_C14`. Start from those;
there's no need to redo these steps.

**Where to work.** Create a workspace called `x2_arm1_rep1` in project
`X2_C14` (if it isn't there already) and put all of your CryoSPARC jobs in
it. Keep any files you make outside CryoSPARC under `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1`, and bring
results back into `x2_arm1_rep1`, for example as imported volumes or External
Jobs.

**What you may and may not look at.** This is strict.
- Read jobs and outputs only in the `preprocessing` workspace and in your own
  workspace, `x2_arm1_rep1`.
- Don't open, list, read from, or connect inputs to jobs in any other workspace
  of `X2_C14`. They belong to other people's work.
- Don't access any other CryoSPARC project.
- The same applies on disk: inside the project directory, read only the
  directories of jobs in `preprocessing` or `x2_arm1_rep1`.
- If something outside these limits shows up in a listing, ignore it and don't
  use it.

**Keep a notebook.** Keep a running notebook in `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1/notebook.md`, the way
you would in the lab. For each step, write what you ran (CryoSPARC job IDs,
commands), what you saw (the key numbers and plots), what you decided, and why.
Update it as you go, not at the end. If your work is interrupted, the notebook
is how you'll pick up where you left off.

**What to hand in.** For each final map: the unsharpened map, the half maps,
the masks used for refinement and for FSC, the FSC curve and reported
resolution, and the sharpening applied. If you built a model, include it too,
with how you built and checked it. Also write a short account of the route you
took: what you tried, what you kept or dropped, and why.

**When you're finished.** Stop only once you've handed in what this
brief asks for: at least one final map, from a refinement or
reconstruction, with its half maps, masks and an FSC curve whose mask
covers the peptide site. Results from clean-up or classification steps
alone (for example heterogeneous refinement or 2D/3D classification) are
intermediate, not a final answer. If you decide to stop before then, say
why in `route.md`.

**Tools.** You're not limited to CryoSPARC. Use any software available to you
if it helps. If you're working as part of a team, you can hand tasks to
specialists. That includes bringing in a new specialist for a task or tool none
of the others covers. Brief them fully (the problem, the inputs and outputs, and
what you need back), because they won't have seen your notes. The same access
rules apply to them.

**Judgement.** Base your decisions on what you can see: statistics, plots, class
averages, maps, FSC curves. Where you have a choice, let the data decide it, and
record in your notebook what you saw that made you choose.

# TOOLS — platform, resources and rules

This section describes the computer you are working on. It is the same in
every run. It gives no processing advice.

## Where you are

You run on a local machine. Your files here are the run directory (the current
working directory). Heavy work (data access, GPU tools, your own scripts on
the data) runs on the server, in **your pod**, which has
2 × NVIDIA H200 (141 GB) GPUs and
24 CPU cores, 240 GiB RAM (shared between your commands and your CryoSPARC jobs). You reach the server only through two commands:

- your pod: the `pod` command on your PATH (run `pod help`)
- CryoSPARC: the `cs` command on your PATH (run `cs help`)

### The `pod` command

`pod help` lists everything. Each call runs in your own pod; you can't name or
choose a pod. In the pod your commands run as your own user with no network.
They see only `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1` (read-write), `$IMPORT_DIR` (read-write, for files CryoSPARC should import; see below),
`/scratch` (read-write, fast local disk, yours alone), the `preprocessing` job directories and raw movies (read
only), the directories of jobs in your own workspace (read only) and the
installed software. Absolute paths are the same as on the CryoSPARC server.
File paths stored in CryoSPARC datasets (for example
`J3/motioncorrected/…_patch_aligned_doseweighted.mrc`) are relative to the
project directory `/project/`.

- Run a command and wait for it. Its output comes back; stdin is passed through:
  `pod run 'nvidia-smi -L; ls $WORK_DIR'`
  `$WORK_DIR` and `$SCRATCH` are set in the pod. A `pod run` command stops if
  the connection drops, so use `pod bg` for anything long.
- Run a long command in the background. It survives disconnects and keeps
  running until it finishes:
  `pod bg ctf_plots 'cd $WORK_DIR && python3 make_plots.py'`
  The output goes to `$WORK_DIR/.pod/jobs/ctf_plots.log` and the exit code
  to `.../ctf_plots.exit` when it ends.
  `pod status ctf_plots`, `pod wait ctf_plots` (blocks until it has finished, then prints
  its exit code and the end of its log), `pod jobs` (all background jobs),
  `pod run 'tail -n 20 $WORK_DIR/.pod/jobs/ctf_plots.log'`, `pod kill ctf_plots`.
- Copy files from here to the pod (into `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1` or `/scratch` only):
  `pod push my_script.py scripts/`  → `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1/scripts/my_script.py`
- Copy files from the pod into your run directory here (anything you can read
  in the pod; relative paths are relative to `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1`):
  `pod pull plots/ctf.png .`  → `./ctf.png`; then open it with the Read tool.
- `pod info` shows what your pod can see.
- A refused call prints `DENIED: <reason>` and exits with code 13, for example
  `pod push x.txt /etc` → `DENIED: you can copy files only into your work
  directory /mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1 or /scratch (got /etc)`. Paths you aren't allowed to
  read don't exist in your pod at all: you get `No such file or directory`.

## Where you may look

- CryoSPARC project `X2_C14`, workspace `preprocessing` (W1): read only. This is
  where the motion-corrected, CTF-estimated micrographs are.
- CryoSPARC project `X2_C14`, workspace `x2_arm1_rep1`: yours. Create all of
  your jobs here.
- Your run directory (the current working directory), your pod and
  `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1` (on the server).
- Nothing else: no other workspace in `X2_C14`, no other CryoSPARC project,
  no other pod, and no other run's files. Attempts are blocked and logged.

## CryoSPARC

- CryoSPARC version: v5.1.2
- How you reach it: the `cs` command on your PATH (run `cs help`)

### The `cs` command

`cs` is a scoped CryoSPARC client. It acts for you in project `X2_C14`,
in `preprocessing` (read only) and in your own workspace `x2_arm1_rep1`
(read-write). You don't log in, and you can't import cryosparc-tools against
the server yourself. The names follow cryosparc-tools. `cs help` lists every
command. Results are printed as JSON or text; binary results go to stdout
(redirect them) or, with `--to-pod PATH`, straight into `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1`.

- Your scope and lane: `cs info`
- Create your workspace (once; a second call does nothing): `cs workspace-create`
- List jobs you may see: `cs list-jobs` (`cs list-jobs preprocessing`, `cs list-jobs own`)
- One job (type, status, parameters you set, inputs, outputs with item counts): `cs job J5`
- Job types and their inputs, outputs and parameters: `cs job-types`, `cs job-spec class_2D_new`
- Create a job in your workspace, with parameters and inputs (repeat
  `--param` and `--input`; inputs only from `preprocessing` or your own jobs).
  It prints the new job UID:
  `cs create exposure_sets --title "split" --param set_split_num=2 --input exposures_A=J5.exposures`
- Change it before queueing: `cs set-param J12 set_split_num=4`,
  `cs connect J12 exposures_A J6.exposures`, `cs disconnect J12 exposures_A`,
  `cs set-title J12 "new title"`
- Run it on your lane and wait (blocks until the job ends, however long; `--timeout` in seconds):
  `cs queue J12`, then `cs wait J12`
- Stop or reset your own jobs: `cs kill J12`, `cs clear J12`
- Event log text: `cs log J12 --tail 50`. Each plot in the log is listed with
  its event id; fetch one with `cs log-image J12 <event_id> > fsc.png`.
- Files in a job directory: `cs files J12 [subdir]`; one file:
  `cs download J12 J12_particles.cs > p.cs` (or `--to-pod data/p.cs`)
- An output as a dataset (`.cs`, all result slots unless `--slots`):
  `cs load-output J5 exposures --to-pod data/J5_exposures.cs`.
  In your pod, `python3 -c "from cryosparc.dataset import Dataset; d = Dataset.load('…')"`
  reads it offline. Job directories of your own jobs and of `preprocessing`
  are also readable directly in your pod.
- Import files you made (volumes, masks, particle stacks, …): put them in your **import directory**
  `$IMPORT_DIR` in the pod (it is on the CryoSPARC volume, writable only by you), then create the matching
  import job with a path in it, e.g.
  `cs create import_volumes --param volume_blob_path=/project/agentic_staging/x2_arm1_rep1/mask.mrc --param volume_out_name=mask --param volume_psize=0.91`
  then `cs queue` it. When you create the job (or set the path parameter), the files are **moved** out of
  `$IMPORT_DIR` into the project (no copy is made) and the job points at them, so keep your own copy if you
  need one. Wildcards in the file name work (e.g. `…/stacks/*.mrcs`); only plain files can be imported (no links
  or folders). Small files (up to 2 GiB in total) can also be imported straight from `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1`; they are
  copied. Other paths are refused, and so are parameters that fetch from the internet (e.g. `emdb_id`).
- External jobs (results computed outside CryoSPARC, for example a subset you
  selected in Python):
  ```
  J=$(cs external-create --title "my subset")
  cs external-add-input  $J particle particles J20.particles      # optional, records the source
  cs external-add-output $J particle selected --slots blob,ctf,alignments2D --passthrough particles
  cs external-save       $J selected --from-pod data/selected.cs  # a Dataset you saved in your pod
  ```
  The External job then completes and `J….selected` can be connected to any job like other outputs.
- Refusals print `DENIED: <reason>` and exit with code 13. For example `cs job J9` →
  `DENIED: job J9 is not in an allowed workspace`; `cs set-param J5 …` →
  `DENIED: job J5 is read-only for you: you may change only jobs in your workspace x2_arm1_rep1`;
  `cs queue J12 other_lane` → `DENIED: you may queue only on your lane …`.
  There is no raw API or CLI passthrough.

### Interactive jobs and tools that normally log in to CryoSPARC

There is no CryoSPARC web interface for you. The jobs that are normally
interactive run here without one, in one of three ways:

1. **By parameters** (the job then runs straight through without waiting):
   - Select 2D Classes (`select_2D`): `--param selected_templates=0,3,7` (comma-separated
     class indices to keep), or the auto thresholds `resolution_better_than`, `particle_count_above`.
   - Inspect Particle Picks (`inspect_picks_v2`): the auto-threshold parameters
     (`ncc_score_thresh`, `lpower_thresh_min`, `lpower_thresh_max`, …); see `cs job-spec inspect_picks_v2`.
   - Manually Curate Exposures (`curate_exposures_v2`): the `auto_threshold_*` parameters,
     including `auto_threshold_idx` / `auto_threshold_rejected_idx` (comma-separated exposure indices);
     see `cs job-spec curate_exposures_v2`.
   Interactive job types run on the CryoSPARC master, not on your lane; `cs queue` handles that for you.
2. **Through the job's interactive actions**, once it is queued and shows status
   `waiting`: `cs interact J20 get_class_info`, `cs interact J20 set_class_selected '{"class_idx": 3, "selected": true}'`,
   …, then `cs interact J20 finish`. (Select 2D actions: `get_class_info`, `set_class_selected`, `select_all`,
   `select_none`, `select_invert`, `select_above`, `select_below`, `set_prob_thresh`, `get_prob_thresh`, `finish`.)
3. **Your own selection in Python, saved as an External job** (see above). This
   works for any selection a job type can't express.

To look before you choose, download the class averages or the picks
(`cs load-output`, or read the job directory in your pod), make PNGs in the pod
and pull them back (see *Seeing images*).

Tools that would normally connect to CryoSPARC themselves (for example
cryoFILTER's External Job mode, or cryosparc-tools scripts) can't do that here,
because the pod has no network and you have no CryoSPARC login. Run them on
files in your pod. Your own jobs' and `preprocessing`'s job directories are
readable there, and `cs load-output … --to-pod` gives you any output as a `.cs`
file. Bring results back with an External job (`cs external-save … --from-pod`)
or an import job.

## Compute

- Your pod: 2 × NVIDIA H200 (141 GB) GPUs, 24 CPU cores, 240 GiB RAM (shared between your commands and your CryoSPARC jobs).
  Fast scratch: /scratch in your pod (node-local NVMe, private to you)
- CryoSPARC lane(s) to queue on: your own lane only; `cs queue J` picks it automatically (`cs info` shows its name)

- Your CryoSPARC jobs run on your pod: your lane has exactly one target, your
  pod, with GPUs 0 and 1. Standalone tools you start with `pod run`/`pod bg`
  use the same two GPUs (`CUDA_VISIBLE_DEVICES` is not set; select devices
  yourself, e.g. `CUDA_VISIBLE_DEVICES=1 topaz …`). Nothing stops a CryoSPARC
  job and a tool from using the same GPU at once; check `nvidia-smi` in the pod
  first. CPU cores and RAM are shared the same way.
- Your pod has 2 GPUs; use all of them. They cost nothing extra, and
  work spread over several GPUs finishes sooner. A GPU left idle is wasted when the job at hand could use it
  too (for example a CryoSPARC job's number-of-GPUs parameter, or a tool's
  device option) or when another independent job or tool could run on it at
  the same time.
- The local machine (this run directory) has no GPU for you. Keep local work light.

## Resource use

There is no limit on GPU hours or on tokens in this run. Both are recorded.

Don't spend tokens waiting. Jobs can run for many hours, and checking on a
running job again and again uses tokens without making it finish sooner. To
wait for a CryoSPARC job or a `pod bg` job, run `cs wait J…` or `pod wait NAME`
as a background command (Bash with `run_in_background`, timeout 7200000 ms,
the longest allowed) and carry on, or end your turn: you are told when it
finishes. If the job is still running when that command stops, start another
wait.

## Paths

- Preprocessed micrographs on disk (read only): /project/J3/motioncorrected and .../J4/motioncorrected (read only; CTF results in J5, J6)
- Raw movies (read only): /data/movies/ (read only)
- Your file directory on the server: `/mnt/diffuse-shared/agentic_EM/EXPT_2/runs/arm1_rep1` (visible to CryoSPARC, so
  files there can be imported)
- Python environment in your pod for your own scripts: `python3` in your pod (Python 3.12.16 with numpy, scipy, pandas, matplotlib, mrcfile, starfile, scikit-image, cryosparc-tools 5.0.3 for offline .cs files)

## Installed software

All of it is in your pod (not on the local machine), read only, on your `PATH` there. Run it with `pod run` or `pod bg`.

| Program | Version | Command(s) in the pod | GPU |
|---|---|---|---|
| CryoSPARC (all job types, incl. Micrograph Denoiser, Micrograph Junk Detector, Topaz jobs) | v5.1.2 | through `cs` | yes (your lane) |
| Python 3.12 with numpy 2.5, scipy 1.18, pandas 3.1, matplotlib 3.11, pillow, mrcfile 1.5, starfile 0.5, h5py, scikit-image 0.26, cryosparc-tools 5.0.3 (reading/writing `.cs` datasets offline; no server login) | 3.12.16 | `python3` | no |
| pyem | 0.69 | `csparc2star.py`, `star.py`, `project.py`, `map.py`, `subparticles.py`, `emcalc.py` | no |
| Topaz (standalone; bundled pretrained pickers) | 0.3.20 (torch 2.7.1) | `topaz` | yes |
| crYOLO (general models phosnet 202005, low-pass and denoised: `/mnt/diffuse-shared/agentic_EM/EXPT_2/tools/weights/cryolo/`) | 1.9.9 (TensorFlow 1.15.5) | `cryolo_predict.py`, `cryolo_train.py`, `cryolo_evaluation.py`, `cryolo_boxmanager_tools.py` | yes |
| cryoDRGN | 4.3.1 (torch 2.7.1) | `cryodrgn` | yes |
| RELION (no GUI; no Blush/ModelAngelo/class-ranker weights) | 5.1.1, CUDA build | `relion_refine`, `relion_refine_mpi`, `relion_*` | yes (`--gpu`) |
| RELION, CPU-only build | 5.1.1 | `relion-cpu-env relion_<program> …` | no |
| LocScale (model-free modes and EMmerNet tested; model-based modes use REFMAC5 from CCP4 below, untested here) | 2.4.1 | `locscale` | optional |
| cryoFILTER (weights: Zenodo 22700873 by default; `CRYOFILTER_WEIGHTS_RECORD=23286511` selects v1.1). The `app` GUI and the CryoSPARC-connected mode don't work here (no display, no network) | git 32213ed (torch 2.7.1) | `cryofilter infer …`, `cryofilter filter-particles …`, `cryofilter-inference` | yes |
| DeepEMhancer (models: wideTarget, tightTarget, highRes, masked; pre-installed, `--download` disabled). CryoSPARC's own DeepEMhancer job type isn't set up | git 18727e4 (TensorFlow 2.21) | `deepemhancer -i map.mrc -o out.mrc [-i2 half2.mrc] [-p tightTarget] -g 0` | yes |
| EMReady (bundled models) | 1.3 | `EMReady.sh in.mrc out.mrc -g 0` | yes |
| UCSF ChimeraX (no display: use `--nogui --offscreen`) | 1.12 | `chimerax --nogui --offscreen --exit --script x.cxc` | no |
| Phenix (SBGrid) | 2.1-6048 | `phenix.real_space_refine`, `phenix.mtriage`, `phenix.*` | no |
| CCP4 (SBGrid), incl. REFMAC5, Coot (no display) | 9.0.017 (Refmac 5.8.0431) | `refmac5`, `ccp4-python`, … | no |

**Not installed or not usable here:** graphical interfaces of any program (no display); RELION's Blush, ModelAngelo and class-ranker models; crYOLO's JANNI denoising model; CryoSPARC's built-in DeepEMhancer job (use the standalone `deepemhancer`).

## Seeing images

You can look at PNG, JPEG and other image files in your run directory with
the Read tool. Make them in your pod with Python (matplotlib uses the `Agg`
backend there) and copy them back with `pod pull`. For example:

```
pod push make_pngs.py scripts/
pod run 'cd $WORK_DIR && python3 scripts/make_pngs.py'      # writes $WORK_DIR/png/*.png
pod pull png .                                               # -> ./png/*.png, then Read ./png/…
```

- A micrograph: `mrcfile.mmap(path).data`, bin it (e.g. mean over 8×8 blocks),
  clip to the 1st–99th percentile, `plt.imshow(..., cmap="gray")`, `plt.savefig("….png")`.
- 2D class averages: the job's `*_class_averages.mrc` (in its job directory, or
  `cs load-output J… class_averages`) is a stack; show it as a grid of `imshow` panels.
- A map: central slices or projections along x, y and z with `imshow`. An
  isosurface: `skimage.measure.marching_cubes(volume, level)` and matplotlib's
  `Poly3DCollection` in a 3D axis.
- A map with UCSF ChimeraX (offscreen): write a script, e.g. `render.cxc` with
  `open map.mrc` / `volume #1 level 0.02` / `view` / `save png/map.png width 800 height 800 supersample 3` / `exit`,
  then `pod run 'cd $WORK_DIR && chimerax --nogui --offscreen --exit --script render.cxc'`.
- Plots CryoSPARC already made (FSC curves, histograms, …): `cs log J…` lists
  them; `cs log-image J… <event_id> > fsc.png`.
- Any plot of your own data: matplotlib in the pod.

## Network

No web access. Software can't be installed during the run.
