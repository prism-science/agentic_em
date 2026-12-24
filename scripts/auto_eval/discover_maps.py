#!/usr/bin/env python3
"""Discover and extract paired half-maps + delivered atomic models for any completed AgenticEM run.

Reads `results/<run>/work_dir_files.tar` and `cryosparc_jobs.json`, classifies each half-map pair
into `consensus` vs `local` (with primary vs companion priority), and merges cleanly into
`<eval_dir>/out/maps_manifest.json` and `<eval_dir>/out/models_manifest.json`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import tarfile
from pathlib import Path

JOB_RE = re.compile(r"(?<![A-Za-z0-9])(J\d{1,5})(?![A-Za-z0-9])")
HALF_A_RE = re.compile(r"(?:map_half_A|half_map_A|half_A|halfA|half1(?:_unfil)?|class001_half1_unfil)\.mrc$", re.I)
HALF_B_RE = re.compile(r"(?:map_half_B|half_map_B|half_B|halfB|half2(?:_unfil)?|class001_half2_unfil)\.mrc$", re.I)

CONSENSUS_JOB_TYPES = {"nonuniform_refine_new", "nonuniform_refine", "homo_refine_new", "homo_refine"}
LOCAL_JOB_TYPES = {"new_local_refine", "naive_local_refine"}


def _pair_key(path_str: str) -> tuple[str, str] | None:
    """Return (normalized_stem, 'A'|'B') if path_str looks like a half-map .mrc."""
    low = path_str.lower()
    if not low.endswith(".mrc") or "mask" in Path(low).name or "locres" in Path(low).name:
        return None
    if HALF_A_RE.search(path_str):
        stem = HALF_A_RE.sub("", path_str)
        return (stem, "A")
    if HALF_B_RE.search(path_str):
        stem = HALF_B_RE.sub("", path_str)
        return (stem, "B")
    return None


def _extract_job_uid(path_str: str, known_uids: set[str]) -> str | None:
    # Prefer UIDs in filename first, then parent directories
    fname = Path(path_str).name
    for cand in (fname, path_str):
        hits = JOB_RE.findall(cand)
        for h in hits:
            if h in known_uids:
                return h
    hits = JOB_RE.findall(path_str)
    return hits[0] if hits else None


def _classify_map(path_str: str, job_rec: dict | None) -> tuple[str, str]:
    """Return (set_name ['consensus'|'local'], role_hint)."""
    low = path_str.lower()
    jtype = (job_rec or {}).get("type", "")
    jtitle = ((job_rec or {}).get("title") or "").lower()

    if "relion" in low:
        if any(k in low for k in ("focused", "local", "receptor", "pocket", "maska", "mask_a")):
            return "local", "relion_local"
        return "consensus", "relion_consensus"

    if jtype in LOCAL_JOB_TYPES:
        return "local", "local_refine"
    if jtype in CONSENSUS_JOB_TYPES:
        if any(k in low for k in ("focused", "local", "receptor", "pocket", "state")):
            return "local", "focused_refine"
        return "consensus", "consensus_refine"

    if any(k in low or k in jtitle for k in ("whole_complex", "consensus_full", "global", "full_complex", "consensus_j")):
        if not any(k in low for k in ("focused", "receptor_consensus", "state1", "state2", "state3", "state4", "pocket")):
            return "consensus", "consensus"
    if any(k in low or k in jtitle for k in ("focused", "local", "receptor", "pocket", "state", "ligand", "subtract")):
        return "local", "local_state"
    return "consensus", "consensus"


def _extract_member(tf: tarfile.TarFile, member_name: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 0:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    src = tf.extractfile(member_name)
    if src is None:
        raise RuntimeError(f"cannot extract {member_name}")
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    with src, tmp.open("wb") as fo:
        while True:
            buf = src.read(4 << 20)
            if not buf:
                break
            fo.write(buf)
    tmp.replace(dst)


def discover_for_run(eval_dir: Path, run_name: str, res_dir: Path) -> tuple[dict, dict]:
    tar_path = res_dir / "work_dir_files.tar"
    if not tar_path.is_file():
        raise FileNotFoundError(f"missing {tar_path}")

    jobs = json.loads((res_dir / "cryosparc_jobs.json").read_text()) if (res_dir / "cryosparc_jobs.json").is_file() else []
    job_by_uid = {j["uid"]: j for j in jobs if j.get("uid")}
    known_uids = set(job_by_uid)

    tf = tarfile.open(tar_path)
    members = [m for m in tf.getmembers() if m.isfile() and m.size > 0]

    # 1. Pair half-maps under deliverables/
    pairs: dict[str, dict[str, str]] = {}
    for m in members:
        if not m.name.startswith("deliverables/"):
            continue
        pk = _pair_key(m.name)
        if pk is None:
            continue
        stem, side = pk
        pairs.setdefault(stem, {})[side] = m.name

    # Build map entries, deduplicating identical (job_uid, set) if copied twice
    run_maps: dict[str, dict] = {}
    seen_job_role: set[tuple[str, str]] = set()
    candidates = []
    for stem, sides in sorted(pairs.items()):
        if "A" not in sides or "B" not in sides:
            continue
        m_a, m_b = sides["A"], sides["B"]
        uid = _extract_job_uid(m_a, known_uids)
        jrec = job_by_uid.get(uid) if uid else None
        sset, role = _classify_map(m_a, jrec)
        # Skip raw RELION halves if already represented unless explicitly kept as companion
        job_tag = uid or Path(m_a).parent.name[:24]
        dedup_k = (job_tag, sset)
        if dedup_k in seen_job_role:
            continue
        seen_job_role.add(dedup_k)

        # Priority score for choosing primary consensus / primary local for Phenix RSR
        low = m_a.lower()
        prio = 0
        if "relion" in low:
            prio -= 50
        if "primary" in low or "parent" in low or "whole_complex" in low or "consensus_full" in low:
            prio += 30
        if jrec and jrec.get("type") in CONSENSUS_JOB_TYPES:
            prio += 20
        if jrec and jrec.get("type") in LOCAL_JOB_TYPES:
            prio += 25
        if any(k in low for k in ("state3", "state4", "poorly", "partly", "backup", "alt", "loose")):
            prio -= 15
        if "state1" in low and "pure" not in low:
            prio += 5
        if "state2" in low:
            prio += 4
        # Prefer larger job UID slightly (later refined job) as tiebreaker
        if uid and uid[1:].isdigit():
            prio += int(uid[1:]) * 1e-5

        safe_tag = re.sub(r"[^A-Za-z0-9_]+", "_", job_tag)
        key = f"{run_name}_{safe_tag}"
        candidates.append((prio, key, sset, role, job_tag, m_a, m_b, jrec))

    # Pick primary consensus & primary local + at most 2 top companion local maps for RSR
    cons_cands = sorted([c for c in candidates if c[2] == "consensus" and "relion" not in c[3]], key=lambda x: -x[0])
    loc_cands = sorted([c for c in candidates if c[2] == "local" and "relion" not in c[3]], key=lambda x: -x[0])
    rsr_keys = set()
    if cons_cands:
        rsr_keys.add(cons_cands[0][1])
    for c in loc_cands[:3]:  # primary local + up to 2 top companion/state locals
        rsr_keys.add(c[1])
    primary_cons_key = cons_cands[0][1] if cons_cands else (candidates[0][1] if candidates else None)
    primary_loc_key = loc_cands[0][1] if loc_cands else None

    for prio, key, sset, role, job_tag, m_a, m_b, jrec in candidates:
        mdir = eval_dir / "maps" / key
        h1_p = mdir / "h1.mrc"
        h2_p = mdir / "h2.mrc"
        full_p = mdir / "full.mrc"
        _extract_member(tf, m_a, h1_p)
        _extract_member(tf, m_b, h2_p)
        run_maps[key] = {
            "set": sset,
            "arm": run_name,
            "job": job_tag,
            "role": role,
            "is_primary": (key == primary_cons_key) or (key == primary_loc_key),
            "run_rsr": key in rsr_keys,
            "h1": str(h1_p),
            "h2": str(h2_p),
            "full": str(full_p),
            "src_h1": m_a,
            "src_h2": m_b,
            "job_type": (jrec or {}).get("type"),
            "job_title": (jrec or {}).get("title"),
        }
        print(f"MAP  {key:26s} set={sset:9s} primary={str(run_maps[key]['is_primary']):5s} rsr={str(run_maps[key]['run_rsr']):5s} src={m_a}", flush=True)

    # 2. Extract delivered atomic models (prefer .cif over duplicate .pdb with same stem; skip single-chain fragments if full complex exists)
    model_members = [
        m for m in members
        if m.name.startswith("deliverables/") and m.name.lower().endswith((".cif", ".mmcif", ".pdb"))
    ]
    # Deduplicate by basename (since ch_arm2_rep1 puts copies in both deliverables/models/ and state folders)
    by_stem: dict[str, list[tarfile.TarInfo]] = {}
    for m in model_members:
        stem = Path(m.name).stem
        by_stem.setdefault(stem, []).append(m)

    run_models: dict[str, dict] = {}
    for stem, mlist in sorted(by_stem.items()):
        low_s = stem.lower()
        # Skip single-chain peptide-only or pocket-framework helper fragments if complex models exist
        if any(k in low_s for k in ("cortistatin14_chaina", "chaina", "framework_chainr", "peptide_only", "initial", "unrefined")) and len(by_stem) > 1:
            continue
        # Prefer .cif/.mmcif over .pdb
        mlist.sort(key=lambda x: (0 if x.name.lower().endswith((".cif", ".mmcif")) else 1, len(x.name)))
        chosen = mlist[0]
        dst = eval_dir / "models" / run_name / Path(chosen.name).name
        _extract_member(tf, chosen.name, dst)

        # Match model to its target map key (by job UID in filename/path, else primary local/consensus)
        uid = _extract_job_uid(chosen.name, known_uids)
        target_key = None
        if uid:
            cand_k = f"{run_name}_{uid}"
            if cand_k in run_maps:
                target_key = cand_k
        if target_key is None:
            if any(k in low_s for k in ("6chain", "full", "complex_j", "consensus", "global")) and primary_cons_key:
                target_key = primary_cons_key
            elif primary_loc_key:
                target_key = primary_loc_key
            else:
                target_key = primary_cons_key

        mkey = f"{run_name}__{stem}"
        run_models[mkey] = {
            "run": run_name,
            "stem": stem,
            "model_path": str(dst),
            "src_path": chosen.name,
            "map_key": target_key,
            "bytes": chosen.size,
        }
        print(f"MOD  {mkey:42s} -> map={target_key} ({chosen.size:,d} B)", flush=True)

    # Also save route.md and README.md into <eval_dir>/docs/<run>/
    docs_dir = eval_dir / "docs" / run_name
    docs_dir.mkdir(parents=True, exist_ok=True)
    for want in ("deliverables/route.md", "deliverables/README.md", "notebook.md"):
        try:
            _extract_member(tf, want, docs_dir / Path(want).name)
        except Exception:
            pass

    tf.close()
    return run_maps, run_models


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-dir", type=Path, required=True)
    ap.add_argument("--run", action="append", required=True, help="run_name=/path/to/results/run_name")
    ns = ap.parse_args()

    out_dir = ns.eval_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    man_p = out_dir / "maps_manifest.json"
    mod_p = out_dir / "models_manifest.json"
    maps_all = json.loads(man_p.read_text()) if man_p.is_file() else {}
    mods_all = json.loads(mod_p.read_text()) if mod_p.is_file() else {}

    for spec in ns.run:
        rname, rpath = spec.split("=", 1)
        rm, rmod = discover_for_run(ns.eval_dir, rname, Path(rpath))
        maps_all.update(rm)
        mods_all.update(rmod)

    man_p.write_text(json.dumps(maps_all, indent=1))
    mod_p.write_text(json.dumps(mods_all, indent=1))
    print(f"WROTE {man_p} ({len(maps_all)} maps) and {mod_p} ({len(mods_all)} models)")


if __name__ == "__main__":
    main()
