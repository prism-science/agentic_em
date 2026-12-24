"""Hand-in check for EXPT_HET1.

Requires ALL standard deliverables (notebook.md, deliverables/README.md, deliverables/route.md,
at least one completed final refinement map + both half maps + refinement & FSC masks + FSC curve —
from CryoSPARC OR standalone RELION — PLUS at least one non-empty Phenix-refined atomic model
coordinate file (.cif, .mmcif, or .pdb; not a symlink) under deliverables/).
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re

from . import deident, podops
from . import registry as R

FINAL_TYPES = {"homo_refine_new", "homo_refine", "nonuniform_refine_new", "nonuniform_refine", "new_local_refine",
               "naive_local_refine", "helix_refine", "homo_reconstruct"}
MAP_SLOTS = ["map", "map_sharp", "map_half_A", "map_half_B", "mask_refine", "mask_fsc", "mask_fsc_auto"]

ITEM_NOTEBOOK = "notebook.md in your run directory"
ITEM_README = "deliverables/README.md"
ITEM_ROUTE = "deliverables/route.md"
ITEM_MODEL = "a Phenix-refined atomic model coordinate file (.cif, .mmcif, or .pdb) under deliverables/"
ITEM_MAP = ("at least one final map from a refinement or reconstruction job, with both half maps, its refinement mask, "
            "FSC mask and FSC curve")
ITEM_HALVES = "both half maps of the final map"
ITEM_RMASK = "the refinement mask of the final map"
ITEM_FMASK = "the FSC mask of the final map"
ITEM_FSC = "the FSC curve of the final map"
FSC_ASSET_RE = re.compile(r"(?<![a-z])fsc", re.I)

_POD_PY = r'''
import hashlib, json, os, sys, base64
a = json.loads(base64.b64decode(sys.argv[1]))
wd = a["work_dir"]; extra = set(a.get("extra_sizes", []))
out = {"notebook": False, "readme": False, "route": False, "model_files": [], "relion_bundle": False, "deliv": [], "symlinks": [], "jobfiles": {}}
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
sizes = {}; dh = {}; all_deliv_rels = []
for root, dirs, files in os.walk(dv):
    for f in files:
        p = os.path.join(root, f)
        rel = os.path.relpath(p, dv)
        if os.path.islink(p): out["symlinks"].append(rel); continue
        try: s = os.path.getsize(p)
        except OSError: continue
        if s > 0:
            all_deliv_rels.append(rel)
            if f.lower().endswith((".pdb", ".cif", ".mmcif")):
                out["model_files"].append(rel)
        sizes.setdefault(s, []).append(p)
lows = [x.lower() for x in all_deliv_rels]
has_halves = sum(1 for x in lows if x.endswith(".mrc") and ("half1" in x or "half2" in x or "half_a" in x or "half_b" in x)) >= 2
has_mask = any(x.endswith(".mrc") and "mask" in x for x in lows)
has_fsc = any("fsc" in x for x in lows)
has_map = sum(1 for x in lows if x.endswith(".mrc") and "mask" not in x) >= 3
out["relion_bundle"] = bool(has_halves and has_mask and has_fsc and has_map)
for s in extra & set(sizes):
    for p in sizes[s]:
        if p not in dh: dh[p] = sha(p)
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


def check(run: R.Run, broker) -> dict:
    """Returns {"ok": bool, "missing": [items], "best_job": uid|None, "detail": {...}}."""
    cands = candidates(broker)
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
        job_files.update(c["files"].values())
        job_files.update(c["static_masks"])
        job_files.update(c["ancestor_refine_masks"])
        c["fsc_assets"] = {}
        for src in [c["uid"]] + [v for v in validations if c["uid"] in val_anc[v]]:
            c["fsc_assets"].update({f"{src}:{k}": v for k, v in fsc_assets(broker, src).items()})
        extra_sizes.update(sz for sz, _ in c["fsc_assets"].values())

    pod_job_files = sorted(deident.outbound(p) if run.deidentify else p for p in job_files)
    arg = base64.b64encode(json.dumps({"work_dir": run.work_dir, "job_files": pod_job_files,
                                       "extra_sizes": sorted(extra_sizes)}).encode()).decode()
    p = podops.start(run, "fg", own_dirs, f"python3 -c {podops.q(_POD_PY)} {arg}")
    o, e = p.communicate(timeout=3600)
    if p.returncode != 0:
        raise RuntimeError(f"hand-in check failed in pod: {e.decode()[-500:]}")
    r = json.loads(o.decode())
    have = {h for _, _, h in r["deliv"]}
    jh = {}
    for pod_path, (_, h) in r["jobfiles"].items():
        jh[pod_path] = h
        if run.deidentify:
            jh[deident.inbound(pod_path)] = h

    def present(path):
        if not path:
            return False
        if path in jh and jh[path] in have:
            return True
        if run.deidentify:
            ap = deident.outbound(path)
            return ap in jh and jh[ap] in have
        return False

    missing = []
    if not r["notebook"]:
        missing.append(ITEM_NOTEBOOK)
    if not r["readme"]:
        missing.append(ITEM_README)
    if not r["route"]:
        missing.append(ITEM_ROUTE)
    if not r.get("model_files"):
        missing.append(ITEM_MODEL)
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
    if best_missing is not None and not best_missing:
        pass
    elif r.get("relion_bundle"):
        best = best or "external_refinement"
    else:
        missing += best_missing if best_missing is not None else [ITEM_MAP]
    return {"ok": not missing, "missing": missing, "best_job": best,
            "detail": {"candidates": scored, "model_files": r.get("model_files") or [],
                       "symlinks_ignored": r["symlinks"], "n_deliverables_hashed": len(r["deliv"])}}


def message(missing: list[str]) -> str:
    return "Your hand-in is incomplete: " + "; ".join(missing) + "."
