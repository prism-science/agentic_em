"""Scoped CryoSPARC broker (spec/03 R1–R3, R6, R7).

One Broker per run. It holds the only cryosparc-tools connection (credentials never leave the gateway user)
and allows exactly: preprocessing (W1) read-only, the run's own workspace (by exact title) read-write.
Every refusal raises Denied with the rule that was hit.
"""
from __future__ import annotations

import io
import json
import os
import re
import threading
import time
from pathlib import Path, PurePosixPath

from . import registry as R

JOB_RE = re.compile(r"^J[0-9]+$")
SECRET = os.environ.get("EMGW_CS_SECRET") or os.path.expanduser("~/.agentic_em_private/cryosparc_rmiller")

# Job types the broker never creates for an agent (would act outside the run's scope or need a GUI).
FORBIDDEN_TYPES = {"instance_launch_test", "worker_ssd_test", "worker_gpu_test", "worker_benchmark"}
# Import jobs: every path-like parameter must lie inside the run's WORK_DIR.
PATH_PARAM_RE = re.compile(r"(path|dir|blob|file)", re.I)
# Parameters that make the server fetch from the internet (e.g. import_volumes.emdb_id): web access by the
# back door, and potentially the published answer. Refused for every job type.
FETCH_PARAM_RE = re.compile(r"(emdb|pdb_id|url|download|fetch)", re.I)


class Denied(Exception):
    """A scope rule refused the call. str() is shown to the agent verbatim."""


_cs_lock = threading.Lock()
_cs = None


def connection():
    """One shared cryosparc-tools client for the gateway process (thread-safe enough: guarded calls)."""
    global _cs
    with _cs_lock:
        if _cs is None:
            from cryosparc.tools import CryoSPARC
            pw = Path(SECRET).read_text().strip()
            _cs = CryoSPARC(R.CRYOSPARC_URL, email=R.CRYOSPARC_EMAIL, password=pw)
            del pw
        return _cs


