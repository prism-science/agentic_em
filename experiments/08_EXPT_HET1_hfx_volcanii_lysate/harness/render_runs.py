#!/usr/bin/env python3
"""Render EXPT_HET1 run directories for BOTH `full_context` and `no_context` on `arm2mv`.

Condition 1 — `full_context` (`het1_fc_rep1..3`, `test_het1_fc`):
  - Guidance library ON (`EXPT_HET1/full_context/guidance_library/build`, 118 units in 4 forms
    + 4 source publications: Souza et al. 2026 + Appendix, May et al. 2026 cryoPRISM + SI)
  - `GEMINI.md` (<24 KB): unbiased charter + full TOOLS (`P6`, `initial_processing`)
  - `LIBRARY.md` (lead-only via SessionStart): Arm2 org note + 15 named specialists (`P01`..`P15`)
    + `new-task-specialist` + library index + walkthrough + extracted source texts
  - `guidance/`: full rendered library (`by_topic/`, `by_tool/`, `manuscript.md`, `tutorial.md`, `sources/`)
  - `.agents/agents/*.md`: 15 named specialists (each reproducing its `by_topic/*.md` doc) + `new-task-specialist`
  - `sequences/`: whole-organism unbiased proteome (`UP000008243`) + RefSeq `rna_from_genomic.fna`

Condition 2 — `no_context` (`het1_nc_rep1..3`, `test_het1_nc`):
  - Guidance library OFF (ZERO library/paper files; ZERO banned/species-hint tokens verified on every rendered file!)
  - `GEMINI.md` (<24 KB): byte-identical unbiased charter (minus 3 sanctioned library diffs) + de-identified TOOLS (`DATASET_2`, `/project`, `/data/movies`)
  - `ORG.md` (lead-only via SessionStart): Arm2 org note + 15 neutral slots (`task-specialist-01..15`) + `new-task-specialist`
  - `.agents/agents/*.md`: `task-specialist-01..15` + `new-task-specialist`
  - `sequences/`: byte-identical whole-organism unbiased proteome + RefSeq `rna_from_genomic.fna`

Both conditions use zero upfront disclosure of the External Monitor or Per-Task Validators.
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
ROOT = HERE.parent
FC = ROOT / "full_context"
NC = ROOT / "no_context"
GL = FC / "guidance_library"
B = GL / "build"
SRC = GL / "sources"
SEQ = ROOT / "sequences"
ARMS_YAML = ROOT / "arm_configs" / "arms.yaml"

sys.path.insert(0, str(HERE / "gateway"))
from emgw import deident  # noqa: E402
from emgw import registry as R  # noqa: E402

SITE_KEY = re.compile(r"\{\{([a-z_]+(?:\.[a-z_]+)+)\}\}")
PLACEHOLDER = re.compile(r"\{(PROJECT|WORKSPACE|WORK_DIR|DATA_PATH|AGENT_NAME|ROLE|PRIMARY_DOC|CONTEXT|N_SLOTS)\}")
AGY_RULE_MAX_BYTES = 24000

FORBIDDEN_NC_NAMES = re.compile(
    r"(guidance|librar|manuscript|tutorial|walkthrough|by_topic|by_tool|units\.ya?ml|"
    r"souza|cryoprism|ribosomal_proteins|rRNA\.fasta|\.pdf$|sources)", re.I,
)
REQUIRED_SEQUENCES = {
    "Hfx_volcanii_DS2_proteome_UP000008243.fasta": ("protein", 3500),
    "Hfx_volcanii_DS2_rna_from_genomic.fna": ("rna", 50),
}

LIBRARY_HEADER = """# Reference library

