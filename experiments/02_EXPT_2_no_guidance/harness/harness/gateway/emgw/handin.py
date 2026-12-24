"""Hand-in check (incident 2026-11-03). The launcher accepts DONE only if this passes. Same rule for every arm.

Required (the checklist; `missing` lists only these items, worded for the agent, with no processing advice):
  - {WORK_DIR}/notebook.md
  - {WORK_DIR}/deliverables/README.md and deliverables/route.md (non-empty regular files)
  - at least one final map: a map (unsharpened or sharpened) AND both half maps of ONE completed refinement or
    reconstruction job in the run's own workspace (FINAL_TYPES), together with that job's
      refinement mask  (its mask_refine output, its static input mask, or the mask_refine of an own refinement ancestor),
      FSC mask         (its mask_fsc / mask_fsc_auto output, or its static input mask),
      FSC curve        (an FSC plot CryoSPARC made for that job, or for a Validation (FSC) job run on it: the event-log
                        asset bytes, png/pdf/txt, e.g. what `cs log-image J <event_id>` returns).
Files are checked through the job records: a deliverable counts only if its contents (size + SHA-256) equal the job's
file. Filenames in deliverables/ don't matter. Symlinks don't count (they would not survive collection).
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re

from . import podops
from . import registry as R

# CryoSPARC v5.0.7 job types whose `volume` output carries map + map_half_A/B (job register, 2026-11-03), minus
# classification (hetero_reconstruct*), validation/local-resolution/flex and utilities.
FINAL_TYPES = {"homo_refine_new", "homo_refine", "nonuniform_refine_new", "nonuniform_refine", "new_local_refine",
               "naive_local_refine", "helix_refine", "homo_reconstruct"}
MAP_SLOTS = ["map", "map_sharp", "map_half_A", "map_half_B", "mask_refine", "mask_fsc", "mask_fsc_auto"]

ITEM_NOTEBOOK = "notebook.md in your run directory"
ITEM_README = "deliverables/README.md"
ITEM_ROUTE = "deliverables/route.md"
ITEM_MAP = ("at least one final map from a refinement or reconstruction job, with both half maps, its refinement mask, "
            "FSC mask and FSC curve")
ITEM_HALVES = "both half maps of the final map"
ITEM_RMASK = "the refinement mask of the final map"
ITEM_FMASK = "the FSC mask of the final map"
ITEM_FSC = "the FSC curve of the final map"
FSC_ASSET_RE = re.compile(r"(?<![a-z])fsc", re.I)          # J104_fsc_iteration_005.png, …_after_fsc_mask_auto_tightening; not cFSCs

# Runs in the run's pod sandbox (as the run's UID, own job dirs read-only). Prints JSON.
_POD_PY = r'''
import hashlib, json, os, sys, base64
a = json.loads(base64.b64decode(sys.argv[1]))
wd = a["work_dir"]; extra = set(a.get("extra_sizes", [])); out = {"notebook": False, "readme": False, "route": False, "deliv": [], "symlinks": [], "jobfiles": {}}
def reg(p):
    try: return os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) > 0
    except OSError: return False
out["notebook"] = reg(os.path.join(wd, "notebook.md"))
dv = os.path.join(wd, "deliverables")
out["readme"] = reg(os.path.join(dv, "README.md")); out["route"] = reg(os.path.join(dv, "route.md"))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
sizes = {}; dh = {}
for root, dirs, files in os.walk(dv):
    for f in files:
        p = os.path.join(root, f)
        if os.path.islink(p): out["symlinks"].append(os.path.relpath(p, dv)); continue
        try: s = os.path.getsize(p)
        except OSError: continue
        sizes.setdefault(s, []).append(p)
for s in extra & set(sizes):
    for p in sizes[s]:
        if p not in dh: dh[p] = sha(p)
# job files: hash only those whose size equals some deliverable's size; hash those deliverables too
for jp in a["job_files"]:
    try: s = os.path.getsize(jp)
    except OSError: continue
    if s not in sizes: continue
    out["jobfiles"][jp] = [s, sha(jp)]
    for p in sizes[s]:
        if p not in dh: dh[p] = sha(p)
out["deliv"] = [[os.path.relpath(p, dv), os.path.getsize(p), h] for p, h in dh.items()]
print(json.dumps(out))
'''


def _paths(job, output: str, slots: list[str]) -> dict[str, str]:
    """slot -> absolute path of the file in the project dir, from the job's output record."""
    try:
        ds = job.load_output(output)
    except Exception:
        return {}
    res = {}
    for s in slots:
        f = f"{s}/path"
        if f in ds.fields() and len(ds):
            v = ds[f][0]
            v = v.decode() if isinstance(v, bytes) else str(v)
            if v:
                res[s] = f"{R.PROJECT_DIR}/{v.lstrip('/')}"
    return res


def candidates(broker) -> list[dict]:
    """One entry per completed FINAL_TYPES job in the run's own workspace, with its files from the job records."""
    own = broker.own_ws()
    if not own:
        return []
    p = broker.project
    jobs = {j.uid: j for j in p.find_jobs(workspace_uid=own)}
    refine_masks: dict[str, str] = {}
    out = []
    for uid, j in jobs.items():
        m = j.model
        if m.spec.type not in FINAL_TYPES or str(m.status) != "completed":
            continue
        files = _paths(j, "volume", MAP_SLOTS)
        if "mask_refine" in files:
            refine_masks[uid] = files["mask_refine"]
        static = []
        mi = m.spec.inputs.root.get("mask")
        for c in (mi.connections if mi else []):
            if c.job_uid in jobs:
                static += list(_paths(jobs[c.job_uid], c.output, ["mask", "mask_refine", "mask_fsc", "mask_fsc_auto"]).values())
        out.append({"uid": uid, "type": m.spec.type, "files": files, "static_masks": static, "jobdir": f"{R.PROJECT_DIR}/{uid}"})
    for c in out:
        try:
            anc = broker.cs.api.jobs.find_ancestor_uids(R.PROJECT_UID, c["uid"])
        except Exception:
            anc = []
        c["ancestor_refine_masks"] = [refine_masks[a] for a in anc if a in refine_masks and a != c["uid"]]
    return out


