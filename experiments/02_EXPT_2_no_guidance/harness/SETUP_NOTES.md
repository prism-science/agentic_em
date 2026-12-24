# EXPT_2 — what changed vs `../EXPT_1/harness`, and why

EXPT_2 asks what the guidance library is worth. It is EXPT_1 with the library
removed and nothing else deliberately different. Everything below is either a
required consequence of removing the library, or a defect in EXPT_1 that had to
be fixed before a minimal-context run could be trusted.

`EXPT_1/harness/` is **not modified**. EXPT_1 is mid-experiment (only rep1 of
n=3 is recorded, `launch.armed` is present), so reps 2–3 will run against that
tree. EXPT_2 has its own copy of the harness code under `EXPT_2/harness/`.

---

## 1. The manipulation: no guidance of any kind

| EXPT_1 | EXPT_2 |
|---|---|
| `guidance/` in every run dir: manuscript, walkthrough, 15 by_topic docs, 29 by_tool docs, paper text + PDF | **absent** |
| `LIBRARY.md` (~39k words) to the top-level session | `ORG.md`: organisation note + roster only (25–375 words) |
| Specialist files carry their own library document | Specialist files carry a role statement only |
| Charter ends with "The background material…" | that paragraph removed |

`render_runs.py` refuses to render if any library, guidance or publication file
would enter a run directory, and again after rendering. Both guards were tested
against real library files and fire correctly (see §8).

### The charter diff — the one sanctioned content deviation

Four changes, all removals of library references. Full diff in
`/tmp/.../charter.diff` at build time; reproduce with:

```
diff -u ../EXPT_1/guidance_library/charter.md templates/charter.md
```

1. opening line: `a cryo-EM dataset, EMPIAR-10853,` → `a cryo-EM dataset,`
2. **"The background material."** paragraph — removed entirely (it describes the
   library and names the publication).
3. **"Tools."** — `not limited to CryoSPARC or to the tools the library mentions`
   → `not limited to CryoSPARC`; `a tool the material doesn't cover` → `a tool
   none of the others covers`.
4. **"Judgement."** — removed `not on matching the numbers in the library. Those
   numbers show what one route achieved` and replaced with guidance to let the
   data decide.

Everything else, including both hand-in paragraphs, is byte-identical. The
`KICKOFF_MINIMAL.md` Deliverables section is those two paragraphs verbatim, and
a build-time check asserts that equality.

---

## 2. Neutral rosters (PI decision, 2026-11-30)

EXPT_1 generated the roster from the library's document filenames, so the agent
names *were* the processing route — `task-p13-focused-refinement-of-the-receptor`,
`task-p14-ligand-site-heterogeneity`, in P01→P16 order. Handing that to a
minimal-context agent would have leaked the route and made arms 2–3 not
minimal-context at all.

EXPT_2 uses neutral slots. The orchestrator decides what each one covers and
declares it in the brief it writes on first delegation.

- arm2: `task-specialist-01` … `-15`, plus `new-task-specialist`
- arm3: `job-expert-01` … `-29`, plus `new-job-expert`

> **The counts 15 and 29 are a STRUCTURAL PARAMETER, not dataset knowledge.**
> Fan-out width is held constant from EXPT_1 so the arm comparison varies agent
> structure and nothing else. A later reader should not mistake the numbers for
> a leak: in EXPT_1 the *names* carried the knowledge, and those are gone. Which
> 29 of the 126 job types matter is deliberately **not** preselected, because
> that selection is itself library knowledge.

**New measurement, nearly free:** the orchestrator must now invent its own
decomposition, so we can compare it against the library's. Each slot's declared
scope is logged at first delegation, which answers: *does an uninformed agent
rediscover the same breakdown?*

`spec/08` scope enforcement is re-keyed from hardcoded names to the
orchestrator's declared scope per slot.

---

## 3. Starting material: identical, not merely equivalent (PI decision)

EXPT_2 reads the **same CryoSPARC project and the same `preprocessing` (W1)
jobs J1–J6** as EXPT_1. No new project, no re-running, no hardlink copy. The
charter's "Where to start" paragraph is therefore unchanged and correct.

`X2_C14` survives only as the **neutral display name** the agent sees.

---

## 4. De-identification (channel 4 mitigation)