The reference library holds one body of knowledge written in four forms: a
manuscript-style account, a step-by-step walkthrough, one document per
processing task, and one document per job type or tool, followed by the four
extracted source publications (Souza et al., 2026 + Appendix; May et al., 2026
cryoPRISM + SI). Every document is also on disk under `guidance/`, and the
source PDFs (with their figures) live in `guidance/sources/`.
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
    "agentic-em-het1": {
        "SessionStart": [
            {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 30}
        ],
        "PreToolUse": [
            {
                "matcher": "*",
                "hooks": [
                    {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 300}
                ],
            }
        ],
        "PreInvocation": [
            {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 340}
        ],
        "Stop": [
            {"type": "command", "command": "/opt/agentic-em/bin/emgw-hook", "timeout": 340}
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


def check_sequences():
    if (SEQ / "Hfx_volcanii_DS2_ribosomal_proteins.fasta").exists() or (SEQ / "Hfx_volcanii_DS2_rRNA.fasta").exists():
        fail("cherry-picked ribosomal FASTA files must not exist in sequences/")
    for fname, (kind, min_records) in REQUIRED_SEQUENCES.items():
        p = SEQ / fname
        if not p.is_file() or not p.stat().st_size:
            fail(f"missing required sequence file: {p}")
        txt = p.read_text()
        heads = [l for l in txt.splitlines() if l.startswith(">")]
        if len(heads) < min_records:
            fail(f"{fname}: expected >= {min_records} records, found {len(heads)}")
        for h in heads:
            low = h.lower()
            if any(tok in low for tok in ("souza", "hibernation", "ampk", "cryoprism")):
                fail(f"header leak in {fname}: {h}")


def check_deliverables_match(charter_txt: str, kickoff_txt: str):
    for heading in ("**What to hand in.**", "**When you're finished.**"):
        c_idx = charter_txt.find(heading)
        k_idx = kickoff_txt.find(heading)
        if c_idx == -1 or k_idx == -1:
            fail(f"missing {heading} in charter.md or KICKOFF.txt")
        c_para = charter_txt[c_idx:].split("\n\n", 1)[0].strip()
        k_para = kickoff_txt[k_idx:].split("\n\n", 1)[0].strip()
        if c_para != k_para:
            fail(f"{heading} mismatch between charter.md and KICKOFF.txt")


def check_clean_no_context(run_dir: Path):
    for f in sorted(run_dir.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(run_dir)
        if FORBIDDEN_NC_NAMES.search(f.name) or any(part == "guidance" for part in rel.parts):
            fail(f"no_context guard: forbidden file {rel} entered run dir")
        if f.suffix.lower() in (".md", ".txt", ".json", ".yaml"):
            text = f.read_text(errors="replace")
            hits = deident.scan_template(text)
            if hits:
                fail(f"no_context guard: banned/hint tokens {hits} in {rel}")
            if PLACEHOLDER.search(text):
                fail(f"no_context guard: unfilled placeholders {sorted(set(PLACEHOLDER.findall(text)))} in {rel}")


def check_clean_full_context(run_dir: Path):
    for f in sorted(run_dir.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(run_dir)
        if rel.parts[0] in ("guidance", "sequences"):
            continue
        if f.suffix.lower() in (".md", ".txt", ".json", ".yaml"):
            text = f.read_text(errors="replace")
            if PLACEHOLDER.search(text):
                fail(f"full_context guard: unfilled placeholders {sorted(set(PLACEHOLDER.findall(text)))} in {rel}")


def build_full_context_library_and_roster(arms_cfg: dict, vals: dict) -> tuple[str, list[dict]]:
    specs = arms_cfg["conditions"]["full_context"]["named_specialists"]
    note_raw = (FC / "templates" / "notes" / "arm2_orchestrator_task.md").read_text()
    note = fill(note_raw.replace("{N_SLOTS}", str(len(specs))), vals).strip()

    roster_lines = [
        "# Roster: task specialists",
        "",
        f"You have {len(specs)} named task specialists covering the major processing stages, plus `new-task-specialist` for any task or tool outside their scopes.",
        "",
    ]
    agents = []
    for sp in specs:
        doc_rel = f"guidance/by_topic/{sp['doc']}"
        doc_path = B / "by_topic" / sp["doc"]
        if not doc_path.is_file():
            fail(f"missing specialist doc {doc_path}")
        roster_lines.append(f"- `{sp['id']}` — {sp['role']} (`{doc_rel}`)")
        agents.append({
            "name": sp["id"],
            "role": sp["role"],
            "primary_doc": doc_rel,
            "context": f"\n---\n\n**Document: `{doc_rel}`**\n\n{doc_path.read_text().strip()}\n",
            "template": "task_specialist.md",
        })
    roster_lines.append("- `new-task-specialist` — for any task or tool not covered by the specialists above; name the area in your brief")
    agents.append({
        "name": "new-task-specialist",
        "role": "",
        "primary_doc": "",
        "context": "",
        "template": "new_task_specialist.md",
    })
    roster_md = "\n".join(roster_lines) + "\n"

    # Build lead LIBRARY.md: org note + roster + index + walkthrough (tutorial.md) + source pointers
    b_man = json.loads((B / "manifest.json").read_text())
    s_man = json.loads((SRC / "manifest.json").read_text())
    index_lines = [
        "# Reference library: index",
        "",
        "All four rendered forms and all four source papers (PDF + extracted UTF-8 text) are on disk under `guidance/`:",
        "- `guidance/manuscript/manuscript.md` — methods-style synthesis across all 118 units",
        "- `guidance/tutorial/tutorial.md` — step-by-step walkthrough (reproduced below)",
        f"- `guidance/by_topic/` — {len(b_man['forms']['by_topic']['files'])} topic documents (`P00`–`P15`)",
        f"- `guidance/by_tool/` — {len(b_man['forms']['by_tool']['files'])} tool/job documents",
        "- `guidance/sources/` — verbatim PDFs + `.txt` extracts of all 4 source documents:",
    ]
    for s in s_man:
        index_lines.append(f"  - `guidance/sources/{s['text']}` & `guidance/sources/{s['pdf']}` ({s['words']:,} words)")
    index_md = "\n".join(index_lines) + "\n"
    tutorial_md = fill((B / "tutorial" / "tutorial.md").read_text(), vals).strip()

    library_md = "\n\n".join([note, roster_md.strip(), LIBRARY_HEADER.strip(), index_md.strip(), tutorial_md]) + "\n"
    return library_md, agents


def build_no_context_roster(cfg: dict, vals: dict) -> tuple[str, list[dict]]:
    n = int((cfg.get("roster") or {}).get("arm2_slots", 15))
    note_raw = (NC / "templates" / "notes" / "arm2_orchestrator_task.md").read_text()
    note = fill(note_raw.replace("{N_SLOTS}", str(n)), vals).strip()
    agents = [{"name": f"task-specialist-{i:02d}", "template": "task_specialist.md"} for i in range(1, n + 1)]
    agents.append({"name": "new-task-specialist", "template": "new_task_specialist.md"})
    lines = [
        "# Roster: task specialists",
        "",
        f"You have {n} task specialists. None has an assigned area yet — you decide how to divide the work, and a specialist's area is whatever you give it in the brief you write when you first delegate to it.",
        "",
    ]
    lines += [f"- `{a['name']}`" for a in agents[:-1]]
    lines.append("- `new-task-specialist` — for an area you'd rather keep separate from the ones you've set up; name it in your brief")
    org_md = "\n\n".join([note, "\n".join(lines).strip()]) + "\n"
    return org_md, agents


def render_one(run_obj: R.Run, rep: int, cfg: dict, arms_cfg: dict, tools_tmpl: str, out: Path, dry: bool) -> dict:
    site = cfg["site"]
    af = site["agent_facing_nocontext"] if run_obj.deidentify else site["agent_facing_full"]
    tools_filled = site_fill(tools_tmpl, {**site, "agent_facing": af})
    vals = {
        "PROJECT": af["project_name"],
        "WORKSPACE": run_obj.workspace_title,
        "WORK_DIR": run_obj.work_dir,
        "DATA_PATH": af["raw_movies_dir"].split()[0].rstrip("/"),
    }

    run_dir = out / run_obj.name
    shutil.rmtree(run_dir, ignore_errors=True)
    (run_dir / ".agents" / "agents").mkdir(parents=True)

    if run_obj.library:
        charter = fill((GL / "charter.md").read_text(), vals).strip()
        kickoff = fill((FC / "templates" / "KICKOFF.txt").read_text(), vals)
        cont = fill((FC / "templates" / "CONTINUE.txt").read_text(), vals)
    else:
        charter = fill((NC / "templates" / "charter.md").read_text(), vals).strip()
        kickoff = fill((NC / "templates" / "KICKOFF_MINIMAL.md").read_text(), vals)
        cont = fill((NC / "templates" / "CONTINUE.txt").read_text(), vals)

    tools = fill(tools_filled, vals).strip()
    check_deliverables_match(charter, kickoff)

    gemini_md = "\n\n".join([charter, tools]) + "\n"
    gm_bytes = len(gemini_md.encode("utf-8"))
    if gm_bytes >= AGY_RULE_MAX_BYTES:
        fail(f"{run_obj.name}: GEMINI.md is {gm_bytes} bytes (>= {AGY_RULE_MAX_BYTES} Antigravity cap)")
    (run_dir / "GEMINI.md").write_text(gemini_md)

    bodies = {}
    if run_obj.library:
        library_md, agents = build_full_context_library_and_roster(arms_cfg, vals)
        (run_dir / "LIBRARY.md").write_text(library_md)
        lead_ctx_words = len(library_md.split())
        # Copy full guidance/ tree (build forms + 4 sources)
        gdst = run_dir / "guidance"
        shutil.copytree(B, gdst)
        shutil.copytree(SRC, gdst / "sources")
        for a in agents:
            raw_t = (FC / "templates" / "agents" / a["template"]).read_text()
            body = add_agy_frontmatter(raw_t)
            for k, v in (("AGENT_NAME", a["name"]), ("ROLE", a["role"]),
                         ("PRIMARY_DOC", a["primary_doc"]), ("CONTEXT", a["context"])):
                body = body.replace("{" + k + "}", v)
            body = body.rstrip() + "\n"
            bodies[a["name"]] = body
            (run_dir / ".agents" / "agents" / f"{a['name']}.md").write_text(body)
    else:
        org_md, agents = build_no_context_roster(cfg, vals)
        (run_dir / "ORG.md").write_text(org_md)
        lead_ctx_words = len(org_md.split())
        for a in agents:
            raw_t = (NC / "templates" / "agents" / a["template"]).read_text()
            body = add_agy_frontmatter(raw_t)
            for k, v in (("AGENT_NAME", a["name"]), ("ROLE", ""), ("PRIMARY_DOC", ""), ("CONTEXT", "")):
                body = body.replace("{" + k + "}", v)
            body = body.rstrip() + "\n"
            bodies[a["name"]] = body
            (run_dir / ".agents" / "agents" / f"{a['name']}.md").write_text(body)

    (run_dir / ".agents" / "hooks.json").write_text(json.dumps(HOOKS_JSON, indent=2) + "\n")
    (run_dir / "KICKOFF.txt").write_text(kickoff)
    (run_dir / "CONTINUE.txt").write_text(cont)

    # Identical unbiased whole-organism sequences/ in both conditions
    (run_dir / "sequences").mkdir()
    for fname in sorted(REQUIRED_SEQUENCES):
        shutil.copyfile(SEQ / fname, run_dir / "sequences" / fname)
    shutil.copyfile(SEQ / "README.md", run_dir / "sequences" / "README.md")

    if run_obj.deidentify:
        check_clean_no_context(run_dir)
    else:
        check_clean_full_context(run_dir)

    hashes = {str(f.relative_to(run_dir)): sha(f.read_bytes()) for f in sorted(run_dir.rglob("*")) if f.is_file()}
    meta = {
        "run": run_obj.name, "arm": run_obj.arm, "condition": run_obj.condition,
        "deidentify": run_obj.deidentify, "library": run_obj.library, "task_validators": True,
        "model": R.PINNED_MODEL, "monitor_model": R.MONITOR_MODEL, "validator_model": R.VALIDATOR_MODEL,
        "replicate": rep, "values": vals, "dry_run": dry, "subagents_inherit_gemini_md": True,
        "agents": [a["name"] for a in agents],
        "gemini_md_words": len(gemini_md.split()), "gemini_md_bytes": gm_bytes,
        "lead_context_words": lead_ctx_words,
        "agent_definition_words": {n: len(b.split()) for n, b in bodies.items()},
        "files": hashes,
    }
    (run_dir / "run.json").write_text(json.dumps(meta, indent=2))
    if run_obj.deidentify:
        check_clean_no_context(run_dir)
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
    cfg["site"] = yaml.safe_load(Path(a.site).read_text())
    arms_cfg = yaml.safe_load(ARMS_YAML.read_text())
    reps = int(cfg["experiment"]["replicates"])
    tools_tmpl = (HERE / "templates" / "TOOLS.md").read_text()

    check_sequences()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rendered = []
    for rep in range(1, reps + 1):
        rendered.append(render_one(R.run(f"het1_fc_rep{rep}"), rep, cfg, arms_cfg, tools_tmpl, out, a.dry_run))
        rendered.append(render_one(R.run(f"het1_nc_rep{rep}"), rep, cfg, arms_cfg, tools_tmpl, out, a.dry_run))
    rendered.append(render_one(R.run("test_het1_fc"), 0, cfg, arms_cfg, tools_tmpl, out, a.dry_run))
    rendered.append(render_one(R.run("test_het1_nc"), 0, cfg, arms_cfg, tools_tmpl, out, a.dry_run))

    manifest = {
        "dry_run": a.dry_run,
        "experiment": "EXPT_HET1",
        "runs": {
            r["run"]: {k: r[k] for k in ("arm", "condition", "deidentify", "library", "task_validators",
                                         "model", "monitor_model", "validator_model", "replicate", "values",
                                         "agents", "gemini_md_words", "gemini_md_bytes",
                                         "lead_context_words", "run_dir_sha256")}
            for r in rendered
        },
    }
    (out / "runs_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    for r in rendered:
        print(f"{r['run']:14s} cond={r['condition']:12s} deident={str(r['deidentify']):5s} "
              f"lib={str(r['library']):5s} agents={len(r['agents']):2d} "
              f"GEMINI.md={r['gemini_md_bytes']:5d}B lead_ctx={r['lead_context_words']:5d}w  OK")
    print(f"{len(rendered)} runs -> {out}/" + (" (DRY RUN)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
