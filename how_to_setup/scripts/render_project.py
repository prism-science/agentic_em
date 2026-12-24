#!/usr/bin/env python3
"""Render a complete, ready-to-verify arm2mv run directory from a project JSON config.

Usage:
  python3 how_to_setup/scripts/render_project.py my_project.json ~/runs/my_dataset_run
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

SETUP_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = SETUP_ROOT / "templates"
CONFIG_DIR = SETUP_ROOT / "config"

SPECIALISTS = [
    ("task-p01-upstream-and-qc",        "Upstream preprocessing audit & micrograph quality assessment"),
    ("task-p02-contamination-and-curate", "Micrograph curation, denoising (cryoFILTER), & ice/junk removal"),
    ("task-p03-particle-picking",       "Particle picking (CryoSPARC template/blob, Topaz, crYOLO, Leopard-EM)"),
    ("task-p04-extraction-and-2d",      "Particle extraction, duplicate removal, & 2D classification"),
    ("task-p05-ab-initio-and-3d-clean", "Ab initio reconstruction & multi-round 3D heterogeneous cleaning"),
    ("task-p06-consensus-refinement",   "Consensus 3D refinement (NU-refinement & RELION standard / --blush)"),
    ("task-p07-orientation-and-stack-qc", "Particle stack diagnostics, orientation isotropy (cFAR/SCF/3DFSC), & rebalancing"),
    ("task-p08-ctf-and-optics",         "Beam-image-shift optics grouping, Global & Local CTF refinement"),
    ("task-p09-motion-and-polishing",   "Per-particle motion correction (RBMC / Bayesian polishing) & unbinning"),
    ("task-p10-focused-refinement",     "Signal subtraction & focused/local refinement of flexible or ligand regions"),
    ("task-p11-3d-heterogeneity",       "3D heterogeneity analysis (3DVA, class_3D, cryoDRGN, RELION 3D class) & reproducibility controls"),
    ("task-p12-masks-and-fsc",          "Soft mask design, handedness verification, gold-standard FSC, & local resolution"),
    ("task-p13-sharpening-and-viz",     "Post-processing (phenix.auto_sharpen, EMReady, LocScale, DeepEMhancer) & headless ChimeraX inspection"),
    ("task-p14-de-novo-id",             "Unbiased de novo factor/complex identification (ModelAngelo, HMMER, BLASTP)"),
    ("task-p15-modeling-and-validation", "Atomic model building, Phenix real-space refinement, & per-region register validation"),
]


def render_template(src: Path, subs: dict[str, str]) -> str:
    txt = src.read_text(encoding="utf-8")
    for k, v in subs.items():
        txt = txt.replace("{" + k + "}", str(v))
    leftover = sorted(set(re.findall(r"\{[A-Z0-9_]+\}", txt)))
    if leftover:
        raise ValueError(f"Unreplaced placeholders in {src.name}: {leftover}")
    return txt


def build_tools_table(tools: list[dict]) -> str:
    if not tools:
        return "_No external tools configured — CryoSPARC only._"
    lines = ["| Software | Verified Version | Purpose / Invocation Notes |", "|---|---|---|"]
    for t in tools:
        lines.append(f"| `{t['name']}` | `{t.get('version', 'verified')}` | {t.get('usage', '')} |")
    return "\n".join(lines)


def build_roster_table() -> str:
    lines = ["| Specialist (`TypeName`) | Area |", "|---|---|"]
    for name, area in SPECIALISTS:
        lines.append(f"| `{name}` | {area} |")
    lines.append("| `new-task-specialist` | Overflow specialist for any specialized area not covered above (name the area in the brief) |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Render an arm2mv cryo-EM run directory from project JSON.")
    ap.add_argument("project_json", type=Path, help="Path to your filled project.json")
    ap.add_argument("out_dir", type=Path, help="Output run directory to create")
    ap.add_argument("--force", action="store_true", help="Overwrite existing files in out_dir")
    args = ap.parse_args()

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.force:
        raise SystemExit(f"Error: {args.out_dir} is not empty (pass --force to overwrite).")

    cfg = json.loads(args.project_json.read_text(encoding="utf-8"))
    img = cfg["imaging"]
    cs = cfg["cryosparc"]
    comp = cfg["compute"]
    ov = cfg.get("oversight", {})

    subs = {
        "PROJECT_TITLE": cfg["project_title"],
        "SAMPLE_DESCRIPTION": cfg["sample_description"],
        "SCIENTIFIC_GOAL": cfg["scientific_goal"],
        "ATOMIC_MODELING_REQUIREMENT": cfg["atomic_modeling_requirement"],
        "EXTRA_DOMAIN_NOTES": cfg.get("extra_domain_notes", "None."),
        "MICROSCOPE": img["microscope"],
        "DETECTOR": img["detector"],
        "PIXEL_SIZE_A": img["pixel_size_angstrom"],
        "TOTAL_DOSE": img["total_dose_e_per_a2"],
        "FRAMES_PER_MOVIE": img["frames_per_movie"],
        "NUM_MOVIES": img["num_movies"],
        "DEFOCUS_RANGE_UM": img["defocus_range_um"],
        "SYMMETRY": img["symmetry"],
        "GAIN_NOTES": img.get("gain_notes", "Standard single gain reference."),
        "CS_VERSION": cs["version"],
        "CS_PROJECT_UID": cs["project_uid"],
        "CS_PROJECT_DIR": cs["project_dir"],
        "CS_PREPROC_WS": cs["preprocessing_workspace"],
        "CS_PREPROC_JOBS": cs["preprocessing_jobs"],
        "CS_AGENT_WS": cs["agent_workspace"],
        "CS_LANE": cs["lane"],
        "CS_CLI": cs.get("cli_command", "cs"),
        "GPUS": comp["gpus"],
        "CPUS_RAM": comp["cpus_ram"],
        "WORK_DIR": comp["work_dir"],
        "SCRATCH_DIR": comp.get("scratch_dir", "/tmp"),
        "WORKER_CMD": comp["worker_cmd"],
        "NETWORK_ACCESS": comp.get("network_access", "Offline worker sandbox."),
        "TOOLS_TABLE": build_tools_table(cfg.get("verified_external_tools", [])),
        "ROSTER_TABLE": build_roster_table(),
    }

    args.out_dir.mkdir(parents=True, exist_ok=True)
    agents_dir = args.out_dir / ".agents" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)

    # Render core channels
    (args.out_dir / "GEMINI.md").write_text(render_template(TEMPLATES / "GEMINI.md.template", subs), encoding="utf-8")
    (args.out_dir / "ORG.md").write_text(render_template(TEMPLATES / "ORG.md.template", subs), encoding="utf-8")
    (args.out_dir / "KICKOFF.txt").write_text(render_template(TEMPLATES / "KICKOFF.txt.template", subs), encoding="utf-8")
    (args.out_dir / "CONTINUE.txt").write_text(render_template(TEMPLATES / "CONTINUE.txt.template", subs), encoding="utf-8")

    # Render 15 named task specialists + overflow specialist
    roster_names = []
    for name, area in SPECIALISTS:
        asubs = {"AGENT_NAME": name, "AREA_TITLE": area, "WORK_DIR": comp["work_dir"]}
        (agents_dir / f"{name}.md").write_text(
            render_template(TEMPLATES / "agents" / "task-specialist.md.template", asubs),
            encoding="utf-8",
        )
        roster_names.append(name)
    shutil.copy2(TEMPLATES / "agents" / "new-task-specialist.md", agents_dir / "new-task-specialist.md")
    roster_names.append("new-task-specialist")

    # Copy & customize monitor.yaml
    mon_txt = (CONFIG_DIR / "monitor.yaml").read_text(encoding="utf-8")
    if ov.get("monitor_model"):
        mon_txt = re.sub(r"(monitor:\n(?:  .*\n)*?  model:\s*).*", rf"\g<1>{ov['monitor_model']}", mon_txt, count=1)
    if ov.get("validator_model"):
        mon_txt = re.sub(r"(validator:\n(?:  .*\n)*?  model:\s*).*", rf"\g<1>{ov['validator_model']}", mon_txt, count=1)
    (args.out_dir / "monitor.yaml").write_text(mon_txt, encoding="utf-8")

    # Write run.json (read by emgw-hook to enforce strict specialist roster & attribution)
    run_meta = {
        "run": cfg["run_name"],
        "arm": "arm2mv",
        "lead_model": ov.get("lead_and_specialist_model", "gemini-4-neon-xhigh"),
        "monitor_model": ov.get("monitor_model", "gemini-4-neon-xhigh"),
        "validator_model": ov.get("validator_model", "gemini-4-neon-high"),
        "cryosparc_project": cs["project_uid"],
        "cryosparc_workspace": cs["agent_workspace"],
        "cryosparc_lane": cs["lane"],
        "work_dir": comp["work_dir"],
        "allowed_subagents": roster_names,
    }
    (args.out_dir / "run.json").write_text(json.dumps(run_meta, indent=2) + "\n", encoding="utf-8")

    # Copy sequences if provided
    seq_src = cfg.get("sequences_dir")
    if seq_src:
        sp = Path(seq_src).expanduser()
        if sp.is_dir():
            shutil.copytree(sp, args.out_dir / "sequences", dirs_exist_ok=True)
        else:
            print(f"[warn] sequences_dir not found: {sp}")

    print(f"Rendered arm2mv run directory at: {args.out_dir}")
    print(f"  - GEMINI.md, ORG.md, KICKOFF.txt, CONTINUE.txt, monitor.yaml, run.json")
    print(f"  - {len(roster_names)} specialist prompts under .agents/agents/")
    print("Next: read GEMINI.md end-to-end, then run how_to_setup/scripts/smoke_test.sh")


if __name__ == "__main__":
    main()
