# 04 — Environment and runtime (D1, D2, D6)

## D1 — Environment inventory (`reports/environment.md`)

Record:
- **actl:** version, how it authenticates, and its real subcommands for
  creating, deleting and listing pods, executing in a pod, copying files, and
  reading logs (`actl --help`). Never write credentials into the report;
- **cryosparc-tools:** where it is installed globally on the server (find it
  from inside a pod: try `python -c "import cryosparc, sys;
  print(cryosparc.__version__, cryosparc.__file__, sys.executable)"` with the
  default interpreter, any module system (`module avail`), and shared conda
  environments), its version, and whether its minor version matches the
  CryoSPARC server;
- CryoSPARC version, lanes and their GPUs, and how jobs can be routed to an
  arm's pod GPUs;
- the Claude Code version (local) and the model ID to pin;
- the pod image or spec and its digest, and the local sandbox image if any;
- inside a test pod: GPUs visible (`nvidia-smi`; expect 4), CPU, RAM,
  scratch, mounts;
- for every tool the guidance mentions (Micrograph Denoiser and Micrograph
  Junk Detector need CryoSPARC ≥ 4.7; cryoFILTER with weights downloaded in
  advance; RELION; Topaz; crYOLO; cryoDRGN; pyem; UCSF ChimeraX; Phenix;
  LocScale; DeepEMhancer; EMReady): installed or not, version, and a one-line
  check that it runs.

List every tool the guidance describes that isn't available. The curator
decides whether to remove those units or note them; you don't edit the
guidance.

## D2 — Preprocessing check (`reports/preprocessing.md`)

Through the broker, as a test run scoped to `setup_test`, record:
- the number of micrographs, and the job types and IDs of the motion and CTF
  jobs;
- whether the two collection sessions (20210311, 47.87/50.74 e/Å²) are
  separate exposure groups;
- whether the raw movies referenced by the micrographs are reachable (the
  guidance's Reference Based Motion Correction needs them);
- pixel size, voltage and Cs as stored;
- anything unusual.

Don't write any processing advice in this report. It goes to the PI, not to
agents.

## Control host (where the "local" side runs)

"Local" in these specs means the **control host**: the machine that runs the
launcher, the gateway and every run's Claude Code sandbox. It must not be the
PI's laptop. Runs last hours to days with no caps, and closing a laptop would
stop all three arms. Requirements:

- **Always on**, with a stable connection, and the `agentic_EM` repo synced to
  it.
- **actl** installed and authenticated as the gateway user, able to create and
  delete pods and exec in them.
- **Outbound HTTPS** to the Anthropic API.
- **Per-run OS users or rootless containers**, so each run's sandbox is
  separate (spec/00, spec/03 R1).
- Modest CPU, RAM and disk: transcripts, logs and copied deliverables. No GPUs
  needed; GPUs are in the pods.

Candidates, in order of preference (the PI chooses; record it in `site.yaml` →
`control_host`):
1. An always-on lab workstation or server login node with actl access.
2. A long-lived CPU-only **control pod** on the same cluster, if pods may run
   for days, reach the Anthropic API, and create other pods (in-cluster
   credentials or actl inside). Check the pod lifetime and eviction policy.
3. A small cloud VM with actl and network access to the cluster.

**Workstation compute.** The workstation is powerful (it has an RTX 4090), and
agents run their light commands there: scripts, file handling, rendering
images. To keep arms equal and the comparison clean, all GPU processing goes
to each arm's pod. Hide the workstation GPU from run users
(`CUDA_VISIBLE_DEVICES=""` in their environment, or no access to the device),
and give each run user equal CPU and RAM limits (for example systemd slices
or cgroups), so one busy arm can't slow the others.

**Surviving interruptions.** The launcher runs under a supervisor (systemd user
service, or tmux/screen at minimum) and keeps its state in
`harness/results/state.json`: which runs are done, running or pending, and each
run's session ID and pod name. After a restart it picks up where it left off.
Runs whose Claude Code process died are resumed with `CONTINUE.txt` (counted as
a continuation). Pods that are still running are re-attached, not recreated.

**The PI works through VS Code (with Claude Code), but runs must not depend
on it.** Use VS Code Remote-SSH (or the equivalent) to open `agentic_EM` *on the
control host*, so editing, the setup agent and status checks all happen there.
The arms themselves must never run inside the VS Code session, its integrated
terminal or a Claude Code chat: those stop when VS Code disconnects or the
laptop sleeps. Provide `harness/launch.sh`, which starts the launcher as a
supervised background service and returns immediately:
- preferred: a systemd **user** service, with `loginctl enable-linger <user>`
  so it keeps running after the PI logs out and comes back after a reboot;
- fallback: a detached `tmux` session (survives disconnects, not reboots;
  the state file then lets a manual relaunch resume).
Test it (acceptance test H12): start a test run, close VS Code and disconnect
the laptop for an hour, reconnect, and confirm with `status.sh` that the run
kept going.

**Checking in from the laptop.** Provide a read-only status command, for
example `harness/status.sh`, that prints each run's state, elapsed time, GPU
hours, tokens so far and last activity. Run it on the control host over
ssh/actl. Optionally, send a notification (email or chat webhook, configured in
`site.yaml`) when a run finishes, fails or needs attention.

## Local sandbox (one per run) and pod (one per arm, fresh per replicate)

See spec/00 for the topology.

- **Same images for every run.** The local sandbox has Claude Code at the
  pinned version and the `pod` and `cs` commands. The pod image has
  everything from D1 that runs on the server: cryosparc-tools (global),
  ChimeraX, cryoFILTER with pre-downloaded weights, the Python stack and so
  on. Pre-download all model weights, because there's no web access.
- **Pod lifecycle:** the launcher creates the run's pod (4 GPUs, the run's UID,
  the mounts from `site.yaml` → `pods.mounts`) before starting Claude Code, and
  deletes it after collecting results. The next replicate of that arm gets a
  new pod. The three arms run at the same time.