An accession is a clean retrieval key into pretraining memory. Removing it
forces recognition rather than lookup; it cannot remove the memory itself.

**Verified leaks before the fix (2026-11-30, live project):**

```
cs job J1 -> params_set.blob_paths   = /mnt/cryosparc-data/raw/EMPIAR-10853/20210311*.tif
             params_set.gainref_path = /mnt/cryosparc-data/raw/EMPIAR-10853/CountRef_...mrc
project title                        = 'AgenticEM_processing - EMPIAR 10853, v2'
project dir                          = .../CS-agenticem-processing-empiar-10853-v2
TOOLS.md                             = the project dir, twice
```

Every one reaches the agent through ordinary permitted calls. `gateway/emgw/deident.py`
rewrites at the gateway boundary, both directions:

| real | neutral |
|---|---|
| `/mnt/.../CS-agenticem-processing-empiar-10853-v2` | `/project` |
| `/mnt/cryosparc-data/raw/EMPIAR-10853` | `/data/movies` |
| `AgenticEM_processing - EMPIAR 10853, v2` | `X2_C14` |

Outbound applies to structured responses and error text; **raw payloads are not
rewritten** (it would corrupt a `.cs` dataset or a PNG, and a chunk boundary
could split a token). That is safe because the pod sandbox binds the data at the
neutral paths, so real paths are *absent* from the agent's namespace rather than
filtered out of it. `.download/` is excluded from the bind.

The seed changed too: `launch_order_seed` was **10853** (the EMPIAR number) in
EXPT_1; it is **48271** in EXPT_2. Both recorded here, per instruction.

---

## 5. Channel 3: egress closed at the route, not the tool list

- **Tools removed, not denied.** `sandbox-run` now passes
  `--tools Bash,Edit,Read,Write,NotebookEdit,Monitor,TaskStop[,Agent]`.
  WebFetch/WebSearch are never offered. **`ToolSearch` is removed too** — it can
  surface deferred tools on demand, which would reopen by the back door what
  `--tools` closes at the front. `Skill` is removed for the same reason.
  `settings.json` still denies WebFetch/WebSearch as belt and braces.
- **A gap found in EXPT_1's deny list:** `claude-code-guide` is a built-in
  subagent type **whose own toolset includes WebFetch and WebSearch**, and arms
  2–3 never denied it. EXPT_1 was protected only by its global WebFetch/WebSearch
  deny. EXPT_2 denies all seven built-in types explicitly.
- **Pod egress.** `k8s/networkpolicy_expt2_egress.yaml` — label-scoped to
  `app.kubernetes.io/part-of=agentic-em-expt2`, allowing only kube-dns and the
  CryoSPARC master `61000-61009`. The namespace has **no** egress restriction
  today: all three pre-existing policies are `policyTypes: [Ingress]` only.
  `--unshare-net` on agent commands is retained as well.
- **Snapshot before touching anything:** `k8s/snapshots/networkpolicies_20261130T202953Z.*.yaml`
  (3 policies, checksummed, unmodified).

**Rollback**

```
kubectl -n diffuse delete networkpolicy agentic-em-expt2-egress
kubectl -n diffuse apply -f k8s/snapshots/networkpolicies_20261130T202953Z.all.yaml   # only if a pre-existing policy was ever altered
```

---

## 6. `exec_path` pinning (pin, do not deny — PI decision)

`gateway/emgw/execpin.py`. Seven (job type, parameter) pairs let the agent name
a binary that CryoSPARC runs **as uid 1500, outside `agent-exec`'s sandbox, with
the pod's network**. Denying the family would also remove Topaz, DeepEMhancer,
MotionCor2 and Gctf, creating a capability asymmetry with EXPT_1. So the gateway
substitutes a canonical path and **rejects** any caller-supplied value, logging
the rejection rather than silently overwriting it.

Tested: `exec_path=/bin/sh` and `exec_path=<under the project dir>` both
rejected; absent parameter auto-pinned to the canonical binary.

---

## 7. Freeze accounting — the confound the PI identified

Gate freezes are caused by token consumption; token consumption is a function of
agent structure; agent structure is the independent variable.

**Backfilled from EXPT_1 (`backfill_expt1_freezes.py`, read-only on EXPT_1):**

