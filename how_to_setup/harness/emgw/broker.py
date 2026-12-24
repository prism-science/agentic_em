"""Scoped CryoSPARC broker for EXPT_HET1 (supports both full_context and de-identified no_context runs).

One Broker per run. Allows initial_processing (W1) read-only and the run's own workspace read-write.
Applies execpin (canonical Topaz/DeepEMhancer paths) to all runs, and inbound de-identification
aliasing to no_context runs (`run.deidentify == True`).
"""
from __future__ import annotations

import datetime as _dt
import io
import os
import re
import threading
from pathlib import Path, PurePosixPath

from . import deident, execpin, podops
from . import registry as R

JOB_RE = re.compile(r"^J[0-9]+$")
SECRET = os.environ.get("EMGW_CS_SECRET") or os.path.expanduser("~/.agentic_em_private/cryosparc_rmiller")

FORBIDDEN_TYPES = {"instance_launch_test", "worker_ssd_test", "worker_gpu_test", "worker_benchmark"}
PATH_PARAM_RE = re.compile(r"(path|dir|blob|file)", re.I)
FETCH_PARAM_RE = re.compile(r"(emdb|pdb_id|url|download|fetch)", re.I)


class Denied(Exception):
    """A scope rule refused the call. str() is shown to the agent verbatim."""


_cs_lock = threading.Lock()
_cs = None


