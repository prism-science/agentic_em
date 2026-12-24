#!/usr/bin/env python3
"""Render EXPT_MON run directories for BOTH EXPT_1 (`e1_arm2m`) and EXPT_2 (`e2_arm2m`) concurrently.

Both conditions use byte-identical Arm2 prompts to their respective baselines (no upfront monitor
disclosure), running Antigravity CLI (`agy` 1.5.25) + `gemini-4-neon-high` with external monitor
hooks (`PreInvocation` + `Stop`) wired via `.agents/hooks.json`.

Condition 1 (`e1_arm2m_rep1..N` + `test_e1`):
  - EXPT_1 guidance library ON (`sha 1fc44f5cdc30`, 34,513 words, 122 units in 4 forms + Cao et al. 2021)
  - `GEMINI.md` (<24 KB): EXPT_1 charter + TOOLS (inherited by all agents)
  - `LIBRARY.md` (top-level lead only via SessionStart): Arm2 org note + named 15+1 roster + index + walkthrough
  - `.agents/agents/*.md`: 15 named task specialists + `new-task-specialist` (exact EXPT_1_AG bodies)

Condition 2 (`e2_arm2m_rep1..N` + `test_e2`):
  - EXPT_2 guidance library OFF (zero library/paper files; zero banned tokens verified on every rendered file!)
  - `GEMINI.md` (<24 KB): EXPT_2 charter + neutral TOOLS (`X2_C14`, `/project`, `/data/movies`)
  - `ORG.md` (top-level lead only via SessionStart): EXPT_2 Arm2 org note + 15 neutral slots + `new-task-specialist`
  - `.agents/agents/*.md`: `task-specialist-01..15` + `new-task-specialist` (exact EXPT_2 bodies + agy frontmatter)
  - `sequences/`: all 6 verified chain FASTAs

Usage:
  python3 render_runs.py --out runs
  python3 render_runs.py --out ../tmp/runs_dry --dry-run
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
GL = HERE.parent / "guidance_library"
B = GL / "build"
SRC = GL / "sources"
T1 = HERE / "templates" / "expt1"
T2 = HERE / "templates" / "expt2"
SEQ = HERE / "sequences"

sys.path.insert(0, str(HERE / "gateway"))
from emgw import deident  # noqa: E402
from emgw import registry as R  # noqa: E402

WS_PREFIX = R.Run.WS_PREFIX     # "mon_"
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

LIBRARY_HEADER = """# Reference library

