#!/usr/bin/env python3
"""Render EXPT_MON_wExplicitAdds run directories (`e2x_rep1..3` + `test_e2x`).

EXPT_2 condition (no guidance library, de-identified `X2_C14`, neutral 15+1 task specialists, 6 chain FASTAs)
+ Explicit mandatory atomic model building/Phenix refinement/model-guided map improvement
+ Explicit mandatory multi-tool exploration (Topaz/crYOLO, cryoDRGN, RELION, Phenix/post-processing)
+ External Supervisory Monitor hooks (`PreInvocation` + `Stop`) via `.agents/hooks.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
T2 = HERE / "templates" / "expt2"
SEQ = HERE / "sequences"

sys.path.insert(0, str(HERE / "gateway"))
from emgw import deident  # noqa: E402
from emgw import registry as R  # noqa: E402

SITE_KEY = re.compile(r"\{\{([a-z_]+(?:\.[a-z_]+)+)\}\}")
PLACEHOLDER = re.compile(r"\{(PROJECT|WORKSPACE|WORK_DIR|DATA_PATH|AGENT_NAME|ROLE|PRIMARY_DOC|CONTEXT|N_SLOTS)\}")
AGY_RULE_MAX_BYTES = 24000

FORBIDDEN_EXPT2_NAMES = re.compile(
    r"(guidance|librar|manuscript|tutorial|walkthrough|by_topic|by_tool|units\.ya?ml|"
    r"cao2021|cao_2021|nature|\.pdf$|sources)", re.I,
)
REQUIRED_FASTA = {
    "cortistatin14.fasta": "cortistatin-14 (peptide agonist)",
    "mrgprx2.fasta": "MRGPRX2 receptor, mature construct as expressed",
    "mini_gaq_chimera.fasta": "mini-Gaq/Gs chimeric alpha subunit",
    "gbeta1.fasta": "G beta 1",
    "ggamma2.fasta": "G gamma 2",
    "scfv16.fasta": "scFv16",
}
AA = set("ACDEFGHIKLMNPQRSTVWYXBZUO")

SUBAGENT_FRONTMATTER_EXTRA = (
    "subagent: true\n"
    "mainAgent: false\n"
    "tools:\n"
    "  - read_file\n"
    "  - write_file\n"
    "  - edit_file\n"
    "  - run_command\n"
    "  - manage_task\n"
    "  - send_message\n"
)

HOOKS_JSON = {
    "agentic-em-monx": {
        "SessionStart": [
            {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 30}
        ],
        "PreToolUse": [
            {
                "matcher": "*",
                "hooks": [
                    {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 30}
                ],
            }
        ],
        "PreInvocation": [
            {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 300}
        ],
        "Stop": [
            {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 300}
        ],
    }
}


def sha(x) -> str:
    return hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()


def fail(msg: str):
    sys.exit(f"render_runs: {msg}")


def fill(text: str, vals: dict) -> str:
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def site_fill(text: str, site_view: dict) -> str:
    def look(m):
        node = site_view
        for part in m.group(1).split("."):
            if not isinstance(node, dict) or part not in node:
                fail(f"TOOLS.md refers to unknown site key {{{{{m.group(1)}}}}}")
            node = node[part]
        return str(node)
    return SITE_KEY.sub(look, text)


def add_agy_frontmatter(body: str) -> str:
    if not body.startswith("---\n"):
        fail("agent template missing YAML frontmatter")
    end = body.find("\n---\n", 4)
    if end == -1:
        fail("agent template has unclosed YAML frontmatter")
    return body[:end + 1] + SUBAGENT_FRONTMATTER_EXTRA + body[end + 1:]


def roster_expt2(cfg):
    n = int((cfg.get("roster") or {}).get("arm2_slots", 15))
    agents = [{"name": f"task-specialist-{i:02d}", "template": "task_specialist.md"} for i in range(1, n + 1)]
    agents.append({"name": "new-task-specialist", "template": "new_task_specialist.md"})
    blurb = ("You have {n} task specialists. None has an assigned area yet — you decide how to "
             "divide the work, and a specialist's area is whatever you give it in the brief you "
             "write when you first delegate to it.")
    gline = "for an area you'd rather keep separate from the ones you've set up; name it in your brief"
    lines = ["# Roster: task specialists", "", blurb.format(n=n), ""]
    lines += [f"- `{a['name']}`" for a in agents[:-1]]
    lines.append(f"- `new-task-specialist` — {gline}")
    return agents, "\n".join(lines) + "\n"


def check_fasta(dry: bool):
    missing, bad = [], []
    for name, what in REQUIRED_FASTA.items():
        p = SEQ / name
        if not p.is_file() or not p.stat().st_size:
            missing.append(f"{name} ({what})")
            continue
        lines = [l.strip() for l in p.read_text().splitlines() if l.strip()]
        heads = [l for l in lines if l.startswith(">")]
        seq = "".join(l for l in lines if not l.startswith(">")).upper()
        if len(heads) != 1:
            bad.append(f"{name}: expected 1 FASTA header, found {len(heads)}")
        elif not seq or (set(seq) - AA):
            bad.append(f"{name}: invalid amino-acid sequence")
    if missing or bad:
        if dry:
            print(f"WARNING: FASTA check issues: missing={missing} bad={bad}", file=sys.stderr)
            return
        fail(f"sequences/ check failed: missing={missing} bad={bad}")


def check_clean(run_dir: Path):
    for f in sorted(run_dir.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(run_dir)
        if FORBIDDEN_EXPT2_NAMES.search(f.name):
            fail(f"EXPT_2 guard: forbidden file {rel} entered run dir")
        if f.suffix.lower() in (".md", ".txt", ".json", ".fasta", ".yaml"):
            text = f.read_text(errors="replace")
            hits = deident.scan(text)
            if hits:
                fail(f"EXPT_2 guard: banned tokens {hits} in {rel}")
            if PLACEHOLDER.search(text):
                fail(f"EXPT_2 guard: unfilled placeholders {sorted(set(PLACEHOLDER.findall(text)))} in {rel}")


def check_deliverables_match(charter_txt: str, kickoff_txt: str):
    """Verify KICKOFF.txt reproduces charter.md's hand-in & completion paragraphs verbatim."""
    for heading in ("**What to hand in.**", "**When you're finished.**"):
        c_idx = charter_txt.find(heading)
        k_idx = kickoff_txt.find(heading)
        if c_idx == -1 or k_idx == -1:
            fail(f"missing {heading} in charter.md or KICKOFF.txt")
        c_para = charter_txt[c_idx:].split("\n\n", 1)[0].strip()
        k_para = kickoff_txt[k_idx:].split("\n\n", 1)[0].strip()
        if c_para != k_para:
            fail(f"{heading} mismatch between charter.md and KICKOFF.txt")


