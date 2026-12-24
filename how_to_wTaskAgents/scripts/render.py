#!/usr/bin/env python3
"""Render a run directory from templates/ and a JSON config.

    python3 render.py project.json /path/to/run

Substitution is deliberately dumb: every "{KEY}" in a template is replaced by
config["values"]["KEY"]. It is a typing aid, not a framework -- the files it
writes are the deliverable, and you should read every one before launching.

It refuses to write a file that still contains an unfilled {PLACEHOLDER}, and
it strips the <!-- ... --> guidance comments from the templates, so what lands
in the run directory is what the agent will read.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates"

PLACEHOLDER = re.compile(r"\{([A-Z0-9_]+)\}")
COMMENT = re.compile(r"<!--.*?-->\n?", re.S)


def fill(text: str, values: dict, where: str, strip_comments=True) -> str:
    if strip_comments:
        text = COMMENT.sub("", text)
    missing = []

    def sub(m):
        k = m.group(1)
        if k not in values:
            missing.append(k)
            return m.group(0)
        return str(values[k])

    out = PLACEHOLDER.sub(sub, text)
    if missing:
        raise SystemExit(
            f"{where}: {len(set(missing))} unfilled placeholder(s): "
            + ", ".join(sorted(set(missing)))
        )
    return out


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    cfg = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    values = cfg["values"]
    roster = cfg["roster"]          # [{"name": ..., "role": ..., "context": ...}, ...]
    named = cfg.get("named_roster", True)

    (out / ".claude" / "agents").mkdir(parents=True, exist_ok=True)

    # --- the four context channels -------------------------------------------------
    for src, dst in [("CLAUDE.md.template", "CLAUDE.md"),
                     ("KICKOFF.txt.template", "KICKOFF.txt"),
                     ("CONTINUE.txt.template", "CONTINUE.txt")]:
        (out / dst).write_text(fill((TPL / src).read_text(), values, src))

    # ORG.md: the template carries BOTH variants, separated by marker comments.
    # Split on the markers FIRST, then strip comments -- the markers are comments.
    raw = (TPL / "ORG.md.template").read_text()
    try:
        head, rest = raw.split("<!-- ============ VARIANT A", 1)
        va, vb = rest.split("<!-- ============ VARIANT B", 1)
    except ValueError:
        raise SystemExit("ORG.md.template: VARIANT A / VARIANT B markers not found")
    # each marker's own "... ============ -->" tail is left behind by the split
    va, vb = (x.split("-->", 1)[1] for x in (va, vb))
    org = COMMENT.sub("", head + (va if named else vb))
    if named:
        lines = "\n".join(
            f"- `{s['name']}` — {s['role']}" + (f" ({s['context_note']})" if s.get("context_note") else "")
            for s in roster)
        lines += ("\n- `new-task-specialist` — an area no one above covers; name it in your brief")
        org = org.replace("{ROSTER_NAMED}", lines)
    else:
        org = org.replace("{ROSTER_BLANK}", "\n".join(f"- `{s['name']}`" for s in roster))
        org = org.replace("{N_SLOTS}", str(len(roster)))
    (out / "ORG.md").write_text(fill(org, values, "ORG.md", strip_comments=False))

    # --- specialists ---------------------------------------------------------------
    tpl_named = (TPL / "agents" / "task-specialist.md.template").read_text()
    tpl_blank = (TPL / "agents" / "task-specialist-unassigned.md.template").read_text()
    for s in roster:
        v = dict(values, AGENT_NAME=s["name"], ROLE=s.get("role", ""),
                 CONTEXT=s.get("context", ""))
        tpl = tpl_named if named else tpl_blank
        (out / ".claude" / "agents" / f"{s['name']}.md").write_text(
            fill(tpl, v, s["name"]))
    (out / ".claude" / "agents" / "new-task-specialist.md").write_text(
        (TPL / "agents" / "new-task-specialist.md").read_text())

    # --- settings ------------------------------------------------------------------
    st = json.loads((TPL / "settings.json").read_text())
    st.pop("_comment", None)
    if cfg.get("allow_web", False):
        st["permissions"]["deny"] = [d for d in st["permissions"]["deny"]
                                     if d not in ("WebFetch", "WebSearch")]
    (out / ".claude" / "settings.json").write_text(json.dumps(st, indent=2) + "\n")

    n = len(list(out.rglob("*")))
    print(f"wrote {n} paths under {out}")
    print("roster:", "named" if named else "blank", f"({len(roster)} specialists + new-task-specialist)")
    print("\nNow read every file you just wrote, especially CLAUDE.md's TOOLS section.")
    print("Then run the smoke test in 02_SETUP.md step 5 before launching.")


if __name__ == "__main__":
    main()
