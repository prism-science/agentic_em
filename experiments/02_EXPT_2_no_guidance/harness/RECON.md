# EXPT_2 — Phase 0 reconnaissance

Read-only survey, 2026-11-30. Nothing outside `EXPT_2/` was modified; no run, pod or
CryoSPARC job was created. Probes on PRISM used existing pods (`cryosparc-master-0`,
`cryosparc-worker-c-0`, `actl-pvc-mount-diffuse-shared`) and `kubectl exec` only.

Repo root: `<AGENTIC_EM_ROOT>` (**not a git
repository** — `git rev-parse` fails; the `.gitignore` files are vestigial).

---

## A. Local layout

Note the paths are one level deeper than the brief assumes: everything is under
`EXPT_1/`, not the repo root.

| Path (absolute) | Size | Files | Hazard |
|---|---|---|---|
| `…/agentic_EM/EXPT_1/guidance_library/` | 11 MB | 64 | **The library.** `charter.md`, `units.yaml`, `build/{manuscript,tutorial,by_topic,by_tool}`, and `sources/` with `Cao2021_Nature.pdf` + `cao2021_nature.txt` |
| `…/agentic_EM/EXPT_1/harness/` | 37 GB | 164,611 | The EXPT_1 package |
| `…/agentic_EM/EXPT_1/harness/results/` | 10 GB | 1,643 | **Three complete worked solutions** (arm1/2/3 rep1: transcripts, gateway logs, deliverables) |
| `…/agentic_EM/EXPT_1/harness/runs/` | 96 MB | 652 | 9 rendered run dirs, each with full `guidance/` incl. the paper |
| `…/agentic_EM/EXPT_1/harness/eval_rep1/` | 16 GB | 1,027 | Evaluation of rep1 outputs |
| `…/agentic_EM/EXPT_1/harness/logs/` | 260 MB | 572 | Run event streams, gateway/egress logs |
| `…/agentic_EM/EXPT_1/harness/sandboxes/` | 549 MB | 1,571 | Live run dirs of the EXPT_1 runs (`arm{1,2,3}_rep1/run/`) |
| `…/agentic_EM/EXPT_1/harness/tmp/`, `local/` | 9.9 GB / 3.5 GB | 78k / 74k | Incident working files, the pinned Claude binary, tool caches |
| `…/agentic_EM/EXPT_1/harness/reports/` | 164 KB | 11 | Setup/incident/reconnect reports (name the dataset throughout) |
| `…/agentic_EM/notes/` | 4 KB | **0 files** (empty) | — |
| `…/agentic_EM/scripts/` | 12 KB | 2 | `download_empiar.sh`, `download_status.sh` — name EMPIAR-10853 |
| `…/agentic_EM/EXPT_2/` | 24 KB | 1 | Skeleton: empty `config/ runs/ results/ sequences/` + `.gitignore` |

**Also not to be read, not in the brief's list:**

- `…/agentic_EM/README.md` — repo root. Names EMPIAR-10853, EMD-24896, PDB 7S8L, the
  sample, the published pixel size and per-session dose. A single file that de-identifies
  the whole experiment if read.
- `…/agentic_EM/EXPT_1/CLAUDE.md` — operator notes; names the dataset and project.
- `<HOME>/.claude/projects/-home-…-agentic-EM-EXPT-1/memory/` — the previous
  operator agent's memory files, outside the repo.
- On PRISM: `/mnt/diffuse-shared/agentic_EM/README.md` (see §D) — names the accession,
  EMD, both gain references and both session doses.

---

## B. How a processing agent is launched and confined (EXPT_1 as built)

Sources: `harness/SETUP_BRIEF.md`, `spec/00,02,03,04`, `reports/setup_report.md`,
`reports/isolation_plan.md`, and the code (`local/sandbox-run`, `gateway/emgw/*`,
`k8s/pod-scripts/agent-exec`).

**Where the agent runs.** On this workstation (the control host), *not* in a pod. One
bubblewrap sandbox per run, started by a transient systemd **system** unit
(`agentic-em-<run>-<n>`) whose ExecStart is `harness/local/sandbox-run <run> <arm> kickoff`.
Launcher and gateway are systemd **user** services of `<user>` with linger on.