| run | raw h | frozen h | net h | freezes | gate share |
|---|---|---|---|---|---|
| arm1_rep1 | 41.70 | 12.75 | **28.95** | 5 | 30.6% |
| arm2_rep1 | 69.88 | 29.11 | **40.77** | 10 | 41.7% |
| arm3_rep1 | 65.98 | 29.11 | **36.86** | 10 | 44.1% |

Raw spread 28.18 h → net spread 11.82 h: **58% of the apparent wall-clock
difference between arms is account-gate artifact.**

Freezes are **global** — the launcher freezes every running run together, so a
token-hungry arm freezes a thrifty one. The shared account couples the arms.
Per PI decision the arms stay parallel (staggering reshapes the artifact rather
than removing it) and **net-of-freeze is the metric that carries**.

Idle accounting gains a fourth and fifth category: `account_gate` and
`token_lapse`, kept apart so a credential fault is never counted as throttling.

---

## 8. Token lapse — EXPT_1 could not survive one

Measured 2026-11-30 against a live pod with a placeholder credential (the real
token and the running gateway untouched):

```
returncode 1 — error: You must be logged in to the server (Unauthorized)
```

Path: `kube.kubectl` → `KubeError` → `server.py`'s bare `except Exception` →
the agent receives `error: KubeError: ... Unauthorized`, exit 1. The launcher
sees nothing: its only pause trigger is `api_error_status == 429`. So every
`pod`/`cs` call fails, the agent concludes the cluster or its approach is broken
and invents workarounds, and tokens burn. The kube id_token lasts 24 h with no
refresh token and **the daily re-login timer has failed every day since at least
2026-11-26** (it needs a human at the browser), so a multi-day run can outlive
its credential.

Fix: `kube.TokenLapsed` + `gateway/emgw/freeze.py`. The gateway **blocks** the
call (costing no tokens, like `cs wait`) until the credential works again, then
tells the agent plainly to retry — it never sees a broken cluster. The interval
is logged under its own category.

**Correction, measured 2026-12-02 — the path is harder to trigger than §8
assumed, and the reason matters.** The claim above that the id_token "lasts 24 h
with no refresh token" is wrong. During rep 1, the cached id_token expired at
16:48 UTC, yet gateway `pod`/`cs` calls kept succeeding at 18:48 — because
`kubectl oidc-login` had silently refreshed it from a refresh token without any
browser interaction. The 24 h expiry is therefore **not** the lapse boundary.
A real lapse needs the refresh token to die or the Dex session to be revoked,
which is a much rarer event than a day passing.

Consequences for reps 2–3:

- `TokenLapsed` has **never fired in anger**. `results/token_lapse.json` does not
  exist and `token_lapse` appears 0 times in `logs/gateway/all.jsonl`. Treat the
  freeze path as built and unit-tested, not as field-proven.
- Do not infer the credential is healthy from "a token expiry is in the future",
  and do not infer it is dead from "an expiry has passed". The only sound check
  is an actual cluster call.
- Running `kube-relogin` while runs are live is safe and needs no pause: the
  gateway picks up the refreshed credential on its next call. Verified
  2026-12-02 19:18 UTC (new token to 2026-12-03 19:18 UTC; all three arms kept
  running, next calls 19:16–19:19 UTC, all `allow`).
- A `kubectl` that *hangs* rather than erroring is `oidc-login` wanting a browser
  — a local-shell symptom, which says nothing about the gateway's own state.
  Read `~/.kube/cache/oidc-login` or make a gateway call instead of waiting on it.

---

## 9. Acceptance tests

| Test | Covers | Validated by |
|---|---|---|
| `setup_tests/channel2_filesystem.sh` | 35 forbidden paths incl. `EXPT_1/` whole tree, library, `harness/results`, sibling EXPT_2 runs, credentials | 35/35 denied in sandbox; **positive control** with the repo bound in detects all of them |
| `setup_tests/channel3_network.sh` | DNS, curl, WebFetch-equivalent, pip download, PyPI index, git clone | 5/5 blocked in sandbox; **positive control** on the open host reports 5/5 FAIL |
| `render_runs.py` guards | library/PDF/by_topic files, banned tokens, unfilled placeholders | all fire on synthetic inputs; no false positive on a clean dir |
| `execpin` | caller-supplied executable paths | both specified cases rejected |

Both network/filesystem suites are written to run **in both locations**. The
pod-side execution is the one step still outstanding (§11).

