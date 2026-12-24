# D1: Environment inventory (draft, 2026-11-02)

Status: **complete for phase 4** (tool tree, GPU tests in the arm-pod sandbox; details in reports/tools_inventory.md). 2 GPUs per arm (PI decision).

## Control host (workstation)
| Item | Value |
|---|---|
| Host | `<workstation>`, Ubuntu, systemd 259, 16 cores, 60 GB RAM, 827 GB free |
| GPU | RTX 3090 (to be hidden from run users) |
| Claude Code | 2.1.316 at `~/.local/bin/claude`; Team subscription (Davis Lab); model pinned to `claude-opus-5-5` |
| Network | Tailscale; `cryosparc.example.org` → 100.102.144.42 (HTTPS 200) |
| Missing | tmux (fallback supervisor only); user lingering is off |

## actl / Kubernetes
| Item | Value |
|---|---|
| actl | v0.8.5 (`~/.local/bin/actl`), with kubectl v1.37.2, kubelogin v1.36.4, devspace v6.3.21 |
| Auth | kubeconfig `~/.kube/cluster-oidc.yaml` (API `kctl.example.org:6443`); OIDC through dex.example.org → GitHub (authcode, browser). Token cached in `~/.kube/cache/oidc-login/`, id-token valid until 2026-12-02. The device-code grant is **not** registered for the client |
| Namespace | `diffuse` (the only one where we can create pods) |
| Commands | `actl pod up <proj> --profile P --image I [--no-attach]` · `actl pod down <proj>` · `actl pod list` · `actl pod exec <proj> -- cmd` · `actl pod logs <proj>` · no copy command (`attach` + scp, or `kubectl exec` with tar) |
| PI helpers | `pup` / `pdown` / `pexec` = `actl pod up` / `down` / `exec` with `-n diffuse` (inferred from the help text; `actl pod exec agentic-em -- …` was verified) |
| RBAC | Create/delete/exec/patch pods, deployments, services, PVCs, networkpolicies; **get/list secrets**; impersonate serviceaccounts. So raw `kubectl` pod specs are possible (custom securityContext, readOnly/subPath mounts) |
| Profiles | `4x` = 4 GPU / 8 CPU / 256 GiB, **fits on only 2 nodes now**; `8x` no fit |
| Images | catalog listed (pytorch, cuda, sbgrid, phenix, …); **none contains a CryoSPARC worker, ChimeraX, RELION, etc.** |

## Storage
| Mount | Backing | Notes |
|---|---|---|
| `/mnt/cryosparc-data` (PVC `cryosparc-data`) | NFSv3, 10.x.x.x | 182 TB, **56 TB free**, shared with `/mnt/diffuse-shared` and all Astera users |
| `/mnt/diffuse-shared` (PVC `diffuse-shared`) | same server | `agentic_EM/` exists (README, figures, processing, summaries) |
| **Squash** | **all_squash to 65534** | Every UID, including root and CryoSPARC's 1500, reads and writes as 65534. Tested: uid 2002 read uid 2001's mode-600 file; `chown` fails; no setfacl in the image. **POSIX permissions/ACLs cannot separate runs.** |

## CryoSPARC
| Item | Value |
|---|---|
| Version | **v5.0.7+260921**, master pod `cryosparc-master-0`, `CRYOSPARC_MASTER_HOSTNAME=cryosparc-master-0.cryosparc-master.diffuse.svc.cluster.local`, base port 61000, runs as uid 1500 |
| Web/API | https://cryosparc.example.org (reverse proxy; `/api` reachable from the workstation) |
| Lanes / targets | `astera-gpu`: worker-0, worker-1 (1 × H200 each, 12 CPU, 112 GiB, SSD cache 1.8 TB); `astera-gpu-burst`: worker-b-0 (2 × H200); `astera-gpu-burst2`: worker-c-0 (2 × H200). Only the worker-0/1 pods are running now |
| Projects | P1 Validation; **P2 "AgenticEM Processing - EMPIAR 10853"** at the expected dir (verified) |
| P2 workspaces | only **W1 `preprocessing`**: J1/J2 import_movies, J3/J4 patch_motion_correction_multi, J5/J6 patch_ctf_estimation_multi, all completed |
| License | `CRYOSPARC_LICENSE_ID` in the master/worker pod env, and a k8s secret → readable by anyone holding our kubeconfig |

