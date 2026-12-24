#!/usr/bin/env python3
"""Render one Claude Code run directory per arm x replicate — EXPT_2 (no reference library).

EXPT_2 is EXPT_1 with the guidance removed. The agent's entire context is:

    CLAUDE.md          the project brief (charter) + TOOLS
    ORG.md             the organisation note + roster  (top-level session only)
    KICKOFF.txt        the collaborator's handover (KICKOFF_MINIMAL.md)
    sequences/         FASTA for all six chains
    .claude/agents/    arms 2-3 only: neutral specialist slots

There is no guidance/, no library, no publication, and no dataset-facts document.

Arms differ ONLY in agent structure:
    arm1  single agent, subagents denied
    arm2  orchestrator + 15 task-specialist slots  + new-task-specialist
    arm3  orchestrator + 29 job-expert slots       + new-job-expert

The slots are NEUTRAL. In EXPT_1 the roster was generated from the library's
per-task and per-tool documents, so the agent names themselves encoded the
processing route ("task-p14-ligand-site-heterogeneity"). Handing that to a
minimal-context agent would be a guidance leak. Here the orchestrator decides
what each slot covers and declares it in the brief; render_runs only fixes the
COUNT, which is a structural parameter held constant across the experiments.

Usage:
  python3 render_runs.py --out runs
  python3 render_runs.py --dry-run          # tolerates <<FILL; never launch the output

Refuses to render (non-zero exit) if:
  * any library, guidance or publication file would enter a run directory
  * any required FASTA is missing, empty, or not parseable as a single record
  * any banned token (EMPIAR, 10853, 7S8L, Cao, ...) appears in any rendered file
  * any {PLACEHOLDER} is left unfilled
"""
import argparse, hashlib, json, re, shutil, sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
T = HERE / "templates"
SEQ = HERE / "sequences"
sys.path.insert(0, str(HERE / "harness" / "gateway"))
from emgw import deident  # noqa: E402  (banned-token list + alias map, single definition)

# Prefix for CryoSPARC workspace titles. Keeps EXPT_2 from colliding with
# EXPT_1's workspaces in the shared project (see render_run for why).
WS_PREFIX = "x2_"

ARMS = {"arm1": "single_agent", "arm2": "orchestrator_task_specialists",
        "arm3": "orchestrator_job_experts"}
NOTES = {"arm1": "arm1_single.md", "arm2": "arm2_orchestrator_task.md",
         "arm3": "arm3_orchestrator_job.md"}
SITE_KEY = re.compile(r"\{\{([a-z_]+(?:\.[a-z_]+)+)\}\}")
PLACEHOLDER = re.compile(r"\{(PROJECT|WORKSPACE|WORK_DIR|DATA_PATH|AGENT_NAME|ROLE|CONTEXT|N_SLOTS)\}")

# Every chain that must be present before a run can be rendered. The agents have
# NO network: a missing FASTA cannot be recovered at run time.
REQUIRED_FASTA = {
    "cortistatin14.fasta": "cortistatin-14 (peptide agonist)",
    "mrgprx2.fasta": "MRGPRX2 receptor, mature construct as expressed",
    "mini_gaq_chimera.fasta": "mini-Gaq/Gs chimeric alpha subunit",
    "gbeta1.fasta": "G beta 1",
    "ggamma2.fasta": "G gamma 2",
    "scfv16.fasta": "scFv16",
}

# Anything matching these must never be copied into a run directory. This is the
# guard the brief asks for: "fail loudly if any library or paper file would be
# copied into a run directory".
FORBIDDEN_NAMES = re.compile(
    r"(guidance|librar|manuscript|tutorial|walkthrough|by_topic|by_tool|units\.ya?ml|"
    r"cao2021|cao_2021|nature|\.pdf$|sources)", re.I)
AA = set("ACDEFGHIKLMNPQRSTVWYXBZUO")


def sha(x):
    return hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()


def fail(msg):
    sys.exit(f"render_runs: {msg}")


def fill(text, vals):
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def unfilled(obj, prefix=""):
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


# ── guards ───────────────────────────────────────────────────────────────────

