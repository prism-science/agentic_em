"""Per-condition CryoSPARC worker pods for EXPT_HET1 (route A).

Isolated ConfigMap (`agentic-em-het1-pod-scripts`), StatefulSets (`cryosparc-worker-h1fc`,
`cryosparc-worker-h1nc`, `cryosparc-worker-h1st`), lanes (`h1_fc`, `h1_nc`, `h1_st`), and labels
(`app.kubernetes.io/part-of: agentic-em-het1`).
Mounts BOTH the shared base tools (`/mnt/diffuse-shared/agentic_EM/EXPT_1/tools`, ro) AND the
EXPT_HET1 additive tool overlay (`/mnt/diffuse-shared/agentic_EM/EXPT_HET1/tools`, ro, FIRST on PATH).
For `no_context` (`run.deidentify == True`), also mounts `/project` and `/data/movies`.
"""
from __future__ import annotations

import json

from . import deident as _deident
from . import registry as R
from .kube import kubectl

SCRIPTS_DIR = R.HARNESS / "k8s" / "pod-scripts"
CONFIGMAP = "agentic-em-het1-pod-scripts"


def configmap_manifest() -> dict:
    data = {p.name: p.read_text() for p in sorted(SCRIPTS_DIR.iterdir()) if p.is_file()}
    return {"apiVersion": "v1", "kind": "ConfigMap",
            "metadata": {"name": CONFIGMAP, "namespace": R.NAMESPACE,
                         "labels": {"app.kubernetes.io/part-of": "agentic-em-het1"}},
            "data": data}


def statefulset_manifest(run: R.Run, seccomp: str = "Unconfined") -> dict:
    proj_sub = R.PROJECT_DIR.removeprefix("/mnt/cryosparc-data/")
    raw_sub = R.RAW_DIR.removeprefix("/mnt/cryosparc-data/")
    work_sub = run.work_dir.removeprefix("/mnt/diffuse-shared/")
    tools_sub = R.TOOLS_DIR.removeprefix("/mnt/diffuse-shared/")
    tools_ov_sub = R.TOOLS_OVERLAY_DIR.removeprefix("/mnt/diffuse-shared/")

    extra_mounts = []
    if run.deidentify:
        alias_of = {real: alias for real, alias in _deident.ALIASES}
        proj_alias = alias_of.get(R.PROJECT_DIR)
        raw_alias = alias_of.get(R.RAW_DIR)
        if proj_alias:
            extra_mounts.append({"name": "csdata", "mountPath": proj_alias, "subPath": proj_sub})
        if raw_alias:
            extra_mounts.append({"name": "csdata", "mountPath": raw_alias, "subPath": raw_sub, "readOnly": True})

    labels = {"app.kubernetes.io/name": "cryosparc", "app.kubernetes.io/component": "worker",
              "cryosparc.example.org/lane": run.lane, "app.kubernetes.io/part-of": "agentic-em-het1",
              "agentic-em/condition": run.condition, "agentic-em/pod-key": run.pod_key}
    res = {"cpu": str(R.POD_CPU), "memory": f"{R.POD_MEM_GI}Gi", "nvidia.com/gpu": str(R.GPUS)}
    container = {
        "name": "worker", "image": R.WORKER_IMAGE,
        "command": ["/usr/bin/tini", "--", "/bin/bash", "/agentic/entry.sh"],
        "env": [{"name": "CRYOSPARC_LICENSE_ID",
                 "valueFrom": {"secretKeyRef": {"name": "cryosparc-license", "key": "license-id"}}},
                {"name": "CRYOSPARC_VERSION", "value": R.CRYOSPARC_VERSION},
                {"name": "AGENTIC_EM_RUN", "value": run.name}],
        "resources": {"requests": res, "limits": res},
        "securityContext": {
            "runAsUser": 0, "runAsGroup": 0, "runAsNonRoot": False, "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"], "add": ["SETUID", "SETGID", "CHOWN", "FOWNER", "DAC_OVERRIDE", "KILL"]},
            "appArmorProfile": {"type": "Unconfined"},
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
            *extra_mounts,
            {"name": "csdata", "mountPath": "/mnt/cryosparc-data/exports", "subPath": "exports", "readOnly": True},
            {"name": "shared", "mountPath": R.TOOLS_OVERLAY_DIR, "subPath": tools_ov_sub, "readOnly": True},
            {"name": "shared", "mountPath": R.TOOLS_DIR, "subPath": tools_sub, "readOnly": True},
            {"name": "shared", "mountPath": run.work_dir, "subPath": work_sub},
            {"name": "sbgrid", "mountPath": "/programs", "readOnly": True},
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
    rams = R.POD_MEM_GI // 8 - 2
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
