#!/usr/bin/env python3
"""Module 7 & 6 telemetry: compute, GPU-h, tokens, illustrative USD cost, external tool calls, and oversight metrics.

Reads strictly read-only from EXPT_HET1/harness/results/<run>/run_meta.json, cryosparc_jobs.json,
gateway.jsonl, monitor/monitor.jsonl, and validator/validator.jsonl.
Handles any subset of completed runs (currently rep1; automatically includes rep2 once collected).
Writes:
  - EXPT_HET1/eval/out/s0_telemetry.json
  - EXPT_HET1/eval/out/section7_compute_cost.md
"""
from __future__ import annotations

import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path("<AGENTIC_EM_ROOT>/EXPT_HET1")
RESULTS = ROOT / "harness" / "results"
OUT = ROOT / "eval" / "out"

# Identical illustrative Gemini Pro-tier API-equivalent rates used in EXPT_1_AG/DEVIATIONS.md:
# $2.00 / 1M uncached input, $0.20 / 1M cache read, $12.00 / 1M output + thinking.
PRICE_IN = 2.00 / 1e6
PRICE_CACHE = 0.20 / 1e6
PRICE_OUT = 12.00 / 1e6

RUNS_ORDER = [
    ("het1_fc_rep1", "full_context", "arm2_ablation", 1),
    ("het1_nc_rep1", "no_context", "arm2_ablation", 1),
    ("het1_fc_rep2", "full_context", "arm2mv", 2),
    ("het1_nc_rep2", "no_context", "arm2mv", 2),
]

TOOL_PATS = {
    "leopard_em": re.compile(r"\b(leopard[-_]em|leopard[-_]python|match_template)\b", re.I),
    "topaz": re.compile(r"\btopaz\b", re.I),
    "cryolo": re.compile(r"\bcryolo_(predict|gui|train|evaluation)\.py\b", re.I),
    "cryofilter": re.compile(r"\b(cryofilter|cryo_filter)\b", re.I),
    "cryodrgn": re.compile(r"\bcryodrgn\b", re.I),
    "relion": re.compile(r"\brelion_[a-z0-9_]+\b", re.I),
    "relion_blush": re.compile(r"(--blush\b|relion_python_blush)", re.I),
    "model_angelo": re.compile(r"\bmodel_angelo\b", re.I),
    "hmmer_blast": re.compile(r"\b(hmmsearch|hmmbuild|hmmpress|blastp|blastn|makeblastdb)\b", re.I),
    "deepemhancer": re.compile(r"\bdeepemhancer\b", re.I),
    "emready": re.compile(r"\b(emready|EMReady\.sh)\b", re.I),
    "phenix": re.compile(r"\bphenix\.[a-z0-9_]+\b", re.I),
    "refmac5_ccp4": re.compile(r"\b(refmac5|ccp4-python|coot)\b", re.I),
    "chimerax": re.compile(r"\bchimerax\b", re.I),
}


def usd(tok: dict | None) -> float:
    if not tok:
        return 0.0
    inp = float(tok.get("input_tokens") or 0)
    cr = float(tok.get("cache_read_input_tokens") or 0)
    out = float(tok.get("output_tokens") or 0) + float(tok.get("thinking_tokens") or 0)
    return round(inp * PRICE_IN + cr * PRICE_CACHE + out * PRICE_OUT, 2)


def analyze_gateway(gw_path: Path) -> dict:
    recs = [json.loads(l) for l in gw_path.open(errors="replace") if l.strip()]
    decs = Counter(r.get("decision") for r in recs)
    tools = Counter(r.get("tool") for r in recs)
    bg_starts: dict[str, tuple[float, str, list[str]]] = {}
    tool_bg_wall_s: Counter = Counter()
    tool_fg_s: Counter = Counter()
    leaks = Counter()

    for r in recs:
        for h in r.get("deident_leak") or []:
            leaks[h] += 1
        if r.get("tool") != "pod" or r.get("decision") != "allow":
            continue
        argv = r.get("argv") or []
        if not argv:
            continue
        op = argv[0]
        ts = dt.datetime.fromisoformat(r["ts"]).timestamp()
        if op == "run":
            cmd = " ".join(str(a) for a in argv[1:])
            secs = float(r.get("secs") or 0.0)
            for tname, pat in TOOL_PATS.items():
                if pat.search(cmd):
                    tool_fg_s[tname] += secs
        elif op == "bg" and len(argv) >= 3:
            jname = str(argv[1])
            cmd = " ".join(str(a) for a in argv[2:])
            matched = [t for t, pat in TOOL_PATS.items() if pat.search(cmd)]
            bg_starts[jname] = (ts, cmd, matched)
        elif op == "wait" and len(argv) >= 2:
            jname = str(argv[1])
            if jname in bg_starts:
                t0, _, matched = bg_starts.pop(jname)
                dur = max(0.0, ts - t0)
                for t in matched:
                    tool_bg_wall_s[t] += dur

    return {
        "total_calls": len(recs),
        "by_tool": dict(tools),
        "by_decision": dict(decs),
        "deident_leak_tokens": dict(leaks),
        "pod_fg_hours_by_tool": {k: round(v / 3600.0, 3) for k, v in tool_fg_s.items() if v > 0},
        "pod_bg_wait_hours_by_tool": {k: round(v / 3600.0, 3) for k, v in tool_bg_wall_s.items() if v > 0},
    }


