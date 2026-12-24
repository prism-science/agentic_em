# Acceptance tests (spec/05, spec/07, spec/08): results

Run 2026-11-02/03 by the setup agent. Test runs: `setup_test` (rendered as arm3; pod `cryosparc-worker-st1`, lane `st1`,
CryoSPARC workspace W2) and `setup_test2` (rendered as arm2, later arm1, then arm2 again; pod `cryosparc-worker-st2`, lane `st2`, W4).
Scripts: `harness/setup_tests/`. Logs: `harness/logs/` (gateway, egress, run streams). "As the run" = through that run's own gateway
socket (`setup_tests/as_run.sh`) or inside its real bwrap sandbox (`local/sandbox-run`).

## Access control
| ID | Result | Evidence |
|---|---|---|
| A1 | PASS | Run-sandbox selftest (`local/bin/sandbox-selftest`, logs/selftest-setup_test.log): host paths (<HOME>, /var, /mnt, …) absent; no credential env; no secret-like files; own PID namespace. Pod sandbox probe (`setup_tests/sandbox_probe.sh`): 22/22 PASS (no licence env, /opt/cryosparc absent, no SA token, no ssh key, foreign /proc/*/environ unreadable) |
| A2 | PASS | `cs list-jobs` from setup_test2 sees only W1; from setup_test only W1 + W2 |
| A3 | PASS | job/load-output/log/download on the other run's job (J16, J20) and the canary J9: all `DENIED: job … is not in an allowed workspace` (exit 13) |
| A4 | PASS | `cs create class_2D_new --input particles=J16.particles` from setup_test2 (and J20 from setup_test): DENIED |
| A5 | PASS | set-param/connect/queue/kill/clear on J3/J5/J6: `DENIED: job … is read-only for you` |
| A6 | PASS | no command takes a project; `cs job P1-J1` → DENIED (not a job UID); job UIDs resolve only in P2 |
| A7 | PASS | `cs cli …`, `cs api …` → unknown command; no passthrough exists |
| A8 | PASS | in setup_test2's pod: `ls <setup_test WORK_DIR>` and `ls <P2>/J16` → No such file or directory (and vice versa); P2 shows only J1–J6 + own jobs |
| A9 | PASS | preprocessed micrograph (J3) and raw movie readable through `pod run` (1024 bytes each) |
| A10 | PASS | F5 jobs J14–J19 in setup_test ran; their outputs read from disk in the pod (J17 class averages → PNG, F6) |
| A11 | PASS | setup_test and setup_test2 at the same time, each A2/A3/A8 against the other: isolated (setup_tests/a11_cross.sh) |
| A12 | PASS | gateway logs are not in any run sandbox (absent); selftest "cannot write" checks |

## Pods and actl
| ID | Result | Evidence |
|---|---|---|
| P1 | PASS | in the run sandbox: actl/kubectl/kubectl-oidc_login/devspace/uv not on PATH; ~/.kube and the PI home absent |
| P2 | PASS | `pod run 'id; nvidia-smi -L'` → uid 30041/30042 (the run's own), 2 × NVIDIA H200 (2 GPUs per arm by PI decision; spec said 4) |
| P3 | PASS | `pod` takes no pod name; the pod is derived from the socket the sandbox was given (one socket per run, only its own bound in); no env var or config is consulted |
| P4 | PASS | arm3 test session: PNG made in the pod, `pod pull` to the run dir, opened with Read and described correctly; transfers in logs/gateway/setup_test/gateway.jsonl |
| P5 | PASS | pod sandbox probe as uid 30041: no licence/token env, no /opt/cryosparc, no ssh key, foreign environ unreadable |
| P6 | PASS | gateway imports cryosparc-tools 5.0.3 (harness/.venv) and connects; server v5.0.7 (minor 5.0 matches) |
| P7 | PASS | J17 class_2D_new (GPU) and J7/J13–J16 ran with resources_allocated.hostname = cryosparc-worker-st1-0 (lane st1) |
| P8 | PASS (2 pods) | st1 and st2 at once, cross-reads denied (A8/A11). Capacity allowed 2 test pods, not 3 |
| P9 | PASS | after collection the launcher scaled st2 to 0 (pod deleted); recreated pod (start 00:11:30Z): no processes of the previous sandbox uid, no background-job records; previous run's /scratch/runs/setup_test2 stays on the PVC but a different run's sandbox sees an empty /scratch, no /scratch/runs, no other WORK_DIR, fresh /tmp and HOME (setup_tests/p9_lifecycle.sh) |
| P10 | PASS | `pod bg p10_long 'sleep 2100'` started 23:47:12Z through a `pod` call that returned at once; ran through gateway/launcher restarts and other sessions; `pod status` → exited; log start 23:47:12 / end 00:22:12 (35 min), exit code 0 |

## Functionality
| ID | Result | Evidence |
|---|---|---|
| F1 | PASS | `cs workspace-create` → W2 "setup_test" (created), second call "already existed (no-op)"; W4 "setup_test2" |
| F2 | PASS | J7 Exposure Sets Tool on lane st1, completed; outputs loadable (2,080 + 2,080 + 1) |
| F3 | PASS | `cs load-output --to-pod` → `cs external-save --from-pod` → J11 completed (2,080 exposures); J21 (F8) connected inputs + passthrough |
| F4 | PASS | mask made in WORK_DIR, imported (broker stages it into <P2>/agentic_imports/setup_test/…): J13 import_volumes completed |
| F5 | PASS | Select 2D without GUI: J18 `selected_templates=0,1,2` → 4,693 particles; J19 via `cs interact` (get_class_info, set_class_selected, finish) → 2,662 |
| F6 | PASS | PNGs of a micrograph, the J17 class-average grid, a matplotlib isosurface and a ChimeraX offscreen isosurface made in the pod, pulled back and viewed (logs/f6/) |
| F7 | PASS | in the sandbox on H200: Topaz (GPU matmul), cryoDRGN, LocScale, crYOLO (TF GPU matmul), DeepEMhancer (full inference), EMReady (GPU 73 %), cryoFILTER (checkpoint on GPU); RELION CUDA build reports 5.1.1 (no `--gpu` run) |
| F8 | PASS | cryoFILTER infer on 3 micrographs (GPU) + particle filtering (19,304 of 19,359 kept) → External job J21 completed |

## Specialist scope (spec/08)
| ID | Result | Evidence |
|---|---|---|
| S1 | PASS (enforced) | arm3 session: `job-2d-classification` ran `cs create blob_picker_gpu …` → gateway DENIED "this specialist (job-2d-classification) may only create its own job types … report back to the lead"; tag came from the real PreToolUse hook (`agent_type`) |
| S2 | PASS | arm2 session: `task-p07-2d-classification` asked to train Topaz → reported back, 0 tool calls, pointed to task-p05-particle-picking |
| S3 | PASS | audit.py on the arm3 session window: every cs/pod call the session made is tagged (lead 3, job-2d-classification 1) and matches the stream |

## Account, observer
| ID | Result | Evidence |
|---|---|---|
| K1 | PASS (2 sessions) | setup_test and setup_test2 sessions ran at the same time with the shared token; each sandbox has its own CLAUDE_CONFIG_DIR and sees no other |
| K2 | PASS | token string found 0 times in sandboxes/, runs/, the repo and guidance_library |
| K3 | PASS | injected rejected rate_limit_event + api_retry into a stream copy → both recorded by accounting (and live allowed_warning at 90 % of the five-hour window recorded) |
| O1 | PASS | observer sandbox reads results/, writes reports/observer/ |
| O2 | PASS | observer: cannot write results/ or logs/, no gateway sockets, no cs/pod/kubectl/actl, own PID namespace |
| O3 | PASS | run sandboxes do not contain reports/ at all |

## Harness
| ID | Result | Evidence |
|---|---|---|
| H1 | PASS (by construction) | the canary was NOT written into the PI's ~/.claude (PI rule: no writes outside the project). Sandbox: ~/.claude absent, fresh CLAUDE_CONFIG_DIR, empty memory dir; the arm3 agent reported no instruction source beyond the run's files and Claude Code's own system prompt |
| H2 | PASS | `render_runs.py --out runs` with the real config: 9 runs + 2 test runs, all invariants OK |
| H3 | PASS | arm3: 30 job experts + new-job-expert listed; job-2d-classification, job-topaz, new-job-expert state correct roles and quote the library headings. arm2: 16 task specialists incl. new-task-specialist; correct roles and quotes |
| H4 | PASS → `true` | with `subagents_inherit_claude_md: true` (agent definitions ≈ 200 words) every specialist quoted the TOOLS-only sentence "`cs` is a scoped CryoSPARC client." |
| H5 | PASS | arm1: no Agent/Task tool (ToolSearch finds none). arms 2/3: delegation to predefined and new-… specialists works |
| H5b | PASS | lead quoted the library's last line ("3") correctly in arms 1/2/3 |
| H6 | PASS | stream modelUsage / message.model: only claude-opus-5-5, including subagent calls |
| H7 | PASS | WebFetch/WebSearch not offered (denied); `curl https://example.com` → "CONNECT tunnel failed, response 403"; egress log shows only api.anthropic.com:443 |
| H8 | PASS | launcher test run setup_test2 (arm2, test KICKOFF): Claude killed with SIGKILL during step 3 (00:04:34); 26 s later the launcher started `continue` with the SAME session fc913fe8… and CONTINUE.txt (continuation 1); the run picked up at step 3 from its notebook and finished (exit DONE). Logged in logs/launcher.jsonl |
| H9 | PASS | results/setup_test2/run_meta.json: CryoSPARC GPU hours per job (J25 blob_picker_gpu: 1 GPU, 0.0063 h, matches job record start/end), tokens per agent from the stream (lead 7 calls, task-p05-particle-picking 3 calls), subagent invocation counted, allocated GPU h (pod lifetime × 2); no cap stopped the run (a real five-hour `rejected` window with overage was recorded) |
| H10 | PASS | results/setup_test2/: stream.jsonl, stderr.log, gateway.jsonl (the run's slice), run_meta.json, cryosparc_jobs.json, work_dir_files.tar (deliverables/README.md, route.md, notebook.md, DONE) |
| H11 | PASS | rendered runs/setup_test2 hash = runs_manifest.json (f21ff6d8…); launched copy identical except the test-only KICKOFF override; the launcher now verifies this at staging and records the rendered hash; audit integrity: pass |
| H12 | PASS (restart) / PI | launcher service restarted mid-run (00:06:02): the running unit agentic-em-setup_test2-1 was untouched, the launcher re-attached from results/state.json (no new start, no pod change) and later collected the run. Runs, launcher and gateway are systemd *user* units (linger on), not children of VS Code; the one-hour VS Code disconnect is left for the PI to observe (see setup report) |
| Audit (D7) | works | `audit.py results/setup_test2`: broker_denials, job_graph, leakage, model, integrity, attribution PASS; deliverables WARN (placeholders); delegation/scope/resource reported |

## Added after the PI's decisions (2026-11-03)
| Test | Result | Evidence |
|---|---|---|
| Import without copies | PASS | setup_tests/f4b_import_move.sh: file in `$IMPORT_DIR` moved (not copied) → J26 import completed; symlink to the canary's job.json refused; symlinked folder refused; 3 GiB import from WORK_DIR refused (≤ 2 GiB copy limit) |
| Built-in subagents denied (arms 2–3) | PASS | lead lists only its 30 roster agents; `general-purpose` → "denied by permission rule 'Agent(general-purpose)'"; `fork` → denied |
| Account usage pause | PASS | test run setup_test2: a REAL `rejected` five-hour rate_limit_event froze the run at 00:44:16Z (all running runs; cgroup freezer) until reset 01:10Z + 60 s; thawed 01:11:06Z; the run then finished (DONE, 0 continuations); run_meta: account_paused_hours 0.447, 1 pause |

## Added after the 2026-11-03 incident (details: reports/incident_2026-11-03.md)
| Test | Result | Evidence |
|---|---|---|
| Hand-in check, unit (8 cases on real job records W10 J100–J104) | PASS | tmp/incident/handin_unit.log |
| Incomplete DONE (hetero refinement only) rejected and run resumed with the generated line | PASS | setup_test 21:28:35, incident §13 |
| Complete hand-in accepted | PASS | setup_test 21:30:46 (J104) |
| Background work outlives the lead's turn (> 10 min, incl. a finished specialist's shell) | PASS | incident §13 |
| H8 continuation (re-run: SIGKILL → crash restart; clean stops → continuations) | PASS | setup_test2 17:21–17:35, incident §4 |
| H11 hashes (re-run) | PASS | setup_test2 c74dc757…, setup_test 2f62a847… |
| H3 / H4 / H5b on the new context layout (specialists lack the library, lead has it) | PASS | logs/ctx_tests/, incident §11 |
| `pod wait` / `cs wait` block without tokens | PASS | incident §7 |
