Pre-launch check for the agentic cryo-EM experiment in `agentic_EM/EXPT_1/` (the current folder; paths are relative to it). Don't
change anything and don't launch anything. Only inspect and report.

Answer GO or NO-GO, with a reason for every NO:

1. `python harness/render_runs.py --out harness/runs` exits cleanly (no
   `<<FILL`, sources hashed, library identical across runs).
2. Every acceptance test in `harness/spec/05` is recorded as passed in
   `harness/reports/setup_report.md`, with evidence.
3. The run users, the observer user and the gateway user exist; run users can't read the
   gateway's secrets, actl credentials, each other's run directories, or
   `harness/results/` or `harness/reports/`. Tests K1–K3 and O1–O3 passed.
4. No test pods are left running on PRISM; the `canary_ws` workspace exists.
5. `harness/launch.sh` and `harness/status.sh` exist, and the launcher runs as
   a supervised service that survives logout and reboot (test H12 passed).
6. Every arm gets the same model, Claude Code version, pod image, 4 GPUs, and
   the same KICKOFF/CONTINUE text (compare hashes in
   `harness/runs/runs_manifest.json`).
7. Claude account: how runs authenticate, and the usage or rate limits that
   could throttle three arms running at once.

End with the exact command I should run to launch.