def connection():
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
            raise Denied(f"job {uid} is not in an allowed workspace")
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
        proj_display = "DATASET_2" if self.run.deidentify else R.PROJECT_UID
        return {"project": proj_display, "read_only_workspace": f"{R.PREPROC_WS} ({R.PREPROC_WS_TITLE})",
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
            w = {R.PREPROC_WS_TITLE: R.PREPROC_WS, "preprocessing": R.PREPROC_WS, "own": self.own_ws(), self.run.workspace_title: self.own_ws()}.get(workspace, workspace)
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
        evs = self.cs.api.jobs.get_event_logs(R.PROJECT_UID, uid)
        lines = []
        for e in evs[-tail:]:
            et = getattr(e, "type", "")
            tx = getattr(e, "text", "")
            eid = getattr(e, "id", "")
            if et == "image":
                imgs = [getattr(i, "filename", "") for i in (getattr(e, "imgfiles", None) or [])]
                lines.append(f"[{eid}] IMAGE {tx} {imgs}")
            else:
                lines.append(f"[{eid}] {et}: {tx}")
        return "\n".join(lines)

    def event_image(self, uid: str, event_id: str) -> bytes:
        self._job(uid)
        for e in self.cs.api.jobs.get_event_logs(R.PROJECT_UID, uid):
            if getattr(e, "id", "") == event_id:
                imgs = getattr(e, "imgfiles", None) or []
                if not imgs:
                    raise Denied(f"event {event_id} has no image")
                buf = io.BytesIO()
                self.cs.download_asset(getattr(imgs[0], "fileid"), buf)
                return buf.getvalue()
        raise Denied(f"no event {event_id} on {uid}")

    def list_files(self, uid: str, subdir: str = "") -> list[str]:
        j = self._job(uid)
        return list(j.list_files(subdir))

    def download(self, uid: str, relpath: str) -> bytes:
        j = self._job(uid)
        if relpath.startswith("/") or ".." in PurePosixPath(relpath).parts:
            raise Denied("relpath must stay inside the job directory")
        return j.download(relpath).read()

    def load_output(self, uid: str, output: str, slots: list[str] | None = None) -> bytes:
        j = self._job(uid)
        ds = j.load_output(output, slots=slots)
        buf = io.BytesIO()
        ds.save(buf)
        return buf.getvalue()

    def job_types(self) -> list[dict]:
        reg = self.cs.api.jobs.get_register()
        return [{"type": k, "title": v.title, "category": v.category}
                for k, v in sorted(reg.root.items()) if k not in FORBIDDEN_TYPES]

    def job_spec(self, jtype: str) -> dict:
        if jtype in FORBIDDEN_TYPES:
            raise Denied(f"job type {jtype} is not available")
        reg = self.cs.api.jobs.get_register().root
        if jtype not in reg:
            raise Denied(f"unknown job type {jtype}")
        s = reg[jtype]
        params = {}
        for k, v in s.params_base.root.items():
            params[k] = {"title": v.title, "type": v.type, "value": v.value, "desc": getattr(v, "desc", "")}
        inputs = {k: {"type": v.type, "title": v.title, "min": v.count_min, "max": v.count_max,
                      "slots": [x.name for x in v.slots]} for k, v in s.inputs.root.items()}
        outputs = {k: {"type": v.type, "title": v.title} for k, v in s.outputs.root.items()}
        return {"type": jtype, "title": s.title, "category": s.category, "params": params, "inputs": inputs, "outputs": outputs}

    # ── creation / execution ─────────────────────────────────────────────────
    def _check_type(self, jtype: str, caller: str | None):
        if jtype in FORBIDDEN_TYPES:
            raise Denied(f"job type {jtype} is not allowed")
        from .scope import check_create
        check_create(self.run, caller, jtype)

    def _check_conn(self, spec: str) -> tuple[str, str]:
        if "." not in spec:
            raise Denied(f"connection must be JOB.output, got {spec!r}")
        juid, out = spec.split(".", 1)
        self._job(juid)
        return juid, out

    def _check_params(self, jtype: str, params: dict) -> dict:
        """Refuse internet-fetch params; pin executable paths; stage import files. Returns (rewritten) params."""
        params = deident.inbound_obj(dict(params)) if self.run.deidentify else dict(params)
        out = dict(params)
        for k, v in params.items():
            if FETCH_PARAM_RE.search(k) and v not in (None, "", False):
                raise Denied(f"parameter {k} would fetch data from the internet; not available (no web access)")
        try:
            out = execpin.apply(jtype, out)
        except execpin.ExecPinned as e:
            raise Denied(str(e))
        if "import" in jtype:
            for k, v in params.items():
                if isinstance(v, str) and (PATH_PARAM_RE.search(k) or v.startswith("/")) and v:
                    out[k] = self._stage_import(v)
        return out

    def _stage_import(self, path: str) -> str:
        """Accept a path inside WORK_DIR, IMPORT_DIR (agentic_staging), or RAW_DIR; copy WORK_DIR/staging files
        into the run's immutable import directory on the CryoSPARC volume so CryoSPARC master can read them."""
        p = str(PurePosixPath(path))
        if ".." in PurePosixPath(p).parts:
            raise Denied("import path may not contain '..'")
        if p == R.RAW_DIR or p.startswith(R.RAW_DIR + "/"):
            return p
        wd = self.run.work_dir.rstrip("/")
        staging = R.staging_dir(self.run.name, alias=False).rstrip("/")
        base = wd if (p == wd or p.startswith(wd + "/")) else (
            staging if (p == staging or p.startswith(staging + "/")) else None)
        if base is None:
            raise Denied(f"import paths must lie inside your work directory {wd}, $IMPORT_DIR, or the raw data directory")
        rel = p[len(base):].lstrip("/")
        if not rel:
            raise Denied("import path must name a file or glob inside your work directory")
        rel_dir, pat = (rel.rsplit("/", 1) if "/" in rel else ("", rel))
        if not re.fullmatch(r"[A-Za-z0-9._*?\[\]-]+", pat) \
                or (rel_dir and not re.fullmatch(r"[A-Za-z0-9._/-]+", rel_dir)) \
                or ".." in rel_dir.split("/"):
            raise Denied("import file names may contain only letters, digits, . _ - and the wildcards * ? [ ]")
        stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        dst = f"{R.PROJECT_DIR}/agentic_imports/{self.run.workspace_title}/{stamp}"
        src_dir = f"{base}/{rel_dir}" if rel_dir else base
        q = podops.q
        if base == staging:
            # Staging is already on the CryoSPARC volume; pod sandbox path uses alias for expt2.
            pod_src = deident.outbound(src_dir) if self.run.deidentify else src_dir
            chk = podops.start(self.run, "fg", [], f"shopt -s nullglob; f=({q(pod_src)}/{pat}); echo ${{#f[@]}}")
            o, err = chk.communicate(timeout=120)
            if chk.returncode or not (o.decode().strip().isdigit() and int(o.decode().strip()) > 0):
                raise Denied(f"no files matched {path} in your staging directory: {err.decode(errors='replace')[-200:]}")
            return p
        src_cmd = (f"shopt -s nullglob; cd {q(src_dir)} 2>/dev/null || exit 2; "
                   f"files=({pat}); [ ${{#files[@]}} -gt 0 ] || exit 3; tar -chf - -- \"${{files[@]}}\"")
        p_in = podops.start(self.run, "fg", [], src_cmd)
        p_out = podops.popen(
            ["exec", "-i", self.run.pod, "-c", "worker", "--", "bash", "-c",
             f"set -e; install -d -o 1500 -g 1500 -m 0755 {q(dst)}; "
             f"setpriv --reuid=1500 --regid=1500 --init-groups tar -xf - -C {q(dst)}"],
            stdin=p_in.stdout, stdout=podops.subprocess.PIPE, stderr=podops.subprocess.PIPE,
        )
        p_in.stdout.close()
        _, err_out = p_out.communicate(timeout=1800)
        err_in = p_in.stderr.read().decode(errors="replace")
        p_in.wait(timeout=60)
        if p_in.returncode == 2:
            raise Denied(f"import directory does not exist in your work directory: {path}")
        if p_in.returncode == 3:
            raise Denied(f"no files matched {path} in your work directory")
        if p_in.returncode or p_out.returncode:
            raise Denied(f"could not stage import files from {path}: {(err_in + err_out.decode(errors='replace'))[-300:]}")
        return f"{dst}/{pat}"

    def create_job(self, jtype: str, params: dict, inputs: dict[str, list[str]], title: str = "",
                   caller: str | None = None) -> str:
        own = self.own_ws()
        if not own:
            raise Denied(f"create your workspace first: cs workspace-create  (title {self.run.workspace_title})")
        self._check_type(jtype, caller)
        conns = {k: [self._check_conn(s) for s in v] for k, v in inputs.items()}
        params = self._check_params(jtype, params)
        j = self.project.create_job(own, jtype, params=params, title=title)
        for k, pairs in conns.items():
            for juid, out in pairs:
                j.connect(k, juid, out)
        return j.uid

    def set_param(self, uid: str, key: str, value):
        j = self._job(uid, write=True)
        fixed = self._check_params(j.model.spec.type, {key: value})
        j.set_param(key, fixed[key])
        return True

    def connect(self, uid: str, target_input: str, source: str):
        j = self._job(uid, write=True)
        juid, out = self._check_conn(source)
        j.connect(target_input, juid, out)
        return True

    def disconnect(self, uid: str, target_input: str, idx: int | None = None):
        j = self._job(uid, write=True)
        j.disconnect(target_input, connection_idx=idx)
        return True

    def queue(self, uid: str, lane: str | None = None):
        j = self._job(uid, write=True)
        if lane and lane != self.run.lane:
            raise Denied(f"you may queue only on your lane {self.run.lane}")
        try:
            j.queue(lane=self.run.lane)
            return {"queued": uid, "lane": self.run.lane}
        except Exception as e:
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

    # ── External jobs ────────────────────────────────────────────────────────
    def external_create(self, title: str, caller: str | None = None) -> str:
        own = self.own_ws()
        if not own:
            raise Denied("create your workspace first: cs workspace-create")
        from .scope import check_create
        check_create(self.run, caller, "snowflake")
        return self.project.create_external_job(own, title=title).uid

    def external_add_input(self, uid: str, itype: str, name: str, src: str, slots: list[str] | None = None):
        j = self._external(uid)
        juid, out = self._check_conn(src)
        if not slots:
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

    def interact(self, uid: str, action: str, body: dict):
        j = self._job(uid, write=True)
        return j.interact(action, body)

    # ── accounting & monitor read-only view ──────────────────────────────────
    def job_records(self) -> list[dict]:
        own = self.own_ws()
        if not own:
            return []
        rows = []
        for j in self.project.find_jobs(workspace_uid=own):
            m = j.model
            rows.append({"uid": m.uid, "type": m.spec.type, "title": m.title, "status": str(m.status),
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
