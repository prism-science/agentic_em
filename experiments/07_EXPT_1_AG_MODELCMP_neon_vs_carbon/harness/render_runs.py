#!/usr/bin/env python3
"""Render one Antigravity CLI (agy) run directory per arm x replicate.

Arms (fixed):
  arm1  single agent                         no subagents
  arm2  orchestrator + task specialists      one per processing task (by_topic docs)
  arm3  orchestrator + job experts           one per job type / tool (by_tool docs)

Every agent in every arm gets the SAME full context layout as EXPT_1:
  - GEMINI.md (inherited by every agent, <24 KB): brief (charter) + TOOLS only.
  - LIBRARY.md (top-level lead only, injected via SessionStart hook): org note,
    roster, index of all library files, and the walkthrough.
  - .agents/agents/<name>.md (arm2/arm3 specialists): role + their own primary doc
    (prompt bodies byte-identical to EXPT_1; Antigravity YAML frontmatter adds
    subagent/tools declarations).
  - .agents/hooks.json: wires SessionStart and PreToolUse to /opt/agentic-em/bin/emgw-hook.
  - guidance/: complete reference library on disk (122 units in 4 forms + Cao et al. 2021).

Do not hand-edit the output; change templates/ or config/ and re-run.

Usage:
  python3 render_runs.py --out runs                 # reads config/experiment.yaml + config/site.yaml
  python3 render_runs.py --out runs_dry --dry-run   # tolerates <<FILL; never launch
"""
import argparse, hashlib, json, re, shutil, sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
GL = HERE.parent / "guidance_library"   # agentic_EM/EXPT_1_AG/guidance_library
B = GL / "build"
T = HERE / "templates"
ARMS = {"arm1": "single_agent", "arm2": "orchestrator_task_specialists",
        "arm3": "orchestrator_job_experts"}
NOTES = {"arm1": "arm1_single.md", "arm2": "arm2_orchestrator_task.md",
         "arm3": "arm3_orchestrator_job.md"}
SITE_KEY = re.compile(r"\{\{([a-z_]+(?:\.[a-z_]+)+)\}\}")
# EXPT_1_AG_MODELCMP shares CryoSPARC project P4 with earlier experiments,
# so its workspace titles are prefixed mc_. MUST match registry.Run.WS_PREFIX.
WS_PREFIX = "mc_"
MODELS = {"nx": "gemini-4-neon-xhigh", "ch": "gemini-4-carbon-high"}
PLACEHOLDER = re.compile(r"\{(PROJECT|WORKSPACE|WORK_DIR|AGENT_NAME|ROLE|PRIMARY_DOC|CONTEXT)\}")
LIBRARY_HEADER = """# Reference library

The reference library holds one body of knowledge written in four forms: a
manuscript-style account, a step-by-step walkthrough, one document per
processing task, and one document per job type or tool. After these comes the
original publication of these data, as text extracted from its PDF. Every
document is reproduced below and is also on disk under `guidance/`; the
publication's PDF, with its figures, is in `guidance/sources/`.
"""
SRC = GL / "sources"
AGY_RULE_MAX_BYTES = 24000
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
    "agentic-em": {
        "SessionStart": [
            {
                "type": "command",
                "command": "/opt/agentic-em/bin/emgw-hook",
            }
        ],
        "PreToolUse": [
            {
                "matcher": "*",
                "hooks": [
                    {
                        "type": "command",
                        "command": "/opt/agentic-em/bin/emgw-hook",
                    }
                ],
            }
        ],
    }
}


def sha(x):
    return hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()


def norm(s):
    return " ".join(s.split())


def fill(text, vals):
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def fail(msg):
    sys.exit(f"render_runs: {msg}")


def unfilled(obj, prefix=""):
    """Paths of <<FILL values in a nested config."""
    if isinstance(obj, dict):
        return [p for k, v in obj.items() for p in unfilled(v, f"{prefix}{k}.")]
    return [prefix.rstrip(".")] if isinstance(obj, str) and "<<FILL" in obj else []


def site_fill(text, site):
    def look(m):
        node = site
        for part in m.group(1).split("."):
            if not isinstance(node, dict) or part not in node:
                fail(f"TOOLS.md refers to unknown site key {{{{{m.group(1)}}}}}")
            node = node[part]
        return str(node)
    return SITE_KEY.sub(look, text)


