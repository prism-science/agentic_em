"""kubectl wrapper used only by the gateway (credentials never leave the gateway user)."""
from __future__ import annotations

import os
import shutil
import subprocess

from . import registry as R

KUBECONFIG = os.environ.get("EMGW_KUBECONFIG") or os.path.expanduser("~/.kube/cluster-oidc.yaml")
_GWBIN = os.path.expanduser("~/.local/bin")     # kubectl + kubectl-oidc_login (PI-installed)


def _env() -> dict:
    env = {k: v for k, v in os.environ.items() if k in ("HOME", "LANG", "USER", "LOGNAME")}
    path = os.environ.get("PATH", "/usr/bin:/bin")
    if os.path.isdir(_GWBIN):
        path = f"{_GWBIN}:{path}"
    env.update(PATH=path, KUBECONFIG=KUBECONFIG)
    return env


def kubectl_bin() -> str:
    return shutil.which("kubectl", path=_env()["PATH"]) or "kubectl"


class KubeError(RuntimeError):
    pass


def kubectl(args: list[str], input: str | bytes | None = None, timeout: int = 600, check: bool = True) -> str:
    cmd = [kubectl_bin(), "-n", R.NAMESPACE, *args]
    p = subprocess.run(cmd, input=input.encode() if isinstance(input, str) else input,
                       capture_output=True, timeout=timeout, env=_env())
    if check and p.returncode != 0:
        raise KubeError(f"kubectl {' '.join(args[:3])} failed ({p.returncode}): {p.stderr.decode(errors='replace')[-2000:]}")
    return p.stdout.decode(errors="replace")


def popen(args: list[str], **kw) -> subprocess.Popen:
    """Streaming kubectl (exec with stdin/stdout passthrough)."""
    return subprocess.Popen([kubectl_bin(), "-n", R.NAMESPACE, *args], env=_env(), **kw)