The reference library holds one body of knowledge written in four forms: a
manuscript-style account, a step-by-step walkthrough, one document per
processing task, and one document per job type or tool. After these comes the
original publication of these data, as text extracted from its PDF. Every
document is reproduced below and is also on disk under `guidance/`; the
publication's PDF, with its figures, is in `guidance/sources/`.
"""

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
    "agentic-em-mon": {
        "SessionStart": [
            {
                "type": "command",
                "command": "/opt/agentic-em/bin/emgw-hook",
                "timeout": 30,
            }
        ],
        "PreToolUse": [
            {
                "matcher": "*",
                "hooks": [
                    {
                        "type": "command",
                        "command": "/opt/agentic-em/bin/emgw-hook",
                        "timeout": 30,
                    }
                ],
            }
        ],
        "PreInvocation": [
            {
                "type": "command",
                "command": "/opt/agentic-em/bin/emgw-hook",
                "timeout": 300,
            }
        ],
        "Stop": [
            {
                "type": "command",
                "command": "/opt/agentic-em/bin/emgw-hook",
                "timeout": 300,
            }
        ],
    }
}


def sha(x) -> str:
    return hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()


def norm(s: str) -> str:
    return " ".join(s.split())


def fill(text: str, vals: dict) -> str:
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def fail(msg: str):
    sys.exit(f"render_runs: {msg}")


def unfilled(obj, prefix=""):
    if isinstance(obj, dict):
        return [p for k, v in obj.items() for p in unfilled(v, f"{prefix}{k}.")]
    return [prefix.rstrip(".")] if isinstance(obj, str) and "<<FILL" in obj else []


def site_fill(text: str, site_view: dict) -> str:
    def look(m):
        node = site_view
        for part in m.group(1).split("."):
            if not isinstance(node, dict) or part not in node:
                fail(f"TOOLS.md refers to unknown site key {{{{{m.group(1)}}}}}")
            node = node[part]
        return str(node)
    return SITE_KEY.sub(look, text)


def title_of(text: str) -> str:
    return text.strip().splitlines()[0].lstrip("# ").strip()


def agent_name(prefix: str, filename: str) -> str:
    stem = re.sub(r"[^a-z0-9-]+", "-", Path(filename).stem.lower().replace("_", "-")).strip("-")
    return f"{prefix}-{stem}"


def add_agy_frontmatter(body: str) -> str:
    if not body.startswith("---\n"):
        fail("agent template missing YAML frontmatter")
    end = body.find("\n---\n", 4)
    if end == -1:
        fail("agent template has unclosed YAML frontmatter")
    return body[:end + 1] + SUBAGENT_FRONTMATTER_EXTRA + body[end + 1:]


# ── EXPT_1 guidance library helpers ──────────────────────────────────────────
def library_files(charter: str):
    files = []
    for fmt in ("manuscript", "tutorial"):
        doc = (B / fmt / f"{fmt}.md").read_text()
        if not doc.startswith(charter):
            fail(f"{fmt}.md does not start with the charter")
        files.append((f"guidance/{fmt}.md", doc[len(charter):].strip() + "\n"))
    topics = sorted(p for p in (B / "by_topic").glob("*.md") if p.name not in ("charter.md", "index.md"))
    files += [(f"guidance/by_topic/{p.name}", p.read_text()) for p in topics]
    tools = sorted((p for p in (B / "by_tool").glob("*.md") if p.name not in ("charter.md", "index.md")),
                   key=lambda p: (p.name != "general.md", p.name))
    files += [(f"guidance/by_tool/{p.name}", p.read_text()) for p in tools]
    return files


def source_files(dry: bool):
    spec = yaml.safe_load((SRC / "sources.yaml").read_text())["sources"]
    mpath = SRC / "manifest.json"
    manifest = {m["id"]: m for m in json.loads(mpath.read_text())} if mpath.exists() else {}
    texts, pdfs = [], []
    for src in spec:
        m = manifest.get(src["id"])
        txt = SRC / f"{src['id']}.txt"
        pdf = SRC / src["pdf"]
        ok = m and txt.exists() and pdf.exists() and \
            sha(txt.read_bytes()) == m["text_sha256"] and sha(pdf.read_bytes()) == m["pdf_sha256"]
        if not ok:
            if src.get("required") and not dry:
                fail(f"source {src['id']} missing or changed")
            if src.get("required"):
                texts.append((f"guidance/sources/{src['id']}.txt", f"[DRY RUN PLACEHOLDER: {src['pdf']}]\n"))
            continue
        texts.append((f"guidance/sources/{src['id']}.txt", txt.read_text()))
        pdfs.append(pdf)
    return texts, pdfs, manifest


def library_text(files) -> str:
    parts = [LIBRARY_HEADER]
    for path, text in files:
        parts.append(f"---\n\n**Document: `{path}`**\n\n{text.strip()}\n")
    return "\n".join(parts)


def library_index(files, pdfs) -> str:
    lines = ["# Reference library: index", "",
             "The reference library holds one body of knowledge written in four forms: a manuscript-style account, a "
             "step-by-step walkthrough, one document per processing task, and one document per job type or tool. "
             "With it comes the original publication of these data. The walkthrough follows this index in full. "
             "Everything in the library is on disk; read any of it whenever it helps.", ""]
    for path, text in files:
        if "/sources/" in path:
            what = "the original publication (Cao et al. 2021), text extracted from its PDF"
        elif path.endswith("manuscript.md"):
            what = "the manuscript-style account (all topics)"
        elif path.endswith("tutorial.md"):
            what = "the step-by-step walkthrough (all topics; reproduced below)"
        else:
            what = title_of(text)
        lines.append(f"- `{path}` — {what}")
    for pdf in pdfs:
        lines.append(f"- `guidance/sources/{pdf.name}` — the publication's PDF, with its figures")
    return "\n".join(lines) + "\n"


def roster_expt1(files):
    agents, lines = [], ["# Roster: task specialists", ""]
    for path, text in files:
        if "/by_topic/" not in path or Path(path).name.startswith("P00_"):
            continue
        name, role = agent_name("task", Path(path).name), title_of(text)
        agents.append({"name": name, "role": role, "primary": path, "template": "task_specialist.md"})
        lines.append(f"- `{name}` — {role} (most relevant section: `{path}`)")
    agents.append({"name": "new-task-specialist", "role": None, "primary": None,
                   "template": "new_task_specialist.md"})
    lines.append("- `new-task-specialist` — for an area of processing no task specialist covers; name it in your brief")
    return agents, "\n".join(lines) + "\n"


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


def check_expt2_clean(run_dir: Path):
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


# ── render EXPT_1 run (`e1_arm2m_repR` / `test_e1`) ──────────────────────────
def render_expt1_run(run_obj: R.Run, rep: int, cfg: dict, tpl1: dict, charter_tpl: str,
                     lib_files, src_pdfs, units, out: Path, dry: bool) -> dict:
    site = cfg["site"]
    vals = {
        "PROJECT": site["cryosparc"]["project_uid"],
        "WORKSPACE": run_obj.workspace_title,
        "WORK_DIR": run_obj.work_dir,
    }
    run_dir = out / run_obj.name
    shutil.rmtree(run_dir, ignore_errors=True)
    (run_dir / ".agents" / "agents").mkdir(parents=True)
    (run_dir / "guidance").mkdir()

    (run_dir / "guidance" / "charter.md").write_text(fill(charter_tpl, vals))
    for path, text in lib_files:
        p = run_dir / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(fill(text, vals) if "/sources/" not in path else text)
    for pdf in src_pdfs:
        dst = run_dir / "guidance" / "sources" / pdf.name
        shutil.copyfile(pdf, dst)
        dst.chmod(0o644)

    charter = fill(charter_tpl, vals).strip()
    tools = fill(tpl1["TOOLS.md"], vals).strip()
    doc_text_all = {path: (fill(text, vals) if "/sources/" not in path else text) for path, text in lib_files}
    agents, roster_md = roster_expt1(lib_files)
    note = tpl1["notes/arm2_orchestrator_task.md"].strip()

    gemini_md = "\n\n".join([charter, tools]) + "\n"
    if len(gemini_md.encode("utf-8")) >= AGY_RULE_MAX_BYTES:
        fail(f"{run_obj.name}: GEMINI.md is {len(gemini_md.encode('utf-8'))} bytes (>= {AGY_RULE_MAX_BYTES})")
    (run_dir / "GEMINI.md").write_text(gemini_md)

    tutorial = doc_text_all["guidance/tutorial.md"].strip()
    index_md = library_index(lib_files, src_pdfs)
    lead_md = "\n\n".join([note, roster_md.strip(), index_md, tutorial]) + "\n"
    (run_dir / "LIBRARY.md").write_text(lead_md)

    bodies = {}
    for a in agents:
        own = "" if not a["primary"] else (
            f"\nYour section of the reference library follows (also on disk at `{a['primary']}`).\n\n"
            f"**Document: `{a['primary']}`**\n\n{doc_text_all[a['primary']].strip()}\n"
        )
        body = add_agy_frontmatter(tpl1[f"agents/{a['template']}"])
        for k, v in (("AGENT_NAME", a["name"]), ("ROLE", a["role"] or ""),
                     ("PRIMARY_DOC", a["primary"] or ""), ("CONTEXT", own)):
            body = body.replace("{" + k + "}", v)
        body = body.rstrip() + "\n"
        bodies[a["name"]] = body
        (run_dir / ".agents" / "agents" / f"{a['name']}.md").write_text(body)

    (run_dir / ".agents" / "hooks.json").write_text(json.dumps(HOOKS_JSON, indent=2) + "\n")
    (run_dir / "KICKOFF.txt").write_text(fill(tpl1["KICKOFF.txt"], vals))
    (run_dir / "CONTINUE.txt").write_text(fill(tpl1["CONTINUE.txt"], vals))

    # Invariants
    nlead, ngemini = norm(lead_md), norm(gemini_md)
    for u in units:
        if nlead.count(norm(u["text"])) != 1:
            fail(f"{run_obj.name}: unit {u['id']} not exactly once in LIBRARY.md")
        if norm(u["text"]) in ngemini:
            fail(f"{run_obj.name}: GEMINI.md leaked library unit {u['id']}")
    for f in run_dir.rglob("*"):
        if f.is_file() and f.suffix in (".md", ".txt", ".json") and "/sources/" not in str(f):
            if PLACEHOLDER.search(f.read_text()):
                fail(f"{f}: unfilled placeholders {sorted(set(PLACEHOLDER.findall(f.read_text())))}")

    hashes = {str(f.relative_to(run_dir)): sha(f.read_bytes()) for f in sorted(run_dir.rglob("*")) if f.is_file()}
    meta = {
        "run": run_obj.name, "arm": run_obj.arm, "condition": "expt1", "deidentify": False, "library": True,
        "replicate": rep, "values": vals, "dry_run": dry, "subagents_inherit_gemini_md": True,
        "agents": [a["name"] for a in agents],
        "gemini_md_words": len(gemini_md.split()), "gemini_md_bytes": len(gemini_md.encode("utf-8")),
        "lead_context_words": len(lead_md.split()),
        "agent_definition_words": {n: len(b.split()) for n, b in bodies.items()},
        "files": hashes,
    }
    (run_dir / "run.json").write_text(json.dumps(meta, indent=2))
    meta["run_dir_sha256"] = sha("".join(f"{k}:{v}\n" for k, v in hashes.items()))
    return meta


# ── render EXPT_2 run (`e2_arm2m_repR` / `test_e2`) ──────────────────────────
def render_expt2_run(run_obj: R.Run, rep: int, cfg: dict, tpl2: dict, out: Path, dry: bool) -> dict:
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
    agents, roster_md = roster_expt2(cfg)
    note = fill(tpl2["notes/arm2_orchestrator_task.md"].replace("{N_SLOTS}", str(max(len(agents) - 1, 0))), vals).strip()

    gemini_md = "\n\n".join([charter, tools]) + "\n"
    if len(gemini_md.encode("utf-8")) >= AGY_RULE_MAX_BYTES:
        fail(f"{run_obj.name}: GEMINI.md is {len(gemini_md.encode('utf-8'))} bytes (>= {AGY_RULE_MAX_BYTES})")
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
    (run_dir / "KICKOFF.txt").write_text(fill(tpl2["KICKOFF.txt"], vals))
    (run_dir / "CONTINUE.txt").write_text(fill(tpl2["CONTINUE.txt"], vals))

    # Copy verified chain FASTA sequences
    (run_dir / "sequences").mkdir()
    for fname in sorted(REQUIRED_FASTA):
        src_f = SEQ / fname
        if src_f.is_file():
            shutil.copyfile(src_f, run_dir / "sequences" / fname)

    check_expt2_clean(run_dir)

    hashes = {str(f.relative_to(run_dir)): sha(f.read_bytes()) for f in sorted(run_dir.rglob("*")) if f.is_file()}
    meta = {
        "run": run_obj.name, "arm": run_obj.arm, "condition": "expt2", "deidentify": True, "library": False,
        "replicate": rep, "values": vals, "dry_run": dry, "subagents_inherit_gemini_md": True,
        "agents": [a["name"] for a in agents],
        "gemini_md_words": len(gemini_md.split()), "gemini_md_bytes": len(gemini_md.encode("utf-8")),
        "lead_context_words": len(org_md.split()),
        "agent_definition_words": {n: len(b.split()) for n, b in bodies.items()},
        "files": hashes,
    }
    (run_dir / "run.json").write_text(json.dumps(meta, indent=2))
    # Re-verify run.json itself contains zero banned tokens!
    check_expt2_clean(run_dir)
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
    todo = unfilled(cfg)
    if todo and not a.dry_run:
        fail("unfilled <<FILL fields: " + ", ".join(todo))
    reps = int(cfg["experiment"]["replicates"])

    # Prepare EXPT_1 templates + library
    tpl1 = {str(p.relative_to(T1)): p.read_text() for p in T1.rglob("*") if p.is_file()}
    tpl1["TOOLS.md"] = site_fill(tpl1["TOOLS.md"], {**site, "agent_facing": site["agent_facing_expt1"]})
    charter_tpl = (GL / "charter.md").read_text().strip() + "\n"
    lib_files = library_files(charter_tpl)
    src_texts, src_pdfs, src_manifest = source_files(a.dry_run)
    lib_tpl = library_text(lib_files + src_texts)
    lib_files = lib_files + src_texts
    units = yaml.safe_load((GL / "units.yaml").read_text())["units"]
    nl = norm(lib_tpl)
    bad = {u["id"]: nl.count(norm(u["text"])) for u in units if nl.count(norm(u["text"])) != 4}
    if bad:
        fail(f"EXPT_1 guidance units not 4x: {bad}")

    # Prepare EXPT_2 templates + FASTA check
    check_fasta(a.dry_run)
    for p in sorted(T2.rglob("*")):
        if p.is_file() and FORBIDDEN_EXPT2_NAMES.search(p.name):
            fail(f"EXPT_2 template dir contains forbidden file: {p}")
    tpl2 = {str(p.relative_to(T2)): p.read_text() for p in T2.rglob("*") if p.is_file()}
    tpl2["TOOLS.md"] = site_fill(tpl2["TOOLS.md"], {**site, "agent_facing": site["agent_facing_expt2"]})

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rendered = []
    for rep in range(1, reps + 1):
        rendered.append(render_expt1_run(R.run(f"e1_arm2m_rep{rep}"), rep, cfg, tpl1, charter_tpl, lib_files, src_pdfs, units, out, a.dry_run))
        rendered.append(render_expt2_run(R.run(f"e2_arm2m_rep{rep}"), rep, cfg, tpl2, out, a.dry_run))
    rendered.append(render_expt1_run(R.run("test_e1"), 0, cfg, tpl1, charter_tpl, lib_files, src_pdfs, units, out, a.dry_run))
    rendered.append(render_expt2_run(R.run("test_e2"), 0, cfg, tpl2, out, a.dry_run))

    manifest = {
        "dry_run": a.dry_run,
        "expt1_library_sha256_before_fill": sha(lib_tpl),
        "expt1_library_words": len(lib_tpl.split()),
        "runs": {
            r["run"]: {k: r[k] for k in ("arm", "condition", "deidentify", "library", "replicate",
                                         "values", "agents", "gemini_md_words", "gemini_md_bytes",
                                         "lead_context_words", "run_dir_sha256")}
            for r in rendered
        },
    }
    (out / "runs_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    for r in rendered:
        ctx_label = "LIBRARY.md" if r["library"] else "ORG.md    "
        print(f"{r['run']:14s} cond={r['condition']:5s} deident={str(r['deidentify']):5s} "
              f"agents={len(r['agents']):2d} GEMINI.md={r['gemini_md_bytes']:5d}B "
              f"{ctx_label}={r['lead_context_words']:5d}w  OK")
    print(f"EXPT_1 library: {manifest['expt1_library_words']} words, sha {manifest['expt1_library_sha256_before_fill'][:12]}")
    print(f"{len(rendered)} runs -> {out}/" + (" (DRY RUN)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
