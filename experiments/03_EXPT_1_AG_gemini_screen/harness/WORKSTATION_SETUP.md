# Workstation setup (for the PI, about 15 minutes)

The workstation is the **control host**: it runs the setup agent now, and later
the launcher, the gateway, the monitor and all three arms' Claude Code
sessions, 24/7. GPU work happens in PRISM pods, reached through actl. Your
laptop only connects in with VS Code.

## 1. Before you start, check

- `claude --version` works, and you're logged in to the PRISM Claude account.
- `actl` works with your PRISM login (for example `actl --help`, and listing
  your pods or namespace).
- You have `sudo` on the workstation. The setup agent will need you to run a
  few `sudo` commands to create users; it will ask first.
- Power settings: **automatic suspend off**. Screen blanking is fine.

## Your project, for reference

- CryoSPARC web UI: https://cryosparc.example.org
- Project: **P2**, at
  `/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853`
- Preprocessing workspace: **P2-W1** (jobs P2-W1-J*). The arms read it and
  never change it.
- Each run gets its own workspace in P2: `arm1_rep1` … `arm3_rep3`.
- Raw data: `/mnt/cryosparc-data/raw/EMPIAR-10853/` (3.7 TB, 12,299 .tif movies
  and 2 gain references). Read only.
- CryoSPARC outputs: inside the P2 project directory, on the same
  `/mnt/cryosparc-data` volume as the raw data, so disk space is shared.
- Analysis area: `/mnt/diffuse-shared/agentic_EM/`. Each run writes only to
  its own folder, `EXPT_1/runs/armN_repM/`.

These are already filled into `harness/config/site.yaml`; the setup agent
verifies them.

## 2. Get the files onto the workstation

Nothing needs to be on your laptop. In VS Code on the laptop, use
Remote-SSH to connect to the workstation, open a terminal there, and run:

```bash
cd /path/to/Projects/PRISM/agentic_EM      # your agentic_EM folder
# Your existing repo (README.md, notes/, scripts/), however it is hosted, e.g.
#   git clone <your-repo-url> .
# or drag the files into VS Code's Explorer, which uploads them to the workstation.

# This package: drag EXPT_1.zip into agentic_EM in VS Code's Explorer, then:
unzip EXPT_1.zip && rm EXPT_1.zip          # creates agentic_EM/EXPT_1/
mkdir -p EXPT_1/harness/{runs,results,reports,logs}
mkdir -p ~/.agentic_em_private && chmod 700 ~/.agentic_em_private
```

From now on, pods are launched only from the workstation, by the harness.
Stop launching pods from the laptop.

Result:

```
agentic_EM/
├── README.md  notes/  scripts/      yours, unchanged
└── EXPT_1/                          this experiment
    ├── guidance_library/            reference library + paper
    └── harness/
    ├── SETUP_BRIEF.md  FILL_IN_GUIDE.md  WORKSTATION_SETUP.md
    ├── prompts/                     what you paste into Claude Code
    ├── spec/  config/  templates/  render_runs.py
    ├── runs/  results/  reports/  logs/   (git-ignored; filled later)
~/.agentic_em_private/               temporary drop for secrets; the setup agent
                                     moves them to the gateway user and empties it
```

Don't put passwords or tokens in the repo. If the setup agent needs one (the
CryoSPARC login for the broker, for example), it asks you to put it in
`~/.agentic_em_private/` yourself.

## 3. Start the setup agent

1. On the laptop, VS Code → Remote-SSH → the workstation → open `agentic_EM/EXPT_1`.
2. Open Claude Code there (the extension or the terminal). It runs on the
   workstation, not the laptop.
3. Paste `harness/prompts/01_setup_agent.md` (inside `EXPT_1`).

The setup agent starts by **interviewing you**, a few questions at a time:
where the CryoSPARC project and `preprocessing` workspace are, the analysis or
work directory on PRISM, where the raw movies went, how you launched pods
before, where cryosparc-tools is, and so on. It checks each answer itself
before relying on it. Then it works phase by phase and stops at checkpoints. If you close VS Code, nothing is lost: start a new Claude Code session
and paste `harness/prompts/02_setup_resume.md`.

## 4. How the arms run (not in VS Code)

You use **one** VS Code window: for the setup agent now, and later for checking
in. The arms don't get VS Code windows or interactive Claude Code sessions.
The launcher runs all three as background processes on the workstation (one
headless Claude Code process per run, each as its own Linux user), under a
system service. That way they keep running when VS Code disconnects, never
wait for a click, and are all started and resumed the same way.

To watch them: `harness/status.sh` for a summary, `tail -f
harness/logs/<run>.log` for one run's live activity, or the observer prompt for
a written report.

## 5. Later

- Pre-launch go/no-go: `harness/prompts/03_prelaunch_check.md`.
- Launch: `harness/launch.sh`, built by the setup agent. It starts everything as
  a background service; then you can disconnect.
- Check in any time: `harness/status.sh`, or the read-only observer
  (`harness/prompts/04_observer.md`).