- **Network:** the local sandbox reaches only the Anthropic API (which Claude
  Code needs) and the gateway. The pod reaches only the CryoSPARC master and
  the shared filesystem.
  No web search or fetch, and no package installation at run time. Also deny
  `WebFetch` and `WebSearch` in `.claude/settings.json`. Without this, an arm
  could fetch the original case study and get the guidance in a different
  structure, which would break the comparison. If the PI wants web access,
  give it to every arm, and record it.
- **Fresh Claude Code configuration per run:** a separate `HOME`, or
  `CLAUDE_CONFIG_DIR` if the installed version supports it. Then no user-level
  CLAUDE.md, settings, memory or earlier sessions carry over.
- **Mounts:** as in `spec/03` R5. Locally: the run directory only. In the pod:
  `{WORK_DIR}` writable; the preprocessing data and raw movies read-only;
  nothing else from the project or from other runs.
- **Permissions inside the sandbox:** Claude Code runs headless, so tool
  approval prompts can't be answered. Use the mode the installed version
  provides for unattended runs (for example skipping permissions inside the
  sandbox). The sandbox and the broker are what enforce the limits.

## Launcher (D6)

For each run:
1. Create the local sandbox and the run's UIDs; create the run's pod with
   `pods.create_command`; wait until it is ready and shows 4 GPUs.
2. Start Claude Code headless in the run directory with the pinned model and
   the contents of `KICKOFF.txt` as the prompt. Capture the full event stream
   (for example `claude -p … --model <id> --output-format stream-json
   --verbose`; check the flags against the installed version).
3. **Continuation:** if Claude Code exits before `{WORK_DIR}/DONE` exists,
   resume the same session with `CONTINUE.txt`, up to `limits.max_continuations`.
   The same rule applies to every arm.
4. **No caps, full accounting.** Don't cap GPU hours, tokens or wall-clock time
   (`limits` in `experiment.yaml`). Record, per run:
   - **GPU hours:** for every CryoSPARC job, GPUs used × (end − start), from
     job records through the broker; plus standalone GPU tools in the pod
     (sample `nvidia-smi` in the pod, or the pod's GPU metrics if the cluster
     provides them); summed per run. Also record pod lifetime × 4 GPUs as the
     GPU hours allocated.
   - **Tokens:** per agent and per model call (input, output, cache read, cache
     write), from the Claude Code stream, including subagents; summed per run.
   - **Wall clock:** start, end, total; number of continuations.
   - **CryoSPARC jobs:** count and types.
   - **Disk:** space used by the run's job folders on `/mnt/cryosparc-data` and
     its folder under `/mnt/diffuse-shared/agentic_EM/`. The monitor warns the PI
     when free space on `/mnt/cryosparc-data` gets low; it doesn't stop runs.
   If the PI later sets a safety stop, it must be the same for every run and
   recorded as the exit reason when it triggers.
5. **Record:** start and end times, the model ID actually reported in the
   stream, the Claude Code version, the image digest, number of continuations,
   exit reason, and the SHA-256 of the run directory as launched.
6. Copy the transcript, the gateway log slice (broker and `pod` calls) and
   `{WORK_DIR}/deliverables` to `results/arm{N}_rep{M}/`, then delete the pod.
7. **Scheduling:** start the three arms at the same time; within an arm, start
   replicate M+1 only after replicate M is collected and its pod deleted.

Launch order follows `spec/01`.