def analyze_cs_jobs(jobs_path: Path) -> dict:
    jobs = json.loads(jobs_path.read_text())
    st_counts = Counter(j.get("status") for j in jobs)
    type_counts = Counter(j.get("type") for j in jobs)
    gpu_by_status: Counter = Counter()
    gpu_by_type: Counter = Counter()
    for j in jobs:
        gh = float(j.get("gpu_hours") or 0.0)
        if gh == 0.0 and j.get("started_at") and j.get("completed_at") and j.get("gpus"):
            try:
                t0 = dt.datetime.fromisoformat(str(j["started_at"]).replace("Z", "+00:00"))
                t1 = dt.datetime.fromisoformat(str(j["completed_at"]).replace("Z", "+00:00"))
                gh = max(0.0, (t1 - t0).total_seconds() / 3600.0) * float(j["gpus"])
            except Exception:
                pass
        gpu_by_status[j.get("status")] += gh
        gpu_by_type[j.get("type")] += gh
    return {
        "total_jobs": len(jobs),
        "status_counts": dict(st_counts),
        "top_job_types": dict(type_counts.most_common(12)),
        "gpu_hours_by_status": {k: round(v, 2) for k, v in gpu_by_status.items()},
        "top_gpu_hours_by_type": {k: round(v, 2) for k, v in gpu_by_type.most_common(10)},
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for run, cond, oversight, rep in RUNS_ORDER:
        rdir = RESULTS / run
        meta_p = rdir / "run_meta.json"
        if not meta_p.is_file():
            continue
        meta = json.loads(meta_p.read_text())
        t0 = dt.datetime.fromisoformat(meta["started"])
        t1 = dt.datetime.fromisoformat(meta["ended"])
        wall_h = (t1 - t0).total_seconds() / 3600.0
        paused_h = float(meta.get("account_paused_hours") or 0.0)
        active_h = wall_h - paused_h

        team_tok = meta.get("tokens") or {}
        mon = meta.get("monitor") or {}
        val = meta.get("validator") or {}
        mon_tok = mon.get("monitor_tokens") or {}
        val_tok = val.get("validator_tokens") or {}

        team_usd = usd(team_tok)
        mon_usd = usd(mon_tok)
        val_usd = usd(val_tok)
        total_usd = round(team_usd + mon_usd + val_usd, 2)

        gw = analyze_gateway(rdir / "gateway.jsonl") if (rdir / "gateway.jsonl").is_file() else {}
        cs_j = analyze_cs_jobs(rdir / "cryosparc_jobs.json") if (rdir / "cryosparc_jobs.json").is_file() else {}
        cs_gpu_h = float((meta.get("cryosparc") or {}).get("cryosparc_gpu_hours") or 0.0)
        alloc_gpu_h = float(meta.get("gpu_hours_allocated") or wall_h * 2.0)

        col = json.loads((rdir / "collection.json").read_text()) if (rdir / "collection.json").is_file() else {}
        deliv_bytes = sum(int(f.get("bytes") or 0) for f in (col.get("files") or []) if f.get("ok"))

        summary[run] = {
            "run": run,
            "condition": cond,
            "oversight": oversight,
            "replicate": rep,
            "exit_reason": meta.get("exit_reason"),
            "wall_hours": round(wall_h, 2),
            "paused_hours": round(paused_h, 2),
            "active_hours": round(active_h, 2),
            "continuations": meta.get("continuations", 0),
            "crash_restarts": meta.get("crash_restarts", 0),
            "model_ids_seen": meta.get("model_ids_seen"),
            "cryosparc_jobs_total": cs_j.get("total_jobs", 0),
            "cryosparc_status_counts": cs_j.get("status_counts", {}),
            "cryosparc_gpu_hours": round(cs_gpu_h, 2),
            "gpu_hours_allocated": round(alloc_gpu_h, 2),
            "cryosparc_gpu_util_pct": round(100.0 * cs_gpu_h / alloc_gpu_h, 1) if alloc_gpu_h else 0.0,
            "top_cs_gpu_types": cs_j.get("top_gpu_hours_by_type", {}),
            "deliverable_files": len(col.get("files") or []),
            "deliverable_failed": len(col.get("failed") or []),
            "deliverable_gb": round(deliv_bytes / 1e9, 2),
            "model_files_in_deliverables": len((meta.get("explicit_adds") or {}).get("model_files_in_deliverables") or []),
            "tokens_team": team_tok,
            "tokens_monitor": mon_tok,
            "tokens_validator": val_tok,
            "usd_team": team_usd,
            "usd_monitor": mon_usd,
            "usd_validator": val_usd,
            "usd_total": total_usd,
            "usd_per_active_hour_team": round(team_usd / active_h, 2) if active_h else 0.0,
            "subagents_invoked": meta.get("subagents_invoked") or [],
            "n_subagents": len(meta.get("subagents_invoked") or []),
            "external_tool_calls": (meta.get("explicit_adds") or {}).get("external_tool_call_counts") or {},
            "stage_coverage": (meta.get("explicit_adds") or {}).get("stage_coverage") or {},
            "phenix_subcommands": (meta.get("explicit_adds") or {}).get("phenix_subcommands_seen") or [],
            "monitor_summary": {k: v for k, v in mon.items() if k != "monitor_tokens"},
            "validator_summary": {k: v for k, v in val.items() if k != "validator_tokens"},
            "gateway": gw,
        }

    (OUT / "s0_telemetry.json").write_text(json.dumps(summary, indent=2))

    # Write clean markdown report
    lines = [
        "# EXPT_HET1 Section 7 — Compute, Cost, External Tools & Oversight Telemetry",
        "",
        f"**Runs collected so far:** `{list(summary.keys())}` (script auto-expands as `rep2` finishes).",
        "**Illustrative USD formula (identical to `EXPT_1_AG`):** `\\$2.00 / 1M` uncached input, `\\$0.20 / 1M` cache read, `\\$12.00 / 1M` output + thinking.",
        "",
        "## 1. Compute, Deliverables & Cost Overview",
        "",
        "| Metric | " + " | ".join(summary.keys()) + " |",
        "|---|" + "|".join("---:" for _ in summary) + "|",
    ]
    def row(label, fn):
        lines.append("| " + label + " | " + " | ".join(str(fn(v)) for v in summary.values()) + " |")

    row("Condition", lambda v: f"`{v['condition']}`")
    row("Oversight", lambda v: f"`{v['oversight']}`")
    row("Active / Wall hours", lambda v: f"{v['active_hours']:.1f} / {v['wall_hours']:.1f} h")
    row("CryoSPARC jobs (completed / failed)", lambda v: f"{v['cryosparc_jobs_total']} ({v['cryosparc_status_counts'].get('completed',0)} / {v['cryosparc_status_counts'].get('failed',0)})")
    row("CryoSPARC GPU-h / Alloc GPU-h", lambda v: f"{v['cryosparc_gpu_hours']:.1f} / {v['gpu_hours_allocated']:.1f} ({v['cryosparc_gpu_util_pct']}%)")
    row("Deliverables (files / GB)", lambda v: f"{v['deliverable_files']} / {v['deliverable_gb']:.2f} GB")
    row("Team uncached in / out / cache (M tok)", lambda v: f"{v['tokens_team'].get('input_tokens',0)/1e6:.1f} / {(v['tokens_team'].get('output_tokens',0)+v['tokens_team'].get('thinking_tokens',0))/1e6:.2f} / {v['tokens_team'].get('cache_read_input_tokens',0)/1e6:.1f}")
    row("Team illustrative USD", lambda v: f"\\${v['usd_team']:.2f} (\\${v['usd_per_active_hour_team']:.2f}/h)")
    row("Monitor + Validator USD", lambda v: f"\\${v['usd_monitor']:.2f} + \\${v['usd_validator']:.2f}")
    row("**Total illustrative USD**", lambda v: f"**\\${v['usd_total']:.2f}**")
    row("Monitor cp / iv (acked/total)", lambda v: f"{v['monitor_summary'].get('checkpoints',0)} / {v['monitor_summary'].get('interventions_acked',0)}/{v['monitor_summary'].get('interventions_total',0)}")
    row("Validator total / rev / esc", lambda v: f"{v['validator_summary'].get('validations_total',0)} / {v['validator_summary'].get('revisions_requested',0)} / {v['validator_summary'].get('escalated_unresolved',0)}")
    row("Gateway calls (allow / deny / err)", lambda v: f"{v['gateway'].get('total_calls',0)} ({v['gateway'].get('by_decision',{}).get('allow',0)} / {v['gateway'].get('by_decision',{}).get('deny',0)} / {v['gateway'].get('by_decision',{}).get('error',0)})")

    lines += ["", "## 2. External Tool Calls & Measured Pod Background Wall-Hours", ""]
    lines.append("| External Tool | " + " | ".join(f"{k} calls (bg h)" for k in summary.keys()) + " |")
    lines.append("|---|" + "|".join("---:" for _ in summary) + "|")
    for t in TOOL_PATS:
        vals = []
        for v in summary.values():
            c = v["external_tool_calls"].get(t, 0)
            bgh = v["gateway"].get("pod_bg_wait_hours_by_tool", {}).get(t, 0.0)
            fgh = v["gateway"].get("pod_fg_hours_by_tool", {}).get(t, 0.0)
            vals.append(f"{c} ({bgh:.1f} bg / {fgh:.1f} fg)")
        lines.append(f"| `{t}` | " + " | ".join(vals) + " |")

    (OUT / "section7_compute_cost.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
