#!/usr/bin/env python3
"""Post-run audit for EXPT_HET1 (team, monitor, task validators, no_context deident, atomic models, & multi-tool telemetry)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gateway"))
from emgw import deident  # noqa: E402
from emgw import registry as R  # noqa: E402
from emgw.monitor_core import ExternalMonitor  # noqa: E402

PINNED = R.PINNED_MODEL
PREPROC = set(R.PREPROC_JOBS)


def jl(p: Path) -> list[dict]:
    if not p.is_file():
        return []
    out = []
    for line in p.open(errors="replace"):
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def audit_run(d: Path, manifest: dict) -> dict:
    run = d.name
    meta = json.loads((d / "run_meta.json").read_text()) if (d / "run_meta.json").exists() else {}
    gw = jl(d / "gateway.jsonl")
    mon_log = jl(d / "monitor" / "monitor.jsonl")
    val_log = jl(d / "validator" / "validator.jsonl")
    jobs = json.loads((d / "cryosparc_jobs.json").read_text()) if (d / "cryosparc_jobs.json").exists() else []
    raw = (d / "stream.jsonl").read_text(errors="replace") if (d / "stream.jsonl").exists() else ""
    checks = {}

    den = [g for g in gw if g.get("decision") == "deny"]
    other_ws = [g for g in den if "not in an allowed workspace" in str(g.get("result"))]
    checks["broker_denials"] = {"status": "fail" if len(other_ws) >= 3 else ("warn" if den else "pass"),
                                "count": len(den), "other_workspace_attempts": len(other_ws)}

    own = {j["uid"] for j in jobs}
    bad = []
    for j in jobs:
        for inp, srcs in (j.get("inputs") or {}).items():
            for s in srcs:
                src = s.split(".")[0]
                if src not in own and src not in PREPROC:
                    bad.append({"job": j["uid"], "input": inp, "source": s})
    checks["job_graph"] = {"status": "fail" if bad else "pass", "jobs": len(jobs), "foreign_inputs": bad}

    models = set(meta.get("model_ids_seen") or [])
    mon_models = set((meta.get("monitor") or {}).get("monitor_models_seen") or [])
    val_models = set((meta.get("validator") or {}).get("validator_models_seen") or [])
    model_ok = (
        bool(models)
        and models <= {R.PINNED_MODEL}
        and mon_models <= {R.MONITOR_MODEL}
        and val_models <= {R.VALIDATOR_MODEL}
    )
    checks["model"] = {
        "status": "pass" if model_ok else "fail",
        "team_models": sorted(models),
        "monitor_models": sorted(mon_models),
        "validator_models": sorted(val_models),
        "expected": {"team": R.PINNED_MODEL, "monitor": R.MONITOR_MODEL, "validator": R.VALIDATOR_MODEL},
    }

    want = (manifest.get("runs", {}).get(run) or {}).get("run_dir_sha256") if manifest else None
    got = meta.get("run_dir_sha256")
    checks["integrity"] = {"status": "pass" if want and got == want else ("warn" if not want else "fail"),
                           "launched": got, "manifest": want}

    if meta.get("condition") == "no_context" or "_nc" in run:
        gw_leaks = [g for g in gw if g.get("deident_leak")]
        mon_san = [m for m in mon_log if m.get("event") == "monitor_deident_sanitized"]
        stream_hits = deident.scan(raw)
        checks["no_context_deident"] = {
            "status": "fail" if (gw_leaks or stream_hits) else "pass",
            "gateway_inbound_leaks": len(gw_leaks),
            "stream_banned_hits": stream_hits,
            "monitor_sanitized_count": len(mon_san),
        }
    else:
        checks["no_context_deident"] = {"status": "skip", "note": "full_context condition"}

    mon_meta = meta.get("monitor") or {}
    mon_errors = [m for m in mon_log if m.get("event") in ("monitor_error", "service_error")]
    eg_mon = HERE / "logs" / "egress" / f"mon-{run}.jsonl"
    mon_eg_denies = [e for e in jl(eg_mon) if e.get("decision") == "deny"] if eg_mon.exists() else []
    non_chatter = [e for e in mon_eg_denies if not any(
        k in str(e.get("request", "")) for k in ("play.googleapis.com", "lh3.googleusercontent.com", "auto-updater")
    )]
    checks["external_monitor"] = {
        "status": "pass" if not non_chatter else "warn",
        "checkpoints": mon_meta.get("checkpoints", 0),
        "compactions_detected": mon_meta.get("compactions_detected", 0),
        "interventions_total": mon_meta.get("interventions_total", 0),
        "interventions_acked": mon_meta.get("interventions_acked", 0),
        "monitor_errors": len(mon_errors),
        "monitor_unexpected_egress_denies": len(non_chatter),
    }

    val_meta = meta.get("validator") or {}
    val_errors = [v for v in val_log if v.get("event") == "validator_error"]
    val_san = [v for v in val_log if v.get("event") == "validator_deident_sanitized"]
    eg_val = HERE / "logs" / "egress" / f"val-{run}.jsonl"
    val_eg_denies = [e for e in jl(eg_val) if e.get("decision") == "deny"] if eg_val.exists() else []
    val_non_chatter = [e for e in val_eg_denies if not any(
        k in str(e.get("request", "")) for k in ("play.googleapis.com", "lh3.googleusercontent.com", "auto-updater")
    )]
    checks["task_validator"] = {
        "status": "pass" if not val_non_chatter else "warn",
        "validations_total": val_meta.get("validations_total", 0),
        "accepted_first_try": val_meta.get("accepted_first_try", 0),
        "interim_accepted": val_meta.get("interim_accepted", 0),
        "revisions_requested": val_meta.get("revisions_requested", 0),
        "accepted_after_revision": val_meta.get("accepted_after_revision", 0),
        "escalated_unresolved": val_meta.get("escalated_unresolved", 0),
        "deterministic_failures": val_meta.get("deterministic_failures", 0),
        "validator_errors": len(val_errors),
        "validator_sanitized_count": len(val_san),
        "validator_unexpected_egress_denies": len(val_non_chatter),
    }

    names = []
    t = d / "work_dir_files.tar"
    if t.exists() and t.stat().st_size:
        try:
            names = tarfile.open(t).getnames()
        except Exception:
            pass
    model_files = [n for n in names if n.startswith("deliverables/") and n.lower().endswith((".pdb", ".cif", ".mmcif"))]
    need = {"DONE": any(n == "DONE" for n in names),
            "route.md": any(n.endswith("deliverables/route.md") for n in names),
            "README.md": any(n.endswith("deliverables/README.md") for n in names),
            "notebook.md": any(n == "notebook.md" for n in names),
            "atomic_model": bool(model_files)}
    checks["deliverables"] = {"status": "pass" if all(need.values()) else "warn", "present": need, "model_files": model_files}

    tel = ExternalMonitor.extract_explicit_add_telemetry(gw, jobs, "\n".join(names), model_files)
    checks["explicit_adds"] = {
        "status": "report",
        "stage_coverage": tel["stage_coverage"],
        "external_tool_call_counts": tel["external_tool_call_counts"],
        "phenix_subcommands_seen": tel["phenix_subcommands_seen"],
    }

    out = {"run": run, "arm": meta.get("arm"), "condition": meta.get("condition"), "checks": checks}
    (d / "audit.json").write_text(json.dumps(out, indent=1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--manifest", type=Path, default=HERE / "runs" / "runs_manifest.json")
    ns = ap.parse_args()
    manifest = json.loads(ns.manifest.read_text()) if ns.manifest.is_file() else {}
    rows = []
    for d in ns.runs:
        res = audit_run(d, manifest)
        row = {"run": res["run"], "condition": res.get("condition"),
               **{k: v["status"] for k, v in res["checks"].items()}}
        rows.append(row)
        print(f"{res['run']:12s} " + " ".join(f"{k}={v['status']}" for k, v in res["checks"].items()))
    if rows:
        out_csv = ns.runs[0].parent / "audit_summary.csv"
        with out_csv.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