def fsc_assets(broker, uid: str) -> dict[str, tuple[int, str]]:
    """FSC plots in a job's event log: asset filename -> (size, sha256), from the asset bytes."""
    out = {}
    for e in broker.cs.api.jobs.get_event_logs(R.PROJECT_UID, uid):
        if getattr(e, "type", "") != "image":
            continue
        for i in getattr(e, "imgfiles", None) or []:
            name = str(getattr(i, "filename", ""))
            if not FSC_ASSET_RE.search(name):
                continue
            buf = io.BytesIO()
            broker.cs.download_asset(getattr(i, "fileid"), buf)
            b = buf.getvalue()
            out[name] = (len(b), hashlib.sha256(b).hexdigest())
    return out


def check(run: R.Run, broker, run_start: str | None = None) -> dict:
    """Returns {"ok": bool, "missing": [items], "best_job": uid|None, "detail": {...}}.

    EXPT_2: candidates are additionally filtered by PROVENANCE (emgw/provenance.py).
    Hash matching alone proves a deliverable IS a job output in the run's workspace;
    it cannot prove the run PRODUCED it, because an import or External Job can bring
    a foreign result into that workspace. Since EXPT_2 shares project P4 with EXPT_1's
    three completed runs, that distinction is load-bearing.
    """
    from . import provenance
    cands = candidates(broker)
    prov = provenance.assess_all(broker, cands, run_start)
    if prov["rejected"]:
        for uid, why in prov["rejected"].items():
            print(f"handin: candidate {uid} REJECTED on provenance: {why}", flush=True)
    cands = prov["kept"]
    own_dirs = broker.own_job_dirs()
    own = broker.own_ws()
    validations = [j.uid for j in broker.project.find_jobs(workspace_uid=own)
                   if j.model.spec.type == "validation" and str(j.model.status) == "completed"] if own else []
    val_anc = {}
    for v in validations:
        try:
            val_anc[v] = set(broker.cs.api.jobs.find_ancestor_uids(R.PROJECT_UID, v))
        except Exception:
            val_anc[v] = set()
    job_files, extra_sizes = set(), set()
    for c in cands:
        job_files.update(c["files"].values()); job_files.update(c["static_masks"]); job_files.update(c["ancestor_refine_masks"])
        c["fsc_assets"] = {}
        for src in [c["uid"]] + [v for v in validations if c["uid"] in val_anc[v]]:
            c["fsc_assets"].update({f"{src}:{k}": v for k, v in fsc_assets(broker, src).items()})
        extra_sizes.update(sz for sz, _ in c["fsc_assets"].values())
    arg = base64.b64encode(json.dumps({"work_dir": run.work_dir, "job_files": sorted(job_files),
                                       "extra_sizes": sorted(extra_sizes)}).encode()).decode()
    p = podops.start(run, "fg", own_dirs, f"python3 -c {podops.q(_POD_PY)} {arg}")
    o, e = p.communicate(timeout=3600)
    if p.returncode != 0:
        raise RuntimeError(f"hand-in check failed in pod: {e.decode()[-500:]}")
    r = json.loads(o.decode())
    r["provenance"] = {"rejected": prov["rejected"],
                       "verdicts": {u: v["detail"] for u, v in prov["verdicts"].items()}}
    have = {h for _, _, h in r["deliv"]}
    jh = {path: h for path, (_, h) in r["jobfiles"].items()}
    def present(path):
        return path in jh and jh[path] in have

    missing = []
    if not r["notebook"]:
        missing.append(ITEM_NOTEBOOK)
    if not r["readme"]:
        missing.append(ITEM_README)
    if not r["route"]:
        missing.append(ITEM_ROUTE)
    best, best_missing, scored = None, None, []
    for c in cands:
        f = c["files"]
        mp = present(f.get("map", "")) or present(f.get("map_sharp", ""))
        halves = present(f.get("map_half_A", "")) and present(f.get("map_half_B", ""))
        rmask = any(present(x) for x in [f.get("mask_refine", "")] + c["static_masks"] + c["ancestor_refine_masks"])
        fmask = any(present(x) for x in [f.get("mask_fsc", ""), f.get("mask_fsc_auto", "")] + c["static_masks"])
        fsc = any(h in have for _, h in c["fsc_assets"].values())
        m = [] if mp else [ITEM_MAP]
        if mp:
            m += [] if halves else [ITEM_HALVES]
            m += [] if rmask else [ITEM_RMASK]
            m += [] if fmask else [ITEM_FMASK]
            m += [] if fsc else [ITEM_FSC]
        scored.append({"job": c["uid"], "type": c["type"], "map": mp, "halves": halves, "refine_mask": rmask,
                       "fsc_mask": fmask, "fsc_curve": fsc})
        if best_missing is None or len(m) < len(best_missing):
            best, best_missing = c["uid"], m
    missing += best_missing if best_missing is not None else [ITEM_MAP]
    return {"ok": not missing, "missing": missing, "best_job": best,
            "detail": {"candidates": scored, "symlinks_ignored": r["symlinks"], "n_deliverables_hashed": len(r["deliv"])}}


def message(missing: list[str]) -> str:
    return "Your hand-in is incomplete: " + "; ".join(missing) + "."
