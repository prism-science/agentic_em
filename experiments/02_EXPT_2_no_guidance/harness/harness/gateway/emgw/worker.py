"""Per-arm CryoSPARC worker pods (route A): manifests, apply, readiness, lane registration.

One StatefulSet per arm (or per setup-test pod): cryosparc-worker-<key>, 1 replica, GPUS whole GPUs.
The worker container runs the stock CryoSPARC worker as uid 1500; agent commands enter only through
/agentic/agent-exec (ConfigMap), which sandboxes them as the run's own UID (see k8s/pod-scripts/).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import deident as _deident
from . import registry as R
from .kube import kubectl

SCRIPTS_DIR = R.HARNESS / "k8s" / "pod-scripts"
# EXPT_2's own ConfigMap. EXPT_1 applies one called "agentic-em-pod-scripts"
# holding ITS agent-exec (whose bind whitelist points at EXPT_1 paths). Sharing
# the name would mean whichever experiment applied last silently replaced the
# other's in-pod sandbox script. Same collision class as the workspace titles,
# StatefulSet names and lanes.
CONFIGMAP = "agentic-em-expt2-pod-scripts"


def configmap_manifest() -> dict:
    data = {p.name: p.read_text() for p in sorted(SCRIPTS_DIR.iterdir()) if p.is_file()}
    return {"apiVersion": "v1", "kind": "ConfigMap",
            "metadata": {"name": CONFIGMAP, "namespace": R.NAMESPACE,
                         "labels": {"app.kubernetes.io/part-of": "agentic-em-expt2"}},
            "data": data}


def statefulset_manifest(run: R.Run, seccomp: str = "Unconfined") -> dict:
    """Manifest for the pod serving `run` (its WORK_DIR is the only run dir mounted)."""
    proj_sub = R.PROJECT_DIR.removeprefix("/mnt/cryosparc-data/")
    raw_sub = R.RAW_DIR.removeprefix("/mnt/cryosparc-data/")
    work_sub = run.work_dir.removeprefix("/mnt/diffuse-shared/")
    tools_sub = R.TOOLS_DIR.removeprefix("/mnt/diffuse-shared/")
    # De-identification: the ALIASED paths must also RESOLVE inside the pod.
    # rep1 leak (found in analysis 2026-12-04): deident.py aliased gateway OUTPUT to /project and
    # /data/movies, but neither existed in the pod, so agents that ran code there discovered the real
    # path and hard-coded it -- arm3 literally tested `os.path.isdir("/project/J3")` and fell back to
    # /mnt/.../CS-agenticem-processing-empiar-10853-v2. 65 uses in arm2, 1 in arm3, 0 in arm1 (an
    # ASYMMETRIC exposure between arms, which is the real problem). The accession was visible on the
    # filesystem; nothing was reached over the network (361/361 egress requests were the model API).
    # The real path must stay mounted as well -- CryoSPARC resolves job paths by absolute path from the
    # master's database -- so this removes the NEED to find it rather than making it absent. Taken with
    # the outbound aliasing, an agent now has no reason to look.
    alias_of = {real: alias for real, alias in _deident.ALIASES}
    proj_alias = alias_of.get(R.PROJECT_DIR)
    raw_alias = alias_of.get(R.RAW_DIR)
    labels = {"app.kubernetes.io/name": "cryosparc", "app.kubernetes.io/component": "worker",
              "cryosparc.example.org/lane": run.lane, "app.kubernetes.io/part-of": "agentic-em-expt2",
              "agentic-em/pod-key": run.pod_key}
    res = {"cpu": str(R.POD_CPU), "memory": f"{R.POD_MEM_GI}Gi", "nvidia.com/gpu": str(R.GPUS)}
    container = {
        "name": "worker", "image": R.WORKER_IMAGE,
        "command": ["/usr/bin/tini", "--", "/bin/bash", "/agentic/entry.sh"],
        "env": [{"name": "CRYOSPARC_LICENSE_ID",
                 "valueFrom": {"secretKeyRef": {"name": "cryosparc-license", "key": "license-id"}}},
                {"name": "CRYOSPARC_VERSION", "value": R.CRYOSPARC_VERSION},   # must match the master (2026-11-22)
                {"name": "AGENTIC_EM_RUN", "value": run.name}],
        "resources": {"requests": res, "limits": res},
        "securityContext": {
            "runAsUser": 0, "runAsGroup": 0, "runAsNonRoot": False, "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"], "add": ["SETUID", "SETGID", "CHOWN", "FOWNER", "DAC_OVERRIDE", "KILL"]},
            "appArmorProfile": {"type": "Unconfined"},       # PI-approved: needed for unprivileged mount namespaces
            "seccompProfile": {"type": seccomp}},
        "readinessProbe": {"exec": {"command": ["sh", "-c", "ss -ltn | grep -q ':2222 '"]},
                           "periodSeconds": 30, "failureThreshold": 3, "timeoutSeconds": 1},
        "volumeMounts": [
            {"name": "software", "mountPath": "/opt/cryosparc"},
            {"name": "scratch", "mountPath": "/scratch"},
            {"name": "dshm", "mountPath": "/dev/shm"},
            {"name": "ssh-key", "mountPath": "/etc/cryosparc-ssh", "readOnly": True},
            {"name": "scripts", "mountPath": "/agentic", "readOnly": True},
            {"name": "csdata", "mountPath": R.PROJECT_DIR, "subPath": proj_sub},
            {"name": "csdata", "mountPath": R.RAW_DIR, "subPath": raw_sub, "readOnly": True},
            # the same data under the de-identified names the agent is given (see above)
            *([{"name": "csdata", "mountPath": proj_alias, "subPath": proj_sub}] if proj_alias else []),
            *([{"name": "csdata", "mountPath": raw_alias, "subPath": raw_sub, "readOnly": True}]
              if raw_alias else []),
            {"name": "csdata", "mountPath": "/mnt/cryosparc-data/exports", "subPath": "exports", "readOnly": True},
            {"name": "shared", "mountPath": R.TOOLS_DIR, "subPath": tools_sub, "readOnly": True},
            {"name": "shared", "mountPath": run.work_dir, "subPath": work_sub},
            {"name": "sbgrid", "mountPath": "/programs", "readOnly": True},     # SBGrid (Phenix, CCP4), as in actl pods
        ],
    }
    return {
        "apiVersion": "apps/v1", "kind": "StatefulSet",
        "metadata": {"name": run.statefulset, "namespace": R.NAMESPACE, "labels": dict(labels)},
        "spec": {
            "serviceName": "cryosparc-worker", "replicas": 1, "podManagementPolicy": "Parallel",
            "selector": {"matchLabels": {"app.kubernetes.io/name": "cryosparc", "app.kubernetes.io/component": "worker",
                                         "agentic-em/pod-key": run.pod_key}},
            "template": {
                "metadata": {"labels": labels, "annotations": {"agentic-em/run": run.name}},
                "spec": {
                    "automountServiceAccountToken": False,
                    "enableServiceLinks": False,
                    "terminationGracePeriodSeconds": 30,
                    "securityContext": {"fsGroup": 1500, "fsGroupChangePolicy": "OnRootMismatch"},
                    "affinity": {"nodeAffinity": {"requiredDuringSchedulingIgnoredDuringExecution": {"nodeSelectorTerms": [
                        {"matchExpressions": [
                            {"key": "astera.org/ns-diffuse", "operator": "In", "values": ["true"]},
                            {"key": "nvidia.com/gpu.present", "operator": "In", "values": ["true"]},
                            {"key": "astera.org/pool", "operator": "In", "values": ["vp"]}]}]}}},
                    "tolerations": [{"effect": "NoSchedule", "key": k, "operator": "Exists"}
                                    for k in ("nvidia.com/gpu", "astera.org/namespace", "astera.org/min-actl-version")],
                    "containers": [container],
                    "volumes": [
                        {"name": "csdata", "persistentVolumeClaim": {"claimName": "cryosparc-data"}},
                        {"name": "shared", "persistentVolumeClaim": {"claimName": "diffuse-shared"}},
                        {"name": "dshm", "emptyDir": {"medium": "Memory", "sizeLimit": "32Gi"}},
                        {"name": "ssh-key", "secret": {"secretName": "cryosparc-ssh", "defaultMode": 256,
                                                       "items": [{"key": "id_ed25519.pub", "path": "id_ed25519.pub"}]}},
                        {"name": "scripts", "configMap": {"name": CONFIGMAP, "defaultMode": 0o755}},
                        {"name": "sbgrid", "hostPath": {"path": "/shared/sbgrid", "type": "Directory"}},
                    ],
                },
            },
            "volumeClaimTemplates": [
                {"metadata": {"name": "software"},
                 "spec": {"accessModes": ["ReadWriteOnce"], "storageClassName": "local-path",
                          "resources": {"requests": {"storage": "50Gi"}}}},
                {"metadata": {"name": "scratch"},
                 "spec": {"accessModes": ["ReadWriteOnce"], "storageClassName": "local-path",
                          "resources": {"requests": {"storage": "1Ti"}}}},
            ],
        },
    }


def apply(obj: dict) -> str:
    return kubectl(["apply", "-f", "-"], input=json.dumps(obj)).strip()


def wait_ready(run: R.Run, timeout_s: int = 1800) -> None:
    kubectl(["rollout", "status", f"statefulset/{run.statefulset}", f"--timeout={timeout_s}s"], timeout=timeout_s + 120)
    kubectl(["wait", "--for=condition=Ready", f"pod/{run.pod}", f"--timeout={timeout_s}s"], timeout=timeout_s + 120)


MASTER_POD = "cryosparc-master-0"
MASTER_KNOWN_HOSTS = "/opt/cryosparc/home/.ssh/known_hosts"


def trust_host_key(run: R.Run) -> str:
    """2026-11-23: a worker pod on a new software PVC has a new sshd host key (/opt/cryosparc/ssh/), and the master
    (StrictHostKeyChecking accept-new) refuses a CHANGED key, so jobs fail with 'Host key verification failed'.
    Read the pod's key through kubectl (trusted channel, no trust-on-first-use) and, only if the master does not
    already hold exactly this key for this host, replace that one host's entry in the master's known_hosts."""
    pub = kubectl(["exec", run.pod, "-c", "worker", "--", "cat", "/opt/cryosparc/ssh/ssh_host_ed25519_key.pub"]).split()
    if len(pub) < 2 or pub[0] != "ssh-ed25519":
        raise RuntimeError(f"unexpected host key on {run.pod}: {pub[:1]}")
    host = f"[{run.worker_host}]:2222"
    line = f"{host} {pub[0]} {pub[1]}"
    script = (f'H={json.dumps(host)}; F={MASTER_KNOWN_HOSTS}; L="$(cat)"; '
              'if ssh-keygen -F "$H" -f "$F" 2>/dev/null | grep -qF -- "${L#* }"; then echo unchanged; exit 0; fi; '
              'ssh-keygen -F "$H" -f "$F" >/dev/null 2>&1 && ssh-keygen -R "$H" -f "$F" >/dev/null 2>&1; '
              'printf "%s\\n" "$L" >> "$F" && echo replaced')
    return kubectl(["exec", "-i", MASTER_POD, "--", "bash", "-c", script], input=line).strip()


def register_lane(run: R.Run) -> str:
    """cryosparcw connect as cryosparcuser inside the pod: this worker becomes the only target of lane run.lane."""
    rams = R.POD_MEM_GI // 8 - 2      # leave ~16 GiB for agent tools and the OS
    cmd = ("setpriv --reuid=1500 --regid=1500 --init-groups env HOME=/opt/cryosparc/home USER=cryosparcuser LOGNAME=cryosparcuser _TYPER_STANDARD_TRACEBACK=1 "
           "CRYOSPARC_LICENSE_ID=\"$CRYOSPARC_LICENSE_ID\" "
           "/opt/cryosparc/cryosparc_worker/bin/cryosparcw connect "
           f"--worker {run.worker_host} --master {R.MASTER_HOST} --port {R.BASE_PORT} "
           f"--lane {run.lane} --sshstr cryosparcuser@{run.worker_host} "
           f"--ssdpath /scratch/cryosparc-cache --ssdquota 800000 --ssdreserve 50000 "
           f"--cpus {R.POD_CPU - 2} --rams {rams}")
    return kubectl(["exec", run.pod, "-c", "worker", "--", "bash", "-c", cmd])


def gpu_uuids(run: R.Run) -> list[str]:
    out = kubectl(["exec", run.pod, "-c", "worker", "--", "env", "-i", "PATH=/usr/bin:/bin",
                   "nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"])
    return [x.strip() for x in out.splitlines() if x.strip()]