class Broker:
    def __init__(self, run: R.Run):
        self.run = run
        self.cs = connection()
        self.project = self.cs.find_project(R.PROJECT_UID)
        self._own_ws: str | None = None

    # ── scope ────────────────────────────────────────────────────────────────
    def own_ws(self, create: bool = False) -> str | None:
        if self._own_ws:
            return self._own_ws
        matches = [w for w in self.project.find_workspaces() if w.model.title == self.run.workspace_title
                   and not getattr(w.model, "deleted", False)]
        if len(matches) > 1:
            raise Denied(f"more than one workspace titled {self.run.workspace_title!r}; ask the PI")
        if matches:
            self._own_ws = matches[0].uid
        elif create:
            self._own_ws = self.project.create_workspace(self.run.workspace_title).uid
        return self._own_ws

    def allowed_ws(self) -> set[str]:
        s = {R.PREPROC_WS}
        if self.own_ws():
            s.add(self._own_ws)
        return s

    def _job(self, uid: str, write: bool = False):
        if not isinstance(uid, str) or not JOB_RE.match(uid):
            raise Denied(f"{uid!r} is not a job UID (expected e.g. J12)")
        try:
            j = self.project.find_job(uid)
        except Exception:
            raise Denied(f"job {uid} is not in an allowed workspace")   # same message: no existence oracle
        ws = set(j.model.workspace_uids)
        if not ws & self.allowed_ws():
            raise Denied(f"job {uid} is not in an allowed workspace")
        if write:
            own = self.own_ws()
            if not own or own not in ws:
                raise Denied(f"job {uid} is read-only for you: you may change only jobs in your workspace {self.run.workspace_title}")
            if ws - {own}:
                raise Denied(f"job {uid} also belongs to another workspace; it is read-only")
        return j

    def own_job_dirs(self) -> list[str]:
        own = self.own_ws()
        if not own:
            return []
        return [f"{R.PROJECT_DIR}/{j.uid}" for j in self.project.find_jobs(workspace_uid=own)]

    # ── discovery / reading ──────────────────────────────────────────────────
    def info(self) -> dict:
        return {"project": R.PROJECT_UID, "read_only_workspace": f"{R.PREPROC_WS} (preprocessing)",
                "your_workspace": self.run.workspace_title, "your_workspace_uid": self.own_ws(),
                "lane": self.run.lane, "work_dir": self.run.work_dir}

    def workspace_create(self) -> dict:
        existed = self.own_ws() is not None
        uid = self.own_ws(create=True)
        return {"workspace_uid": uid, "title": self.run.workspace_title,
                "note": "already existed (no-op)" if existed else "created"}

    def list_jobs(self, workspace: str | None = None) -> list[dict]:
        wss = sorted(self.allowed_ws())
        if workspace:
            w = {"preprocessing": R.PREPROC_WS, "own": self.own_ws(), self.run.workspace_title: self.own_ws()}.get(workspace, workspace)
            if w not in self.allowed_ws():
                raise Denied(f"workspace {workspace} is not an allowed workspace")
            wss = [w]
        out = []
        for j in self.project.find_jobs(workspace_uid=wss):
            m = j.model
            if not set(m.workspace_uids) & self.allowed_ws():
                continue
            out.append({"uid": m.uid, "type": m.spec.type, "status": str(m.status), "title": m.title,
                        "workspaces": sorted(m.workspace_uids),
                        "outputs": list(m.spec.outputs.root.keys())})
        return out

    def job(self, uid: str) -> dict:
        j = self._job(uid)
        m = j.model
        inputs = {}
        for k, v in m.spec.inputs.root.items():
            inputs[k] = [f"{c.job_uid}.{c.output}" for c in v.connections]
        outputs = {k: {"type": o.type, "items": getattr(o, "num_items", None),
                       "results": [r.name for r in o.results]} for k, o in m.spec.outputs.root.items()}
        params = m.spec.params.model_dump(exclude_defaults=True) if hasattr(m.spec.params, "model_dump") else {}
        return {"uid": m.uid, "type": m.spec.type, "title": m.title, "status": str(m.status),
                "workspaces": sorted(m.workspace_uids), "params_set": params, "inputs": inputs, "outputs": outputs,
                "created_at": str(m.created_at), "started_at": str(getattr(m, "started_at", None)),
                "completed_at": str(getattr(m, "completed_at", None)), "lane": getattr(m, "queued_to_lane", None)}

    def job_dir(self, uid: str) -> str:
        self._job(uid)
        return f"{R.PROJECT_DIR}/{uid}"

    def events(self, uid: str, tail: int = 200) -> str:
        self._job(uid)
        lines = []
        for e in self.cs.api.jobs.get_event_logs(R.PROJECT_UID, uid):
            kind = getattr(e, "type", "")
            text = getattr(e, "text", "") or ""
            extra = ""
            if kind == "image":
                imgs = getattr(e, "imgfiles", None) or []
                extra = f"  [image event {getattr(e, 'id', '')}: {len(imgs)} file(s); fetch with cs log-image {uid} {getattr(e, 'id', '')} > f.png]"
            lines.append(f"[{str(getattr(e, 'created_at', ''))[:19]}] {text}{extra}")
        return "\n".join(lines[-tail:] if tail else lines)

    def event_image(self, uid: str, event_id: str) -> bytes:
        self._job(uid)
        for e in self.cs.api.jobs.get_event_logs(R.PROJECT_UID, uid):
            if getattr(e, "id", None) == event_id and getattr(e, "type", "") == "image":
                imgs = getattr(e, "imgfiles", None) or []
                png = [i for i in imgs if str(getattr(i, "filetype", "")).endswith("png")] or imgs
                if not png:
                    break
                buf = io.BytesIO()
                self.cs.download_asset(getattr(png[0], "fileid"), buf)
                return buf.getvalue()
        raise Denied(f"no image event {event_id} in job {uid}")

    def list_files(self, uid: str, sub: str = "") -> list[str]:
        j = self._job(uid)
        sub = self._clean_rel(sub, allow_empty=True)
        return j.list_files(sub, recursive=False)

    def download(self, uid: str, rel: str) -> bytes:
        j = self._job(uid)
        rel = self._clean_rel(rel)
        buf = io.BytesIO()
        j.download_file(rel, buf)
        return buf.getvalue()

    def load_output(self, uid: str, output: str, slots: list[str] | None = None) -> bytes:
        """Return the dataset as .cs bytes (numpy format), for the agent to save locally."""
        j = self._job(uid)
        d = j.load_output(output, slots or "all")
        buf = io.BytesIO()
        d.save(buf)
        return buf.getvalue()

    @staticmethod
    def _clean_rel(rel: str, allow_empty: bool = False) -> str:
        p = PurePosixPath(rel or "")
        if (not rel and not allow_empty) or p.is_absolute() or ".." in p.parts:
            raise Denied("paths must be relative to the job directory, without '..'")
        return str(p) if rel else ""

    # ── job types ────────────────────────────────────────────────────────────
    def job_types(self) -> list[dict]:
        return [{"type": sp.type, "title": sp.title, "category": sp.category}
                for sp in self.cs.job_register.specs if not sp.hidden and sp.type not in FORBIDDEN_TYPES]

    def job_spec(self, jtype: str) -> dict:
        for sp in self.cs.job_register.specs:
            if sp.type == jtype:
                d = json.loads(sp.model_dump_json())
                keep = {k: d.get(k) for k in ("type", "title", "category", "description", "inputs", "outputs", "params")}
                return keep
        raise Denied(f"unknown job type {jtype!r}; see cs job-types")

    # ── creating and running ─────────────────────────────────────────────────
    def _check_type(self, jtype: str, caller: str | None):
        if jtype in FORBIDDEN_TYPES:
            raise Denied(f"job type {jtype} is not available to runs")
        from .scope import check_create
        check_create(self.run, caller, jtype)

    def _check_conn(self, src: str) -> tuple[str, str]:
        if not isinstance(src, str) or "." not in src:
            raise Denied(f"input source {src!r} must look like J12.output_name")
        juid, out = src.split(".", 1)
        self._job(juid)
        return juid, out

    def _check_params(self, jtype: str, params: dict) -> dict:
        """Refuse internet-fetch parameters; pin executable paths; stage import files from WORK_DIR.
        Returns the (rewritten) params."""
        from . import deident, execpin
        # EXPT_2: the agent speaks in neutral aliases (/project, /data/movies); translate to real paths
        # before any validation, so scope checks below see the real filesystem.
        params = deident.inbound_obj(dict(params))
        out = dict(params)
        for k, v in params.items():
            if FETCH_PARAM_RE.search(k) and v not in (None, "", False):
                raise Denied(f"parameter {k} would fetch data from the internet; not available (no web access)")
        # EXPT_2: executable paths are chosen by the gateway, never by the caller (see execpin.py).
        try:
            out = execpin.apply(jtype, out)
        except execpin.ExecPinned as e:
            raise Denied(str(e))
        if "import" in jtype:
            for k, v in params.items():
                if isinstance(v, str) and (PATH_PARAM_RE.search(k) or v.startswith("/")) and v:
                    out[k] = self._stage_import(v)
        return out

    COPY_LIMIT = 2 << 30      # imports straight from WORK_DIR are copied; above 2 GiB use the import dir (moved, no copy)

    def _stage_import(self, v: str) -> str:
        """CryoSPARC's master validates import paths and can't see /mnt/diffuse-shared. Two ways in:
        - from the run's import dir <project>/agentic_staging/<run>/ (on the CryoSPARC volume): files are MOVED
          (rename, no copy) into <project>/agentic_imports/<run>/<stamp>/, out of the run's reach, then checked;
        - from WORK_DIR, up to COPY_LIMIT in total: copied, read through the run's own sandbox.
        Returns the new path (same file name or glob)."""
        from . import podops
        from .kube import popen, kubectl
        import subprocess, datetime as _dt
        p = os.path.normpath(v)
        staging, work = R.staging_dir(self.run.name), self.run.work_dir.rstrip("/")
        base = staging if p.startswith(staging + "/") else work if p.startswith(work + "/") else None
        if base is None:
            raise Denied(f"imports may read only from your import dir {staging} or your work directory {work} (got {v})")
        rel_dir, pattern = os.path.split(p[len(base) + 1:])
        if not re.fullmatch(r"[A-Za-z0-9._*?\[\]-]{1,200}", pattern) or not re.fullmatch(r"[A-Za-z0-9._/-]{0,400}", rel_dir) \
                or ".." in rel_dir.split("/"):
            raise Denied("import file names may contain only letters, digits, . _ - and the wildcards * ? [ ]")
        stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        dst = f"{R.PROJECT_DIR}/agentic_imports/{self.run.name}/{stamp}"
        src_dir = f"{base}/{rel_dir}" if rel_dir else base
        q = podops.q
        if base == staging:
            script = (
                "set -u; shopt -s nullglob; "
                f"S={q(src_dir)}; D={q(dst)}; "
                '[ -d "$S" ] && [ "$(realpath -e "$S")" = "$S" ] || { echo "ERR not a plain directory inside your import dir"; exit 3; }; '
                f'cd "$S" || exit 3; files=( {pattern} ); [ ${{#files[@]}} -gt 0 ] || {{ echo "ERR no files match"; exit 3; }}; '
                'mkdir -p "$D" && mv -- "${files[@]}" "$D"/ || { echo "ERR move failed"; exit 3; }; '
                'bad=$(find "$D" -mindepth 1 ! -type f | head -3); '
                'if [ -n "$bad" ]; then mv -- "$D"/* "$S"/ 2>/dev/null; rmdir "$D"; echo "ERR only plain files can be imported (no links or folders)"; exit 4; fi; '
                f'chown -R 1500:1500 {q(R.PROJECT_DIR + "/agentic_imports")} 2>/dev/null; '
                'echo "OK $(ls "$D" | wc -l) $(du -sb "$D" | cut -f1)"')
            out = kubectl(["exec", self.run.pod, "-c", "worker", "--", "env", "-i", "PATH=/usr/bin:/bin", "/bin/bash", "-c", script],
                          check=False, timeout=600).strip().splitlines()
            last = out[-1] if out else "ERR no answer from the pod"
            if not last.startswith("OK"):
                raise Denied(f"could not import {v}: {last[4:]}")
            return f"{dst}/{pattern}"
        # from WORK_DIR: size check, then copy through the run's sandbox
        sz = podops.start(self.run, "fg", [], f"cd {q(src_dir)} && du -cbL -- {pattern} | tail -1 | cut -f1")
        o, _ = sz.communicate(timeout=600)
        try:
            total = int(o.split()[-1])
        except Exception:
            raise Denied(f"could not import {v}: no matching files in your work directory")
        if total > self.COPY_LIMIT:
            raise Denied(f"{total / 2**30:.1f} GiB is too large to copy from your work directory; write the files into your "
                         f"import dir {staging} instead (they are then moved, not copied)")
        rd = podops.start(self.run, "fg", [], f"cd {q(src_dir)} && tar -c -h --hard-dereference -f - -- {pattern}")
        wr = popen(["exec", "-i", self.run.pod, "-c", "worker", "--", "env", "-i", "PATH=/usr/bin:/bin", "/bin/bash", "-c",
                    f"umask 022 && mkdir -p {q(dst)} && tar -x --no-same-owner --no-same-permissions -C {q(dst)} -f - "
                    f"&& chown -R 1500:1500 {q(R.PROJECT_DIR + '/agentic_imports')} 2>/dev/null; ls {q(dst)} | wc -l"],
                   stdin=rd.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        rd.stdout.close()
        n, err = wr.communicate(timeout=7200)
        rd.wait(timeout=60)
        if rd.returncode or wr.returncode or not n.strip() or n.strip() == b"0":
            raise Denied(f"could not stage {v} for import (no matching files in your work directory?)")
        return f"{dst}/{pattern}"

    def create_job(self, jtype: str, params: dict, inputs: dict[str, list[str]], title: str = "",
                   caller: str | None = None) -> str:
        own = self.own_ws()
        if not own:
            raise Denied(f"create your workspace first: cs workspace-create  (title {self.run.workspace_title})")
        self._check_type(jtype, caller)
        conns = {k: [self._check_conn(s) for s in v] for k, v in inputs.items()}
        params = self._check_params(jtype, params)
        j = self.project.create_job(own, jtype, params=params, title=title)
        for name, srcs in conns.items():
            for juid, out in srcs:
                try:
                    j.connect(name, juid, out)
                except Exception as e:
                    raise RuntimeError(f"{j.uid} was created, but connecting input {name!r} to {juid}.{out} failed: {e}. "
                                       f"Fix with cs connect {j.uid} <input> <J.output>, or cs job-spec {jtype} for input names")
        return j.uid

    def set_param(self, uid: str, name: str, value) -> bool:
        j = self._job(uid, write=True)
        value = self._check_params(j.model.spec.type, {name: value})[name]
        return j.set_param(name, value)

    def connect(self, uid: str, target_input: str, src: str) -> bool:
        j = self._job(uid, write=True)
        juid, out = self._check_conn(src)
        return j.connect(target_input, juid, out)

    def disconnect(self, uid: str, target_input: str, idx: int | None = None):
        j = self._job(uid, write=True)
        j.disconnect(target_input, idx)
        return True

    def queue(self, uid: str, lane: str | None = None):
        j = self._job(uid, write=True)
        if lane and lane != self.run.lane:
            raise Denied(f"you may queue only on your lane {self.run.lane}")
        try:
            j.queue(lane=self.run.lane)
            return {"queued": uid, "lane": self.run.lane}
        except Exception as e:
            # Interactive job types (Select 2D, Inspect Picks, Curate Exposures, ...) run on the CryoSPARC master
            # and must be queued without a lane; same for every arm.
            if "interactive" not in str(e).lower():
                raise
            j.queue()
            return {"queued": uid, "lane": None, "note": "interactive job type: runs on the CryoSPARC master"}

    def wait(self, uid: str, timeout: int | None = None) -> str:
        j = self._job(uid)
        return j.wait_for_done(timeout=timeout)

    def kill(self, uid: str):
        self._job(uid, write=True).kill()
        return True

    def clear(self, uid: str):
        self._job(uid, write=True).clear()
        return True

    def set_title(self, uid: str, title: str):
        self._job(uid, write=True).set_title(title)
        return True

    # ── External jobs (R6/R7) ────────────────────────────────────────────────
    def external_create(self, title: str, caller: str | None = None) -> str:
        own = self.own_ws()
        if not own:
            raise Denied("create your workspace first: cs workspace-create")
        from .scope import check_create
        check_create(self.run, caller, "snowflake")   # external job = mechanical helper
        return self.project.create_external_job(own, title=title).uid

    def external_add_input(self, uid: str, itype: str, name: str, src: str, slots: list[str] | None = None):
        j = self._external(uid)
        juid, out = self._check_conn(src)
        if not slots:   # --slots is optional (TOOLS.md): default = every slot the source output carries (incl. passthrough)
            spec = self.cs.find_job(R.PROJECT_UID, juid).model.spec.outputs.root.get(out)
            slots = list(dict.fromkeys(r.name for r in spec.results)) if spec else []
            if not slots:
                raise Denied(f"{src} has no slots to connect; pass --slots a,b")
        j.add_input(itype, name=name, slots=slots)
        j.connect(name, juid, out)
        return True

    def external_add_output(self, uid: str, otype: str, name: str, slots: list[str], passthrough: str | None = None):
        j = self._external(uid)
        j.add_output(otype, name=name, slots=slots, passthrough=passthrough)
        return True

    def external_save(self, uid: str, name: str, cs_bytes: bytes):
        from cryosparc.dataset import Dataset
        j = self._external(uid)
        d = Dataset.load(io.BytesIO(cs_bytes))
        with j.run():
            j.save_output(name, d)
        return {"saved": f"{uid}.{name}", "rows": len(d)}

    def _external(self, uid: str):
        j = self._job(uid, write=True)
        if j.model.spec.type != "snowflake":
            raise Denied(f"{uid} is not an External job")
        return self.cs.find_external_job(R.PROJECT_UID, uid)

    # ── interactive jobs (R6) ────────────────────────────────────────────────
    def interact(self, uid: str, action: str, body: dict):
        j = self._job(uid, write=True)
        return j.interact(action, body)

    # ── accounting (launcher/audit) ──────────────────────────────────────────
    def job_records(self) -> list[dict]:
        own = self.own_ws()
        if not own:
            return []
        rows = []
        for j in self.project.find_jobs(workspace_uid=own):
            m = j.model
            rows.append({"uid": m.uid, "type": m.spec.type, "status": str(m.status),
                         "created_at": str(m.created_at), "started_at": str(getattr(m, "started_at", None)),
                         "completed_at": str(getattr(m, "completed_at", None)),
                         "lane": getattr(m, "queued_to_lane", None),
                         "gpus": _gpu_count(m),
                         "inputs": {k: [f"{c.job_uid}.{c.output}" for c in v.connections]
                                    for k, v in m.spec.inputs.root.items()}})
        return rows


def _gpu_count(m) -> int | None:
    ra = getattr(m, "resources_allocated", None)
    if ra is None:
        return None
    d = ra.model_dump() if hasattr(ra, "model_dump") else (ra if isinstance(ra, dict) else {})
    slots = d.get("slots") or {}
    return len(slots.get("GPU") or [])
