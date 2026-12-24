#!/usr/bin/env python3
"""Dump YOUR CryoSPARC's job register into agent-readable markdown.

    CS_LICENSE=... CS_HOST=... CS_EMAIL=... CS_PASSWORD=... \
        python3 dump_job_register.py --out build/job_register

WHY THIS IS GENERATED AND NOT SHIPPED. Job types, their parameter names, their
defaults and their input/output slots change between CryoSPARC versions, and a
stale list is worse than none: the agent builds a plan around a parameter that
no longer exists, queues it, and finds out an hour later. Generate it from the
instance the agent will actually use, and regenerate it when you upgrade.

WHAT IT WRITES

  index.md                 every job type: type, title, category. One line each.
                           Small enough to put in the run directory as-is, and
                           this is the file that stops the agent inventing job
                           types that do not exist.
  by_category/<cat>.md     per job type: description, input slots, output slots,
                           and every parameter with its default. Large. Use it
                           as a lookup, or inline the few sections a specialist
                           needs into that specialist's agent file.
  register.json            the raw dump, for your own scripting.

If you have implemented the scoped `cs` client (../scripts/cs_reference.py),
the agent can also ask for a spec at runtime with `cs job-spec <type>`, and
then index.md alone is enough in the run directory.

NOTE: `cs.job_register` is cryosparc-tools 4.4+. On older versions this script
will fail at that attribute; there is no fallback here on purpose, because a
guessed register is exactly the failure this file exists to prevent.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path


def connect():
    from cryosparc.tools import CryoSPARC
    return CryoSPARC(license=os.environ["CS_LICENSE"],
                     host=os.environ["CS_HOST"],
                     base_port=int(os.environ.get("CS_BASE_PORT", "39000")),
                     email=os.environ["CS_EMAIL"],
                     password=os.environ["CS_PASSWORD"])


def spec_dict(sp) -> dict:
    d = json.loads(sp.model_dump_json())
    return {k: d.get(k) for k in
            ("type", "title", "category", "description", "inputs", "outputs", "params")}


def slots(block) -> list[str]:
    """Input/output slot names, tolerating the shapes different versions use."""
    if not block:
        return []
    if isinstance(block, dict):
        return sorted(block.keys())
    out = []
    for item in block:
        if isinstance(item, dict):
            out.append(item.get("name") or item.get("type") or str(item))
        else:
            out.append(str(item))
    return out


def params_rows(block) -> list[tuple[str, str, str]]:
    """(name, default, title) for every parameter."""
    rows = []
    if isinstance(block, dict):
        for name, p in sorted(block.items()):
            if not isinstance(p, dict):
                rows.append((name, repr(p), ""))
                continue
            rows.append((name, repr(p.get("value", p.get("default"))), p.get("title", "") or ""))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/job_register")
    ap.add_argument("--include-hidden", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    (out / "by_category").mkdir(parents=True)

    cs = connect()
    specs = [sp for sp in cs.job_register.specs
             if a.include_hidden or not getattr(sp, "hidden", False)]
    dicts = [spec_dict(sp) for sp in specs]
    (out / "register.json").write_text(json.dumps(dicts, indent=2))

    cats: dict[str, list[dict]] = {}
    for d in dicts:
        cats.setdefault(d.get("category") or "uncategorised", []).append(d)

    idx = ["# CryoSPARC job types available on this instance\n",
           "These are the job types that exist here. Anything not in this list cannot",
           "be created, whatever the documentation elsewhere says.\n",
           "| type | title | category |", "|---|---|---|"]
    for cat in sorted(cats):
        for d in sorted(cats[cat], key=lambda x: x["type"]):
            idx.append(f"| `{d['type']}` | {d.get('title') or ''} | {cat} |")
    (out / "index.md").write_text("\n".join(idx) + "\n")

    for cat, ds in sorted(cats.items()):
        md = [f"# {cat}\n"]
        for d in sorted(ds, key=lambda x: x["type"]):
            md.append(f"## `{d['type']}` — {d.get('title') or ''}\n")
            if d.get("description"):
                md.append(" ".join(str(d["description"]).split()) + "\n")
            ins, outs = slots(d.get("inputs")), slots(d.get("outputs"))
            md.append(f"**Inputs:** {', '.join(f'`{s}`' for s in ins) or 'none'}")
            md.append(f"**Outputs:** {', '.join(f'`{s}`' for s in outs) or 'none'}\n")
            rows = params_rows(d.get("params"))
            if rows:
                md += ["| parameter | default | title |", "|---|---|---|"]
                md += [f"| `{n}` | `{v}` | {t} |" for n, v, t in rows]
            md.append("")
        (out / "by_category" / f"{cat.replace('/', '_').replace(' ', '_')}.md").write_text(
            "\n".join(md) + "\n")

    def words(p: Path) -> int:
        return len(p.read_text().split())

    print(f"{len(dicts)} job types in {len(cats)} categories -> {out}/")
    print(f"  index.md            {words(out / 'index.md'):>7,} words   <- small; put this in the run directory")
    tot = sum(words(p) for p in (out / 'by_category').glob('*.md'))
    print(f"  by_category/*.md    {tot:>7,} words   <- lookup; inline only what a specialist needs")
    for p in sorted((out / "by_category").glob("*.md")):
        print(f"      {p.name:<40} {words(p):>7,}")


if __name__ == "__main__":
    main()