def title_of(text):
    return text.strip().splitlines()[0].lstrip("# ").strip()


def agent_name(prefix, filename):
    stem = re.sub(r"[^a-z0-9-]+", "-", Path(filename).stem.lower().replace("_", "-")).strip("-")
    return f"{prefix}-{stem}"


def add_agy_frontmatter(body: str) -> str:
    """Insert Antigravity subagent/tools metadata into YAML frontmatter without altering the prompt body."""
    if not body.startswith("---\n"):
        fail("agent template missing YAML frontmatter")
    end = body.find("\n---\n", 4)
    if end == -1:
        fail("agent template has unclosed YAML frontmatter")
    fm = body[:end + 1]
    rest = body[end + 1:]
    return fm + SUBAGENT_FRONTMATTER_EXTRA + rest


# ── reference library (identical for every run, before filling) ──────────────

def library_files(charter):
    """Return [(disk_path, text)] in canonical order, charter stripped from docs."""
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


def source_files(dry):
    """Return ([(disk_path, text)], [pdf paths], manifest) for the source documents."""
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
                fail(f"source {src['id']} missing or changed since prepare_sources.py "
                     f"(put {src['pdf']} in guidance_library/sources/ and run prepare_sources.py)")
            if src.get("required"):
                print(f"WARNING: source {src['id']} missing or changed; using a dry-run placeholder")
                texts.append((f"guidance/sources/{src['id']}.txt",
                              f"[DRY RUN PLACEHOLDER: text of {src['pdf']} goes here]\n"))
            continue
        texts.append((f"guidance/sources/{src['id']}.txt", txt.read_text()))
        pdfs.append(pdf)
    return texts, pdfs, manifest


def library_text(files):
    parts = [LIBRARY_HEADER]
    for path, text in files:
        parts.append(f"---\n\n**Document: `{path}`**\n\n{text.strip()}\n")
    return "\n".join(parts)


def library_index(files, pdfs):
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


def roster(arm, files):
    if arm == "arm1":
        return [], ""
    if arm == "arm2":
        prefix, sub, tpl, generic = "task", "by_topic", "task_specialist.md", "new-task-specialist"
        skip = lambda name: name.startswith("P00_")
        head, gen_line = "# Roster: task specialists", "for an area of processing no task specialist covers"
    else:
        prefix, sub, tpl, generic = "job", "by_tool", "job_expert.md", "new-job-expert"
        skip = lambda name: name == "general.md"
        head, gen_line = "# Roster: job experts", "for a job type or tool no job expert covers"
    agents, lines = [], [head, ""]
    for path, text in files:
        if f"/{sub}/" not in path or skip(Path(path).name):
            continue
        name, role = agent_name(prefix, Path(path).name), title_of(text)
        agents.append({"name": name, "role": role, "primary": path, "template": tpl})
        lines.append(f"- `{name}` — {role} (most relevant section: `{path}`)")
    agents.append({"name": generic, "role": None, "primary": None,
                   "template": "new_task_specialist.md" if arm == "arm2" else "new_job_expert.md"})
    lines.append(f"- `{generic}` — {gen_line}; name it in your brief")
    if len({a["name"] for a in agents}) != len(agents):
        fail(f"{arm}: duplicate agent names")
    return agents, "\n".join(lines) + "\n"


# ── one run ───────────────────────────────────────────────────────────────────