## cryosparc-tools
`/mnt/diffuse-shared/software/cryosparc-tools/`: self-contained CPython 3.12.16 + venv, **cryosparc-tools 5.0.3**, which matches the v5.0 master. It supports a token login (`python -m cryosparc.tools login`, token in `~/.config/cryosparc-tools/auth.json`).

## Data
| Item | Value |
|---|---|
| Raw movies | `/mnt/cryosparc-data/raw/EMPIAR-10853/`: **12,299 .tif** (flat dir) + `CountRef_20210311_109_000.mrc`, `CountRef_20210312_96-1_000.mrc`; 3.7 TB; download log COMPLETE (2026-10-25), one truncated file re-fetched 2026-10-30 |
| Preprocessed | J3 (20210311, 4,161 DW micrographs, 765 GB), J4 (20210312, 8,137, 1.5 TB) in `<P2>/J{3,4}/motioncorrected/`; CTF in J5 (5.3 GB), J6 (11 GB). 12,298 micrographs vs 12,299 movies (one short; check in D2) |

## Test pod (2026-11-02, `actl pod up em-setup-test --profile 4x --image cuda`)
4 × NVIDIA H200 143,771 MiB, driver 580.173.02 / CUDA 13.0; CPU 8 requested, limit 48 (node has 104); 256 GiB; `/scratch` 439 GB local NVMe;
mounts: home PVC, diffuse-shared, diffuse-shared-slow (rclone B2), `/programs` (SBGrid hostPath: phenix, ccp4, pymol only), **no cryosparc-data**;
pod runs as root; the internet is reachable (pypi 200); master:61000 reachable; cryosparc-tools 5.0.3 imports from the shared venv.
Image digest `registry.example.org/library/cuda@sha256:fa55df09e0b55d8fa997f95e193034a0a458a8708f97d65a1fce4cfd476f4918`.

## CryoSPARC worker image (for route A)
`registry.example.org/library/cryosparc:v5.0.7-ubuntu22.04-2026-10-13.1` @ `sha256:4d019af4f4b56de52b226c14346b3a500e71f7951f363cb24455dd37efa9c3d3`;
Ubuntu 22.04.5, runs as cryosparcuser 1500, has unshare/setpriv/nsenter/apt-get, no python3/bwrap/sudo.

## Gateway → CryoSPARC
cryosparc-tools 5.0.3 in a local Python 3.12.16 venv (uv 0.13.6) connects to `https://cryosparc.example.org` as <user>: `test_connection() == True`, server v5.0.7.

## Capacity (2026-11-02)
GPU nodes the `diffuse` namespace may use: g038 g124 g349 g360 g371 g424 (8 × H200 each, 104 CPU, ~1 TB). Free with CPU: g349 5 GPU/47 CPU,
g424 4/63, g371 2/63, g124 4 GPU but 0 CPU. → **3 arms × 2 GPUs** (PI decision).

## Software inventory (guidance tools)
| Tool | Status |
|---|---|
| CryoSPARC Micrograph Denoiser / Junk Detector | available (v5.0.7 ≥ 4.7); run on the workers |
| cryosparc-tools | 5.0.3 (shared venv) |
| Phenix | SBGrid `/programs` (version to record); also image `phenix` (2.1-6048) |
| RELION, Topaz, crYOLO, cryoDRGN, pyem, UCSF ChimeraX, cryoFILTER, LocScale, DeepEMhancer, EMReady | **not installed** in any image or shared tree; to be installed into a shared read-only tool tree (weights pre-downloaded) in phase 3, then listed here with versions |
| Python stack (numpy, matplotlib, mrcfile) | not in the cuda/cryosparc images; goes in the tool tree |