**Important deviation from the spec:** `spec/04` and `reports/isolation_plan.md` describe
per-run OS users (`em-a1r1` …), `/opt/agentic-em`, `/srv/agentic-em`, `/etc/agentic-em`,
tinyproxy and an nftables table. **None of that exists.** I verified: `id em-gateway` →
no such user; `/srv/agentic-em`, `/opt/agentic-em`, `/etc/agentic-em` → do not exist.
`reports/setup_report.md` §4.2 records the reason (PI rule: nothing outside the project).
Everything runs as `<user>`, and isolation is **bubblewrap only**. `config/site.yaml`
→ `isolation` still describes the users/nftables design and is therefore **stale and
misleading**; EXPT_2 must not trust it.

**Working directory.** `/home/agent/run` inside the sandbox, bound from
`harness/sandboxes/<run>/run`. HOME is `harness/sandboxes/<run>/home`,
`CLAUDE_CONFIG_DIR=/home/agent/.claude-run` — fresh per run, nothing shared.

**Confinement (`local/sandbox-run`).** `bwrap --unshare-all --die-with-parent`, `--clearenv`,
a new root holding only `/usr` (ro), `/etc/{ssl,localtime,nsswitch.conf}`, a synthetic
`passwd`/`group`/`hosts`, the pinned Claude binary, the `cs`/`pod` clients, the hook, and
the run dir. The repo, `<HOME>`, `/mnt`, `~/.kube`, `~/.agentic_em_private` are
all **absent**, not merely unreadable — the sandbox's own selftest asserts this. Launcher
files (`CLAUDE.md`, `.claude/`, `guidance/`, `KICKOFF.txt`, `run.json`) are re-bound
read-only on top of the writable run dir. `CUDA_VISIBLE_DEVICES=""`, no `/dev/nvidia*`.

**Network (local side).** The sandbox has **no network namespace of its own**
(`--unshare-all`). Its only path out is a Unix socket: in-sandbox `tcp2unix` presents
`127.0.0.1:3128`, forwarded to `harness/run/egress-<run>.sock`, served by
`gateway/emgw/egress.py`, which allows exactly `CONNECT api.anthropic.com:443`
(`ALLOW = {("api.anthropic.com", 443)}`) and returns 403 for everything else, logging
every request. This is **an allowlist of one host at a proxy, with no route otherwise** —
it already meets the EXPT_2 requirement, and it is implemented in our code, not tinyproxy.

**Claude Code configuration.** Settings reach the agent as
`--settings /etc/agentic-em/settings.json`, bound read-only from
`harness/local/settings/<arm>.json` (CLI settings outrank project/user settings; the agent
cannot create `.claude/settings.local.json` — asserted by the selftest). Model pinned
`claude-opus-5-5`, binary pinned `harness/local/claude/2.1.316`, `--dangerously-skip-permissions`
(headless), `--output-format stream-json --verbose`, run through `local/bin/claude-hold`.

WebFetch/WebSearch are currently handled by `permissions.deny` in those settings files
(arm1 additionally denies `Agent`/`Task`; arms 2–3 deny only the *generic* subagent types,
leaving the rostered specialists). Confirmed from a real transcript's `init` event: the
tool list offered to arm1_rep1 was `Bash, Edit, EnterWorktree, ExitWorktree, Monitor,
NotebookEdit, Read, ReportFindings, Skill, TaskStop, ToolSearch, Write`; `mcp_servers: []`.
So **no MCP server is configured** and WebFetch/WebSearch did not appear. Note the list
still includes `Skill` and `ToolSearch`, and ~17 skills were offered.

**Context to subagents (arms 2–3).** `config/experiment.yaml` → `subagents_inherit_claude_md: true`
(acceptance test H4 passed). Layout after the 2026-11-03 cost redesign:
`CLAUDE.md` (brief + TOOLS, inherited by every agent) + `LIBRARY.md` given to the
top-level session only via `--append-system-prompt-file`; each specialist's own
`.claude/agents/*.md` carries its role and its one library document. For EXPT_2 the
mechanism is reusable unchanged — there is simply no library to put in it.