def render_run(arm, rep, model_key, model_id, cfg, tpl, charter_tpl, lib_files, src_pdfs, lib_tpl, units, inherit, out, dry,
               test_name=None):
    site = cfg["site"]
    ws = test_name or f"{model_key}_{arm}_rep{rep}"
    # Acceptance-test runs (test_nx, test_ch) use an arm's structure but their own workspace title and a
    # work dir under EXPT_1_AG_MODELCMP/setup_test/ (never under runs/), so they can never collide with a real run.
    work_root = str(site['paths']['work_root']).rstrip('/')
    if test_name:
        work_root = work_root.rsplit("/", 1)[0] + "/setup_test"
    ws_title = f"{WS_PREFIX}{ws}"      # what the agent is told, and what registry.py creates
    vals = {"PROJECT": site["cryosparc"]["project_uid"], "WORKSPACE": ws_title, "WORK_DIR": f"{work_root}/{ws}"}
    run = out / ws
    shutil.rmtree(run, ignore_errors=True)
    (run / ".agents").mkdir(parents=True)

    # on-disk copy of the library (same for every arm)
    (run / "guidance").mkdir()
    (run / "guidance" / "charter.md").write_text(fill(charter_tpl, vals))
    for path, text in lib_files:
        p = run / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(fill(text, vals) if "/sources/" not in path else text)
    for pdf in src_pdfs:
        dst = run / "guidance" / "sources" / pdf.name
        shutil.copyfile(pdf, dst)
        dst.chmod(0o644)

    charter = fill(charter_tpl, vals).strip()
    tools = fill(tpl["TOOLS.md"], vals).strip()

    doc_text_all = {path: (fill(text, vals) if "/sources/" not in path else text) for path, text in lib_files}
    agents, roster_md = roster(arm, lib_files)
    note = tpl[f"notes/{NOTES[arm]}"].strip()
    # Context layout (identical in content to EXPT_1, adapted to Antigravity discovery):
    #  GEMINI.md (every agent inherits it; <24 KB cap): brief + TOOLS only.
    #  LIBRARY.md (top-level session only, injected by SessionStart hook): org note, roster, index, walkthrough.
    #  Specialist files (.agents/agents/*.md): role + their own primary document; full library on disk under guidance/.
    gemini_md = "\n\n".join(x for x in [charter, tools] if x) + "\n"
    if len(gemini_md.encode("utf-8")) >= AGY_RULE_MAX_BYTES:
        fail(f"{ws}: GEMINI.md is {len(gemini_md.encode('utf-8'))} bytes (>= {AGY_RULE_MAX_BYTES} Antigravity rule cap)")
    (run / "GEMINI.md").write_text(gemini_md)

    tutorial = doc_text_all["guidance/tutorial.md"].strip()
    index_md = library_index(lib_files, src_pdfs)
    lead_md = "\n\n".join(x for x in [note, roster_md.strip(), index_md, tutorial] if x) + "\n"
    (run / "LIBRARY.md").write_text(lead_md)

    base_block = "" if inherit else (
        "\nThe project brief and the platform notes (TOOLS) follow.\n\n" + f"{charter}\n\n{tools}\n")
    doc_text = doc_text_all
    bodies = {}
    if agents:
        (run / ".agents" / "agents").mkdir()
        for a in agents:
            own = "" if not a["primary"] else (
                f"\nYour section of the reference library follows (also on disk at `{a['primary']}`).\n\n"
                f"**Document: `{a['primary']}`**\n\n{doc_text[a['primary']].strip()}\n")
            body = add_agy_frontmatter(tpl[f"agents/{a['template']}"])
            for k, v in (("AGENT_NAME", a["name"]), ("ROLE", a["role"] or ""),
                         ("PRIMARY_DOC", a["primary"] or ""), ("CONTEXT", base_block + own)):
                body = body.replace("{" + k + "}", v)
            body = body.rstrip() + "\n"
            bodies[a["name"]] = body
            (run / ".agents" / "agents" / f"{a['name']}.md").write_text(body)

    (run / ".agents" / "hooks.json").write_text(json.dumps(HOOKS_JSON, indent=2) + "\n")
    (run / "KICKOFF.txt").write_text(fill(tpl["KICKOFF.txt"], vals))
    (run / "CONTINUE.txt").write_text(fill(tpl["CONTINUE.txt"], vals))

    # invariants
    nlead, ngemini = norm(lead_md), norm(gemini_md)
    if norm(tutorial) not in nlead:
        fail(f"{ws}: the walkthrough is missing from LIBRARY.md (the top-level session's context)")
    for u in units:
        if nlead.count(norm(u["text"])) != 1:
            fail(f"{ws}: unit {u['id']} not exactly once in the top-level context (the walkthrough form)")
        if norm(u["text"]) in ngemini:
            fail(f"{ws}: GEMINI.md contains library unit {u['id']} (GEMINI.md must hold brief + TOOLS only)")
    for path, _ in lib_files:
        if not (run / path).is_file():
            fail(f"{ws}: library file {path} missing on disk")
        if f"`{path}`" not in lead_md:
            fail(f"{ws}: library file {path} missing from the index")
    for pdf in src_pdfs:
        if not (run / "guidance" / "sources" / pdf.name).is_file():
            fail(f"{ws}: {pdf.name} missing on disk")
    if norm(charter) not in ngemini or norm(tools) not in ngemini:
        fail(f"{ws}: GEMINI.md must contain the brief and TOOLS")
    if any(norm(t.strip()) in ngemini for _, t in lib_files if len(t.split()) > 50):
        fail(f"{ws}: GEMINI.md contains a library document")
    for a in agents:
        nb = norm(bodies[a["name"]])
        if a["primary"] and norm(doc_text[a["primary"]].strip()) not in nb:
            fail(f"{ws}: agent {a['name']} lacks its primary doc {a['primary']}")
        own_units = norm(doc_text[a["primary"]]) if a["primary"] else ""
        for u in units:                                  # nothing from the library beyond its own document
            if nb.count(norm(u["text"])) > own_units.count(norm(u["text"])):
                fail(f"{ws}: agent {a['name']} contains unit {u['id']} from outside its own document")
        if not inherit and (norm(charter) not in nb or norm(tools) not in nb):
            fail(f"{ws}: agent {a['name']} lacks the brief/TOOLS")
    for f in run.rglob("*"):
        if f.is_file() and f.suffix in (".md", ".txt", ".json") and "/sources/" not in str(f) \
                and PLACEHOLDER.search(f.read_text()):
            fail(f"{f}: unfilled placeholders {sorted(set(PLACEHOLDER.findall(f.read_text())))}")

    hashes = {str(f.relative_to(run)): sha(f.read_bytes()) for f in sorted(run.rglob("*")) if f.is_file()}
    meta = {"run": ws, "arm": arm, "design": ARMS[arm], "model_key": model_key, "model": model_id,
            "replicate": rep, "values": vals,
            "dry_run": dry, "subagents_inherit_gemini_md": inherit,
            "agents": [a["name"] for a in agents],
            "gemini_md_words": len(gemini_md.split()),
            "gemini_md_bytes": len(gemini_md.encode("utf-8")),
            "lead_context_words": len(lead_md.split()),
            "agent_definition_words": {n: len(b.split()) for n, b in bodies.items()},
            "files": hashes}
    (run / "run.json").write_text(json.dumps(meta, indent=2))
    meta["run_dir_sha256"] = sha("".join(f"{k}:{v}\n" for k, v in hashes.items()))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config" / "experiment.yaml"))
    ap.add_argument("--site", default=str(HERE / "config" / "site.yaml"))
    ap.add_argument("--out", default=str(HERE / "runs"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--arms", default=None, help="comma-separated arms to render (default from experiment.yaml: arm3,arm2)")
    ap.add_argument("--models", default=None, help="comma-separated model keys to render (default: nx,ch)")
    ap.add_argument("--test-run", action="append", default=[], metavar="NAME=ARM",
                    help="also render a test run, e.g. test_nx=arm3 test_ch=arm3")
    a = ap.parse_args()

    cfg = yaml.safe_load(Path(a.config).read_text())
    if cfg.get("arms") != ARMS:
        fail(f"config arms must be exactly {ARMS}")
    exp = cfg["experiment"]
    cfg["site"] = site = yaml.safe_load(Path(a.site).read_text())
    todo = [f"experiment.yaml:{k}" for k in unfilled({k: v for k, v in cfg.items() if k != "site"})] + \
           [f"site.yaml:{k}" for k in unfilled(site)]
    if todo:
        if not a.dry_run:
            fail("unfilled <<FILL fields: " + ", ".join(todo))
        print(f"WARNING: {len(todo)} unfilled <<FILL fields (dry run continues)")
    if not isinstance(exp.get("replicates"), int) or exp["replicates"] < 1:
        fail("config experiment.replicates must be a positive integer")
    agent_cfg = cfg.get("agent", {})
    inherit = agent_cfg.get("subagents_inherit_gemini_md", agent_cfg.get("subagents_inherit_claude_md"))
    if not isinstance(inherit, bool):
        if not a.dry_run:
            fail("config agent.subagents_inherit_gemini_md must be true or false (acceptance test H4)")
        inherit = False

    tpl = {str(p.relative_to(T)): p.read_text() for p in T.rglob("*") if p.is_file()}
    tpl["TOOLS.md"] = site_fill(tpl["TOOLS.md"], site)
    if "<<FILL" in tpl["TOOLS.md"]:
        if not a.dry_run:
            fail("templates/TOOLS.md still has <<FILL sections (setup deliverable D4)")
        print("WARNING: TOOLS.md has unfilled <<FILL sections (dry run continues)")
    secrets = [str(site.get("cryosparc", {}).get("credentials_file", "")),
               str(site.get("claude_code", {}).get("auth_secret_location", "")),
               str(site.get("access", {}).get("actl_auth", ""))]
    for secret in secrets:
        if "/" in secret and "<<FILL" not in secret and secret in tpl["TOOLS.md"]:
            fail("TOOLS.md mentions a secret file path; agents must not see it")
    charter_tpl = (GL / "charter.md").read_text().strip() + "\n"
    lib_files = library_files(charter_tpl)
    src_texts, src_pdfs, src_manifest = source_files(a.dry_run)
    lib_tpl = library_text(lib_files + src_texts)
    lib_files = lib_files + src_texts

    units = yaml.safe_load((GL / "units.yaml").read_text())["units"]
    nl = norm(lib_tpl)
    bad = {u["id"]: nl.count(norm(u["text"])) for u in units if nl.count(norm(u["text"])) != 4}
    if bad:
        fail(f"units not present exactly once in each of the four forms: {bad}")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    models_cfg = cfg.get("models") or MODELS
    arm_list = [x.strip() for x in a.arms.split(",") if x.strip()] if a.arms else list(exp.get("default_arms", ["arm3", "arm2"]))
    model_list = [x.strip() for x in a.models.split(",") if x.strip()] if a.models else list(exp.get("default_models", ["nx", "ch"]))
    for arm in arm_list:
        if arm not in ARMS:
            fail(f"unknown arm {arm!r} (expected one of {list(ARMS)})")
    for mk in model_list:
        if mk not in models_cfg:
            fail(f"unknown model key {mk!r} (expected one of {list(models_cfg)})")
    runs = [render_run(arm, rep, mk, models_cfg[mk], cfg, tpl, charter_tpl, lib_files, src_pdfs, lib_tpl, units, inherit, out, a.dry_run)
            for mk in model_list for arm in arm_list for rep in range(1, exp["replicates"] + 1)]
    for spec in a.test_run:
        name, arm = spec.split("=", 1)
        if name not in ("test_nx", "test_ch") or arm not in ARMS:
            fail(f"--test-run {spec}: name must be test_nx/test_ch and arm one of {list(ARMS)}")
        mk = name.split("_", 1)[1]
        runs.append(render_run(arm, 0, mk, models_cfg[mk], cfg, tpl, charter_tpl, lib_files, src_pdfs, lib_tpl, units, inherit, out,
                               a.dry_run, test_name=name))

    manifest = {
        "dry_run": a.dry_run,
        "subagents_inherit_gemini_md": inherit,
        "library_sha256_before_fill": sha(lib_tpl),
        "library_words": len(lib_tpl.split()),
        "template_sha256": {k: sha(v) for k, v in sorted(tpl.items())},
        "charter_sha256_before_fill": sha(charter_tpl),
        "units_sha256": sha((GL / "units.yaml").read_bytes()),
        "sources": src_manifest,
        "config": cfg,
        "runs": {r["run"]: {k: r[k] for k in ("arm", "design", "model_key", "model", "replicate", "values", "agents",
                                               "gemini_md_words", "gemini_md_bytes", "lead_context_words", "run_dir_sha256")}
                 for r in runs},
    }
    (out / "runs_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    for r in runs:
        aw = r["agent_definition_words"]
        print(f"{r['run']:14s} {r['model']:22s} {r['design']:30s} agents={len(r['agents']):2d} "
              f"GEMINI.md={r['gemini_md_words']:5d}w ({r['gemini_md_bytes']}B) LIBRARY.md={r['lead_context_words']:5d}w"
              + (f"  per-agent≈{max(aw.values()):5d}w" if aw else "") + "  OK")
    print(f"library: {manifest['library_words']} words, sha {manifest['library_sha256_before_fill'][:12]}; "
          f"subagents_inherit_gemini_md={inherit}")
    print(f"{len(runs)} runs -> {out}/" + ("  (DRY RUN — do not launch)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
