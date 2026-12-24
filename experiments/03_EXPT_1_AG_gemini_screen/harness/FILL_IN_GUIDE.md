# Fill-in guide

For the PI, or the LLM running on the server, filling in the site-specific
details. There are three places to fill. Every gap is marked `<<FILL: …>>`, and
`render_runs.py` refuses to render real runs until none remain.

| File | Who reads it | What goes in |
|---|---|---|
| `config/site.yaml` | Setup agent and `render_runs.py`; the `agent_facing` block also reaches every agent | Server facts: CryoSPARC, cryosparc-tools (global location), actl access, pods (4 GPUs each), paths, Claude Code, isolation |
| `config/experiment.yaml` | Setup agent and `render_runs.py` | Launch-order seed; the result of acceptance test H4 |
| `templates/TOOLS.md` | **Every agent, in every arm** | Prose sections on how to use the platform; written after the broker is built |

Check progress with `python render_runs.py --out runs_dry --dry-run`. It lists
the unfilled fields and still renders, so you can read the result.

## Rules

1. **No secrets anywhere.** License IDs, passwords and API keys stay in a file
   that only the broker can read. Put that file's *path* in
   `cryosparc.credentials_file`. The render fails if that path appears in
   TOOLS.md.
2. **TOOLS.md is about the platform, not the science.** Describe what is
   installed and how to use it. Give no parameter suggestions, no workflow and
   no dataset facts: those belong to the controlled reference library.
3. **One version for all arms.** TOOLS.md and the `agent_facing` values are
   identical in every run; per-run values (`{PROJECT}`, `{WORKSPACE}`,
   `{WORK_DIR}`) are filled in automatically.
4. **Write what is true on this server**, checked by running it, not what
   should be true.

## Already decided

- **Where things run** (spec/00): agents run locally and reach the server only
  through scoped `pod` and `cs` commands served by a gateway; nobody but the
  gateway uses `actl` directly.
- **Pods:** one pod per arm with 4 GPUs (`pods.gpus: 4`). The three arms run
  in parallel. Each arm's replicates run one after another, each in a freshly
  created pod with its own UID.
- **cryosparc-tools** is installed globally on the server; the setup agent
  finds it and fills `cryosparc_tools.*`.
- **No caps on GPU hours, tokens or wall-clock time; everything is counted.**
  `experiment.yaml` → `limits` and `accounting`. Agents are told there's no
  limit and that use is recorded.
- **Access:** an agent may look only in `preprocessing` (read only) and its own
  workspace `armN_repM`, plus its run and work directories. TOOLS.md states
  this to the agents already; the broker and file permissions enforce it.

## `config/site.yaml`, field by field

| Field | How to find it |
|---|---|
| `cryosparc.version` | `cryosparcm status` (look for the version), or the web UI footer |
| `cryosparc.master_host`, `base_port` | `cryosparcm status`; `CRYOSPARC_MASTER_HOSTNAME` and `CRYOSPARC_BASE_PORT` in `cryosparc_master/config.sh` |
| `cryosparc.project_uid`, `project_dir` | Web UI project page, or `cryosparcm cli "list_projects()"` |
| `preprocessing_workspace_uid` | Web UI, or `cryosparcm cli "list_workspaces('P…')"`; title must be `preprocessing` |
| `preprocessing_output_jobs` | The job(s) in `preprocessing` whose outputs agents start from (normally the Patch CTF Estimation job, or a curation job after it) |
| `cryosparc.lanes` | `cryosparcm cli "get_scheduler_lanes()"` |
| `cryosparc.credentials_file` | Where you keep the license ID, user email and password used by the broker; restrict it to the broker user (`chmod 600`) |
| `cryosparc_tools.global_location`, `version` | Inside a test pod (through actl): `python -c "import cryosparc, sys; print(cryosparc.__version__, cryosparc.__file__, sys.executable)"`; if that fails, check `module avail`, shared conda environments (`conda env list`), and the CryoSPARC installation. The minor version must match the server |
| `access.actl_*` | `actl --version`, `actl --help` and the help of each subcommand; site documentation. Record the real commands for create, delete, list, exec, copy and logs. Credentials: path only |
| `access.gateway_user`, `gateway_to_cryosparc` | The local user the gateway runs as; whether the CryoSPARC master's port is reachable from the local machine or only from pods |
| `pods.gpu_model` | Inside a test pod: `nvidia-smi --query-gpu=name,memory.total --format=csv` (expect 4 GPUs) |
| `pods.cpu_cores`, `ram_gb`, `local_scratch` | Inside a test pod: `nproc`, `free -g`, `df -h`; or the pod spec |
| `pods.image`, `run_as`, `mounts`, `create_command` | The pod spec the launcher will use; same image (digest) for all arms; per-run UID; mounts as in spec/03 R5 |
| `pods.cryosparc_gpu_route` | How a CryoSPARC job from run `armN_repM` gets that arm's GPUs (e.g. the pod registered as a worker in its own lane); check with `get_scheduler_lanes()` / `get_scheduler_targets()` |
| `compute.ssd_cache` | `CRYOSPARC_SSD_PATH` in the worker config, and its size |
| `paths.raw_movies_dir` | Where the EMPIAR-10853 movies and gain references are, or `not available` |
| `paths.preprocessed_micrographs_dir` | The `preprocessing` job directories inside `project_dir` holding the micrographs |
| `paths.work_root`, `runs_root`, `results_root` | Directories you choose; `work_root` must be readable by the CryoSPARC server |
| `claude_code.binary`, `version`, `model` | On the local machine: `which claude`, `claude --version`; the exact model ID to pin |
| `isolation.*` | How runs are separated locally (user, container) and on the server (per-run UID in the pod, permissions/ACLs), and how Claude Code reaches the Anthropic API |
| `agent_facing.*` | The subset agents see. Repeat values from above where noted. `cryosparc_client` and `pod_client` describe the gateway commands agents use (e.g. `cs`, `pod`), not cryosparc-tools or actl themselves |

## `config/experiment.yaml`

| Field | Value |
|---|---|
| `experiment.launch_order_seed` | Any integer; record it |
| `agent.subagents_inherit_claude_md` | `true` or `false`, from acceptance test H4 (spec/05) |
| `experiment.replicates` | Default 3; change if the PI decides otherwise |

## `templates/TOOLS.md` sections

Fill these once the broker is built and the acceptance tests pass:

- **CryoSPARC: how agents drive it.** Every client operation with a short,
  working example, plus what a denied call returns.
- **Interactive jobs and credentialled tools.** How Select 2D Classes, Inspect
  Picks and Manually Curate Exposures are handled here; how tools such as
  cryoFILTER bring results back.
- **Your pod.** How to run commands in the pod (including long ones in the
  background), copy files to and from it, and what a refused call looks like.
- **Compute.** How CryoSPARC jobs and standalone GPU tools share the pod's 4
  GPUs (devices, wrappers).
- **Installed software.** One line per program: name, version, command, GPU or
  not. Mark anything the reference library mentions that isn't installed.
- **Seeing images.** How to make and view PNGs of micrographs, class averages,
  maps and plots.

Test every example you write in TOOLS.md from a run sandbox, through `pod` and
`cs`, before rendering.
