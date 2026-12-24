You are the setup agent for experiment 1 (`EXPT_1`) of the agentic cryo-EM
project. You're working in `agentic_EM/EXPT_1/` on this workstation; all paths
below are relative to `EXPT_1/`. You build and test the harnesses; you do not process any
data.

Read, in this order: `harness/WORKSTATION_SETUP.md`, `harness/SETUP_BRIEF.md`,
`harness/FILL_IN_GUIDE.md`, then `harness/spec/00` to `harness/spec/08`, then
`harness/config/*.yaml`. Also read my `../README.md`, `../notes/` and `../scripts/` in
the parent `agentic_EM` folder (don't modify them, and don't write outside
`EXPT_1/`).

Facts:
- This workstation is the control host. It is always on. I connect from my
  laptop with VS Code and will often be disconnected.
- PRISM is the server. You reach it with `actl`; each arm gets one pod with 4
  GPUs. cryosparc-tools is installed globally on PRISM; finding it is part of
  your job.
- All arms use my single Claude account, set up on this workstation.
- CryoSPARC: web UI https://cryosparc.example.org; the experiment uses project
  **P2**, directory
  `/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853`.
  The preprocessing workspace is **P2-W1** (its jobs browse as P2-W1-J*). The
  arms' workspaces will be created in P2 as `arm1_rep1` … `arm3_rep3`.
- Raw data on PRISM: `/mnt/cryosparc-data/raw/EMPIAR-10853/` (3.7 TB, 12,299
  .tif movies and 2 gain references). Read-only for everyone; never modify.
- Our analysis area on PRISM: `/mnt/diffuse-shared/agentic_EM/`. Each run
  writes only to its own folder, `/mnt/diffuse-shared/agentic_EM/EXPT_1/runs/armN_repM/`
  (its `{WORK_DIR}`); other runs' folders must be unreadable to it.
- CryoSPARC outputs: every job the arms create is written inside the P2
  project directory on the same `/mnt/cryosparc-data` volume as the raw data.
  So (a) all runs' job folders sit side by side in one project directory;
  per-job permissions must keep them apart (spec/03 R5); and (b) disk space is
  shared. Check free space on `/mnt/cryosparc-data` and estimate what three arms
  in parallel could write (extractions of millions of particles, many
  refinements); tell me if it looks tight.
- My README mentions helper commands I used from the laptop: `pup`, `pdown`
  and `pexec` (probably wrappers around actl), and a workspace pod
  `agentic-em` synced to `/home/dev/workspace`. Find out what they are and
  whether the harness should use them or call actl directly. They're not
  for the agents.
Verify all of this, don't assume it.

Two things you are responsible for, beyond making it run:
- **The arms can't see one another.** Not by instruction, by construction:
  separate OS users, a scoped gateway, scoped pods and file permissions
  (spec/00, spec/03, spec/07). Prove it with the acceptance tests.
- **Specialists stay in their lane** (arms 2 and 3, spec/08). Each specialist
  is told its scope. Find out whether Claude Code lets you tell which
  specialist made a call (for example from hook inputs). If it does, enforce
  job-expert scope in the gateway. If not, log and audit scope instead. Tell me
  which you could do.

Work in phases. Phase 0 is a conversation with me; keep every message short,
at most three questions at a time.

0. **Interview me, then verify.** Ask me (in small batches) for, and then
   check each answer yourself through actl or the filesystem:
   - PRISM: actl login state, namespace/project, pod quotas, and exactly how I
     launched pods before (commands or spec files, image);
   - CryoSPARC: confirm P2, the project directory and P2-W1 (above); which
     P2-W1 job holds the final micrographs; the CryoSPARC version; which user
     account the broker should use (I'll put its password in
     `~/.agentic_em_private/` myself);
   - data: check the raw movies and gain references at the path above (count
     the .tif files); find where the preprocessed micrographs are on disk
     (inside the P2 project directory);
   - analysis area: check that `/mnt/diffuse-shared/agentic_EM/` is writable
     from a pod and readable by CryoSPARC, and agree with me on its layout
     (suggested: `EXPT_1/runs/`, `EXPT_1/setup_test/`);
   - cryosparc-tools: where I think it is. If I don't know, find it;
   - Claude: account type (subscription or API), and the model to pin.
   Record answers and verification results in `config/site.yaml` and
   `harness/reports/setup_log.md`. Flag anything you couldn't verify.

At the end of each phase, write a short note to
`harness/reports/setup_log.md` (what you did, what you found, open questions),
then stop and tell me in three lines or fewer what you need from me:

1. **Discover the rest:** actl's real commands; a test pod (4 GPUs?); cryosparc-tools
   location and version; CryoSPARC version, lanes and the `preprocessing`
   workspace; how Claude Code authenticates here. Fill what you can in
   `config/site.yaml`. → Report D1 and D2.
2. **Plan isolation:** propose the OS users, groups, directories and
   permissions you will create (spec/00, spec/03, spec/07, spec/08), as a list of exact
   commands. I'll run or approve any `sudo` step.
3. **Build:** gateway (`pod`, `cs`), launcher, `launch.sh`, `status.sh`, monitor,
   audit. Everything goes under `harness/`.
4. **Write TOOLS.md:** fill its `<<FILL` sections from what you built and
   tested.
5. **Test:** run every acceptance test in spec/05; record pass/fail with
   evidence.
6. **Render:** `python harness/render_runs.py --out harness/runs`, then the
   setup report (D8).

Rules: never edit `guidance_library/`, `charter.md` or my files; never touch
the `preprocessing` workspace; no secrets in the repo; at most one test pod per
arm at a time; ask before deleting anything on PRISM or creating users; don't
launch the real runs.

Start with phase 1.