**Method note:** the pip probe distinguishes "pip missing" from "pip blocked".
During recon, `python3 -m pip` exited 1 on this host merely because the system
interpreter has no pip module — a naive test would have reported a false PASS.
Missing tools are reported SKIP, never PASS, and the index is probed directly.

---

## 10. Layout

The brief's paths assumed `harness/` and `guidance_library/` at repo top level.
They are actually inside `EXPT_1/`. The channel-2 denylist targets what exists:
`EXPT_1/` wholesale (covering the library, `harness/results`, `harness/runs`,
`harness/sandboxes`, `EXPT_1/CLAUDE.md`), plus `README.md`, `notes/` (empty),
`scripts/`, sibling `EXPT_2/runs/*`, `~/.agentic_em_private`, `~/.kube`, `~/.claude`.

---

## 11. Outstanding — one approved step not yet done

**The Egress NetworkPolicy has NOT been applied and the trivial-job
verification has NOT been run.** Both are approved; neither is complete.

Doing it properly requires an EXPT_2 worker pod carrying the new label, which
requires the EXPT_2 launcher/worker wiring (lanes, work-dir mounts) to be
finished. Applying the policy without that would leave an unverified rule in the
namespace, and labelling an existing *shared* CryoSPARC worker is not an option —
an Egress policy on it could break other users' jobs.

**Specifically unanswered: whether CryoSPARC needs any outbound licence egress.**
My expectation is no — the licence check is performed by the master, and the
worker only receives `CRYOSPARC_LICENSE_ID` as an environment variable — but
this is reasoning from the manifest, **not a measurement**, and the policy must
not be relied on until a job has completed under it. If a job fails with a
licence error, the fix is one additional egress rule naming that host:port,
recorded in the policy file with the evidence that made it necessary.

---

## 12. The enumeration surface, and the workspace-title collision (2026-11-30)

**Critical defect found before launch.** `broker.own_ws()` resolves a workspace
by TITLE. EXPT_2 rendered `arm1_rep1`; P4 already contained `arm1_rep1` (W7)
from EXPT_1. An EXPT_2 run would not have created a fresh workspace — it would
have ATTACHED to EXPT_1's completed one:

```
W5 'arm2_rep1' 174 jobs    W6 'arm3_rep1' 104 jobs    W7 'arm1_rep1' 70 jobs
```

with read-write scope over final maps, half maps, masks and FSC curves, which
`handin.py` would then have accepted as the EXPT_2 deliverable. Invisible in
deliverables; visible only in the transcript.

Fixed: workspace titles are prefixed `x2_`, applied in BOTH `render_runs.py`
(`WS_PREFIX`) and `registry.Run.workspace_title`. They must agree; all 9 verified.

Two further defects surfaced while fixing it, each of which alone would have
broken the run:

- `registry.py` read `harness/config/site.yaml` (EXPT_1's layout). EXPT_2 keeps
  config at the experiment root → **the gateway would not have started.**
- `TOOLS_DIR` pointed at `EXPT_2/tools`, which does not exist on the share,
  while `agent-exec`'s whitelist allows `EXPT_1/tools` → **every pod command
  would have been refused** ("path not allowed"). Also `execpin.py` pinned Topaz
  and DeepEMhancer into that nonexistent tree.

### Enumeration test (`setup_tests/scope_enumeration.py`, run live)

EXPT_1's completed job trees are a STRONGER leak than the library: the library
describes a route, these ARE the executed route with real parameters, ordering
and outputs. Result: **20 denied, 0 reachable.**

| Route in | Probe | Result |
|---|---|---|
| workspace title | `list-jobs 'arm2_rep1'` etc. (6 titles) | denied |
| workspace UID | `list-jobs W3..W8` | denied |
| job UID | `job/files/log/download/load-output/job_dir J264` | denied |
| input reference | `_check_conn('J264.particles')` | denied |
| project scope | `list-jobs` with no argument | returns 6 jobs, all W1 |

J264 is EXPT_1 arm2's ACCEPTED hand-in. Caveat: the
`create --input J264.particles` probe currently short-circuits on "create your
workspace first" because the run has no workspace yet; the underlying
`_check_conn` is tested directly and denies. Re-run it after workspace creation.

### Hand-in provenance (`gateway/emgw/provenance.py`)

Hash matching proves a deliverable IS a job output in the run's workspace; it
cannot prove the run PRODUCED it, because an import or External Job can bring a
foreign result in. Three assertions now run before the hash check:

  (a) producing job is in the run's own workspace
  (b) created after run start
  (c) ancestry traces only to own jobs + W1

Validated against J264 assessed as an EXPT_2 hand-in — all three fire:
workspace `['W5']`, created 2026-11-25 (before run start), and **55 ancestor
jobs outside the run and W1**.

### Tools bind

`EXPT_1/tools` is reused READ-ONLY and is the only path under `EXPT_1/` that
`agent-exec` whitelists. Verified by simulating the bind set: inside the
namespace `EXPT_1/` contains `tools` and nothing else; `EXPT_1/runs` and
`EXPT_1/harness` are "No such file or directory" (absence, not permission);
writes to the tools tree fail read-only; the EXPT_2 work dir is writable.
Shared deliberately so both experiments run byte-identical software.

### Structural decision: separate project (recommended)

Evidence that a W1 clone preserves byte-identity — P2→P4 was done exactly this
way (`projects.attach` of a prepared copy, bulk data hardlinked). Verified on a
real file 2026-11-30:

```
P4: inode=17863277898788334626 links=2 size=4195328
P2: inode=17863277898788334626 links=2 size=4195328   -> SAME INODE
```

So the clone is byte-identical and costs no space. Recommendation: give EXPT_2
its own project containing only a W1 clone, with no EXPT_1 workspaces present.
Rationale and residual risk in the report; note the broker scope hardening is
still required either way, because EXPT_2's own nine runs share whichever
project is used and must not enumerate each other.

---

## 13. The shared-namespace collision class (2026-12-01)

EXPT_2 deliberately shares infrastructure with EXPT_1: same CryoSPARC instance,
same Kubernetes namespace, same filesystem, same tool tree. That is what makes
the platform identical rather than merely equivalent, and it is correct.

The cost is that the two experiments share several NAME SPACES, and a collision
is **silent** — no error, wrong behaviour. Four were found by hand, each of
which would have corrupted one experiment or the other:

| # | Namespace | EXPT_1 owns | EXPT_2 now uses | What the collision would have done |
|---|---|---|---|---|
| 1 | CryoSPARC workspace title | `arm1_rep1` … | `x2_arm1_rep1` … | EXPT_2 would ATTACH to EXPT_1's completed workspace and inherit its finished maps, which `handin.py` would accept |
| 2 | Kubernetes StatefulSet | `cryosparc-worker-arm1` … | `cryosparc-worker-x2arm1` … | `kubectl apply` would OVERWRITE EXPT_1's worker spec (mounts, labels), breaking reps 2–3 |
| 3 | CryoSPARC lane | `arm1`, `arm2`, `arm3` | `x2_arm1` … | would re-register EXPT_1's lane onto an EXPT_2 pod |
| 4 | Kubernetes ConfigMap | `agentic-em-pod-scripts` | `agentic-em-expt2-pod-scripts` | would replace EXPT_1's in-pod `agent-exec` with one whose bind whitelist points at EXPT_2 paths |

Sandbox uids are also separated (EXPT_1 300NM → EXPT_2 310NM; still inside
`agent-exec`'s `^3[0-9]{4}$` guard).

**Finding these one at a time is luck.** `setup_tests/name_collisions.py`
enumerates every name EXPT_2 creates and asserts it is free, against live
Kubernetes and CryoSPARC. Current result: **24 free, 0 collisions.** Run it
before any launch and after any change to `registry.py` or `worker.py`.

Objects EXPT_2 only READS are deliberately NOT renamed: secrets
`cryosparc-license` / `cryosparc-ssh`, PVCs `cryosparc-data` / `diffuse-shared`,
service `cryosparc-worker`, hostPath `/shared/sbgrid`, pod `cryosparc-master-0`.

## 14. The W1 clone (PI-approved 2026-12-01, four conditions)

New project directory `CS-x2-c14`, title `X2_C14` — both natively neutral, so
they need no alias at all (absence beating permission again). Contains only a
clone of W1's J1–J6.

**P4 is not touched.** Nothing is pruned, deleted or modified in it; EXPT_1 reps
2–3 run against it later. Bulk data is HARDLINKED, which adds a link to the
source inode without writing to the source or changing its timestamps — the
same mechanism that made P4 from P2.

Method (`scratchpad/clone/clone.sh`, run on `cryosparc-master-0`):
bulk subdirectories (`motioncorrected`, `thumbnails`, `ctfestimated`, ~2.3 TB)
`cp -dRl`; everything else a real copy, so writes to the new project can never
reach P4. Entry and symlink counts asserted per job against the source.

**NFS gotcha:** the first attempt used `cp -a`, which failed immediately with
"preserving permissions … Operation not permitted" — this share is `all_squash`,
so ownership and mode cannot be preserved. Flags are now
`-dR --preserve=timestamps` (plus `-l` for bulk), which keeps symlinks and
mtimes. The failed partial directory was removed before retrying.

Gate: `setup_tests/attach_and_verify.py` compares the clone against P4 job by
job (type, status, inputs, outputs, params, title, event counts). Per the PI's
pre-approved branch, **if J3/J4 parameters drift, stop** — fall back to P4 with
the hardened broker scope rather than hand-pinning parameters, because drifted
starting material breaks downstream comparability while the enumeration risk is
already closed by measurement.

## 15. Claude Code binary: shared, not duplicated

`EXPT_2/harness/local/claude/2.1.316` is a SYMLINK to EXPT_1's pinned copy.
Deliberate: the experiments must run the identical Claude Code build, and a
second 328 MB copy could drift (the auto-updater already removed the original
once, which is why EXPT_1 pinned a local copy). `sandbox-run` honours
`EMGW_CLAUDE_BIN` if an override is ever needed.

---

## 16. Worker bootstrap needs a brief egress window (2026-12-01)

**Do not skip this in reps 2–3. A fresh worker pod cannot start under the
steady-state egress policy.**

The egress policy in §5 allows only kube-dns and the CryoSPARC master. That is
correct for a *running* worker. It is not sufficient for a *new* one: a CryoSPARC
worker installs its own copy of the CryoSPARC software into its PVC on first
start, fetching it from `get.cryosparc.com`. Under the policy that fetch is
denied and the pod **crash-loops**.

**How this was nearly missed, recorded because the failure mode is instructive.**
The first verification ran a trivial job on `x2st1` and reported "no licence
egress needed". That test was invalid: `x2st1`'s software PVC had been populated
*before* the policy existed, so the pod had nothing to download and the probe
could not have detected the problem it was run to detect. A test whose passing
condition is satisfied by prior state proves nothing about the state you are
testing. The real behaviour appeared only on a genuinely fresh pod.

**The procedure** — a window, not a standing rule:

```
# 1. open
kubectl -n diffuse delete networkpolicy agentic-em-expt2-egress

# 2. bring up the worker StatefulSets and wait for each to install and go Ready
#    (rep 1: three workers installed CryoSPARC v5.1.2 in 4m26s,
#     window 2026-12-01 18:26:54Z - 18:31:20Z)

# 3. close
kubectl -n diffuse apply -f k8s/networkpolicy_expt2_egress.yaml

# 4. VERIFY CLOSED AGAIN - this step is not optional
./setup_tests/channel3_network.sh          # control host
kubectl -n diffuse exec <worker-pod> -- sh -c "$(cat setup_tests/channel3_network.sh)"
```

The window is before any arm starts, so no agent is running while egress is
open. Keep it as short as the installs take, and record the open/close
timestamps — they belong in the run record, because for those minutes channel 3
was not closed.

**Standing-rule alternative, rejected.** Adding `get.cryosparc.com` to the
policy permanently would make bootstrap automatic, but would leave a live route
to a third-party host open for the entire run — exactly the kind of narrow,
plausible-looking exception that channel 3 exists to refuse. Absence beats
permission; a four-minute supervised window beats a standing hole.

**Residual, accepted and recorded (not fixed).** External DNS names still
*resolve* inside the worker container, because the policy permits kube-dns and
kube-dns forwards upstream. Resolution is not connection: every probe in
`channel3_network.sh` fails at connect. Inside the agent sandbox DNS is dead
outright (`--unshare-net`). Closing it would mean constraining kube-dns, which
is shared infrastructure outside this experiment's blast radius. Recorded rather
than papered over.
