"""kubectl wrapper used only by the gateway (credentials never leave the gateway user)."""
from __future__ import annotations

import os
import re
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


class TokenLapsed(KubeError):
    """The PRISM kube OIDC credential has expired or been revoked.

    EXPT_2: this is NOT a processing failure and must never be handed to the
    agent as one. The kube id_token lasts 24 h with no refresh token, and the
    daily re-login timer requires a human at the browser (it has been failing
    since at least 2026-11-26). A run can therefore outlive its credential.

    Left unhandled, every `pod` and `cs` call returns
    "error: You must be logged in to the server (Unauthorized)", the launcher
    sees nothing (its only pause trigger is a 429 in the Claude stream), and the
    agent spends tokens inventing workarounds for what looks like a broken
    cluster. The launcher freezes the run instead and resumes after renewal.
    """


# kubectl's wording for an expired/invalid OIDC credential. Matched on stderr.
_UNAUTH = re.compile(r"(You must be logged in to the server|Unauthorized|"
                     r"error: You must be logged in|invalid bearer token|token is expired)", re.I)


def is_token_lapse(stderr: str) -> bool:
    return bool(_UNAUTH.search(stderr or ""))


def kubectl(args: list[str], input: str | bytes | None = None, timeout: int = 600, check: bool = True) -> str:
    cmd = [kubectl_bin(), "-n", R.NAMESPACE, *args]
    p = subprocess.run(cmd, input=input.encode() if isinstance(input, str) else input,
                       capture_output=True, timeout=timeout, env=_env())
    if check and p.returncode != 0:
        err = p.stderr.decode(errors="replace")[-2000:]
        if is_token_lapse(err):
            raise TokenLapsed(f"PRISM credential expired or revoked: {err.strip()[:300]}")
        raise KubeError(f"kubectl {' '.join(args[:3])} failed ({p.returncode}): {err}")
    return p.stdout.decode(errors="replace")


def popen(args: list[str], **kw) -> subprocess.Popen:
    """Streaming kubectl (exec with stdin/stdout passthrough)."""
    return subprocess.Popen([kubectl_bin(), "-n", R.NAMESPACE, *args], env=_env(), **kw)
