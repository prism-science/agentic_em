"""`pod` operations for EXPT_HET1: every agent command runs through /agentic/agent-exec in its own pod.

Binds BOTH EXPT_HET1/tools (ro, overlay) and EXPT_1/tools (ro, base).
For `no_context` runs (`run.deidentify == True`), binds neutral `/project/J*`, `/data/movies`, and
`/project/agentic_staging/...` instead of real `/mnt/cryosparc-data/...` paths.
"""
from __future__ import annotations

import posixpath
import re
import subprocess

from . import deident
from . import registry as R
from .kube import popen

NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


class PodDenied(Exception):
    pass


def binds(run: R.Run, own_job_dirs: list[str]) -> list[str]:
    a = []
    if run.deidentify:
        for j in R.PREPROC_JOBS:
            a += ["--ro", f"/project/{j}"]
        for d in own_job_dirs:
            a += ["--ro", deident.outbound(d)]
        a += ["--ro", "/data/movies", "--ro", R.TOOLS_OVERLAY_DIR, "--ro", R.TOOLS_DIR,
              "--rw", run.work_dir, "--rw", R.staging_dir(run.name, alias=True)]
    else:
        for j in R.PREPROC_JOBS:
            a += ["--ro", f"{R.PROJECT_DIR}/{j}"]
        for d in own_job_dirs:
            a += ["--ro", d]
        a += ["--ro", R.RAW_DIR, "--ro", R.TOOLS_OVERLAY_DIR, "--ro", R.TOOLS_DIR,
              "--rw", run.work_dir, "--rw", R.staging_dir(run.name, alias=False)]
    return a


def exec_args(run: R.Run, mode: str, own_job_dirs: list[str], cmd: str = "x", name: str | None = None,
              cwd: str | None = None, stdin: bool = False) -> list[str]:
    a = ["exec", *(["-i"] if stdin else []), run.pod, "-c", "worker", "--", "env", "-i", "/agentic/agent-exec",
         "--run", run.name, "--uid", str(run.sandbox_uid), "--mode", mode]
    if name:
        if not NAME_RE.match(name):
            raise PodDenied("job names may contain only letters, digits, '.', '_' and '-' (max 64)")
        a += ["--name", name]
    if cwd:
        a += ["--cwd", cwd]
    a += binds(run, own_job_dirs) + ["--", cmd]
    return a


def start(run: R.Run, mode: str, own_job_dirs: list[str], cmd: str = "x", name: str | None = None,
          cwd: str | None = None, stdin: bool = False) -> subprocess.Popen:
    return popen(exec_args(run, mode, own_job_dirs, cmd, name, cwd, stdin),
                 stdin=subprocess.PIPE if stdin else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def push_dest_ok(run: R.Run, dest: str) -> str:
    d = posixpath.normpath(dest if dest.startswith("/") else posixpath.join(run.work_dir, dest))
    if d == run.work_dir or d.startswith(run.work_dir + "/") or d == "/scratch" or d.startswith("/scratch/"):
        return d
    raise PodDenied(f"you can copy files only into your work directory {run.work_dir} or /scratch (got {dest})")


def q(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"