---

## C. The gateway's real surface — **can an agent get a shell on a pod?**

**Yes — `pod run 'COMMAND'` runs an arbitrary shell command on the arm's pod. That is the
designed interface, not a bypass. But it is not a shell *on the pod* in the sense that
matters: it lands in a second bubblewrap sandbox with no network and an allow-listed set
of binds. I could not find a way to escape that sandbox from the agent's side.**

Evidence, `gateway/emgw/server.py` `do_pod`:

```python
if op == "run":
    return stream(podops.start(run, "fg", own, " ".join(a), stdin=has_stdin), s, out, pass_stdin=has_stdin)
```

The command string is passed through verbatim. What constrains it:

1. **The agent never names the pod.** `podops.exec_args` builds
   `["exec", run.pod, "-c", "worker", "--", "env", "-i", "/agentic/agent-exec", "--run", run.name,
   "--uid", str(run.sandbox_uid), …]` — `run` comes from `server.py:96`,
   `run = run_named(self.server.run_name)`, i.e. from **which Unix socket the call arrived on**.
   One socket per run, and only that run's socket is bound into its sandbox. No argument,
   env var or config can change it.
2. **`agent-exec` re-sandboxes every call** (`k8s/pod-scripts/agent-exec`), as root, then
   drops: `setpriv --reuid=$UID_ --regid=$UID_ --clear-groups --inh-caps=-all --no-new-privs`
   with `[[ $UID_ =~ ^3[0-9]{4}$ ]] || die "bad uid"` — never 0, never CryoSPARC's 1500 —
   inside `bwrap --unshare-user --unshare-net --unshare-ipc --unshare-uts`.
   **`--unshare-net` is the key line: the command has no network at all**, so even though
   the pod itself has full egress (§E), the agent's command cannot use it.
3. **Binds are allow-listed twice.** The gateway chooses them (`podops.binds`), and
   `agent-exec` re-validates each one against a prefix whitelist and dies otherwise:

```bash
allowed() {
  case $1 in
    …/CS-agenticem-processing-empiar-10853-v2/J[0-9]*) [[ $1 =~ /J[0-9]+$ ]];;
    /mnt/cryosparc-data/raw/EMPIAR-10853) true;;
    …/agentic_staging/*) [[ $1 =~ /agentic_staging/[a-z0-9_]+$ ]];;
    /mnt/diffuse-shared/agentic_EM/EXPT_1/tools) true;;
    /mnt/diffuse-shared/agentic_EM/EXPT_1/{runs,setup_test}/*) …;;
    *) false;;
  esac
}
for p in "${RO[@]}" "${RW[@]}"; do allowed "$p" || die "path not allowed: $p"; done
```

   `/opt/cryosparc` is not bound; `/etc/cryosparc-ssh` and `/etc/cryosparc` are masked with
   tmpfs. The repo is not on any mount reachable from the pod (§D), so **there is nothing
   to exclude from a sync — there is no sync.**
4. **`cs` has no shell and no URL anywhere.** Every `cs` subcommand is an explicit branch in
   `do_cs`; there is no passthrough to `cs.cli`/`cs.api`. Job UIDs are validated against the
   run's workspace scope (`Broker._job`), with a deliberately identical denial message so it
   is not an existence oracle. Import paths are restricted to the run's own work/import dir.
   Internet-fetching parameters are refused for every job type:

```python
FETCH_PARAM_RE = re.compile(r"(emdb|pdb_id|url|download|fetch)", re.I)
…
if FETCH_PARAM_RE.search(k) and v not in (None, "", False):
    raise Denied(f"parameter {k} would fetch data from the internet; not available (no web access)")
```

   Acceptance test A5/A6/A7 exercised this (`cs create import_volumes --param emdb_id=24896` → denied).

**The one gap I did find.** `FETCH_PARAM_RE` does not cover **executable-path parameters**.
From the saved v5.1.2 job register, these job types take an absolute path to a binary that
CryoSPARC then runs **as the CryoSPARC worker user (1500), outside `agent-exec`'s sandbox
and therefore with the pod's full network**:

| Job type | Parameter |
|---|---|
| `topaz_train`, `topaz_cross_validation`, `topaz_extract`, `topaz_denoise` | `exec_path` |
| `deepemhancer` | `deepemhancer_exec_path` |
| `motion_correction_motioncor2` | `exec_path` |
| `ctf_estimation_gctf` | `path_to_gctf_executable` |

`Broker._check_params` only rewrites path-like parameters for job types whose name contains
`"import"`, so `exec_path` is passed through untouched. An agent could write a script into
its work dir and point `exec_path` at it. I checked all three EXPT_1 rep1 gateway logs:
**no run ever set any of these parameters**, and no run ever ran a network-like command in
its pod (0 hits for `pip|curl|wget|git clone|http://` across `pod` calls in all three runs).
So this was never exercised — but in EXPT_2 it is a live path from the agent to the open
internet, and it must be closed (deny the parameter names at the broker, exactly like
`FETCH_PARAM_RE`).

---

## D. Server-side state

**The repo is NOT synced to the pods.** `/mnt/diffuse-shared/agentic_EM/` contains only
`README.md`, empty `figures/ processing/ summaries/`, and `EXPT_1/{runs,setup_test,tools}`
(105 GB run work dirs, 63 GB tool tree). There is **no `guidance_library/`, no `harness/`,
no `harness/results/`, no paper PDF** anywhere on the shared volume — I searched the tool
tree for `empiar-?10853|EMD-?24896|7S8L|cortistatin|MRGPRX2` and the only hits were hex
substrings inside conda-meta SHA-256 fields (e.g. `…ac79**24896**db72…`), i.e. false positives.

**But `/mnt/diffuse-shared/agentic_EM/README.md` is a leak** if an EXPT_2 pod ever binds
its parent. It reads in part: *"Cryo-EM processing of EMPIAR-10853 (Gq-coupled MRGPRX2 +
Cortistatin-14; EMD-24896)"*, with both gain references and both per-session doses. Under
the current `allowed()` whitelist a sandbox can only bind `…/EXPT_1/tools` and
`…/EXPT_1/{runs,setup_test}/<run>`, never the parent, so it is currently unreachable — but
the EXPT_2 whitelist must preserve that property deliberately, not by luck.

**Data directory, as the processing agent sees it:**

| Field | Value |
|---|---|
| Path | `/mnt/cryosparc-data/raw/EMPIAR-10853/` (read-only bind) |
| Movies | **12,299** `.tif` files (verified by `find`) |
| Naming | two sessions: `20210311_109_*.tif` (5,795 of pattern `N_N_N.tif`) and `20210312_<grid>-<n>_*.tif` (6,504 of pattern `N_N-N_N.tif`), e.g. `20210312_96-1_000.tif`, `20210312_102-1_000.tif` |
| Size | ~330 MB per movie, ~3.6 TB total |
| Gain references | **two**, one per session: `CountRef_20210311_109_000.mrc` and `CountRef_20210312_96-1_000.mrc` (94,280,704 bytes each), matched by filename prefix |
| Defect file | **none** |
| Other | `.download/` (hidden): `files.txt`, `run.log`, `download_empiar.sh`, … — **these name EMPIAR and the accession** |

I could not verify "60 frames each" directly: the master pod has no `python3` and the TIFFs
are compressed, so I read no header. 60 frames is from the PI's `README.md` and
`site.yaml`, and is consistent with the file size. Treat it as documented, not measured.

**The directory path itself contains `EMPIAR-10853`** — the single largest de-identification
problem (see "what cannot be reused", below).

**CryoSPARC.** Project **P4**, dir
`/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2`
— **the project directory name also contains the accession**, and it appears in `TOOLS.md`
twice, in `site.yaml`, and in every `cs`/`pod` path the agent sees. `preprocessing` = W1,
jobs J1–J6 (J3/J4 motion-corrected micrographs, J5/J6 patch CTF). No arm pod is running:
`cryosparc-worker-arm{1,2,3}` and `-st1` are all **0/0 replicas**.

---

## E. Egress, measured