def render_one(run_obj: R.Run, rep: int, cfg: dict, tpl2: dict, out: Path, dry: bool) -> dict:
    site = cfg["site"]
    af2 = site["agent_facing_expt2"]
    vals = {
        "PROJECT": af2["project_name"],
        "WORKSPACE": run_obj.workspace_title,
        "WORK_DIR": run_obj.work_dir,
        "DATA_PATH": af2["raw_movies_dir"].split()[0].rstrip("/"),
    }
    run_dir = out / run_obj.name
    shutil.rmtree(run_dir, ignore_errors=True)
    (run_dir / ".agents" / "agents").mkdir(parents=True)

    charter = fill(tpl2["charter.md"], vals).strip()
    tools = fill(tpl2["TOOLS.md"], vals).strip()
    kickoff = fill(tpl2["KICKOFF.txt"], vals)
    check_deliverables_match(charter, kickoff)

    agents, roster_md = roster_expt2(cfg)
    note = fill(tpl2["notes/arm2_orchestrator_task.md"].replace("{N_SLOTS}", str(max(len(agents) - 1, 0))), vals).strip()

    gemini_md = "\n\n".join([charter, tools]) + "\n"
    if len(gemini_md.encode("utf-8")) >= AGY_RULE_MAX_BYTES:
        fail(f"{run_obj.name}: GEMINI.md is {len(gemini_md.encode('utf-8'))} bytes (>= {AGY_RULE_MAX_BYTES} Antigravity cap)")
    (run_dir / "GEMINI.md").write_text(gemini_md)

    org_md = "\n\n".join([note, roster_md.strip()]) + "\n"
    (run_dir / "ORG.md").write_text(org_md)

    bodies = {}
    for a in agents:
        body = add_agy_frontmatter(tpl2[f"agents/{a['template']}"])
        for k, v in (("AGENT_NAME", a["name"]), ("ROLE", ""), ("CONTEXT", "")):
            body = body.replace("{" + k + "}", v)
        body = body.rstrip() + "\n"
        bodies[a["name"]] = body
        (run_dir / ".agents" / "agents" / f"{a['name']}.md").write_text(body)

    (run_dir / ".agents" / "hooks.json").write_text(json.dumps(HOOKS_JSON, indent=2) + "\n")
    (run_dir / "KICKOFF.txt").write_text(kickoff)
    (run_dir / "CONTINUE.txt").write_text(fill(tpl2["CONTINUE.txt"], vals))

    (run_dir / "sequences").mkdir()
    for fname in sorted(REQUIRED_FASTA):
        src_f = SEQ / fname
        if src_f.is_file():
            shutil.copyfile(src_f, run_dir / "sequences" / fname)

    check_clean(run_dir)
    hashes = {str(f.relative_to(run_dir)): sha(f.read_bytes()) for f in sorted(run_dir.rglob("*")) if f.is_file()}
    meta = {
        "run": run_obj.name, "arm": run_obj.arm, "condition": run_obj.condition,
        "deidentify": True, "library": False, "explicit_adds": True,
        "replicate": rep, "values": vals, "dry_run": dry, "subagents_inherit_gemini_md": True,
        "agents": [a["name"] for a in agents],
        "gemini_md_words": len(gemini_md.split()), "gemini_md_bytes": len(gemini_md.encode("utf-8")),
        "lead_context_words": len(org_md.split()),
        "agent_definition_words": {n: len(b.split()) for n, b in bodies.items()},
        "files": hashes,
    }
    (run_dir / "run.json").write_text(json.dumps(meta, indent=2))
    check_clean(run_dir)
    meta["run_dir_sha256"] = sha("".join(f"{k}:{v}\n" for k, v in hashes.items()))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config" / "experiment.yaml"))
    ap.add_argument("--site", default=str(HERE / "config" / "site.yaml"))
    ap.add_argument("--out", default=str(HERE / "runs"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cfg = yaml.safe_load(Path(a.config).read_text())
    cfg["site"] = site = yaml.safe_load(Path(a.site).read_text())
    reps = int(cfg["experiment"]["replicates"])

    check_fasta(a.dry_run)
    for p in sorted(T2.rglob("*")):
        if p.is_file() and FORBIDDEN_EXPT2_NAMES.search(p.name):
            fail(f"template dir contains forbidden file: {p}")
    tpl2 = {str(p.relative_to(T2)): p.read_text() for p in T2.rglob("*") if p.is_file()}
    tpl2["TOOLS.md"] = site_fill(tpl2["TOOLS.md"], {**site, "agent_facing": site["agent_facing_expt2"]})

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rendered = [render_one(R.run(f"e2x_rep{rep}"), rep, cfg, tpl2, out, a.dry_run) for rep in range(1, reps + 1)]
    rendered.append(render_one(R.run("test_e2x"), 0, cfg, tpl2, out, a.dry_run))

    manifest = {
        "dry_run": a.dry_run,
        "experiment": "EXPT_MON_wExplicitAdds",
        "runs": {
            r["run"]: {k: r[k] for k in ("arm", "condition", "deidentify", "library", "explicit_adds",
                                         "replicate", "values", "agents", "gemini_md_words",
                                         "gemini_md_bytes", "lead_context_words", "run_dir_sha256")}
            for r in rendered
        },
    }
    (out / "runs_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    for r in rendered:
        print(f"{r['run']:12s} cond={r['condition']:19s} deident=True agents={len(r['agents']):2d} "
              f"GEMINI.md={r['gemini_md_bytes']:5d}B ORG.md={r['lead_context_words']:4d}w  OK")
    print(f"{len(rendered)} runs -> {out}/" + (" (DRY RUN)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