def check_no_guidance():
    """Fail if a library/publication file is reachable as a render input.

    EXPT_1's library lives at ../EXPT_1/guidance_library/. It must not be read,
    copied, or referenced. We check the template tree (the only thing we copy
    from) and assert the library path is never consulted.
    """
    offenders = []
    for p in sorted(T.rglob("*")):
        if p.is_file() and FORBIDDEN_NAMES.search(p.name):
            offenders.append(str(p.relative_to(HERE)))
    for p in sorted(SEQ.rglob("*")):
        if p.is_file() and p.suffix.lower() == ".pdf":
            offenders.append(str(p.relative_to(HERE)))
    if offenders:
        fail("a library/publication file is staged for copying into run directories: "
             + ", ".join(offenders) + "\n  EXPT_2 run directories must contain no guidance of any kind.")


def check_run_dir_clean(run: Path):
    """After rendering: no forbidden file, no banned token, no unfilled placeholder."""
    for f in sorted(run.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(run)
        if FORBIDDEN_NAMES.search(f.name):
            fail(f"{rel}: a library or publication file reached a run directory")
        if f.suffix.lower() in (".md", ".txt", ".json", ".fasta", ".yaml"):
            text = f.read_text(errors="replace")
            hits = deident.scan(text)
            if hits:
                for ln, line in enumerate(text.splitlines(), 1):
                    if deident.scan(line):
                        fail(f"{rel}:{ln}: banned token {deident.scan(line)} in a rendered file\n"
                             f"    {line.strip()[:160]}")
                fail(f"{rel}: banned tokens {hits}")
            if PLACEHOLDER.search(text):
                fail(f"{rel}: unfilled placeholders {sorted(set(PLACEHOLDER.findall(text)))}")


def check_fasta(dry: bool):
    """Every chain must be present. Agents have no network; this cannot be fixed later."""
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
            bad.append(f"{name}: expected exactly one FASTA record, found {len(heads)}")
        elif not seq:
            bad.append(f"{name}: header present but no sequence")
        elif set(seq) - AA:
            bad.append(f"{name}: non-amino-acid characters {sorted(set(seq) - AA)[:8]}")
    if missing or bad:
        msg = ["sequences/ is incomplete — cannot render."]
        if missing:
            msg.append("  MISSING (the PI must supply these; see sequences/README.md):")
            msg += [f"    - {m}" for m in missing]
        if bad:
            msg.append("  MALFORMED:")
            msg += [f"    - {b}" for b in bad]
        msg.append("  The processing agents have no network, so a missing sequence cannot be")
        msg.append("  recovered at run time.")
        if dry:
            print("WARNING: " + "\n".join(msg), file=sys.stderr)
            return False
        fail("\n".join(msg))
    return True


# ── roster ───────────────────────────────────────────────────────────────────

def roster(arm, cfg):
    """Neutral slots. The orchestrator assigns each one's area in its first brief."""
    if arm == "arm1":
        return [], ""
    r = cfg.get("roster", {})
    if arm == "arm2":
        n, prefix, tpl = int(r.get("arm2_slots", 15)), "task-specialist", "task_specialist.md"
        generic, gtpl = "new-task-specialist", "new_task_specialist.md"
        head = "# Roster: task specialists"
        blurb = ("You have {n} task specialists. None has an assigned area yet — you decide how to "
                 "divide the work, and a specialist's area is whatever you give it in the brief you "
                 "write when you first delegate to it.")
        gline = "for an area you'd rather keep separate from the ones you've set up; name it in your brief"
    else:
        n, prefix, tpl = int(r.get("arm3_slots", 29)), "job-expert", "job_expert.md"
        generic, gtpl = "new-job-expert", "new_job_expert.md"
        head = "# Roster: job experts"
        blurb = ("You have {n} job experts. None has an assigned job type yet — you decide which "
                 "CryoSPARC job type or external tool each one covers, and say so in the brief you "
                 "write when you first delegate to it. `cs job-types` lists what is available.")
        gline = "for a job type or tool you'd rather keep separate from the ones you've assigned; name it in your brief"
    agents = [{"name": f"{prefix}-{i:02d}", "template": tpl} for i in range(1, n + 1)]
    agents.append({"name": generic, "template": gtpl})
    lines = [head, "", blurb.format(n=n), ""]
    lines += [f"- `{a['name']}`" for a in agents[:-1]]
    lines.append(f"- `{generic}` — {gline}")
    return agents, "\n".join(lines) + "\n"


# ── one run ──────────────────────────────────────────────────────────────────

def render_run(arm, rep, cfg, tpl, out, dry, test_name=None):
    site = cfg["site"]
    # Acceptance-test runs (setup_test, setup_test2) borrow an arm's STRUCTURE but
    # use their own workspace title and a work dir under EXPT_2/setup_test/, never
    # under runs/, so they can never collide with a real run. The launcher stages
    # from runs/<name>, so these must be rendered too.
    ws = test_name or f"{arm}_rep{rep}"
    # CryoSPARC workspace title MUST be prefixed. EXPT_2 shares project P4 with
    # EXPT_1 (PI decision: identical starting material), and P4 already holds
    # workspaces titled arm1_rep1 / arm2_rep1 / arm3_rep1 containing EXPT_1's
    # COMPLETED runs (70 / 174 / 104 jobs). broker.own_ws() matches by TITLE, so
    # an unprefixed EXPT_2 run would attach to EXPT_1's finished workspace and
    # inherit a full worked solution - final maps, masks and FSC curves - which
    # handin.py would then accept as the EXPT_2 deliverable. Verified 2026-11-30.
    # registry.Run.workspace_title applies the same prefix; the two must agree.
    ws_title = f"{WS_PREFIX}{ws}"
    work_root = str(site["paths"]["work_root"]).rstrip("/")
    if test_name:
        work_root = work_root.rsplit("/", 1)[0] + "/setup_test"
    vals = {"PROJECT": site["agent_facing"]["project_name"],
            "WORKSPACE": ws_title,
            "WORK_DIR": f"{work_root}/{ws}",
            "DATA_PATH": site["agent_facing"]["raw_movies_dir"].split()[0].rstrip("/")}
    run = out / ws
    shutil.rmtree(run, ignore_errors=True)
    (run / ".claude").mkdir(parents=True)

    charter = fill(tpl["charter.md"], vals).strip()
    tools = fill(tpl["TOOLS.md"], vals).strip()
    agents, roster_md = roster(arm, cfg)
    note = fill(tpl[f"notes/{NOTES[arm]}"].replace("{N_SLOTS}", str(max(len(agents) - 1, 0))), vals).strip()

    # CLAUDE.md: brief + TOOLS, inherited by every agent (same mechanism as EXPT_1).
    claude_md = charter + "\n\n" + tools + "\n"
    (run / "CLAUDE.md").write_text(claude_md)
    # ORG.md: organisation note + roster, top-level session only.
    org_md = "\n\n".join(x for x in [note, roster_md.strip()] if x) + "\n"
    (run / "ORG.md").write_text(org_md)

    bodies = {}
    if agents:
        (run / ".claude" / "agents").mkdir()
        for a in agents:
            body = tpl[f"agents/{a['template']}"]
            for k, v in (("AGENT_NAME", a["name"]), ("CONTEXT", "")):
                body = body.replace("{" + k + "}", v)
            body = fill(body, vals).rstrip() + "\n"
            bodies[a["name"]] = body
            (run / ".claude" / "agents" / f"{a['name']}.md").write_text(body)

    (run / ".claude" / "settings.json").write_text(tpl[f"settings_{arm}.json"])
    (run / "KICKOFF.txt").write_text(fill(tpl["KICKOFF_MINIMAL.md"], vals))
    (run / "CONTINUE.txt").write_text(fill(tpl["CONTINUE.txt"], vals))

    # sequences/ — copied verbatim, never templated
    (run / "sequences").mkdir()
    for name in sorted(REQUIRED_FASTA):
        src = SEQ / name
        if src.is_file():
            shutil.copyfile(src, run / "sequences" / name)

    check_run_dir_clean(run)

    hashes = {str(f.relative_to(run)): sha(f.read_bytes()) for f in sorted(run.rglob("*")) if f.is_file()}
    meta = {"run": ws, "arm": arm, "design": ARMS[arm], "replicate": rep, "values": vals,
            "dry_run": dry, "experiment": "EXPT_2", "library": None,
            "agents": [a["name"] for a in agents],
            "claude_md_words": len(claude_md.split()),
            "org_md_words": len(org_md.split()),
            "kickoff_words": len((run / "KICKOFF.txt").read_text().split()),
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
    ap.add_argument("--test-run", action="append", default=[], metavar="NAME=ARM",
                    help="also render an acceptance-test run, e.g. setup_test=arm1")
    a = ap.parse_args()

    check_no_guidance()
    have_fasta = check_fasta(a.dry_run)

    cfg = yaml.safe_load(Path(a.config).read_text())
    if cfg.get("arms") != ARMS:
        fail(f"config arms must be exactly {ARMS}")
    cfg["site"] = site = yaml.safe_load(Path(a.site).read_text())
    todo = [f"experiment.yaml:{k}" for k in unfilled({k: v for k, v in cfg.items() if k != "site"})] + \
           [f"site.yaml:{k}" for k in unfilled(site)]
    if todo:
        if not a.dry_run:
            fail("unfilled <<FILL fields: " + ", ".join(todo))
        print(f"WARNING: {len(todo)} unfilled <<FILL fields (dry run continues)")

    tpl = {str(p.relative_to(T)): p.read_text() for p in T.rglob("*") if p.is_file()}
    tpl["KICKOFF_MINIMAL.md"] = (HERE / "KICKOFF_MINIMAL.md").read_text()
    for arm in ARMS:
        tpl[f"settings_{arm}.json"] = (HERE / "harness" / "local" / "settings" / f"{arm}.json").read_text()
    tpl["TOOLS.md"] = site_fill(tpl["TOOLS.md"], site)
    if "<<FILL" in tpl["TOOLS.md"] and not a.dry_run:
        fail("templates/TOOLS.md still has <<FILL sections")
    for secret in (str(site.get("cryosparc", {}).get("credentials_file", "")),
                   str(site.get("claude_code", {}).get("auth_secret_location", "")),
                   str(site.get("access", {}).get("actl_auth", ""))):
        if "/" in secret and "<<FILL" not in secret and secret in tpl["TOOLS.md"]:
            fail("TOOLS.md mentions a secret file path; agents must not see it")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    runs = [render_run(arm, rep, cfg, tpl, out, a.dry_run)
            for arm in ARMS for rep in range(1, cfg["experiment"]["replicates"] + 1)]
    for spec in a.test_run:
        name, _, arm = spec.partition("=")
        if name not in ("setup_test", "setup_test2") or arm not in ARMS:
            fail(f"--test-run {spec}: name must be setup_test/setup_test2 and arm one of {list(ARMS)}")
        runs.append(render_run(arm, 0, cfg, tpl, out, a.dry_run, test_name=name))

    manifest = {"experiment": "EXPT_2", "dry_run": a.dry_run, "library": None,
                "template_sha256": {k: sha(v) for k, v in sorted(tpl.items())},
                "charter_sha256": sha(tpl["charter.md"]),
                "kickoff_sha256": sha(tpl["KICKOFF_MINIMAL.md"]),
                "sequences_complete": have_fasta,
                "sequences_sha256": {n: sha((SEQ / n).read_bytes()) for n in sorted(REQUIRED_FASTA)
                                     if (SEQ / n).is_file()},
                # The experiment config is recorded for traceability, but site.yaml is
                # REDACTED to a hash: it holds the real project directory and raw data
                # path, and writing those into runs/ would put the accession back on
                # disk beside the run directories. Only agent_facing (already
                # de-identified) is kept in the clear.
                "config": {k: v for k, v in cfg.items() if k != "site"},
                "site_sha256": sha(Path(a.site).read_bytes()),
                "site_agent_facing": site.get("agent_facing", {}),
                "runs": {r["run"]: {k: r[k] for k in ("arm", "design", "replicate", "values", "agents",
                                                      "claude_md_words", "org_md_words", "kickoff_words",
                                                      "run_dir_sha256")} for r in runs}}
    (out / "runs_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))

    for r in runs:
        aw = r["agent_definition_words"]
        print(f"{r['run']:10s} {r['design']:32s} agents={len(r['agents']):2d} "
              f"CLAUDE.md={r['claude_md_words']:5d}w ORG.md={r['org_md_words']:4d}w "
              f"KICKOFF={r['kickoff_words']:4d}w"
              + (f" per-agent={max(aw.values()):4d}w" if aw else "") + "  OK")
    print(f"\n{len(runs)} runs -> {out}/   library: NONE (EXPT_2)"
          + ("   (DRY RUN — do not launch)" if a.dry_run else ""))
    if not have_fasta:
        print("NOT LAUNCHABLE: sequences/ incomplete (see warning above).", file=sys.stderr)


if __name__ == "__main__":
    main()