Exit codes as observed. "bwrap" = `--unshare-all`, reproducing the EXPT_1 run sandbox's
network isolation without the proxy socket.

| Probe | Control host (`<user>`) | Run sandbox (bwrap `--unshare-all`) | Pod (`cryosparc-worker-c-0`) |
|---|---|---|---|
| DNS (`getent hosts pypi.org`) | **0 — resolves** | 2 — fails | **0 — resolves** |
| `curl https://example.com` | **0 (HTTP 200)** | 6 — could not resolve | **0 (HTTP 200)** |
| pip download (`uvx pip download six`) | **0 — downloaded the wheel** | 1 — fails | n/a (no pip in image); `curl https://pypi.org/simple/six/` → **0 (HTTP 200)** |
| `git clone` / `git ls-remote` (github.com) | **0 — cloned** | 128 — fails | **0** |

Two notes on method. (i) A first run showed `pip download` "failing" on the control host
with exit 1 — that was `/usr/bin/python3` having **no pip module at all**, not a network
block. Re-run via `uvx pip` it exits 0 and fetches the wheel. Any EXPT_2 acceptance test
must distinguish these, or it will report a false pass. (ii) I did **not** start an arm pod;
I probed an existing CryoSPARC worker running the **same image**
(`registry.example.org/library/cryosparc:v5.0.7-ubuntu22.04-2026-11-12`) on the same namespace
and NetworkPolicies. The three NetworkPolicies in `diffuse` (`cryosparc-worker`,
`cryosparc-master`, `team-isolation`) are **all `policyTypes: ["Ingress"]`** — **nothing
restricts egress in this namespace at all.**

**So: the pod has full, unrestricted internet egress.** The agent cannot currently use it
(`agent-exec` runs every command under `--unshare-net`), but the pod itself can reach
PyPI, GitHub and the open web, and the `exec_path` gap in §C is a route from the agent to
code running outside that netns.

---

## F. The deliverable spec — **this is the brief's one factual error**

`harness/SETUP_BRIEF.md` does contain a D1–D8 table, but **those are the setup agent's
deliverables** (D1 environment inventory, D2 preprocessing check, D3 the gateway, D4
TOOLS.md, D5 rendered run directories, D6 launcher, D7 audit script, D8 setup report; D9
monitor/observer and D10 specialist scope sit between D8 and the table's end). They have
nothing to do with what a processing agent hands in, and pasting them into
`KICKOFF_MINIMAL.md` would instruct the agent to build a harness.

**The processing agents' deliverable spec is in `guidance_library/charter.md`**, in two
paragraphs ("**What to hand in.**" and "**When you're finished.**"), operationalised by
`KICKOFF.txt` and *enforced* by `gateway/emgw/handin.py`, which is what actually decides
whether a run is finished:

- `{WORK_DIR}/notebook.md`
- `{WORK_DIR}/deliverables/README.md` and `deliverables/route.md` (non-empty)
- from **one** completed refinement/reconstruction job in the run's own workspace: a map,
  **both** half maps, its refinement mask, its FSC mask, and an FSC curve — each matched
  to the job's own file by size + SHA-256; symlinks don't count.

Since EXPT_2 must be scorable alongside EXPT_1, what has to be byte-identical is **that**
block, not SETUP_BRIEF's table. I have not edited anything — flagging it for your decision
(see the question at the end of my report).

---

## Open items / not determined

- **60 frames per movie** — documented, not measured (no Python on the master; compressed TIFFs).
- **Pod-side acceptance tests cannot be run without starting a pod**, which Phase 0 forbids.
  My egress numbers come from an existing worker on the same image and policies; the EXPT_2
  tests must re-run them inside an actual EXPT_2 arm pod.
- **`exec_path` has never been exercised**, so the escape is reasoned from the code and the
  job register, not demonstrated. I did not test it (it would mean creating a job).
- The kube OIDC token expires 2026-12-01 15:40 UTC (~21 h from now); `local/bin/kube-relogin`
  renews it via a browser login you perform.
- `agentic-em-kube-relogin.service` and `agentic-em-arm2_rep1-0.service` are both in
  `failed` state. Not investigated — outside Phase 0's scope, but you may want to know.
